"""Relatório financeiro: o documento em docs/ não pode identificar instituições."""
import importlib.util
import json
import re
from pathlib import Path

import pytest

from rtclab.fin import ifdata, simulacao

RAIZ = Path(__file__).parents[1]
FIX = Path(__file__).parent / "fixtures" / "ifdata"
DOC = RAIZ / "docs" / "relatorio_financeiras.md"

spec = importlib.util.spec_from_file_location("relatorio_fin", RAIZ / "scripts" / "relatorio_fin.py")
relatorio_fin = importlib.util.module_from_spec(spec)
spec.loader.exec_module(relatorio_fin)

NOMES = {n for n, _ in ifdata.INSTITUICOES.values()} | {
    "Safra", "Itaú", "Itau", "Unibanco", "Bradesco", "Santander", "BTG", "Pactual", "Banco do Brasil", "Caixa",
    "Econômica", "Votorantim", "Daycoval", "ABC"}
CNPJS = {c for _, c in ifdata.INSTITUICOES.values()}
CHAVES = set(ifdata.INSTITUICOES)


def _codigos_fixture() -> set[str]:
    return {r["CodConglomeradoPrudencial"] for t in FIX.iterdir()
            for r in json.loads((t / "cadastro.json").read_text(encoding="utf-8"))["value"]}


def _identificadores(texto: str) -> list[str]:
    achados = [n for n in NOMES if re.search(rf"\b{re.escape(n)}\b", texto, re.IGNORECASE)]
    achados += [c for c in CNPJS if re.search(rf"(?<!\d){c}(?!\d)", texto)]
    achados += [c for c in _codigos_fixture() if c in texto]
    achados += re.findall(r"\bC\d{7}\b", texto)  # padrão de código de conglomerado do IF.data
    achados += [k for k in CHAVES if re.search(rf"\b{k}\b", texto)]
    return achados


def test_relatorio_em_docs_sem_identificacao():
    assert DOC.is_file()
    texto = DOC.read_text(encoding="utf-8")
    assert _identificadores(texto) == []
    assert "Banco A" in texto and "Banco J" in texto


def test_relatorio_gerado_da_fixture_anonimiza(tmp_path):
    dre = ifdata.dre_trimestral(["202603", "202606"], cache=FIX, rede=False, chaves=["safra", "daycoval"])
    sim = simulacao.simular(simulacao.bases(dre))
    rk = simulacao.ranking(sim)
    anon = relatorio_fin.rotulos(list(rk.chave.unique()))
    assert sorted(anon.values()) == ["Banco A", "Banco B"]
    texto = relatorio_fin.gerar(sim, rk, anon, "teste")
    assert _identificadores(texto) == []
    nominal = dict(rk[["chave", "instituicao"]].drop_duplicates().itertuples(index=False))
    assert "Safra" in relatorio_fin.gerar(sim, rk, nominal, "teste")  # o nominal mantém os nomes


def test_rotulos_reprodutiveis():
    chaves = list(ifdata.INSTITUICOES)
    assert relatorio_fin.rotulos(chaves) == relatorio_fin.rotulos(list(reversed(chaves)))
    assert sorted(relatorio_fin.rotulos(chaves).values()) == [f"Banco {c}" for c in "ABCDEFGHIJ"]


def test_premissas_listam_pendencias():
    texto = "\n".join(relatorio_fin.premissas())
    for termo in ("premissa assumida", "a_confirmar", "10 instituições", "não no sistema", "art. 182"):
        assert termo.lower() in texto.lower(), termo
