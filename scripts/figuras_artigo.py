"""Figuras e tabelas do artigo (artigo/figuras, artigo/tabelas) a partir de dados_publicados/, em tons de cinza.

Só agregados do grupo e a distribuição da variação de carga entre as instituições (mín, quartis, máx); nenhum
dado por instituição. Números com três casas decimais, separador decimal vírgula, valores em R$ mil.
Também grava artigo/tabelas/numeros.tex com as macros citadas no texto, para o texto e as tabelas não divergirem.

Uso: python scripts/figuras_artigo.py [--dados dados_publicados] [--artigo artigo]
"""
from __future__ import annotations

import argparse
import csv
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402
import yaml  # noqa: E402

RAIZ = Path(__file__).resolve().parents[1]
CENARIOS = {"neutralidade": "Neutralidade", "neutralidade_mais_10": "Neutralidade $+10\\%$",
            "neutralidade_menos_10": "Neutralidade $-10\\%$"}
CENARIOS_TXT = {"neutralidade": "Neutralidade", "neutralidade_mais_10": "Neutralidade +10%",
                "neutralidade_menos_10": "Neutralidade −10%"}
TRATAMENTOS = {"proxy_pdd": "PDD como \\textit{proxy}", "sem_deducao": "Sem dedução"}
TRATAMENTOS_TXT = {"proxy_pdd": "PDD como proxy", "sem_deducao": "Sem dedução de perdas"}
DESTINOS = {"intermediacao_credito": "receita: crédito", "arrendamento_financeiro": "receita: arrendamento",
            "tvm_derivativos": "receita: TVM e derivativos", "outros_resultados_intermediacao":
            "receita: câmbio e outros (líquido)", "tarifas_comissoes": "receita: tarifas e comissões",
            "despesas_captacao": "dedução: captação (rateio)", "despesas_arrendamento": "dedução: arrendamento",
            "perdas_credito": "dedução: perdas (premissa)", "perda_esperada_tvm": "dedução: perda de TVM (premissa)",
            "vedada": "vedada", "fora_base": "fora da base", "a_classificar": "a classificar",
            "regime_regular": "regime regular"}

plt.rcParams.update({"font.family": "serif", "font.serif": ["Times New Roman", "Times", "DejaVu Serif"],
                     "mathtext.fontset": "stix", "font.size": 9, "axes.edgecolor": "black",
                     "axes.linewidth": 0.6, "xtick.major.width": 0.6, "ytick.major.width": 0.6,
                     "axes.spines.top": False, "axes.spines.right": False, "savefig.bbox": "tight"})


def br(x: float, casas: int = 3) -> str:
    """1234567.891 -> 1.234.567,891 (padrão brasileiro, três casas)."""
    if pd.isna(x):
        return "--"
    s = f"{x:,.{casas}f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return s.replace("-", "$-$") if s.startswith("-") else s


def tri(anomes) -> str:
    s = str(int(anomes))
    return f"{int(s[4:]) // 3}T{s[2:4]}"


def tabela(caminho: Path, cab: list[str], linhas: list[list[str]], alin: str, rodape: list[str] | None = None) -> None:
    out = [f"\\begin{{tabular}}{{{alin}}}", "\\toprule", " & ".join(cab) + " \\\\", "\\midrule"]
    out += [" & ".join(l) + " \\\\" for l in linhas]
    if rodape:
        out.append("\\midrule")
        out += [" & ".join(l) + " \\\\" for l in rodape]
    out += ["\\bottomrule", "\\end{tabular}", ""]
    caminho.write_text("\n".join(out), encoding="utf-8")


def tex_esc(s: str) -> str:
    return s.replace("&", "\\&").replace("%", "\\%").replace("_", "\\_").replace("§", "\\S")


def gerar(dados: Path, artigo: Path) -> list[Path]:
    fig, tab = artigo / "figuras", artigo / "tabelas"
    fig.mkdir(parents=True, exist_ok=True)
    tab.mkdir(parents=True, exist_ok=True)
    ag = pd.read_csv(dados / "agregado_fin.csv")
    dist = pd.read_csv(dados / "distribuicao_variacao.csv")
    prazo = pd.read_csv(dados / "efeito_prazo_grupo.csv")
    neutro = ag[ag.cenario == "neutralidade"]
    p = neutro[neutro.tratamento_perdas == "proxy_pdd"].set_index("anomes")
    s = neutro[neutro.tratamento_perdas == "sem_deducao"].set_index("anomes")
    gerados: list[Path] = []

    # Tabela 1: grupo por trimestre, tratamento padrão
    linhas = [[tri(a), br(r.receitas), br(r.deducoes), br(r.base_nova), br(r.pis_cofins_atual), br(r.iss_atual),
               br(r.carga_atual)] for a, r in p.iterrows()]
    tot = p[["receitas", "deducoes", "base_nova", "pis_cofins_atual", "iss_atual", "carga_atual"]].sum()
    tabela(tab / "tab_agregado.tex", ["Trimestre", "Receitas", "Deduções", "Base nova", "PIS/Cofins", "ISS",
                                       "Carga atual"],
           linhas, "lrrrrrr", [["Total"] + [br(v) for v in tot]])
    gerados.append(tab / "tab_agregado.tex")

    # Tabela 2: alíquota neutra nos dois tratamentos
    linhas = [[tri(a), br(p.loc[a, "aliquota_neutra_pct"]), br(s.loc[a, "aliquota_neutra_pct"]),
               br(s.loc[a, "aliquota_neutra_pct"] - p.loc[a, "aliquota_neutra_pct"]),
               br(s.loc[a, "base_nova"] / p.loc[a, "base_nova"])] for a in p.index]
    tabela(tab / "tab_aliquota.tex", ["Trimestre", "PDD como \\textit{proxy} (\\%)", "Sem dedução (\\%)",
                                       "Diferença (p.p.)", "Razão das bases"], linhas, "lrrrr")
    gerados.append(tab / "tab_aliquota.tex")

    # Tabela 3: cenários acumulados (grupo)
    acc = ag.groupby(["tratamento_perdas", "cenario"])[["base_nova", "carga_atual", "debito", "variacao_rs"]].sum()
    linhas = []
    for t in TRATAMENTOS:
        for c in CENARIOS:
            r = acc.loc[(t, c)]
            var = r.variacao_rs  # na neutralidade, só o resíduo do arredondamento a três casas no CSV
            linhas.append([TRATAMENTOS[t], CENARIOS[c], br(r.base_nova), br(r.carga_atual), br(r.debito), br(var),
                           br(100 * var / r.carga_atual)])
    tabela(tab / "tab_cenarios.tex", ["Tratamento", "Cenário", "Base nova", "Carga atual", "Débito", "Variação",
                                       "Variação (\\%)"], linhas, "llrrrrr")
    gerados.append(tab / "tab_cenarios.tex")

    # Tabela 4: distribuição da variação de carga
    linhas = [[TRATAMENTOS[r.tratamento_perdas], CENARIOS[r.cenario], str(int(r.n_instituicoes)), br(r.minimo),
               br(r.q1), br(r.mediana), br(r.q3), br(r.maximo)]
              for _, r in dist.sort_values(["tratamento_perdas", "cenario"],
                                           key=lambda x: x.map({**{k: i for i, k in enumerate(TRATAMENTOS)},
                                                                **{k: i for i, k in enumerate(CENARIOS)}})).iterrows()]
    tabela(tab / "tab_distribuicao.tex", ["Tratamento", "Cenário", "$n$", "Mínimo", "1º quartil", "Mediana",
                                           "3º quartil", "Máximo"], linhas, "llrrrrrr")
    gerados.append(tab / "tab_distribuicao.tex")

    # Tabela 5: efeito de prazo
    linhas = [[tri(r.anomes), br(r.pdd_liquida), br(r.aumento_estoque), br(r.proxy_baixa), br(r.descasamento),
               br(r.descasamento_pct_carga)] for _, r in prazo.iterrows()]
    ok = prazo.dropna(subset=["descasamento"])
    tot_pct = 100 * ok.descasamento.sum() / ok.carga_atual.sum()
    tabela(tab / "tab_prazo.tex", ["Trimestre", "PDD líquida", "Aumento do estoque", "\\textit{Proxy} de baixa",
                                    "Tributo antecipado", "\\% da carga"], linhas, "lrrrrr",
           [[f"Total ({len(ok)} trim.)", br(ok.pdd_liquida.sum()), br(ok.aumento_estoque.sum()),
             br(ok.proxy_baixa.sum()), br(ok.descasamento.sum()), br(tot_pct)]])
    gerados.append(tab / "tab_prazo.tex")

    # Apêndice: de-para (conta, código DeRE, tratamento, artigo)
    depara = yaml.safe_load((RAIZ / "rtclab/fin/depara_ifdata.yaml").read_text(encoding="utf-8"))
    param = yaml.safe_load((RAIZ / "rtclab/fin/parametros.yaml").read_text(encoding="utf-8"))
    with open(RAIZ / "rtclab/fin/dere_codigos.csv", encoding="utf-8") as f:
        dere = {r["codigo"]: r for r in csv.DictReader(f)}
    linhas = []
    for leiaute, rotulo in [("cosif_ate_2024", "Leiaute Cosif (até 4T24)"),
                            ("res4966_desde_2025", "Leiaute Res. CMN 4.966 (desde 1T25)")]:
        linhas.append(f"\\multicolumn{{5}}{{l}}{{\\textit{{{rotulo}}}}} \\\\")
        for conta, it in depara["contas"].items():
            if it["leiaute"] != leiaute or it["destino"] == "subtotal":
                continue
            cod = it.get("dere") or "--"
            dest = it["destino"]
            if it.get("status") == "confirmado" and it.get("artigo") not in (None, "a_confirmar"):
                plural = " e " in str(it["artigo"]) or "-" in str(it["artigo"])
                art = f"LC 214, {'arts.' if plural else 'art.'} {it['artigo']}"
            elif dest in param["deducoes"] and param["deducoes"][dest].get("status") == "confirmado":
                art = f"LC 214, art. {param['deducoes'][dest]['artigo']}"
            elif dest == "vedada":
                art = "LC 214, art. 187"
            elif cod in dere and dere[cod]["artigo"]:
                art = dere[cod]["artigo"].replace("LC 214/2025 ", "LC 214, ").replace("Art.", "art.")
            else:
                art = "--"
            nome = tex_esc(it["nome"])
            linhas.append(f"{conta} & {nome} & {cod} & {DESTINOS.get(dest, dest)} & {tex_esc(art)} \\\\")
    cab = "Conta & Descrição & Código DeRE & Tratamento & Fundamento \\\\"
    corpo = ["\\begin{longtable}{p{1.1cm}p{5.2cm}p{1.6cm}p{3.4cm}p{3.6cm}}",
             "\\caption{De-para entre as contas do IF.data e os códigos da DeRE}\\label{tab:depara}\\\\",
             "\\toprule", cab, "\\midrule", "\\endfirsthead",
             "\\multicolumn{5}{l}{\\textit{Continuação da Tabela~\\ref{tab:depara}}}\\\\",
             "\\toprule", cab, "\\midrule", "\\endhead", "\\bottomrule", "\\endfoot", *linhas,
             "\\end{longtable}"]
    (tab / "tab_depara.tex").write_text("\n".join(corpo) + "\n", encoding="utf-8")
    gerados.append(tab / "tab_depara.tex")

    # Figura 1: alíquota neutra por trimestre
    x = [tri(a) for a in p.index]
    f, ax = plt.subplots(figsize=(5.6, 2.6))
    ax.plot(x, p.aliquota_neutra_pct, color="black", marker="o", ms=4, lw=1.1, label=TRATAMENTOS_TXT["proxy_pdd"])
    ax.plot(x, s.aliquota_neutra_pct, color="0.45", marker="s", ms=4, lw=1.1, ls="--",
            label=TRATAMENTOS_TXT["sem_deducao"])
    ax.axvline(1.5, color="0.6", lw=0.6, ls=":")
    ax.text(1.55, 6.9, "Res. CMN 4.966", fontsize=7, color="0.35", va="top")
    ax.set_ylabel("alíquota neutra IBS+CBS (%)")
    ax.set_ylim(3.5, 7.0)
    ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:.3f}".replace(".", ",")))
    ax.legend(frameon=False, fontsize=8, loc="lower left")
    f.savefig(fig / "aliquota_neutra.pdf")
    plt.close(f)
    gerados.append(fig / "aliquota_neutra.pdf")

    # Figura 2: distribuição (cinco números) por cenário e tratamento
    f, axs = plt.subplots(1, 2, figsize=(6.0, 2.6), sharey=True)
    for ax, t in zip(axs, TRATAMENTOS):
        d = dist[dist.tratamento_perdas == t].set_index("cenario").loc[list(CENARIOS)]
        for i, (c, r) in enumerate(d.iterrows()):
            ax.plot([i, i], [r.minimo, r.q1], color="black", lw=0.8)
            ax.plot([i, i], [r.q3, r.maximo], color="black", lw=0.8)
            ax.add_patch(plt.Rectangle((i - 0.22, r.q1), 0.44, r.q3 - r.q1, facecolor="0.82", edgecolor="black",
                                       lw=0.8))
            ax.plot([i - 0.22, i + 0.22], [r.mediana] * 2, color="black", lw=1.6)
            for v in (r.minimo, r.maximo):
                ax.plot([i - 0.1, i + 0.1], [v, v], color="black", lw=0.8)
        ax.axhline(0, color="0.5", lw=0.6, ls=":")
        ax.set_xticks(range(3), ["neutra", "+10%", "−10%"])
        ax.set_title(TRATAMENTOS_TXT[t], fontsize=9)
    axs[0].set_ylabel("variação de carga (% da carga atual)")
    f.savefig(fig / "distribuicao_variacao.pdf")
    plt.close(f)
    gerados.append(fig / "distribuicao_variacao.pdf")

    # Figura 3: efeito de prazo por trimestre
    f, ax = plt.subplots(figsize=(5.6, 2.6))
    xs = [tri(a) for a in prazo.anomes]
    ax.bar(xs, prazo.descasamento.fillna(0), color="0.55", edgecolor="black", lw=0.6)
    for i, r in prazo.iterrows():
        rot = "s/ estimativa" if pd.isna(r.descasamento) else br(r.descasamento_pct_carga).replace("$", "") + "%"
        y = 0 if pd.isna(r.descasamento) else r.descasamento
        ax.text(i, y + 15000, rot, ha="center", fontsize=7)
    ax.set_ylabel("tributo antecipado (R\\$ mil)")
    ax.set_ylim(0, 1000000)
    ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: br(v, 0)))
    f.savefig(fig / "efeito_prazo.pdf")
    plt.close(f)
    gerados.append(fig / "efeito_prazo.pdf")

    # Macros com os números citados no texto
    pos = p.index >= 202503
    parcela = 100 * p.loc[pos, "receita_141857"].sum() / p.loc[pos, "base_nova"].sum()
    dn = dist.set_index(["tratamento_perdas", "cenario"])
    m = {
        "AliqProxyMin": p.aliquota_neutra_pct.min(), "AliqProxyMax": p.aliquota_neutra_pct.max(),
        "AliqSemMin": s.aliquota_neutra_pct.min(), "AliqSemMax": s.aliquota_neutra_pct.max(),
        "AliqDifMin": (p.aliquota_neutra_pct - s.aliquota_neutra_pct).min(),
        "AliqDifMax": (p.aliquota_neutra_pct - s.aliquota_neutra_pct).max(),
        "BaseProxy": p.base_nova.sum(), "BaseSem": s.base_nova.sum(), "CargaTotal": p.carga_atual.sum(),
        "RazaoBases": 100 * (s.base_nova.sum() / p.base_nova.sum() - 1),
        "VarDezPorCento": acc.loc[("proxy_pdd", "neutralidade_mais_10"), "variacao_rs"],
        "PrazoTotal": ok.descasamento.sum(), "PrazoPct": tot_pct, "PrazoN": float(len(ok)),
        "PrazoMaxPct": prazo.descasamento_pct_carga.max(),
        "PrazoPreMaxPct": prazo.loc[prazo.anomes < 202503, "descasamento_pct_carga"].max(),
        "PrazoPosMinPct": prazo.loc[prazo.anomes > 202503, "descasamento_pct_carga"].min(),
        "ParcelaNumMil": p.loc[pos, "receita_141857"].sum(), "ParcelaPct": parcela,
        "VedadasTotal": p.vedadas.sum(), "PerdasTotal": p.perdas_credito.sum(),
    }
    for t, tt in [("proxy_pdd", "Proxy"), ("sem_deducao", "Sem")]:
        for c, cc in [("neutralidade", "Neutra"), ("neutralidade_mais_10", "Mais"), ("neutralidade_menos_10", "Menos")]:
            for k, kk in [("minimo", "Min"), ("q1", "Qum"), ("mediana", "Med"), ("q3", "Qtres"), ("maximo", "Max")]:
                m[f"Dist{tt}{cc}{kk}"] = dn.loc[(t, c), k]
    linhas = ["% Gerado por scripts/figuras_artigo.py a partir de dados_publicados/. Não editar."]
    for k, v in m.items():
        val = str(int(v)) if k == "PrazoN" else br(v)
        linhas.append(f"\\newcommand{{\\n{k}}}{{{val}}}")
    (tab / "numeros.tex").write_text("\n".join(linhas) + "\n", encoding="utf-8")
    gerados.append(tab / "numeros.tex")
    return gerados


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--dados", type=Path, default=RAIZ / "dados_publicados")
    ap.add_argument("--artigo", type=Path, default=RAIZ / "artigo")
    a = ap.parse_args()
    for g in gerar(a.dados, a.artigo):
        print("gravado", g.relative_to(RAIZ) if g.is_relative_to(RAIZ) else g)


if __name__ == "__main__":
    main()
