# src/sine_processing.py

import numpy as np

from src.jitter import generate_jittered_time_axis


def generate_sine_signal(
    frequency: float,
    fs: float,
    duration: float,
    amplitude: float = 1.0,
    phase: float = 0.0
) -> tuple[np.ndarray, np.ndarray]:
    """
    Tạo tín hiệu sin lý tưởng.

    Công thức:
        x(t) = A * sin(2*pi*f*t + phase)

    Parameters
    ----------
    frequency : float
        Tần số tín hiệu sin (Hz).

    fs : float
        Tần số lấy mẫu (Hz).

    duration : float
        Thời gian tín hiệu (giây).

    amplitude : float
        Biên độ tín hiệu sin.

    phase : float
        Pha ban đầu, đơn vị radian.

    Returns
    -------
    time_axis : np.ndarray
        Trục thời gian lý tưởng.

    sine_signal : np.ndarray
        Tín hiệu sin lý tưởng.
    """

    if frequency <= 0:
        raise ValueError("frequency must be > 0")

    if fs <= 0:
        raise ValueError("fs must be > 0")

    if duration <= 0:
        raise ValueError("duration must be > 0")

    if amplitude < 0:
        raise ValueError("amplitude must be >= 0")

    # Kiểm tra Nyquist
    if frequency >= fs / 2:
        raise ValueError(
            "frequency must be smaller than fs/2 "
            "to satisfy the Nyquist sampling condition"
        )

    num_samples = int(fs * duration)

    if num_samples <= 0:
        raise ValueError("Number of samples must be > 0")

    time_axis = np.arange(num_samples) / fs

    sine_signal = amplitude * np.sin(
        2 * np.pi * frequency * time_axis + phase
    )

    return time_axis, sine_signal


def evaluate_sine_at_time(
    time_axis: np.ndarray,
    frequency: float,
    amplitude: float = 1.0,
    phase: float = 0.0
) -> np.ndarray:
    """
    Tính giá trị tín hiệu sin tại các thời điểm bất kỳ.

    Hàm này rất quan trọng khi Sampling Jitter làm
    thời điểm lấy mẫu thay đổi.

    Công thức:
        x(t) = A * sin(2*pi*f*t + phase)
    """

    if frequency <= 0:
        raise ValueError("frequency must be > 0")

    if amplitude < 0:
        raise ValueError("amplitude must be >= 0")

    return amplitude * np.sin(
        2 * np.pi * frequency * time_axis + phase
    )


def apply_jitter_to_sine(
    frequency: float,
    fs: float,
    duration: float,
    sigma_t: float,
    amplitude: float = 1.0,
    phase: float = 0.0,
    random_seed: int | None = None
) -> dict:
    """
    Tạo tín hiệu sin lý tưởng và tín hiệu sin có Sampling Jitter.

    Quy trình:

        1. Tạo thời gian lý tưởng:
               t[n] = n / fs

        2. Sinh Gaussian Jitter:
               delta[n] ~ N(0, sigma_t^2)

        3. Tạo thời điểm lấy mẫu bị jitter:
               t_jitter[n] = t[n] + delta[n]

        4. Tính:
               x_ideal[n]
               x_jittered[n]

    Parameters
    ----------
    frequency : float
        Tần số tín hiệu sin (Hz).

    fs : float
        Tần số lấy mẫu (Hz).

    duration : float
        Thời gian tín hiệu (giây).

    sigma_t : float
        Độ lệch chuẩn Sampling Jitter (giây).

    amplitude : float
        Biên độ tín hiệu.

    phase : float
        Pha ban đầu (radian).

    random_seed : int | None
        Seed để tái lập kết quả khi debug.

    Returns
    -------
    dict
        Bao gồm:

        time_axis
        jitter
        jittered_time_axis
        sine_ideal
        sine_jittered
    """

    if frequency <= 0:
        raise ValueError("frequency must be > 0")

    if fs <= 0:
        raise ValueError("fs must be > 0")

    if duration <= 0:
        raise ValueError("duration must be > 0")

    if sigma_t < 0:
        raise ValueError("sigma_t must be >= 0")

    if amplitude < 0:
        raise ValueError("amplitude must be >= 0")

    # Tránh aliasing
    if frequency >= fs / 2:
        raise ValueError(
            "frequency must be smaller than fs/2 "
            "to satisfy the Nyquist sampling condition"
        )

    num_samples = int(fs * duration)

    if num_samples <= 0:
        raise ValueError("Number of samples must be > 0")

    # Dùng hàm chung từ jitter.py
    time_axis, jitter, jittered_time_axis = (
        generate_jittered_time_axis(
            num_samples=num_samples,
            fs=fs,
            sigma_t=sigma_t,
            random_seed=random_seed
        )
    )

    # Tín hiệu sin lý tưởng
    sine_ideal = evaluate_sine_at_time(
        time_axis=time_axis,
        frequency=frequency,
        amplitude=amplitude,
        phase=phase
    )

    # Tín hiệu sin lấy mẫu tại thời điểm bị jitter
    sine_jittered = evaluate_sine_at_time(
        time_axis=jittered_time_axis,
        frequency=frequency,
        amplitude=amplitude,
        phase=phase
    )

    return {
        "time_axis": time_axis,
        "jitter": jitter,
        "jittered_time_axis": jittered_time_axis,
        "sine_ideal": sine_ideal,
        "sine_jittered": sine_jittered
    }


def calculate_theoretical_jitter_snr(
    frequency: float,
    sigma_t: float
) -> float:
    """
    Tính SNR lý thuyết do Sampling Jitter
    đối với tín hiệu sin.

    Công thức:

        SNR_jitter =
        -20 * log10(2*pi*f*sigma_t)

    Parameters
    ----------
    frequency : float
        Tần số tín hiệu sin (Hz).

    sigma_t : float
        Độ lệch chuẩn jitter (giây).

    Returns
    -------
    float
        SNR lý thuyết (dB).
    """

    if frequency <= 0:
        raise ValueError("frequency must be > 0")

    if sigma_t < 0:
        raise ValueError("sigma_t must be >= 0")

    # Không jitter -> không có noise do jitter
    if sigma_t == 0:
        return float("inf")

    return float(
        -20 * np.log10(
            2 * np.pi * frequency * sigma_t
        )
    )