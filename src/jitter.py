"""Gaussian timing jitter on the nominal sample grid, in seconds."""

from numbers import Integral

import numpy as np

MAX_SAMPLES = 10_000_000


def _validate_sample_count(num_samples: int) -> None:
    if isinstance(num_samples, bool) or not isinstance(num_samples, Integral):
        raise ValueError("num_samples must be an integer")
    if not 1 <= num_samples <= MAX_SAMPLES:
        raise ValueError(f"num_samples must be between 1 and {MAX_SAMPLES:,}")


def generate_time_axis(num_samples: int, fs: float) -> np.ndarray:
    """Return nominal sample times n / Fs."""
    _validate_sample_count(num_samples)
    if not np.isfinite(fs) or fs <= 0:
        raise ValueError("fs must be finite and > 0")
    if (num_samples - 1) / float(fs) == float("inf"):
        raise ValueError("nominal timestamps exceed floating-point range")
    return np.arange(num_samples, dtype=np.float64) / fs


def generate_jitter(
    num_samples: int, sigma_t: float, random_seed: int | None = 42
) -> np.ndarray:
    """Scale a standard-normal realization by sigma_t, without clipping."""
    _validate_sample_count(num_samples)
    if not np.isfinite(sigma_t) or sigma_t < 0:
        raise ValueError("sigma_t must be finite and >= 0")
    if random_seed is not None and (
        isinstance(random_seed, bool) or not isinstance(random_seed, Integral) or random_seed < 0
    ):
        raise ValueError("random_seed must be a nonnegative integer or None")
    if sigma_t == 0:
        return np.zeros(num_samples, dtype=np.float64)
    realization = np.random.default_rng(random_seed).standard_normal(num_samples)
    with np.errstate(over="ignore"):
        realization *= sigma_t
    if not np.isfinite(realization).all():
        raise ValueError("timing errors exceed floating-point range")
    return realization


def apply_jitter_to_time_axis(time_axis: np.ndarray, jitter: np.ndarray) -> np.ndarray:
    """Add timing errors while preserving nominal sample indices."""
    time_axis = np.asarray(time_axis, dtype=np.float64)
    jitter = np.asarray(jitter, dtype=np.float64)
    if time_axis.ndim != 1 or time_axis.shape != jitter.shape or not time_axis.size:
        raise ValueError("time_axis and jitter must be nonempty 1D arrays of the same shape")
    with np.errstate(over="ignore", invalid="ignore"):
        jittered_time_axis = time_axis + jitter
    if not np.isfinite(jittered_time_axis).all():
        raise ValueError("timestamps and timing errors must have a finite sum")
    return jittered_time_axis


def generate_jittered_time_axis(
    num_samples: int, fs: float, sigma_t: float, random_seed: int | None = 42
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Return nominal times, Gaussian timing errors and actual times."""
    time_axis = generate_time_axis(num_samples, fs)
    jitter = generate_jitter(num_samples, sigma_t, random_seed=random_seed)
    return time_axis, jitter, apply_jitter_to_time_axis(time_axis, jitter)
