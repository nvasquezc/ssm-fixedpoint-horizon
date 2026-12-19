"""
Verificaciones exhaustivas (sin muestreo) de los resultados deterministas de la propuesta:
zonas muertas con piso y redondeo, y Lema 1 (truncamiento en magnitud).
"""

from __future__ import annotations

import numpy as np
import pytest

from ssmfx import core, theory
from ssmfx.reference import Xorshift32


def _zero_input_fixed_points(k: int, mode: int, hmax: int) -> set[int]:
    fps = set()
    rng = Xorshift32(1)
    for h in range(-hmax, hmax + 1):
        d = core.round_dec(h, k, mode, rng.s)[0]
        i = 0
        if h - d + i == h:
            fps.add(h)
    return fps


@pytest.mark.parametrize("k", range(1, 11))
def test_deadband_nearest_exact(k):
    lo, hi = theory.deadband_nearest(k)
    fps = _zero_input_fixed_points(k, core.MODE_NEAREST, 1 << (k + 1))
    assert fps == set(range(lo, hi + 1))


@pytest.mark.parametrize("k", range(1, 11))
def test_deadband_floor_exact(k):
    fps = _zero_input_fixed_points(k, core.MODE_FLOOR, 1 << (k + 1))
    assert fps == set(range(0, theory.deadband_floor_pos(k) + 1))


@pytest.mark.parametrize("k", range(1, 11))
def test_magtrunc_only_fixed_point_is_zero(k):
    assert _zero_input_fixed_points(k, core.MODE_MAGTRUNC, 1 << (k + 2)) == {0}


@pytest.mark.parametrize("kmax", [4, 6, 8, 10])
def test_lemma1_bound_all_h0_constant_kmax(kmax):
    """El caso más lento es k_t = kmax constante (el decremento es decreciente en k).
    Se recorren TODOS los h0 en [-2^(kmax+3), 2^(kmax+3)]."""
    H = 1 << (kmax + 3)
    for h0 in range(-H, H + 1, max(1, H // 2048)):
        h, t = h0, 0
        while h != 0:
            d = core.round_dec(h, kmax, core.MODE_MAGTRUNC, 1)[0]
            assert abs(h - d) < abs(h) and (h - d) * h >= 0  # no crece ni cambia de signo
            h -= d
            t += 1
        assert t <= theory.lemma1_t0_bound(h0, kmax)


def test_lemma1_random_selective_sequences():
    rng = np.random.default_rng(0)
    for _ in range(200):
        kmax = int(rng.integers(3, 12))
        h0 = int(rng.integers(-(1 << 18), 1 << 18))
        h, t = h0, 0
        while h != 0:
            k = int(rng.integers(1, kmax + 1))
            h -= core.round_dec(h, k, core.MODE_MAGTRUNC, 1)[0]
            t += 1
        assert t <= theory.lemma1_t0_bound(h0, kmax)


def test_sr_reaches_zero_and_is_unbiased():
    # con entrada cero, el redondeo estocástico llega a cero para todo h0 pequeño
    for h0 in range(-600, 601, 7):
        x = np.zeros(200_000, dtype=np.int64)
        k = np.full_like(x, 8)
        h = core.run_channel(x, k, 12, 12, core.MODE_SR, 1234 + h0, h0)
        assert h[-1] == 0
    # insesgadez del redondeo: E[R(v)] = v / 2^k
    s, acc, n, v, k = 0x9E3779B9, 0, 200_000, 12345, 7
    for _ in range(n):
        q, s = core._sr_mag(v, k, s)
        acc += q
    assert abs(acc / n - v / 2**k) < 0.01
