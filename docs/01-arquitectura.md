# Arquitectura

**Versión del documento:** 1.0
**Aplica a:** v0.1.x

---

## 1. Propósito de este documento

Describe cómo se organiza el código y justifica cada decisión de diseño con la
alternativa descartada y el costo asumido.

## 2. Principio rector

> **Una afirmación sobre la recurrencia vale si la verifica el mismo código que correrá en
> el microcontrolador.**

De ahí se derivan tres reglas:

1. El núcleo existe en tres implementaciones que producen la misma salida **bit a bit**.
   La de C99 es la que irá al firmware; la de Numba es la que corre los experimentos de
   10^8 pasos; la de Python puro existe para que la equivalencia sea legible.
2. Las afirmaciones sobre el hardware se comprueban en el **código máquina** que genera
   el compilador, no en el fuente.
3. Toda cifra publicada sale de un JSON versionado en `data/gold/` escrito por un script,
   y todo informe se genera desde ese JSON.

## 3. Flujo

```
analysis/src/ssmfx/core.py  ──bit a bit──  reference.py  ──bit a bit──  firmware/lib/ssmfx/ssmfx.c
          │                                (tests/test_bitexact.py)            │
          ▼                                                                    ▼
analysis/tools/exp0N_*.py ──► data/gold/exp0N.json                   arm-none-eabi-gcc -O2
          │                         │                                          │
          ▼                         ▼                                          ▼
docs/figuras/*.png     tools/exportar_resultados.py          tools/verificar_desensamblado.py
paper/.../figs/*.pdf   ──► docs/07-resultados-experimentos.md   (sin mul/div en la recurrencia)
```

## 4. Decisiones de diseño

### 4.1 Transición en la malla `1 − 2^{−k}`

**Decisión.** `a_t = 1 − 2^{−k_t}` con `k_t` entero, de modo que `a_t h = h − (h >> k_t)`.

**Alternativa descartada.** `a_t` arbitrario en Q(F) multiplicado por el estado.

**Justificación.** Elimina el multiplicador de la recurrencia (relevante en FPGA, H3a) y
hace exacta la constante de tiempo `τ = 2^{k}`, lo que permite enunciar las zonas muertas
y las cotas en forma cerrada.

**Costo asumido.** La malla es gruesa: entre `k` y `k + 1` la constante de tiempo se
duplica. Una malla más fina (`1 − 2^{−i} − 2^{−j}`) queda para trabajo futuro.

### 4.2 Forma EMA con dos redondeos por paso

**Decisión.** `h_t = h_{t−1} − R_dec(h_{t−1}, k_t) + R_inp(x_t, k_t)`, con el decremento
redondeado primero y la entrada después.

**Alternativa descartada.** Calcular `a_t h + (1 − a_t) x` con un solo redondeo final.

**Justificación.** Es lo que hace el hardware sin multiplicador, y cada redondeo es un
incremento de martingala de rango ≤ 1 LSB, que es lo que usa la demostración del
Teorema 1.

**Costo asumido.** Dos números aleatorios por paso con redondeo estocástico.

### 4.3 Redondeo estocástico sobre la magnitud con xorshift32

**Decisión.** Generador xorshift32 (13, 17, 5) de Marsaglia; el umbral son los `k` bits más
significativos del generador.

**Alternativa descartada.** LFSR de 16 bits (versión inicial de la propuesta).

**Justificación.** Con el LFSR de 16 bits la correlación del generador redujo
artificialmente el RMS (0.0028 frente a 0.0030–0.0032 con xorshift32, que coincide con la
teoría típica de 0.0032). xorshift32 tiene periodo 2^32 − 1 y cuesta tres desplazamientos
y tres XOR.

**Costo asumido.** Un registro de 32 bits por canal (o compartido con independencia
verificada).

### 4.4 Selección por tabla

**Decisión.** `k_t = LUT[min(|x_t| >> (F_x − 5), 32)]`, tabla de 33 entradas construida offline con
`k = clip(round(−log2(1 − a)), k_min, k_max)` y `a = exp(−softplus(8|x| − 9))`.

**Alternativa descartada.** Evaluar softplus y exp en coma flotante en cada paso.

**Justificación.** Mantiene la equivalencia bit a bit entre Python, Numba y C, y es lo que
se puede ejecutar en un microcontrolador sin FPU de doble precisión.

**Costo asumido.** La selección es discontinua: cerca de una frontera de la tabla, el
ruido de una capa anterior cambia `k`. Es exactamente el término B del Lema 2.

### 4.5 C99 sin comportamiento definido por la implementación

**Decisión.** El piso de `v / 2^k` para `v` negativo se calcula explícitamente
(`ssmfx_floor_shift`) y la alineación de la entrada usa `x · 2^g` en 64 bits.

**Alternativa descartada.** `v >> k` y `x << g` con enteros con signo.

**Justificación.** En C99, el desplazamiento a la derecha de un negativo es definido por la
implementación y el desplazamiento a la izquierda de un negativo es indefinido. El núcleo
debe dar el mismo resultado con cualquier compilador conforme.

**Costo asumido.** La alineación compila a una multiplicación en `ssmfx_run_channel`
(fuera de la recurrencia). En el firmware se eliminará entregando la entrada ya en Q(F_s).

### 4.6 Saturación del estado

**Decisión.** El estado se satura a `[−8, 8)` en unidades reales.

**Justificación.** Evita el desbordamiento con signo (indefinido en C) en entradas fuera de
rango. Los experimentos usan entradas en `[−1, 1]`, donde la saturación no se activa y las
cotas teóricas (que suponen ausencia de saturación) aplican.

### 4.7 Resultados en `data/gold/` y figuras regenerables

**Decisión.** Cada experimento escribe un JSON con todo lo necesario para la figura y el
informe; `exportar_resultados.py` regenera ambos sin volver a simular.

**Justificación.** Separa el cómputo caro (minutos) de la presentación (segundos) y deja en
el historial de git qué cifra cambió y por qué. La integración continua comprueba que el
informe versionado coincide con el que generan los JSON.

## 5. Trazabilidad de versiones

La versión del paquete (`analysis/pyproject.toml`), `CITATION.cff`, `codemeta.json` y
`CHANGELOG.md` cambian juntas. Cada versión etiquetada (`vX.Y.Z`) se archiva en Zenodo.

## 6. Documentos relacionados

- [Convenciones numéricas](02-convenciones-numericas.md)
- [Protocolo experimental](03-protocolo-experimental.md)
- [Resultados teóricos](05-resultados-teoricos.md)
