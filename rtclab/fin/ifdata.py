"""DRE trimestral por conglomerado prudencial a partir do IF.data (BCB, dado público).

Fontes, nesta ordem: cache em `dados/ifdata/<AAAAMM>/` (fora do git) -> bronze do coletor `safra_dados`
(repo irmão DadosBancoSafra, mesmo payload do Olinda; `--bronze` ou RTCLAB_IFDATA_BRONZE) -> API Olinda.
O cache guarda só as linhas das instituições de interesse: `cadastro.json`, `rel1.json` (Resumo, carteira
de crédito), `rel2.json` (Ativo, estoque de perda esperada) e `rel4.json` (Demonstração de Resultado), no formato
bruto do Olinda.

Os códigos de conglomerado vêm do IfDataCadastro de cada data-base, pelo CNPJ raiz da instituição líder.
A DRE do IF.data acumula no semestre (jun = jan-jun, dez = jul-dez): o trimestre de jun/dez é a diferença
para mar/set. Valores em R$.

Uso: python -m rtclab.fin.ifdata [--n 8] [--bronze DIR] [--sem-rede]
"""
from __future__ import annotations

import argparse
import json
import os
from datetime import date
from pathlib import Path

import pandas as pd

from rtclab.fin import _olinda

RAIZ = Path(__file__).resolve().parents[2]
CACHE = RAIZ / "dados" / "ifdata"
TIPO_INST = 1  # conglomerados prudenciais e instituições independentes
RELATORIOS = {"rel1": 1, "rel2": 2, "rel4": 4}  # Resumo, Ativo (estoque de perda esperada), DRE

# chave -> (nome curto, CNPJ raiz da instituição líder no IfDataCadastro)
INSTITUICOES: dict[str, tuple[str, str]] = {
    "safra": ("Safra", "58160789"),
    "itau": ("Itaú Unibanco", "60872504"),
    "bradesco": ("Bradesco", "60746948"),
    "santander": ("Santander", "90400888"),
    "btg": ("BTG Pactual", "30306294"),
    "bb": ("Banco do Brasil", "00000000"),
    "caixa": ("Caixa", "00360305"),
    "votorantim": ("Votorantim", "59588111"),
    "daycoval": ("Daycoval", "62232889"),
    "abc": ("ABC Brasil", "28195667"),
}


class IfDataIndisponivel(RuntimeError):
    pass


def ultimos_trimestres(n: int = 8, hoje: date | None = None) -> list[str]:
    hoje = hoje or date.today()
    lista = _olinda.quarters_between(f"{hoje.year - 4}-01", None, today=hoje)
    return lista[-n:]


def _trimestre_anterior(anomes: str) -> str:
    a, m = int(anomes[:4]), int(anomes[4:])
    return f"{a - 1}12" if m == 3 else f"{a}{m - 3:02d}"


def _ler(path: Path) -> list[dict]:
    return json.loads(path.read_text(encoding="utf-8")).get("value", [])


def _filtrar(cadastro: list[dict], rels: dict[str, list[dict]], cnpjs: set[str]) -> dict[str, list[dict]]:
    lideres = [r for r in cadastro if r.get("CodInst") in cnpjs and r.get("CodConglomeradoPrudencial")]
    codigos = {r["CodConglomeradoPrudencial"] for r in lideres}
    out = {"cadastro": lideres}
    for nome, linhas in rels.items():
        # o Olinda/coletor às vezes repete páginas (202509 veio triplicado): tira linhas idênticas
        unicas = {json.dumps(r, sort_keys=True): r for r in linhas if r.get("CodInst") in codigos}
        out[nome] = list(unicas.values())
    return out


def _baixar_olinda(anomes: str) -> tuple[list[dict], dict[str, list[dict]]]:
    import requests

    with requests.Session() as s:
        s.headers["User-Agent"] = "rtclab/0.1 (pesquisa academica)"
        get = lambda url: s.get(url, timeout=300)  # noqa: E731
        cliente = type("C", (), {"get": staticmethod(get)})
        cad = json.loads(_olinda.juntar_paginas(cliente, _olinda.url_cadastro(_olinda.BASE_URL, anomes)))["value"]
        rels = {nome: json.loads(_olinda.juntar_paginas(
                    cliente, _olinda.url_valores(_olinda.BASE_URL, anomes, TIPO_INST, num)))["value"]
                for nome, num in RELATORIOS.items()}
    return cad, rels


def carregar_trimestre(anomes: str, cache: Path = CACHE, bronze: Path | None = None,
                       rede: bool = True) -> dict[str, list[dict]]:
    """Linhas brutas (cadastro, rel1, rel4) das instituições de interesse numa data-base."""
    pasta = Path(cache) / anomes
    arquivos = {k: pasta / f"{k}.json" for k in ("cadastro", *RELATORIOS)}
    if all(p.is_file() for p in arquivos.values()):
        return {k: _ler(p) for k, p in arquivos.items()}

    cnpjs = {c for _, c in INSTITUICOES.values()}
    dados = None
    bronze = bronze or (Path(os.environ["RTCLAB_IFDATA_BRONZE"]) if os.environ.get("RTCLAB_IFDATA_BRONZE") else None)
    if bronze is not None:
        b = Path(bronze) / anomes
        brutos = {"cadastro": b / "cadastro.json",
                  **{k: b / f"valores_tipo{TIPO_INST}_rel{n}.json" for k, n in RELATORIOS.items()}}
        if all(p.is_file() for p in brutos.values()):
            cad = _ler(brutos["cadastro"])
            rels = {k: _ler(brutos[k]) for k in RELATORIOS}
            if cad and all(rels.values()):
                dados = _filtrar(cad, rels, cnpjs)
    if dados is None:
        if not rede:
            raise IfDataIndisponivel(f"{anomes}: sem cache em {pasta} nem bronze, e rede desligada")
        cad, rels = _baixar_olinda(anomes)
        if not cad or not all(rels.values()):
            raise IfDataIndisponivel(f"{anomes}: Olinda respondeu vazio (data-base ainda não publicada?)")
        dados = _filtrar(cad, rels, cnpjs)

    faltam = cnpjs - {r["CodInst"] for r in dados["cadastro"]}
    if faltam:
        raise IfDataIndisponivel(f"{anomes}: líderes sem conglomerado prudencial no cadastro: {sorted(faltam)}")
    pasta.mkdir(parents=True, exist_ok=True)
    for k, p in arquivos.items():
        p.write_text(json.dumps({"value": dados[k]}, ensure_ascii=False, indent=0), encoding="utf-8")
    return dados


def _longo(anomes: str, dados: dict[str, list[dict]], chaves: list[str]) -> pd.DataFrame:
    por_cnpj = {c: k for k, (_, c) in INSTITUICOES.items() if k in chaves}
    cod2chave = {r["CodConglomeradoPrudencial"]: por_cnpj[r["CodInst"]]
                 for r in dados["cadastro"] if r["CodInst"] in por_cnpj}
    linhas = []
    for rel in RELATORIOS:
        for r in dados[rel]:
            chave = cod2chave.get(r["CodInst"])
            if chave is None:
                continue
            linhas.append({"anomes": anomes, "chave": chave, "cod_conglomerado": r["CodInst"], "relatorio": rel,
                           "conta": str(r["Conta"]), "nome_conta": " ".join(str(r["NomeColuna"]).split()),
                           "valor": float(r["Saldo"] or 0.0)})
    # a mesma conta pode vir em dois grupos do relatório (ex.: 78196 no rel2 até 2024) com o mesmo saldo
    df = pd.DataFrame(linhas).drop_duplicates(subset=["relatorio", "chave", "conta", "valor"])
    dup = df.duplicated(["relatorio", "chave", "conta"], keep=False)
    if dup.any():
        raise IfDataIndisponivel(f"{anomes}: conta repetida com valores diferentes: "
                                 f"{df.loc[dup, ['chave', 'conta']].drop_duplicates().head(5).values.tolist()}")
    return df


def dre_trimestral(trimestres: list[str], cache: Path = CACHE, bronze: Path | None = None, rede: bool = True,
                   chaves: list[str] | None = None) -> pd.DataFrame:
    """DRE (rel4) e carteira (rel1) em formato longo, com `valor_trim` já desacumulado do semestre.

    Colunas: anomes, chave, instituicao, cod_conglomerado, relatorio, conta, nome_conta, valor (como publicado),
    valor_trim (rel4: fluxo do trimestre; rel1: saldo de fim de trimestre).
    """
    chaves = chaves or list(INSTITUICOES)
    precisa = set(trimestres) | {_trimestre_anterior(t) for t in trimestres if t[4:] in ("06", "12")}
    df = pd.concat([_longo(t, carregar_trimestre(t, cache, bronze, rede), chaves) for t in sorted(precisa)],
                   ignore_index=True)

    df["valor_trim"] = df["valor"]
    dre = df["relatorio"] == "rel4"
    sem2 = dre & df["anomes"].str[4:].isin(["06", "12"])
    ant = df[dre].assign(anomes=lambda d: d["anomes"].map(
        lambda a: {"03": a[:4] + "06", "09": a[:4] + "12"}.get(a[4:])))
    ant = ant.dropna(subset=["anomes"]).set_index(["anomes", "chave", "conta"])["valor"]
    idx = pd.MultiIndex.from_frame(df.loc[sem2, ["anomes", "chave", "conta"]])
    anterior = ant.reindex(idx)
    if anterior.isna().any():
        faltando = sorted({(a, c) for a, _, c in anterior[anterior.isna()].index})[:5]
        raise IfDataIndisponivel(f"conta sem par no trimestre anterior (mudança de leiaute?): {faltando}")
    df.loc[sem2, "valor_trim"] = df.loc[sem2, "valor"].to_numpy() - anterior.to_numpy()

    df = df[df["anomes"].isin(trimestres)].copy()
    df.insert(2, "instituicao", df["chave"].map(lambda k: INSTITUICOES[k][0]))
    return df.sort_values(["anomes", "chave", "relatorio", "conta"]).reset_index(drop=True)


def saldos(trimestres: list[str], relatorio: str, contas: set[str], cache: Path = CACHE, bronze: Path | None = None,
           rede: bool = True, chaves: list[str] | None = None) -> pd.DataFrame:
    """Saldo de fim de trimestre (soma de `contas`) por (anomes, chave) e a variação contra o trimestre anterior.

    O trimestre anterior é carregado quando existe; sem ele, ou quando muda o leiaute (as contas do saldo não são
    as mesmas nos dois trimestres), a variação fica vazia."""
    chaves = chaves or list(INSTITUICOES)
    linhas = []
    for t in sorted(set(trimestres) | {_trimestre_anterior(t) for t in trimestres}):
        try:
            dados = carregar_trimestre(t, cache, bronze, rede)
        except IfDataIndisponivel:
            if t in trimestres:
                raise
            continue
        lg = _longo(t, dados, chaves)
        lg = lg[(lg.relatorio == relatorio) & lg.conta.isin(contas)]
        for chave, g in lg.groupby("chave"):
            linhas.append({"anomes": t, "chave": chave, "saldo": float(g.valor.sum()),
                           "contas": ",".join(sorted(g.conta))})
    df = pd.DataFrame(linhas).sort_values(["chave", "anomes"])
    ant = df.groupby("chave")[["anomes", "saldo", "contas"]].shift()
    consecutivo = ant.anomes == df.anomes.map(_trimestre_anterior)
    mesmo_leiaute = ant.contas == df.contas
    df["variacao"] = (df.saldo - ant.saldo).where(consecutivo & mesmo_leiaute)
    return df[df.anomes.isin(trimestres)].drop(columns="contas").reset_index(drop=True)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--n", type=int, default=8, help="trimestres mais recentes publicados")
    ap.add_argument("--bronze", type=Path, help="pasta data/bronze/bcb_ifdata do coletor safra_dados")
    ap.add_argument("--sem-rede", action="store_true")
    a = ap.parse_args()
    tri = ultimos_trimestres(a.n)
    df = dre_trimestral(tri, bronze=a.bronze, rede=not a.sem_rede)
    print(f"trimestres: {tri}")
    print(df.groupby(["anomes", "relatorio"]).size().unstack().to_string())


if __name__ == "__main__":
    main()
