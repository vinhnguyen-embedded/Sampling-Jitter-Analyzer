# src/jitter.py

import numpy as np


def generate_time_axis(num_samples: int, fs: float) -> np.ndarray:
    """
    Tạo trục thời gian lý tưởng cho num_samples mẫu.

    Parameters
    ----------
    num_samples : int
        Số lượng mẫu.
    fs : float
        Tần số lấy mẫu (Hz).

    Returns
    -------
    np.ndarray
        Mảng thời gian lý tưởng t[n] = n / fs.
    """
    if num_samples <= 0:
        raise ValueError("num_samples must be > 0")
    if fs <= 0:
        raise ValueError("fs must be > 0")

    return np.arange(num_samples) / fs


def generate_jitter(num_samples: int, sigma_t: float, random_seed: int | None = None) -> np.ndarray:
    """
    Sinh sampling jitter Gaussian: delta[n] ~ N(0, sigma_t^2)

    Parameters
    ----------
    num_samples : int
        Số lượng mẫu cần sinh jitter.
    sigma_t : float
        Độ lệch chuẩn của jitter, đơn vị giây.
    random_seed : int | None
        Seed để tái lập kết quả khi debug.

    Returns
    -------
    np.ndarray
        Mảng jitter delta[n], đơn vị giây.
    """
    if num_samples <= 0:
        raise ValueError("num_samples must be > 0")
    if sigma_t < 0:
        raise ValueError("sigma_t must be >= 0")

    rng = np.random.default_rng(random_seed)
    return rng.normal(loc=0.0, scale=sigma_t, size=num_samples)


def apply_jitter_to_time_axis(time_axis: np.ndarray, jitter: np.ndarray) -> np.ndarray:
    """
    Tạo trục thời gian mới sau khi cộng jitter:
    t_jittered[n] = t_ideal[n] + delta[n]

    Parameters
    ----------
    time_axis : np.ndarray
        Trục thời gian lý tưởng.
    jitter : np.ndarray
        Mảng jitter cùng kích thước.

    Returns
    -------
    np.ndarray
        Trục thời gian có jitter.
    """
    if len(time_axis) != len(jitter):
        raise ValueError("time_axis and jitter must have the same length")

    return time_axis + jitter


def generate_jittered_time_axis(
    num_samples: int,
    fs: float,
    sigma_t: float,
    random_seed: int | None = None
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """
    Hàm tiện lợi: tạo luôn
    - time_axis lý tưởng
    - jitter
    - time_axis có jitter

    Returns
    -------
    tuple[np.ndarray, np.ndarray, np.ndarray]
        (time_axis, jitter, jittered_time_axis)
    """
    time_axis = generate_time_axis(num_samples, fs)
    jitter = generate_jitter(num_samples, sigma_t, random_seed=random_seed)
    jittered_time_axis = apply_jitter_to_time_axis(time_axis, jitter)

    return time_axis, jitter, jittered_time_axis