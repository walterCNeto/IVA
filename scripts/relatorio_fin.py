"""Relatório da simulação financeira a partir de saidas/fin_simulacao.csv e saidas/fin_ranking.csv.

Gera:
- saidas/relatorio_financeiras_nominal.md   com os nomes das instituições (fora do git);
- docs/relatorio_financeiras.md             anonimizado (Banco A..J, ordem aleatória com seed fixa);
- docs/img/carga_cenarios.png               variação de carga por banco anonimizado nos 3 cenários.

Uso: python scripts/relatorio_fin.py [--saidas saidas] [--docs docs]
"""
from __future__ import annotations

import argparse
import random
from pathlib import Path

import pandas as pd
import yaml

RAIZ = Path(__file__).resolve().parents[1]
SEED = 2027
CENARIOS = {"neutralidade": "Neutralidade", "neutralidade_mais_10": "Neutralidade +10%",
            "neutralidade_menos_10": "Neutralidade −10%"}
CINZAS = {"neutralidade": "#000000", "neutralidade_mais_10": "#7f7f7f", "neutralidade_menos_10": "#d0d0d0"}
F = "{:.3f}"


def rotulos(chaves: list[str], seed: int = SEED) -> dict[str, str]:
    """chave -> 'Banco X', letras atribuídas numa ordem aleatória reprodutível."""
    ordem = sorted(chaves)
    random.Random(seed).shuffle(ordem)
    return {c: f"Banco {chr(ord('A') + i)}" for i, c in enumerate(ordem)}


def _fmt(x) -> str:
    return "-" if pd.isna(x) else F.format(round(x, 3) + 0.0)


def _tabela(df: pd.DataFrame) -> list[str]:
    cab = "| " + " | ".join(df.columns) + " |"
    sep = "|" + "|".join("---" if df[c].dtype == object else "---:" for c in df.columns) + "|"
    corpo = ["| " + " | ".join(v if isinstance(v, str) else _fmt(v) for v in row) + " |"
             for row in df.itertuples(index=False)]
    return [cab, sep, *corpo]


def premissas() -> list[str]:
    fin = RAIZ / "rtclab" / "fin"
    par = yaml.safe_load((fin / "parametros.yaml").read_text(encoding="utf-8"))
    dep = yaml.safe_load((fin / "depara_ifdata.yaml").read_text(encoding="utf-8"))
    ded = [k for k, v in par["deducoes"].items() if v.get("status") == "a_confirmar"]
    anos = [str(a) for a, v in par["aliquota_total"].items() if v.get("status") == "a_confirmar"]
    art182 = sorted({v["nome"] for v in dep["contas"].values() if v.get("artigo") == "182"})
    acls = sorted({v["nome"] for v in dep["contas"].values() if v["destino"] == "a_classificar"})
    mapeadas = sum(1 for v in dep["contas"].values() if v.get("artigo") == "a_confirmar")
    return [
        "## Premissas e pendências",
        "",
        "Este documento contém itens `a_confirmar` e `premissa assumida`; não serve como relatório externo antes "
        "da conferência com a LC 214/2025 consolidada.",
        "",
        "**Premissa assumida**",
        "",
        "- Carga atual: o IF.data publica só o total de Despesas Tributárias, sem abertura. A carga atual é "
        "PIS/Cofins de 4,65% sobre receitas menos despesas de intermediação (as mesmas linhas da base nova) mais "
        "ISS de 5% sobre tarifas e comissões.",
        "- Neutralidade calibrada entre as 10 instituições da amostra, trimestre a trimestre, e não no sistema "
        "financeiro: a alíquota neutra é a soma da carga atual dividida pela soma da base nova dessas 10 "
        "instituições. Com outra amostra, a alíquota e as variações mudam.",
        "- Os cenários +10% e −10% multiplicam a alíquota neutra por 1,10 e 0,90.",
        "- Efeito no custo do crédito: variação de carga dividida pela carteira de crédito, em pontos-base "
        "anualizados; supõe repasse integral ao tomador e ignora as demais linhas de receita.",
        "- Linhas de resultado líquido (derivativos, ajustes a valor justo, perda esperada, outros resultados de "
        "intermediação) entram pelo valor líquido publicado.",
        "- DRE do IF.data acumulada no semestre; os trimestres de junho e dezembro saem por diferença.",
        "",
        "**A confirmar**",
        "",
        f"- Deduções da base (parametros.yaml): {', '.join(ded)}.",
        f"- Alíquota de IBS+CBS do regime específico, anos {', '.join(anos)} (art. 233): ainda não publicada; "
        "o relatório usa só as alíquotas de cenário.",
        f"- Enquadramento de {mapeadas} contas do de-para IF.data → LC 214/2025 (artigo `a_confirmar`).",
        "- Tratamento como receita pelo valor líquido, com base no art. 182 (decisão de modelagem, redação a "
        f"conferir): {'; '.join(art182)}.",
        f"- Contas `a_classificar`, fora da base até revisão: {'; '.join(acls)}.",
        "- Despesas de pessoal, administrativas e participação nos lucros não deduzem (vedadas).",
    ]


def gerar(sim: pd.DataFrame, rk: pd.DataFrame, nomes: dict[str, str], titulo: str,
          img: str | None = None) -> str:
    sim = sim.assign(banco=sim.chave.map(nomes))
    rk = rk.assign(banco=rk.chave.map(nomes))
    tri = sorted(sim.anomes.astype(str).unique())
    n = sim[sim.cenario == "neutralidade"]
    out = [f"# {titulo}", "",
           f"Simulação do regime específico de serviços financeiros (LC 214/2025, arts. 181 e seguintes; transição "
           f"no art. 233) com a DRE pública do IF.data (BCB) de {len(nomes)} conglomerados bancários, "
           f"trimestres {tri[0]} a {tri[-1]}. Valores em R$ mil, três casas decimais. Gerado por "
           "`scripts/relatorio_fin.py` a partir de `saidas/fin_simulacao.csv` e `saidas/fin_ranking.csv`.", ""]

    aliq = n.groupby(n.anomes.astype(str))["aliquota_pct"].first().rename("alíquota neutra (%)").reset_index()
    out += ["## Alíquota neutra por trimestre", "", *_tabela(aliq.rename(columns={"anomes": "trimestre"})), ""]

    ag = sim.groupby("cenario")[["base_nova", "carga_atual", "debito", "variacao_rs", "carteira_credito"]].sum()
    ag["variacao_carga_pct"] = 100 * ag.variacao_rs / ag.carga_atual
    ag["efeito_bps_aa"] = 1e4 * ag.variacao_rs / (ag.carteira_credito / len(tri)) * 4 / len(tri)
    ag = ag.reindex(list(CENARIOS)).reset_index()
    ag["cenario"] = ag.cenario.map(CENARIOS)
    ag = ag.drop(columns="carteira_credito").rename(columns={
        "cenario": "cenário", "base_nova": "base nova", "carga_atual": "carga atual", "debito": "débito",
        "variacao_rs": "variação", "variacao_carga_pct": "variação (% da carga)",
        "efeito_bps_aa": "custo do crédito (pb a.a.)"})
    out += ["## Agregado do grupo (acumulado dos trimestres)", "", *_tabela(ag), "",
            "No cenário de neutralidade a variação agregada é zero por construção (o resíduo vem do arredondamento a três "
            "casas no CSV); a redistribuição entre os bancos é o que importa.", ""]

    dist = rk.groupby("cenario")["variacao_carga_pct"].describe()[["min", "25%", "50%", "75%", "max"]]
    dist = dist.reindex(list(CENARIOS)).reset_index()
    dist["cenario"] = dist.cenario.map(CENARIOS)
    dist.columns = ["cenário", "mínimo", "p25", "mediana", "p75", "máximo"]
    out += ["## Distribuição da variação de carga (% da carga atual, acumulado)", "", *_tabela(dist), ""]

    pv = rk.pivot_table(index="banco", columns="cenario", values="variacao_carga_pct")[list(CENARIOS)]
    pv.columns = [f"{CENARIOS[c]} (%)" for c in pv.columns]
    ne = rk[rk.cenario == "neutralidade"].set_index("banco")
    pv["variação neutra (R$ mil)"] = ne.variacao_rs
    pv["% do resultado de intermediação"] = ne.variacao_pct_resultado_intermediacao
    pv["custo do crédito (pb a.a.)"] = ne.efeito_custo_credito_bps_aa
    out += ["## Variação de carga por banco", "", *_tabela(pv.sort_index().reset_index()), ""]
    if img:
        out += [f"![Variação de carga por banco nos três cenários]({img})", ""]
    out += premissas()
    return "\n".join(out) + "\n"


def figura(rk: pd.DataFrame, nomes: dict[str, str], destino: Path) -> Path:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    pv = rk.assign(banco=rk.chave.map(nomes)).pivot_table(
        index="banco", columns="cenario", values="variacao_carga_pct")[list(CENARIOS)].sort_index(ascending=False)
    fig, ax = plt.subplots(figsize=(8, 6))
    h = 0.27
    for i, c in enumerate(CENARIOS):
        y = [k + (1 - i) * h for k in range(len(pv))]
        ax.barh(y, pv[c], height=h, color=CINZAS[c], edgecolor="black", linewidth=0.5, label=CENARIOS[c])
    ax.set_yticks(range(len(pv)), pv.index)
    ax.axvline(0, color="black", linewidth=0.8)
    ax.set_xlabel("variação de carga (% da carga atual, acumulado dos trimestres)")
    ax.legend(frameon=False, loc="lower right")
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    fig.tight_layout()
    destino.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(destino, dpi=150)
    plt.close(fig)
    return destino


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--saidas", type=Path, default=RAIZ / "saidas")
    ap.add_argument("--docs", type=Path, default=RAIZ / "docs")
    a = ap.parse_args()
    sim = pd.read_csv(a.saidas / "fin_simulacao.csv", dtype={"anomes": str})
    rk = pd.read_csv(a.saidas / "fin_ranking.csv")

    nominal = dict(rk[["chave", "instituicao"]].drop_duplicates().itertuples(index=False))
    (a.saidas / "relatorio_financeiras_nominal.md").write_text(
        gerar(sim, rk, nominal, "Regime específico financeiro: simulação nominal (uso interno, fora do git)"),
        encoding="utf-8")

    anon = rotulos(list(nominal))
    figura(rk, anon, a.docs / "img" / "carga_cenarios.png")
    (a.docs / "relatorio_financeiras.md").write_text(
        gerar(sim, rk, anon, "Regime específico financeiro: simulação com dados públicos (anonimizada)",
              img="img/carga_cenarios.png"), encoding="utf-8")
    print(f"gravado: {a.saidas / 'relatorio_financeiras_nominal.md'}, {a.docs / 'relatorio_financeiras.md'}, "
          f"{a.docs / 'img' / 'carga_cenarios.png'}")


if __name__ == "__main__":
    main()
