"""
exp01 — Verificación del Teorema 1 a 10^8 pasos.

Una capa selectiva: k_t = LUT(|x_t|) en [KMIN, KMAX]; estado Q(FS), entrada Q(FX).
Para cada modo de redondeo se compara el estado en punto fijo con la referencia exacta que usa
la MISMA secuencia k_t, y se acumulan, sin guardar las trayectorias:
  * frecuencia empírica de |e_t| >= lam * sqrt(2^KMAX)  (LSB)  para una rejilla de lam;
  * sesgo, RMS y máximo de e_t;  máximo acumulado en puntos log-espaciados de t;
  * histograma de k_t.
Teorema 1:  P(|e_t| >= lam sqrt(2^kmax)) <= 2 exp(-2 lam^2 (1 - 2^{-kmax-1}))  (solo para SR).
Corolario:  con prob. >= 1 - delta,
            max_{t<=T} |e_t| <= sqrt(2^kmax ln(2T/delta) / (2(1-2^{-kmax-1}))).

Uso:  uv run python tools/exp01_teorema1.py [--T 100000000]
"""

from __future__ import annotations

import argparse
import json
import time

import numpy as np
from numba import njit

from comun import FS, FX, GOLD, KMAX, KMIN, LUT_BITS, build_lut, guardar_figura, signal_step, style
from ssmfx import core, theory

LAMS = np.round(np.arange(0.25, 6.01, 0.25), 2)


@njit(cache=True)
def run(T, mode, seed, lut, lams_lsb, checkpoints):
    g = FS - FX
    lim = 8 << FS
    s = seed
    st = np.array([0x2545F491, 0.0, 0.0])
    h = 0
    he = 0.0
    counts = np.zeros(lams_lsb.shape[0], dtype=np.int64)
    khist = np.zeros(32, dtype=np.int64)
    s1 = 0.0
    s2 = 0.0
    emax = 0.0
    runmax = np.zeros(checkpoints.shape[0])
    ci = 0
    for t in range(T):
        x = signal_step(t, st)
        xq = np.int64(np.floor(x * (1 << FX) + 0.5))
        k = lut[core.lut_index(xq, FX, LUT_BITS)]
        khist[k] += 1
        xs = xq << g
        h, s = core.step(h, xs, k, mode, s, lim)
        c = 1.0 / (1 << k)
        he = he - he * c + xs * c
        e = h - he
        ae = abs(e)
        s1 += e
        s2 += e * e
        if ae > emax:
            emax = ae
        for j in range(lams_lsb.shape[0]):
            if ae >= lams_lsb[j]:
                counts[j] += 1
            else:
                break
        if ci < checkpoints.shape[0] and t + 1 == checkpoints[ci]:
            runmax[ci] = emax
            ci += 1
    return counts, khist, s1 / T, np.sqrt(s2 / T), emax, runmax


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--T", type=int, default=100_000_000)
    args = ap.parse_args()
    T = args.T
    lut = build_lut()
    scale = np.sqrt(2.0**KMAX)  # sqrt(tau_max) en LSB
    lams_lsb = LAMS * scale
    checkpoints = np.unique(np.logspace(3, np.log10(T), 40).astype(np.int64))
    out = {
        "T": T,
        "FX": FX,
        "FS": FS,
        "KMIN": KMIN,
        "KMAX": KMAX,
        "lut": lut.tolist(),
        "lams": LAMS.tolist(),
        "scale_lsb": scale,
        "theorem1": [theory.theorem1_tail(l, KMAX) for l in LAMS],
        "checkpoints": checkpoints.tolist(),
        "corollary_max_lsb_delta0.05": [
            theory.theorem1_max_bound(int(c), 0.05, KMAX) for c in checkpoints
        ],
        "sigma_typical_kmax": theory.sigma_sr_typical(KMAX),
        "sigma_worst_kmax": theory.sigma_sr_worst(KMAX),
        "modes": {},
    }
    for mode in (core.MODE_SR, core.MODE_NEAREST, core.MODE_MAGTRUNC):
        t0 = time.time()
        counts, khist, bias, rms, emax, runmax = run(
            T, mode, 0x9E3779B9, lut, lams_lsb, checkpoints
        )
        name = core.MODE_NAMES[mode]
        out["modes"][name] = {
            "freq": (counts / T).tolist(),
            "bias_lsb": bias,
            "rms_lsb": rms,
            "max_lsb": emax,
            "runmax_lsb": runmax.tolist(),
            "khist": khist.tolist(),
            "seconds": time.time() - t0,
        }
        print(
            f"{name:9s} sesgo={bias:+9.3f} LSB  rms={rms:8.3f}  max={emax:9.1f}  "
            f"({time.time() - t0:.1f} s)"
        )
    GOLD.mkdir(parents=True, exist_ok=True)
    (GOLD / "exp01.json").write_text(json.dumps(out, indent=1), encoding="utf-8", newline="\n")
    figure(out)


def figure(out):
    plt = style()
    OI = {"sr": "#D55E00", "nearest": "#0072B2", "magtrunc": "#009E73"}
    lab = {"sr": "estocástico", "nearest": "más cercano", "magtrunc": "trunc. magnitud"}
    mk = {"sr": "D", "nearest": "o", "magtrunc": "^"}
    fig, (A, B) = plt.subplots(1, 2, figsize=(6.5, 2.45), constrained_layout=True)
    lams = np.array(out["lams"])
    A.plot(lams, out["theorem1"], color="0.1", ls=(0, (4, 2)), lw=0.9, label="Teorema 1 (cota)")
    for m in ("sr", "nearest", "magtrunc"):
        f = np.array(out["modes"][m]["freq"])
        f[f == 0] = np.nan
        A.plot(lams, f, color=OI[m], marker=mk[m], ms=3, lw=0.9, label=lab[m])
    A.set_yscale("log")
    A.set_ylim(1e-9, 2)
    A.set_xlabel(r"$\lambda$")
    A.set_ylabel(r"frecuencia de $|e_t|\geq\lambda\sqrt{2^{k_{\max}}}$")
    A.legend(loc="lower left", fontsize=6.3)
    A.text(-0.13, 1.0, "(a)", transform=A.transAxes, fontweight="bold", fontsize=9, va="bottom")
    cp = np.array(out["checkpoints"])
    B.plot(
        cp,
        out["corollary_max_lsb_delta0.05"],
        color="0.1",
        ls=(0, (4, 2)),
        lw=0.9,
        label=r"Corolario ($\delta=0.05$)",
    )
    for m in ("sr", "nearest", "magtrunc"):
        B.plot(cp, out["modes"][m]["runmax_lsb"], color=OI[m], lw=1.0, label=lab[m])
    B.set_xscale("log")
    B.set_yscale("log")
    B.set_xlabel(r"horizonte $T$ [pasos]")
    B.set_ylabel(r"$\max_{t\leq T}|e_t|$ [LSB]")
    B.legend(loc="upper left", fontsize=6.3)
    B.text(-0.15, 1.0, "(b)", transform=B.transAxes, fontweight="bold", fontsize=9, va="bottom")
    guardar_figura(fig, "01-teorema1-colas")


if __name__ == "__main__":
    main()
