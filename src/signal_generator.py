"""Analytic built-in test sources, evaluated at any sampling times."""

import numpy as np

TONES = {"tone1": 1000, "tone5": 5000, "tone10": 10000}
SOURCES = {
    "tone1": "Sin · 1 kHz", "tone5": "Sin · 5 kHz", "tone10": "Sin · 10 kHz",
    "multi": "Đa âm · 1 / 5 / 10 kHz", "chirp": "Chirp · 400 Hz → 10 kHz",
}


def test_signal(kind: str, times: np.ndarray, fs: int, duration: float) -> np.ndarray:
    if kind not in SOURCES or not np.isfinite(duration) or duration <= 0:
        raise ValueError("Nguồn thử hoặc thời lượng không hợp lệ.")
    frequencies = (TONES[kind],) if kind in TONES else tuple(TONES.values())
    if not np.isfinite(fs) or max(frequencies) >= fs / 2:
        raise ValueError("Tần số nguồn thử phải thấp hơn Nyquist.")
    t = np.clip(times, 0, duration)
    fade = min(0.025, duration / 2)
    envelope = np.sin((np.pi / 2) * np.clip(np.minimum(t, duration - t) / fade, 0, 1)) ** 2
    if kind == "chirp":
        signal = np.sin(2 * np.pi * (400 * t + 0.5 * 9600 / duration * t**2))
    else:
        signal = sum(np.sin(2 * np.pi * f * t) for f in frequencies) / len(frequencies)
    return 0.25 * envelope * signal
