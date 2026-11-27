"""SNR sweeps with a shared Gaussian realization across sigma values."""

from numbers import Integral

import numpy as np

from src.audio_processing import apply_jitter_to_audio
from src.sine_processing import (
    _sine_sample_count,
    apply_jitter_to_sine,
    calculate_theoretical_jitter_snr,
    has_representative_sine_phase,
    is_small_jitter,
)
from src.snr import calculate_snr

_MAX_SWEEP_POINTS = 1_000
_MAX_SINE_SWEEP_SAMPLES = 100_000_000


def generate_sigma_values(
    sigma_min: float,
    sigma_max: float,
    num_points: int = 20,
    logarithmic: bool = True,
) -> np.ndarray:
    """Generate a positive logarithmic grid or a nonnegative linear grid."""
    if not np.isfinite(sigma_min) or sigma_min < 0 or (logarithmic and sigma_min == 0):
        raise ValueError("sigma_min must be finite and positive for a logarithmic grid")
    if not np.isfinite(sigma_max) or sigma_max <= sigma_min:
        raise ValueError("sigma_max must be finite and greater than sigma_min")
    if not isinstance(num_points, Integral) or not 2 <= num_points <= _MAX_SWEEP_POINTS:
        raise ValueError(f"num_points must be an integer between 2 and {_MAX_SWEEP_POINTS}")
    if logarithmic:
        return np.geomspace(sigma_min, sigma_max, num_points)
    return np.linspace(sigma_min, sigma_max, num_points)


def _validate_sigma_values(sigma_values: np.ndarray) -> np.ndarray:
    values = np.asarray(sigma_values, dtype=np.float64)
    if values.ndim != 1 or not 1 <= values.size <= _MAX_SWEEP_POINTS:
        raise ValueError(f"sigma_values must be 1D with 1 to {_MAX_SWEEP_POINTS} entries")
    if not np.isfinite(values).all() or np.any(values < 0):
        raise ValueError("sigma_values must be finite and nonnegative")
    return values


def sweep_sine_snr(
    frequency: float,
    fs: float,
    duration: float,
    sigma_values: np.ndarray,
    amplitude: float = 1.0,
    phase: float = 0.0,
    random_seed: int | None = 42,
) -> dict[str, np.ndarray]:
    """Return SNR curves and masks for the theory and the positive log domain."""
    sigma_values = _validate_sigma_values(sigma_values)
    count = _sine_sample_count(frequency, fs, duration)
    if count * sigma_values.size > _MAX_SINE_SWEEP_SAMPLES:
        raise ValueError("sine sweep exceeds the sample evaluation limit")
    if random_seed is None:
        random_seed = np.random.SeedSequence().entropy
    representative_phase = has_representative_sine_phase(frequency, fs, count)
    snr_simulated = np.empty(sigma_values.size)
    snr_theoretical = np.full(sigma_values.size, np.nan)
    theory_valid = np.zeros(sigma_values.size, dtype=bool)

    for index, sigma_t in enumerate(sigma_values):
        result = apply_jitter_to_sine(
            frequency, fs, duration, sigma_t, amplitude, phase, random_seed
        )
        snr, _ = calculate_snr(result["sine_ideal"], result["sine_jittered"])
        snr_simulated[index] = snr
        if not np.isnan(snr):
            snr_theoretical[index] = calculate_theoretical_jitter_snr(frequency, sigma_t)
            theory_valid[index] = sigma_t == 0 or (
                representative_phase and is_small_jitter(frequency, sigma_t)
            )

    return {
        "sigma_values": sigma_values,
        "snr_simulated": snr_simulated,
        "snr_theoretical": snr_theoretical,
        "theory_valid": theory_valid,
        "positive_sigma": sigma_values > 0,
    }


def sweep_audio_snr(
    audio: np.ndarray,
    fs: int,
    sigma_values: np.ndarray,
    random_seed: int | None = 42,
) -> dict[str, np.ndarray]:
    """Return audio SNR on the requested sigma grid."""
    sigma_values = _validate_sigma_values(sigma_values)
    if random_seed is None:
        random_seed = np.random.SeedSequence().entropy
    snr_values = np.empty(sigma_values.size)
    for index, sigma_t in enumerate(sigma_values):
        result = apply_jitter_to_audio(audio, fs, sigma_t, random_seed=random_seed)
        snr_values[index], _ = calculate_snr(result["audio_ideal"], result["audio_jittered"])
    return {
        "sigma_values": sigma_values,
        "snr_values": snr_values,
        "positive_sigma": sigma_values > 0,
    }
