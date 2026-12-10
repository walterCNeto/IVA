"""Formatação de números no padrão brasileiro (vírgula decimal, ponto de milhar) para o app.

Valores monetários entram em R$ mil (unidade dos dados). Percentuais entram em pontos percentuais
(18,7 = 18,7%; a exibição é adaptativa); pontos-base entram em pb (4,0 = 0,04 p.p.). Valor ausente (NaN/None) vira "-".
"""
from __future__ import annotations

import math
from decimal import ROUND_HALF_UP, Decimal
from collections.abc import Sequence

MENOS = "−"  # sinal de menos tipográfico (U+2212)

# (rótulo, fator em R$ mil), em ordem crescente. "R$" = reais, para valores abaixo de R$ 1 mil.
UNIDADES: tuple[tuple[str, float], ...] = (("R$", 1e-3), ("mil", 1.0), ("mi", 1e3), ("bi", 1e6), ("tri", 1e9))
_FATOR = dict(UNIDADES)


def _ausente(x) -> bool:
    return x is None or (isinstance(x, float) and math.isnan(x)) or x != x


def _arredondar(x: float, casas: int) -> float:
    """Arredonda meio para cima (não para o par), sobre a representação decimal mais curta do float."""
    return float(Decimal(repr(float(x))).quantize(Decimal(1).scaleb(-casas), rounding=ROUND_HALF_UP))


def _numero(x: float, casas: int) -> str:
    """Número absoluto com ponto de milhar e vírgula decimal."""
    return f"{x:,.{casas}f}".replace(",", "\0").replace(".", ",").replace("\0", ".")


def _com_sinal(x: float, casas: int, sinal: bool) -> tuple[str, str]:
    """(prefixo de sinal, número absoluto); o zero após o arredondamento não leva sinal."""
    arred = _arredondar(abs(x), casas)
    if x < 0 and arred != 0:
        return MENOS, _numero(arred, casas)
    return ("+" if sinal and arred != 0 else ""), _numero(arred, casas)


def unidade_reais(valor_mil: float) -> str:
    """Maior unidade que deixa |valor| entre 1 e 999 (já considerando o arredondamento a 1 casa)."""
    if _ausente(valor_mil) or valor_mil == 0:
        return "R$"
    a = abs(valor_mil)
    i = 0
    for k, (_, fator) in enumerate(UNIDADES):
        if a >= fator:
            i = k
    if _arredondar(a / UNIDADES[i][1], 1) >= 1000 and i < len(UNIDADES) - 1:
        i += 1
    return UNIDADES[i][0]


def fmt_reais(valor_mil, unidade: str | None = None, simbolo: bool = True) -> str:
    """R$ mil -> "R$ 3,2 bi". Com `unidade` fixa (tabelas) e `simbolo=False`, só o número: "3,2"."""
    if _ausente(valor_mil):
        return "-"
    un = unidade or unidade_reais(valor_mil)
    sg, num = _com_sinal(valor_mil / _FATOR[un], 1, False)
    if not simbolo:
        return f"{sg}{num}"
    return f"{sg}R$ {num}" + ("" if un == "R$" else f" {un}")


def unidade_coluna(valores: Sequence[float]) -> str:
    """Unidade da mediana (em módulo) dos valores não ausentes; "R$" se não houver nenhum."""
    v = sorted(abs(x) for x in valores if not _ausente(x))
    if not v:
        return "R$"
    n = len(v)
    mediana = v[n // 2] if n % 2 else (v[n // 2 - 1] + v[n // 2]) / 2
    return unidade_reais(mediana)


def fmt_reais_coluna(valores: Sequence[float]) -> tuple[list[str], str]:
    """Textos sem sufixo, numa unidade só (a da mediana), e o rótulo dessa unidade ("bi", "R$"...)."""
    un = unidade_coluna(valores)
    return [fmt_reais(x, un, simbolo=False) for x in valores], un


def rotulo_unidade(unidade: str) -> str:
    """Texto para cabeçalho/eixo: "R$ bi", "R$" (reais)."""
    return "R$" if unidade == "R$" else f"R$ {unidade}"


def escalar_reais(valores: Sequence[float]) -> tuple[list[float | None], str]:
    """Valores em R$ mil reescalados para a unidade da mediana, para eixos de gráfico."""
    un = unidade_coluna(valores)
    return [None if _ausente(x) else x / _FATOR[un] for x in valores], un


def fmt_pct(x, sinal: bool = False, sufixo: bool = True) -> str:
    """Percentual adaptativo: |x| >= 10 sem casas ("−16%", "+19%"); |x| < 10 com 1 casa ("+3,2%", "0,4%").

    A regra vale para o valor já arredondado a 1 casa: 9,96 vira "10%", não "10,0%".
    """
    if _ausente(x):
        return "-"
    casas = 0 if _arredondar(abs(x), 1) >= 10 else 1
    sg, num = _com_sinal(x, casas, sinal)
    return f"{sg}{num}" + ("%" if sufixo else "")


def fmt_aliquota(x, sinal: bool = False, sufixo: bool = True, casas: int = 1) -> str:
    """Alíquota em %, com 1 casa decimal: "6,3%". `casas=3` para alíquotas legais ("10,850%")."""
    if _ausente(x):
        return "-"
    sg, num = _com_sinal(x, casas, sinal)
    return f"{sg}{num}" + ("%" if sufixo else "")


def fmt_pb(x, sinal: bool = False, sufixo: bool = True) -> str:
    """Pontos-base com 1 casa decimal: "4,0 pb"."""
    if _ausente(x):
        return "-"
    sg, num = _com_sinal(x, 1, sinal)
    return f"{sg}{num}" + (" pb" if sufixo else "")
