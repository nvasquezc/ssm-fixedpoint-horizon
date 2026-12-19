/*
 * ssmfx_cli.c — Herramienta de prueba: lee un archivo binario con
 *   int32 n, fx, fs, mode; uint32 seed; int32 h0; int32 x[n]; int32 k[n]
 * y escribe int32 h[n] en el archivo de salida.
 * Uso: ssmfx_cli entrada.bin salida.bin
 */
#include <stdio.h>
#include <stdlib.h>
#include "ssmfx.h"

int main(int argc, char **argv) {
    if (argc != 3) { fprintf(stderr, "uso: %s entrada.bin salida.bin\n", argv[0]); return 2; }
    FILE *f = fopen(argv[1], "rb");
    if (!f) { perror("entrada"); return 1; }
    int32_t hdr[4]; uint32_t seed; int32_t h0;
    if (fread(hdr, sizeof(int32_t), 4, f) != 4 || fread(&seed, 4, 1, f) != 1 || fread(&h0, 4, 1, f) != 1) {
        fprintf(stderr, "cabecera inválida\n"); return 1;
    }
    int n = hdr[0];
    int32_t *x = malloc(sizeof(int32_t) * n), *k = malloc(sizeof(int32_t) * n), *h = malloc(sizeof(int32_t) * n);
    if (!x || !k || !h) { fprintf(stderr, "sin memoria\n"); return 1; }
    if (fread(x, 4, n, f) != (size_t)n || fread(k, 4, n, f) != (size_t)n) { fprintf(stderr, "datos incompletos\n"); return 1; }
    fclose(f);
    ssmfx_run_channel(x, k, h, n, hdr[1], hdr[2], hdr[3], seed, h0);
    FILE *g = fopen(argv[2], "wb");
    if (!g) { perror("salida"); return 1; }
    fwrite(h, 4, n, g);
    fclose(g);
    free(x); free(k); free(h);
    return 0;
}
