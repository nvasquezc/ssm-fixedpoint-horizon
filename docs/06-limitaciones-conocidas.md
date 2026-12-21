# Limitaciones conocidas (v0.1.0)

Este documento declara explícitamente qué **no** puede afirmarse con el código y los
resultados actuales. Declarar límites con precisión es parte del método, no una concesión.

## Teoría

1. **El Teorema 1 cubre una capa.** Supone que `k_t` está determinado por la entrada. En
   una red de varias capas la selección depende del ruido de las capas anteriores y el
   teorema solo cubre el término de redondeo A (Proposición 2). No hay todavía una cota
   probabilística para el término de selección B, que es el que domina el máximo en exp02.
2. **La cota es de peor caso.** Usa el rango de cada redondeo, no su varianza. Con
   `k_max = 12` la escala de la cota es 64 LSB, mientras la desviación típica teórica es
   26 LSB y el RMS medido 12.4 LSB.
3. **Canales escalares.** No se ha tratado el estado vectorial ni las proyecciones de entrada
   y salida de un bloque Mamba completo.
4. **Sin saturación.** Las cotas suponen que el estado no satura. Los experimentos usan
   entradas en `[−1, 1)`, donde la saturación (`[−8, 8)`) no se activa; no se ha estudiado
   el comportamiento con entradas que la activen.

## Experimentos

5. **Una sola señal sintética.** Los resultados son para una señal tipo vibración con
   cambios de régimen y silencios. No se han usado todavía las bases reales de la propuesta
   (MIT-BIH, CWRU, Paderborn).
6. **exp01 y exp02 usan una sola semilla.** exp03 corre 5 semillas y mostró que la de exp02
   fue la mejor de cinco para la selección base: el máximo de B con D = 1 es 323 LSB con esa
   semilla, pero la mediana es 542 LSB. Las conclusiones cualitativas de exp02 se mantienen
   (con D = 256 el máximo de B es 9988 LSB, muy por encima del rango entre semillas), pero sus
   cifras de máximo deben leerse como una realización, no como un valor típico. En exp01 la
   holgura frente a la cota del Teorema 1 es grande en todos los niveles de λ.
7. **Selección artificial.** La tabla `k = LUT(|x|)` imita la forma de `softplus` de Mamba con
   parámetros fijos (`w = 8`, `b = −9`); no es la selección de un modelo entrenado.

## Hardware

8. **Sin medición en placa.** El núcleo C compila para Cortex-M4F y su recurrencia no
   contiene multiplicaciones ni divisiones, verificado en el desensamblado. No se han
   medido ciclos, energía ni memoria en un STM32 real.
9. **Una multiplicación fuera de la recurrencia.** `ssmfx_run_channel` alinea la entrada con
   `x · 2^{F_s − F_x}` para evitar el desplazamiento a la izquierda de un negativo (indefinido
   en C99); el compilador la emite como `mul`. En el firmware se eliminará entregando la
   entrada ya en Q(F_s).
10. **Dos números aleatorios por paso.** El costo de xorshift32 (tres desplazamientos y tres
    XOR por número) no se ha medido frente al ahorro de bits de estado.

## Revisión de la literatura

11. **La brecha no está confirmada.** La afirmación de que no existen garantías uniformes en
    el horizonte para recurrencias selectivas en punto fijo se apoya en una búsqueda
    exploratoria. Se confirma o se corrige con la ejecución del
    [protocolo PRISMA](04-revision-sistematica.md).
