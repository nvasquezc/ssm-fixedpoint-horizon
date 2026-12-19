/*
 * ssmfx.h — Núcleo bit-exacto de recurrencias SSM selectivas en punto fijo (C99).
 *
 * Mismas convenciones que analysis/src/ssmfx/core.py (ver docstring del módulo).
 * Pensado para portarse sin cambios a microcontroladores Cortex-M:
 *   - solo enteros (int32_t para el estado, int64_t en los intermedios);
 *   - no depende del desplazamiento aritmético de enteros con signo (definido por la
 *     implementación en C): el piso de v / 2^k se calcula explícitamente;
 *   - sin multiplicaciones en la recurrencia (solo desplazamientos, sumas, restas y xorshift32).
 */
#ifndef SSMFX_H
#define SSMFX_H

#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

enum { SSMFX_FLOOR = 0, SSMFX_NEAREST = 1, SSMFX_MAGTRUNC = 2, SSMFX_SR = 3 };

typedef struct {
    uint32_t s; /* estado de xorshift32, nunca cero */
} ssmfx_rng_t;

void     ssmfx_rng_seed(ssmfx_rng_t *r, uint32_t seed);
uint32_t ssmfx_rng_next(ssmfx_rng_t *r);

/* Piso exacto de v / 2^k para v con signo (k en 0..62). */
int64_t  ssmfx_floor_shift(int64_t v, int k);

/* Decremento redondeado de h / 2^k y término de entrada redondeado de v / 2^k. */
int64_t  ssmfx_round_dec(int64_t h, int k, int mode, ssmfx_rng_t *r);
int64_t  ssmfx_round_inp(int64_t v, int k, int mode, ssmfx_rng_t *r);

/* Un paso del canal: h <- h - R_dec(h,k) + R_inp(xs,k), con saturación a [-lim, lim-1]. */
int32_t  ssmfx_step(int32_t h, int32_t xs, int k, int mode, ssmfx_rng_t *r, int32_t lim);

/* Ejecuta n pasos. x en Q(fx), estado en Q(fs), fs >= fx, fs <= 27. */
void     ssmfx_run_channel(const int32_t *x, const int32_t *k, int32_t *h_out, int n,
                           int fx, int fs, int mode, uint32_t seed, int32_t h0);

#ifdef __cplusplus
}
#endif
#endif /* SSMFX_H */
