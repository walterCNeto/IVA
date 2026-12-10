"""App Streamlit: simulação do regime específico de serviços financeiros (LC 214/2025) sobre dados agregados.

Lê só dados_publicados/ (agregados do grupo, sem instituição), tests/fixtures (não financeiras) e
rtclab/fin/parametros.yaml. A aba por instituição só existe com IVA_MODO_NOMINAL=1 e saidas/fin_ranking.csv.
"""
from __future__ import annotations

import importlib.util
import json
import os
import sys
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st
import yaml

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))  # o Community Cloud executa a partir da raiz, mas não a põe no sys.path

from app.formatacao import (escalar_reais, fmt_aliquota, fmt_pb, fmt_pct, fmt_reais, fmt_reais_coluna,  # noqa: E402
                            rotulo_unidade)
from rtclab.naofin.cenarios import consolidar  # noqa: E402

PUBLICADOS = RAIZ / "dados_publicados"
FIXTURES = RAIZ / "tests" / "fixtures"
CENARIOS_NAOFIN = RAIZ / "cenarios" / "nao_financeiras"
RANKING = RAIZ / "saidas" / "fin_ranking.csv"
PARAMETROS = RAIZ / "rtclab" / "fin" / "parametros.yaml"
ARTIGO = RAIZ / "artigo"

TRATAMENTOS = {"proxy_pdd": "PDD como proxy (padrão)", "sem_deducao": "Sem dedução de perdas"}
CENARIOS = {"neutralidade": "Neutralidade", "neutralidade_mais_10": "Neutralidade +10%",
            "neutralidade_menos_10": "Neutralidade −10%"}
CINZA = {"escuro": "#222222", "medio": "#7a7a7a", "claro": "#c4c4c4"}
ANOS_LEGAIS = (2027, 2033)   # anos marcados no gráfico do simulador (art. 233, I e VI)
CENARIOS_LEGAIS = {"legal_2027": "2027 (crédito a 11,400%)", "legal_2033_teto": "2033 (crédito a 26,500%)",
                   "legal_2033_cgibs": "2033 (crédito a 27,910%)"}


# ---------- utilidades ----------
def tri(anomes) -> str:
    a = str(anomes)
    return f"{int(a[4:]) // 3}T{a[2:4]}"


def tabela(df: pd.DataFrame, reais=(), pct=(), pct_sinal=(), aliquota=(), pb=(), reais_unidade="mil") -> None:
    """Tabela com números pré-formatados (padrão brasileiro). Colunas monetárias, em R$ mil (ou em R$ se
    reais_unidade="R$"), ganham uma unidade só (a da mediana) indicada no cabeçalho, sem sufixo nos números."""
    df = df.copy()
    for c in reais:
        v = df[c] / 1000 if reais_unidade == "R$" else df[c]
        txt, un = fmt_reais_coluna(v.tolist())
        df[c] = txt
        df = df.rename(columns={c: f"{c} ({rotulo_unidade(un)})"})
    for cols, f in ((pct, fmt_pct), (pct_sinal, lambda x: fmt_pct(x, sinal=True)), (aliquota, fmt_aliquota),
                    (pb, lambda x: fmt_pb(x, sinal=True))):
        for c in cols:
            df[c] = df[c].map(f)
    st.dataframe(df, hide_index=True, width="stretch")


def layout(fig: go.Figure, titulo_y: str, tipo: str = "reais") -> go.Figure:
    """tipo: reais (eixo já reescalado, título com a unidade), pct, pct_sinal ou aliquota (eixo em fração)."""
    fmt = {"reais": ",.1f", "pct": ".0%", "pct_sinal": "+.0%", "aliquota": ".1%"}[tipo]
    fig.update_layout(template="simple_white", height=380, margin=dict(l=10, r=10, t=30, b=10),
                      yaxis_title=titulo_y, legend=dict(orientation="h", y=-0.2), separators=",.")
    fig.update_yaxes(tickformat=fmt, hoverformat=fmt)
    return fig


def frac(serie) -> list:
    """Pontos percentuais -> fração, para os eixos plotly com tickformat em %."""
    return [None if pd.isna(x) else x / 100 for x in serie]


def modo_nominal() -> bool:
    return os.environ.get("IVA_MODO_NOMINAL") == "1" and RANKING.is_file()


@st.cache_data
def carregar_publicados() -> dict[str, pd.DataFrame]:
    return {n: pd.read_csv(PUBLICADOS / f"{n}.csv", dtype={"anomes": str} if n != "distribuicao_variacao" else None)
            for n in ("agregado_fin", "distribuicao_variacao", "efeito_prazo_grupo")}


@st.cache_data
def carregar_aquisicoes() -> pd.DataFrame | None:
    arq = PUBLICADOS / "aquisicoes_subcontas.csv"
    return pd.read_csv(arq, dtype={"conta": str, "cClassTrib": str}) if arq.is_file() else None


@st.cache_data
def carregar_naofin() -> tuple[pd.DataFrame, pd.DataFrame]:
    """(itens por cenário setorial, tabela de lacunas), das respostas gravadas em tests/fixtures."""
    spec = importlib.util.spec_from_file_location("gerar_lacunas_md", RAIZ / "scripts" / "gerar_lacunas_md.py")
    gl = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(gl)
    itens = []
    for resp in sorted(FIXTURES.glob("*.json")):
        op = CENARIOS_NAOFIN / resp.name
        if resp.stem != "lacunas_roadmap" and op.is_file():
            itens += consolidar(resp.stem, json.loads(op.read_text(encoding="utf-8")),
                                json.loads(resp.read_text(encoding="utf-8")))
    lac = []
    op = json.loads((CENARIOS_NAOFIN / "lacunas_roadmap.json").read_text(encoding="utf-8"))
    resposta = json.loads((FIXTURES / "lacunas_roadmap.json").read_text(encoding="utf-8"))
    for l in consolidar("lacunas_roadmap", op, resposta):
        nome, roadmap = gl.ROADMAP[l["item"]]
        lac.append({"categoria": gl.categoria(l), "item": l["item"], "operação": nome, "cClassTrib": l["cClassTrib"],
                    "estado": l["estado"], "erro": l["erro"] or "-", "item do roadmap": roadmap})
    ordem = {"lacuna real": 0, "lacuna de leiaute": 1, "coberto": 2}
    lac = pd.DataFrame(lac).sort_values(["categoria", "item"], key=lambda s: s.map(ordem) if s.name == "categoria" else s)
    return pd.DataFrame(itens), lac.reset_index(drop=True)


@st.cache_data
def carregar_parametros() -> dict:
    return yaml.safe_load(PARAMETROS.read_text(encoding="utf-8"))


def aliquotas_legais() -> pd.DataFrame:
    """Soma IBS+CBS (%) e redução do § 10 (p.p.) por ano, de parametros.yaml (art. 233, redação da LC 227/2026)."""
    tab = carregar_parametros()["aliquota_total"]
    return pd.DataFrame([{"ano": int(a), "aliquota_pct": 100 * v["valor"], "reducao_iss_pp": 100 * v["reducao_iss"],
                          "artigo": v["artigo"], "status": v["status"]} for a, v in tab.items()])


@st.cache_data
def carregar_premissas() -> pd.DataFrame:
    par = carregar_parametros()
    linhas = []

    def add(secao, nome, v):
        linhas.append({"seção": secao, "parâmetro": nome, "artigo": str(v.get("artigo") or "-"),
                       "status": v.get("status") or "-"})
    for k, v in par["fonte_legal"].items():
        add("fonte legal", k, v)
    for k, v in par["receitas"].items():
        add("receita", k, v)
    for k, v in par["deducoes"].items():
        add("dedução", k, v)
    for k, v in par["tratamento_perdas"]["opcoes"].items():
        add("tratamento de perdas", k, v)
    for ano, v in par["aliquota_total"].items():
        nome = f"{ano}: {fmt_aliquota(100 * v['valor'], casas=3)}"
        if v.get("reducao_iss"):
            nome += f" (sujeitos ao ISS: −{fmt_aliquota(100 * v['reducao_iss'], sufixo=False, casas=3)} p.p.)"
        add("alíquota IBS+CBS", nome, v)
    e = par["exclusoes_par9"]
    add("exclusão da base", "IBS/CBS e ISS (opção exclusoes_par9)", e)
    return pd.DataFrame(linhas)


# ---------- abas ----------
def aba_visao_geral() -> None:
    st.subheader("O regime específico de serviços financeiros")
    st.markdown(
        "A LC 214/2025 (Livro I, Título V, Capítulo II, arts. 181 e seguintes) tributa por IBS e CBS os serviços "
        "financeiros prestados por instituições supervisionadas pelo Sistema Financeiro Nacional **sobre a base de "
        "receitas menos as deduções do capítulo** (art. 185), e não por operação e crédito de insumo, como no regime "
        "regular. Entram na base reversões de provisão e recuperações de créditos baixados quando antes deduzidas "
        "(art. 186); despesas fora do art. 192, como pessoal e administrativas, não deduzem (art. 187). A despesa de "
        "captação deduz-se na proporção das receitas de atividades com essa dedução (art. 202).")
    st.markdown(
        "**Alíquotas legais.** A LC 227/2026 deu nova redação ao art. 233 e fixou a soma de IBS e CBS dos serviços "
        "financeiros em **10,850% em 2027 e 2028**, 11,000% em 2029, 11,150% em 2030, 11,300% em 2031, 11,500% em "
        "2032 e **12,500% em 2033** (e daí em diante, art. 189, II). Para os serviços sujeitos ao ISS, a soma cai "
        "2,000 p.p. em 2027 e 2028 e 1,800 a 1,200 p.p. de 2029 a 2032 (§ 10). A base exclui o próprio IBS/CBS e o "
        "ISS (§ 9º). O app compara essas alíquotas com a **alíquota neutra**, a que iguala o débito novo à carga "
        "atual: no tratamento padrão ela fica entre 6,268% e 6,498% por trimestre, bem abaixo da legal.")
    st.markdown(
        "**Crédito das aquisições e reconciliação.** No regime novo o banco toma crédito do IBS/CBS pago nas "
        "aquisições (art. 47). Com as despesas administrativas creditáveis do balancete Cosif (grupo 8.1.7) e a "
        "alíquota efetiva da calculadora da Receita, o crédito eleva a alíquota neutra para 8,184% (crédito a "
        "11,400% em 2027) e 10,557% a 10,778% (crédito a 26,500% ou 27,910% em 2033). Somado às exclusões do § 9º e à "
        "carga atual no teto das Despesas Tributárias, deixa 1,520 p.p. sem explicação em 2027 e, em 2033, uma "
        "neutra de 13,500% a 13,786%, acima dos 12,500% legais: a alíquota legal fica dentro da faixa que o dado "
        "público justifica (`docs/reconciliacao_aliquota.md`). **Resultado principal:** com o crédito, a carga do "
        "grupo sobe 58,061% em 2027 e de 26,935% a 30,401% em 2033. A variação sem o crédito (+86,085% em 2027) é "
        "só o limite superior sem o crédito das aquisições, não uma previsão.")
    st.subheader("Fonte dos dados")
    st.markdown(
        "- DRE trimestral do **IF.data** (Banco Central, relatório 4, conglomerados prudenciais), 8 trimestres, "
        "de 3T24 a 2T26, para 10 conglomerados bancários.\n"
        "- **Só agregados do grupo**: nenhuma instituição é identificada nem aparece em coluna ou tabela.\n"
        "- A **carga atual é premissa assumida**: o IF.data não abre as despesas tributárias; usa-se PIS/Cofins de "
        "4,65% sobre receitas menos despesas de intermediação e ISS de 5% sobre tarifas e comissões.\n"
        "- A neutralidade é calibrada entre as 10 instituições, trimestre a trimestre, e não no sistema financeiro.\n"
        "- Crédito das aquisições: **balancete Cosif** (BCB, documento 4060), despesas administrativas por subconta; "
        "até 4T24 só o total do grupo, aberto pela composição média de 2025-2026. 100% dos fornecedores no regime "
        "regular (sensibilidade de 70%).\n"
        "- Os dados estão em **R$ mil** e são exibidos na maior unidade que deixa o número entre 1 e 999 (mi, bi, tri); nas tabelas, uma unidade por coluna, indicada no cabeçalho. Os resultados são cenários, não projeção.")
    st.subheader("Artigo")
    pdfs = sorted(ARTIGO.glob("*.pdf")) if ARTIGO.is_dir() else []
    if pdfs:
        for p in pdfs:
            st.download_button(f"Baixar o artigo (PDF): {p.name}", p.read_bytes(), file_name=p.name,
                               mime="application/pdf")
    else:
        st.info("O PDF do artigo ainda não foi incluído na pasta `artigo/` do repositório.")


def aba_simulador(d: dict[str, pd.DataFrame]) -> None:
    st.subheader("Simulador financeiro (agregado das 10 instituições)")
    c1, c2, c3 = st.columns(3)
    aliq = c1.slider("Alíquota IBS+CBS (%)", 0.0, 15.0, 6.4, 0.05, key="sim_aliquota")
    trat = c2.selectbox("Tratamento das perdas", list(TRATAMENTOS), format_func=TRATAMENTOS.get, key="sim_tratamento")
    parcela = c3.slider("Parcela da conta 141857 tratada como regime geral (%)", 0, 100, 0, key="sim_parcela",
                        help="Outras Rendas de Prestação de Serviços: parte pode ser serviço não financeiro (art. 183). "
                             "A parcela sai da base do regime específico; o débito dela no regime geral não é modelado.")
    a = d["agregado_fin"]
    a = a[(a.cenario == "neutralidade") & (a.tratamento_perdas == trat)].sort_values("anomes")  # base não depende do cenário
    r = pd.DataFrame({"trimestre": a.anomes.map(tri)})
    r["base de cálculo"] = (a.base_nova - parcela / 100 * a.receita_141857).to_numpy()
    r["débito"] = r["base de cálculo"] * aliq / 100
    r["carga atual"] = a.carga_atual.to_numpy()
    r["variação"] = r["débito"] - r["carga atual"]
    r["variação (% da carga)"] = 100 * r["variação"] / r["carga atual"]
    r["alíquota neutra (%)"] = 100 * r["carga atual"] / r["base de cálculo"]
    total = {"trimestre": "Total"}
    for c in ("base de cálculo", "débito", "carga atual", "variação"):
        total[c] = r[c].sum()
    total["variação (% da carga)"] = 100 * total["variação"] / total["carga atual"]
    total["alíquota neutra (%)"] = 100 * total["carga atual"] / total["base de cálculo"]
    tot = pd.DataFrame([total])

    m1, m2, m3 = st.columns(3)
    m1.metric("Variação de carga no período", fmt_reais(total["variação"]))
    m2.metric("Variação (% da carga atual)", fmt_pct(total["variação (% da carga)"], sinal=True))
    m3.metric("Alíquota neutra no período", fmt_aliquota(total["alíquota neutra (%)"]))

    f = go.Figure()
    esc, un = escalar_reais(r["carga atual"].tolist() + r["débito"].tolist())
    n = len(r)
    for y, nome, cor, v in ((esc[:n], "Carga atual (premissa)", CINZA["claro"], r["carga atual"]),
                            (esc[n:], "Débito no regime específico", CINZA["escuro"], r["débito"])):
        f.add_bar(x=r.trimestre, y=y, name=nome, marker_color=cor, hovertext=[fmt_reais(x) for x in v],
                  hoverinfo="text+name")
    f.update_layout(barmode="group")
    st.plotly_chart(layout(f, rotulo_unidade(un)), width="stretch")
    g = go.Figure()
    g.add_scatter(x=r.trimestre, y=frac(r["alíquota neutra (%)"]), name="Alíquota neutra", mode="lines+markers",
                  line=dict(color=CINZA["escuro"]), hovertext=r["alíquota neutra (%)"].map(fmt_aliquota),
                  hoverinfo="text+name")
    g.add_hline(y=aliq / 100, line=dict(color=CINZA["medio"], dash="dash"),
                annotation_text=f"alíquota escolhida: {fmt_aliquota(aliq)}")
    leg = aliquotas_legais().set_index("ano")
    for ano, pos in zip(ANOS_LEGAIS, ("top left", "bottom left")):
        v = leg.loc[ano, "aliquota_pct"]
        g.add_hline(y=v / 100, line=dict(color=CINZA["escuro"], dash="dot", width=1.5),
                    annotation_text=f"alíquota legal {ano} (art. 233): {fmt_aliquota(v, casas=3)}",
                    annotation_position=pos)
    st.plotly_chart(layout(g, "alíquota (%)", "aliquota"), width="stretch")
    st.caption("Linhas pontilhadas: soma legal de IBS+CBS (LC 214/2025, art. 233, redação da LC 227/2026). Em 2027 os "
               "serviços sujeitos ao ISS (tarifas) têm 2,000 p.p. a menos (§ 10) e o ISS continua devido; em 2033 não "
               "há redução. O controle de alíquota aplica uma alíquota única a toda a base, sem o § 10 e sem crédito.")
    legal = d["agregado_fin"]
    legal = legal[legal.cenario.isin(list(CENARIOS_LEGAIS)) & (legal.tratamento_perdas == trat)]
    if not legal.empty:
        lg = legal.groupby("cenario")[["debito", "iss_remanescente", "credito_aquisicoes", "carga_atual",
                                       "variacao_rs", "variacao_sem_credito_rs"]].sum().reindex(list(CENARIOS_LEGAIS))
        c = st.columns(len(lg))
        for col, (cen, row) in zip(c, lg.iterrows()):
            col.metric(f"Variação com crédito, {CENARIOS_LEGAIS[cen]}", fmt_reais(row.variacao_rs),
                       fmt_pct(100 * row.variacao_rs / row.carga_atual, sinal=True), delta_color="off")
            col.caption(f"crédito das aquisições: {fmt_reais(row.credito_aquisicoes)}; limite superior sem o crédito "
                        f"das aquisições: {fmt_pct(100 * row.variacao_sem_credito_rs / row.carga_atual, sinal=True)}")
    tabela(pd.concat([r, tot], ignore_index=True), reais=["base de cálculo", "débito", "carga atual", "variação"],
           pct_sinal=["variação (% da carga)"], aliquota=["alíquota neutra (%)"])
    st.caption("Valores monetários na unidade indicada em cada coluna. Variação = débito − carga atual. A conta 141857 só existe no leiaute da Res. CMN "
               "4.966 (desde 2025); antes disso a parcela não altera a base.")


def aba_sensibilidade(d: dict[str, pd.DataFrame]) -> None:
    st.subheader("Sensibilidade ao tratamento das perdas de crédito")
    st.markdown("`proxy_pdd` deduz a despesa líquida de PDD do IF.data no lugar da perda efetiva (premissa assumida); "
                "`sem_deducao` não deduz perda de crédito nem perda esperada de TVM e dá o teto da base. A alíquota "
                "neutra é recalculada em cada tratamento; a carga atual é a mesma.")
    a = d["agregado_fin"]
    n = a[a.cenario == "neutralidade"]
    f = go.Figure()
    for t, cor, tr in (("proxy_pdd", CINZA["escuro"], "solid"), ("sem_deducao", CINZA["medio"], "dash")):
        s = n[n.tratamento_perdas == t].sort_values("anomes")
        f.add_scatter(x=s.anomes.map(tri), y=frac(s.aliquota_neutra_pct), name=TRATAMENTOS[t], mode="lines+markers",
                      line=dict(color=cor, dash=tr), hovertext=s.aliquota_neutra_pct.map(fmt_aliquota),
                      hoverinfo="text+name")
    st.markdown("**Alíquota neutra por trimestre (%)**")
    st.plotly_chart(layout(f, "alíquota (%)", "aliquota"), width="stretch")
    p = n.pivot_table(index="anomes", columns="tratamento_perdas", values="aliquota_neutra_pct").reset_index()
    p.insert(0, "trimestre", p.pop("anomes").map(tri))
    p["diferença (pb)"] = 100 * (p.sem_deducao - p.proxy_pdd)
    tabela(p.rename(columns={"proxy_pdd": "PDD como proxy (%)", "sem_deducao": "sem dedução (%)"}),
           aliquota=["PDD como proxy (%)", "sem dedução (%)"], pb=["diferença (pb)"])

    st.markdown("**Distribuição da variação de carga entre as instituições (% da carga atual, acumulado)**")
    cen = st.radio("Cenário", list(CENARIOS), format_func=CENARIOS.get, horizontal=True, key="sens_cenario")
    dist = d["distribuicao_variacao"]
    dist = dist[dist.cenario == cen]
    b = go.Figure()
    for t, cor in (("proxy_pdd", CINZA["medio"]), ("sem_deducao", CINZA["claro"])):
        s = dist[dist.tratamento_perdas == t].iloc[0]
        b.add_trace(go.Box(name=TRATAMENTOS[t], q1=[s.q1 / 100], median=[s.mediana / 100], q3=[s.q3 / 100],
                           lowerfence=[s.minimo / 100], upperfence=[s.maximo / 100], x=[TRATAMENTOS[t]], fillcolor=cor, line=dict(color=CINZA["escuro"]),
                           hoverinfo="y"))
    b.add_hline(y=0, line=dict(color=CINZA["medio"], dash="dot"))
    b.update_layout(showlegend=False)
    st.plotly_chart(layout(b, "variação (% da carga atual)", "pct_sinal"), width="stretch")
    out = dist.assign(tratamento=dist.tratamento_perdas.map(TRATAMENTOS))
    tabela(out[["tratamento", "minimo", "q1", "mediana", "q3", "maximo"]].rename(
        columns={"minimo": "mínimo", "maximo": "máximo"}), pct_sinal=["mínimo", "q1", "mediana", "q3", "máximo"])


def aba_prazo(d: dict[str, pd.DataFrame]) -> None:
    st.subheader("Efeito de prazo: provisão × perda efetiva")
    st.markdown(
        "Pela DeRE, a provisão para perdas **não deduz** da base (código 411210002, art. 186); só a **perda efetiva** "
        "deduz (art. 192, V). A Resolução CMN 4.966, em vigor desde 2025, passou a exigir provisão por **perda "
        "esperada**, constituída antes da baixa: a instituição reconhece a despesa antes de poder deduzi-la e "
        "paga mais tributo no intervalo, recuperado quando o crédito é baixado.")
    st.markdown("Ordem de grandeza: tributo antecipado = (PDD líquida − proxy de baixa) × alíquota neutra, com proxy de "
                "baixa = PDD líquida − aumento do estoque de perda esperada (IF.data, relatório 2). Trimestre sem "
                "comparável no trimestre anterior (troca de leiaute) fica vazio.")
    p = d["efeito_prazo_grupo"].sort_values("anomes")
    ok = p.dropna(subset=["descasamento"])
    m1, m2 = st.columns(2)
    m1.metric("Tributo antecipado no período", fmt_reais(ok.descasamento.sum()))
    m2.metric("% da carga atual (trimestres com dado)", fmt_pct(100 * ok.descasamento.sum() / ok.carga_atual.sum()))
    esc, un = escalar_reais(p.descasamento.tolist())
    f = go.Figure(go.Bar(x=p.anomes.map(tri), y=esc, marker_color=CINZA["escuro"],
                         hovertext=[fmt_reais(x) for x in p.descasamento], hoverinfo="text"))
    st.plotly_chart(layout(f, rotulo_unidade(un)), width="stretch")
    t = p.assign(trimestre=p.anomes.map(tri))[["trimestre", "pdd_liquida", "aumento_estoque", "proxy_baixa",
                                               "descasamento", "descasamento_pct_carga"]]
    tabela(t.rename(columns={"pdd_liquida": "PDD líquida", "aumento_estoque": "aumento do estoque",
                             "proxy_baixa": "proxy de baixa", "descasamento": "tributo antecipado",
                             "descasamento_pct_carga": "% da carga atual"}),
           reais=["PDD líquida", "aumento do estoque", "proxy de baixa", "tributo antecipado"],
           pct=["% da carga atual"])


def aba_naofin() -> None:
    st.subheader("Não financeiras: calculadora oficial (regime regular)")
    itens, lac = carregar_naofin()
    st.markdown("Respostas gravadas da calculadora da Receita Federal/Serpro em `tests/fixtures`, por cenário setorial. "
                "Carga efetiva = (CBS + IBS) / base de cálculo dos itens calculados.")
    g = itens.groupby("cenario")[["vBC", "vCBS", "vIBS"]].sum()
    g["carga efetiva"] = (g.vCBS + g.vIBS) / g.vBC.where(g.vBC > 0)
    g = g.dropna().reset_index()
    f = go.Figure(go.Bar(x=g.cenario, y=g["carga efetiva"], marker_color=CINZA["medio"],
                         hovertext=[fmt_aliquota(100 * x) for x in g["carga efetiva"]], hoverinfo="text"))
    st.plotly_chart(layout(f, "carga efetiva (%)", "aliquota"), width="stretch")
    tabela(g.assign(**{"carga efetiva (%)": 100 * g["carga efetiva"]}).drop(columns="carga efetiva")
           .rename(columns={"cenario": "cenário", "vBC": "base", "vCBS": "CBS", "vIBS": "IBS"}),
           reais=["base", "CBS", "IBS"], aliquota=["carga efetiva (%)"], reais_unidade="R$")
    st.subheader("Lacunas da calculadora frente ao roadmap")
    cats = st.multiselect("Categoria", ["lacuna real", "lacuna de leiaute", "coberto"],
                          default=["lacuna real", "lacuna de leiaute", "coberto"], key="naofin_cat")
    tabela(lac[lac.categoria.isin(cats)])
    st.caption("Lacuna real: tratamento não implementado ou dependente de norma não publicada. Lacuna de leiaute: o "
               "cálculo roda, mas o tratamento não tem campo ou cClassTrib. Coberto: o cálculo roda com o tratamento "
               "do item.")


def aba_premissas() -> None:
    st.subheader("Alíquotas legais do regime específico (LC 214/2025, art. 233, redação da LC 227/2026)")
    leg = aliquotas_legais()
    tabela(pd.DataFrame({
        "ano": leg.ano.astype(str),
        "soma IBS+CBS": leg.aliquota_pct.map(lambda x: fmt_aliquota(x, casas=3)),
        "redução § 10, sujeitos ao ISS (p.p.)": leg.reducao_iss_pp.map(lambda x: fmt_aliquota(x, sufixo=False, casas=3)),
        "soma nos sujeitos ao ISS": (leg.aliquota_pct - leg.reducao_iss_pp).map(lambda x: fmt_aliquota(x, casas=3)),
        "artigo": leg.artigo, "status": leg.status}))
    st.caption("De 2034 em diante vale a alíquota de 2033 (art. 189, II). A base exclui o próprio IBS/CBS e o ISS "
               "(art. 233, § 9º); no motor, opção `exclusoes_par9`. Os cenários publicados usam a base sem o § 9º; "
               "o efeito está em `docs/reconciliacao_aliquota.md`.")
    st.subheader("Crédito sobre aquisições (`aquisicoes_depara.yaml`)")
    sub = carregar_aquisicoes()
    if sub is not None:
        sub = sub.copy()
        tabela(pd.DataFrame({
            "subconta Cosif": sub.nome_conta.str.replace("(-) DESPESAS DE ", "", regex=False).str.lower(),
            "creditável": sub.creditavel.map({True: "sim", False: "não"}), "cClassTrib": sub.cClassTrib.fillna(""),
            "confiança": sub.confianca, "despesa do período": sub.despesa,
            "alíquota 2027": sub.aliquota_2027_pct.map(lambda x: fmt_aliquota(x, casas=3)),
            "alíquota 2033 (teto)": sub.aliquota_2033_teto_pct.map(lambda x: fmt_aliquota(x, casas=3)),
            "alíquota 2033 (CGIBS)": sub.aliquota_2033_cgibs_pct.map(lambda x: fmt_aliquota(x, casas=3))}),
            reais=["despesa do período"])
    st.caption("Alíquotas do crédito (premissas assumidas): 2027 = CBS de referência de 11,300% (estimativa do TCU, a "
               "substituir pela resolução do Senado) + IBS de 0,100%; 2033 = 26,500% (teto da LC 214) ou 27,910% "
               "(estimativa do CGIBS). Alíquota efetiva e reduções (aluguéis, honorários, viagens) pela calculadora da "
               "Receita. 100% dos fornecedores no regime regular, sensibilidade de 70%. Pessoal, tributos, seguros, "
               "serviços do sistema financeiro e outras despesas sem composição ficam fora; depreciação também.")
    st.subheader("Premissas e base legal (`parametros.yaml`)")
    p = carregar_premissas()
    status = st.multiselect("Status", sorted(p.status.unique()), default=sorted(p.status.unique()), key="prem_status")
    tabela(p[p.status.isin(status)])
    st.caption("`a_confirmar`: sem base legal conferida; não use em relatório externo. `premissa_assumida`: escolha "
               "metodológica explícita.")


def aba_nominal() -> None:
    st.subheader("Por instituição (modo nominal, uso interno)")
    rk = pd.read_csv(RANKING)
    c1, c2 = st.columns(2)
    trat = c1.selectbox("Tratamento das perdas", list(TRATAMENTOS), format_func=TRATAMENTOS.get, key="nom_trat")
    cen = c2.selectbox("Cenário", list(CENARIOS), format_func=CENARIOS.get, key="nom_cen")
    s = rk[(rk.tratamento_perdas == trat) & (rk.cenario == cen)].sort_values("variacao_carga_pct", ascending=False)
    f = go.Figure(go.Bar(x=s.instituicao, y=frac(s.variacao_carga_pct), hovertext=s.variacao_carga_pct.map(
        lambda x: fmt_pct(x, sinal=True)), hoverinfo="text",
        marker_color=[CINZA["escuro"] if x else CINZA["claro"] for x in s.is_safra]))
    st.plotly_chart(layout(f, "variação de carga (% da carga atual)", "pct_sinal"), width="stretch")
    t = s[["posicao", "instituicao", "base_nova", "debito", "carga_atual", "variacao_rs", "variacao_carga_pct",
           "dif_vs_mediana_pares_pp"]].rename(columns={"variacao_rs": "variação", "variacao_carga_pct": "variação (%)",
                                                        "dif_vs_mediana_pares_pp": "dif. vs. mediana dos pares (p.p.)"})
    t["dif. vs. mediana dos pares (p.p.)"] = t["dif. vs. mediana dos pares (p.p.)"].map(
        lambda x: fmt_pct(x, sinal=True, sufixo=False))
    tabela(t, reais=["base_nova", "debito", "carga_atual", "variação"], pct_sinal=["variação (%)"])


def main() -> None:
    st.set_page_config(page_title="IVA: regime específico financeiro", layout="wide")
    st.title("Regime específico de serviços financeiros: simulação agregada")
    d = carregar_publicados()
    nomes = ["Visão geral", "Simulador financeiro", "Sensibilidade", "Efeito de prazo", "Não financeiras", "Premissas"]
    if modo_nominal():
        nomes.append("Por instituição")
    abas = st.tabs(nomes)
    with abas[0]:
        aba_visao_geral()
    with abas[1]:
        aba_simulador(d)
    with abas[2]:
        aba_sensibilidade(d)
    with abas[3]:
        aba_prazo(d)
    with abas[4]:
        aba_naofin()
    with abas[5]:
        aba_premissas()
    if len(abas) > 6:
        with abas[6]:
            aba_nominal()


main()
