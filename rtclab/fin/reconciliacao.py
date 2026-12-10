"""Reconciliação entre a alíquota neutra estimada e a alíquota legal do art. 233 (LC 214/2025, redação da LC 227/2026).

Cada hipótese muda uma peça do cálculo da alíquota neutra do grupo (soma das 10 instituições e dos 8 trimestres) e o
efeito é medido em pontos percentuais da alíquota neutra de referência, isoladamente. Nada é calibrado para fechar a
diferença: o que as hipóteses não explicam fica como resíduo.

(a) exclusões do art. 233, § 9º, que o motor não aplicava: ISS (II) e o próprio IBS/CBS (I) fora da base;
(b) neutralidade restrita à intermediação de crédito (receita de operações de crédito menos a captação rateada pela
    proporção da receita de crédito e menos as perdas de crédito do tratamento);
(c) carga atual subestimada pela premissa (PIS/Cofins 4,65% e ISS 5%): PIS/Cofins sem dedução da PDD, PIS/Cofins
    também sobre as outras receitas operacionais, captação deduzida por inteiro (sem o rateio do art. 202), ISS de 2% e,
    como teto, as Despesas Tributárias publicadas no IF.data;
(d) crédito sobre as aquisições (despesas administrativas Cosif 8.1.7, rtclab.fin.aquisicoes): a neutra passa a repor
    a carga atual mais o crédito, (C + Cr)/B, com a alíquota do crédito de 2027 (11,400%) e as duas de 2033 (26,500% e
    27,910%), e 70% dos fornecedores no regime regular como sensibilidade.
O crédito ao cliente PJ (e) não muda a arrecadação do banco e só é descrito em docs/reconciliacao_aliquota.md.

Saída agregada (sem instituição): uma linha por tratamento de perdas e hipótese, com a alíquota neutra do período,
mínimo e máximo por trimestre e o efeito em p.p. Valores em R$ mil, 3 casas.
"""
from __future__ import annotations

import pandas as pd

from rtclab.fin.aquisicoes import CENARIOS_CREDITO
from rtclab.fin.regime_especifico import PARAM, aliquota_legal

PIS_COFINS = 0.0465
ISS = 0.05
ISS_MINIMO = 0.02                           # LC 116/2003, art. 8º-A (alíquota mínima do ISS)
OUTRAS_RECEITAS = {"78222", "141864"}       # Outras Receitas Operacionais / Outras Receitas (fora_base)
ADMINISTRATIVAS = {"78219", "141859"}       # Despesas Administrativas (aquisições potencialmente creditáveis)


def componentes(dre: pd.DataFrame) -> pd.DataFrame:
    """Por (anomes, chave), em R$ mil: receita de crédito, receitas positivas, captação bruta e rateada, outras
    receitas operacionais e despesas administrativas."""
    from rtclab.fin.simulacao import classificar
    d = dre[dre.relatorio == "rel4"].copy()
    cls = d.conta.map(classificar)
    d["tipo"], d["linha"] = cls.str[0], cls.str[1]
    d["v"] = d.valor_trim / 1000.0
    linhas = []
    for (anomes, chave), g in d.groupby(["anomes", "chave"]):
        rec = g[g.tipo == "receita"]
        pos = rec.groupby("linha").v.sum().clip(lower=0.0)
        total = float(pos.sum())
        com = [l for l in pos.index if PARAM["receitas"].get(l, {}).get("rateio_captacao")]
        fator = float(pos[com].sum()) / total if total > 0 else 1.0
        credito = float(pos.get("intermediacao_credito", 0.0))
        captacao = float(-g.loc[g.linha == "despesas_captacao", "v"].sum())
        linhas.append({
            "anomes": anomes, "chave": chave, "receita_credito": credito, "receitas_positivas": total,
            "captacao_bruta": captacao, "captacao_rateada": captacao * fator,
            "captacao_credito": captacao * credito / total if total > 0 else 0.0,
            "outras_receitas": max(float(g.loc[g.conta.isin(OUTRAS_RECEITAS), "v"].sum()), 0.0),
            "despesas_administrativas": float(-g.loc[g.conta.isin(ADMINISTRATIVAS), "v"].sum()),
        })
    return pd.DataFrame(linhas)


def _linha(trat: str, hip: str, grupo: str, desc: str, carga: pd.Series, base: pd.Series, ref: float) -> dict:
    """Alíquota neutra do período (Σ carga / Σ base), mínimo e máximo trimestral e efeito em p.p. sobre `ref`."""
    por_tri = 100 * carga.groupby(level="anomes").sum() / base.groupby(level="anomes").sum()
    aliq = 100 * carga.sum() / base.sum()
    return {"tratamento_perdas": trat, "hipotese": hip, "grupo": grupo, "descricao": desc,
            "carga": carga.sum(), "base": base.sum(), "aliquota_neutra_pct": aliq,
            "aliquota_min_pct": por_tri.min(), "aliquota_max_pct": por_tri.max(),
            "efeito_pp": aliq - ref if ref == ref else 0.0}


def reconciliar(sim: pd.DataFrame, comp: pd.DataFrame) -> pd.DataFrame:
    """Tabela da reconciliação por tratamento de perdas. `sim`: saída de simulacao.simular (usa o cenário
    neutralidade); `comp`: saída de componentes()."""
    leg27, red27 = aliquota_legal(2027)
    leg33, _ = aliquota_legal(2033)
    out = []
    for trat, s in sim[sim.cenario == "neutralidade"].groupby("tratamento_perdas", sort=False):
        x = s.merge(comp, on=["anomes", "chave"], how="left").set_index(["anomes", "chave"])
        B, C, T = x.base_nova, x.carga_atual, x.tarifas_comissoes.clip(lower=0)
        PC, Bi = x.pis_cofins_atual, x.base_iss
        ref = 100 * C.sum() / B.sum()
        r = []
        r.append(_linha(trat, "referencia", "referência", "alíquota neutra do motor (regime pleno, sem § 9º)",
                        C, B, float("nan")))
        # (a) art. 233, § 9º
        iss = ISS * T
        r.append(_linha(trat, "a1_par9_iss", "a", "§ 9º, II: ISS das tarifas fora da base", C, B - iss, ref))
        # t·B/(1+t) = C  =>  t = C/(B − C): a base observada inclui o tributo
        r.append(_linha(trat, "a2_par9_ibs_cbs", "a", "§ 9º, I: IBS/CBS fora da base (base/(1+t))", C, B - C, ref))
        r.append(_linha(trat, "a_par9_total", "a", "§ 9º, I e II juntos", C, B - iss - C, ref))
        # (b) só intermediação de crédito, sem ISS na carga atual (crédito não paga ISS)
        perdas = x.perdas_credito if trat == "proxy_pdd" else 0.0
        b_cred = x.receita_credito - x.captacao_credito - perdas
        pc_cred = PIS_COFINS * (x.receita_credito - x.captacao_credito - x.perdas_credito)
        r.append(_linha(trat, "b_credito", "b", "neutralidade só na intermediação de crédito", pc_cred, b_cred, ref))
        r.append(_linha(trat, "b_credito_pc_sem_pdd", "b",
                        "crédito, com PIS/Cofins atual sem dedução da PDD", PIS_COFINS * (x.receita_credito -
                                                                                        x.captacao_credito), b_cred, ref))
        # (c) carga atual
        pdd = x.perdas_credito + x.perda_esperada_tvm
        r.append(_linha(trat, "c1_pc_sem_pdd", "c", "PIS/Cofins atual sem dedução da PDD e da perda de TVM",
                        C + PIS_COFINS * pdd, B, ref))
        r.append(_linha(trat, "c2_pc_outras_receitas", "c", "PIS/Cofins também sobre as outras receitas operacionais",
                        C + PIS_COFINS * x.outras_receitas, B, ref))
        r.append(_linha(trat, "c3_pc_captacao_integral", "c", "PIS/Cofins com a captação deduzida por inteiro",
                        C - PIS_COFINS * (x.captacao_bruta - x.captacao_rateada), B, ref))
        r.append(_linha(trat, "c4_iss_2pct", "c", "ISS de 2% (mínimo legal) em vez de 5%",
                        PC + ISS_MINIMO * T, B, ref))
        r.append(_linha(trat, "c5_despesas_tributarias", "c", "teto: Despesas Tributárias do IF.data como carga atual",
                        x.despesas_tributarias_ifdata, B, ref))
        # combinação: § 9º (I e II) com a carga atual no teto observável (Despesas Tributárias do IF.data). c1 e c2
        # isoladas já passam desse teto no agregado, por isso não se somam.
        dt = x.despesas_tributarias_ifdata
        r.append(_linha(trat, "combinada_a_c5", "combinada", "§ 9º (I e II) com a carga no teto (c5)", dt,
                        B - iss - dt, ref))
        # comparação no mesmo ano: em 2027 o ISS continua; a soma IBS+CBS neutra só repõe o PIS/Cofins (+ § 10)
        r.append(_linha(trat, "neutra_2027_mesmo_ano", "ano", "neutra de 2027: ISS mantido, § 10 nas tarifas",
                        PC + red27 * Bi, B, ref))
        # a mesma combinação no ano de 2027: ISS mantido (somado ao débito), § 9º e § 10. Débito novo + ISS = teto:
        # t·X/(1+t) − red·Y/(1+t) + I = DT, com X = B − I e Y = base de tarifas − I  =>  t = (K + red·Y)/(X − K), K = DT − I
        X, Y, K = B - iss, (Bi - iss).clip(lower=0), dt - iss
        r.append(_linha(trat, "combinada_2027_mesmo_ano", "combinada",
                        "2027: ISS mantido, § 10, § 9º (I e II) e carga no teto (c5)", K + red27 * Y, X - K, ref))
        # (d) crédito sobre aquisições
        cr = {c: x[f"credito_{c}"] if f"credito_{c}" in x else 0.0 * B for c in CENARIOS_CREDITO}
        cr70 = {c: x[f"credito70_{c}"] if f"credito70_{c}" in x else 0.0 * B for c in CENARIOS_CREDITO}
        for c in CENARIOS_CREDITO:
            r.append(_linha(trat, f"d_credito_{c}", "d", f"crédito sobre aquisições, alíquota {c}", C + cr[c], B, ref))
            r.append(_linha(trat, f"d_credito_{c}_70", "d", f"crédito sobre aquisições, alíquota {c}, 70% dos "
                            "fornecedores no regime regular", C + cr70[c], B, ref))
        # combinadas com crédito (d). 2027 no mesmo ano (ISS mantido e somado, § 10, § 9º):
        #   t·X/(1+t) − red·Y/(1+t) − Cr + I = carga  =>  t = (K + Cr + red·Y)/(X − K − Cr), K = carga − I
        # 2033 (ISS extinto; § 9º, I):  t·B/(1+t) − Cr = carga  =>  t = (carga + Cr)/(B − carga − Cr)
        def c27(carga, cred):
            k = carga - iss
            return k + cred + red27 * Y, X - k - cred

        def c33(carga, cred):
            return carga + cred, B - carga - cred
        r.append(_linha(trat, "combinada_2033", "combinada", "2033: § 9º, I, e carga no teto (c5), sem ISS",
                        *c33(dt, 0.0), ref))
        finais = [("2027", "2027", c27), ("2033_teto", "2033_teto", c33), ("2033_cgibs", "2033_cgibs", c33)]
        for nome, c, f in finais:
            r.append(_linha(trat, f"final_{nome}_a_d", "final", f"{nome}: § 9º e crédito (d), carga da premissa",
                            *f(C, cr[c]), ref))
            r.append(_linha(trat, f"final_{nome}_a_d70", "final", f"{nome}: § 9º e crédito (d) com 70% dos "
                            "fornecedores no regime regular, carga da premissa", *f(C, cr70[c]), ref))
            r.append(_linha(trat, f"final_{nome}_a_c5_d", "final", f"{nome}: § 9º, carga no teto (c5) e crédito (d)",
                            *f(dt, cr[c]), ref))
        out += r
        tab = pd.DataFrame(r).set_index("hipotese")
        adm = x.despesas_administrativas.sum()
        for hip, leg, comb in (("residuo_legal_2027", leg27, tab.loc["combinada_2027_mesmo_ano"]),
                               ("residuo_legal_2033", leg33, tab.loc["combinada_a_c5"])):
            resid_pp = 100 * leg - comb.aliquota_neutra_pct
            resid_rs = resid_pp / 100 * comb.base
            out.append({"tratamento_perdas": trat, "hipotese": hip, "grupo": "resíduo",
                        "descricao": f"alíquota legal {100 * leg:.3f}% menos a combinada do mesmo ano (p.p.); carga = "
                                     "R$ mil sem explicação; base = despesas administrativas",
                        "carga": resid_rs, "base": adm, "aliquota_neutra_pct": 100 * leg,
                        "aliquota_min_pct": float("nan"), "aliquota_max_pct": float("nan"), "efeito_pp": resid_pp})
        # resíduo final, com o crédito (negativo: a neutra combinada passa da alíquota legal)
        for nome, leg in (("2027", leg27), ("2033_teto", leg33), ("2033_cgibs", leg33)):
            for sufixo in ("a_d", "a_d70", "a_c5_d"):
                comb = tab.loc[f"final_{nome}_{sufixo}"]
                resid_pp = 100 * leg - comb.aliquota_neutra_pct
                out.append({"tratamento_perdas": trat, "hipotese": f"residuo_final_{nome}_{sufixo}",
                            "grupo": "resíduo final",
                            "descricao": f"alíquota legal {100 * leg:.3f}% menos a combinada final {sufixo} (p.p.); "
                                         "carga = R$ mil sem explicação; base = despesas administrativas",
                            "carga": resid_pp / 100 * comb.base, "base": adm, "aliquota_neutra_pct": 100 * leg,
                            "aliquota_min_pct": float("nan"), "aliquota_max_pct": float("nan"),
                            "efeito_pp": resid_pp})
    return pd.DataFrame(out)
