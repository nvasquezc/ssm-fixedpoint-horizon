"""
ssmfx.core — Núcleo bit-exacto de recurrencias SSM selectivas en punto fijo (Numba).

Principio rector: tres implementaciones (Numba, Python puro y C99) que producen la misma salida
bit a bit; cualquier cambio de convención se hace en las tres y lo verifica tests/test_bitexact.py.

Convenciones (idénticas en reference.py y en firmware/lib/ssmfx/ssmfx.c):

  * Entrada x en Q(F_x): entero con F_x bits fraccionales.  Estado h en Q(F_s), F_s >= F_x.
    La entrada se alinea con xs = x << (F_s - F_x).
  * Canal (forma EMA), con a_t = 1 - 2^{-k_t}, 1 <= k_t <= 30:
        h_t = h_{t-1} - R_dec(h_{t-1}, k_t) + R_inp(xs_t, k_t)
    es decir  h_t = a_t h_{t-1} + (1 - a_t) xs_t  más el error de redondeo.
  * Modos de redondeo (MODE_*):
        FLOOR     : piso de v / 2^k                    (desplazamiento aritmético)
        NEAREST   : piso de (v + 2^{k-1}) / 2^k         (al más cercano, empate hacia +inf)
        MAGTRUNC  : decremento = sgn(h) * ceil(|h| / 2^k)  (truncamiento en magnitud de a*h);
                    la entrada se redondea como NEAREST
        SR        : redondeo estocástico sobre la magnitud con xorshift32; umbral = los k bits
                    más significativos del generador.  Orden de consumo: primero el decremento,
                    después la entrada (un número por redondeo).
  * Saturación del estado a [-lim, lim - 1], lim = 8 << F_s  (rango real [-8, 8)).
  * Generador: xorshift32 de Marsaglia (13, 17, 5), periodo 2^32 - 1. Semilla no nula.
"""

from __future__ import annotations

import numpy as np
from numba import njit

MODE_FLOOR, MODE_NEAREST, MODE_MAGTRUNC, MODE_SR = 0, 1, 2, 3
MODE_NAMES = {
    MODE_FLOOR: "floor",
    MODE_NEAREST: "nearest",
    MODE_MAGTRUNC: "magtrunc",
    MODE_SR: "sr",
}
MASK32 = 0xFFFFFFFF


@njit(cache=True, inline="always")
def xs32(s):
    """Un paso de xorshift32. s es un entero no negativo < 2^32 (int64 en Numba)."""
    s ^= (s << 13) & MASK32
    s ^= s >> 17
    s ^= (s << 5) & MASK32
    return s


@njit(cache=True, inline="always")
def _sr_mag(v, k, s):
    """Redondeo estocástico de v / 2^k sobre la magnitud. Devuelve (q, s)."""
    m = -v if v < 0 else v
    q = m >> k
    r = m & ((1 << k) - 1)
    s = xs32(s)
    if (s >> (32 - k)) < r:
        q += 1
    return (-q if v < 0 else q), s


@njit(cache=True, inline="always")
def round_dec(h, k, mode, s):
    """Decremento redondeado de h / 2^k según el modo. Devuelve (d, s)."""
    if mode == MODE_FLOOR:
        return h >> k, s
    if mode == MODE_NEAREST:
        return (h + (1 << (k - 1))) >> k, s
    if mode == MODE_MAGTRUNC:
        up = (1 << k) - 1
        if h >= 0:
            return (h + up) >> k, s
        return -((-h + up) >> k), s
    return _sr_mag(h, k, s)


@njit(cache=True, inline="always")
def round_inp(v, k, mode, s):
    """Término de entrada redondeado de v / 2^k según el modo. Devuelve (i, s)."""
    if mode == MODE_FLOOR:
        return v >> k, s
    if mode == MODE_NEAREST or mode == MODE_MAGTRUNC:  # noqa: SIM109 (forma explícita para Numba)
        return (v + (1 << (k - 1))) >> k, s
    return _sr_mag(v, k, s)


@njit(cache=True, inline="always")
def step(h, xs, k, mode, s, lim):
    """Un paso del canal en punto fijo. Devuelve (h_nuevo, s)."""
    d, s = round_dec(h, k, mode, s)
    i, s = round_inp(xs, k, mode, s)
    h = h - d + i
    if h > lim - 1:
        h = lim - 1
    elif h < -lim:
        h = -lim
    return h, s


@njit(cache=True)
def run_channel(x, k, fx, fs, mode, seed, h0=0):
    """Ejecuta el canal sobre arreglos x (int64, Q(fx)) y k (int64). Devuelve h (int64, Q(fs))."""
    g = fs - fx
    lim = 8 << fs
    s = seed & MASK32
    if s == 0:
        s = 0x9E3779B9
    h = h0
    out = np.empty(x.shape[0], dtype=np.int64)
    for t in range(x.shape[0]):
        h, s = step(h, x[t] << g, k[t], mode, s, lim)
        out[t] = h
    return out


# ----------------------------------------------------------------------------
# Selección de k por tabla de consulta (LUT) y con histéresis (tiempo de permanencia)
# ----------------------------------------------------------------------------
@njit(cache=True, inline="always")
def lut_index(xq, fx, nbits):
    """Índice de la LUT a partir de |x| en Q(fx): los nbits más significativos de la magnitud
    en [0, 1] (con saturación en 2^nbits)."""
    m = -xq if xq < 0 else xq
    idx = m >> (fx - nbits)
    top = 1 << nbits
    return top if idx > top else idx


@njit(cache=True, inline="always")
def lut_index_real(xr, nbits):
    """Mismo índice calculado sobre un valor real x (escala unitaria). Para la referencia exacta."""
    m = abs(xr)
    idx = int(np.floor(m * (1 << nbits)))
    top = 1 << nbits
    return top if idx > top else idx


@njit(cache=True, inline="always")
def sel_index(m, u, cur, w, fx, nbits):
    """Índice de la LUT con tramado y con disparador de Schmitt, en unidades de Q(fx).

    m   : |x| en LSB de Q(fx) (entero en la red cuantizada, real en la exacta).
    u   : tramado en LSB de Q(fx), sumado a m antes de buscar el intervalo (0 = sin tramado).
    cur : índice actual (estado del disparador); se ignora si w <= 0.
    w   : margen del disparador de Schmitt en LSB de Q(fx) (0 = sin histéresis).

    El intervalo i cubre [i*b, (i+1)*b) con b = 2^(fx - nbits). Con w > 0 el índice solo cambia
    cuando v = m + u sale de [cur*b - w, (cur+1)*b + w). Con u = 0 y w = 0 coincide con
    lut_index y lut_index_real.
    """
    b = 1 << (fx - nbits)
    v = m + u
    if w > 0 and cur * b - w <= v < (cur + 1) * b + w:
        return cur
    idx = int(np.floor(v / b))
    top = 1 << nbits
    if idx < 0:
        return 0
    return top if idx > top else idx


@njit(cache=True, inline="always")
def dwell_update(k_cur, cnt, cand, dwell):
    """Histéresis por tiempo de permanencia: k solo cambia si el candidato se mantiene distinto
    durante 'dwell' pasos consecutivos. dwell <= 1 equivale a no tener histéresis."""
    if dwell <= 1:
        return cand, 0
    if cand != k_cur:
        cnt += 1
        if cnt >= dwell:
            return cand, 0
        return k_cur, cnt
    return k_cur, 0
