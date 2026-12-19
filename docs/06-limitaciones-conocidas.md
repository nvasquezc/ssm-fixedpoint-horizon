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
6. **Una semilla por configuración.** Cada configuración corre con una semilla fija a
   10^8 pasos. La holgura frente a la cota es grande, pero no se reportan intervalos sobre
   semillas.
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
