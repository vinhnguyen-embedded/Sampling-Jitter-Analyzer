"""One-sided Hann spectra with explicit amplitude and density units."""

import numpy as np
from scipy import signal

DB_FLOOR = -160.0


def _validated(samples, fs):
    x = np.asarray(samples, dtype=np.float64)
    if x.ndim != 1 or x.size < 2 or not np.isfinite(x).all():
        raise ValueError("Cần ít nhất hai mẫu hữu hạn của một kênh.")
    if not np.isfinite(fs) or fs <= 0:
        raise ValueError("Tần số lấy mẫu phải hữu hạn và dương.")
    return x


def decibels(values, factor=10):
    return factor * np.log10(np.maximum(values, 10 ** (DB_FLOOR / factor)))


def amplitude_spectrum(samples, fs):
    x = _validated(samples, fs)
    window = signal.windows.hann(x.size, sym=False)
    amplitude = np.abs(np.fft.rfft(window * x)) / window.sum()
    amplitude[1:None if x.size % 2 else -1] *= 2
    return np.fft.rfftfreq(x.size, 1 / fs), decibels(amplitude, 20)


def power_density(samples, fs):
    samples = _validated(samples, fs)
    size = min(2048, len(samples))
    return signal.welch(samples, fs, window="hann", nperseg=size, detrend=False)


def spectrogram(samples, fs):
    samples = _validated(samples, fs)
    size = min(512, len(samples))
    # Bound displayed columns while retaining the same time/frequency grid for A/B.
    hop = max(size // 4, int(np.ceil(len(samples) / 1800)))
    if hop < size:
        f, t, power = signal.spectrogram(
            samples, fs, window="hann", nperseg=size, noverlap=size-hop,
            detrend=False, scaling="density",
        )
    else:
        starts = np.arange(0, len(samples) - size + 1, hop)
        frames = samples[starts[:, None] + np.arange(size)]
        f, power = signal.periodogram(frames, fs, window="hann", detrend=False)
        t, power = (starts + size / 2) / fs, power.T
    return f, t, decibels(power)
