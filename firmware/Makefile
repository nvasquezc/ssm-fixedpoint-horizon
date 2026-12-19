# Compilación del núcleo C99 (firmware/lib/ssmfx).
#
#   make host        compila el arnés de prueba para el PC (gcc, -Werror)
#   make cortex-m4   compila la biblioteca para Cortex-M4F (STM32F4) y muestra su tamaño
#   make verificar   comprueba en el desensamblado que la recurrencia no multiplica ni divide
#   make clean
#
# La equivalencia bit a bit C/Numba/Python la verifica analysis/tests/test_bitexact.py.

CC          ?= gcc
ARM_CC      ?= arm-none-eabi-gcc
ARM_OBJDUMP ?= arm-none-eabi-objdump
ARM_SIZE    ?= arm-none-eabi-size
PYTHON      ?= python3

LIB   := lib/ssmfx
BUILD := build
WARN  := -std=c99 -Wall -Wextra -Werror -pedantic
CM4   := -mcpu=cortex-m4 -mthumb -mfloat-abi=hard -mfpu=fpv4-sp-d16 -O2 -ffunction-sections

.PHONY: all host cortex-m4 verificar clean

all: host cortex-m4 verificar

host: $(BUILD)/host/ssmfx_cli

$(BUILD)/host/ssmfx_cli: $(LIB)/ssmfx.c $(LIB)/ssmfx.h test/ssmfx_cli.c
	@mkdir -p $(@D)
	$(CC) $(WARN) -O2 -I$(LIB) $(LIB)/ssmfx.c test/ssmfx_cli.c -o $@

cortex-m4: $(BUILD)/cm4/ssmfx.o
	$(ARM_SIZE) $<

$(BUILD)/cm4/ssmfx.o: $(LIB)/ssmfx.c $(LIB)/ssmfx.h
	@mkdir -p $(@D)
	$(ARM_CC) $(WARN) $(CM4) -I$(LIB) -c $< -o $@

verificar: $(BUILD)/cm4/ssmfx.o
	$(PYTHON) tools/verificar_desensamblado.py $< --objdump $(ARM_OBJDUMP)

clean:
	rm -rf $(BUILD)
