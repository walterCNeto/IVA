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


def apurar(df: pd.DataFrame, ano: int, aliquota: float | None = None) -> Apuracao:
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
    return Apuracao(ano, rd(r), rd(d), rd(base), aliquota, rd(debito), rd(cred), rd(liquido), avisos)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("csv")
    ap.add_argument("--ano", type=int, default=2027)
    ap.add_argument("--aliquota", type=float)
    a = ap.parse_args()
    res = apurar(pd.read_csv(a.csv), a.ano, a.aliquota)
    for k, v in asdict(res).items():
        print(f"{k:>20}: {v:.3f}" if isinstance(v, float) else f"{k:>20}: {v}")


if __name__ == "__main__":
    main()
