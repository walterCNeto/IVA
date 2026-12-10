"""Confronta o de-para IF.data com os códigos de tributação (codTrib) da DeRE (Anexo I, Tabela 11).

Só lista divergências; o de-para não muda por causa delas. Tratamento atual (destino do de-para) e tratamento
indicado pelo código DeRE são comparados nestas classes:
  tributavel   receita na base          | DeRE: tributavel
  deducao      dedução da base          | DeRE: deducao
  vedada       despesa que não deduz    | DeRE: nao_dedutivel
  fora_base    fora do regime/da base   | DeRE: nao_tributavel ou regime_regular
Contas a_classificar, subtotais e sem código DeRE ficam de fora. `situacao`: justificada (divergência mantida de
propósito, com `divergencia_dere: justificada` no de-para) ou aberta.
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd

from rtclab.fin.regime_especifico import PARAM

CODIGOS = Path(__file__).with_name("dere_codigos.csv")
EQUIVALENTE = {"tributavel": "tributavel", "deducao": "deducao", "nao_dedutivel": "vedada",
               "nao_tributavel": "fora_base", "regime_regular": "fora_base"}


def codigos() -> pd.DataFrame:
    d = pd.read_csv(CODIGOS, dtype=str, keep_default_na=False)
    return d[d.regime == "servicos_financeiros"].set_index("codigo")


def tratamento_atual(destino: str) -> str | None:
    if destino in PARAM["receitas"]:
        return "tributavel"
    if destino in PARAM["deducoes"]:
        return "deducao"
    if destino == "regime_regular":
        return "fora_base"  # fora do regime específico, como as receitas com nota fiscal da DeRE
    return destino if destino in ("vedada", "fora_base") else None


def divergencias(depara: dict, dre: pd.DataFrame | None = None) -> pd.DataFrame:
    """Uma linha por conta divergente; com `dre`, soma o valor publicado em todos os bancos e trimestres (R$ mil)."""
    cod = codigos()
    linhas = []
    for conta, item in depara["contas"].items():
        atual, c = tratamento_atual(item["destino"]), item.get("dere")
        if atual is None or not c:
            continue
        dere = cod.loc[c]
        indicado = EQUIVALENTE.get(dere.tratamento)
        if indicado == atual:
            continue
        linhas.append({"conta": conta, "leiaute": item["leiaute"], "nome_conta": item["nome"],
                       "destino": item["destino"], "tratamento_atual": atual, "codigo_dere": c,
                       "titulo_dere": dere.titulo, "artigo_dere": dere.artigo,
                       "tratamento_dere": dere.tratamento or "sem_indicacao",
                       "dere_confianca": item.get("dere_confianca", ""),
                       "situacao": item.get("divergencia_dere", "aberta"),
                       "justificativa": item.get("justificativa", "") if item.get("divergencia_dere") else ""})
    out = pd.DataFrame(linhas)
    if dre is not None and not out.empty:
        v = dre[dre.relatorio == "rel4"].groupby("conta").valor_trim.sum() / 1000.0
        out["valor_acumulado"] = out.conta.map(v)
        out = out.reindex(out.valor_acumulado.abs().sort_values(ascending=False, na_position="last").index)
    return out.reset_index(drop=True)


def baixa_confianca(depara: dict, dre: pd.DataFrame | None = None) -> pd.DataFrame:
    """Contas com código DeRE atribuído com confiança baixa; com `dre`, valor somado em todos os bancos e
    trimestres (R$ mil)."""
    cod = codigos()
    linhas = [{"conta": c, "descricao": i["nome"], "codigo_dere": i["dere"], "titulo_dere": cod.loc[i["dere"], "titulo"],
               "tratamento": i["destino"], "tratamento_dere": cod.loc[i["dere"], "tratamento"] or "sem_indicacao"}
              for c, i in depara["contas"].items() if i.get("dere_confianca") == "baixa"]
    out = pd.DataFrame(linhas)
    if dre is not None and not out.empty:
        v = dre[dre.relatorio == "rel4"].groupby("conta").valor_trim.sum() / 1000.0
        out["valor"] = out.conta.map(v)
        out = out.reindex(out.valor.abs().sort_values(ascending=False, na_position="last").index)
    return out.reset_index(drop=True)
