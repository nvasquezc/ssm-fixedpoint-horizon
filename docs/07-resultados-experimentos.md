# Resultados de los experimentos

<!-- Generado por analysis/tools/exportar_resultados.py el 2026-12-19 19:45 UTC. No editar a mano. -->

Fuente: `data/gold/exp01.json`, `exp02.json` y `exp03.json`. Unidades: LSB del estado Q(F_s). Los enunciados de los resultados teóricos están en [05-resultados-teoricos.md](05-resultados-teoricos.md).

## exp01 — Teorema 1 en una capa selectiva

Configuración: T = 10^8 pasos · entrada Q(12) · estado Q(16) · k_t = LUT(|x_t|) ∈ [4, 12] · escala √(2^k_max) = 64.0 LSB.

| Redondeo | Sesgo [LSB] | RMS [LSB] | Máximo [LSB] |
|---|---:|---:|---:|
| estocástico (SR) | -0.062 | 12.363 | 107.2 |
| al más cercano | +50.207 | 395.892 | 2048.0 |
| trunc. en magnitud | -16.660 | 600.189 | 2413.4 |

σ teórica del SR con k = k_max: típica 26.13 LSB, peor caso 32.00 LSB (el RMS medido, 12.36 LSB, es menor porque k_t < k_max en parte del tiempo).

### Colas frente a la cota del Teorema 1 (solo SR)

| λ | Cota 2·exp(−2λ²(1−2^(−k_max−1))) | Frecuencia medida | Pasos con \|e_t\| ≥ λ√(2^k_max) |
|---:|---:|---:|---:|
| 0.50 | 1.00e+00 | 3.03e-02 | 3032250 |
| 0.75 | 6.49e-01 | 5.06e-03 | 506136 |
| 1.00 | 2.71e-01 | 6.59e-04 | 65881 |
| 1.25 | 8.79e-02 | 7.28e-05 | 7278 |
| 1.50 | 2.22e-02 | 3.10e-06 | 310 |
| 1.75 | 4.38e-03 | 0 | 0 |
| 2.00 | 6.72e-04 | 0 | 0 |
| 2.50 | 7.46e-06 | 0 | 0 |
| 3.00 | 3.05e-08 | 0 | 0 |

**Valores de λ en los que la frecuencia medida supera la cota: 0 de 24.**

Corolario (δ = 0.05, T = 10^8): máx |e_t| ≤ 212.8 LSB. Máximo medido con SR: 107.2 LSB. Con redondeo determinista el máximo llega a 2048.0 LSB (al más cercano) y 2413.4 LSB (truncamiento en magnitud).

![Teorema 1](figuras/01-teorema1-colas.png)

## exp02 — Dos capas: el ruido de la capa 1 cambia la selección de la capa 2

Configuración: T = 10^8 pasos por valor de D; generadores independientes por capa. A = error de redondeo de la capa 2 con la selección propia; B = perturbación por selección distinta de la exacta. D = permanencia mínima de k_2 (histéresis temporal).

| D | Desajuste de k₂ | Racha media | Racha máx. | A máx [LSB] | B máx [LSB] | B RMS [LSB] | Violaciones Lema 2 |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 1.45e-03 | 1.8 | 244 | 119.7 | 323.3 | 11.31 | 0 |
| 4 | 1.45e-03 | 2.1 | 244 | 119.7 | 1055.2 | 11.44 | 0 |
| 16 | 1.46e-03 | 7.3 | 271 | 120.1 | 1278.0 | 14.30 | 0 |
| 64 | 1.45e-03 | 9.9 | 843 | 118.9 | 2598.7 | 15.46 | 0 |
| 256 | 1.55e-03 | 10.8 | 3268 | 120.5 | 9987.7 | 31.12 | 0 |

**El máximo del término A queda entre 118.9 y 120.5 LSB para todo D; el máximo de B pasa de 323 a 9988 LSB al aumentar D de 1 a 256.** La histéresis temporal alarga las rachas de desajuste y empeora B.

![Dos capas](figuras/02-dos-capas-seleccion.png)

## exp03 — Selección robusta: disparador de Schmitt y tramado común

Configuración: T = 10^8 pasos por configuración y semilla · 5 semillas (la primera es la de exp02) · intervalo de la tabla = 128 LSB de Q(12). `w` = margen de Schmitt y `A` = amplitud del tramado, en LSB de Q(12). Celdas: mediana [mínimo, máximo] sobre las semillas.

| Regla | Desajuste de k₂ | Racha máx. | B máx [LSB] | B RMS [LSB] | Salto máx. de un paso [LSB] | Costo funcional RMS [LSB] |
|---|---:|---:|---:|---:|---:|---:|
| base | 1.45e-03 [1.44e-03, 1.48e-03] | 224 [148, 246] | 541.8 [323.3, 583.4] | 11.32 [11.12, 11.71] | 378.2 [322.6, 584.2] | 0.0 [0.0, 0.0] |
| schmitt-4 | 1.46e-03 [1.41e-03, 1.48e-03] | 533 [335, 825] | 938.1 [855.8, 2180.7] | 12.93 [12.67, 13.42] | 521.0 [443.2, 770.4] | 18.1 [18.1, 18.6] |
| schmitt-16 | 1.46e-03 [1.44e-03, 1.51e-03] | 2026 [1732, 2134] | 2064.3 [1229.2, 3482.1] | 16.22 [15.94, 16.77] | 304.5 [250.6, 413.1] | 77.9 [75.9, 79.5] |
| schmitt-64 | 1.45e-03 [1.32e-03, 1.48e-03] | 2752 [919, 4022] | 2820.5 [2278.0, 3737.8] | 16.57 [15.70, 17.91] | 439.4 [237.7, 511.2] | 324.6 [322.2, 326.0] |
| tramado-16 | 1.46e-03 [1.44e-03, 1.47e-03] | 4 [4, 5] | 538.4 [380.5, 629.1] | 10.76 [10.66, 11.01] | 465.5 [394.6, 560.9] | 15.8 [15.5, 16.4] |
| tramado-64 | 1.46e-03 [1.45e-03, 1.48e-03] | 3 [3, 4] | 592.8 [428.6, 614.5] | 10.31 [10.24, 10.54] | 432.8 [379.1, 603.5] | 58.1 [57.7, 59.7] |

Control: la regla base con la primera semilla da B máx = 323.3 LSB y racha máxima = 244; coinciden bit a bit con exp02 con D = 1 (max_B_model, max_mismatch_run, max_A_rounding, mismatch_rate). Máximo de A en todas las corridas: 121.8 LSB (corolario: 212.8 LSB). Violaciones del Lema 2: 0 en 3 × 10^9 pasos.

El salto de un paso es el máximo de |c′ − c̃|·|x̃ − h̃_(t−1)|, el término del Lema 2 que solo actúa en los pasos con desajuste. El costo funcional es la diferencia entre la capa 2 exacta con la regla probada y la capa 2 exacta con la regla base.

![Selección robusta](figuras/03-seleccion-robusta.png)
