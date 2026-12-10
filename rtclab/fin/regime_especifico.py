"""Motor do regime específico de serviços financeiros (base = receitas - deduções legais).

Entrada: CSV com colunas `tipo` (receita|deducao|credito_aquisicoes), `linha`, `valor`, `flag` (opcional).
Uso: python -m rtclab.fin.regime_especifico cenarios/financeiras/banco_exemplo.csv --ano 2027 [--aliquota 0.xx]
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass, asdict
from pathlib import Path

import pandas as pd
import yaml

PARAM = yaml.safe_load((Path(__file__).with_name("parametros.yaml")).read_text(encoding="utf-8"))
VEDADAS = {"despesas_administrativas", "pessoal", "tecnologia", "aluguel"}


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
           tratamento_perdas: str | None = None) -> Apuracao:
    """`tratamento_perdas`: proxy_pdd (padrão; PDD líquida como substituto da perda efetiva, premissa assumida,
    arts. 186 e 192, V) ou sem_deducao (perda de crédito não deduz; teto da base)."""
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

    if aliquota is None:
        p = PARAM["aliquota_total"].get(ano, {})
        aliquota = p.get("valor")
        if aliquota is None:
            avisos.append(f"alíquota {ano} não publicada; passe --aliquota para simular")
    debito = base * aliquota if aliquota is not None else None
    liquido = (debito - cred) if debito is not None else None

    rd = lambda x: None if x is None else round(x, 3)
    return Apuracao(ano, rd(r), rd(d), rd(base), aliquota, rd(debito), rd(cred), rd(liquido), avisos, fator,
                    tratamento_perdas)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("csv")
    ap.add_argument("--ano", type=int, default=2027)
    ap.add_argument("--aliquota", type=float)
    ap.add_argument("--tratamento-perdas", choices=TRATAMENTOS_PERDAS)
    a = ap.parse_args()
    res = apurar(pd.read_csv(a.csv), a.ano, a.aliquota, a.tratamento_perdas)
    for k, v in asdict(res).items():
        print(f"{k:>20}: {v:.3f}" if isinstance(v, float) else f"{k:>20}: {v}")


if __name__ == "__main__":
    main()
