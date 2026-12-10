"""Testes das funções de formatação numérica do app (padrão brasileiro)."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parents[1]))

from app.formatacao import (escalar_reais, fmt_aliquota, fmt_pb, fmt_pct, fmt_reais, fmt_reais_coluna,  # noqa: E402
                            unidade_coluna, unidade_reais)

NAN = float("nan")


@pytest.mark.parametrize("mil, esperado", [
    (3_200_000, "R$ 3,2 bi"),
    (957_900_000, "R$ 957,9 bi"),
    (850_000, "R$ 850,0 mi"),
    (1_300_000_000, "R$ 1,3 tri"),
    (1, "R$ 1,0 mil"),
    (999, "R$ 999,0 mil"),
    (0.5, "R$ 500,0"),            # abaixo de R$ 1 mil: reais
    (0, "R$ 0,0"),
    (-3_200_000, "−R$ 3,2 bi"),
    (-850_000, "−R$ 850,0 mi"),
    (1000, "R$ 1,0 mi"),          # mudança de unidade exata
    (999_999, "R$ 1,0 bi"),       # 999,999 mi arredonda para 1.000,0: sobe de unidade
    (999_949, "R$ 999,9 mi"),
    (1_234_000_000_000, "R$ 1.234,0 tri"),   # sem unidade acima de tri: milhar com ponto
    (-0.00001, "R$ 0,0"),   # arredonda a zero: sem sinal
    (-0.0001, "−R$ 0,1"),
])
def test_fmt_reais(mil, esperado):
    assert fmt_reais(mil) == esperado


def test_fmt_reais_ausente():
    assert fmt_reais(NAN) == "-" and fmt_reais(None) == "-"


def test_fmt_reais_unidade_fixa_sem_simbolo():
    assert fmt_reais(3_200_000, "mi", simbolo=False) == "3.200,0"
    assert fmt_reais(-3_200_000, "bi", simbolo=False) == "−3,2"
    assert fmt_reais(850_000, "bi") == "R$ 0,9 bi"
    assert fmt_reais(0, "bi", simbolo=False) == "0,0"


def test_unidade_reais():
    assert [unidade_reais(v) for v in (0, 0.9, 1, 999.94, 1000, 1e6, 1e9, -2e6)] == [
        "R$", "R$", "mil", "mil", "mi", "bi", "tri", "bi"]


def test_coluna_usa_unidade_da_mediana():
    vals = [100_000, 2_000_000, 3_000_000, -4_000_000, 50_000_000]   # mediana 3e6 -> bi
    textos, un = fmt_reais_coluna(vals)
    assert un == "bi"
    assert textos == ["0,1", "2,0", "3,0", "−4,0", "50,0"]
    assert unidade_coluna([-5e6, -6e6, -7e6]) == "bi"     # mediana em módulo
    assert fmt_reais_coluna([NAN, NAN]) == (["-", "-"], "R$")
    assert fmt_reais_coluna([NAN, 2e6])[0] == ["-", "2,0"]


def test_escalar_reais():
    esc, un = escalar_reais([1e6, 3e6, NAN])
    assert un == "bi" and esc[:2] == [1.0, 3.0] and esc[2] is None


@pytest.mark.parametrize("x, sinal, esperado", [
    (18.7, False, "19%"), (18.7, True, "+19%"), (-15.5, True, "−16%"), (-15.5, False, "−16%"),   # >= 10: sem casas
    (10, True, "+10%"), (-10, True, "−10%"), (9.96, True, "+10%"), (-9.96, False, "−10%"),     # fronteira, já arredondado
    (9.94, False, "9,9%"), (3.25, True, "+3,3%"), (-5.55, True, "−5,6%"), (-5.5, False, "−5,5%"),   # < 10: 1 casa
    (0.4, True, "+0,4%"), (-0.4, True, "−0,4%"), (0.04, True, "0,0%"), (-0.04, True, "0,0%"),   # zero sem sinal
    (0, True, "0,0%"), (0.0, False, "0,0%"),
    (100, False, "100%"), (1234.5, False, "1.235%"), (NAN, True, "-"),
])
def test_fmt_pct(x, sinal, esperado):
    assert fmt_pct(x, sinal=sinal) == esperado


def test_fmt_pct_sem_sufixo():
    assert fmt_pct(-15.5, sinal=True, sufixo=False) == "−16" and fmt_pct(-5.5, sinal=True, sufixo=False) == "−5,5"


@pytest.mark.parametrize("x, esperado", [
    (6.34, "6,3%"), (6.0, "6,0%"), (0, "0,0%"), (-0.04, "0,0%"), (-1.25, "−1,3%"), (12.96, "13,0%"),
    (NAN, "-"),
])
def test_fmt_aliquota(x, esperado):
    assert fmt_aliquota(x) == esperado


def test_fmt_aliquota_sinal():
    assert fmt_aliquota(0.26, sinal=True) == "+0,3%" and fmt_aliquota(-0.26, sinal=True) == "−0,3%"


@pytest.mark.parametrize("x, sinal, esperado", [
    (4.0, False, "4,0 pb"), (4.04, True, "+4,0 pb"), (-4.0, True, "−4,0 pb"), (0, True, "0,0 pb"),
    (-0.01, True, "0,0 pb"), (1234.56, False, "1.234,6 pb"), (NAN, False, "-"),
])
def test_fmt_pb(x, sinal, esperado):
    assert fmt_pb(x, sinal=sinal) == esperado
