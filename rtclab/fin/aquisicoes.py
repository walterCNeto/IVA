"""Crédito de IBS/CBS sobre as aquisições dos bancos (LC 214/2025, art. 47), a partir das despesas administrativas
por subconta Cosif (grupo 8.1.7) e do de-para em `aquisicoes_depara.yaml`.

crédito = Σ_subconta creditável despesa × alíquota efetiva da subconta no cenário × fração de fornecedores do regime
regular. A alíquota efetiva vem da calculadora local da Receita (bloco `calculadora` do YAML, gravado por
scripts/consultar_aquisicoes.py). Premissas assumidas: o valor da aquisição sem tributo é a despesa contabilizada hoje;
100% dos fornecedores no regime regular (sensibilidade de 70%). Valores em R$ mil.

Até 4T24 o Cosif público do conglomerado só traz o total do grupo 8.1.7. Nesses trimestres o total de cada instituição
é aberto pela composição média da própria instituição nos trimestres com subconta (premissa assumida; coluna
`composicao` = "imputada").
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd
import yaml

DEPARA = yaml.safe_load(Path(__file__).with_name("aquisicoes_depara.yaml").read_text(encoding="utf-8"))
CENARIOS_CREDITO = tuple(DEPARA["aliquotas_credito"])           # 2027, 2033_teto, 2033_cgibs
FRACAO_REGULAR = float(DEPARA["fornecedores_regime_regular"]["padrao"])
FRACAO_SENSIBILIDADE = float(DEPARA["fornecedores_regime_regular"]["sensibilidade"])


def aliquota_efetiva(conta: str, cenario: str) -> float:
    """Alíquota efetiva (fração) do item representativo da subconta; 0 se não creditável."""
    s = DEPARA["subcontas"].get(conta)
    if not s or not s.get("creditavel"):
        return 0.0
    calc = DEPARA["calculadora"]["subcontas"][conta][cenario]
    return calc["aliquota_efetiva_pct"] / 100 if calc["credito_adquirente"] else 0.0


SUBTOTAL = "8170000004"


def imputar_composicao(desp: pd.DataFrame) -> pd.DataFrame:
    """Abre o total 8.1.7 dos trimestres sem subconta pela composição média da instituição nos trimestres com
    subconta. Acrescenta a coluna `composicao` (observada | imputada)."""
    d = desp[desp.conta.str.startswith("817")].copy()
    sub = d[d.conta != SUBTOTAL]
    com = set(map(tuple, sub[["anomes", "chave"]].drop_duplicates().to_numpy()))
    tot = d[d.conta == SUBTOTAL]
    falta = tot[[(a, c) not in com for a, c in zip(tot.anomes, tot.chave)]]
    obs = sub.assign(composicao="observada")
    if falta.empty:
        return pd.concat([obs, tot.assign(composicao="observada")], ignore_index=True)
    soma = sub.groupby(["chave", "conta"]).despesa.sum()
    peso = (soma / soma.groupby(level="chave").transform("sum")).rename("peso").reset_index()
    nomes = sub.groupby("conta").nome_conta.first()
    imp = falta[["anomes", "chave", "cod_congl", "despesa"]].rename(columns={"despesa": "total"}).merge(peso, on="chave")
    imp = imp.assign(despesa=imp.total * imp.peso, nome_conta=imp.conta.map(nomes), composicao="imputada")
    imp = imp.drop(columns=["total", "peso"])
    return pd.concat([obs, imp, tot.assign(composicao="observada")], ignore_index=True)


def classificar(desp: pd.DataFrame) -> pd.DataFrame:
    """Marca cada linha: creditavel, pessoal/nao_creditavel, total_817 (subtotal) ou fora_8_1_7."""
    def tipo(conta: str) -> str:
        if conta == "8170000004":
            return "subtotal_817"
        if not conta.startswith("817"):
            return "fora_8_1_7"
        s = DEPARA["subcontas"].get(conta)
        if s is None:
            return "nao_mapeada"
        return "creditavel" if s["creditavel"] else "nao_creditavel"
    return desp.assign(tipo=desp.conta.map(tipo))


def credito(desp: pd.DataFrame, fracao_regular: float = FRACAO_REGULAR) -> pd.DataFrame:
    """Por (anomes, chave): despesa creditável e crédito em cada cenário de alíquota (colunas credito_<cenario>)."""
    d = classificar(imputar_composicao(desp))
    nao = sorted(set(d.loc[d.tipo == "nao_mapeada", "conta"]))
    if nao:
        raise ValueError(f"subcontas 8.1.7 fora de aquisicoes_depara.yaml: {nao}")
    c = d[d.tipo == "creditavel"].copy()
    cols = {}
    for cen in CENARIOS_CREDITO:
        c[f"credito_{cen}"] = c.despesa * c.conta.map(lambda x: aliquota_efetiva(x, cen)) * fracao_regular
        cols[f"credito_{cen}"] = "sum"
    g = c.groupby(["anomes", "chave"]).agg(despesa_creditavel=("despesa", "sum"), **{k: (k, v) for k, v in cols.items()})
    tot = d[d.tipo.isin(["creditavel", "nao_creditavel"])].groupby(["anomes", "chave"]).despesa.sum()
    g["despesa_817"] = tot.reindex(g.index)
    return g.reset_index()


def resumo_subcontas(desp: pd.DataFrame) -> pd.DataFrame:
    """Agregado do grupo por subconta 8.1.7 (sem instituição): despesa, creditável, alíquotas e crédito por cenário."""
    d = classificar(imputar_composicao(desp))
    d = d[d.tipo.isin(["creditavel", "nao_creditavel"])]
    g = d.groupby("conta").agg(nome_conta=("nome_conta", "first"), despesa=("despesa", "sum")).reset_index()
    g["despesa_imputada"] = d[d.composicao == "imputada"].groupby("conta").despesa.sum().reindex(g.conta).fillna(
        0.0).to_numpy()
    g["creditavel"] = g.conta.map(lambda c: bool(DEPARA["subcontas"][c]["creditavel"]))
    g["confianca"] = g.conta.map(lambda c: DEPARA["subcontas"][c]["confianca"])
    g["cClassTrib"] = g.conta.map(lambda c: DEPARA["subcontas"][c].get("item", {}).get("cClassTrib", ""))
    for cen in CENARIOS_CREDITO:
        a = g.conta.map(lambda c: aliquota_efetiva(c, cen))
        g[f"aliquota_{cen}_pct"] = 100 * a
        g[f"credito_{cen}"] = g.despesa * a * FRACAO_REGULAR
    return g.sort_values("despesa", ascending=False).reset_index(drop=True)
