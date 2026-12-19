# Resultados de los experimentos

<!-- Generado por analysis/tools/exportar_resultados.py el 2026-12-19 17:24 UTC. No editar a mano. -->

Fuente: `data/gold/exp01.json` y `data/gold/exp02.json`. Unidades: LSB del estado Q(F_s). Los enunciados de los resultados teóricos están en [05-resultados-teoricos.md](05-resultados-teoricos.md).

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
