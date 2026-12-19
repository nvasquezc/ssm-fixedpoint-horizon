"""
Equivalencia bit a bit entre las tres implementaciones: Python puro (reference), Numba (core) y C.
La prueba de C se omite si no hay compilador disponible.
"""

from __future__ import annotations

import shutil
import struct
import subprocess
from pathlib import Path

import numpy as np
import pytest

from ssmfx import core, reference

REPO = Path(__file__).resolve().parents[2]
LIB = REPO / "firmware" / "lib" / "ssmfx"
HARNESS = REPO / "firmware" / "test" / "ssmfx_cli.c"
CASES = (
    [  # (fx, fs, mode, seed)
        (12, 12, m, s) for m in range(4) for s in (1, 0x9E3779B9)
    ]
    + [(12, 16, m, 7) for m in range(4)]
    + [(8, 20, m, 12345) for m in range(4)]
)


def _inputs(n: int, fx: int, seed: int):
    rng = np.random.default_rng(seed)
    x = rng.integers(-(1 << fx), (1 << fx) + 1, size=n, dtype=np.int64)
    k = rng.integers(1, 16, size=n, dtype=np.int64)
    return x, k


@pytest.mark.parametrize("fx,fs,mode,seed", CASES)
def test_python_vs_numba(fx, fs, mode, seed):
    x, k = _inputs(20_000, fx, seed)
    h_ref = np.array(
        reference.run_channel(x.tolist(), k.tolist(), fx, fs, mode, seed), dtype=np.int64
    )
    h_nb = core.run_channel(x, k, fx, fs, mode, seed)
    assert np.array_equal(h_ref, h_nb)


@pytest.fixture(scope="session")
def cli(tmp_path_factory):
    cc = shutil.which("gcc") or shutil.which("cc") or shutil.which("clang")
    if cc is None:
        pytest.skip("sin compilador de C")
    out = tmp_path_factory.mktemp("bin") / "ssmfx_cli"
    subprocess.run(
        [
            cc,
            "-std=c99",
            "-O2",
            "-Wall",
            "-Wextra",
            "-Werror",
            "-I",
            str(LIB),
            str(LIB / "ssmfx.c"),
            str(HARNESS),
            "-o",
            str(out),
        ],
        check=True,
    )
    return out


@pytest.mark.parametrize("fx,fs,mode,seed", CASES)
def test_c_vs_numba(cli, tmp_path, fx, fs, mode, seed):
    x, k = _inputs(200_000, fx, seed + 1)
    fin, fout = tmp_path / "in.bin", tmp_path / "out.bin"
    with open(fin, "wb") as f:
        f.write(struct.pack("<4iIi", len(x), fx, fs, mode, seed, 0))
        f.write(x.astype("<i4").tobytes())
        f.write(k.astype("<i4").tobytes())
    subprocess.run([str(cli), str(fin), str(fout)], check=True)
    h_c = np.fromfile(fout, dtype="<i4").astype(np.int64)
    h_nb = core.run_channel(x, k, fx, fs, mode, seed)
    assert np.array_equal(h_c, h_nb)
