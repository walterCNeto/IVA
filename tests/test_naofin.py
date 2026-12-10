"""Cenários não financeiros: validação do leiaute e consolidação sobre respostas gravadas.

As respostas em tests/fixtures foram gravadas da calculadora local (observabilidade);
os testes não chamam a API.
"""
import json
from pathlib import Path

import pandas as pd
import pytest

from rtclab.naofin.cenarios import consolidar, gravar_lacunas, lacunas

RAIZ = Path(__file__).parents[1]
CENARIOS = RAIZ / "cenarios/nao_financeiras"
FIXTURES = Path(__file__).parent / "fixtures"
SETORES = ["varejo_alimentar", "industria", "construcao", "saude", "educacao", "saas_b2b"]


def _op(nome):
    return json.loads((CENARIOS / f"{nome}.json").read_text(encoding="utf-8"))


def _resp(nome):
    return json.loads((FIXTURES / f"{nome}.json").read_text(encoding="utf-8"))


@pytest.mark.parametrize("nome", SETORES)
def test_leiaute_do_cenario(nome):
    op = _op(nome)
    assert op["dhFatoGerador"].startswith("2027-")
    assert 5 <= len(op["itens"]) <= 10
    assert [i["numero"] for i in op["itens"]] == list(range(1, len(op["itens"]) + 1))
    for i in op["itens"]:
        assert ("ncm" in i) != ("nbs" in i)
        assert i["cst"] == i["cClassTrib"][:3]
        assert set(i["aliquotasNominais"]) >= {"cbs", "ibsEstadual", "ibsMunicipal"}


@pytest.mark.parametrize("nome", SETORES)
def test_cenarios_confirmados_sem_erro(nome):
    linhas = consolidar(nome, _op(nome), _resp(nome))
    assert len(linhas) == len(_op(nome)["itens"])
    assert {l["estado"] for l in linhas} == {"CALCULO_SIMULADO"}
    assert all(l["erro"] == "" for l in linhas)


def test_setores_cobrem_tratamentos():
    cc = {s: {i["cClassTrib"] for i in _op(s)["itens"]} for s in SETORES}
    assert {"200003", "200014", "200035", "000001", "410008"} <= cc["varejo_alimentar"]
    assert {"410004", "410002", "410003", "410016"} <= cc["industria"]
    assert {"200029", "200030", "200009", "200032"} <= cc["saude"]
    assert {"200028", "200025"} <= cc["educacao"]
    assert {"200044", "410027", "200052"} <= cc["saas_b2b"]


def test_consolidar_educacao_reducao_60():
    linhas = consolidar("educacao", _op("educacao"), _resp("educacao"))
    l = linhas[0]
    # 1800 * 8,8% * (1 - 60%) = 63,360 de CBS; IBS (0,05%+0,05%) * 40% * 1800 = 0,720
    assert l["vBC"] == 1800.000
    assert l["vCBS"] == 63.360
    assert l["vIBS"] == 0.720
    assert l["carga_efetiva"] == 0.036


def test_consolidar_aliquota_zero_cesta():
    linhas = consolidar("varejo", _op("varejo_alimentar"), _resp("varejo_alimentar"))
    arroz = linhas[0]
    assert arroz["cClassTrib"] == "200003"
    assert arroz["vCBS"] == 0.000 and arroz["vIBS"] == 0.000


def _linhas_com_erros():
    resp = {"objetos": [
        {"nObj": 1, "estadoItem": "CALCULO_SIMULADO", "tribCalc": {"IBSCBS": {"gIBSCBS": {
            "vBC": "100.00", "vIBS": "0.10", "gCBS": {"vCBS": "8.80"}}}}},
        {"nObj": 2, "estadoItem": "CALCULO_SIMULADO", "tribCalc": {"IBSCBS": {"gIBSCBS": {
            "vBC": "50.0005", "vIBS": "0.05", "gCBS": {"vCBS": "4.40"}}}}},
        {"nObj": 3, "estadoItem": "INCONSISTENCIA_ENTRADA", "erros": [{"code": "REG-011"}]},
        {"nObj": 4, "estadoItem": "INCONSISTENCIA_ENTRADA", "erros": [{"code": "REG-011"}]},
        {"nObj": 5, "estadoItem": "NAO_IMPLEMENTADO", "erros": [{"code": "CAL-007"}]},
    ]}
    op = {"itens": [
        {"numero": 1, "ncm": "1", "cClassTrib": "000001", "baseCalculo": 100.0},
        {"numero": 2, "ncm": "2", "cClassTrib": "000001", "baseCalculo": 50.0},
        {"numero": 3, "ncm": "3", "cClassTrib": "200035", "baseCalculo": 80.0},
        {"numero": 4, "ncm": "4", "cClassTrib": "200035", "baseCalculo": 20.0},
        {"numero": 5, "ncm": "5", "cClassTrib": "620001", "baseCalculo": 10.0},
    ]}
    return pd.DataFrame(consolidar("x", op, resp))


def test_lacunas_agrupa_estado_erro_por_cclasstrib():
    g = lacunas(_linhas_com_erros()).set_index(["cClassTrib", "estadoItem", "erro"])
    assert len(g) == 3
    ok = g.loc[("000001", "CALCULO_SIMULADO", "")]
    assert ok["itens"] == 2 and ok["vBC"] == 150.001  # 100 + round(50.0005, 3)
    reg = g.loc[("200035", "INCONSISTENCIA_ENTRADA", "REG-011")]
    assert reg["itens"] == 2 and reg["vBC"] == 0.000 and reg["baseCalculo"] == 100.000
    assert g.loc[("620001", "NAO_IMPLEMENTADO", "CAL-007")]["itens"] == 1


def test_gravar_lacunas_csv_com_tres_casas(tmp_path):
    arq = gravar_lacunas(_linhas_com_erros(), tmp_path / "saidas")
    assert arq.name == "lacunas.csv"
    txt = arq.read_text(encoding="utf-8").splitlines()
    assert txt[0] == "cClassTrib,estadoItem,erro,itens,vBC,baseCalculo"
    assert "000001,CALCULO_SIMULADO,,2,150.001,150.000" in txt


def test_lacunas_dos_fixtures_sem_inconsistencias(tmp_path):
    linhas = []
    for s in SETORES:
        linhas += consolidar(s, _op(s), _resp(s))
    g = lacunas(pd.DataFrame(linhas))
    assert g["itens"].sum() == sum(len(_op(s)["itens"]) for s in SETORES)
    assert set(g["estadoItem"]) == {"CALCULO_SIMULADO"}
    assert set(g["erro"]) == {""}


def test_lacunas_roadmap_tem_estado_diferente_de_calculo_simulado(tmp_path):
    linhas = consolidar("lacunas_roadmap", _op("lacunas_roadmap"), _resp("lacunas_roadmap"))
    assert len(linhas) == len(_op("lacunas_roadmap")["itens"]) >= 8
    arq = gravar_lacunas(pd.DataFrame(linhas), tmp_path / "saidas")
    estados = set(pd.read_csv(arq, keep_default_na=False)["estadoItem"])
    assert estados - {"CALCULO_SIMULADO"}


def test_lacunas_roadmap_zfm_e_imposto_seletivo():
    op, resp = _op("lacunas_roadmap"), _resp("lacunas_roadmap")
    itens = {i["numero"]: i for i in op["itens"]}
    assert itens[4]["tributacaoRegular"] == itens[6]["tributacaoRegular"] == {"cst": "000", "cClassTrib": "000001"}
    assert itens[7]["impostoSeletivo"]["cClassTrib"] == "000001"
    linhas = {l["item"]: l for l in consolidar("lacunas_roadmap", op, resp)}
    assert linhas[4]["estado"] == linhas[6]["estado"] == "CALCULO_SIMULADO"
    assert linhas[7]["erro"] == "REG-035"  # alíquota do IS ainda não definida em lei
    assert linhas[7]["baseCalculo"] == 120000.0
