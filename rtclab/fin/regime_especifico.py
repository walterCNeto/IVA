"""Motor do regime específico de serviços financeiros (base = receitas - deduções legais).

Entrada: CSV com colunas `tipo` (receita|deducao|credito_aquisicoes), `linha`, `valor`, `flag` (opcional).
Alíquota: a do ano em parametros.yaml (LC 214/2025, art. 233, redação da LC 227/2026), salvo `--aliquota`. A parcela
da base sujeita ao ISS (tarifas e comissões) tem a soma reduzida pelo § 10 do art. 233. Com `--exclusoes-par9`, a base
exclui o ISS e o próprio IBS/CBS (art. 233, § 9º).

Uso: python -m rtclab.fin.regime_especifico cenarios/financeiras/banco_exemplo.csv --ano 2027 [--aliquota 0.xx]
     [--exclusoes-par9]
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass, asdict
from pathlib import Path

import pandas as pd
import yaml

PARAM = yaml.safe_load((Path(__file__).with_name("parametros.yaml")).read_text(encoding="utf-8"))
VEDADAS = {"despesas_administrativas", "pessoal", "tecnologia", "aluguel"}
LINHAS_ISS = ("tarifas_comissoes",)   # receitas sujeitas ao ISS (art. 156, III, da CF): § 10 do art. 233
ALIQUOTA_ISS = 0.05                   # mesma premissa da carga atual (simulacao.ISS)


def aliquota_legal(ano: int) -> tuple[float | None, float]:
    """(soma IBS+CBS, redução do § 10 para serviços sujeitos ao ISS), em fração; art. 233 e art. 189, II (2034+)."""
    tab = PARAM["aliquota_total"]
    p = tab.get(ano) or (tab[max(tab)] if ano > max(tab) else {})
    return p.get("valor"), float(p.get("reducao_iss") or 0.0)


def fracao_iss(ano: int) -> float:
    """Fração do ISS ainda devida no ano (ADCT, art. 128); 1 antes de 2029, 0 de 2033 em diante."""
    tab = PARAM["iss_remanescente"]
    return float(tab[ano]) if ano in tab else (1.0 if ano < min(tab) else 0.0)


@dataclass
class Apuracao:
    ano: int
    receitas: float
    deducoes: float
    base: float
    aliquota: float | None
    debito: float | None
    credito_aquisicoes: float
    a_recolher: float | None
    avisos: list[str]
    fator_rateio_captacao: float = 1.0
    tratamento_perdas: str = "proxy_pdd"
    base_iss: float = 0.0                 # parcela da base sujeita ao ISS (tarifas), depois das exclusões
    reducao_iss: float = 0.0              # § 10 do art. 233, fração
    exclusoes_par9: bool = False
    iss_excluido: float = 0.0             # § 9º, II
    base_tributavel: float | None = None  # base depois do § 9º (= base sem a opção)


def fator_rateio_captacao(rec: pd.DataFrame) -> float:
    """Art. 202: a despesa de captação é rateada entre as naturezas de receita e só deduz a parte das atividades
    com dedução de captação prevista (`rateio_captacao: true` em parametros.yaml). Proporção das receitas
    positivas de cada linha (linhas pelo valor líquido podem ser negativas e não entram no rateio)."""
    pos = rec.assign(valor=rec.valor.clip(lower=0.0)).groupby("linha").valor.sum()
    total = float(pos.sum())
    if total <= 0:
        return 1.0
    com = [l for l in pos.index if PARAM["receitas"].get(l, {}).get("rateio_captacao")]
    return float(pos[com].sum()) / total


TRATAMENTOS_PERDAS = tuple(PARAM["tratamento_perdas"]["opcoes"])


def apurar(df: pd.DataFrame, ano: int, aliquota: float | None = None,
           tratamento_perdas: str | None = None, exclusoes_par9: bool = False,
           reducao_iss: float | None = None) -> Apuracao:
    """`tratamento_perdas`: proxy_pdd (padrão; PDD líquida como substituto da perda efetiva, premissa assumida,
    arts. 186 e 192, V) ou sem_deducao (perda de crédito não deduz; teto da base).

    Alíquota: `aliquota` ou a do ano (art. 233). `reducao_iss`: redução do § 10 sobre a parcela da base sujeita ao
    ISS; padrão, a do ano quando a alíquota vem do art. 233 e zero quando `aliquota` é passada.
    `exclusoes_par9` (art. 233, § 9º): tira da base o ISS das tarifas (II) e o próprio IBS/CBS (I), este pela divisão
    da base por (1 + alíquota) (premissa assumida: a margem observada inclui o tributo)."""
    tp = PARAM["tratamento_perdas"]
    tratamento_perdas = tratamento_perdas or tp["padrao"]
    if tratamento_perdas not in tp["opcoes"]:
        raise ValueError(f"tratamento_perdas inválido: {tratamento_perdas}; use {sorted(tp['opcoes'])}")
    avisos: list[str] = []
    rec = df[df.tipo == "receita"].copy()
    ded = df[df.tipo == "deducao"].copy()
    cred = float(df.loc[df.tipo == "credito_aquisicoes", "valor"].sum())

    desconhecidas = set(rec.linha) - set(PARAM["receitas"])
    if desconhecidas:
        avisos.append(f"receitas sem tratamento parametrizado: {sorted(desconhecidas)}")

    # art. 186: reversão/recuperação só entra se a provisão/baixa foi deduzida antes
    cond = rec.linha.isin(["reversao_provisoes", "recuperacao_baixados"])
    sem_flag = cond & (rec.get("flag", "").fillna("") != "deduzida_antes")
    if sem_flag.any():
        avisos.append("reversões/recuperações excluídas por não terem dedução prévia (art. 186)")
        rec = rec[~sem_flag]

    vedadas = ded[ded.linha.isin(VEDADAS)]
    if not vedadas.empty:
        avisos.append(f"deduções vedadas removidas: {sorted(vedadas.linha.unique())}")
        ded = ded[~ded.linha.isin(VEDADAS)]
    perdas = ded.linha.isin(tp["linhas"])
    if perdas.any():
        if tp["opcoes"][tratamento_perdas]["deduz"]:
            avisos.append("perdas de crédito e de TVM: provisão líquida como proxy da perda efetiva "
                          "(premissa assumida; arts. 186 e 192, III e V)")
        else:
            avisos.append("perdas de crédito e perda esperada de TVM não deduzidas (sem_deducao: teto da base)")
            ded = ded[~perdas]

    fator = fator_rateio_captacao(rec)
    rateadas = [l for l in PARAM["deducoes"] if PARAM["deducoes"][l].get("rateio") == "art_202"]
    sel = ded.linha.isin(rateadas)
    if sel.any() and fator < 1.0:
        ded.loc[sel, "valor"] = ded.loc[sel, "valor"] * fator
        avisos.append(f"captação rateada pelas receitas (art. 202): fator {fator:.3f}")

    pend = [l for l in ded.linha.unique() if PARAM["deducoes"].get(l, {}).get("status") != "confirmado"]
    if pend:
        avisos.append(f"deduções com base legal a confirmar: {sorted(pend)}")

    r, d = float(rec.valor.sum()), float(ded.valor.sum())
    base = max(r - d, 0.0)
    tarifas = float(rec.loc[rec.linha.isin(LINHAS_ISS), "valor"].clip(lower=0.0).sum())

    if aliquota is None:
        aliquota, red_ano = aliquota_legal(ano)
        reducao_iss = red_ano if reducao_iss is None else reducao_iss
        if aliquota is None:
            avisos.append(f"alíquota {ano} sem valor em parametros.yaml; passe --aliquota para simular")
    reducao_iss = reducao_iss or 0.0

    # § 9º, II: o ISS ainda devido no ano sai da base (e da parcela de tarifas); I: o próprio IBS/CBS
    iss = ALIQUOTA_ISS * fracao_iss(ano) * tarifas if exclusoes_par9 else 0.0
    base_t = max(base - iss, 0.0)
    base_i = min(max(tarifas - iss, 0.0), base_t)
    if exclusoes_par9 and aliquota is not None:
        base_t, base_i = base_t / (1 + aliquota), base_i / (1 + aliquota)
        avisos.append("exclusões do art. 233, § 9º: ISS e IBS/CBS fora da base (premissa assumida para o IBS/CBS)")
    if reducao_iss and base_i > 0:
        avisos.append(f"art. 233, § 10: soma reduzida em {100 * reducao_iss:.3f} p.p. na parcela sujeita ao ISS")
    debito = (base_t * aliquota - base_i * reducao_iss) if aliquota is not None else None
    liquido = (debito - cred) if debito is not None else None

    rd = lambda x: None if x is None else round(x, 3)
    return Apuracao(ano, rd(r), rd(d), rd(base), aliquota, rd(debito), rd(cred), rd(liquido), avisos, fator,
                    tratamento_perdas, rd(base_i), reducao_iss, exclusoes_par9, rd(iss), rd(base_t))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("csv")
    ap.add_argument("--ano", type=int, default=2027)
    ap.add_argument("--aliquota", type=float)
    ap.add_argument("--tratamento-perdas", choices=TRATAMENTOS_PERDAS)
    ap.add_argument("--exclusoes-par9", action="store_true", help="art. 233, § 9º: ISS e IBS/CBS fora da base")
    a = ap.parse_args()
    res = apurar(pd.read_csv(a.csv), a.ano, a.aliquota, a.tratamento_perdas, a.exclusoes_par9)
    for k, v in asdict(res).items():
        if k in ("aliquota", "reducao_iss") and isinstance(v, float):
            print(f"{k:>20}: {100 * v:.3f}%")
        else:
            print(f"{k:>20}: {v:.3f}" if isinstance(v, float) else f"{k:>20}: {v}")


if __name__ == "__main__":
    main()
