"""
exp03 — Selección robusta al ruido de redondeo en una red de dos capas.

Misma red que exp02 (capa 1 y capa 2 selectivas, redondeo estocástico, generadores
independientes por capa). Cambia solo la regla que convierte |x2| en el índice de la LUT de la
capa 2, aplicada igual en la red cuantizada y en la exacta:

  * base     : idx = floor(|x2| / b), b = 2^(FX - LUT_BITS). Reproduce exp02 con D = 1.
  * schmitt w: disparador de Schmitt; el índice solo cambia cuando |x2| sale de
               [idx*b - w, (idx+1)*b + w).  w en LSB de Q(FX).
  * tramado A: idx = floor((|x2| + u_t) / b), u_t uniforme entero en [-A, A) LSB de Q(FX), el
               MISMO u_t en la red cuantizada y en la exacta (números aleatorios comunes,
               generador propio, independiente del redondeo).

Se mide, como en exp02, la descomposición del error de la capa 2 en A (redondeo) y B (selección),
las rachas de desajuste k2 != k2_exacta y la cota del Lema 2. Además se mide el costo funcional:
la diferencia entre la capa 2 exacta con la regla probada y la capa 2 exacta con la regla base.

Qué refutaría cada predicción:
  * Control: si «base» no reproduce exactamente exp02 con D = 1, el experimento está mal armado.
  * Schmitt (se predice que empeora): se refuta si la racha máxima y el máximo de B no crecen con w.
  * Tramado (se predice que mejora): se refuta si el máximo de B no baja frente a «base».
  * Lema 2: se refuta con una sola violación de |B_t| <= beta_t.

Uso:  uv run python tools/exp03_seleccion_robusta.py [--T 100000000]
"""

from __future__ import annotations

import argparse
import json
import time

import numpy as np
from numba import njit

from comun import FS, FX, GOLD, KMAX, LUT_BITS, build_lut, guardar_figura, signal_step, style
from ssmfx import core, theory

# (nombre, margen de Schmitt w, amplitud de tramado A), en LSB de Q(FX); el intervalo mide 128.
CONFIGS = [
    ("base", 0, 0),
    ("schmitt-4", 4, 0),
    ("schmitt-16", 16, 0),
    ("schmitt-64", 64, 0),
    ("tramado-16", 0, 16),
    ("tramado-64", 0, 64),
]
# Semillas (señal, redondeo de la capa 1, redondeo de la capa 2, tramado). La 0 es la de exp02.
SEMILLAS_EXP02 = (0x2545F491, 0x9E3779B9, 0x12345678, 0x6A09E667)


def semillas(n: int) -> list[tuple[int, int, int, int]]:
    """n juegos de semillas no nulas; el primero reproduce exp02."""
    out = [SEMILLAS_EXP02]
    s = 0xBB67AE85
    while len(out) < n:
        juego = []
        for _ in range(4):
            s ^= (s << 13) & 0xFFFFFFFF
            s ^= s >> 17
            s ^= (s << 5) & 0xFFFFFFFF
            juego.append(s)
        out.append(tuple(juego))
    return out


@njit(cache=True)
def run(T, lut, w, amp, sem_senal, sem1, sem2, sem_tramado):
    g = FS - FX
    lim = 8 << FS
    escala = float(1 << FX)
    st = np.array([float(sem_senal), 0.0, 0.0])
    s1 = sem1
    s2 = sem2
    sd = sem_tramado
    bits = 0
    while (1 << bits) < 2 * amp:
        bits += 1
    h1 = 0
    h1e = 0.0
    h2c = 0  # capa 2 cuantizada
    h2e = 0.0  # capa 2 de la red exacta, regla probada
    h2b = 0.0  # capa 2 de la red exacta, regla base (costo funcional)
    h2m = 0.0  # capa 2 exacta con la entrada y la k2 de la red cuantizada
    iq = 0
    ie = 0
    ke = lut[0]
    mismatch = 0
    switches_e = 0
    run_len = 0
    max_run = 0
    n_runs = 0
    beta = 0.0
    viol = 0
    sa2 = 0.0
    sb2 = 0.0
    sc2 = 0.0
    sf2 = 0.0
    maxa = 0.0
    maxb = 0.0
    maxc = 0.0
    maxf = 0.0
    max_salto = 0.0  # máx. del término |c' - c~| |x~ - h~_{t-1}| del Lema 2 (un solo paso)
    k_en_maxb = 0  # k2 de la red exacta en el paso donde B alcanza su máximo
    hist_k_desajuste = np.zeros(KMAX + 1, dtype=np.int64)  # k2 exacta en pasos con desajuste
    for t in range(T):
        # ---- capa 1 (idéntica a exp02) ----
        x = signal_step(t, st)
        xq = np.int64(np.floor(x * (1 << FX) + 0.5))
        k1 = lut[core.lut_index(xq, FX, LUT_BITS)]
        xs = xq << g
        h1, s1 = core.step(h1, xs, k1, core.MODE_SR, s1, lim)
        c1 = 1.0 / (1 << k1)
        h1e = h1e - h1e * c1 + xs * c1
        # ---- selección de la capa 2 ----
        x2q = (h1 + (1 << (g - 1))) >> g
        x2e = h1e / (1 << FS)
        u = 0
        if amp > 0:
            sd = core.xs32(sd)
            u = (sd >> (32 - bits)) - amp
        mq = -x2q if x2q < 0 else x2q
        me = abs(x2e) * escala
        iq = core.sel_index(mq, u, iq, w, FX, LUT_BITS)
        ie = core.sel_index(me, float(u), ie, w, FX, LUT_BITS)
        ib = core.sel_index(me, 0.0, 0, 0, FX, LUT_BITS)
        kq = lut[iq]
        ke_old = ke
        ke = lut[ie]
        kb = lut[ib]
        if ke != ke_old:
            switches_e += 1
        if kq != ke:
            hist_k_desajuste[ke] += 1
            mismatch += 1
            run_len += 1
            if run_len > max_run:
                max_run = run_len
        elif run_len > 0:
            n_runs += 1
            run_len = 0
        # ---- capa 2 ----
        xs2 = x2q << g
        h2c, s2 = core.step(h2c, xs2, kq, core.MODE_SR, s2, lim)
        c2 = 1.0 / (1 << ke)
        h2e_prev = h2e
        h2e = h2e - h2e * c2 + h1e * c2
        cb = 1.0 / (1 << kb)
        h2b = h2b - h2b * cb + h1e * cb
        cm = 1.0 / (1 << kq)
        salto = abs(cm - c2) * abs(h1e - h2e_prev)
        max_salto = max(max_salto, salto)
        beta = (1.0 - cm) * beta + cm * abs(xs2 - h1e) + salto
        h2m = h2m - h2m * cm + xs2 * cm
        ea = abs(h2c - h2m)
        eb = abs(h2m - h2e)
        ec = abs(h2c - h2e)
        ef = abs(h2e - h2b)
        if eb > beta * (1.0 + 1e-9) + 1e-6:
            viol += 1
        sa2 += ea * ea
        sb2 += eb * eb
        sc2 += ec * ec
        sf2 += ef * ef
        maxa = max(maxa, ea)
        if eb > maxb:
            maxb = eb
            k_en_maxb = ke
        maxc = max(maxc, ec)
        maxf = max(maxf, ef)
    # Misma definición de racha media que exp02 (una racha abierta al final no se cuenta).
    return (
        mismatch / T,
        switches_e / T,
        mismatch / max(n_runs, 1),
        float(max_run),
        np.sqrt(sa2 / T),
        maxa,
        np.sqrt(sb2 / T),
        maxb,
        np.sqrt(sc2 / T),
        maxc,
        np.sqrt(sf2 / T),
        maxf,
        float(viol),
        max_salto,
        float(k_en_maxb),
        hist_k_desajuste,
    )


CLAVES = [
    "mismatch_rate",
    "switch_rate_exact",
    "mean_mismatch_run",
    "max_mismatch_run",
    "rms_A_rounding",
    "max_A_rounding",
    "rms_B_model",
    "max_B_model",
    "rms_total",
    "max_total",
    "rms_functional",
    "max_functional",
    "lemma2_violations",
    "max_jump_term",
    "k_exact_at_max_B",
    "mismatch_k_hist",
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--T", type=int, default=100_000_000)
    ap.add_argument("--semillas", type=int, default=5)
    args = ap.parse_args()
    juegos = semillas(args.semillas)
    lut = build_lut()
    out = {
        "T": args.T,
        "FX": FX,
        "FS": FS,
        "KMAX": KMAX,
        "bin_lsb_qfx": 1 << (FX - LUT_BITS),
        "corollary_max_lsb_delta0.05": theory.theorem1_max_bound(args.T, 0.05, KMAX),
        "configs": [{"name": n, "w": w, "A": a} for n, w, a in CONFIGS],
        "runs": {},
    }
    out["seeds"] = [list(j) for j in juegos]
    for nombre, w, amp in CONFIGS:
        recs = []
        for juego in juegos:
            t0 = time.time()
            r = run(args.T, lut, w, amp, *juego)
            rec = {
                k: (v.tolist() if isinstance(v, np.ndarray) else float(v))
                for k, v in zip(CLAVES, r, strict=True)
            }
            rec["seconds"] = time.time() - t0
            recs.append(rec)
        out["runs"][nombre] = recs
        mb = [r["max_B_model"] for r in recs]
        mr = [r["max_mismatch_run"] for r in recs]
        print(
            f"{nombre:11s} B máx: mediana={np.median(mb):8.1f} [{min(mb):8.1f}, {max(mb):8.1f}]  "
            f"racha máx: mediana={np.median(mr):6.0f} [{min(mr):.0f}, {max(mr):.0f}]  "
            f"viol. Lema 2={sum(r['lemma2_violations'] for r in recs):.0f}  "
            f"({sum(r['seconds'] for r in recs):.1f} s)"
        )
    GOLD.mkdir(parents=True, exist_ok=True)
    (GOLD / "exp03.json").write_text(json.dumps(out, indent=1), encoding="utf-8", newline="\n")
    figure(out)


def _resumen(out, nombres, clave):
    """Mediana y distancias a mínimo y máximo sobre las semillas (para barras de error)."""
    med, lo, hi = [], [], []
    for n in nombres:
        v = np.array([r[clave] for r in out["runs"][n]], dtype=float)
        m = np.median(v)
        med.append(m)
        lo.append(m - v.min())
        hi.append(v.max() - m)
    return np.array(med), np.array([lo, hi])


def figure(out):
    plt = style()
    nombres = [c["name"] for c in out["configs"]]
    x = np.arange(len(nombres))
    etiquetas = [n.replace("-", "\n") for n in nombres]
    n_sem = len(out["seeds"])
    fig, (A, B) = plt.subplots(1, 2, figsize=(6.5, 2.6), constrained_layout=True)

    for clave, mfc, lab in (
        ("mean_mismatch_run", "#D55E00", "racha media"),
        ("max_mismatch_run", "white", "racha máxima"),
    ):
        m, e = _resumen(out, nombres, clave)
        A.errorbar(
            x, m, yerr=e, fmt="D", color="#D55E00", mfc=mfc, ms=4, capsize=2, lw=0.8, label=lab
        )
    A.set_yscale("log")
    A.set_ylabel("racha de desajuste [pasos]")
    A.set_xticks(x, etiquetas, fontsize=6.5)
    A.legend(loc="upper left", fontsize=6.2)
    A.text(-0.15, 1.0, "(a)", transform=A.transAxes, fontweight="bold", fontsize=9, va="bottom")

    dx = 0.18
    for clave, desp, color, marca, lab in (
        ("max_A_rounding", -dx, "#009E73", "^", "A: redondeo (máx)"),
        ("max_B_model", 0.0, "#CC79A7", "s", "B: selección (máx)"),
        (
            "max_jump_term",
            dx,
            "0.35",
            "x",
            r"salto de un paso $|\Delta c|\,|\tilde x-\tilde h|$",
        ),
    ):
        m, e = _resumen(out, nombres, clave)
        B.errorbar(x + desp, m, yerr=e, fmt=marca, color=color, ms=4, capsize=2, lw=0.8, label=lab)
    B.axhline(
        out["corollary_max_lsb_delta0.05"],
        color="0.1",
        ls=(0, (4, 2)),
        lw=0.8,
        label=r"Corolario del Teorema 1 ($\delta=0.05$)",
    )
    B.set_yscale("log")
    B.set_ylabel(r"error de la capa 2 [LSB]")
    B.set_xticks(x, etiquetas, fontsize=6.5)
    B.set_ylim(80, 3e4)
    B.legend(loc="upper left", fontsize=5.6, ncol=2, columnspacing=0.8)
    B.text(-0.15, 1.0, "(b)", transform=B.transAxes, fontweight="bold", fontsize=9, va="bottom")
    A.text(
        0.98,
        0.97,
        f"mediana y rango\nsobre {n_sem} semillas",
        transform=A.transAxes,
        ha="right",
        va="top",
        fontsize=6,
        color="0.35",
    )
    guardar_figura(fig, "03-seleccion-robusta")


if __name__ == "__main__":
    main()
