"""Simulação financeira com fixture gravada do IF.data (Safra e Daycoval, 202603 e 202606), sem rede."""
import json
from pathlib import Path

import pandas as pd
import pytest

from rtclab.fin import ifdata, simulacao
from rtclab.fin.regime_especifico import PARAM

FIX = Path(__file__).parent / "fixtures" / "ifdata"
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
        assert item.get("artigo", "a_confirmar") == "a_confirmar" or item.get("status") == "a_confirmar", conta


def test_outros_resultados_homogeneo_entre_leiautes():
    contas = simulacao.DEPARA["contas"]
    for conta in ("141850", "78207", "78212", "78231", "78211"):
        assert contas[conta]["destino"] == "outros_resultados_intermediacao", conta
        assert "art. 182" in contas[conta]["justificativa"]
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


def test_carga_atual_premissa(sim):
    s = sim.iloc[0]
    assert s.fonte_carga == "premissa assumida"
    assert s.carga_atual == pytest.approx(0.0465 * max(s.receitas - s.deducoes, 0) + 0.05 * max(s.tarifas_comissoes, 0))


def test_ranking_e_saidas(dre, tmp_path, monkeypatch):
    monkeypatch.setattr(ifdata, "dre_trimestral", lambda t, **kw: dre)
    sim, rk = simulacao.rodar(TRI, tmp_path)
    assert (tmp_path / "fin_simulacao.csv").is_file() and (tmp_path / "fin_ranking.csv").is_file()
    diag = pd.read_csv(tmp_path / "diag_a_classificar.csv", dtype={"conta": str, "trimestre": str})
    assert list(diag.columns) == ["instituicao", "trimestre", "conta", "nome_conta", "valor"]
    assert "141850" not in set(diag.conta)
    assert diag.valor.abs().is_monotonic_decreasing
    n = rk[rk.cenario == "neutralidade"]
    assert list(n.posicao) == [1, 2]
    assert n.variacao_carga_pct.is_monotonic_decreasing
    assert n.is_safra.sum() == 1
