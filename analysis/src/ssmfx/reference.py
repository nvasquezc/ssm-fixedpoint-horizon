"""
ssmfx.reference — Implementación en Python puro, lenta y legible, de las mismas operaciones
que ssmfx.core (Numba) y firmware/lib/ssmfx/ssmfx.c. Existe solo para las pruebas de equivalencia
bit a bit.
"""

from __future__ import annotations

MASK32 = 0xFFFFFFFF


class Xorshift32:
    def __init__(self, seed: int = 0x9E3779B9):
        self.s = (seed & MASK32) or 0x9E3779B9

    def next(self) -> int:
        x = self.s
        x ^= (x << 13) & MASK32
        x ^= x >> 17
        x ^= (x << 5) & MASK32
        self.s = x
        return x


def _sr_mag(v: int, k: int, rng: Xorshift32) -> int:
    m = -v if v < 0 else v
    q, r = m >> k, m & ((1 << k) - 1)
    if (rng.next() >> (32 - k)) < r:
        q += 1
    return -q if v < 0 else q


def round_dec(h: int, k: int, mode: int, rng: Xorshift32) -> int:
    if mode == 0:
        return h >> k
    if mode == 1:
        return (h + (1 << (k - 1))) >> k
    if mode == 2:
        up = (1 << k) - 1
        return (h + up) >> k if h >= 0 else -((-h + up) >> k)
    return _sr_mag(h, k, rng)


def round_inp(v: int, k: int, mode: int, rng: Xorshift32) -> int:
    if mode == 0:
        return v >> k
    if mode in (1, 2):
        return (v + (1 << (k - 1))) >> k
    return _sr_mag(v, k, rng)


def run_channel(x, k, fx: int, fs: int, mode: int, seed: int, h0: int = 0) -> list[int]:
    g, lim = fs - fx, 8 << fs
    rng, h, out = Xorshift32(seed), h0, []
    for xt, kt in zip(x, k, strict=True):
        d = round_dec(h, int(kt), mode, rng)
        i = round_inp(int(xt) << g, int(kt), mode, rng)
        h = h - d + i
        h = lim - 1 if h > lim - 1 else (-lim if h < -lim else h)
        out.append(h)
    return out
