"""Despesas administrativas por subconta Cosif (grupo 8.1.7) do balancete do conglomerado prudencial (BCB, doc. 4060).

Fontes, nesta ordem: cache em `dados/cosif/<AAAAMM>.csv` (fora do git, só as instituições e contas de interesse) ->
bronze do coletor `safra_dados` (repo irmão DadosBancoSafra, `data/bronze/bcb_cosif/<AAAAMM>/
Conglomerados-prudenciais_<AAAAMM>.zip`; argumento `bronze` ou RTCLAB_COSIF_BRONZE). Sem rede: o arquivo do BCB é
baixado pelo coletor.

Até 2024 o arquivo do conglomerado traz o leiaute Cosif antigo, com contas de 8 dígitos e só o total do grupo
(81700006 = 8170000004, 81800009 = 8180000001), sem subcontas; a partir de 2025 vem a abertura por subconta.

As contas de resultado acumulam no semestre (jan-jun, jul-dez), como a DRE do IF.data: o trimestre de jun/dez é a
diferença para mar/set. Saída em R$ mil, despesa positiva.
"""
from __future__ import annotations

import io
import os
import zipfile
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parents[2]
CACHE = RAIZ / "dados" / "cosif"
BRONZE_PADRAO = RAIZ.parent / "DadosBancoSafra" / "DadosBancoSafra" / "data" / "bronze" / "bcb_cosif"
PREFIXOS = ("817", "818")            # despesas administrativas e aprovisionamentos (depreciação, amortização)
CONTAS_ANTIGAS = {"81700006": "8170000004", "81800009": "8180000001"}   # leiaute até 2024 -> atual
COLUNAS = ["DATA_BASE", "DOCUMENTO", "CNPJ", "AGENCIA", "NOME_INSTITUICAO", "COD_CONGL", "NOME_CONGL", "TAXONOMIA",
           "CONTA", "NOME_CONTA", "SALDO"]


class CosifIndisponivel(RuntimeError):
    pass


def _trimestre_anterior(anomes: str) -> str:
    a, m = int(anomes[:4]), int(anomes[4:])
    return f"{a - 1}12" if m == 3 else f"{a}{m - 3:02d}"


def _ler_zip(caminho: Path) -> pd.DataFrame:
    with zipfile.ZipFile(caminho) as z:
        texto = z.read(z.namelist()[0]).decode("latin-1")
    linhas = [l for l in texto.splitlines() if l and not l.startswith("#") and l.count(";") >= len(COLUNAS) - 1]
    df = pd.read_csv(io.StringIO("\n".join(linhas)), sep=";", header=None, names=COLUNAS, dtype=str,
                     usecols=range(len(COLUNAS)))
    df["SALDO"] = pd.to_numeric(df.SALDO.str.replace(".", "", regex=False).str.replace(",", ".", regex=False))
    return df


def saldos_mes(anomes: str, codigos: set[str], cache: Path = CACHE, bronze: Path | None = None) -> pd.DataFrame:
    """Saldo acumulado no semestre (R$) das contas 8.1.7/8.1.8, documento 4060, dos conglomerados `codigos`."""
    arq = Path(cache) / f"{anomes}.csv"
    if arq.is_file():
        df = pd.read_csv(arq, dtype={"conta": str, "cod_congl": str, "anomes": str})
        if codigos <= set(df.cod_congl) and (df.conta.str.len() == 10).all():
            return df[df.cod_congl.isin(codigos)]
    bronze = bronze or (Path(os.environ["RTCLAB_COSIF_BRONZE"]) if os.environ.get("RTCLAB_COSIF_BRONZE")
                        else BRONZE_PADRAO)
    z = Path(bronze) / anomes / f"Conglomerados-prudenciais_{anomes}.zip"
    if not z.is_file():
        raise CosifIndisponivel(f"{anomes}: balancete Cosif ausente em {z}")
    b = _ler_zip(z)
    b = b[(b.DOCUMENTO == "4060") & b.COD_CONGL.isin(codigos)]
    b = b.assign(CONTA=b.CONTA.replace(CONTAS_ANTIGAS))
    b = b[b.CONTA.str.startswith(PREFIXOS) & (b.CONTA.str.len() == 10)]
    df = pd.DataFrame({"anomes": anomes, "cod_congl": b.COD_CONGL, "conta": b.CONTA, "nome_conta": b.NOME_CONTA,
                       "saldo": b.SALDO})
    df = df.groupby(["anomes", "cod_congl", "conta"], as_index=False).agg(nome_conta=("nome_conta", "first"),
                                                                           saldo=("saldo", "sum"))
    Path(cache).mkdir(parents=True, exist_ok=True)
    anterior = pd.read_csv(arq, dtype={"conta": str, "cod_congl": str, "anomes": str}) if arq.is_file() else None
    if anterior is not None:
        anterior = anterior[~anterior.cod_congl.isin(codigos) & (anterior.conta.str.len() == 10)]
    (df if anterior is None else pd.concat([anterior, df])).to_csv(arq, index=False)
    return df


def despesas_trimestrais(trimestres: list[str], codigos: dict[str, str], cache: Path = CACHE,
                         bronze: Path | None = None) -> pd.DataFrame:
    """Uma linha por (anomes, chave, conta): despesa do trimestre em R$ mil (positiva). `codigos`: cod_congl -> chave."""
    cods = set(codigos)
    out = []
    for t in trimestres:
        atual = saldos_mes(t, cods, cache, bronze).set_index(["cod_congl", "conta"])
        v = atual.saldo.copy()
        if int(t[4:]) in (6, 12):
            ant = saldos_mes(_trimestre_anterior(t), cods, cache, bronze).set_index(["cod_congl", "conta"]).saldo
            v = v.sub(ant.reindex(v.index).fillna(0.0))
        d = pd.DataFrame({"despesa": -v / 1000.0, "nome_conta": atual.nome_conta}).reset_index()
        d.insert(0, "anomes", t)
        d.insert(1, "chave", d.cod_congl.map(codigos))
        out.append(d)
    return pd.concat(out, ignore_index=True)
