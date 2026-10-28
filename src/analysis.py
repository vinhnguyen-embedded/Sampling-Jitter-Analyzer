# src/analysis.py

import numpy as np

from src.snr import calculate_snr
from src.sine_processing import (
    apply_jitter_to_sine,
    calculate_theoretical_jitter_snr,
)
from src.audio_processing import apply_jitter_to_audio


def generate_sigma_values(
    sigma_min: float,
    sigma_max: float,
    num_points: int = 20,
    logarithmic: bool = True
) -> np.ndarray:
    """
    Tạo dãy giá trị sigma_t dùng để khảo sát jitter.

    Parameters
    ----------
    sigma_min : float
        Giá trị jitter nhỏ nhất, đơn vị giây.

    sigma_max : float
        Giá trị jitter lớn nhất, đơn vị giây.

    num_points : int
        Số điểm khảo sát.

    logarithmic : bool
        True:
            Chia theo thang logarithm.

        False:
            Chia tuyến tính.

    Returns
    -------
    np.ndarray
        Mảng các giá trị sigma_t.
    """

    if sigma_min <= 0:
        raise ValueError("sigma_min must be > 0")

    if sigma_max <= sigma_min:
        raise ValueError(
            "sigma_max must be greater than sigma_min"
        )

    if num_points < 2:
        raise ValueError(
            "num_points must be >= 2"
        )

    if logarithmic:

        sigma_values = np.logspace(
            np.log10(sigma_min),
            np.log10(sigma_max),
            num_points
        )

    else:

        sigma_values = np.linspace(
            sigma_min,
            sigma_max,
            num_points
        )

    return sigma_values


def sweep_sine_snr(
    frequency: float,
    fs: float,
    duration: float,
    sigma_values: np.ndarray,
    amplitude: float = 1.0,
    phase: float = 0.0,
    random_seed: int | None = 42
) -> dict:
    """
    Khảo sát SNR của tín hiệu sin theo nhiều mức jitter.

    Với mỗi sigma_t:

        1. Tạo tín hiệu sin lý tưởng
        2. Sinh Gaussian jitter
        3. Tạo tín hiệu sin bị jitter
        4. Tính SNR mô phỏng
        5. Tính SNR lý thuyết

    Parameters
    ----------
    frequency : float
        Tần số tín hiệu sin (Hz).

    fs : float
        Tần số lấy mẫu (Hz).

    duration : float
        Thời lượng tín hiệu (s).

    sigma_values : np.ndarray
        Các giá trị sigma_t cần khảo sát.

    amplitude : float
        Biên độ tín hiệu.

    phase : float
        Pha ban đầu (radian).

    random_seed : int | None
        Seed để kết quả mô phỏng có thể tái lập.

    Returns
    -------
    dict
        sigma_values
        snr_simulated
        snr_theoretical
    """

    sigma_values = np.asarray(
        sigma_values,
        dtype=np.float64
    )

    if len(sigma_values) == 0:
        raise ValueError(
            "sigma_values must not be empty"
        )

    if np.any(sigma_values <= 0):
        raise ValueError(
            "All sigma values must be > 0"
        )

    snr_simulated = []
    snr_theoretical = []

    for sigma_t in sigma_values:

        # ---------------------------------------------
        # MÔ PHỎNG SIN VỚI JITTER
        # ---------------------------------------------

        result = apply_jitter_to_sine(
            frequency=frequency,
            fs=fs,
            duration=duration,
            sigma_t=float(sigma_t),
            amplitude=amplitude,
            phase=phase,
            random_seed=random_seed
        )

        x_ideal = result["sine_ideal"]
        x_jittered = result["sine_jittered"]

        # ---------------------------------------------
        # SNR MÔ PHỎNG
        # ---------------------------------------------

        snr_sim, _ = calculate_snr(
            x_ideal,
            x_jittered
        )

        snr_simulated.append(
            snr_sim
        )

        # ---------------------------------------------
        # SNR LÝ THUYẾT
        # ---------------------------------------------

        snr_theory = (
            calculate_theoretical_jitter_snr(
                frequency=frequency,
                sigma_t=float(sigma_t)
            )
        )

        snr_theoretical.append(
            snr_theory
        )

    return {
        "sigma_values": sigma_values,
        "snr_simulated": np.asarray(
            snr_simulated,
            dtype=np.float64
        ),
        "snr_theoretical": np.asarray(
            snr_theoretical,
            dtype=np.float64
        ),
    }


def sweep_audio_snr(
    audio: np.ndarray,
    fs: int,
    sigma_values: np.ndarray,
    random_seed: int | None = 42
) -> dict:
    """
    Khảo sát SNR của tín hiệu audio theo nhiều mức jitter.

    Với mỗi sigma_t:

        1. Sinh Gaussian jitter
        2. Tạo audio bị jitter
        3. Tính error
        4. Tính SNR

    Parameters
    ----------
    audio : np.ndarray
        Audio lý tưởng.

    fs : int
        Tần số lấy mẫu của audio (Hz).

    sigma_values : np.ndarray
        Các giá trị sigma_t cần khảo sát.

    random_seed : int | None
        Seed để có thể tái lập kết quả.

    Returns
    -------
    dict
        sigma_values
        snr_values
    """

    sigma_values = np.asarray(
        sigma_values,
        dtype=np.float64
    )

    if len(audio) == 0:
        raise ValueError(
            "audio must not be empty"
        )

    if fs <= 0:
        raise ValueError(
            "fs must be > 0"
        )

    if len(sigma_values) == 0:
        raise ValueError(
            "sigma_values must not be empty"
        )

    if np.any(sigma_values <= 0):
        raise ValueError(
            "All sigma values must be > 0"
        )

    snr_values = []

    for sigma_t in sigma_values:

        # ---------------------------------------------
        # TẠO AUDIO BỊ JITTER
        # ---------------------------------------------

        result = apply_jitter_to_audio(
            audio=audio,
            fs=fs,
            sigma_t=float(sigma_t),
            random_seed=random_seed
        )

        x_ideal = result["audio_ideal"]
        x_jittered = result["audio_jittered"]

        # ---------------------------------------------
        # TÍNH SNR
        # ---------------------------------------------

        snr_db, _ = calculate_snr(
            x_ideal,
            x_jittered
        )

        snr_values.append(
            snr_db
        )

    return {
        "sigma_values": sigma_values,
        "snr_values": np.asarray(
            snr_values,
            dtype=np.float64
        ),
    }