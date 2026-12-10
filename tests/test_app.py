"""Teste de fumaça do app Streamlit (uma aba por teste) e da publicação de dados agregados sem identificação."""
import importlib.util
import re
from pathlib import Path

import pandas as pd
import pytest

pytest.importorskip("streamlit")
from streamlit.testing.v1 import AppTest  # noqa: E402

from rtclab.fin import ifdata, simulacao  # noqa: E402

RAIZ = Path(__file__).parents[1]
APP = str(RAIZ / "app" / "streamlit_app.py")
FIX = Path(__file__).parent / "fixtures" / "ifdata"
PUB = RAIZ / "dados_publicados"

spec = importlib.util.spec_from_file_location("publicar_dados", RAIZ / "scripts" / "publicar_dados.py")
publicar_dados = importlib.util.module_from_spec(spec)
spec.loader.exec_module(publicar_dados)

NOMES = {n for n, _ in ifdata.INSTITUICOES.values()} | {
    "Safra", "Itaú", "Itau", "Unibanco", "Bradesco", "Santander", "BTG", "Pactual", "Banco do Brasil",
    "Econômica", "Votorantim", "Daycoval"}
CNPJS = {c for _, c in ifdata.INSTITUICOES.values()}
CHAVES = set(ifdata.INSTITUICOES) - {"caixa", "abc"}   # palavras comuns; "Caixa" e "ABC" entram por grafia exata


def _identificadores(texto: str) -> list[str]:
    achados = [n for n in NOMES if re.search(rf"\b{re.escape(n)}\b", texto, re.IGNORECASE)]
    achados += re.findall(r"\b(?:Caixa|ABC)\b", texto)
    achados += [c for c in CNPJS if re.search(rf"(?<!\d){c}(?!\d)", texto)]
    achados += re.findall(r"\bC\d{7}\b", texto)
    achados += [k for k in CHAVES if re.search(rf"\b{k}\b", texto)]
    return achados


def _app(monkeypatch, nominal=False) -> AppTest:
    monkeypatch.delenv("IVA_MODO_NOMINAL", raising=False)
    if nominal:
        monkeypatch.setenv("IVA_MODO_NOMINAL", "1")
    at = AppTest.from_file(APP, default_timeout=60).run()
    assert not at.exception
    return at


def _num(texto: str) -> float:
    """Valor numérico de um texto no padrão brasileiro ("−R$ 1,2 bi", "6,3%", "+19%")."""
    return float(re.sub(r"[^\d,\-]", "", texto.replace("−", "-").replace(".", "")).replace(",", "."))


def _valores(tabela_df) -> list:
    return tabela_df.value.to_numpy().tolist()


# ---------- publicação ----------
def _sim_fixture():
    dre = ifdata.dre_trimestral(["202603", "202606"], cache=FIX, rede=False, chaves=["safra", "daycoval"])
    desp = simulacao.despesas_cosif(dre, ["202603", "202606"], cosif_cache=FIX.parent / "cosif",
                                    cosif_bronze=FIX.parent / "cosif_inexistente")
    return simulacao.simular(pd.concat([simulacao.bases(dre, t) for t in ("proxy_pdd", "sem_deducao")],
                                       ignore_index=True), simulacao.creditos(desp))


def test_publicar_sem_coluna_por_instituicao(tmp_path):
    sim = _sim_fixture()
    prazo = simulacao.efeito_prazo(sim, ifdata.saldos(["202603", "202606"], "rel2", set(simulacao.DEPARA["auxiliares"][
        "estoque_provisao"]), cache=FIX, rede=False, chaves=["safra", "daycoval"]))
    arqs = publicar_dados.publicar(sim, prazo, pd.Series({"202603": 10.0, "202606": 20.0}), tmp_path)
    assert {a.name for a in arqs} == {"agregado_fin.csv", "distribuicao_variacao.csv", "efeito_prazo_grupo.csv"}
    agg = pd.read_csv(tmp_path / "agregado_fin.csv")
    assert (agg.n_instituicoes == 2).all() and len(agg) == 2 * 6 * 2   # trimestre × cenário × tratamento
    soma = sim[(sim.cenario == "neutralidade") & (sim.tratamento_perdas == "proxy_pdd") & (sim.anomes == "202606")]
    linha = agg[(agg.cenario == "neutralidade") & (agg.tratamento_perdas == "proxy_pdd") & (agg.anomes == 202606)]
    assert linha.base_nova.iat[0] == pytest.approx(soma.base_nova.sum(), abs=1e-3)
    assert linha.receita_141857.iat[0] == 20.0
    leg = agg[(agg.cenario == "legal_2027") & (agg.tratamento_perdas == "proxy_pdd")]
    assert (leg.credito_aquisicoes > 0).all()
    assert ((leg.variacao_sem_credito_rs - leg.credito_aquisicoes - leg.variacao_rs).abs() < 0.01).all()
    for a in arqs:
        assert _identificadores(a.read_text(encoding="utf-8")) == [], a.name


@pytest.mark.parametrize("arq", ["agregado_fin", "distribuicao_variacao", "efeito_prazo_grupo",
                                 "reconciliacao_aliquota", "aquisicoes_subcontas"])
def test_dados_publicados_sem_identificacao(arq):
    f = PUB / f"{arq}.csv"
    assert f.is_file()
    df = pd.read_csv(f)
    proibidas = {"chave", "instituicao", "cod_conglomerado", "is_safra", "cnpj", "banco"}
    assert not proibidas & set(df.columns)
    assert _identificadores(f.read_text(encoding="utf-8")) == []
    textuais = df.select_dtypes(object).drop(columns=["descricao"], errors="ignore")
    vocabulario = {"neutralidade", "neutralidade_mais_10", "neutralidade_menos_10", "legal_2027", "legal_2033_teto",
                   "legal_2033_cgibs", "proxy_pdd", "sem_deducao", "ordem de grandeza"}
    if arq == "reconciliacao_aliquota":
        vocabulario |= set(df.hipotese) | {"referência", "a", "b", "c", "d", "combinada", "ano", "resíduo", "final",
                                           "resíduo final"}
    if arq == "aquisicoes_subcontas":   # subcontas do plano Cosif, sem instituição
        assert df.conta.astype(str).str.match(r"^817\d{7}$").all()
        vocabulario |= set(df.nome_conta) | {"alta", "media", "baixa"}
        textuais = textuais.drop(columns=["cClassTrib"], errors="ignore")
    assert set(textuais.to_numpy().ravel()) <= vocabulario
    if "n_instituicoes" in df:
        assert df.n_instituicoes.max() <= 10


def test_dados_publicados_cenarios_legais():
    agg = pd.read_csv(PUB / "agregado_fin.csv")
    leg = agg[agg.cenario.str.startswith("legal_")].set_index(["cenario", "tratamento_perdas", "anomes"])
    assert set(leg.aliquota_pct.round(3)) == {10.85, 12.5}
    assert set(leg.xs("legal_2027").reducao_iss_pp.round(3)) == {2.0}
    for c in ("legal_2033_teto", "legal_2033_cgibs"):
        assert set(leg.xs(c).reducao_iss_pp.round(3)) == {0.0}
        assert (leg.xs(c).iss_remanescente == 0).all()
    # crédito: maior em 2033 (CGIBS > teto > 2027); variação com crédito abaixo do limite superior sem crédito
    cr = leg.groupby(level="cenario").credito_aquisicoes.sum()
    assert cr["legal_2033_cgibs"] > cr["legal_2033_teto"] > cr["legal_2027"] > 0
    assert (leg.variacao_rs < leg.variacao_sem_credito_rs).all()
    assert (leg.variacao_credito_70_rs > leg.variacao_rs).all()
    # débito = base × soma − parcela sujeita ao ISS × redução; variação inclui o ISS remanescente
    r = leg.xs("legal_2027")
    assert ((r.base_nova * 0.1085 - r.base_iss * 0.02 - r.debito).abs() < 0.01 * 20).all()   # soma de 10 arredondadas
    assert ((r.debito + r.iss_remanescente - r.carga_atual - r.credito_aquisicoes - r.variacao_rs).abs() < 0.01).all()
    rec = pd.read_csv(PUB / "reconciliacao_aliquota.csv").set_index(["tratamento_perdas", "hipotese"])
    assert rec.loc[("proxy_pdd", "referencia"), "aliquota_min_pct"] == pytest.approx(6.268, abs=1e-3)
    assert rec.loc[("proxy_pdd", "referencia"), "aliquota_max_pct"] == pytest.approx(6.498, abs=1e-3)


# ---------- abas ----------
def test_abas_existem_sem_modo_nominal(monkeypatch):
    at = _app(monkeypatch)
    assert [t.label for t in at.tabs] == ["Visão geral", "Simulador financeiro", "Sensibilidade", "Efeito de prazo",
                                          "Não financeiras", "Premissas"]


def test_modo_nominal_exige_variavel_e_arquivo(monkeypatch, tmp_path):
    ranking = RAIZ / "saidas" / "fin_ranking.csv"
    if not ranking.is_file():
        pytest.skip("saidas/fin_ranking.csv ausente")
    at = _app(monkeypatch, nominal=True)
    assert at.tabs[-1].label == "Por instituição" and len(at.tabs) == 7
    assert not _app(monkeypatch).tabs[-1].label == "Por instituição"
    # variável ligada mas sem o arquivo: a aba não aparece
    app_src = (RAIZ / "app" / "streamlit_app.py").read_text(encoding="utf-8")
    assert "os.environ.get(\"IVA_MODO_NOMINAL\") == \"1\" and RANKING.is_file()" in app_src


def test_aba_visao_geral(monkeypatch):
    at = _app(monkeypatch)
    texto = " ".join(m.value for m in at.tabs[0].markdown)
    assert "arts. 181" in texto and "IF.data" in texto and "R$ mil" in texto
    assert "10,850%" in texto and "12,500%" in texto and "§ 10" in texto and "LC 227/2026" in texto
    assert "não foi publicada" not in texto


def test_aba_simulador(monkeypatch):
    at = _app(monkeypatch)
    sl = {s.key: s for s in at.slider}
    assert sl["sim_aliquota"].min == 0.0 and sl["sim_aliquota"].max == 15.0
    assert sl["sim_parcela"].min == 0 and sl["sim_parcela"].max == 100
    assert {s.key for s in at.selectbox} >= {"sim_tratamento"}
    antes = at.tabs[1].metric[0].value
    assert at.tabs[1].metric[1].value == "+0,1%"
    assert any("com crédito, 2027" in m.label for m in at.tabs[1].metric)
    assert sum("com crédito, 2033" in m.label for m in at.tabs[1].metric) == 2
    assert any("limite superior sem o crédito das aquisições" in c.value for c in at.tabs[1].caption)
    assert any("art. 233" in c.value and "§ 10" in c.value for c in at.tabs[1].caption)
    at.slider(key="sim_aliquota").set_value(9.0).run()
    assert not at.exception and at.tabs[1].metric[0].value != antes
    # a alíquota neutra separa a queda do aumento de carga
    neutra = _num(at.tabs[1].metric[2].value)
    at.slider(key="sim_aliquota").set_value(neutra - 0.5).run()
    assert _num(at.tabs[1].metric[0].value) < 0
    at.slider(key="sim_aliquota").set_value(neutra + 0.5).run()
    assert _num(at.tabs[1].metric[0].value) > 0
    at.selectbox(key="sim_tratamento").select("sem_deducao").run()
    assert not at.exception and _num(at.tabs[1].metric[2].value) < neutra
    n_neutra = at.tabs[1].metric[2].value
    at.slider(key="sim_parcela").set_value(100).run()
    assert not at.exception and _num(at.tabs[1].metric[2].value) > _num(n_neutra)   # base menor, alíquota neutra maior


def test_aba_sensibilidade(monkeypatch):
    at = _app(monkeypatch)
    assert len(at.tabs[2].radio) == 1
    for cen in ("neutralidade_mais_10", "neutralidade_menos_10"):
        at.radio(key="sens_cenario").set_value(cen).run()
        assert not at.exception


def test_aba_efeito_prazo(monkeypatch):
    at = _app(monkeypatch)
    texto = " ".join(m.value for m in at.tabs[3].markdown)
    assert "411210002" in texto and "4.966" in texto and "art. 192, V" in texto
    assert at.tabs[3].metric[0].value == "R$ 3,2 bi"
    assert at.tabs[3].metric[1].value == "5,9%"   # < 10%: uma casa decimal


def test_aba_nao_financeiras(monkeypatch):
    at = _app(monkeypatch)
    assert len(at.tabs[4].multiselect) == 1
    at.multiselect(key="naofin_cat").set_value(["lacuna real"]).run()
    assert not at.exception


def test_aba_premissas(monkeypatch):
    at = _app(monkeypatch)
    assert len(at.tabs[5].multiselect) == 1
    leg = at.tabs[5].dataframe[0].value
    assert list(leg["soma IBS+CBS"]) == ["10,850%", "10,850%", "11,000%", "11,150%", "11,300%", "11,500%", "12,500%"]
    assert list(leg["soma nos sujeitos ao ISS"])[:2] == ["8,850%", "8,850%"]
    assert set(leg.status) == {"confirmado"}
    at.multiselect(key="prem_status").set_value(["a_confirmar"]).run()
    assert not at.exception
