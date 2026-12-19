"""
Exporta los resultados versionados a ``docs/07-resultados-experimentos.md`` y regenera figuras.

Principio rector: el informe de resultados no se edita a mano. Cada cifra sale de
``data/gold/exp0N.json``; si un experimento cambia, se vuelve a
correr este script y el diff del informe muestra exactamente qué cambió.

Uso:  uv run python tools/exportar_resultados.py [--sin-figuras]
"""

from __future__ import annotations

import argparse
import json
import math
import statistics
from datetime import UTC, datetime

from comun import GOLD, REPO

INFORME = REPO / "docs" / "07-resultados-experimentos.md"
LAMS_TABLA = (0.5, 0.75, 1.0, 1.25, 1.5, 1.75, 2.0, 2.5, 3.0)
NOMBRES = {"sr": "estocástico (SR)", "nearest": "al más cercano", "magtrunc": "trunc. en magnitud"}


def _pot(n: int) -> str:
    e = round(math.log10(n))
    return f"10^{e}" if 10**e == n else f"{n:,}"


def _cien(x: float) -> str:
    return f"{x:.2e}" if x > 0 else "0"


def seccion_exp01(d: dict) -> list[str]:
    T, kmax = d["T"], d["KMAX"]
    sr = d["modes"]["sr"]
    cor = d["corollary_max_lsb_delta0.05"][-1]
    lineas = [
        "## exp01 — Teorema 1 en una capa selectiva",
        "",
        f"Configuración: T = {_pot(T)} pasos · entrada Q({d['FX']}) · estado Q({d['FS']}) · "
        f"k_t = LUT(|x_t|) ∈ [{d['KMIN']}, {kmax}] · escala √(2^k_max) = {d['scale_lsb']:.1f} LSB.",
        "",
        "| Redondeo | Sesgo [LSB] | RMS [LSB] | Máximo [LSB] |",
        "|---|---:|---:|---:|",
    ]
    for m in ("sr", "nearest", "magtrunc"):
        r = d["modes"][m]
        lineas.append(
            f"| {NOMBRES[m]} | {r['bias_lsb']:+.3f} | {r['rms_lsb']:.3f} | {r['max_lsb']:.1f} |"
        )
    lineas += [
        "",
        f"σ teórica del SR con k = k_max: típica {d['sigma_typical_kmax']:.2f} LSB, "
        f"peor caso {d['sigma_worst_kmax']:.2f} LSB (el RMS medido, {sr['rms_lsb']:.2f} LSB, "
        "es menor porque k_t < k_max en parte del tiempo).",
        "",
        "### Colas frente a la cota del Teorema 1 (solo SR)",
        "",
        "| λ | Cota 2·exp(−2λ²(1−2^(−k_max−1))) | Frecuencia medida "
        "| Pasos con \\|e_t\\| ≥ λ√(2^k_max) |",
        "|---:|---:|---:|---:|",
    ]
    violaciones = 0
    for lam, cota, f in zip(d["lams"], d["theorem1"], sr["freq"], strict=True):
        if f > cota:
            violaciones += 1
        if any(math.isclose(lam, x) for x in LAMS_TABLA):
            n = round(f * T)
            lineas.append(f"| {lam:.2f} | {_cien(min(cota, 1.0))} | {_cien(f)} | {n} |")
    lineas += [
        "",
        f"**Valores de λ en los que la frecuencia medida supera la cota: {violaciones} "
        f"de {len(d['lams'])}.**",
        "",
        f"Corolario (δ = 0.05, T = {_pot(T)}): máx |e_t| ≤ {cor:.1f} LSB. "
        f"Máximo medido con SR: {sr['max_lsb']:.1f} LSB. Con redondeo determinista el máximo "
        f"llega a {d['modes']['nearest']['max_lsb']:.1f} LSB (al más cercano) y "
        f"{d['modes']['magtrunc']['max_lsb']:.1f} LSB (truncamiento en magnitud).",
        "",
        "![Teorema 1](figuras/01-teorema1-colas.png)",
        "",
    ]
    return lineas


def seccion_exp02(d: dict) -> list[str]:
    lineas = [
        "## exp02 — Dos capas: el ruido de la capa 1 cambia la selección de la capa 2",
        "",
        f"Configuración: T = {_pot(d['T'])} pasos por valor de D; generadores independientes por "
        "capa. A = error de redondeo de la capa 2 con la selección propia; B = perturbación "
        "por selección distinta de la exacta. D = permanencia mínima de k_2 (histéresis temporal).",
        "",
        "| D | Desajuste de k₂ | Racha media | Racha máx. | A máx [LSB] | B máx [LSB] "
        "| B RMS [LSB] | Violaciones Lema 2 |",
        "|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for D in d["dwells"]:
        r = d["runs"][str(D)]
        lineas.append(
            f"| {D} | {r['mismatch_rate']:.2e} | {r['mean_mismatch_run']:.1f} "
            f"| {r['max_mismatch_run']:.0f} | {r['max_A_rounding']:.1f} | {r['max_B_model']:.1f} "
            f"| {r['rms_B_model']:.2f} | {r['lemma2_violations']:.0f} |"
        )
    r1, rN = d["runs"][str(d["dwells"][0])], d["runs"][str(d["dwells"][-1])]
    amax = [d["runs"][str(D)]["max_A_rounding"] for D in d["dwells"]]
    lineas += [
        "",
        f"**El máximo del término A queda entre {min(amax):.1f} y {max(amax):.1f} LSB para "
        f"todo D; el máximo de B pasa de {r1['max_B_model']:.0f} a "
        f"{rN['max_B_model']:.0f} LSB al aumentar D de {d['dwells'][0]} a {d['dwells'][-1]}.** "
        "La histéresis temporal alarga las rachas de desajuste y empeora B.",
        "",
        "![Dos capas](figuras/02-dos-capas-seleccion.png)",
        "",
    ]
    return lineas


def _med_rango(recs: list[dict], clave: str, fmt: str = ".1f") -> str:
    v = sorted(r[clave] for r in recs)
    med = statistics.median(v)
    return f"{med:{fmt}} [{v[0]:{fmt}}, {v[-1]:{fmt}}]"


def seccion_exp03(d: dict, d2: dict) -> list[str]:
    nombres = [c["name"] for c in d["configs"]]
    R = d["runs"]
    n_sem = len(d["seeds"])
    viol = sum(r["lemma2_violations"] for n in nombres for r in R[n])
    pasos = d["T"] * n_sem * len(nombres)
    a_max = max(r["max_A_rounding"] for n in nombres for r in R[n])
    lineas = [
        "## exp03 — Selección robusta: disparador de Schmitt y tramado común",
        "",
        f"Configuración: T = {_pot(d['T'])} pasos por configuración y semilla · {n_sem} semillas "
        f"(la primera es la de exp02) · intervalo de la tabla = {d['bin_lsb_qfx']} LSB de "
        f"Q({d['FX']}). `w` = margen de Schmitt y `A` = amplitud del tramado, en LSB de "
        f"Q({d['FX']}). Celdas: mediana [mínimo, máximo] sobre las semillas.",
        "",
        "| Regla | Desajuste de k₂ | Racha máx. | B máx [LSB] | B RMS [LSB] "
        "| Salto máx. de un paso [LSB] | Costo funcional RMS [LSB] |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for n in nombres:
        rs = R[n]
        lineas.append(
            f"| {n} | {_med_rango(rs, 'mismatch_rate', '.2e')} "
            f"| {_med_rango(rs, 'max_mismatch_run', '.0f')} "
            f"| {_med_rango(rs, 'max_B_model')} | {_med_rango(rs, 'rms_B_model', '.2f')} "
            f"| {_med_rango(rs, 'max_jump_term')} | {_med_rango(rs, 'rms_functional', '.1f')} |"
        )
    b0 = R[nombres[0]][0]
    e2 = d2["runs"]["1"]
    comunes = ("max_B_model", "max_mismatch_run", "max_A_rounding", "mismatch_rate")
    control = "coinciden" if all(b0[k] == e2[k] for k in comunes) else "**NO coinciden**"
    lineas += [
        "",
        f"Control: la regla base con la primera semilla da B máx = {b0['max_B_model']:.1f} LSB y "
        f"racha máxima = {b0['max_mismatch_run']:.0f}; {control} bit a bit con exp02 con D = 1 "
        f"({', '.join(comunes)}). "
        f"Máximo de A en todas las corridas: {a_max:.1f} LSB (corolario: "
        f"{d['corollary_max_lsb_delta0.05']:.1f} LSB). Violaciones del Lema 2: {viol:.0f} en "
        f"{pasos / 1e9:.0f} × 10^9 pasos.",
        "",
        "El salto de un paso es el máximo de |c′ − c̃|·|x̃ − h̃_(t−1)|, el término del Lema 2 que "
        "solo actúa en los pasos con desajuste. El costo funcional es la diferencia entre la "
        "capa 2 exacta con la regla probada y la capa 2 exacta con la regla base.",
        "",
        "![Selección robusta](figuras/03-seleccion-robusta.png)",
        "",
    ]
    return lineas


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--sin-figuras", action="store_true")
    args = ap.parse_args()
    d1 = json.loads((GOLD / "exp01.json").read_text())
    d2 = json.loads((GOLD / "exp02.json").read_text())
    ahora = datetime.now(UTC).strftime("%Y-%m-%d %H:%M UTC")
    lineas = [
        "# Resultados de los experimentos",
        "",
        f"<!-- Generado por analysis/tools/exportar_resultados.py el {ahora}. "
        "No editar a mano. -->",
        "",
        "Fuente: `data/gold/exp01.json`, `exp02.json` y `exp03.json`. Unidades: LSB del estado "
        "Q(F_s). Los enunciados de los resultados teóricos están en "
        "[05-resultados-teoricos.md](05-resultados-teoricos.md).",
        "",
        *seccion_exp01(d1),
        *seccion_exp02(d2),
    ]
    ruta3 = GOLD / "exp03.json"
    d3 = json.loads(ruta3.read_text()) if ruta3.exists() else None
    if d3 is not None:
        lineas += seccion_exp03(d3, d2)
    INFORME.write_text("\n".join(lineas), encoding="utf-8", newline="\n")
    print(f"escrito {INFORME.relative_to(REPO)}")
    if not args.sin_figuras:
        import exp01_teorema1
        import exp02_dos_capas

        exp01_teorema1.figure(d1)
        exp02_dos_capas.figure(d2)
        if d3 is not None:
            import exp03_seleccion_robusta

            exp03_seleccion_robusta.figure(d3)
        print("figuras regeneradas en docs/figuras/ y paper/nota-tecnica-01/figs/")


if __name__ == "__main__":
    main()
