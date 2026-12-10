"""Extrai a Tabela 11 (codTrib) do Anexo I de leiautes da DeRE (CGIBS) para rtclab/fin/dere_codigos.csv.

Baixa o PDF para dados/dere/ (fora do git), lê as palavras com coordenadas (PyMuPDF) e monta um registro por
código: a coluna é decidida pela posição x (código < 75 < título < 262 < descrição < 510 < dispositivo legal).
O `tratamento` de cada código vem da hierarquia: o ancestral (excluído o próprio código) mais próximo cujo título indica receita tributável,
não tributável, despesa dedutível, não dedutível, ou receita com nota fiscal (regime regular).

Uso: python scripts/extrair_dere.py [--pdf CAMINHO]   (requer PyMuPDF: pip install pymupdf)
"""
from __future__ import annotations

import argparse
import csv
import re
import unicodedata
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
URL = "https://www.cgibs.gov.br/upload/arquivos/202606/23200923-03-leiautes-da-dere-anexo-i-tabelas-v-1-0-0.pdf"
PDF = RAIZ / "dados" / "dere" / "anexo_i_tabelas_v1.0.0.pdf"
SAIDA = RAIZ / "rtclab" / "fin" / "dere_codigos.csv"
X_TIT, X_DESC, X_ART = 75, 262, 510
REGIMES = {"1": "servicos_financeiros", "2": "planos_saude", "3": "concursos_prognosticos"}

# (padrão no título do ancestral, sem acento e em minúsculas) -> tratamento; o primeiro que casar, do mais
# próximo para o mais distante, decide.
REGRAS = [
    (r"nao tributav", "nao_tributavel"),
    (r"tributav", "tributavel"),
    (r"nao dedutiv", "nao_dedutivel"),
    (r"dedutiv", "deducao"),
    (r"emissao de notas fiscais", "regime_regular"),
    (r"tributos pagos|despesas tributarias|tarifas bancarias", "deducao"),
    (r"tributados pela dere|regime de caixa", "tributavel"),
    (r"despesa", "deducao"),
]


def _sem_acento(t: str) -> str:
    return unicodedata.normalize("NFKD", t).encode("ascii", "ignore").decode().lower()


def baixar(destino: Path = PDF) -> Path:
    if not destino.is_file():
        import requests

        destino.parent.mkdir(parents=True, exist_ok=True)
        r = requests.get(URL, timeout=120)
        r.raise_for_status()
        if not r.content.startswith(b"%PDF"):
            raise RuntimeError("resposta não é PDF")
        destino.write_bytes(r.content)
    return destino


def extrair(pdf: Path) -> list[dict]:
    import fitz

    doc = fitz.open(pdf)
    recs, cur = [], None
    for pno in range(2, len(doc)):
        pg = doc[pno]
        ws = pg.get_text("words")
        if pno > 2 and "Tabela 11" not in pg.get_text():
            break
        topo = max([w[1] for w in ws if w[4] == "Legal"] or [0]) + 4
        rodape = min([w[1] for w in ws if w[4] == "Página"] or [pg.rect.height]) - 1
        fim = min([w[1] for w in ws if w[4] == "Tabela" and w[1] > topo] or [rodape])  # início da Tabela 13
        linhas: dict[int, list] = {}
        for w in ws:
            if topo < w[1] < min(rodape, fim):
                linhas.setdefault(round(w[1]), []).append(w)
        for y in sorted(linhas):
            wl = sorted(linhas[y], key=lambda w: w[0])
            if wl[0][0] < X_TIT and re.fullmatch(r"\d{1,9}", wl[0][4]):
                cur = {"codigo": wl[0][4], "pagina": pno + 1, "titulo": [], "descricao": [], "artigo": []}
                recs.append(cur)
                wl = wl[1:]
            if cur is None:
                continue
            for w in wl:
                k = "titulo" if w[0] < X_DESC else ("descricao" if w[0] < X_ART else "artigo")
                cur[k].append(w[4])
        if fim < rodape:
            break
    return recs


def tratar(recs: list[dict]) -> list[dict]:
    out, vistos = [], set()
    regime_atual = ""
    titulos: dict[str, str] = {}
    for r in recs:
        c = r["codigo"]
        if len(c) == 1:
            titulos = {}  # novo bloco (ATIVO, PASSIVO, RECEITAS, DESPESAS) de outro regime
        if len(c) >= 2:
            regime_atual = REGIMES.get(c[1], "")
        titulo = " ".join(r["titulo"])
        titulos[c] = titulo
        trat = ""
        for n in range(len(c) - 1, 0, -1):  # só ancestrais: o título do próprio código engana ("líquidas das despesas")
            anc = titulos.get(c[:n])
            if anc is None:
                continue
            achou = next((t for p, t in REGRAS if re.search(p, _sem_acento(anc))), None)
            if achou:
                trat = achou
                break
        chave = (c, regime_atual if len(c) > 1 else "comum")
        if chave in vistos:
            continue
        vistos.add(chave)
        out.append({"codigo": c, "regime": chave[1], "titulo": titulo, "descricao": " ".join(r["descricao"]),
                    "artigo": " ".join(r["artigo"]), "tratamento": trat, "pagina": r["pagina"]})
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--pdf", type=Path)
    a = ap.parse_args()
    linhas = tratar(extrair(a.pdf or baixar()))
    with SAIDA.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(linhas[0]))
        w.writeheader()
        w.writerows(linhas)
    print(f"{len(linhas)} códigos gravados em {SAIDA}")


if __name__ == "__main__":
    main()
