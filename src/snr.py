# src/snr.py

import numpy as np


def calculate_error(signal_ideal: np.ndarray, signal_jittered: np.ndarray) -> np.ndarray:
    """
    Tính sai số giữa tín hiệu có jitter và tín hiệu lý tưởng:
    e[n] = x_jittered[n] - x_ideal[n]

    Parameters
    ----------
    signal_ideal : np.ndarray
        Tín hiệu lý tưởng.
    signal_jittered : np.ndarray
        Tín hiệu sau khi bị jitter.

    Returns
    -------
    np.ndarray
        Tín hiệu sai số e[n].
    """
    if len(signal_ideal) != len(signal_jittered):
        raise ValueError("signal_ideal and signal_jittered must have the same length")

    return signal_jittered - signal_ideal


def calculate_signal_power(signal: np.ndarray) -> float:
    """
    Tính công suất trung bình của tín hiệu:
    P = (1/N) * sum(signal[n]^2)

    Parameters
    ----------
    signal : np.ndarray
        Tín hiệu đầu vào.

    Returns
    -------
    float
        Công suất trung bình.
    """
    if len(signal) == 0:
        raise ValueError("signal must not be empty")

    signal = np.asarray(signal, dtype=np.float64)
    return float(np.mean(signal ** 2))


def calculate_rms(signal: np.ndarray) -> float:
    """
    Tính RMS của tín hiệu:
    rms = sqrt(mean(signal^2))
    """
    if len(signal) == 0:
        raise ValueError("signal must not be empty")

    signal = np.asarray(signal, dtype=np.float64)
    return float(np.sqrt(np.mean(signal ** 2)))


def calculate_snr_from_error(signal_ideal: np.ndarray, error_signal: np.ndarray) -> float:
    """
    Tính SNR từ tín hiệu lý tưởng và sai số:
    SNR = 10 * log10(P_signal / P_error)

    Parameters
    ----------
    signal_ideal : np.ndarray
        Tín hiệu lý tưởng.
    error_signal : np.ndarray
        Sai số e[n].

    Returns
    -------
    float
        Giá trị SNR tính theo dB.
    """
    if len(signal_ideal) != len(error_signal):
        raise ValueError("signal_ideal and error_signal must have the same length")

    signal_power = calculate_signal_power(signal_ideal)
    error_power = calculate_signal_power(error_signal)

    if signal_power <= 0:
        raise ValueError("Signal power must be > 0 to compute SNR")

    if error_power == 0:
        return float("inf")

    return float(10 * np.log10(signal_power / error_power))


def calculate_snr(signal_ideal: np.ndarray, signal_jittered: np.ndarray) -> tuple[float, np.ndarray]:
    """
    Hàm tiện lợi:
    - tự tính error
    - tự tính SNR

    Parameters
    ----------
    signal_ideal : np.ndarray
        Tín hiệu lý tưởng.
    signal_jittered : np.ndarray
        Tín hiệu có jitter.

    Returns
    -------
    tuple[float, np.ndarray]
        (snr_db, error_signal)
    """
    error_signal = calculate_error(signal_ideal, signal_jittered)
    snr_db = calculate_snr_from_error(signal_ideal, error_signal)
    return snr_db, error_signal