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
LEGAIS = {"legal_2027": "2027 (10,850\\%; crédito a 11,400\\%)",
          "legal_2033_teto": "2033 (12,500\\%; crédito a 26,500\\%)",
          "legal_2033_cgibs": "2033 (12,500\\%; crédito a 27,910\\%)"}
HIPOTESES = {  # linhas da tabela de reconciliação (rtclab/fin/reconciliacao.py)
    "referencia": "Referência: motor, regime pleno, sem § 9º",
    "a1_par9_iss": "(a) § 9º, II: ISS fora da base",
    "a2_par9_ibs_cbs": "(a) § 9º, I: IBS/CBS fora da base",
    "a_par9_total": "(a) § 9º, I e II",
    "b_credito": "(b) Só intermediação de crédito",
    "b_credito_pc_sem_pdd": "(b) Crédito, PIS/Cofins atual sem dedução da PDD",
    "c1_pc_sem_pdd": "(c) PIS/Cofins atual sem dedução da PDD",
    "c2_pc_outras_receitas": "(c) PIS/Cofins também sobre outras receitas",
    "c3_pc_captacao_integral": "(c) Captação deduzida por inteiro",
    "c4_iss_2pct": "(c) ISS de 2\\%",
    "c5_despesas_tributarias": "(c) Teto: Despesas Tributárias do IF.data",
    "combinada_a_c5": "Combinada: (a) com carga no teto",
    "neutra_2027_mesmo_ano": "2027 no mesmo ano: ISS mantido e § 10",
    "combinada_2027_mesmo_ano": "Combinada de 2027: ISS mantido, § 10, (a) e teto",
    "d_credito_2027": "(d) Crédito das aquisições a 11,400\\% (2027)",
    "d_credito_2027_70": "(d) Idem, 70\\% dos fornecedores no regime regular",
    "d_credito_2033_teto": "(d) Crédito das aquisições a 26,500\\% (2033)",
    "d_credito_2033_cgibs": "(d) Crédito das aquisições a 27,910\\% (2033)",
    "final_2027_a_c5_d": "Final de 2027: ISS mantido, § 10, (a), teto e (d)",
    "final_2033_teto_a_c5_d": "Final de 2033: (a), teto e (d) a 26,500\\%",
    "final_2033_cgibs_a_c5_d": "Final de 2033: (a), teto e (d) a 27,910\\%",
}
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
    rec = pd.read_csv(dados / "reconciliacao_aliquota.csv").set_index(["tratamento_perdas", "hipotese"])
    dist_leg = dist[dist.cenario.isin(list(LEGAIS))]
    dist = dist[dist.cenario.isin(list(CENARIOS))]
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

    # Tabela 4b: cenários com a alíquota legal (art. 233), acumulado do grupo e distribuição entre instituições
    acc_leg = ag[ag.cenario.isin(list(LEGAIS))].groupby(["tratamento_perdas", "cenario"])[
        ["base_nova", "debito", "iss_remanescente", "credito_aquisicoes", "carga_atual", "variacao_rs",
         "variacao_credito_70_rs", "variacao_sem_credito_rs"]].sum()
    dl = dist_leg.set_index(["tratamento_perdas", "cenario"])
    linhas = []
    for t in TRATAMENTOS:
        for c in LEGAIS:
            r = acc_leg.loc[(t, c)]
            linhas.append([TRATAMENTOS[t], LEGAIS[c], br(r.debito), br(r.iss_remanescente), br(r.credito_aquisicoes),
                           br(100 * r.variacao_rs / r.carga_atual), br(100 * r.variacao_credito_70_rs / r.carga_atual),
                           br(100 * r.variacao_sem_credito_rs / r.carga_atual), br(dl.loc[(t, c), "minimo"]),
                           br(dl.loc[(t, c), "mediana"]), br(dl.loc[(t, c), "maximo"])])
    tabela(tab / "tab_legal.tex", ["Tratamento", "Cenário", "Débito", "ISS rem.", "Crédito", "Com crédito (\\%)",
                                    "70\\% regular (\\%)", "Limite sup. sem crédito (\\%)", "Mín. (\\%)",
                                    "Mediana (\\%)", "Máx. (\\%)"], linhas, "p{1.6cm}p{2.4cm}rrrrrrrrr")
    gerados.append(tab / "tab_legal.tex")

    # Tabela 4c: reconciliação entre a alíquota neutra e a legal
    linhas = []
    for h, rot in HIPOTESES.items():
        p_, s_ = rec.loc[("proxy_pdd", h)], rec.loc[("sem_deducao", h)]
        linhas.append([tex_esc(rot).replace("\\\\%", "\\%"), br(p_.aliquota_neutra_pct),
                       f"{br(p_.aliquota_min_pct)} a {br(p_.aliquota_max_pct)}",
                       br(p_.efeito_pp), br(s_.aliquota_neutra_pct), br(s_.efeito_pp)])
    rod = [[f"Resíduo {lab}", br(100 * rec.loc[("proxy_pdd", h), "aliquota_neutra_pct"] / 100), "",
            br(rec.loc[("proxy_pdd", h), "efeito_pp"]), "", br(rec.loc[("sem_deducao", h), "efeito_pp"])]
           for h, lab in (("residuo_legal_2027", "2027, sem o crédito"),
                          ("residuo_legal_2033", "2033, sem o crédito"),
                          ("residuo_final_2027_a_c5_d", "final de 2027, com o crédito"),
                          ("residuo_final_2033_teto_a_c5_d", "final de 2033, crédito a 26,500\\%"),
                          ("residuo_final_2033_cgibs_a_c5_d", "final de 2033, crédito a 27,910\\%"))]
    tabela(tab / "tab_reconciliacao.tex", ["Hipótese", "Neutra (\\%)", "Faixa trimestral (\\%)", "Efeito (p.p.)",
                                            "Neutra, sem dedução (\\%)", "Efeito (p.p.)"], linhas,
           "p{5.6cm}rrrrr", rod)
    gerados.append(tab / "tab_reconciliacao.tex")

    # Tabela 4d: crédito sobre aquisições por subconta Cosif 8.1.7 (creditáveis)
    sub = pd.read_csv(dados / "aquisicoes_subcontas.csv", dtype={"conta": str, "cClassTrib": str})
    cr = sub[sub.creditavel]
    nome = lambda n: n.replace("(-) DESPESAS DE ", "").lower()  # noqa: E731
    linhas = [[tex_esc(nome(r.nome_conta)), r.cClassTrib, {"alta": "alta", "media": "média", "baixa": "baixa"}[
        r.confianca], br(r.despesa), br(r.aliquota_2027_pct), br(r.aliquota_2033_teto_pct), br(r.credito_2027),
               br(r.credito_2033_teto)] for r in cr.itertuples()]
    tabela(tab / "tab_aquisicoes.tex", ["Subconta", "cClassTrib", "Confiança", "Despesa", "Alíq. 2027 (\\%)",
                                         "Alíq. 2033 (\\%)", "Crédito 2027", "Crédito 2033"], linhas,
           "p{4.2cm}llrrrrr", [["Total creditável", "", "", br(cr.despesa.sum()), br(100 * cr.credito_2027.sum() /
                                cr.despesa.sum()), br(100 * cr.credito_2033_teto.sum() / cr.despesa.sum()),
                                br(cr.credito_2027.sum()), br(cr.credito_2033_teto.sum())]])
    gerados.append(tab / "tab_aquisicoes.tex")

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
    rp, rs = rec.loc["proxy_pdd"], rec.loc["sem_deducao"]
    ref = rp.loc["referencia", "aliquota_neutra_pct"]
    pdd_leg = ag[(ag.tratamento_perdas == "proxy_pdd") & (ag.cenario == "neutralidade")]

    def pct(t: str, c: str, col: str) -> float:
        return 100 * acc_leg.loc[(t, c), col] / acc_leg.loc[(t, c), "carga_atual"]
    m.update({
        # sem o crédito: limite superior sem o crédito das aquisições
        "LegalVinteSetePct": pct("proxy_pdd", "legal_2027", "variacao_sem_credito_rs"),
        "LegalTrintaTresPct": pct("proxy_pdd", "legal_2033_teto", "variacao_sem_credito_rs"),
        "LegalVinteSeteSemPct": pct("sem_deducao", "legal_2027", "variacao_sem_credito_rs"),
        # com o crédito: resultado principal
        "CredVinteSetePct": pct("proxy_pdd", "legal_2027", "variacao_rs"),
        "CredTetoPct": pct("proxy_pdd", "legal_2033_teto", "variacao_rs"),
        "CredCgibsPct": pct("proxy_pdd", "legal_2033_cgibs", "variacao_rs"),
        "CredVinteSeteSetentaPct": pct("proxy_pdd", "legal_2027", "variacao_credito_70_rs"),
        "CredTetoSetentaPct": pct("proxy_pdd", "legal_2033_teto", "variacao_credito_70_rs"),
        "CredCgibsSetentaPct": pct("proxy_pdd", "legal_2033_cgibs", "variacao_credito_70_rs"),
        "CredVinteSeteSemPct": pct("sem_deducao", "legal_2027", "variacao_rs"),
        "CredTetoSemPct": pct("sem_deducao", "legal_2033_teto", "variacao_rs"),
        "CredCgibsSemPct": pct("sem_deducao", "legal_2033_cgibs", "variacao_rs"),
        "CredVinteSete": acc_leg.loc[("proxy_pdd", "legal_2027"), "credito_aquisicoes"],
        "CredTeto": acc_leg.loc[("proxy_pdd", "legal_2033_teto"), "credito_aquisicoes"],
        "CredCgibs": acc_leg.loc[("proxy_pdd", "legal_2033_cgibs"), "credito_aquisicoes"],
        "CredVinteSeteMin": dl.loc[("proxy_pdd", "legal_2027"), "minimo"],
        "CredVinteSeteMed": dl.loc[("proxy_pdd", "legal_2027"), "mediana"],
        "CredVinteSeteMax": dl.loc[("proxy_pdd", "legal_2027"), "maximo"],
        "CredTetoMed": dl.loc[("proxy_pdd", "legal_2033_teto"), "mediana"],
        "CredCgibsMed": dl.loc[("proxy_pdd", "legal_2033_cgibs"), "mediana"],
        "CredDespesa": cr.despesa.sum(), "CredDespesaPct": 100 * cr.despesa.sum() / sub.despesa.sum(),
        "CredDespesaAdmPct": 100 * cr.despesa.sum() / rp.loc["residuo_legal_2027", "base"],
        "CredImputadaPct": 100 * sub.despesa_imputada.sum() / sub.despesa.sum(),
        "CredPessoalPct": 100 * sub[sub.conta.isin(["8172700003", "8173000001", "8173300000", "8173600009",
                                                     "8173700002"])].despesa.sum() / sub.despesa.sum(),
        "LegalVinteSeteVar": acc_leg.loc[("proxy_pdd", "legal_2027"), "variacao_rs"],
        "LegalVinteSeteMin": dl.loc[("proxy_pdd", "legal_2027"), "minimo"],
        "LegalVinteSeteMed": dl.loc[("proxy_pdd", "legal_2027"), "mediana"],
        "LegalVinteSeteMax": dl.loc[("proxy_pdd", "legal_2027"), "maximo"],
        "LegalISS": acc_leg.loc[("proxy_pdd", "legal_2027"), "iss_remanescente"],
        "BaseISSPct": 100 * pdd_leg.base_iss.sum() / pdd_leg.base_nova.sum(),
        "RecRef": ref, "RecGap": 10.85 - ref, "RecGapMin": 10.85 - rp.loc["referencia", "aliquota_max_pct"],
        "RecGapMax": 10.85 - rp.loc["referencia", "aliquota_min_pct"],
        "RecAiss": rp.loc["a1_par9_iss", "efeito_pp"], "RecAibs": rp.loc["a2_par9_ibs_cbs", "efeito_pp"],
        "RecA": rp.loc["a_par9_total", "efeito_pp"], "RecAPct": 100 * rp.loc["a_par9_total", "efeito_pp"] / (10.85 - ref),
        "RecB": rp.loc["b_credito", "efeito_pp"], "RecBAliq": rp.loc["b_credito", "aliquota_neutra_pct"],
        "RecBPdd": rp.loc["b_credito_pc_sem_pdd", "aliquota_neutra_pct"],
        "RecCum": rp.loc["c1_pc_sem_pdd", "efeito_pp"], "RecCdois": rp.loc["c2_pc_outras_receitas", "efeito_pp"],
        "RecCtres": rp.loc["c3_pc_captacao_integral", "efeito_pp"], "RecCquatro": rp.loc["c4_iss_2pct", "efeito_pp"],
        "RecCcinco": rp.loc["c5_despesas_tributarias", "efeito_pp"],
        "RecDTPct": 100 * rp.loc["c5_despesas_tributarias", "carga"] / rp.loc["referencia", "carga"],
        "RecComb": rp.loc["combinada_a_c5", "aliquota_neutra_pct"], "RecCombEf": rp.loc["combinada_a_c5", "efeito_pp"],
        "RecMesmoAno": rp.loc["neutra_2027_mesmo_ano", "aliquota_neutra_pct"],
        "RecCombVinteSete": rp.loc["combinada_2027_mesmo_ano", "aliquota_neutra_pct"],
        "RecResVinteSete": rp.loc["residuo_legal_2027", "efeito_pp"],
        "RecResTrintaTres": rp.loc["residuo_legal_2033", "efeito_pp"],
        "RecResVinteSeteAdm": 100 * rp.loc["residuo_legal_2027", "carga"] / rp.loc["residuo_legal_2027", "base"],
        "RecResTrintaTresAdm": 100 * rp.loc["residuo_legal_2033", "carga"] / rp.loc["residuo_legal_2033", "base"],
        "RecResVinteSeteSem": rs.loc["residuo_legal_2027", "efeito_pp"],
        "RecResTrintaTresSem": rs.loc["residuo_legal_2033", "efeito_pp"],
        "RecDVinteSete": rp.loc["d_credito_2027", "aliquota_neutra_pct"],
        "RecDVinteSeteEf": rp.loc["d_credito_2027", "efeito_pp"],
        "RecDVinteSeteSetenta": rp.loc["d_credito_2027_70", "aliquota_neutra_pct"],
        "RecDTeto": rp.loc["d_credito_2033_teto", "aliquota_neutra_pct"],
        "RecDCgibs": rp.loc["d_credito_2033_cgibs", "aliquota_neutra_pct"],
        "RecFinalVinteSete": rp.loc["final_2027_a_c5_d", "aliquota_neutra_pct"],
        "RecFinalTeto": rp.loc["final_2033_teto_a_c5_d", "aliquota_neutra_pct"],
        "RecFinalCgibs": rp.loc["final_2033_cgibs_a_c5_d", "aliquota_neutra_pct"],
        "RecFinalPremTeto": rp.loc["final_2033_teto_a_d", "aliquota_neutra_pct"],
        "RecFinalPremCgibs": rp.loc["final_2033_cgibs_a_d", "aliquota_neutra_pct"],
        "RecResFinalVinteSete": rp.loc["residuo_final_2027_a_c5_d", "efeito_pp"],
        "RecResFinalTeto": rp.loc["residuo_final_2033_teto_a_c5_d", "efeito_pp"],
        "RecResFinalCgibs": rp.loc["residuo_final_2033_cgibs_a_c5_d", "efeito_pp"],
        "RecResFinalTetoAbs": -rp.loc["residuo_final_2033_teto_a_c5_d", "efeito_pp"],
        "RecResFinalCgibsAbs": -rp.loc["residuo_final_2033_cgibs_a_c5_d", "efeito_pp"],
        "RecResFinalVinteSeteSetenta": rp.loc["residuo_final_2027_a_d70", "efeito_pp"],
        "RecResFinalVinteSeteSem": rs.loc["residuo_final_2027_a_c5_d", "efeito_pp"],
        "RecResFinalTetoSem": rs.loc["residuo_final_2033_teto_a_c5_d", "efeito_pp"],
        "RecResFinalCgibsSem": rs.loc["residuo_final_2033_cgibs_a_c5_d", "efeito_pp"],
    })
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
