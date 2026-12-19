# Guía de contribución

## Ramas

- `main`: solo versiones etiquetadas y publicadas.
- `develop`: integración.
- `feature/*`, `fix/*`, `docs/*`, `exp/*`: trabajo puntual, sale de `develop`.
  `exp/*` es para un experimento nuevo (por ejemplo `exp/03-schmitt`).

## Commits

Formato [Conventional Commits](https://www.conventionalcommits.org/es/):

```
feat(core): agregar selección con disparador de Schmitt
fix(firmware): evitar desplazamiento de entero negativo en la alineación
feat(exp): selección con tramado en la capa 2 (exp03)
docs(teoria): precisar hipótesis de independencia del Teorema 1
```

Ámbitos: `core`, `theory`, `firmware`, `exp`, `docs`, `paper`, `ci`.

## Antes de abrir un PR

- `cd analysis && uv run pytest -q` pasa, incluidas las pruebas de C (requieren gcc; en
  Windows se omiten y las corre la integración continua).
- `cd analysis && uv run ruff check .` sin hallazgos.
- `make -C firmware all` pasa (compilación para PC, para Cortex-M4F y verificación del
  desensamblado). En Windows lo corre la integración continua.
- Si cambió un experimento: `data/gold/` regenerado, `docs/07-resultados-experimentos.md`
  regenerado con `tools/exportar_resultados.py` y las cifras del README actualizadas.
- `CHANGELOG.md` actualizado.

## Reglas específicas del proyecto

1. **Las tres implementaciones del núcleo cambian juntas.** `ssmfx.core` (Numba),
   `ssmfx.reference` (Python puro) y `firmware/lib/ssmfx` (C99) deben producir la misma
   salida bit a bit. Un cambio de convención (redondeo, orden de consumo del generador,
   saturación) se hace en las tres y se verifica con `tests/test_bitexact.py`.
2. **Ninguna cifra a mano.** Toda cifra del README, de los documentos o de la nota técnica
   sale de un JSON en `data/gold/` escrito por un script de `analysis/tools/`.
   `docs/07-resultados-experimentos.md` se genera, nunca se edita.
3. **Cada experimento declara qué lo falsaría.** El docstring del script dice qué
   resultado contradiría la hipótesis, y el JSON guarda lo necesario para verlo.
4. **Los resultados negativos se publican.** Un experimento que contradice una hipótesis
   se reporta en `CHANGELOG.md` (sección *Hallazgos*) y no se borra.
5. **Teoría y código se citan mutuamente.** Cada función de `ssmfx.theory` nombra el
   resultado que implementa, y cada resultado de `docs/05-resultados-teoricos.md` nombra
   la prueba o el experimento que lo verifica.
6. **Semillas fijas.** Todo experimento usa semillas explícitas; correr dos veces el mismo
   script produce el mismo JSON salvo los tiempos de ejecución.

## Entorno de desarrollo

```bash
# Análisis
cd analysis
uv sync
uv run pytest -q

# Firmware (Linux, WSL o MSYS2)
make -C firmware all
```

Requiere Python ≥ 3.12, [uv](https://docs.astral.sh/uv/), y para el firmware `gcc`, `make` y
`arm-none-eabi-gcc` (Arm GNU Toolchain).
