"""Helpers do BCB Olinda/IF.data copiados do coletor do repo irmão DadosBancoSafra (commit e2848d6).

Origem, sem mudança de lógica:
- `olinda_url`, `_valor_odata`, `_enc`, `com_paginacao`, `juntar_paginas`: src/safra_dados/olinda.py
- `_quarter_end`, `publication_date`, `quarters_between`, `url_cadastro`, `url_valores`:
  src/safra_dados/connectors/bcb_ifdata.py

Copiados (e não importados) porque o pacote `safra_dados` puxa polars/httpx e a configuração do outro repo.
Lembrete do original: o Olinda responde HTTP 500 se as chaves da query vierem codificadas (`%40AnoMes`),
por isso a URL é montada inteira aqui e passada ao cliente HTTP sem `params=`.
"""
from __future__ import annotations

import json
from datetime import date, timedelta
from typing import Any
from urllib.parse import quote

BASE_URL = "https://olinda.bcb.gov.br/olinda/servico/IFDATA/versao/v1/odata"

# ---------------------------------------------------------------- safra_dados/olinda.py


def _valor_odata(valor: Any) -> str:
    if isinstance(valor, bool):
        return "true" if valor else "false"
    if isinstance(valor, (int, float)):
        return str(valor)
    texto = str(valor).replace("'", "''")
    return f"'{texto}'"


def _enc(valor: str) -> str:
    return quote(valor, safe="'")


def olinda_url(base_url: str, recurso: str, args: dict[str, Any] | None = None, *, filtro: str | None = None,
               select: str | None = None, orderby: str | None = None, top: int | None = None,
               skip: int | None = None, formato: str | None = "json") -> str:
    caminho = f"{base_url.rstrip('/')}/{recurso}"
    partes: list[str] = []
    if args:
        caminho += "(" + ",".join(f"{nome}=@{nome}" for nome in args) + ")"
        partes.extend(f"@{nome}={_enc(_valor_odata(v))}" for nome, v in args.items())
    if top is not None:
        partes.append(f"$top={int(top)}")
    if skip is not None:
        partes.append(f"$skip={int(skip)}")
    if filtro:
        partes.append(f"$filter={_enc(filtro)}")
    if select:
        partes.append(f"$select={_enc(select)}")
    if orderby:
        partes.append(f"$orderby={_enc(orderby)}")
    if formato:
        partes.append(f"$format={formato}")
    return caminho + ("?" + "&".join(partes) if partes else "")


def com_paginacao(url: str, top: int, skip: int) -> str:
    sep = "&" if "?" in url else "?"
    return f"{url}{sep}$top={int(top)}&$skip={int(skip)}"


def juntar_paginas(client: Any, url: str, pagina: int = 50_000) -> bytes:
    resposta = client.get(url)
    if resposta.status_code != 200:
        raise RuntimeError(f"HTTP {resposta.status_code}: {resposta.text[:300]}")
    corpo = resposta.json()
    if "@odata.nextLink" not in corpo:
        return resposta.content

    linhas: list[Any] = []
    skip = 0
    while True:
        resp = client.get(com_paginacao(url, pagina, skip))
        if resp.status_code != 200:
            raise RuntimeError(f"HTTP {resp.status_code} (skip={skip}): {resp.text[:300]}")
        valores = resp.json().get("value", [])
        linhas.extend(valores)
        if len(valores) < pagina:
            break
        skip += pagina
    return json.dumps({"value": linhas}, ensure_ascii=False).encode("utf-8")


# ---------------------------------------------------------------- safra_dados/connectors/bcb_ifdata.py

_QUARTER_MONTHS = (3, 6, 9, 12)


def _quarter_end(year: int, month: int) -> date:
    if month == 3:
        return date(year, 3, 31)
    if month == 6:
        return date(year, 6, 30)
    if month == 9:
        return date(year, 9, 30)
    return date(year, 12, 31)


def publication_date(anomes: str) -> date:
    """75 dias após o fechamento de mar/jun/set, 105 dias após o de dezembro (defasagem observada no coletor)."""
    year, month = int(anomes[:4]), int(anomes[4:6])
    return _quarter_end(year, month) + timedelta(days=105 if month == 12 else 75)


def quarters_between(desde: str, ate: str | None, today: date | None = None) -> list[str]:
    today = today or date.today()
    start_year, start_month = (int(p) for p in desde.split("-"))
    if ate:
        end_year, end_month = (int(p) for p in ate.split("-"))
        limite = date(end_year, end_month, 1)
    else:
        limite = today

    anomes_list = []
    year = start_year
    month = next((m for m in _QUARTER_MONTHS if m >= start_month), None)
    if month is None:
        year += 1
        month = _QUARTER_MONTHS[0]

    while date(year, month, 1) <= limite:
        anomes = f"{year}{month:02d}"
        if ate or publication_date(anomes) <= today:
            anomes_list.append(anomes)
        idx = _QUARTER_MONTHS.index(month)
        if idx == len(_QUARTER_MONTHS) - 1:
            year += 1
            month = _QUARTER_MONTHS[0]
        else:
            month = _QUARTER_MONTHS[idx + 1]
    return anomes_list


def url_cadastro(base_url: str, anomes: str | int, **kw) -> str:
    return olinda_url(base_url, "IfDataCadastro", {"AnoMes": int(anomes)}, **kw)


def url_valores(base_url: str, anomes: str | int, tipo_inst: int, relatorio: str | int, **kw) -> str:
    return olinda_url(base_url, "IfDataValores",
                      {"AnoMes": int(anomes), "TipoInstituicao": int(tipo_inst), "Relatorio": str(relatorio)}, **kw)
