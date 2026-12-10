"""Simulação financeira com fixture gravada do IF.data (Safra e Daycoval, 202603 e 202606), sem rede."""
import json
from pathlib import Path

import pandas as pd
import pytest

from rtclab.fin import ifdata, simulacao
from rtclab.fin.regime_especifico import PARAM

FIX = Path(__file__).parent / "fixtures" / "ifdata"
FIX_COSIF = Path(__file__).parent / "fixtures" / "cosif"
SEM_BRONZE = Path(__file__).parent / "fixtures" / "cosif_inexistente"
TRI = ["202603", "202606"]
CHAVES = ["safra", "daycoval"]


@pytest.fixture(scope="module")
def dre():
    return ifdata.dre_trimestral(TRI, cache=FIX, rede=False, chaves=CHAVES)


@pytest.fixture(scope="module")
def sim(dre):
    return simulacao.simular(simulacao.bases(dre))


def test_fixture_tem_2_instituicoes_x_2_trimestres(dre):
    assert sorted(dre.chave.unique()) == sorted(CHAVES)
    assert sorted(dre.anomes.unique()) == TRI


def test_desacumula_semestre(dre):
    bruto = lambda t: {r["CodInst"] + r["Conta"]: r["Saldo"]  # noqa: E731
                       for r in json.loads((FIX / t / "rel4.json").read_text(encoding="utf-8"))["value"]}
    mar, jun = bruto("202603"), bruto("202606")
    lucro = dre[(dre.conta == "141870") & (dre.relatorio == "rel4") & (dre.chave == "safra")].set_index("anomes")
    assert lucro.loc["202603", "valor_trim"] == pytest.approx(mar["C0080109141870"])
    assert lucro.loc["202606", "valor_trim"] == pytest.approx(jun["C0080109141870"] - mar["C0080109141870"])


def test_depara_cobre_toda_conta_de_resultado(dre):
    contas = simulacao.DEPARA["contas"]
    validos = set(PARAM["receitas"]) | set(PARAM["deducoes"]) | simulacao.ESPECIAIS
    for conta in dre.loc[dre.relatorio == "rel4", "conta"].unique():
        assert conta in contas, f"conta {conta} fora do de-para"
    for conta, item in contas.items():
        assert item["destino"] in validos, conta
        if item["destino"] == "a_classificar":
            assert item.get("justificativa"), f"{conta} sem justificativa"
        # artigo citado só com status a_confirmar (redação consolidada não conferida)
        assert item.get("artigo", "a_confirmar") == "a_confirmar" or item.get("status") in {"a_confirmar", "confirmado"}, conta


def test_outros_resultados_homogeneo_entre_leiautes():
    contas = simulacao.DEPARA["contas"]
    for conta in ("141850", "78207", "78212"):
        assert contas[conta]["destino"] == "outros_resultados_intermediacao", conta
        assert "arts. 182 e 192" in contas[conta]["justificativa"]
        assert (contas[conta]["artigo"], contas[conta]["status"]) == ("182 e 192", "confirmado")
    intermed = [c for c, i in contas.items() if i["destino"] == "a_classificar"
                and ("Intermediação" in i["nome"] or "Câmbio" in i["nome"])]
    assert intermed == []
    assert simulacao.classificar("141850") == ("receita", "outros_resultados_intermediacao")


def test_depara_fecha_com_lucro_liquido(dre):
    d = dre[dre.relatorio == "rel4"]
    folhas = d[d.conta.map(lambda c: simulacao.DEPARA["contas"][c]["destino"] != "subtotal") & (d.conta != "140220")]
    soma = folhas.groupby(["anomes", "chave"]).valor_trim.sum()
    lucro = d[d.conta == "141870"].set_index(["anomes", "chave"]).valor_trim
    assert (soma - lucro).abs().max() < 0.01


def test_neutralidade(sim):
    n = sim[sim.cenario == "neutralidade"]
    assert abs(n.debito.sum() - n.carga_atual.sum()) < 0.001
    for _, g in n.groupby("anomes"):
        assert abs(g.debito.sum() - g.carga_atual.sum()) < 0.001


def test_cenarios_mais_menos_10(sim):
    a = sim.pivot_table(index=["anomes", "chave"], columns="cenario", values="aliquota_pct")
    assert (a.neutralidade_mais_10 / a.neutralidade).round(6).eq(1.1).all()
    assert (a.neutralidade_menos_10 / a.neutralidade).round(6).eq(0.9).all()


def test_cenarios_legais(sim2):
    for trat in ("proxy_pdd", "sem_deducao"):
        for cen, aliq, red, frac in (("legal_2027", 10.85, 2.0, 1.0), ("legal_2033_teto", 12.5, 0.0, 0.0),
                                     ("legal_2033_cgibs", 12.5, 0.0, 0.0)):
            s = sim2[(sim2.cenario == cen) & (sim2.tratamento_perdas == trat)]
            assert len(s) == 4
            assert (s.aliquota_pct.round(3) == aliq).all() and (s.reducao_iss_pp.round(3) == red).all()
            assert ((s.base_nova * aliq / 100 - s.base_iss * red / 100 - s.debito).abs() < 1e-6).all()
            assert ((s.iss_remanescente - 0.05 * frac * s.tarifas_comissoes.clip(lower=0)).abs() < 1e-6).all()
            assert ((s.debito + s.iss_remanescente - s.carga_atual - s.variacao_sem_credito_rs).abs() < 1e-6).all()
            assert ((s.variacao_sem_credito_rs - s.credito_aquisicoes - s.variacao_rs).abs() < 1e-6).all()
            assert ((s.credito_aquisicoes_70 - 0.7 * s.credito_aquisicoes).abs() < 1e-6).all()
            assert (s.credito_aquisicoes > 0).all()
            g = s.groupby("anomes")
            neutra_cr = 100 * (g.carga_atual.sum() + g.credito_aquisicoes.sum()) / g.base_nova.sum()
            assert (g.aliquota_neutra_com_credito_pct.first() - neutra_cr).abs().max() < 1e-9
            assert (s.base_iss <= s.base_nova + 1e-9).all()
    n = sim2[sim2.cenario == "neutralidade"].set_index(["tratamento_perdas", "anomes", "chave"])
    l = sim2[sim2.cenario == "legal_2033_teto"].set_index(["tratamento_perdas", "anomes", "chave"])
    assert (l.aliquota_neutra_pct == n.aliquota_neutra_pct).all()   # a neutra não muda com o cenário


def test_reconciliacao(dre, sim2):
    from rtclab.fin import reconciliacao
    rec = reconciliacao.reconciliar(sim2, reconciliacao.componentes(dre)).set_index(["tratamento_perdas", "hipotese"])
    for t in ("proxy_pdd", "sem_deducao"):
        r = rec.loc[t]
        ref = r.loc["referencia", "aliquota_neutra_pct"]
        n = sim2[(sim2.cenario == "neutralidade") & (sim2.tratamento_perdas == t)]
        assert ref == pytest.approx(100 * n.carga_atual.sum() / n.base_nova.sum())
        hip = r[r.grupo != "resíduo final"].drop(index=["referencia", "residuo_legal_2027", "residuo_legal_2033"])
        assert (hip.efeito_pp == hip.aliquota_neutra_pct - ref).all()
        # § 9º eleva a neutra; ISS de 2% e captação integral a reduzem
        assert r.loc["a1_par9_iss", "efeito_pp"] > 0 and r.loc["a2_par9_ibs_cbs", "efeito_pp"] > 0
        assert r.loc["c4_iss_2pct", "efeito_pp"] < 0 and r.loc["c3_pc_captacao_integral", "efeito_pp"] <= 0
        # IBS/CBS por fora: t = C/(B − C)
        c, b = n.carga_atual.sum(), n.base_nova.sum()
        assert r.loc["a2_par9_ibs_cbs", "aliquota_neutra_pct"] == pytest.approx(100 * c / (b - c))
        assert r.loc["residuo_legal_2033", "efeito_pp"] == pytest.approx(
            12.5 - r.loc["combinada_a_c5", "aliquota_neutra_pct"])
        assert r.loc["residuo_legal_2027", "efeito_pp"] == pytest.approx(
            10.85 - r.loc["combinada_2027_mesmo_ano", "aliquota_neutra_pct"])
        # (d) crédito sobre aquisições: (C + Cr)/B, maior em 2033 e menor com 70% de fornecedores regulares
        leg = sim2[(sim2.cenario == "legal_2027") & (sim2.tratamento_perdas == t)]
        assert r.loc["d_credito_2027", "aliquota_neutra_pct"] == pytest.approx(
            100 * (c + leg.credito_aquisicoes.sum()) / b)
        assert (r.loc["d_credito_2027_70", "aliquota_neutra_pct"] < r.loc["d_credito_2027", "aliquota_neutra_pct"]
                < r.loc["d_credito_2033_teto", "aliquota_neutra_pct"] < r.loc["d_credito_2033_cgibs",
                                                                               "aliquota_neutra_pct"])
        for nome, leg_pct in (("2027", 10.85), ("2033_teto", 12.5), ("2033_cgibs", 12.5)):
            assert r.loc[f"residuo_final_{nome}_a_c5_d", "efeito_pp"] == pytest.approx(
                leg_pct - r.loc[f"final_{nome}_a_c5_d", "aliquota_neutra_pct"])
        assert r.loc["final_2027_a_c5_d", "aliquota_neutra_pct"] > r.loc["combinada_2027_mesmo_ano",
                                                                         "aliquota_neutra_pct"]
    # com a premissa do motor, a neutra só do crédito é o próprio PIS/Cofins
    assert rec.loc[("proxy_pdd", "b_credito"), "aliquota_neutra_pct"] == pytest.approx(4.65)


def test_carga_atual_premissa(sim):
    s = sim.iloc[0]
    assert s.fonte_carga == "premissa assumida"
    assert s.carga_atual == pytest.approx(0.0465 * max(s.receitas - s.deducoes, 0) + 0.05 * max(s.tarifas_comissoes, 0))


def test_ranking_e_saidas(dre, tmp_path, monkeypatch):
    monkeypatch.setattr(ifdata, "dre_trimestral", lambda t, **kw: dre)
    sim, rk = simulacao.rodar(TRI, tmp_path, cosif_cache=FIX_COSIF, cosif_bronze=SEM_BRONZE, cache=FIX, rede=False,
                              chaves=CHAVES)
    assert (tmp_path / "fin_simulacao.csv").is_file() and (tmp_path / "fin_ranking.csv").is_file()
    diag = pd.read_csv(tmp_path / "diag_a_classificar.csv", dtype={"conta": str, "trimestre": str})
    assert list(diag.columns) == ["instituicao", "trimestre", "conta", "nome_conta", "valor"]
    assert "141850" not in set(diag.conta)
    assert diag.valor.abs().is_monotonic_decreasing
    for arq in ("fin_simulacao.csv", "fin_ranking.csv"):
        df = pd.read_csv(tmp_path / arq)
        assert set(df.tratamento_perdas) == {"proxy_pdd", "sem_deducao"}
        assert {"legal_2027", "legal_2033_teto", "legal_2033_cgibs"} <= set(df.cenario)
    assert (tmp_path / "fin_reconciliacao.csv").is_file() and (tmp_path / "fin_aquisicoes_subcontas.csv").is_file()
    n = rk[(rk.cenario == "neutralidade") & (rk.tratamento_perdas == "proxy_pdd")]
    assert list(n.posicao) == [1, 2]
    assert n.variacao_carga_pct.is_monotonic_decreasing
    assert n.is_safra.sum() == 1


# ---------------------------------------------------------------- DeRE (Anexo I, Tabela 11)
from rtclab.fin import dere  # noqa: E402


def test_dere_codigos_extraidos():
    cod = pd.read_csv(dere.CODIGOS, dtype=str, keep_default_na=False)
    assert list(cod.columns) == ["codigo", "regime", "titulo", "descricao", "artigo", "tratamento", "pagina"]
    assert not cod.duplicated(["codigo", "regime"]).any()
    fin = cod[cod.regime == "servicos_financeiros"].set_index("codigo")
    esperado = {  # código: (artigo, tratamento) conferidos no PDF
        "311101101": ("LC 214/2025 Art. 182, I", "tributavel"),
        "411101101": ("LC 214/2025 Art. 192, I", "deducao"),
        "411101201": ("LC 214/2025 Art. 192, II", "deducao"),
        "411101202": ("LC 214/2025 Art. 192, III", "deducao"),
        "411210002": ("LC 214/2025 Art. 186", "nao_dedutivel"),
        "411210004": ("LC 214/2025 Art. 187", "nao_dedutivel"),
        "311101112": ("LC 214/2025 Art. 192, §7º", "tributavel"),
    }
    for c, (art, trat) in esperado.items():
        assert (fin.loc[c, "artigo"], fin.loc[c, "tratamento"]) == (art, trat), c


def test_depara_tem_codigo_dere_valido():
    fin = dere.codigos()
    for conta, item in simulacao.DEPARA["contas"].items():
        assert "dere" in item, conta
        if item["destino"] != "subtotal" and item["dere"]:
            assert item["dere"] in fin.index, (conta, item["dere"])
            assert item["dere_confianca"] in {"alta", "media", "baixa"}


def test_divergencias_dere(dre, tmp_path):
    div = dere.divergencias(simulacao.DEPARA, dre)
    contas = set(div.conta)
    assert {"141840", "141862"} <= contas          # provisão não dedutível; PIS/Cofins dedutível na DeRE
    assert not contas & {"141859", "141858", "141831", "141843", "141864", "141865"}  # tratamentos iguais
    assert set(div.tratamento_atual) <= {"tributavel", "deducao", "vedada", "fora_base"}
    assert not (div.destino == "a_classificar").any()
    assert div.valor_acumulado.dropna().abs().is_monotonic_decreasing  # contas sem valor (outro leiaute) no fim
    assert div.valor_acumulado.isna().cummax().eq(div.valor_acumulado.isna()).all()


# ---------------------------------------------------------------- tratamento das perdas de crédito
@pytest.fixture(scope="module")
def sim2(dre):
    desp = simulacao.despesas_cosif(dre, TRI, FIX_COSIF, SEM_BRONZE)
    return simulacao.simular(pd.concat([simulacao.bases(dre, t) for t in ("proxy_pdd", "sem_deducao")],
                                       ignore_index=True), simulacao.creditos(desp))


@pytest.mark.parametrize("trat", ["proxy_pdd", "sem_deducao"])
def test_neutralidade_por_tratamento(sim2, trat):
    n = sim2[(sim2.cenario == "neutralidade") & (sim2.tratamento_perdas == trat)]
    assert len(n) == 4
    assert abs(n.debito.sum() - n.carga_atual.sum()) < 0.001
    for _, g in n.groupby("anomes"):
        assert abs(g.debito.sum() - g.carga_atual.sum()) < 0.001


def test_tratamentos_mudam_so_a_base_nova(sim2):
    n = sim2[sim2.cenario == "neutralidade"].set_index(["tratamento_perdas", "anomes", "chave"])
    p, s = n.loc["proxy_pdd"], n.loc["sem_deducao"]
    assert (p.carga_atual - s.carga_atual).abs().max() < 1e-9      # carga atual não depende da regra nova
    # sem_deducao devolve à base a PDD líquida deduzida no proxy (quando as duas bases são positivas)
    pos = (p.base_nova > 0) & (s.base_nova > 0)
    perdas = p.perdas_credito + p.perda_esperada_tvm
    assert ((s.base_nova - p.base_nova)[pos] - perdas[pos]).abs().max() < 0.01
    # alíquota neutra própria de cada tratamento: com mais base (PDD como despesa), alíquota menor
    a = n.reset_index().groupby(["tratamento_perdas", "anomes"]).aliquota_pct.first().unstack(0)
    assert (a.sem_deducao < a.proxy_pdd).all()


def test_divergencia_despesas_tributarias_justificada(dre):
    div = dere.divergencias(simulacao.DEPARA, dre).set_index("conta")
    for c in ("141862", "78220"):
        assert div.loc[c, "situacao"] == "justificada"
        assert "art. 12, §2º" in div.loc[c, "justificativa"] and "2027-2032" in div.loc[c, "justificativa"]
        assert simulacao.DEPARA["contas"][c]["destino"] == "fora_base"
    assert (div.drop(index=["141862", "78220"]).situacao == "aberta").all()


def test_depara_baixa_confianca(dre, tmp_path, monkeypatch):
    bc = dere.baixa_confianca(simulacao.DEPARA, dre)
    esperadas = {c for c, i in simulacao.DEPARA["contas"].items() if i.get("dere_confianca") == "baixa"}
    assert set(bc.conta) == esperadas and len(esperadas) > 0
    assert list(bc.columns) == ["conta", "descricao", "codigo_dere", "titulo_dere", "tratamento", "tratamento_dere",
                                "valor"]
    monkeypatch.setattr(ifdata, "dre_trimestral", lambda t, **kw: dre)
    simulacao.rodar(TRI, tmp_path, cache=FIX, rede=False, chaves=CHAVES)
    assert (tmp_path / "depara_baixa_confianca.csv").is_file()


def test_depara_revisao_dere():
    c = simulacao.DEPARA["contas"]
    esperado = {"78231": ("fora_base", "311211001"), "141854": ("tarifas_comissoes", "313100002"),
                "78211": ("despesas_arrendamento", "111111222"), "78227": ("regime_regular", "313200001")}
    for conta, (destino, cod) in esperado.items():
        assert (c[conta]["destino"], c[conta]["dere"], c[conta]["dere_confianca"]) == (destino, cod, "media")
    assert simulacao.classificar("78211") == ("deducao", "despesas_arrendamento")
    assert simulacao.classificar("78227")[0] == "regime_regular"
    assert "art. 183" in c["141857"]["premissa"]
    assert "7196000003" in c["141850"]["premissa"] and "7144000000" in c["141850"]["premissa"]
    assert c["141839"]["destino"] == "perda_esperada_tvm"
    for conta in ("141857", "141850", "78216"):                  # continuam como estavam
        assert c[conta]["dere_confianca"] == "baixa"
    assert not {"78231", "141854", "78211", "78227"} & set(dere.divergencias(simulacao.DEPARA).conta)


def test_saldos_estoque_provisao():
    contas = set(simulacao.DEPARA["auxiliares"]["estoque_provisao"])
    sd = ifdata.saldos(TRI, "rel2", contas, cache=FIX, rede=False, chaves=CHAVES)
    assert len(sd) == 4 and (sd.saldo < 0).all()               # perda esperada publicada com sinal negativo
    sd = sd.set_index(["anomes", "chave"])
    assert sd.loc[("202603", "safra"), "variacao"] != sd.loc[("202603", "safra"), "variacao"]  # sem 202512: NaN
    assert sd.loc[("202606", "safra"), "variacao"] == pytest.approx(
        sd.loc[("202606", "safra"), "saldo"] - sd.loc[("202603", "safra"), "saldo"])


def test_efeito_prazo(sim2):
    contas = set(simulacao.DEPARA["auxiliares"]["estoque_provisao"])
    est = ifdata.saldos(TRI, "rel2", contas, cache=FIX, rede=False, chaves=CHAVES)
    ep = simulacao.efeito_prazo(sim2, est).set_index(["anomes", "chave"])
    assert (ep.natureza == "ordem de grandeza").all()
    assert ep.loc["202603"].descasamento.isna().all()            # sem 202512 na fixture
    r = ep.loc[("202606", "safra")]
    aumento = -est.set_index(["anomes", "chave"]).loc[("202606", "safra"), "variacao"] / 1000.0
    assert r.proxy_baixa == pytest.approx(r.pdd_liquida - aumento)
    assert r.descasamento == pytest.approx((r.pdd_liquida - r.proxy_baixa) * r.aliquota_pct / 100)
