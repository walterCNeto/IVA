"""Consulta a calculadora local da Receita para o item representativo de cada subconta creditável e grava a alíquota
efetiva e a redução em rtclab/fin/aquisicoes_depara.yaml (bloco `calculadora`, regenerado a cada execução).

Para cada subconta com `creditavel: true`: confere o cClassTrib em /dados-abertos (redução e direito a crédito do
adquirente) e calcula um item de R$ 1.000,00 em cada cenário de `aliquotas_credito` (/observabilidade/regime-geral).
Alíquota efetiva = (vCBS + vIBS) / vBC, em %, três casas.

Uso (com a calculadora em http://localhost:8080): python scripts/consultar_aquisicoes.py
"""
from __future__ import annotations

from pathlib import Path

import yaml

from rtclab.cliente import Calculadora

ARQ = Path(__file__).resolve().parents[1] / "rtclab" / "fin" / "aquisicoes_depara.yaml"
MARCA = "# --- resultado da calculadora local (gerado por scripts/consultar_aquisicoes.py; não editar) ---"


def consultar(dep: dict, calc: Calculadora) -> dict:
    versao = calc._get("/dados-abertos/versao")
    out: dict = {"versao": {k: versao.get(k) for k in ("versaoApp", "versaoDb", "dataVersaoDb") if k in versao}
                 or versao, "subcontas": {}}
    for conta, s in dep["subcontas"].items():
        if not s.get("creditavel"):
            continue
        it = s["item"]
        r_c = {}
        for cen, a in dep["aliquotas_credito"].items():
            cls = calc._get(f"/dados-abertos/classificacoes-tributarias/cbs-ibs/class-trib/{it['cClassTrib']}",
                            data=a["data"])
            cls = cls[0] if isinstance(cls, list) else cls
            item = {"numero": 1, "cst": it["cst"], "cClassTrib": it["cClassTrib"], "baseCalculo": 1000.0,
                    "aliquotasNominais": {"cbs": a["cbs"], "ibsEstadual": a["ibs_uf"], "ibsMunicipal": a["ibs_mun"]}}
            item.update({"nbs": it["nbs"]} if "nbs" in it else {"ncm": it["ncm"]})
            op = {"id": f"aq-{conta}-{cen}", "versao": "1.0.0", "dhFatoGerador": f"{a['data']}T11:00:00-03:00",
                  "municipio": 3550308, "uf": "SP", "itens": [item]}
            obj = calc.observabilidade(op)["objetos"][0]
            if obj.get("estadoItem") != "CALCULO_SIMULADO":
                raise RuntimeError(f"{conta} {cen}: {obj.get('estadoItem')} {obj.get('erros')}")
            g = obj["tribCalc"]["IBSCBS"]["gIBSCBS"]
            vbc = float(g["vBC"])
            trib = float(g["gCBS"]["vCBS"]) + float(g["vIBS"])
            red = float(g["gCBS"].get("gRed", {}).get("pRedAliq", 0.0))
            r_c[cen] = {"aliquota_nominal_pct": a["total"], "reducao_pct": round(red, 3),
                        "aliquota_efetiva_pct": round(100 * trib / vbc, 3),
                        "credito_adquirente": bool(cls.get("indicaApropriacaoCreditoAdquirenteCbs"))}
        out["subcontas"][conta] = r_c
    return out


def gravar(res: dict) -> None:
    texto = ARQ.read_text(encoding="utf-8")
    texto = texto.split(MARCA)[0].rstrip() + "\n\n" + MARCA + "\n"
    texto += yaml.safe_dump({"calculadora": res}, allow_unicode=True, sort_keys=False, width=120)
    ARQ.write_text(texto, encoding="utf-8")


def main() -> None:
    dep = yaml.safe_load(ARQ.read_text(encoding="utf-8"))
    res = consultar(dep, Calculadora())
    gravar(res)
    for conta, r in res["subcontas"].items():
        print(conta, {c: (v["reducao_pct"], v["aliquota_efetiva_pct"]) for c, v in r.items()})
    print("gravado", ARQ)


if __name__ == "__main__":
    main()
