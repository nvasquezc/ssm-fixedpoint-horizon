# Protocolo experimental

**Versión del documento:** 1.0
**Aplica a:** exp01 y exp02 (v0.1.x)

---

## 1. Reglas comunes

1. **Referencia exacta con la misma selección.** El error se mide contra la misma
   recurrencia en `float64` y sin redondeo. En exp01 la referencia usa la misma secuencia
   `k_t` que la versión en punto fijo, de modo que el error medido es solo de redondeo.
2. **Señal generada en línea.** Las 10^8 muestras no se guardan: se generan paso a paso
   con un generador con semilla fija (`comun.signal_step`).
3. **Estadísticos acumulados.** Se guardan sesgo, RMS, máximo, máximo acumulado en 40
   puntos logarítmicos de `t` y frecuencias de cola en una rejilla de λ. No se guardan
   trayectorias.
4. **Semillas fijas.** Correr dos veces el mismo script produce el mismo JSON salvo los
   tiempos de ejecución. Verificado en Linux y en Windows.

## 2. Señal de prueba

Señal tipo vibración: componente de unos 30 Hz con amplitud que cambia cada 20 000
muestras, deriva lenta y ruido, en `[−1, 1)`. El 10 % de los regímenes son **silencios
totales**, que es donde aparecen las zonas muertas de los redondeos deterministas.

## 3. exp01 — Teorema 1 en una capa

| Parámetro | Valor |
|---|---|
| Pasos | 10^8 |
| Formatos | entrada Q(12), estado Q(16) |
| Selección | `k_t = LUT(|x_t|) ∈ [4, 12]` |
| Modos | estocástico, al más cercano, truncamiento en magnitud |
| Rejilla de λ | 0.25 a 6.00 en pasos de 0.25 (24 niveles) |

**Qué lo falsaría:** que en algún nivel de λ la frecuencia empírica de
`|e_t| ≥ λ√(2^k_max)` supere `2 exp(−2λ²(1 − 2^{−k_max−1}))`, o que el máximo sobre el
horizonte supere el corolario con δ = 0.05.

## 4. exp02 — Dos capas

| Parámetro | Valor |
|---|---|
| Pasos | 10^8 por cada valor de `D` |
| Capa 1 | entrada de la señal de prueba, redondeo estocástico |
| Capa 2 | entrada = estado de la capa 1 recuantizado a Q(12) al más cercano; redondeo estocástico |
| Permanencia `D` | 1, 4, 16, 64, 256 (en la red cuantizada y en la exacta) |
| Generadores | independientes por capa |

Se miden por separado:

- **A** = error de la capa 2 cuantizada frente a la misma capa en aritmética exacta con la
  entrada y la selección de la red cuantizada (término de redondeo).
- **B** = esa capa exacta frente a la capa 2 de la red exacta (término de selección).
- Tasa de desajuste `k₂ ≠ k̃₂`, longitudes de racha de desajuste y comprobación en cada
  paso de `|B_t| ≤ β_t` (Lema 2).

**Qué lo falsaría:** una sola violación de `|B_t| ≤ β_t`, o que A exceda la cota del
Teorema 1 (la Proposición 2 dice que no debe).

## 5. exp03 — Selección robusta

| Parámetro | Valor |
|---|---|
| Red | la de exp02, sin histéresis temporal |
| Reglas de selección de la capa 2 | base; Schmitt con `w` = 4, 16, 64; tramado común con `A` = 16, 64 (LSB de Q(12); un intervalo de la tabla mide 128) |
| Semillas | 5 juegos (señal, redondeo de cada capa, tramado); el primero es el de exp02 |
| Pasos | 10^8 por regla y semilla (3 × 10^9 en total) |

La regla se aplica igual en la red cuantizada y en la exacta. El tramado usa el **mismo**
`u_t` en las dos (números aleatorios comunes), con un generador propio que no altera los del
redondeo. Además de las métricas de exp02 se mide:

- **Salto de un paso:** máximo de `|c′ − c̃|·|x̃ − h̃_{t−1}|`, el término del Lema 2 que solo
  actúa cuando hay desajuste.
- **Costo funcional:** diferencia entre la capa 2 exacta con la regla probada y con la regla
  base. Una regla que reduce B cambiando más la función del modelo no es una mejora gratuita.

**Qué lo falsaría:**

- **Control:** que la regla base con la primera semilla no reproduzca exp02 con D = 1.
- **Schmitt** (se predice que empeora): que la racha máxima y el máximo de B no crezcan con `w`.
- **Tramado** (se predice que mejora): que el máximo de B no baje frente a la regla base.
- **Lema 2:** una sola violación.

## 6. Reproducir

```powershell
cd analysis
uv run python tools/exp01_teorema1.py
uv run python tools/exp02_dos_capas.py
uv run python tools/exp03_seleccion_robusta.py
uv run python tools/exportar_resultados.py
```

La primera ejecución compila las funciones de Numba y tarda más; las siguientes usan la
caché.
