# Changelog

Formato basado en [Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/).
Versionado según [SemVer](https://semver.org/lang/es/).

## [No publicado]

### Agregado
- `ssmfx.core.sel_index`: índice de la tabla de selección con disparador de Schmitt (margen
  `w`) y con tramado (`u`). Con `w = 0` y `u = 0` coincide con `lut_index` y
  `lut_index_real` (11 pruebas nuevas en `tests/test_seleccion.py`).
- `exp03_seleccion_robusta.py`: compara la selección base, el disparador de Schmitt
  (`w` = 4, 16, 64) y el tramado común (`A` = 16, 64) en la red de dos capas, con 5 semillas
  de 10^8 pasos por configuración. Mide además el salto de un paso del Lema 2 y el costo
  funcional de cada regla. Figura `03-seleccion-robusta.png` y sección en el informe.

### Hallazgos
- El control reproduce bit a bit exp02 con D = 1.
- El disparador de Schmitt empeora todo: la racha máxima pasa de 224 a 533–2752 pasos y el
  máximo de B de 542 a 938–2820 LSB (medianas), con un costo funcional de 18 a 325 LSB RMS.
  Se confirma la predicción.
- El tramado común acorta las rachas (racha máxima de 224 a 3–4 pasos) y baja el RMS de B
  un 5–9 %, pero **no baja el máximo de B** (mediana 542 en la base frente a 538 y 593 LSB, con
  rangos que se superponen). Se refuta la predicción de que lo mejoraría. Su costo funcional
  (16 y 58 LSB RMS) es mayor que lo que ahorra en el RMS de B.
- Con rachas cortas, el máximo de B queda entre 0.96 y 1.62 veces el mayor salto de un paso
  `|c′ − c̃|·|x̃ − h̃|`: el peor caso lo fija un solo desajuste, no la duración de las rachas.
  Para bajarlo hay que reducir `|c′ − c̃|` (malla más fina) o evitar desajustes cuando
  `|x̃ − h̃|` es grande.
- La semilla de exp02 resultó ser la mejor de cinco para la selección base: el máximo de B
  con D = 1 es 323 LSB con esa semilla, pero la mediana sobre 5 semillas es 542 LSB.

### Eliminado
- `ssmfx.core.run_channel_exact`: no la usaba ningún script ni la cubría ninguna prueba. Los
  experimentos calculan la referencia exacta dentro de su propio bucle.
- `exp02_dos_capas.replot`: reemplazada por `tools/exportar_resultados.py`.
- `jupyterlab` del grupo `dev` y la extensión de Jupyter recomendada: el repositorio no tiene
  cuadernos. El entorno pasa de 109 a 21 paquetes resueltos.
- `analysis/README.md`, que solo remitía al README raíz.
- Reglas de `.gitignore` y `.gitattributes` para `data/bronze/`, `data/silver/` y `*.bin`,
  carpetas y archivos que este proyecto no produce.

## [0.1.0] - 2026-12-19

### Agregado
- Núcleo bit-exacto de la recurrencia selectiva `h_t = h_{t-1} − R_dec(h_{t-1}, k_t) +
  R_inp(x_t, k_t)` con `a_t = 1 − 2^{−k_t}`, en tres implementaciones que producen la
  misma salida bit a bit: Numba (`ssmfx.core`), Python puro (`ssmfx.reference`) y C99
  (`firmware/lib/ssmfx`).
- Cuatro modos de redondeo: piso, al más cercano (empate hacia +∞), truncamiento en
  magnitud y estocástico sobre la magnitud con xorshift32 (Marsaglia, periodo 2^32 − 1).
- Selección `k = LUT(|x|)` con índice de 5 bits, que reemplaza softplus/exp y mantiene la
  igualdad bit a bit entre implementaciones; histéresis de permanencia mínima `D`.
- `ssmfx.theory`: zonas muertas exactas, cota del Lema 1, cola del Teorema 1, corolario
  uniforme en el horizonte y σ típica y de peor caso del redondeo estocástico.
- `exp01_teorema1.py`: verificación del Teorema 1 a 10^8 pasos con los tres modos.
- `exp02_dos_capas.py`: red de dos capas con descomposición del error en A (redondeo) y
  B (perturbación de selección), longitudes de racha de desajuste y comprobación del
  Lema 2 en cada paso.
- `exportar_resultados.py`: informe `docs/07-resultados-experimentos.md` y figuras
  generados desde `data/gold/`.
- `firmware/`: `Makefile` con compilación para PC y para Cortex-M4F, y
  `tools/verificar_desensamblado.py`, que comprueba en el código máquina que la
  recurrencia no usa multiplicación, división ni rutinas de biblioteca.
- Protocolo de revisión sistemática PRISMA 2020 con cadenas por base y plantilla de
  extracción (`docs/04-revision-sistematica.md`).
- Nota técnica 01 (`paper/nota-tecnica-01/`), borrador del primer artículo.
- Integración continua: análisis (ruff, pytest con las pruebas de C incluidas) y
  firmware (gcc con `-Werror`, compilación cruzada y verificación del desensamblado).

### Verificado
- 68 pruebas: equivalencia bit a bit Python/Numba (16 casos) y C/Numba (16 casos), zonas
  muertas exhaustivas, Lema 1 exhaustivo, insesgadez y llegada a cero del redondeo
  estocástico.
- Teorema 1 a 10^8 pasos: la frecuencia empírica de la cola no supera la cota en ninguno
  de los 24 valores de λ. Máximo del error con redondeo estocástico 107.2 LSB frente a
  212.8 LSB del corolario (δ = 0.05); 2048.0 LSB con redondeo al más cercano.
- Lema 2: 0 violaciones en 5 × 10^8 pasos comprobados.
- Resultados idénticos en Linux y en Windows (Python 3.12, uv).
- En Cortex-M4F (`arm-none-eabi-gcc -O2`), `ssmfx_step` y las funciones de redondeo no
  contienen instrucciones de multiplicación ni de división.

### Hallazgos
- En dos capas, el error de redondeo de la capa 2 (A) obedece el Teorema 1, pero la
  perturbación de selección (B) no está cubierta por él y domina el máximo.
- La histéresis temporal empeora B (máximo de 323 a 9988 LSB al pasar de D = 1 a
  D = 256) porque alarga las rachas de desajuste. Es un resultado negativo y se reporta.

### Limitaciones conocidas
- Ver `docs/06-limitaciones-conocidas.md`. En particular: la cota del Teorema 1 vale para
  una capa con selección que depende solo de la entrada; el caso multicapa no está
  demostrado.

[No publicado]: https://github.com/nvasquezc/ssm-fixedpoint-horizon/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/nvasquezc/ssm-fixedpoint-horizon/releases/tag/v0.1.0
