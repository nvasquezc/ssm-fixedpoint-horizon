"""
exp02 — Acoplamiento entre el ruido de redondeo y la selección en una red de dos capas.

Capa 1: entrada x (señal de comun.py), k1 = LUT(|x|), estado h1 con redondeo estocástico.
Capa 2: entrada x2 = h1 recuantizado a Q(FX) (al más cercano), k2 = LUT(|x2|), estado h2 (SR).
Referencia exacta: la misma red en float64; su k2 sale de la entrada exacta de la capa 2.

En la red cuantizada, el ruido de la capa 1 puede cambiar el índice de la LUT de la capa 2
y, con él, k2: los pesos que propagan el error dejan de ser independientes del ruido (el caso
no cubierto por el Teorema 1). Se comparan tres variantes de la capa 2 cuantizada:
  * acoplada : usa su propio k2 (el caso real);
  * oráculo  : usa el k2 de la referencia exacta (aísla el efecto de los cambios de k2);
  * cada variante con histéresis de permanencia D en la selección (también en la referencia).

Uso:  uv run python tools/exp02_dos_capas.py [--T 100000000]
"""

from __future__ import annotations

import argparse
import json
import time

import numpy as np
from numba import njit

from comun import FS, FX, GOLD, KMAX, LUT_BITS, build_lut, guardar_figura, signal_step, style
from ssmfx import core

LAMS = np.round(np.arange(0.25, 8.01, 0.25), 2)
DWELLS = [1, 4, 16, 64, 256]


@njit(cache=True)
def run(T, lut, dwell, lams_lsb):
    g = FS - FX
    lim = 8 << FS
    st = np.array([0x2545F491, 0.0, 0.0])
    s1 = 0x9E3779B9
    s2c = 0x12345678
    s2o = 0x12345678
    h1 = 0
    h1e = 0.0
    h2c = 0
    h2o = 0
    h2e = 0.0
    h2e_prev = 0.0
    kq, cq = lut[0], 0
    ke, ce = lut[0], 0
    mismatch = 0
    switches_e = 0
    nl = lams_lsb.shape[0]
    cnt_c = np.zeros(nl, dtype=np.int64)
    cnt_o = np.zeros(nl, dtype=np.int64)
    sc2 = 0.0
    so2 = 0.0
    maxc = 0.0
    maxo = 0.0
    e1sq = 0.0
    h2m = 0.0  # capa 2 EXACTA con la entrada y la k2 de la red cuantizada
    sa2 = 0.0
    sb2 = 0.0
    maxa = 0.0
    maxb = 0.0
    cnt_a = np.zeros(nl, dtype=np.int64)
    run_len = 0
    max_run = 0
    n_runs = 0
    beta = 0.0  # cota recursiva del Lema 2 para |B_t|
    viol = 0
    for t in range(T):
        # ---- capa 1 ----
        x = signal_step(t, st)
        xq = np.int64(np.floor(x * (1 << FX) + 0.5))
        k1 = lut[core.lut_index(xq, FX, LUT_BITS)]
        xs = xq << g
        h1, s1 = core.step(h1, xs, k1, core.MODE_SR, s1, lim)
        c1 = 1.0 / (1 << k1)
        h1e = h1e - h1e * c1 + xs * c1
        e1sq += (h1 - h1e) ** 2
        # ---- entrada de la capa 2 ----
        x2q = (h1 + (1 << (g - 1))) >> g  # recuantización a Q(FX)
        x2e = h1e / (1 << FS)  # valor real exacto
        candq = lut[core.lut_index(x2q, FX, LUT_BITS)]
        cande = lut[core.lut_index_real(x2e, LUT_BITS)]
        ke_old = ke
        kq, cq = core.dwell_update(kq, cq, candq, dwell)
        ke, ce = core.dwell_update(ke, ce, cande, dwell)
        if ke != ke_old:
            switches_e += 1
        if kq != ke:
            mismatch += 1
            run_len += 1
            if run_len > max_run:
                max_run = run_len
        elif run_len > 0:
            n_runs += 1
            run_len = 0
        # ---- capa 2 ----
        xs2 = x2q << g
        h2c, s2c = core.step(h2c, xs2, kq, core.MODE_SR, s2c, lim)  # acoplada
        h2o, s2o = core.step(h2o, xs2, ke, core.MODE_SR, s2o, lim)  # oráculo
        c2 = 1.0 / (1 << ke)
        h2e_prev = h2e
        h2e = h2e - h2e * c2 + h1e * c2
        cm = 1.0 / (1 << kq)
        beta = (1.0 - cm) * beta + cm * abs(xs2 - h1e) + abs(cm - c2) * abs(h1e - h2e_prev)
        h2m = h2m - h2m * cm + xs2 * cm
        ea = abs(h2c - h2m)  # término A: redondeo de la capa 2 (Teorema 1 condicional)
        eb = abs(h2m - h2e)  # término B: perturbación del modelo exacto (entrada y k2)
        if eb > beta * (1.0 + 1e-9) + 1e-6:
            viol += 1
        sa2 += ea * ea
        sb2 += eb * eb
        if ea > maxa:
            maxa = ea
        if eb > maxb:
            maxb = eb
        for j in range(nl):
            if ea >= lams_lsb[j]:
                cnt_a[j] += 1
            else:
                break
        ec = abs(h2c - h2e)
        eo = abs(h2o - h2e)
        sc2 += ec * ec
        so2 += eo * eo
        if ec > maxc:
            maxc = ec
        if eo > maxo:
            maxo = eo
        for j in range(nl):
            if ec >= lams_lsb[j]:
                cnt_c[j] += 1
            else:
                break
        for j in range(nl):
            if eo >= lams_lsb[j]:
                cnt_o[j] += 1
            else:
                break
    mean_run = mismatch / max(n_runs, 1)
    return (
        mismatch / T,
        switches_e / T,
        np.sqrt(sc2 / T),
        np.sqrt(so2 / T),
        maxc,
        maxo,
        cnt_c / T,
        cnt_o / T,
        np.sqrt(e1sq / T),
        np.sqrt(sa2 / T),
        np.sqrt(sb2 / T),
        maxa,
        maxb,
        cnt_a / T,
        float(max_run),
        mean_run,
        float(viol),
    )


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--T", type=int, default=100_000_000)
    args = ap.parse_args()
    lut = build_lut()
    scale = np.sqrt(2.0**KMAX)
    out = {"T": args.T, "lams": LAMS.tolist(), "scale_lsb": scale, "dwells": DWELLS, "runs": {}}
    for D in DWELLS:
        t0 = time.time()
        r = run(args.T, lut, D, LAMS * scale)
        keys = [
            "mismatch_rate",
            "switch_rate_exact",
            "rms_coupled",
            "rms_oracle",
            "max_coupled",
            "max_oracle",
            "freq_coupled",
            "freq_oracle",
            "rms_layer1",
            "rms_A_rounding",
            "rms_B_model",
            "max_A_rounding",
            "max_B_model",
            "freq_A",
            "max_mismatch_run",
            "mean_mismatch_run",
            "lemma2_violations",
        ]
        rec = {
            k: (v.tolist() if isinstance(v, np.ndarray) else float(v))
            for k, v in zip(keys, r, strict=True)
        }
        out["runs"][str(D)] = rec
        print(
            f"D={D:4d}  desajuste k2={rec['mismatch_rate']:.2e}  "
            f"cambios/paso={rec['switch_rate_exact']:.2e}  "
            f"rms acopl={rec['rms_coupled']:8.2f}  rms orác={rec['rms_oracle']:8.2f}  "
            f"max acopl={rec['max_coupled']:8.1f}  max orác={rec['max_oracle']:8.1f}  "
            f"| A: rms={rec['rms_A_rounding']:6.2f} max={rec['max_A_rounding']:6.1f}  "
            f"B: rms={rec['rms_B_model']:7.2f} max={rec['max_B_model']:7.1f}  "
            f"racha máx={rec['max_mismatch_run']:.0f} media={rec['mean_mismatch_run']:.1f}  "
            f"viol. Lema 2={rec['lemma2_violations']:.0f}  ({time.time() - t0:.1f} s)"
        )
    GOLD.mkdir(parents=True, exist_ok=True)
    (GOLD / "exp02.json").write_text(json.dumps(out, indent=1))
    figure(out)


def replot():
    figure(json.loads((GOLD / "exp02.json").read_text()))


def figure(out):
    plt = style()
    fig, (A, B) = plt.subplots(1, 2, figsize=(6.5, 2.45), constrained_layout=True)
    D = np.array(out["dwells"])
    R = {d: out["runs"][str(d)] for d in D}
    A.plot(
        D,
        [R[d]["mean_mismatch_run"] for d in D],
        color="#D55E00",
        marker="D",
        ms=3.2,
        label="racha media de desajuste",
    )
    A.plot(
        D,
        [R[d]["max_mismatch_run"] for d in D],
        color="#D55E00",
        marker="D",
        ms=3.2,
        mfc="white",
        ls=":",
        label="racha máxima de desajuste",
    )
    A.plot(
        D,
        [1.0 / R[d]["switch_rate_exact"] for d in D],
        color="#0072B2",
        marker="o",
        ms=3.2,
        label=r"pasos entre cambios de $k_2$",
    )
    A.set_xscale("log", base=2)
    A.set_yscale("log")
    A.set_xlabel(r"permanencia mínima $D$ [pasos]")
    A.set_ylabel("pasos")
    A.legend(loc="upper left", fontsize=6.2)
    A.text(-0.13, 1.0, "(a)", transform=A.transAxes, fontweight="bold", fontsize=9, va="bottom")
    B.plot(
        D,
        [R[d]["max_A_rounding"] for d in D],
        color="#009E73",
        marker="^",
        ms=3.4,
        label="A: redondeo de la capa 2 (máx)",
    )
    B.plot(
        D,
        [R[d]["max_B_model"] for d in D],
        color="#CC79A7",
        marker="s",
        ms=3.2,
        label=r"B: perturbación de selección (máx)",
    )
    B.plot(
        D,
        [R[d]["rms_A_rounding"] for d in D],
        color="#009E73",
        marker="^",
        ms=3.4,
        mfc="white",
        ls=":",
        label="A (RMS)",
    )
    B.plot(
        D,
        [R[d]["rms_B_model"] for d in D],
        color="#CC79A7",
        marker="s",
        ms=3.2,
        mfc="white",
        ls=":",
        label="B (RMS)",
    )
    from ssmfx import theory

    cor = theory.theorem1_max_bound(out["T"], 0.05, KMAX)
    B.axhline(
        cor, color="0.1", ls=(0, (4, 2)), lw=0.8, label=r"Corolario del Teorema 1 ($\delta=0.05$)"
    )
    B.set_xscale("log", base=2)
    B.set_yscale("log")
    B.set_xlabel(r"permanencia mínima $D$ [pasos]")
    B.set_ylabel(r"error de la capa 2 [LSB]")
    B.legend(loc="upper left", fontsize=5.8)
    B.set_ylim(5, 1e5)
    B.text(-0.15, 1.0, "(b)", transform=B.transAxes, fontweight="bold", fontsize=9, va="bottom")
    guardar_figura(fig, "02-dos-capas-seleccion")


if __name__ == "__main__":
    main()
