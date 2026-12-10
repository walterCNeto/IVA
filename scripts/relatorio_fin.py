"""Relatório da simulação financeira a partir de saidas/fin_simulacao.csv e saidas/fin_ranking.csv.

Gera:
- saidas/relatorio_financeiras_nominal.md   com os nomes das instituições (fora do git);
- docs/relatorio_financeiras.md             só agregados: grupo, distribuição da variação e alíquota neutra;
- docs/img/carga_cenarios.png               distribuição da variação de carga nos 3 cenários (sem bancos).

Uso: python scripts/relatorio_fin.py [--saidas saidas] [--docs docs]
"""
from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd
import yaml

RAIZ = Path(__file__).resolve().parents[1]
CENARIOS = {"neutralidade": "Neutralidade", "neutralidade_mais_10": "Neutralidade +10%",
            "neutralidade_menos_10": "Neutralidade −10%"}
F = "{:.3f}"
PADRAO = "proxy_pdd"
TRATAMENTOS = {"proxy_pdd": "PDD como proxy (padrão)", "sem_deducao": "sem dedução de perdas"}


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
    acls = sorted({v["nome"] for v in dep["contas"].values() if v["destino"] == "a_classificar"})
    base = [f"{k}: art. {v['artigo']}" if v["artigo"][0].isdigit() else f"{k}: {v['artigo']}"
            for k, v in par["deducoes"].items() if v.get("status") == "confirmado"]
    from rtclab.fin import dere  # import local: o script roda fora do pacote
    div = dere.divergencias(dep)
    return [
        "## Premissas e pendências",
        "",
        "A alíquota do regime específico ainda não foi publicada e a carga atual é estimada por premissa; os "
        "números são cenários, não projeção.",
        "",
        "**Base legal usada (confirmada)**",
        "",
        "- Base de cálculo: LC 214/2025, art. 185; reversões e recuperações: art. 186; vedação de outras despesas: "
        "art. 187; câmbio e demais resultados de intermediação pelo valor líquido: arts. 182 e 192; derivativos e "
        "variação cambial na base: Decreto 12.955/2026, art. 286, §§ 5º e 7º; perdas no recebimento de créditos: "
        "art. 192, V, e Decreto 12.955/2026, art. 286, V.",
        f"- Deduções: {'; '.join(base)}.",
        "- Rateio da despesa de captação (art. 202): deduz-se a parcela proporcional às receitas das atividades com "
        "dedução de captação prevista (crédito, câmbio, TVM e derivativos, arrendamento, demais resultados de "
        "intermediação); tarifas e comissões ficam fora do numerador.",
        "",
        "**Premissa assumida**",
        "",
        "- Carga atual: o IF.data publica só o total de Despesas Tributárias, sem abertura. A carga atual é "
        "PIS/Cofins de 4,65% sobre receitas menos despesas de intermediação mais ISS de 5% sobre tarifas e comissões.",
        "- Neutralidade calibrada entre as 10 instituições da amostra, trimestre a trimestre, e não no sistema "
        "financeiro: a alíquota neutra é a soma da carga atual dividida pela soma da base nova dessas 10 "
        "instituições. Com outra amostra, a alíquota e as variações mudam.",
        "- Os cenários +10% e −10% multiplicam a alíquota neutra por 1,10 e 0,90.",
        "- \"Outras Receitas\" operacionais ficam fora da base: não são serviço financeiro.",
        "- O rateio do art. 202 usa as receitas positivas de cada natureza no trimestre (linhas pelo valor líquido "
        "negativas não entram na proporção).",
        "- Perdas de crédito (tratamento padrão `proxy_pdd`): a despesa líquida de PDD do IF.data substitui as "
        "baixas menos recuperações, que não são publicadas; arts. 186 e 192, V. O tratamento `sem_deducao` "
        "(teto da base) vai na seção de sensibilidade.",
        "- Despesas Tributárias ficam fora da base: a dedução do art. 12, §2º, só vale na transição (2027-2032, "
        "coexistência com ISS), e a simulação compara o regime pleno com o atual (divergência com a DeRE "
        "marcada como justificada).",
        "- Efeito no custo do crédito: variação de carga dividida pela carteira de crédito, em pontos-base "
        "anualizados; supõe repasse integral ao tomador.",
        "- DRE do IF.data acumulada no semestre; os trimestres de junho e dezembro saem por diferença.",
        "",
        "**A confirmar**",
        "",
        f"- Alíquota de IBS+CBS do regime específico, anos {', '.join(anos)} (art. 233).",
        *([f"- Deduções sem base legal conferida, não usadas nesta simulação: {', '.join(ded)}."] if ded else []),
        f"- Contas `a_classificar`, fora da base até revisão: {'; '.join(acls)}.",
        f"- {(div.situacao == 'aberta').sum()} contas do IF.data com tratamento divergente do código da DeRE "
        f"(Anexo I, Tabela 11) ainda em aberto, e {(div.situacao == 'justificada').sum()} justificadas; a principal "
        "em aberto é a perda esperada/provisão, tratada pela premissa `proxy_pdd` e pela sensibilidade "
        "`sem_deducao`. Lista em `saidas/divergencias_dere.csv`; mapeamentos de baixa confiança em "
        "`saidas/depara_baixa_confianca.csv`.",
    ]


def _com_tratamento(df: pd.DataFrame) -> pd.DataFrame:
    return df if "tratamento_perdas" in df else df.assign(tratamento_perdas=PADRAO)


def sensibilidade(sim: pd.DataFrame, rk: pd.DataFrame, nomes: dict[str, str] | None) -> list[str]:
    """Compara os tratamentos de perdas: alíquota neutra, distribuição da variação e, com nomes, posição por banco."""
    trats = [t for t in TRATAMENTOS if t in set(sim.tratamento_perdas)]
    if len(trats) < 2:
        return []
    out = ["## Sensibilidade: tratamento das perdas de crédito", "",
           "A DeRE não admite a dedução de provisão (código 411210002, art. 186), só da perda efetiva (art. 192, V), "
           "que o IF.data não publica. `PDD como proxy` deduz a despesa líquida de PDD no lugar de baixas menos "
           "recuperações (premissa assumida); `sem dedução de perdas` não deduz perda de crédito e dá o teto da base. "
           "A alíquota neutra é recalculada em cada tratamento; a carga atual é a mesma nos dois.", ""]
    n = sim[sim.cenario == "neutralidade"]
    al = n.pivot_table(index="anomes", columns="tratamento_perdas", values="aliquota_pct", aggfunc="first")[trats]
    al.columns = [f"{TRATAMENTOS[t]} (%)" for t in trats]
    al["diferença (p.p.)"] = al.iloc[:, 1] - al.iloc[:, 0]
    al.index = al.index.astype(str)
    out += ["### Alíquota neutra por trimestre", "", *_tabela(al.rename_axis("trimestre").reset_index()), ""]

    d = rk.groupby(["tratamento_perdas", "cenario"])["variacao_carga_pct"].describe()[["min", "25%", "50%", "75%", "max"]]
    d = d.reset_index()
    d = d.assign(_t=d.tratamento_perdas.map({t: i for i, t in enumerate(trats)}),
                 _c=d.cenario.map({c: i for i, c in enumerate(CENARIOS)})).sort_values(["_t", "_c"])
    d = d.drop(columns=["_t", "_c"])
    d["tratamento_perdas"] = d.tratamento_perdas.map(TRATAMENTOS)
    d["cenario"] = d.cenario.map(CENARIOS)
    d.columns = ["tratamento", "cenário", "mínimo", "p25", "mediana", "p75", "máximo"]
    out += ["### Distribuição da variação de carga (% da carga atual, acumulado)", "", *_tabela(d), ""]

    if nomes:
        rn = rk[rk.cenario == "neutralidade"].assign(banco=lambda x: x.chave.map(nomes))
        pos = rn.pivot_table(index="banco", columns="tratamento_perdas", values="posicao")[trats].astype(int)
        var = rn.pivot_table(index="banco", columns="tratamento_perdas", values="variacao_carga_pct")[trats]
        t = pd.DataFrame({f"posição, {TRATAMENTOS[trats[0]]}": pos[trats[0]].astype(str),
                          f"posição, {TRATAMENTOS[trats[1]]}": pos[trats[1]].astype(str),
                          "mudança de posição": (pos[trats[0]] - pos[trats[1]]).map(lambda x: f"{x:+d}"),
                          f"variação, {TRATAMENTOS[trats[0]]} (%)": var[trats[0]],
                          f"variação, {TRATAMENTOS[trats[1]]} (%)": var[trats[1]]})
        t = t.sort_values(f"posição, {TRATAMENTOS[trats[0]]}", key=lambda x: x.astype(int))
        out += ["### Posição de cada banco por tratamento (cenário neutralidade)", "",
                "Posição 1 = maior aumento de carga. Mudança positiva = o banco sobe no ranking de aumento de carga "
                "ao passar para o tratamento sem dedução.", "", *_tabela(t.rename_axis("banco").reset_index()), ""]
    return out


def gerar(sim: pd.DataFrame, rk: pd.DataFrame, nomes: dict[str, str] | None, titulo: str,
          img: str | None = None) -> str:
    """Com `nomes` (chave -> nome), inclui a tabela por instituição; sem, só agregados e distribuição."""
    n_inst = rk.chave.nunique()
    tri = sorted(sim.anomes.astype(str).unique())
    sim_all, rk_all = _com_tratamento(sim), _com_tratamento(rk)
    sim, rk = sim_all[sim_all.tratamento_perdas == PADRAO], rk_all[rk_all.tratamento_perdas == PADRAO]
    n = sim[sim.cenario == "neutralidade"]
    out = [f"# {titulo}", "",
           f"Simulação do regime específico de serviços financeiros (LC 214/2025, arts. 181 e seguintes; transição "
           f"no art. 233) com a DRE pública do IF.data (BCB) de {n_inst} conglomerados bancários, "
           f"trimestres {tri[0]} a {tri[-1]}. Valores em R$ mil, três casas decimais. As seções principais usam o "
           "tratamento padrão das perdas de crédito (PDD como proxy); a última seção de resultados compara com o "
           "tratamento sem dedução. Gerado por `scripts/relatorio_fin.py` a partir de `saidas/fin_simulacao.csv` e "
           "`saidas/fin_ranking.csv`.", ""]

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

    if nomes:
        rk = rk.assign(banco=rk.chave.map(nomes))
        pv = rk.pivot_table(index="banco", columns="cenario", values="variacao_carga_pct")[list(CENARIOS)]
        pv.columns = [f"{CENARIOS[c]} (%)" for c in pv.columns]
        ne = rk[rk.cenario == "neutralidade"].set_index("banco")
        pv["variação neutra (R$ mil)"] = ne.variacao_rs
        pv["% do resultado de intermediação"] = ne.variacao_pct_resultado_intermediacao
        pv["custo do crédito (pb a.a.)"] = ne.efeito_custo_credito_bps_aa
        out += ["## Variação de carga por banco", "", *_tabela(pv.sort_index().reset_index()), ""]
    if img:
        out += [f"![Distribuição da variação de carga nos três cenários]({img})", ""]
    out += sensibilidade(sim_all, rk_all, nomes)
    out += premissas()
    return "\n".join(out) + "\n"


def figura(rk: pd.DataFrame, destino: Path) -> Path:
    """Distribuição (mínimo, quartis, máximo) da variação de carga por cenário, sem identificar bancos."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    rk = _com_tratamento(rk)
    rk = rk[rk.tratamento_perdas == PADRAO]
    dados = [rk.loc[rk.cenario == c, "variacao_carga_pct"].to_numpy() for c in CENARIOS]
    fig, ax = plt.subplots(figsize=(7, 4.5))
    ax.boxplot(dados, labels=list(CENARIOS.values()), whis=(0, 100), widths=0.5, patch_artist=True,
               boxprops={"facecolor": "#d9d9d9", "edgecolor": "black"}, medianprops={"color": "black", "linewidth": 2},
               whiskerprops={"color": "black"}, capprops={"color": "black"})
    ax.axhline(0, color="black", linewidth=0.8, linestyle=":")
    ax.set_ylabel("variação de carga (% da carga atual, acumulado)")
    ax.set_title("Caixa: quartis; linha: mediana; hastes: mínimo e máximo", fontsize=9)
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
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

    figura(rk, a.docs / "img" / "carga_cenarios.png")
    (a.docs / "relatorio_financeiras.md").write_text(
        gerar(sim, rk, None, "Regime específico financeiro: simulação com dados públicos (agregada)",
              img="img/carga_cenarios.png"), encoding="utf-8")
    print(f"gravado: {a.saidas / 'relatorio_financeiras_nominal.md'}, {a.docs / 'relatorio_financeiras.md'}, "
          f"{a.docs / 'img' / 'carga_cenarios.png'}")


if __name__ == "__main__":
    main()
