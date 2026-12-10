"""Relatório financeiro: o documento em docs/ não pode identificar instituições."""
import importlib.util
import json
import re
from pathlib import Path

import pandas as pd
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
    # nomes que também são palavras comuns ("custo de caixa") só contam com a grafia da instituição
    comuns = {"Caixa", "ABC"}
    achados = [n for n in NOMES if re.search(rf"\b{re.escape(n)}\b", texto, 0 if n in comuns else re.IGNORECASE)]
    achados += [c for c in CNPJS if re.search(rf"(?<!\d){c}(?!\d)", texto)]
    achados += [c for c in _codigos_fixture() if c in texto]
    achados += re.findall(r"\bC\d{7}\b", texto)  # padrão de código de conglomerado do IF.data
    achados += [k for k in CHAVES - {"caixa"} if re.search(rf"\b{k}\b", texto)]  # "caixa": palavra comum
    return achados


def test_relatorio_em_docs_sem_identificacao():
    assert DOC.is_file()
    texto = DOC.read_text(encoding="utf-8")
    assert _identificadores(texto) == []
    assert not re.search(r"\bBanco [A-J]\b", texto)       # nem rótulos por banco
    assert "por banco" not in texto.lower()
    for secao in ("Alíquota neutra por trimestre", "Agregado do grupo", "Distribuição da variação de carga"):
        assert secao in texto


def test_relatorio_agregado_sem_valores_por_banco(tmp_path):
    dre = ifdata.dre_trimestral(["202603", "202606"], cache=FIX, rede=False, chaves=["safra", "daycoval"])
    sim = simulacao.simular(simulacao.bases(dre))
    rk = simulacao.ranking(sim)
    texto = relatorio_fin.gerar(sim, rk, None, "teste")
    assert _identificadores(texto) == []
    # nenhum valor em R$ de uma instituição aparece no texto agregado
    for v in rk.variacao_rs.round(3):
        assert f"{v:.3f}" not in texto
    nominal = dict(rk[["chave", "instituicao"]].drop_duplicates().itertuples(index=False))
    tn = relatorio_fin.gerar(sim, rk, nominal, "teste")
    assert "Safra" in tn and "Variação de carga por banco" in tn  # o nominal mantém a tabela por instituição
    pytest.importorskip("matplotlib")
    assert relatorio_fin.figura(rk, tmp_path / "f.png").stat().st_size > 0


def test_premissas_listam_pendencias():
    texto = "\n".join(relatorio_fin.premissas())
    for termo in ("premissa assumida", "a confirmar", "10 instituições", "não no sistema", "art. 202",
                  "proxy_pdd", "sem_deducao", "justificada", "art. 12, §2º", "art. 187"):
        assert termo.lower() in texto.lower(), termo
    assert "redação a conferir" not in texto           # avisos que não se aplicam mais
    a_confirmar = texto[texto.index("**A confirmar**"):]
    assert "custos_tvm_derivativos" not in a_confirmar   # dedução agora confirmada
    assert "custos_tvm_derivativos: art. 192, III" in texto


def test_sensibilidade_tratamento_perdas():
    dre = ifdata.dre_trimestral(["202603", "202606"], cache=FIX, rede=False, chaves=["safra", "daycoval"])
    sim = simulacao.simular(pd.concat([simulacao.bases(dre, t) for t in ("proxy_pdd", "sem_deducao")],
                                      ignore_index=True))
    rk = simulacao.ranking(sim)
    agregado = relatorio_fin.gerar(sim, rk, None, "teste")
    assert "Sensibilidade: tratamento das perdas de crédito" in agregado
    assert "sem dedução de perdas" in agregado and "Posição de cada banco" not in agregado
    assert _identificadores(agregado) == []
    # seções principais usam só o tratamento padrão: a variação agregada neutra continua zero
    linha = next(l for l in agregado.splitlines() if l.startswith("| Neutralidade |"))
    assert linha.split("|")[5].strip() in ("0.000", "-0.000")
    nominal = dict(rk[["chave", "instituicao"]].drop_duplicates().itertuples(index=False))
    tn = relatorio_fin.gerar(sim, rk, nominal, "teste")
    assert "Posição de cada banco por tratamento" in tn and "mudança de posição" in tn


def test_docs_tem_sensibilidade():
    texto = DOC.read_text(encoding="utf-8")
    assert "Sensibilidade: tratamento das perdas de crédito" in texto
    assert "proxy_pdd" in texto and "sem_deducao" in texto


def test_efeito_prazo_no_relatorio(tmp_path):
    texto = DOC.read_text(encoding="utf-8")
    assert "## Efeito de prazo" in texto and "ordem de grandeza" in texto
    assert "(PDD líquida − proxy de baixa) × alíquota neutra" in texto
    assert "Por banco" not in texto
    dre = ifdata.dre_trimestral(["202603", "202606"], cache=FIX, rede=False, chaves=["safra", "daycoval"])
    sim = simulacao.simular(pd.concat([simulacao.bases(dre, t) for t in ("proxy_pdd", "sem_deducao")],
                                      ignore_index=True))
    est = ifdata.saldos(["202603", "202606"], "rel2", set(simulacao.DEPARA["auxiliares"]["estoque_provisao"]),
                        cache=FIX, rede=False, chaves=["safra", "daycoval"])
    prazo = simulacao.efeito_prazo(sim, est)
    rk = simulacao.ranking(sim)
    nominal = dict(rk[["chave", "instituicao"]].drop_duplicates().itertuples(index=False))
    tn = relatorio_fin.gerar(sim, rk, nominal, "t", prazo=prazo)
    assert "Por banco, acumulado" in tn and "Safra" in tn
    ta = relatorio_fin.gerar(sim, rk, None, "t", prazo=prazo)
    assert "Por banco" not in ta and _identificadores(ta) == []


def test_relatorio_alíquota_legal():
    texto = DOC.read_text(encoding="utf-8")
    assert "## Alíquota legal (art. 233, redação da LC 227/2026)" in texto
    assert "não foi publicada" not in texto and "10,850%" in texto and "12,500%" in texto
    a_confirmar = texto[texto.index("**A confirmar**"):]
    assert "art. 233" not in a_confirmar                 # alíquotas confirmadas, fora das pendências
    rec = (RAIZ / "docs" / "reconciliacao_aliquota.md").read_text(encoding="utf-8")
    for termo in ("§ 9º", "§ 10", "(a)", "(b)", "(c)", "O que sobra", "3,643", "3,961"):
        assert termo in rec, termo
    assert _identificadores(rec) == []
