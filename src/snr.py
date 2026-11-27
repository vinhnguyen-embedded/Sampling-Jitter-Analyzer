"""Time-domain error and power metrics for mono or time-major signals."""

from math import log10

import numpy as np


def _signal_array(signal: np.ndarray) -> np.ndarray:
    values = np.asarray(signal, dtype=np.float64)
    if values.ndim not in (1, 2) or not values.size:
        raise ValueError("signal must be a nonempty 1D or 2D array")
    if not np.isfinite(values).all():
        raise ValueError("signal must contain only finite samples")
    return values


def _error(signal_ideal: np.ndarray, signal_jittered: np.ndarray) -> np.ndarray:
    if signal_ideal.shape != signal_jittered.shape:
        raise ValueError("reference and comparison must have the same shape")
    with np.errstate(over="ignore"):
        error = signal_jittered - signal_ideal
    if not np.isfinite(error).all():
        raise ValueError("error exceeds floating-point range")
    return error


def calculate_error(signal_ideal: np.ndarray, signal_jittered: np.ndarray) -> np.ndarray:
    """Return jittered minus ideal, with identical shapes required."""
    return _error(_signal_array(signal_ideal), _signal_array(signal_jittered))


def _rms_parts(signal: np.ndarray) -> tuple[float, float]:
    peak = float(np.max(np.abs(signal)))
    if peak == 0:
        return 0.0, 0.0
    return peak, float(np.sqrt(np.mean((signal / peak) ** 2)))


def calculate_rms(signal: np.ndarray) -> float:
    """Return aggregate RMS, scaling before squaring to avoid overflow."""
    peak, relative_rms = _rms_parts(_signal_array(signal))
    return peak * relative_rms


def calculate_signal_power(signal: np.ndarray) -> float:
    """Return mean square amplitude across all samples and channels."""
    rms = calculate_rms(signal)
    return rms * rms


def _snr(signal_ideal: np.ndarray, error_signal: np.ndarray) -> float:
    signal_peak, signal_rms = _rms_parts(signal_ideal)
    if signal_peak == 0:
        return float("nan")
    error_peak, error_rms = _rms_parts(error_signal)
    if error_peak == 0:
        return float("inf")
    return 20 * (log10(signal_peak) - log10(error_peak) + log10(signal_rms / error_rms))


def calculate_snr_from_error(signal_ideal: np.ndarray, error_signal: np.ndarray) -> float:
    """Return SNR in dB given a reference and its signed residual."""
    ideal = _signal_array(signal_ideal)
    error = _signal_array(error_signal)
    if ideal.shape != error.shape:
        raise ValueError("reference and error must have the same shape")
    return _snr(ideal, error)


def calculate_snr(signal_ideal: np.ndarray, signal_jittered: np.ndarray) -> tuple[float, np.ndarray]:
    """Return SNR in dB and the signed residual."""
    ideal = _signal_array(signal_ideal)
    error = _error(ideal, _signal_array(signal_jittered))
    return _snr(ideal, error), error
