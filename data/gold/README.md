# data/gold

Resultados versionados de los experimentos. Licencia CC BY 4.0 (ver `LICENSE-docs.md`).

Los escriben los scripts de `analysis/tools/` y los lee `tools/exportar_resultados.py`.
No se editan a mano. Dos ejecuciones del mismo script producen el mismo archivo salvo los
campos `seconds`.

## exp01.json — Teorema 1 en una capa

| Campo | Contenido |
|---|---|
| `T`, `FX`, `FS`, `KMIN`, `KMAX` | configuración |
| `lut` | tabla de selección (33 entradas) |
| `lams`, `scale_lsb` | rejilla de λ y escala `√(2^k_max)` en LSB |
| `theorem1` | cota del Teorema 1 en cada λ |
| `checkpoints`, `corollary_max_lsb_delta0.05` | horizontes y cota del corolario en cada uno |
| `sigma_typical_kmax`, `sigma_worst_kmax` | σ teórica del redondeo estocástico con `k_max` |
| `modes.<modo>.freq` | frecuencia de `|e_t| ≥ λ√(2^k_max)` en cada λ |
| `modes.<modo>.bias_lsb`, `rms_lsb`, `max_lsb` | sesgo, RMS y máximo del error |
| `modes.<modo>.runmax_lsb` | máximo acumulado en cada `checkpoint` |
| `modes.<modo>.khist` | histograma de `k_t` |

Modos: `sr` (estocástico), `nearest` (al más cercano), `magtrunc` (truncamiento en magnitud).

## exp02.json — Dos capas

| Campo | Contenido |
|---|---|
| `T`, `dwells`, `lams`, `scale_lsb` | configuración |
| `runs.<D>.mismatch_rate` | fracción de pasos con `k₂ ≠ k̃₂` |
| `runs.<D>.switch_rate_exact` | cambios de `k̃₂` por paso en la red exacta |
| `runs.<D>.rms_A_rounding`, `max_A_rounding` | término de redondeo A |
| `runs.<D>.rms_B_model`, `max_B_model` | término de selección B |
| `runs.<D>.rms_coupled`, `max_coupled` | error total de la capa 2 (A + B) |
| `runs.<D>.rms_oracle`, `max_oracle` | capa 2 cuantizada con la selección exacta |
| `runs.<D>.mean_mismatch_run`, `max_mismatch_run` | longitud de las rachas de desajuste |
| `runs.<D>.lemma2_violations` | pasos con `|B_t| > β_t` (debe ser 0) |
| `runs.<D>.freq_*` | frecuencias de cola en cada λ |

## exp03.json — Selección robusta

| Campo | Contenido |
|---|---|
| `T`, `FX`, `FS`, `KMAX`, `bin_lsb_qfx` | configuración (`bin_lsb_qfx` = ancho de un intervalo de la tabla) |
| `configs` | reglas: `name`, margen de Schmitt `w`, amplitud de tramado `A` |
| `seeds` | juegos de semillas (señal, capa 1, capa 2, tramado); el primero es el de exp02 |
| `runs.<regla>[i]` | resultado con la semilla `i`: las métricas de exp02 más las de abajo |
| `…max_jump_term` | máximo del salto de un paso `|c′ − c̃|·|x̃ − h̃|` |
| `…k_exact_at_max_B` | `k₂` exacta en el paso donde B alcanza su máximo |
| `…mismatch_k_hist` | histograma de `k₂` exacta en los pasos con desajuste |
| `…rms_functional`, `max_functional` | costo funcional frente a la regla base |
| `…rms_total`, `max_total` | error total de la capa 2 (A + B) |

Unidades: LSB del estado Q(F_s).
