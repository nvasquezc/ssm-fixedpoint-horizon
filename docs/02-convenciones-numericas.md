# Convenciones numéricas

**Versión del documento:** 1.0
**Aplica a:** núcleo v0.1.x (las tres implementaciones)

---

Este documento es el contrato que cumplen `analysis/src/ssmfx/core.py`,
`analysis/src/ssmfx/reference.py` y `firmware/lib/ssmfx/ssmfx.c`. Cualquier cambio aquí
obliga a cambiar las tres y a pasar `tests/test_bitexact.py`.

## 1. Formatos

| Magnitud | Formato | Tipo en C | Comentario |
|---|---|---|---|
| Entrada `x` | Q(F_x), F_x = 12 en los experimentos | `int32_t` | rango real usado: `[−1, 1)` |
| Estado `h` | Q(F_s), F_s = 16 en los experimentos | `int32_t` | `F_s ≥ F_x`, `F_s ≤ 27` |
| Intermedios | — | `int64_t` | sin desbordamiento posible |
| Selección `k` | entero | `int` | `1 ≤ k ≤ 30`; en los experimentos `4 ≤ k ≤ 12` |

La entrada se alinea al formato del estado con `xs = x · 2^{F_s − F_x}`.

**Unidad de error:** LSB del estado, es decir, `2^{−F_s}` en unidades reales.

## 2. Paso de la recurrencia

```
h_t = sat( h_{t−1} − R_dec(h_{t−1}, k_t) + R_inp(xs_t, k_t) )
```

equivale a `h_t = a_t h_{t−1} + (1 − a_t) xs_t` con `a_t = 1 − 2^{−k_t}`, más el error de
redondeo. `sat` limita a `[−8·2^{F_s}, 8·2^{F_s} − 1]`.

## 3. Modos de redondeo

| Modo | Código | `R_dec(h, k)` | `R_inp(v, k)` | Puntos fijos con entrada cero |
|---|---|---|---|---|
| Piso | `FLOOR = 0` | `⌊h / 2^k⌋` | `⌊v / 2^k⌋` | `0 ≤ h ≤ 2^k − 1` (los negativos van a 0) |
| Al más cercano | `NEAREST = 1` | `⌊(h + 2^{k−1}) / 2^k⌋` | igual | `−2^{k−1} ≤ h ≤ 2^{k−1} − 1` |
| Truncamiento en magnitud | `MAGTRUNC = 2` | `sgn(h) ⌈|h| / 2^k⌉` | como `NEAREST` | solo `h = 0` |
| Estocástico | `SR = 3` | ver §4 | ver §4 | solo `h = 0` (casi seguramente) |

Los empates del redondeo al más cercano van hacia +∞, lo que hace la zona muerta
asimétrica. El truncamiento en magnitud redondea `a·h` hacia cero y por eso no tiene
puntos fijos distintos de cero (Lema 1).

## 4. Redondeo estocástico

Sobre la magnitud `m = |v|`: `q = m >> k`, resto `r = m mod 2^k`. Se avanza el generador y se
suma 1 a `q` si los `k` bits más significativos del generador son menores que `r`. Se
restituye el signo. Así `E[R(v)] = v / 2^k` exactamente.

**Generador:** xorshift32 de Marsaglia con desplazamientos (13, 17, 5), periodo `2^32 − 1`,
semilla no nula. Un número por redondeo: **primero el decremento, después la entrada**.

**Varianza por paso** (dos redondeos): a lo sumo `1/2` LSB² en el peor caso (partes
fraccionarias en 1/2) y `1/3` LSB² en el caso típico (partes fraccionarias uniformes).
Con `a = 1 − 2^{−k}`, la desviación estacionaria es `σ = √(σ_r² / (1 − a²))`: con `k = 12`,
32.0 LSB de peor caso y 26.1 LSB típica.

## 5. Selección por tabla

`idx = min(|x_q| >> (F_x − 5), 32)` y `k = LUT[idx]`, con la tabla de 33 entradas que
construye `analysis/tools/comun.py::build_lut`. La referencia exacta usa la misma tabla
con el índice calculado sobre la entrada real (`lut_index_real`).

**Histéresis de permanencia `D`:** `k` solo cambia al candidato después de que el
candidato se ha mantenido distinto del valor actual durante `D` pasos consecutivos (`dwell_update`).

## 6. Lo que las cotas suponen

- Sin saturación (las entradas de los experimentos están en `[−1, 1)`).
- `k_t` determinado por la entrada, no por el estado ni por el ruido (una capa).
- Generadores independientes por capa (Proposición 2).
