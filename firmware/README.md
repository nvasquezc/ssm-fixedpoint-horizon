# firmware

Núcleo C99 de la recurrencia selectiva en punto fijo, base del firmware de OE3 (STM32).

```
lib/ssmfx/      ssmfx.h, ssmfx.c   núcleo portable (bit-exacto con analysis/src/ssmfx)
test/           ssmfx_cli.c        arnés que usa analysis/tests/test_bitexact.py
tools/          verificar_desensamblado.py
Makefile
```

## Compilar y verificar

```bash
make -C firmware all
```

| Objetivo | Qué hace |
|---|---|
| `host` | compila el arnés para el PC con `gcc -std=c99 -Wall -Wextra -Werror -pedantic` |
| `cortex-m4` | compila la biblioteca para Cortex-M4F (`-mcpu=cortex-m4 -mfloat-abi=hard -O2`) y muestra su tamaño |
| `verificar` | desensambla y falla si la recurrencia contiene multiplicación, división o llamadas a rutinas de biblioteca |

Requiere `make`, `gcc` y `arm-none-eabi-gcc` (Arm GNU Toolchain). En Windows: WSL o MSYS2;
la integración continua lo corre en cada push.

## Resultado en v0.1.0

Con `arm-none-eabi-gcc -O2`, la biblioteca ocupa 1212 bytes de código. `ssmfx_step`,
`ssmfx_round_dec`, `ssmfx_round_inp`, `ssmfx_floor_shift` y `ssmfx_rng_next` no contienen
multiplicaciones, divisiones ni llamadas a `__aeabi_*`. La única multiplicación está en
`ssmfx_run_channel`, en la alineación de la entrada (ver
[limitaciones conocidas](../docs/06-limitaciones-conocidas.md), punto 9).
