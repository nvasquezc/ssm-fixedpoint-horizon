"""
Verifica en el desensamblado Cortex-M que la recurrencia no usa multiplicación ni división.

Principio rector: la afirmación «la recurrencia solo usa desplazamientos, sumas, restas y
xorshift32» (hipótesis H3 de la propuesta) se comprueba en el código máquina que genera el
compilador, no en el código fuente. El compilador puede introducir multiplicaciones o llamadas
a rutinas de la biblioteca (``__aeabi_lmul``, ``__aeabi_ldivmod``, ...) que el fuente no muestra.

Funciones verificadas: las que se ejecutan en cada paso de la recurrencia. ``ssmfx_run_channel``
queda fuera a propósito: alinea la entrada con una multiplicación por 2^(F_s - F_x) para evitar
comportamiento indefinido en C99 (ver docs/06-limitaciones-conocidas.md).

Uso:  python tools/verificar_desensamblado.py build/cm4/ssmfx.o [--objdump arm-none-eabi-objdump]
Sale con código 1 si encuentra una instrucción o una llamada prohibida.
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys

FUNCIONES = (
    "ssmfx_rng_next",
    "ssmfx_floor_shift",
    "ssmfx_round_dec",
    "ssmfx_round_inp",
    "ssmfx_step",
)
# Funciones estáticas: con -O2 el compilador suele integrarlas en las anteriores (inline); si
# aparecen como símbolo propio, también se verifican.
OPCIONALES = ("sr_mag",)
# Multiplicaciones y divisiones de ARMv7E-M (incluidas las DSP de 16 bits y las de 64 bits).
PROHIBIDAS = re.compile(
    r"^(mul|mla|mls|umull|smull|umlal|smlal|umaal|smul\w*|smla\w*|smls\w*|smmul\w*|smmla\w*"
    r"|smmls\w*|smuad\w*|smusd\w*|sdiv|udiv)(\.w|s)?$"
)
LLAMADA = re.compile(r"R_ARM_THM_(CALL|JUMP24)\s+(\S+)")


def desensamblar(objdump: str, objeto: str) -> dict[str, list[str]]:
    """Devuelve, por función, las líneas de su desensamblado con reubicaciones (-dr)."""
    salida = subprocess.run(
        [objdump, "-dr", objeto], check=True, capture_output=True, text=True
    ).stdout
    funciones: dict[str, list[str]] = {}
    actual = None
    for linea in salida.splitlines():
        m = re.match(r"^[0-9a-f]+ <([^>]+)>:$", linea)
        if m:
            actual = m.group(1)
            funciones[actual] = []
        elif actual is not None and linea.strip():
            funciones[actual].append(linea)
    return funciones


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("objeto")
    ap.add_argument("--objdump", default="arm-none-eabi-objdump")
    args = ap.parse_args()

    funciones = desensamblar(args.objdump, args.objeto)
    faltan = [f for f in FUNCIONES if f not in funciones]
    if faltan:
        print(f"ERROR: no se encontraron en el objeto: {', '.join(faltan)}")
        return 1

    errores = 0
    for nombre in FUNCIONES + tuple(f for f in OPCIONALES if f in funciones):
        n_instr = 0
        for linea in funciones[nombre]:
            ll = LLAMADA.search(linea)
            if ll:
                destino = ll.group(2)
                if not destino.startswith("ssmfx_") and destino != "sr_mag":
                    print(f"ERROR {nombre}: llamada a {destino}")
                    errores += 1
                continue
            campos = linea.split("\t")
            if len(campos) < 3:
                continue
            n_instr += 1
            mnemonico = campos[2].split()[0] if campos[2].split() else ""
            if PROHIBIDAS.match(mnemonico):
                print(f"ERROR {nombre}: {linea.strip()}")
                errores += 1
        print(f"  {nombre:20s} {n_instr:4d} instrucciones")
    if errores:
        print(f"FALLA: {errores} instrucciones o llamadas prohibidas")
        return 1
    print("OK: la recurrencia no usa multiplicación, división ni rutinas de biblioteca")
    return 0


if __name__ == "__main__":
    sys.exit(main())
