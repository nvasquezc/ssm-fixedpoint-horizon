/* ssmfx.c — ver ssmfx.h */
#include "ssmfx.h"

void ssmfx_rng_seed(ssmfx_rng_t *r, uint32_t seed) {
    r->s = seed ? seed : 0x9E3779B9u;
}

uint32_t ssmfx_rng_next(ssmfx_rng_t *r) {
    uint32_t x = r->s;
    x ^= x << 13;
    x ^= x >> 17;
    x ^= x << 5;
    r->s = x;
    return x;
}

int64_t ssmfx_floor_shift(int64_t v, int k) {
    if (v >= 0) return v >> k;
    /* piso para negativos: -ceil(|v| / 2^k) */
    return -(((-v) + (((int64_t)1 << k) - 1)) >> k);
}

static int64_t sr_mag(int64_t v, int k, ssmfx_rng_t *r) {
    int64_t m = v < 0 ? -v : v;
    int64_t q = m >> k;
    int64_t rem = m & (((int64_t)1 << k) - 1);
    uint32_t u = ssmfx_rng_next(r) >> (32 - k);
    if ((int64_t)u < rem) q += 1;
    return v < 0 ? -q : q;
}

int64_t ssmfx_round_dec(int64_t h, int k, int mode, ssmfx_rng_t *r) {
    switch (mode) {
    case SSMFX_FLOOR:
        return ssmfx_floor_shift(h, k);
    case SSMFX_NEAREST:
        return ssmfx_floor_shift(h + ((int64_t)1 << (k - 1)), k);
    case SSMFX_MAGTRUNC: {
        int64_t up = ((int64_t)1 << k) - 1;
        return h >= 0 ? (h + up) >> k : -(((-h) + up) >> k);
    }
    default:
        return sr_mag(h, k, r);
    }
}

int64_t ssmfx_round_inp(int64_t v, int k, int mode, ssmfx_rng_t *r) {
    switch (mode) {
    case SSMFX_FLOOR:
        return ssmfx_floor_shift(v, k);
    case SSMFX_NEAREST:
    case SSMFX_MAGTRUNC:
        return ssmfx_floor_shift(v + ((int64_t)1 << (k - 1)), k);
    default:
        return sr_mag(v, k, r);
    }
}

int32_t ssmfx_step(int32_t h, int32_t xs, int k, int mode, ssmfx_rng_t *r, int32_t lim) {
    int64_t d = ssmfx_round_dec(h, k, mode, r);      /* primero el decremento */
    int64_t i = ssmfx_round_inp(xs, k, mode, r);     /* después la entrada */
    int64_t hn = (int64_t)h - d + i;
    if (hn > (int64_t)lim - 1) hn = (int64_t)lim - 1;
    else if (hn < -(int64_t)lim) hn = -(int64_t)lim;
    return (int32_t)hn;
}

void ssmfx_run_channel(const int32_t *x, const int32_t *k, int32_t *h_out, int n,
                       int fx, int fs, int mode, uint32_t seed, int32_t h0) {
    int g = fs - fx;
    int32_t lim = (int32_t)8 << fs;
    ssmfx_rng_t r;
    ssmfx_rng_seed(&r, seed);
    int32_t h = h0;
    for (int t = 0; t < n; ++t) {
        int32_t xs = (int32_t)((int64_t)x[t] * ((int64_t)1 << g)); /* x << g sin UB para negativos */
        h = ssmfx_step(h, xs, k[t], mode, &r, lim);
        h_out[t] = h;
    }
}
