"""Roda cenários (leiaute oficial) e consolida resultado por item.

Uso: python -m rtclab.naofin.cenarios cenarios/nao_financeiras/*.json [--csv saida.csv]
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd

from rtclab.cliente import Calculadora


def _f(x) -> float:
    try:
        return float(x)
    except (TypeError, ValueError):
        return 0.0


def consolidar(cenario: str, operacao: dict, resposta: dict) -> list[dict]:
    linhas = []
    itens = {i["numero"]: i for i in operacao["itens"]}
    for obj in resposta.get("objetos", []):
        n = obj.get("nObj")
        ib = (obj.get("tribCalc") or {}).get("IBSCBS", {})
        g = ib.get("gIBSCBS", {})
        vbc = _f(g.get("vBC"))
        vcbs = _f(g.get("gCBS", {}).get("vCBS"))
        vibs = _f(g.get("vIBS"))
        linhas.append({
            "cenario": cenario,
            "item": n,
            "ncm_nbs": itens.get(n, {}).get("ncm") or itens.get(n, {}).get("nbs"),
            "cClassTrib": itens.get(n, {}).get("cClassTrib"),
            "estado": obj.get("estadoItem"),
            "erro": ";".join(e.get("code", "") for e in obj.get("erros", []) or []),
            "vBC": round(vbc, 3),
            "vCBS": round(vcbs, 3),
            "vIBS": round(vibs, 3),
            "carga_efetiva": round((vcbs + vibs) / vbc, 3) if vbc else None,
        })
    return linhas


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("arquivos", nargs="+")
    ap.add_argument("--csv")
    a = ap.parse_args()
    calc = Calculadora()
    linhas = []
    for arq in a.arquivos:
        op = json.loads(Path(arq).read_text(encoding="utf-8"))
        linhas += consolidar(Path(arq).stem, op, calc.observabilidade(op))
    df = pd.DataFrame(linhas)
    pd.set_option("display.float_format", "{:.3f}".format)
    print(df.to_string(index=False))
    print("\nEstados:", df["estado"].value_counts().to_dict())
    if a.csv:
        df.to_csv(a.csv, index=False, float_format="%.3f")


if __name__ == "__main__":
    main()
