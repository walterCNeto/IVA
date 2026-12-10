"""Simulação do regime específico financeiro (LC 214/2025, arts. 181 e seguintes) com a DRE pública do IF.data.

Por instituição e trimestre: base nova (motor `regime_especifico.apurar` sobre o de-para), carga atual de
PIS/Cofins + ISS e três alíquotas de IBS+CBS:
- neutralidade: Σ carga atual / Σ base nova das instituições no trimestre (espírito do art. 233);
- neutralidade_mais_10 e neutralidade_menos_10: a mesma alíquota × 1,10 e × 0,90;
- legal_2027 e legal_2033: a soma legal do art. 233 (LC 227/2026), 10,85% e 12,50%, com a redução do § 10 (2 p.p. em
  2027, nenhuma em 2033) na parcela da base sujeita ao ISS (tarifas e comissões). Nos cenários legais o ISS ainda devido
  no ano (todo em 2027, nada em 2033; ADCT, art. 128) soma-se ao débito novo antes da comparação com a carga atual.

Carga atual, premissa assumida (o IF.data só publica "Despesas Tributárias" sem abertura):
PIS/Cofins 4,65% × (receitas − despesas de intermediação, as mesmas linhas da base nova) e
ISS 5% × tarifas e comissões. "Despesas Tributárias" do IF.data vai como coluna de referência.

Valores em R$ mil, 3 casas. Uso:
python -m rtclab.fin.simulacao [--n 8] [--bronze DIR] [--sem-rede] [--saida saidas]
"""
from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd
import yaml

from rtclab.fin import dere, ifdata
from rtclab.fin.regime_especifico import PARAM, TRATAMENTOS_PERDAS, aliquota_legal, apurar, fracao_iss

DEPARA = yaml.safe_load(Path(__file__).with_name("depara_ifdata.yaml").read_text(encoding="utf-8"))
ESPECIAIS = {"vedada", "a_classificar", "fora_base", "regime_regular", "subtotal"}
PIS_COFINS = 0.0465
ISS = 0.05
FONTE_CARGA = "premissa assumida"
CENARIOS = {"neutralidade": 1.0, "neutralidade_mais_10": 1.10, "neutralidade_menos_10": 0.90}
CENARIOS_LEGAIS = {"legal_2027": 2027, "legal_2033": 2033}   # art. 233, I e VI, e § 10
ANO_MOTOR = 2027


def classificar(conta: str) -> tuple[str, str]:
    """(tipo, linha) no leiaute do motor: tipo receita|deducao|vedada|a_classificar|fora_base|subtotal."""
    item = DEPARA["contas"].get(str(conta))
    if item is None:
        return "nao_mapeada", ""
    destino = item["destino"]
    if destino in PARAM["receitas"]:
        return "receita", destino
    if destino in PARAM["deducoes"]:
        return "deducao", destino
    return destino, destino


def _aux(dre: pd.DataFrame, grupo: str, rel: str) -> pd.Series:
    contas = set(DEPARA["auxiliares"][grupo])
    sel = dre[(dre.relatorio == rel) & dre.conta.isin(contas)]
    return sel.groupby(["anomes", "chave"])["valor_trim"].sum()


def bases(dre: pd.DataFrame, tratamento_perdas: str = "proxy_pdd") -> pd.DataFrame:
    """Uma linha por (anomes, chave): base nova, carga atual (premissa) e contas auxiliares, em R$ mil.

    `tratamento_perdas` muda só a base nova. A carga atual (PIS/Cofins + ISS de hoje) usa sempre a dedução da
    PDD (proxy_pdd), porque descreve o regime atual e não depende da regra nova."""
    d = dre[dre.relatorio == "rel4"].copy()
    cls = d.conta.map(classificar)
    d["tipo"], d["linha"] = cls.str[0], cls.str[1]
    nao = sorted(set(d.loc[d.tipo == "nao_mapeada", "conta"]))
    if nao:
        raise ValueError(f"contas da DRE fora do de-para: {nao}")
    d["v"] = d.valor_trim / 1000.0

    linhas = []
    for (anomes, chave), g in d.groupby(["anomes", "chave"]):
        motor = pd.concat([
            g[g.tipo == "receita"].assign(tipo="receita", valor=lambda x: x.v),
            # IF.data publica despesa negativa; o motor espera dedução positiva (base = receitas − deduções)
            g[g.tipo == "deducao"].assign(tipo="deducao", valor=lambda x: -x.v),
            g[g.tipo == "vedada"].assign(tipo="deducao", linha="despesas_administrativas", valor=lambda x: -x.v),
        ])[["tipo", "linha", "valor"]].assign(flag="")
        ap = apurar(motor, ANO_MOTOR, aliquota=0.0, tratamento_perdas=tratamento_perdas)
        atual = ap if tratamento_perdas == "proxy_pdd" else apurar(motor, ANO_MOTOR, 0.0, "proxy_pdd")
        tarifas = float(g.loc[g.linha == "tarifas_comissoes", "v"].sum())
        base_pc = atual.receitas - atual.deducoes
        pc, iss = PIS_COFINS * max(base_pc, 0.0), ISS * max(tarifas, 0.0)
        linhas.append({
            "tratamento_perdas": tratamento_perdas, "anomes": anomes, "chave": chave,
            "instituicao": g.instituicao.iat[0],
            "cod_conglomerado": g.cod_conglomerado.iat[0], "is_safra": chave == "safra",
            "receitas": ap.receitas, "deducoes": ap.deducoes, "base_nova": ap.base, "tarifas_comissoes": tarifas,
            "base_iss": ap.base_iss,
            "perdas_credito": float(-g.loc[g.linha == "perdas_credito", "v"].sum()),
            "perda_esperada_tvm": float(-g.loc[g.linha == "perda_esperada_tvm", "v"].sum()),
            "vedadas": float(-g.loc[g.tipo == "vedada", "v"].sum()),
            "a_classificar": float(g.loc[g.tipo == "a_classificar", "v"].sum()),
            "pis_cofins_atual": pc, "iss_atual": iss, "carga_atual": pc + iss, "fonte_carga": FONTE_CARGA,
            "avisos_motor": " | ".join(a for a in ap.avisos if "alíquota" not in a),
        })
    out = pd.DataFrame(linhas).set_index(["anomes", "chave"])  # tratamento_perdas é constante aqui
    out["despesas_tributarias_ifdata"] = -_aux(dre, "despesas_tributarias", "rel4") / 1000.0
    out["resultado_intermediacao"] = _aux(dre, "resultado_intermediacao", "rel4") / 1000.0
    out["carteira_credito"] = _aux(dre, "carteira_credito", "rel1") / 1000.0
    return out.reset_index()


def simular(base: pd.DataFrame) -> pd.DataFrame:
    """Cinco cenários por instituição e trimestre: três de neutralidade (calculada trimestre a trimestre e
    separadamente em cada tratamento de perdas) e dois com a alíquota legal (art. 233). Colunas dos legais:
    `reducao_iss_pp` (§ 10) e `iss_remanescente` (ISS ainda devido no ano, somado ao débito na variação)."""
    if "tratamento_perdas" not in base:
        base = base.assign(tratamento_perdas="proxy_pdd")
    if "base_iss" not in base:
        base = base.assign(base_iss=base.tarifas_comissoes.clip(lower=0).clip(upper=base.base_nova))
    soma = base.groupby(["tratamento_perdas", "anomes"])[["carga_atual", "base_nova"]].transform("sum")
    neutra = soma.carga_atual / soma.base_nova
    saidas = []
    cenarios = [(c, f, None) for c, f in CENARIOS.items()] + [(c, None, a) for c, a in CENARIOS_LEGAIS.items()]
    for cen, fator, ano in cenarios:
        s = base.copy()
        s.insert(0, "cenario", cen)
        s["aliquota_neutra_pct"] = 100 * neutra
        if ano is None:
            s["aliquota_pct"] = 100 * neutra * fator
            s["reducao_iss_pp"] = 0.0
            s["debito"] = s.base_nova * neutra * fator
            s["iss_remanescente"] = 0.0
        else:
            aliq, red = aliquota_legal(ano)
            s["aliquota_pct"] = 100 * aliq
            s["reducao_iss_pp"] = 100 * red
            s["debito"] = s.base_nova * aliq - s.base_iss * red
            s["iss_remanescente"] = ISS * fracao_iss(ano) * s.tarifas_comissoes.clip(lower=0)
        s["variacao_rs"] = s.debito + s.iss_remanescente - s.carga_atual
        s["variacao_pct_resultado_intermediacao"] = 100 * s.variacao_rs / s.resultado_intermediacao.where(
            s.resultado_intermediacao != 0)
        s["efeito_custo_credito_bps"] = 1e4 * s.variacao_rs / s.carteira_credito.where(s.carteira_credito > 0)
        saidas.append(s)
    return pd.concat(saidas, ignore_index=True)


def ranking(sim: pd.DataFrame) -> pd.DataFrame:
    """Acumulado dos trimestres por cenário e instituição, ordenado pela variação de carga (% da carga atual)."""
    g = sim.groupby(["tratamento_perdas", "cenario", "chave", "instituicao", "is_safra"])
    r = g[["base_nova", "debito", "carga_atual", "variacao_rs", "resultado_intermediacao"]].sum()
    r["carteira_media"] = g["carteira_credito"].mean()
    r["trimestres"] = g.size()
    r = r.reset_index()
    r["variacao_carga_pct"] = 100 * r.variacao_rs / r.carga_atual
    r["variacao_pct_resultado_intermediacao"] = 100 * r.variacao_rs / r.resultado_intermediacao
    r["efeito_custo_credito_bps_aa"] = 1e4 * r.variacao_rs / r.carteira_media * 4 / r.trimestres
    pares = r[~r.is_safra].groupby(["tratamento_perdas", "cenario"])["variacao_carga_pct"].median()
    r = r.merge(pares.rename("_med").reset_index(), on=["tratamento_perdas", "cenario"], how="left")
    r["dif_vs_mediana_pares_pp"] = r.variacao_carga_pct - r.pop("_med")
    ordem = {c: i for i, c in enumerate([*TRATAMENTOS_PERDAS, *CENARIOS, *CENARIOS_LEGAIS])}
    r = r.sort_values(["tratamento_perdas", "cenario", "variacao_carga_pct"], ascending=[True, True, False],
                      key=lambda s: s.map(ordem) if s.name in ("cenario", "tratamento_perdas") else s)
    r.insert(2, "posicao", r.groupby(["tratamento_perdas", "cenario"]).cumcount() + 1)
    return r.reset_index(drop=True)


def efeito_prazo(sim: pd.DataFrame, estoque: pd.DataFrame) -> pd.DataFrame:
    """Descasamento de prazo das perdas de crédito, ordem de grandeza.

    Pela DeRE a provisão não deduz (411210002, art. 186) e só a perda efetiva deduz (art. 192, V). Proxy de baixa
    líquida do trimestre = PDD líquida − aumento do estoque de perda esperada (relatório 2 do IF.data). O
    descasamento = (PDD líquida − proxy de baixa) × alíquota neutra (tratamento proxy_pdd) é o tributo antecipado
    no trimestre e recuperado na baixa. Sem trimestre anterior comparável (primeiro da série ou troca de leiaute),
    fica vazio."""
    n = sim[(sim.cenario == "neutralidade") & (sim.tratamento_perdas == "proxy_pdd")]
    e = estoque.assign(aumento_estoque=lambda x: -x.variacao / 1000.0)[["anomes", "chave", "aumento_estoque"]]
    out = n[["anomes", "chave", "instituicao", "is_safra", "perdas_credito", "carga_atual", "aliquota_pct"]].merge(
        e, on=["anomes", "chave"], how="left").rename(columns={"perdas_credito": "pdd_liquida"})
    out["proxy_baixa"] = out.pdd_liquida - out.aumento_estoque
    out["descasamento"] = (out.pdd_liquida - out.proxy_baixa) * out.aliquota_pct / 100
    out["descasamento_pct_carga"] = 100 * out.descasamento / out.carga_atual
    out["natureza"] = "ordem de grandeza"
    return out.drop(columns="carga_atual").sort_values(["anomes", "chave"]).reset_index(drop=True)


def diag_a_classificar(dre: pd.DataFrame) -> pd.DataFrame:
    """Contas que continuam a_classificar, por instituição e trimestre (R$ mil), da maior para a menor em módulo."""
    d = dre[(dre.relatorio == "rel4") & (dre.conta.map(lambda c: classificar(c)[0]) == "a_classificar")]
    out = pd.DataFrame({"instituicao": d.instituicao, "trimestre": d.anomes, "conta": d.conta,
                        "nome_conta": d.conta.map(lambda c: DEPARA["contas"][c]["nome"]),
                        "valor": d.valor_trim / 1000.0})
    return out.reindex(out.valor.abs().sort_values(ascending=False).index).reset_index(drop=True)


def rodar(trimestres: list[str], saida: Path | None = None, **kw) -> tuple[pd.DataFrame, pd.DataFrame]:
    dre = ifdata.dre_trimestral(trimestres, **kw)
    sim = simular(pd.concat([bases(dre, t) for t in TRATAMENTOS_PERDAS], ignore_index=True))
    rk = ranking(sim)
    estoque = ifdata.saldos(trimestres, "rel2", set(DEPARA["auxiliares"]["estoque_provisao"]), **kw)
    prazo = efeito_prazo(sim, estoque)
    from rtclab.fin import reconciliacao
    rec = reconciliacao.reconciliar(sim, reconciliacao.componentes(dre))
    if saida is not None:
        saida.mkdir(parents=True, exist_ok=True)
        rec.round(3).to_csv(saida / "fin_reconciliacao.csv", index=False, float_format="%.3f")
        prazo.round(3).to_csv(saida / "fin_efeito_prazo.csv", index=False, float_format="%.3f")
        diag_a_classificar(dre).round(3).to_csv(saida / "diag_a_classificar.csv", index=False, float_format="%.3f")
        dere.divergencias(DEPARA, dre).round(3).to_csv(saida / "divergencias_dere.csv", index=False,
                                                       float_format="%.3f")
        dere.baixa_confianca(DEPARA, dre).round(3).to_csv(saida / "depara_baixa_confianca.csv", index=False,
                                                          float_format="%.3f")
        sim.round(3).to_csv(saida / "fin_simulacao.csv", index=False, float_format="%.3f")
        rk.round(3).to_csv(saida / "fin_ranking.csv", index=False, float_format="%.3f")
    return sim, rk


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--n", type=int, default=8)
    ap.add_argument("--bronze", type=Path, help="pasta data/bronze/bcb_ifdata do coletor safra_dados")
    ap.add_argument("--sem-rede", action="store_true")
    ap.add_argument("--saida", type=Path, default=ifdata.RAIZ / "saidas")
    a = ap.parse_args()
    tri = ifdata.ultimos_trimestres(a.n)
    sim, rk = rodar(tri, a.saida, bronze=a.bronze, rede=not a.sem_rede)
    n = sim[sim.cenario == "neutralidade"]
    neutra = n.pivot_table(index="anomes", columns="tratamento_perdas", values="aliquota_pct", aggfunc="first")
    print("alíquota neutra por trimestre (%), por tratamento de perdas:")
    print(neutra[list(TRATAMENTOS_PERDAS)].round(3).to_string())
    cols = ["posicao", "instituicao", "variacao_rs", "variacao_carga_pct", "variacao_pct_resultado_intermediacao",
            "efeito_custo_credito_bps_aa"]
    for t in TRATAMENTOS_PERDAS:
        print(f"\nranking, cenário neutralidade, {t} (R$ mil, acumulado de {len(tri)} trimestres):")
        sel = rk[(rk.cenario == "neutralidade") & (rk.tratamento_perdas == t)]
        print(sel[cols].round(3).to_string(index=False))
    print(f"\ngravado em {a.saida}: fin_simulacao.csv, fin_ranking.csv, diag_a_classificar.csv, divergencias_dere.csv, "
          "depara_baixa_confianca.csv, fin_efeito_prazo.csv, fin_reconciliacao.csv")


if __name__ == "__main__":
    main()
