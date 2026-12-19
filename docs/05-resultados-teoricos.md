# Resultados teóricos

**Versión del documento:** 1.0
**Aplica a:** v0.1.x

---

Enunciados en LSB del estado. Las demostraciones completas están en la
[nota técnica 01](../paper/nota-tecnica-01/nota01.tex) y en la propuesta doctoral. Cada
resultado indica dónde se implementa y qué lo verifica.

## Notación

`c_t = 2^{−k_t}`, `a_t = 1 − c_t`, `k_max = máx_t k_t`, `ā = 1 − 2^{−k_max}`. Error
`e_t = h_t − h̃_t` entre el estado en punto fijo y la referencia exacta con la misma
selección.

## 1. Zonas muertas (redondeo determinista)

Con entrada cero y `k` constante, los puntos fijos son `−2^{k−1} ≤ h ≤ 2^{k−1} − 1` con
redondeo al más cercano, y `0 ≤ h ≤ 2^k − 1` con piso.

- **Implementación:** `theory.deadband_nearest`, `theory.deadband_floor_pos`.
- **Verificación:** `test_deadband_nearest_exact`, `test_deadband_floor_exact`
  (exhaustivas para `k = 1…10`). En exp01, el máximo con redondeo al más cercano
  (2048 LSB) coincide con `2^{k_max−1}`.

## 2. Lema 1 (truncamiento en magnitud)

Para cualquier secuencia `k_t ≤ k_max` y entrada cero, el estado llega a cero en a lo
sumo `T₀ ≤ 2^{k_max} (1 + ln⁺(|h₀| 2^{−k_max})) + 1` pasos.

- **Implementación:** `theory.lemma1_t0_bound`.
- **Verificación:** `test_lemma1_bound_all_h0_constant_kmax` (exhaustiva en `h₀`),
  `test_lemma1_random_selective_sequences`, `test_magtrunc_only_fixed_point_is_zero`.

## 3. Teorema 1 (una capa selectiva, redondeo estocástico)

Si `k_t` está determinado por la entrada, `1 ≤ k_t ≤ k_max` y `e₀ = 0`, entonces para todo
`t ≥ 1` y todo `ε > 0`:

```
P(|e_t| ≥ ε) ≤ 2 exp(−ε² / Σ_j w_{t,j}²) ≤ 2 exp(−ε² (1 − ā²)),   w_{t,j} = Π_{m=j+1..t} a_m
```

Con `ε = λ√(2^k_max)`: `P(|e_t| ≥ λ√(2^k_max)) ≤ 2 exp(−2λ² (1 − 2^{−k_max−1}))`.

**Idea de la demostración.** Los `2t` redondeos son incrementos de martingala con rango
condicional ≤ `w_{t,j}`; se aplica Azuma–Hoeffding. Los pesos no dependen del ruido porque
`k_t` está fijo.

- **Implementación:** `theory.theorem1_tail`.
- **Verificación:** exp01, 0 de 24 niveles de λ por encima de la cota a 10^8 pasos.

**Corolario (máximo sobre el horizonte).** Con probabilidad ≥ `1 − δ`:
`máx_{t≤T} |e_t| ≤ √(2^k_max ln(2T/δ) / (2(1 − 2^{−k_max−1})))`.
Crece como `√(ln T)`, no como `T`.

- **Implementación:** `theory.theorem1_max_bound`.
- **Verificación:** exp01, máximo medido 107.2 LSB frente a 212.8 LSB (δ = 0.05, T = 10^8).

**Observación (caso típico).** La cota usa el rango de cada redondeo. Con la varianza
típica (`σ_r² = 1/3`) la escala es `√(2^k_max / 6)`; una cota de tipo Freedman debería
alcanzarla. Pendiente.

## 4. Proposición 2 (descomposición en dos capas)

Con generadores independientes por capa, el error de la capa 2 es `A_t + B_t`, donde
`A_t` (redondeo) cumple el Teorema 1 condicionado a la trayectoria de la capa 1, y `B_t`
(selección) es la diferencia entre la capa 2 exacta con la entrada y la selección
cuantizadas y la capa 2 de la red exacta.

- **Verificación:** exp02, máximo de A entre 118.9 y 120.5 LSB para todo `D`, dentro del
  corolario.

## 5. Lema 2 (perturbación de la selección)

Con `c'_t = 2^{−k₂,t}`, `c̃_t = 2^{−k̃₂,t}` y `δx_t = x₂,t − x̃₂,t`:

```
|B_t| ≤ β_t,   β_t = (1 − c'_t) β_{t−1} + c'_t |δx_t| + |c'_t − c̃_t| · |x̃₂,t − h̃₂,t−1|,   β₀ = 0
```

El último término solo actúa en los pasos con desajuste; una racha de `L` pasos de
desajuste entre niveles adyacentes `k` y `k + 1` aporta hasta `L · 2^{−k−1}`. Las rachas
largas, no la tasa de desajuste, producen los errores grandes.

- **Verificación:** exp02, 0 violaciones en 5 × 10^8 pasos.

## 6. Problema abierto

Acotar `B` con probabilidad alta requiere una selección cuantizada robusta al ruido de la
capa anterior. exp03 descartó dos candidatos y precisó qué controla el peor caso:

- **La histéresis empeora `B`**, tanto la temporal (permanencia `D`, exp02) como la de valor
  (disparador de Schmitt, exp03), porque alarga las rachas de desajuste.
- **El tramado común acorta las rachas, pero no baja el máximo de `B`.** Con rachas cortas, el
  máximo de `B` queda entre 0.96 y 1.62 veces el mayor salto de un solo paso,
  `|c′_t − c̃_t|·|x̃_t − h̃_{t−1}|`, que es el último término de la recursión del Lema 2.

Consecuencia: la duración de las rachas explica el peor caso solo cuando son largas. Con
rachas cortas, una cota de `B` tiene que controlar el **tamaño de cada salto**: reducir
`|c′ − c̃|` con una malla más fina de la transición (por ejemplo `1 − 2^{−i} − 2^{−j}`) o
evitar los desajustes cuando `|x̃ − h̃|` es grande. Es el siguiente experimento.
