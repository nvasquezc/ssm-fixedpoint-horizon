"""
ssmfx.theory — Cotas teóricas usadas en las pruebas y experimentos.

Unidades: LSB del formato del estado Q(F_s), salvo que se indique otra cosa.
"""

from __future__ import annotations

import math


def deadband_nearest(k: int) -> tuple[int, int]:
    """Conjunto de puntos fijos con entrada cero y redondeo al más cercano (empate hacia +inf):
    -2^{k-1} <= h <= 2^{k-1} - 1."""
    return -(1 << (k - 1)), (1 << (k - 1)) - 1


def deadband_floor_pos(k: int) -> int:
    """Mayor punto fijo positivo con piso: h <= 2^k - 1 (los negativos convergen a 0)."""
    return (1 << k) - 1


def lemma1_t0_bound(h0: int, kmax: int) -> float:
    """Lema 1: pasos hasta cero con truncamiento en magnitud, para toda secuencia k_t <= kmax."""
    r = abs(h0) / (1 << kmax)
    return (1 << kmax) * (1.0 + max(0.0, math.log(r) if r > 0 else 0.0)) + 1.0


def theorem1_tail(lam: float, kmax: int) -> float:
    """Teorema 1 (capa selectiva, redondeo estocástico, k_t determinado por la entrada):
    P(|e_t| >= lam * sqrt(2^kmax) LSB) <= 2 exp(-2 lam^2 (1 - 2^{-kmax-1})).
    (Azuma–Hoeffding con dos incrementos de martingala por paso, cada uno de rango <= 1 LSB.)"""
    return min(1.0, 2.0 * math.exp(-2.0 * lam * lam * (1.0 - 2.0 ** (-kmax - 1))))


def theorem1_max_bound(T: int, delta: float, kmax: int) -> float:
    """Corolario: con probabilidad >= 1 - delta, max_{t<=T} |e_t| <= este valor (LSB)."""
    return math.sqrt((1 << kmax) * math.log(2.0 * T / delta) / (2.0 * (1.0 - 2.0 ** (-kmax - 1))))


def sigma_sr_typical(k: int) -> float:
    """Desviación típica estacionaria con dos redondeos estocásticos y partes fraccionarias
    uniformes (sigma_r^2 = 1/3), a = 1 - 2^{-k}.  En LSB."""
    a = 1.0 - 2.0 ** (-k)
    return math.sqrt((1.0 / 3.0) / (1.0 - a * a))


def sigma_sr_worst(k: int) -> float:
    """Cota de peor caso (sigma_r^2 = 1/2). En LSB."""
    a = 1.0 - 2.0 ** (-k)
    return math.sqrt(0.5 / (1.0 - a * a))
