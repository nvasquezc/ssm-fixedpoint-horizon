"""
Utilidades compartidas por los experimentos.

Principio rector: toda cifra publicada sale de un JSON en ``data/gold/`` escrito por un script
de ``analysis/tools/``, y toda figura se regenera desde ese JSON sin volver a simular.

Contenido: señal de prueba generada en línea (sin guardar 10^8 muestras en memoria), tabla de
selección k = LUT(|x|), rutas del repositorio y estilo de figuras.
"""

from __future__ import annotations

import math
from pathlib import Path

import numpy as np
from numba import njit

ANALYSIS = Path(__file__).resolve().parents[1]
REPO = ANALYSIS.parent
GOLD = REPO / "data" / "gold"  # resultados versionados (JSON)
FIGURAS = REPO / "docs" / "figuras"  # PNG para README y docs
FIGS_NOTA = REPO / "paper" / "nota-tecnica-01" / "figs"  # PDF vectorial para LaTeX


def guardar_figura(fig, nombre: str) -> None:
    """Guarda ``docs/figuras/<nombre>.png`` y ``paper/nota-tecnica-01/figs/<nombre>.pdf``."""
    FIGURAS.mkdir(parents=True, exist_ok=True)
    FIGS_NOTA.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIGURAS / f"{nombre}.png", dpi=250)
    fig.savefig(FIGS_NOTA / f"{nombre}.pdf")


FX = 12  # bits fraccionales de la entrada
FS = 16  # bits fraccionales del estado
LUT_BITS = 5  # índice de la LUT: 5 bits más significativos de |x| (33 entradas)
KMIN, KMAX = 4, 12


def build_lut(
    kmin: int = KMIN, kmax: int = KMAX, w: float = 8.0, b: float = -9.0, nbits: int = LUT_BITS
) -> np.ndarray:
    """k = clip(round(-log2(1 - a)), kmin, kmax) con a = exp(-softplus(w|x| + b)).
    Imita la selección de Mamba (Delta = softplus(.)) y reemplaza SoftPlus/exp por una tabla."""
    lut = np.empty((1 << nbits) + 1, dtype=np.int64)
    for i in range(lut.shape[0]):
        ax = i / (1 << nbits)
        delta = math.log1p(math.exp(w * ax + b))
        one_minus_a = -math.expm1(-delta)
        lut[i] = min(kmax, max(kmin, round(-math.log2(one_minus_a))))
    return lut


@njit(cache=True, inline="always")
def _u01(s):
    s ^= (s << 13) & 0xFFFFFFFF
    s ^= s >> 17
    s ^= (s << 5) & 0xFFFFFFFF
    return s, s / 4294967296.0


@njit(cache=True)
def signal_step(t, st):
    """Señal tipo vibración con regímenes: amplitud de la componente de ~30 Hz que cambia cada
    20 000 muestras (incluidos silencios), deriva lenta y ruido. st = [rng, amp, offset].
    Devuelve x en [-1, 1) (float) y actualiza st en sitio."""
    if t % 20_000 == 0:
        s, u = _u01(np.int64(st[0]))
        s, v = _u01(s)
        st[0] = s
        if u < 0.10:  # 10 % de los regímenes: silencio total
            st[1] = 0.0
            st[2] = 0.0
        else:
            st[1] = 0.6 * v  # amplitud de vibración
            st[2] = 0.15  # nivel de continua
    if st[1] == 0.0 and st[2] == 0.0:
        return 0.0
    s, u1 = _u01(np.int64(st[0]))
    s, u2 = _u01(s)
    st[0] = s
    x = (
        st[2]
        + 0.3 * math.sin(2 * math.pi * t / 50_000.0)
        + st[1] * math.sin(2 * math.pi * 29.7 * t / 1000.0)
        + 0.05 * (u1 + u2 - 1.0) * 1.7
    )
    if x >= 1.0:
        x = 1.0 - 1e-9
    elif x < -1.0:
        x = -1.0
    return x


def style():
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    plt.style.use(Path(__file__).with_name("ieee.mplstyle"))
    return plt
