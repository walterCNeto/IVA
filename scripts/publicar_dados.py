"""Publica os agregados do grupo em dados_publicados/ (versionados), sem nenhuma coluna por instituição.

Entradas: saidas/fin_simulacao.csv, saidas/fin_efeito_prazo.csv, saidas/fin_reconciliacao.csv e, só para a parcela da conta 141857 (Outras Rendas
de Prestação de Serviços, art. 183), a DRE do IF.data em cache (dados/ifdata/ ou --bronze).
Saídas (R$ mil, soma das 10 instituições):
- agregado_fin.csv        por trimestre, linha da base, tratamento_perdas e cenário
- distribuicao_variacao.csv  mín, quartis e máx da variação de carga acumulada (% da carga atual) entre as instituições
- efeito_prazo_grupo.csv  tributo antecipado pelo descasamento provisão × perda efetiva, por trimestre
- reconciliacao_aliquota.csv  alíquota neutra × legal (art. 233) por hipótese, já agregada no grupo
- aquisicoes_subcontas.csv    despesas administrativas (Cosif 8.1.7) por subconta, alíquota e crédito, soma do grupo
Cenários: neutralidade, ±10% e legal_2027/legal_2033_teto/legal_2033_cgibs (art. 233 com o § 10, menos o crédito
sobre aquisições; ISS remanescente somado na variação). `variacao_rs` é com crédito; `variacao_sem_credito_rs` é o
limite superior sem o crédito das aquisições.

Uso: python scripts/publicar_dados.py [--saidas saidas] [--destino dados_publicados] [--bronze PASTA]
"""
from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
CONTA_141857 = "141857"
CHAVE = ["cenario", "tratamento_perdas", "anomes"]
LINHAS_BASE = ["receitas", "deducoes", "base_nova", "tarifas_comissoes", "base_iss", "perdas_credito",
               "perda_esperada_tvm", "vedadas", "a_classificar", "pis_cofins_atual", "iss_atual", "carga_atual", "debito",
               "iss_remanescente", "credito_aquisicoes", "credito_aquisicoes_70", "variacao_rs",
               "variacao_credito_70_rs", "variacao_sem_credito_rs"]
COLUNAS_AGREGADO = [*CHAVE, "n_instituicoes", *LINHAS_BASE, "receita_141857", "aliquota_neutra_pct", "aliquota_pct",
                    "reducao_iss_pp", "aliquota_neutra_com_credito_pct"]
COLUNAS_RECONCILIACAO = ["tratamento_perdas", "hipotese", "grupo", "descricao", "carga", "base", "aliquota_neutra_pct",
                         "aliquota_min_pct", "aliquota_max_pct", "efeito_pp"]
COLUNAS_DISTRIBUICAO = ["tratamento_perdas", "cenario", "n_instituicoes", "minimo", "q1", "mediana", "q3", "maximo"]
COLUNAS_PRAZO = ["anomes", "n_instituicoes", "pdd_liquida", "aumento_estoque", "proxy_baixa", "descasamento",
                 "carga_atual", "descasamento_pct_carga", "natureza"]


def agregar(sim: pd.DataFrame, receita_141857: pd.Series | None = None) -> pd.DataFrame:
    """Soma as instituições por trimestre, cenário e tratamento. `receita_141857`: R$ mil por anomes (grupo)."""
    g = sim.groupby(CHAVE)
    out = g[LINHAS_BASE].sum()
    out["n_instituicoes"] = g.size()
    out["aliquota_neutra_pct"] = g["aliquota_neutra_pct"].first()   # igual para todas as instituições do trimestre
    out["aliquota_pct"] = g["aliquota_pct"].first()
    out["reducao_iss_pp"] = g["reducao_iss_pp"].first()
    out["aliquota_neutra_com_credito_pct"] = g["aliquota_neutra_com_credito_pct"].first()
    out = out.reset_index()
    v = pd.Series(dtype=float) if receita_141857 is None else receita_141857
    out["receita_141857"] = out.anomes.astype(str).map(v.rename(index=str)).fillna(0.0)  # anomes: int no CSV, str no IF.data
    return out[COLUNAS_AGREGADO].sort_values(CHAVE).reset_index(drop=True)


def distribuicao(sim: pd.DataFrame) -> pd.DataFrame:
    """Variação de carga acumulada nos trimestres (% da carga atual) por instituição; só o resumo de 5 números sai."""
    acc = sim.groupby(["tratamento_perdas", "cenario", "chave"])[["variacao_rs", "carga_atual"]].sum()
    acc["v"] = 100 * acc.variacao_rs / acc.carga_atual
    d = acc.groupby(["tratamento_perdas", "cenario"])["v"].describe()
    d = d.rename(columns={"count": "n_instituicoes", "min": "minimo", "25%": "q1", "50%": "mediana", "75%": "q3",
                          "max": "maximo"})
    d["n_instituicoes"] = d["n_instituicoes"].astype(int)
    return d.reset_index()[COLUNAS_DISTRIBUICAO]


def prazo_grupo(prazo: pd.DataFrame, sim: pd.DataFrame) -> pd.DataFrame:
    """Efeito de prazo somado no grupo. Trimestre sem as 10 instituições comparáveis fica vazio (soma parcial enganaria)."""
    n_inst = sim.groupby("anomes")["chave"].nunique()
    cols = ["pdd_liquida", "aumento_estoque", "proxy_baixa", "descasamento"]
    g = prazo.groupby("anomes")
    out = g[cols].sum(min_count=1)
    com_dado = g["aumento_estoque"].count()
    out["n_instituicoes"] = com_dado
    out.loc[com_dado < n_inst.reindex(out.index), cols] = float("nan")
    carga = sim[(sim.cenario == "neutralidade") & (sim.tratamento_perdas == "proxy_pdd")].groupby("anomes")["carga_atual"].sum()
    out["carga_atual"] = carga.reindex(out.index)
    out["descasamento_pct_carga"] = 100 * out.descasamento / out.carga_atual
    out["natureza"] = "ordem de grandeza"
    return out.reset_index()[COLUNAS_PRAZO]


def receita_141857(trimestres: list[str], bronze: Path | None = None) -> pd.Series:
    from rtclab.fin import ifdata
    dre = ifdata.dre_trimestral(trimestres, bronze=bronze, rede=False)
    d = dre[(dre.relatorio == "rel4") & (dre.conta == CONTA_141857)]
    return d.groupby("anomes")["valor_trim"].sum() / 1000.0


def publicar(sim: pd.DataFrame, prazo: pd.DataFrame, v141857: pd.Series, destino: Path,
             reconciliacao: pd.DataFrame | None = None, subcontas: pd.DataFrame | None = None) -> list[Path]:
    destino.mkdir(parents=True, exist_ok=True)
    saidas = {"agregado_fin.csv": agregar(sim, v141857), "distribuicao_variacao.csv": distribuicao(sim),
              "efeito_prazo_grupo.csv": prazo_grupo(prazo, sim)}
    if reconciliacao is not None:   # já agregada no grupo (rtclab.fin.reconciliacao)
        saidas["reconciliacao_aliquota.csv"] = reconciliacao[COLUNAS_RECONCILIACAO]
    if subcontas is not None:       # já agregado no grupo (rtclab.fin.aquisicoes.resumo_subcontas)
        saidas["aquisicoes_subcontas.csv"] = subcontas
    for nome, df in saidas.items():
        df.round(3).to_csv(destino / nome, index=False, float_format="%.3f")
    return [destino / n for n in saidas]


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--saidas", type=Path, default=RAIZ / "saidas")
    ap.add_argument("--destino", type=Path, default=RAIZ / "dados_publicados")
    ap.add_argument("--bronze", type=Path)
    a = ap.parse_args()
    sim = pd.read_csv(a.saidas / "fin_simulacao.csv")
    prazo = pd.read_csv(a.saidas / "fin_efeito_prazo.csv")
    rec = pd.read_csv(a.saidas / "fin_reconciliacao.csv")
    sub = pd.read_csv(a.saidas / "fin_aquisicoes_subcontas.csv", dtype={"conta": str, "cClassTrib": str})
    v = receita_141857([str(t) for t in sorted(sim.anomes.unique())], a.bronze)
    for p in publicar(sim, prazo, v, a.destino, rec, sub):
        print("gravado", p)


if __name__ == "__main__":
    main()
