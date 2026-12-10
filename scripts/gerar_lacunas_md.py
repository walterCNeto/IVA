"""Gera docs/lacunas.md a partir do cenário lacunas_roadmap e da resposta gravada em tests/fixtures.

Uso: python scripts/gerar_lacunas_md.py   (não chama a API)
"""
import json
from pathlib import Path

from rtclab.naofin.cenarios import consolidar

RAIZ = Path(__file__).parents[1]

# item -> (operação, item do ROADMAP.md do regime-regular)
ROADMAP = {
    1: ("Gasolina A (monofásica)", "Médio/Longo 2027: evolução da tributação monofásica de combustíveis"),
    2: ("Óleo diesel (monofásico)", "Médio/Longo 2027: evolução da tributação monofásica de combustíveis"),
    3: ("GLP (monofásico, cobrado anteriormente)", "Médio/Longo 2027: evolução da tributação monofásica de combustíveis"),
    4: ("ZFM: venda de bem industrializado de fora da ZFM para a ZFM", "Release 16: evolução do tratamento das operações da ZFM"),
    5: ("ZFM: crédito presumido de IBS nos fornecimentos a partir da ZFM", "Release 16: ZFM; 2027: tratamentos específicos de créditos presumidos"),
    6: ("ZFM: importação por indústria incentivada (suspensão)", "Release 16: evolução do tratamento das operações da ZFM"),
    7: ("Regime automotivo: crédito presumido (art. 311)", "2027: créditos presumidos; Release 16: regras do Imposto Seletivo"),
    8: ("Aquisição de bem móvel com crédito presumido sob condição de revenda", "2027: ampliação dos tratamentos de créditos presumidos"),
    9: ("Operações com bens imóveis (redução de 50%)", "2027: tratamentos específicos de operações com bens imóveis"),
    10: ("Locação de imóvel com alíquota sobre a receita bruta", "2027: tratamentos específicos de operações com bens imóveis"),
    11: ("Incorporação imobiliária em regime especial (alíquota fixa)", "2027: tratamentos específicos de operações com bens imóveis"),
    12: ("Venda no varejo com cashback em desconto (sem cClassTrib nem campo próprio)", "Release 16: cashback na modalidade de desconto na operação"),
}


# Lacuna de leiaute: o cálculo roda, mas o tratamento não tem campo/cClassTrib no leiaute.
LEIAUTE = {12}
# Inconsistência de entrada que depende de norma ainda não publicada (não de dado que o cenário poderia informar).
NORMATIVOS = {"REG-035"}


def categoria(linha: dict) -> str:
    erros = set(filter(None, (linha["erro"] or "").split(";")))
    if linha["estado"] == "NAO_IMPLEMENTADO" or erros & NORMATIVOS:
        return "lacuna real"
    if linha["item"] in LEIAUTE or linha["estado"] == "INCONSISTENCIA_ENTRADA":
        return "lacuna de leiaute"
    return "coberto"


def main() -> None:
    op = json.loads((RAIZ / "cenarios/nao_financeiras/lacunas_roadmap.json").read_text(encoding="utf-8"))
    resp = json.loads((RAIZ / "tests/fixtures/lacunas_roadmap.json").read_text(encoding="utf-8"))
    linhas = consolidar("lacunas_roadmap", op, resp)
    out = [
        "# Lacunas da calculadora x ROADMAP.md (regime regular)",
        "",
        "Gerado por `scripts/gerar_lacunas_md.py` a partir de `cenarios/nao_financeiras/lacunas_roadmap.json` "
        "e da resposta gravada em `tests/fixtures/lacunas_roadmap.json` (fato gerador 2027-05-18, SP). "
        "Os itens que falham foram mantidos: a falha é o resultado esperado.",
        "",
        "Categorias: **lacuna real** (a calculadora não implementa o tratamento, ou ele depende de norma ainda não "
        "publicada); **lacuna de leiaute** (o cálculo roda, mas o tratamento não tem campo ou cClassTrib próprio); "
        "**coberto** (o cálculo roda com o tratamento específico do item).",
    ]
    for cat in ("lacuna real", "lacuna de leiaute", "coberto"):
        sel = [l for l in linhas if categoria(l) == cat]
        out += ["", f"## {cat.capitalize()} ({len(sel)})", "",
                "| # | Operação | NCM/NBS | cClassTrib | Estado | Erro | Item do roadmap |",
                "|---|---|---|---|---|---|---|"]
        for l in sel:
            nome, rm = ROADMAP[l["item"]]
            out.append(f"| {l['item']} | {nome} | {l['ncm_nbs']} | {l['cClassTrib']} | {l['estado']} | "
                       f"{l['erro'] or '-'} | {rm} |")
    out += [
        "",
        "Códigos de erro: `CAL-007` classificação em desenvolvimento; `REG-035` alíquota do Imposto Seletivo não "
        "informada (ainda não definida em lei).",
        "",
        "Observações:",
        "- Itens 4 e 6 (ZFM) informam o grupo `tributacaoRegular` (CST 000, cClassTrib 000001, tributação integral); "
        "com ele a calculadora aplica o tratamento da ZFM e devolve `gTribRegular`. Antes falhavam com `REG-009` por "
        "falta desse dado no cenário, não por tratamento ausente.",
        "- Item 7 (automotivo) informa o bloco `impostoSeletivo` (CST 000, cClassTrib 000001, primeiro fornecimento) e "
        "sai do `REG-013` para o `REG-035`: a calculadora pede a alíquota do IS do NCM 87032310, que ainda não foi "
        "fixada em lei. O cenário não informa alíquota para não inventar uma; o crédito presumido do art. 311 "
        "continua sem teste até lá.",
        "- `coberto` quer dizer que o cálculo roda com o cClassTrib do tratamento; não quer dizer que todo o item do "
        "roadmap esteja implementado.",
        "- Item 12: o cashback não tem `cClassTrib` nem campo no leiaute, então o item apenas mostra a operação sem o "
        "desconto; a lacuna é de leiaute, não de cálculo.",
    ]
    (RAIZ / "docs/lacunas.md").write_text("\n".join(out) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
