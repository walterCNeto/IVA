"""Crédito sobre aquisições: de-para das subcontas Cosif 8.1.7, leitura do balancete e cálculo do crédito."""
from pathlib import Path

import pandas as pd
import pytest

from rtclab.fin import aquisicoes, cosif

FIX = Path(__file__).parent / "fixtures" / "cosif"
SEM_BRONZE = Path(__file__).parent / "fixtures" / "cosif_inexistente"
CODIGOS = {"C0080109": "safra", "C0081744": "daycoval"}
DEP = aquisicoes.DEPARA


@pytest.fixture(scope="module")
def desp():
    return cosif.despesas_trimestrais(["202603", "202606"], CODIGOS, FIX, SEM_BRONZE)


def test_depara_tem_confianca_e_justificativa():
    for conta, s in DEP["subcontas"].items():
        assert len(conta) == 10 and conta.startswith("817")
        assert s["confianca"] in {"alta", "media", "baixa"}
        if s["creditavel"]:
            assert {"cClassTrib"} <= set(s["item"]) and ({"nbs", "ncm"} & set(s["item"]))
            assert conta in DEP["calculadora"]["subcontas"]
        else:
            assert s.get("justificativa")


def test_aliquotas_do_credito():
    a = DEP["aliquotas_credito"]
    assert a["2027"]["total"] == pytest.approx(11.4) and a["2027"]["cbs"] == pytest.approx(11.3)
    assert a["2033_teto"]["total"] == pytest.approx(26.5) and a["2033_cgibs"]["total"] == pytest.approx(27.91)
    for c, v in a.items():
        assert v["cbs"] + v["ibs_uf"] + v["ibs_mun"] == pytest.approx(v["total"], abs=1e-6)
    assert aquisicoes.FRACAO_REGULAR == 1.0 and aquisicoes.FRACAO_SENSIBILIDADE == 0.7


def test_aliquota_efetiva_com_reducao():
    calc = DEP["calculadora"]["subcontas"]
    for conta, por_cen in calc.items():
        for cen, v in por_cen.items():
            nominal = DEP["aliquotas_credito"][cen]["total"]
            assert v["aliquota_efetiva_pct"] == pytest.approx(nominal * (1 - v["reducao_pct"] / 100), abs=1e-3)
    assert aquisicoes.aliquota_efetiva("8170600002", "2027") == pytest.approx(0.0342)    # aluguéis, 70%
    assert aquisicoes.aliquota_efetiva("8173300000", "2027") == 0.0                      # pessoal


def test_cosif_desacumula_e_fecha_total(desp):
    bruto = {m: pd.read_csv(FIX / f"{m}.csv", dtype={"conta": str}).set_index(["cod_congl", "conta"]).saldo
             for m in ("202603", "202606")}
    d = desp.set_index(["anomes", "cod_congl", "conta"]).despesa
    k = ("C0080109", "8173900008")
    assert d[("202603", *k)] == pytest.approx(-bruto["202603"][k] / 1000)
    assert d[("202606", *k)] == pytest.approx(-(bruto["202606"][k] - bruto["202603"][k]) / 1000)
    x = desp[desp.conta.str.startswith("817")]
    tot = x[x.conta == "8170000004"].groupby(["anomes", "chave"]).despesa.sum()
    sub = x[x.conta != "8170000004"].groupby(["anomes", "chave"]).despesa.sum()
    assert (sub - tot).abs().max() < 1e-6


def test_credito_por_subconta(desp):
    c = aquisicoes.credito(desp).set_index(["anomes", "chave"])
    d = aquisicoes.classificar(desp)
    cr = d[d.tipo == "creditavel"]
    for (a, k), g in cr.groupby(["anomes", "chave"]):
        esp = sum(r.despesa * aquisicoes.aliquota_efetiva(r.conta, "2033_teto") for r in g.itertuples())
        assert c.loc[(a, k), "credito_2033_teto"] == pytest.approx(esp)
    assert (c.credito_2027 < c.credito_2033_teto).all() and (c.credito_2033_teto < c.credito_2033_cgibs).all()
    c70 = aquisicoes.credito(desp, 0.7).set_index(["anomes", "chave"])
    assert (c70.credito_2027 - 0.7 * c.credito_2027).abs().max() < 1e-6
    assert (c.despesa_creditavel < c.despesa_817).all()


def test_imputa_composicao_sem_subconta(desp):
    so_total = desp[(desp.anomes == "202606") & (desp.conta == "8170000004")].assign(anomes="202412")
    d = aquisicoes.imputar_composicao(pd.concat([desp, so_total], ignore_index=True))
    imp = d[(d.anomes == "202412") & (d.composicao == "imputada")]
    assert set(imp.chave) == set(CODIGOS.values())
    tot = so_total.set_index("chave").despesa
    assert (imp.groupby("chave").despesa.sum() - tot).abs().max() < 1e-6


def test_subconta_nao_mapeada_falha(desp):
    extra = desp.iloc[[0]].assign(conta="8179999999")
    with pytest.raises(ValueError):
        aquisicoes.credito(pd.concat([desp, extra]))
