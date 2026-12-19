"""ssmfx — recurrencias SSM selectivas en punto fijo con garantías de horizonte ilimitado."""

from .core import (
    MODE_FLOOR,
    MODE_MAGTRUNC,
    MODE_NAMES,
    MODE_NEAREST,
    MODE_SR,
    run_channel,
    run_channel_exact,
)

__all__ = [
    "MODE_FLOOR",
    "MODE_NEAREST",
    "MODE_MAGTRUNC",
    "MODE_SR",
    "MODE_NAMES",
    "run_channel",
    "run_channel_exact",
]
__version__ = "0.1.0"
