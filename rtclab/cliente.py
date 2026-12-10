"""Cliente HTTP mínimo da Calculadora de Tributos (execução local)."""
from __future__ import annotations

import os
from typing import Any

import requests

BASE = os.environ.get("RTC_CALC_URL", "http://localhost:8080/api/calculadora")


class Calculadora:
    def __init__(self, base: str = BASE, timeout: float = 30.0):
        self.base = base.rstrip("/")
        self.s = requests.Session()
        self.timeout = timeout

    def _post(self, path: str, payload: dict[str, Any]) -> dict[str, Any]:
        r = self.s.post(f"{self.base}{path}", json=payload, timeout=self.timeout)
        r.raise_for_status()
        return r.json()

    def _get(self, path: str, **params: Any) -> Any:
        r = self.s.get(f"{self.base}{path}", params=params, timeout=self.timeout)
        r.raise_for_status()
        return r.json()

    def regime_geral(self, operacao: dict) -> dict:
        """Falha na primeira inconsistência."""
        return self._post("/regime-geral", operacao)

    def observabilidade(self, operacao: dict) -> dict:
        """Erro por item, sem interromper os demais (preferido para análise de lacunas)."""
        return self._post("/observabilidade/regime-geral", operacao)

    def erro(self, codigo: str) -> Any:
        return self._get("/observabilidade/erros", codigo=codigo)

    def cst(self) -> Any:
        return self._get("/dados-abertos/situacoes-tributarias/cbs-ibs")

    def fundamentacoes(self) -> Any:
        return self._get("/dados-abertos/fundamentacoes-legais")
