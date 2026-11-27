"""Analytic sine sampling on nominal and jittered timestamps."""

from math import log10, tau

import numpy as np

from src.jitter import MAX_SAMPLES, generate_jittered_time_axis, generate_time_axis


def _sine_sample_count(frequency: float, fs: float, duration: float) -> int:
    if not np.isfinite(fs) or fs <= 0:
        raise ValueError("fs must be finite and > 0")
    if not np.isfinite(frequency) or not 0 < frequency < fs / 2:
        raise ValueError("frequency must be finite and within (0, fs/2)")
    if not np.isfinite(duration) or duration <= 0:
        raise ValueError("duration must be finite and > 0")
    count = float(fs) * float(duration)
    if not 2 <= count < MAX_SAMPLES + 1:
        raise ValueError(f"int(fs * duration) must be between 2 and {MAX_SAMPLES:,}")
    return int(count)


def generate_sine_signal(
    frequency: float,
    fs: float,
    duration: float,
    amplitude: float = 1.0,
    phase: float = 0.0,
) -> tuple[np.ndarray, np.ndarray]:
    """Return nominal timestamps and ideal analytic sine samples."""
    time_axis = generate_time_axis(_sine_sample_count(frequency, fs, duration), fs)
    return time_axis, evaluate_sine_at_time(time_axis, frequency, amplitude, phase)


def evaluate_sine_at_time(
    time_axis: np.ndarray,
    frequency: float,
    amplitude: float = 1.0,
    phase: float = 0.0,
) -> np.ndarray:
    """Evaluate A sin(2πf t + phase) at the supplied timestamps."""
    if not np.isfinite(frequency) or frequency <= 0:
        raise ValueError("frequency must be finite and > 0")
    if not np.isfinite(amplitude) or amplitude < 0:
        raise ValueError("amplitude must be finite and >= 0")
    if not np.isfinite(phase):
        raise ValueError("phase must be finite")
    time_axis = np.asarray(time_axis, dtype=np.float64)
    if time_axis.ndim != 1:
        raise ValueError("time_axis must be a 1D array")
    with np.errstate(over="ignore", invalid="ignore"):
        angles = tau * (frequency * time_axis) + phase
    if not np.isfinite(angles).all():
        raise ValueError("timestamps must produce finite sine phases")
    return amplitude * np.sin(angles)


def apply_jitter_to_sine(
    frequency: float,
    fs: float,
    duration: float,
    sigma_t: float,
    amplitude: float = 1.0,
    phase: float = 0.0,
    random_seed: int | None = 42,
) -> dict[str, np.ndarray]:
    """Sample the same analytic sine at nominal and actual times."""
    num_samples = _sine_sample_count(frequency, fs, duration)
    time_axis, jitter, jittered_time_axis = generate_jittered_time_axis(
        num_samples, fs, sigma_t, random_seed=random_seed
    )
    sine_ideal = evaluate_sine_at_time(time_axis, frequency, amplitude, phase)
    sine_jittered = (
        sine_ideal.copy()
        if sigma_t == 0
        else evaluate_sine_at_time(jittered_time_axis, frequency, amplitude, phase)
    )
    return {
        "time_axis": time_axis,
        "jitter": jitter,
        "jittered_time_axis": jittered_time_axis,
        "sine_ideal": sine_ideal,
        "sine_jittered": sine_jittered,
    }


def calculate_theoretical_jitter_snr(frequency: float, sigma_t: float) -> float:
    """Small-phase-error approximation in dB, for a nonzero sine."""
    if not np.isfinite(frequency) or frequency <= 0:
        raise ValueError("frequency must be finite and > 0")
    if not np.isfinite(sigma_t) or sigma_t < 0:
        raise ValueError("sigma_t must be finite and >= 0")
    if sigma_t == 0:
        return float("inf")
    return -20 * (log10(tau) + log10(frequency) + log10(sigma_t))


def has_representative_sine_phase(frequency: float, fs: float, num_samples: int) -> bool:
    """Check whether sampled sin² and cos² means are within 0.05 of 0.5.

    The magnitude of the mean doubled-phase phasor bounds this deviation
    for every initial phase. Its geometric sum avoids allocating another grid.
    """
    cycles_per_sample = 2 * (frequency / fs)
    offset = cycles_per_sample - round(cycles_per_sample)
    coherence = abs(np.sinc(num_samples * offset) / np.sinc(offset))
    return bool(coherence <= 0.1)


def is_small_jitter(frequency: float, sigma_t: float) -> bool:
    """Whether RMS phase error is below the specified 0.3 rad heuristic."""
    return float(frequency) * float(sigma_t) < 0.3 / tau
