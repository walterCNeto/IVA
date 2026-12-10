"""Roda cenários (leiaute oficial) e consolida resultado por item.

Uso: python -m rtclab.naofin.cenarios cenarios/nao_financeiras/*.json [--csv saida.csv] [--saidas saidas]

Além da tabela por item, grava <saidas>/lacunas.csv: contagem de itens e vBC somado
por (cClassTrib, estadoItem, código de erro).
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd


def _f(x) -> float:
    try:
        return float(x)
    except (TypeError, ValueError):
        return 0.0


def _base_item(item: dict) -> float:
    """Base declarada; com Imposto Seletivo sem base própria, a do IS (a calculadora deriva a de CBS/IBS)."""
    if item.get("baseCalculo") is not None:
        return _f(item["baseCalculo"])
    return _f((item.get("impostoSeletivo") or {}).get("baseCalculo"))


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
            "baseCalculo": round(_base_item(itens.get(n, {})), 3),
            "vBC": round(vbc, 3),
            "vCBS": round(vcbs, 3),
            "vIBS": round(vibs, 3),
            "carga_efetiva": round((vcbs + vibs) / vbc, 3) if vbc else None,
        })
    return linhas


def lacunas(df: pd.DataFrame) -> pd.DataFrame:
    """Agrupa por cClassTrib, estadoItem e código de erro (contagem e vBC somado)."""
    cols = ["cClassTrib", "estadoItem", "erro", "itens", "vBC", "baseCalculo"]
    if df.empty:
        return pd.DataFrame(columns=cols)
    g = (
        df.rename(columns={"estado": "estadoItem"})
        .fillna({"cClassTrib": "", "estadoItem": "", "erro": ""})
        .groupby(["cClassTrib", "estadoItem", "erro"], as_index=False)
        .agg(itens=("item", "count"), vBC=("vBC", "sum"), baseCalculo=("baseCalculo", "sum"))
    )
    g[["vBC", "baseCalculo"]] = g[["vBC", "baseCalculo"]].round(3)
    return g[cols].sort_values(["cClassTrib", "estadoItem", "erro"]).reset_index(drop=True)


def gravar_lacunas(df: pd.DataFrame, saidas: str | Path = "saidas") -> Path:
    destino = Path(saidas)
    destino.mkdir(parents=True, exist_ok=True)
    arq = destino / "lacunas.csv"
    lacunas(df).to_csv(arq, index=False, float_format="%.3f")
    return arq


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("arquivos", nargs="+")
    ap.add_argument("--csv")
    ap.add_argument("--saidas", default="saidas", help="diretório de saída de lacunas.csv")
    a = ap.parse_args()
    from rtclab.cliente import Calculadora  # import local: o app Streamlit usa só consolidar, sem requests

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
    print("Lacunas gravadas em", gravar_lacunas(df, a.saidas))


if __name__ == "__main__":
    main()
