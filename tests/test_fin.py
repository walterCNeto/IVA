from pathlib import Path

import pandas as pd

from rtclab.fin.regime_especifico import apurar

CSV = Path(__file__).parents[1] / "cenarios/financeiras/banco_exemplo.csv"


def test_base_exclui_vedadas_e_reversao_sem_deducao():
    r = apurar(pd.read_csv(CSV), 2027, aliquota=0.10)
    # receitas: 1200+5400+800+150+90 (recuperação sem flag sai) = 7640
    assert r.receitas == 7640.000
    # deduções: 3100+700 (administrativas vedadas) = 3800
    assert r.deducoes == 3800.000
    assert r.base == 3840.000
    assert r.debito == 384.000
    assert r.a_recolher == 359.000
    assert any("art. 186" in a for a in r.avisos)
    assert any("vedadas" in a for a in r.avisos)


def test_sem_aliquota_publicada_avisa():
    r = apurar(pd.read_csv(CSV), 2027)
    assert r.debito is None
    assert any("não publicada" in a for a in r.avisos)
