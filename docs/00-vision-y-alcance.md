# Visión y alcance

**Versión del documento:** 1.0
**Aplica a:** v0.1.x

---

## 1. El problema

Los modelos de espacio de estados selectivos (Mamba, Mamba-2) procesan una secuencia con
un estado de tamaño fijo, lo que los hace atractivos para inferencia continua en
microcontroladores y FPGA: un sensor que nunca deja de medir. En ese régimen el horizonte
no está acotado, y la recurrencia corre en aritmética de punto fijo.

Una recurrencia en punto fijo puede fallar de dos formas que una evaluación de pocos miles
de pasos no detecta:

1. **Zonas muertas.** Con redondeo determinista, el estado queda atrapado en un valor no
   nulo cuando la entrada se anula: con redondeo al más cercano y `a = 1 − 2^{−k}`, en
   cualquier valor de `[−2^{k−1}, 2^{k−1} − 1]` LSB. En el régimen de memoria larga
   (`k` grande) la zona muerta es grande.
2. **Acumulación del error.** El error de redondeo de cada paso se propaga con la
   memoria de la recurrencia. Las cotas deterministas crecen con `2^k`; la pregunta es si
   existe una cota que no crezca con el horizonte.

La literatura sobre cuantización de SSM (Quamba, Quamba2, Q-S5, QS4D, FastMamba,
LightMamba, eMamba y otros; ver la [revisión sistemática](04-revision-sistematica.md))
evalúa exactitud en tareas de longitud finita. No se encontraron, a la fecha de la
propuesta, garantías de error de estado uniformes en el horizonte para la recurrencia
**selectiva**, en la que la transición depende de la entrada. Esta afirmación se
confirma o se corrige con la ejecución del protocolo PRISMA.

## 2. Pregunta de investigación

> ¿Bajo qué condiciones de parametrización de la transición, modo de redondeo y longitud
> de palabra un modelo de espacio de estados selectivo ejecutado en punto fijo mantiene el
> error acotado y no presenta zonas muertas para todo horizonte, y qué precisión, memoria
> y energía cuesta cumplirlas en hardware embebido?

Este repositorio cubre el objetivo específico **OE1 (teoría)** y prepara **OE3
(hardware)**: el núcleo C99 es la base del firmware.

## 3. Qué existe hoy

### Núcleo

- Recurrencia `h_t = a_t h_{t−1} + (1 − a_t) x_t` con `a_t = 1 − 2^{−k_t}`: solo
  desplazamientos, sumas y restas.
- Tres implementaciones bit-exactas (Numba, Python puro, C99) y cuatro modos de redondeo.
- Selección `k_t = LUT(|x_t|)` que imita `Δ_t = softplus(·)` de Mamba sin exponenciales.

### Teoría

- Zonas muertas exactas de los redondeos deterministas.
- **Lema 1:** con truncamiento en magnitud el estado llega a cero en un número finito y
  acotado de pasos, para cualquier secuencia `k_t`.
- **Teorema 1:** con redondeo estocástico, la cola del error de una capa selectiva está
  acotada por `2 exp(−2λ²(1 − 2^{−k_max−1}))` en unidades de `√(2^k_max)` LSB, para todo
  `t` y toda secuencia `k_t` determinada por la entrada.
- **Proposición 2 y Lema 2:** descomposición del error de una red de dos capas en un
  término de redondeo (cubierto por el Teorema 1) y uno de selección (acotado por una
  medida descontada de desajustes).

Enunciados en [resultados teóricos](05-resultados-teoricos.md).

### Hallazgos

1. **El Teorema 1 se cumple con holgura a 10^8 pasos.** Ningún nivel de λ excede la cota;
   el máximo del error con redondeo estocástico (107 LSB) es la mitad del que permite el
   corolario (213 LSB), y unas 19 veces menor que el máximo con redondeo al más cercano
   (2048 LSB).
2. **En varias capas, el problema no es el redondeo sino la selección.** El ruido de la
   capa 1 cambia la selección de la capa 2 en el 0.15 % de los pasos, y esos desajustes
   dominan el máximo del error.
3. **La histéresis temporal empeora el problema** (resultado negativo): alarga las rachas
   de desajuste y multiplica por más de 30 el máximo del término de selección.
4. **La histéresis de valor también empeora, y el tramado no resuelve el peor caso**
   (exp03, 5 semillas). El tramado común acorta las rachas de desajuste de 224 a 3–4 pasos,
   pero el máximo del término de selección no baja: lo fija un solo paso de desajuste, cuyo
   tamaño depende de la separación entre niveles de la malla.

Cifras en [resultados de los experimentos](07-resultados-experimentos.md).

## 4. Alcance declarado

### Dentro

- Canales escalares con transición en la malla `1 − 2^{−k}`.
- Redondeo determinista y estocástico, con análisis de peor caso y de caso típico.
- Redes de dos capas con selección por tabla.
- Compilación y verificación del núcleo para Cortex-M4F.

### Fuera (por ahora)

- Estado vectorial, proyecciones aprendidas y redes de `L` capas (Año 2).
- Entrenamiento consciente de cuantización (OE2).
- Medición de ciclos y energía en placa (OE3).
- Mallas más finas que `1 − 2^{−k}` (por ejemplo `1 − 2^{−i} − 2^{−j}`).

## 5. Trayectoria prevista

| Etapa | Contenido | Producto |
|---|---|---|
| v0.1 | Núcleo, Teorema 1, dos capas | Nota técnica 01 |
| v0.2 | exp03 (hecho): Schmitt y tramado; exp04: malla más fina; cota de tipo Freedman | Artículo 1 (borrador) |
| v0.3 | Estado vectorial, `L` capas, puerto a STM32 con medición de ciclos | Artículo 1 (envío) |

## Documentos relacionados

- [Arquitectura](01-arquitectura.md)
- [Convenciones numéricas](02-convenciones-numericas.md)
- [Limitaciones conocidas](06-limitaciones-conocidas.md)
