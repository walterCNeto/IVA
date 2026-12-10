from pathlib import Path

import pandas as pd
import pytest

from rtclab.fin.regime_especifico import apurar

CSV = Path(__file__).parents[1] / "cenarios/financeiras/banco_exemplo.csv"


def test_base_exclui_vedadas_e_reversao_sem_deducao():
    r = apurar(pd.read_csv(CSV), 2027, aliquota=0.10)
    # receitas: 1200+5400+800+150+90 (recuperação sem flag sai) = 7640
    assert r.receitas == 7640.000
    # art. 202: captação 3100 rateada por (crédito 5400 + TVM 800 + câmbio 150) / 7640; tarifas e reversão não
    # têm dedução de captação. Perdas 700 integrais; administrativas vedadas.
    fator = (5400 + 800 + 150) / 7640
    assert r.fator_rateio_captacao == pytest.approx(fator)
    assert r.deducoes == round(3100 * fator + 700, 3)
    assert r.base == round(7640 - 3100 * fator - 700, 3)
    assert r.debito == round(0.10 * (7640 - 3100 * fator - 700), 3)
    assert r.a_recolher == round(r.debito - 25, 3)
    assert any("art. 186" in a for a in r.avisos)
    assert any("vedadas" in a for a in r.avisos)
    assert any("art. 202" in a for a in r.avisos)


def _df(linhas):
    return pd.DataFrame([{"tipo": t, "linha": l, "valor": v, "flag": ""} for t, l, v in linhas])


def test_rateio_captacao_art_202():
    so_credito = _df([("receita", "intermediacao_credito", 1000.0), ("deducao", "despesas_captacao", 600.0)])
    assert apurar(so_credito, 2027, 0.1).deducoes == 600.000  # fator 1: toda receita tem dedução de captação

    misto = _df([("receita", "intermediacao_credito", 750.0), ("receita", "tarifas_comissoes", 250.0),
                 ("deducao", "despesas_captacao", 600.0), ("deducao", "perdas_credito", 100.0)])
    r = apurar(misto, 2027, 0.1)
    assert r.fator_rateio_captacao == 0.75
    assert r.deducoes == 600 * 0.75 + 100  # perdas de crédito não são rateadas
    assert r.base == 1000 - 550

    # linha pelo valor líquido negativa não distorce a proporção
    neg = _df([("receita", "intermediacao_credito", 800.0), ("receita", "tarifas_comissoes", 200.0),
               ("receita", "outros_resultados_intermediacao", -300.0), ("deducao", "despesas_captacao", 100.0)])
    assert apurar(neg, 2027, 0.1).fator_rateio_captacao == 0.8

    sem_receita = _df([("deducao", "despesas_captacao", 100.0)])
    assert apurar(sem_receita, 2027, 0.1).fator_rateio_captacao == 1.0


def test_parametros_base_legal_confirmada():
    from rtclab.fin.regime_especifico import PARAM
    d = PARAM["deducoes"]
    assert d["despesas_captacao"] == {"artigo": "192, I", "status": "confirmado", "rateio": "art_202"}
    assert d["despesas_cambio"]["artigo"] == "192, II" and d["custos_tvm_derivativos"]["artigo"] == "192, III"
    assert "286, V" in d["perdas_credito"]["artigo"]
    assert d["sinistros_resseguro"]["status"] == "a_confirmar"
    assert all(v["status"] == "confirmado" for k, v in d.items() if k != "sinistros_resseguro")
    f = PARAM["fonte_legal"]
    assert (f["base_calculo"]["artigo"], f["reversoes"]["artigo"], f["vedacao_despesas"]["artigo"],
            f["rateio_captacao"]["artigo"]) == ("185", "186", "187", "202")
    assert PARAM["receitas"]["outros_resultados_intermediacao"]["artigo"] == "182 e 192"


def test_aliquota_legal_art_233():
    from rtclab.fin.regime_especifico import PARAM, aliquota_legal, fracao_iss
    esperado = {2027: (0.1085, 0.020), 2028: (0.1085, 0.020), 2029: (0.1100, 0.018), 2030: (0.1115, 0.016),
                2031: (0.1130, 0.014), 2032: (0.1150, 0.012), 2033: (0.1250, 0.0)}
    for ano, (soma, red) in esperado.items():
        assert aliquota_legal(ano) == (soma, red), ano
        assert PARAM["aliquota_total"][ano]["status"] == "confirmado"
    assert aliquota_legal(2040) == (0.1250, 0.0)          # art. 189, II
    assert (fracao_iss(2027), fracao_iss(2030), fracao_iss(2033)) == (1.0, 0.8, 0.0)
    assert PARAM["exclusoes_par9"]["artigo"] == "233, § 9º"


def test_debito_com_aliquota_legal_e_par10():
    r = apurar(pd.read_csv(CSV), 2027)                    # alíquota do art. 233, sem --aliquota
    assert r.aliquota == 0.1085 and r.reducao_iss == 0.02
    assert r.base_iss == 1200.000                          # tarifas_comissoes do exemplo
    assert r.debito == round(r.base * 0.1085 - 1200 * 0.02, 3)
    assert any("§ 10" in a for a in r.avisos)
    r33 = apurar(pd.read_csv(CSV), 2033)
    assert r33.debito == round(r33.base * 0.125, 3)
    assert apurar(pd.read_csv(CSV), 2027, aliquota=0.1).debito == round(r.base * 0.1, 3)  # --aliquota: sem § 10


def test_exclusoes_par9():
    df = _df([("receita", "intermediacao_credito", 1000.0), ("receita", "tarifas_comissoes", 200.0),
              ("deducao", "despesas_captacao", 400.0)])
    sem = apurar(df, 2027)
    com = apurar(df, 2027, exclusoes_par9=True)
    iss = 0.05 * 200
    assert com.iss_excluido == iss
    assert com.base_tributavel == pytest.approx((sem.base - iss) / 1.1085, abs=1e-3)
    assert com.base_iss == pytest.approx((200 - iss) / 1.1085, abs=1e-3)
    assert com.debito == pytest.approx(0.1085 * (sem.base - iss) / 1.1085 - 0.02 * (200 - iss) / 1.1085, abs=1e-3)
    assert com.debito < sem.debito and any("§ 9º" in a for a in com.avisos)
    c33 = apurar(df, 2033, exclusoes_par9=True)            # ISS extinto: só o IBS/CBS sai da base
    assert c33.iss_excluido == 0.0
    assert c33.debito == pytest.approx(0.125 * sem.base / 1.125, abs=1e-3)


def test_tratamento_perdas():
    df = _df([("receita", "intermediacao_credito", 1000.0), ("deducao", "despesas_captacao", 300.0),
              ("deducao", "perdas_credito", 200.0)])
    proxy = apurar(df, 2027, 0.1)                                   # padrão
    assert proxy.tratamento_perdas == "proxy_pdd"
    assert proxy.base == 500.000
    assert any("premissa assumida" in a and "192, III e V" in a and "186" in a for a in proxy.avisos)
    sem = apurar(df, 2027, 0.1, tratamento_perdas="sem_deducao")
    assert sem.base == 700.000 and sem.deducoes == 300.000      # teto: perdas não deduzem
    assert any("sem_deducao" in a for a in sem.avisos)
    with pytest.raises(ValueError):
        apurar(df, 2027, 0.1, tratamento_perdas="outro")


def test_parametros_tratamento_perdas_e_decreto():
    from rtclab.fin.regime_especifico import PARAM
    tp = PARAM["tratamento_perdas"]
    assert tp["padrao"] == "proxy_pdd" and set(tp["opcoes"]) == {"proxy_pdd", "sem_deducao"}
    assert tp["opcoes"]["proxy_pdd"]["status"] == "premissa_assumida"
    assert PARAM["fonte_legal"]["decreto_12955_art286"]["status"] == "confirmado"


def test_sem_deducao_exclui_perda_esperada_tvm():
    df = _df([("receita", "tvm_derivativos", 1000.0), ("deducao", "perda_esperada_tvm", 150.0),
              ("deducao", "custos_tvm_derivativos", 50.0)])
    assert apurar(df, 2027, 0.1).base == 800.000                                   # proxy: deduz as duas
    sem = apurar(df, 2027, 0.1, tratamento_perdas="sem_deducao")
    assert sem.base == 950.000            # a provisão de TVM sai; a perda efetiva (custos_tvm) continua


def test_despesa_arrendamento_como_deducao_tem_mesmo_efeito():
    liquido = _df([("receita", "arrendamento_financeiro", 500.0),
                   ("receita", "outros_resultados_intermediacao", -120.0)])
    deducao = _df([("receita", "arrendamento_financeiro", 500.0), ("deducao", "despesas_arrendamento", 120.0)])
    assert apurar(liquido, 2027, 0.1).base == apurar(deducao, 2027, 0.1).base == 380.000
