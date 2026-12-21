# ssm-fixedpoint-horizon

[![License: Apache-2.0](https://img.shields.io/badge/license-Apache--2.0-blue.svg)](LICENSE)
[![Analysis CI](https://github.com/nvasquezc/ssm-fixedpoint-horizon/actions/workflows/analysis.yml/badge.svg)](https://github.com/nvasquezc/ssm-fixedpoint-horizon/actions/workflows/analysis.yml)
[![Firmware CI](https://github.com/nvasquezc/ssm-fixedpoint-horizon/actions/workflows/firmware.yml/badge.svg)](https://github.com/nvasquezc/ssm-fixedpoint-horizon/actions/workflows/firmware.yml)
[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25507692.svg)](https://doi.org/10.5281/zenodo.25507692)

Recurrencias de modelos de espacio de estados selectivos (tipo Mamba) en aritmética de
punto fijo, con cotas de error de estado que no crecen con el horizonte y un núcleo C99
que es el mismo, bit a bit, que el que verifican los experimentos.

## Motivación

Un modelo de espacio de estados selectivo procesa una secuencia con un estado de tamaño
fijo. Eso lo hace atractivo para inferencia continua en un microcontrolador: un sensor que
nunca deja de medir. En ese régimen el horizonte no está acotado y la recurrencia corre
en punto fijo.

Con redondeo determinista, la recurrencia puede quedar atrapada en una zona muerta cuando
la entrada se anula, y el error de redondeo se acumula con la memoria del canal. Las
evaluaciones de cuantización de SSM publicadas miden exactitud en tareas de longitud
finita; este proyecto busca garantías para todo horizonte.

## Pregunta de investigación

¿Bajo qué condiciones de parametrización de la transición, modo de redondeo y longitud de
palabra un modelo de espacio de estados selectivo ejecutado en punto fijo mantiene el
error acotado y no presenta zonas muertas para todo horizonte, y qué precisión, memoria y
energía cuesta cumplirlas en hardware embebido?

## Estado

**v0.1.0: teoría de una capa demostrada y verificada; caso multicapa abierto.** Es el
código del Año 1 (objetivo OE1) de una propuesta doctoral. El núcleo existe en tres
implementaciones bit-exactas (Numba, Python puro y C99), compila para Cortex-M4F y su
recurrencia no contiene multiplicaciones. No hay todavía mediciones en placa, datos reales
ni modelos entrenados. Ver [limitaciones conocidas](docs/06-limitaciones-conocidas.md).

## Resultados

**exp01 · una capa selectiva · 10^8 pasos · `k_t ∈ [4, 12]` · estado Q(16)**

| Redondeo | Sesgo [LSB] | RMS [LSB] | Máximo [LSB] |
|---|---:|---:|---:|
| Estocástico (xorshift32) | −0.06 | 12.4 | 107.2 |
| Al más cercano | +50.2 | 395.9 | 2048.0 |
| Truncamiento en magnitud | −16.7 | 600.2 | 2413.4 |

![Teorema 1](docs/figuras/01-teorema1-colas.png)

**El redondeo estocástico cumple el Teorema 1 con holgura.** La frecuencia de
`|e_t| ≥ λ√(2^k_max)` queda por debajo de la cota `2 exp(−2λ²(1 − 2^{−k_max−1}))` en los 24
niveles de λ, y no hay ningún paso por encima de λ = 1.75. El máximo en 10^8 pasos
(107.2 LSB) es la mitad del que permite el corolario con δ = 0.05 (212.8 LSB).

**El redondeo al más cercano cae en su zona muerta.** El máximo, 2048 LSB, es exactamente
`2^{k_max − 1}`, y aparece en el primer silencio de la señal, cerca del paso 1.5 × 10^5.
Una evaluación de 10^4 pasos no lo habría detectado.

**exp02 · dos capas · el ruido de la capa 1 cambia la selección de la capa 2**

![Dos capas](docs/figuras/02-dos-capas-seleccion.png)

**En varias capas, el problema no es el redondeo sino la selección.** El error de la
capa 2 se descompone en A (redondeo) y B (selección distinta de la exacta). A queda en unos
120 LSB de máximo para toda configuración, dentro del Teorema 1. B concentra la cola: el
ruido de la capa 1 cambia `k₂` en el 0.15 % de los pasos, y esas rachas de desajuste
producen el máximo.

**La histéresis temporal empeora el error (resultado negativo).** Exigir una permanencia
mínima `D` antes de cambiar `k₂` reduce la conmutación, pero alarga las rachas de
desajuste (media de 1.8 a 10.8 pasos, máxima de 244 a 3268) y lleva el máximo de B de 323
a 9988 LSB al pasar de `D = 1` a `D = 256`. La cota del Lema 2 sobre B no se violó en
ninguno de los 5 × 10^8 pasos.

**exp03 · selección robusta · 5 semillas · 3 × 10^9 pasos**

![Selección robusta](docs/figuras/03-seleccion-robusta.png)

**Ni la histéresis de valor ni el tramado bajan el peor caso.** El disparador de Schmitt
alarga las rachas y empeora todo. El tramado común (el mismo número aleatorio en la red
cuantizada y en la exacta) acorta la racha máxima de 224 a 3–4 pasos, pero el máximo de B no
baja: 542 LSB en la base frente a 538 y 593 LSB (medianas sobre 5 semillas, con rangos que se
superponen). Con rachas cortas, el máximo de B queda entre 0.96 y 1.62 veces el mayor salto de
un solo paso `|c′ − c̃|·|x̃ − h̃|`. El siguiente paso es reducir ese salto con una malla más fina
de la transición.

Informe completo, generado desde `data/gold/`:
[resultados de los experimentos](docs/07-resultados-experimentos.md).

## Reproducir

```bash
cd analysis
uv sync
uv run pytest -q                              # 79 pruebas (las 16 de C requieren gcc)
uv run python tools/exp01_teorema1.py         # Teorema 1, 10^8 pasos
uv run python tools/exp02_dos_capas.py        # dos capas, 5 × 10^8 pasos
uv run python tools/exp03_seleccion_robusta.py  # selección robusta, 3 × 10^9 pasos
uv run python tools/exportar_resultados.py    # informe y figuras desde data/gold/
```

```bash
make -C firmware all    # gcc -Werror, Cortex-M4F y verificación del desensamblado
```

En Windows sin gcc, las 16 pruebas de C se omiten (no fallan) y el firmware se verifica en
la integración continua. La primera ejecución de cada experimento compila las funciones de
Numba y tarda más.

## Arquitectura

Núcleo bit-exacto (Numba = Python puro = C99) → experimentos de 10^8 pasos →
`data/gold/*.json` → informe y figuras generados. En paralelo, el mismo C99 se compila para
Cortex-M4F y se verifica en el código máquina.

Cada decisión de diseño, con la alternativa descartada y el costo asumido, se documenta en
[arquitectura](docs/01-arquitectura.md). El contrato numérico que cumplen las tres
implementaciones está en [convenciones numéricas](docs/02-convenciones-numericas.md).

## Estructura del repositorio

```
analysis/
  src/ssmfx/         core (Numba) · reference (Python puro) · theory (cotas)
  tests/             equivalencia bit a bit, zonas muertas, Lema 1, redondeo estocástico
  tools/             exp01, exp02, exportación de resultados
firmware/
  lib/ssmfx/         núcleo C99 portable a Cortex-M
  test/              arnés para las pruebas de equivalencia
  tools/             verificación del desensamblado
data/gold/           resultados versionados (JSON)
docs/                visión, arquitectura, convenciones, protocolo, revisión, teoría, limitaciones, resultados
paper/nota-tecnica-01/   borrador del primer artículo (LaTeX)
```

## Documentación

- [Visión y alcance](docs/00-vision-y-alcance.md)
- [Arquitectura](docs/01-arquitectura.md)
- [Convenciones numéricas](docs/02-convenciones-numericas.md)
- [Protocolo experimental](docs/03-protocolo-experimental.md)
- [Revisión sistemática (protocolo PRISMA 2020)](docs/04-revision-sistematica.md)
- [Resultados teóricos](docs/05-resultados-teoricos.md)
- [Limitaciones conocidas](docs/06-limitaciones-conocidas.md)
- [Resultados de los experimentos](docs/07-resultados-experimentos.md)
- [Registro de cambios](CHANGELOG.md)

## Cómo citar

Vásquez Castro, N. O. (2026). *ssm-fixedpoint-horizon: recurrencias SSM selectivas en punto
fijo con garantías de horizonte ilimitado* [Software]. Zenodo.
https://doi.org/10.5281/zenodo.25507692

Ese DOI representa todas las versiones y siempre resuelve a la más reciente. Para citar
exactamente el código con que se obtuvo un resultado, use el DOI de esa versión:

| Versión | DOI |
|---|---|
| v0.1.0 | [10.5281/zenodo.25507693](https://doi.org/10.5281/zenodo.25507693) |

Metadatos completos en [CITATION.cff](CITATION.cff).

## Licencias

Código Apache-2.0 · Documentación y datos CC BY 4.0.
Ver [LICENSE-docs.md](LICENSE-docs.md).

## Autor

Néstor Oswaldo Vásquez Castro · [ORCID 0009-0003-6483-790X](https://orcid.org/0009-0003-6483-790X)
Jitter Ingeniería SAS / Universidad Central · Bogotá, Colombia
