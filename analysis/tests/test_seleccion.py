"""
Pruebas de ssmfx.core.sel_index (selección con disparador de Schmitt y con tramado).

Cada prueba fija una propiedad que, si fallara, invalidaría la comparación de exp03:
la regla base debe coincidir exactamente con la de exp01/exp02, la red cuantizada y la exacta
deben dar el mismo índice sobre el mismo valor, y la histéresis debe sostener el índice dentro
de su banda y solo ahí.
"""

from __future__ import annotations

import numpy as np
import pytest

from ssmfx import core

FX, NB = 12, 5
B = 1 << (FX - NB)  # 128 LSB de Q(12) por intervalo
TOP = 1 << NB


def test_base_coincide_con_lut_index_entero():
    for m in range(0, (TOP + 2) * B):
        assert core.sel_index(m, 0, 0, 0, FX, NB) == core.lut_index(m, FX, NB)
        assert core.sel_index(m, 0, 0, 0, FX, NB) == core.lut_index(-m, FX, NB)


def test_base_coincide_con_lut_index_real():
    rng = np.random.default_rng(1)
    for xr in rng.uniform(-1.2, 1.2, 20_000):
        esperado = core.lut_index_real(xr, NB)
        assert core.sel_index(abs(xr) * (1 << FX), 0.0, 0, 0, FX, NB) == esperado


def test_entero_y_real_coinciden_con_tramado():
    """Mismo valor y mismo tramado: la red cuantizada y la exacta eligen el mismo índice."""
    rng = np.random.default_rng(2)
    for m, u in zip(rng.integers(0, 4096, 20_000), rng.integers(-64, 64, 20_000), strict=True):
        assert core.sel_index(int(m), int(u), 0, 0, FX, NB) == core.sel_index(
            float(m), float(u), 0, 0, FX, NB
        )


def test_tramado_satura_en_los_extremos():
    assert core.sel_index(0, -64, 0, 0, FX, NB) == 0
    assert core.sel_index(TOP * B + 500, 64, 0, 0, FX, NB) == TOP


@pytest.mark.parametrize("w", [4, 16, 64])
def test_schmitt_sostiene_dentro_de_la_banda(w):
    cur = 10
    for v in range(cur * B - w, (cur + 1) * B + w):
        assert core.sel_index(v, 0, cur, w, FX, NB) == cur


@pytest.mark.parametrize("w", [4, 16, 64])
def test_schmitt_cambia_fuera_de_la_banda(w):
    cur = 10
    assert core.sel_index((cur + 1) * B + w, 0, cur, w, FX, NB) == cur + 1
    assert core.sel_index(cur * B - w - 1, 0, cur, w, FX, NB) == cur - 1


def test_schmitt_con_margen_cero_es_la_base():
    for m in range(0, TOP * B, 7):
        assert core.sel_index(m, 0, 13, 0, FX, NB) == core.sel_index(m, 0, 0, 0, FX, NB)
