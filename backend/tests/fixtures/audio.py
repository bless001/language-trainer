from array import array
from math import pi, sin
from sys import byteorder


def pcm16_sine(
    duration_ms: int,
    *,
    sample_rate: int = 16_000,
    frequency_hz: float = 440,
    amplitude: float = 0.35,
) -> bytes:
    sample_count = round(sample_rate * duration_ms / 1000)
    samples = array(
        "h",
        (
            round(32767 * amplitude * sin(2 * pi * frequency_hz * index / sample_rate))
            for index in range(sample_count)
        ),
    )
    if byteorder != "little":
        samples.byteswap()
    return samples.tobytes()


def pcm16_silence(duration_ms: int, *, sample_rate: int = 16_000) -> bytes:
    return bytes(round(sample_rate * duration_ms / 1000) * 2)
