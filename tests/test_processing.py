# tests/test_processing.py

import sys
from pathlib import Path

import numpy as np


# ============================================================
# THIẾT LẬP ĐƯỜNG DẪN PROJECT
# ============================================================

# File hiện tại:
# project/tests/test_processing.py
#
# parents[1] chính là thư mục gốc project.
PROJECT_ROOT = Path(__file__).resolve().parents[1]

# Thêm thư mục project vào Python path
# để có thể import package src.
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


# ============================================================
# IMPORT CÁC HÀM CẦN TEST
# ============================================================

from src import (
    generate_jitter,
    calculate_error,
    calculate_signal_power,
    calculate_snr,
    apply_jitter_to_sine,
    calculate_theoretical_jitter_snr,
    load_audio,
    get_audio_info,
    apply_jitter_to_audio,
)


# ============================================================
# TEST 1: GAUSSIAN JITTER
# ============================================================

def test_jitter():

    print("\n" + "=" * 60)
    print("TEST 1 - GAUSSIAN JITTER")
    print("=" * 60)

    num_samples = 100_000

    # 10 ns
    sigma_t = 10e-9

    jitter = generate_jitter(
        num_samples=num_samples,
        sigma_t=sigma_t,
        random_seed=42
    )

    mean_jitter = np.mean(jitter)
    std_jitter = np.std(jitter)

    print(f"Số mẫu             : {len(jitter)}")
    print(f"Mean jitter         : {mean_jitter:.6e} s")
    print(f"Std jitter thực tế  : {std_jitter:.6e} s")
    print(f"Sigma yêu cầu       : {sigma_t:.6e} s")

    # Kiểm tra số mẫu
    assert len(jitter) == num_samples

    # Gaussian có mean xấp xỉ 0
    assert abs(mean_jitter) < sigma_t * 0.05

    # Độ lệch chuẩn thực tế phải gần sigma_t
    assert np.isclose(
        std_jitter,
        sigma_t,
        rtol=0.05
    )

    print("KẾT QUẢ: PASS")


# ============================================================
# TEST 2: ERROR VÀ SNR
# ============================================================

def test_snr():

    print("\n" + "=" * 60)
    print("TEST 2 - ERROR VÀ SNR")
    print("=" * 60)

    # Dữ liệu giả đơn giản để kiểm tra công thức.
    x_ideal = np.array([
        1.0,
        0.5,
        -0.5,
        -1.0
    ])

    x_jittered = np.array([
        0.95,
        0.48,
        -0.52,
        -0.96
    ])

    error = calculate_error(
        x_ideal,
        x_jittered
    )

    signal_power = calculate_signal_power(
        x_ideal
    )

    error_power = calculate_signal_power(
        error
    )

    snr_db, error_from_snr = calculate_snr(
        x_ideal,
        x_jittered
    )

    print("x_ideal:")
    print(x_ideal)

    print("\nx_jittered:")
    print(x_jittered)

    print("\nerror:")
    print(error)

    print(f"\nSignal power : {signal_power:.6f}")
    print(f"Error power  : {error_power:.6f}")
    print(f"SNR          : {snr_db:.3f} dB")

    # Kiểm tra công thức:
    # e[n] = x_jitter[n] - x_ideal[n]
    assert np.allclose(
        error,
        x_jittered - x_ideal
    )

    # Error được calculate_snr trả về
    # phải giống error tính riêng.
    assert np.allclose(
        error,
        error_from_snr
    )

    assert signal_power > 0
    assert error_power > 0

    print("KẾT QUẢ: PASS")


# ============================================================
# TEST 3: MÔ PHỎNG SINE + JITTER
# ============================================================

def test_sine():

    print("\n" + "=" * 60)
    print("TEST 3 - SINE SIGNAL + SAMPLING JITTER")
    print("=" * 60)

    frequency = 1000       # 1 kHz
    fs = 20_000            # 20 kHz
    duration = 1.0         # 1 giây
    amplitude = 1.0

    # 1 microsecond
    sigma_t = 1e-6

    result = apply_jitter_to_sine(
        frequency=frequency,
        fs=fs,
        duration=duration,
        sigma_t=sigma_t,
        amplitude=amplitude,
        random_seed=42
    )

    time_axis = result["time_axis"]
    jitter = result["jitter"]

    x_ideal = result["sine_ideal"]
    x_jittered = result["sine_jittered"]

    snr_sim, error = calculate_snr(
        x_ideal,
        x_jittered
    )

    snr_theory = calculate_theoretical_jitter_snr(
        frequency=frequency,
        sigma_t=sigma_t
    )

    print(f"Frequency             : {frequency} Hz")
    print(f"Sampling frequency    : {fs} Hz")
    print(f"Duration              : {duration} s")
    print(f"Sigma jitter          : {sigma_t:.6e} s")

    print(f"\nSố mẫu                : {len(x_ideal)}")

    print(
        f"Mean jitter           : "
        f"{np.mean(jitter):.6e} s"
    )

    print(
        f"Std jitter            : "
        f"{np.std(jitter):.6e} s"
    )

    print(
        f"Max |error|           : "
        f"{np.max(np.abs(error)):.6e}"
    )

    print(
        f"\nSNR mô phỏng          : "
        f"{snr_sim:.3f} dB"
    )

    print(
        f"SNR lý thuyết         : "
        f"{snr_theory:.3f} dB"
    )

    difference = abs(
        snr_sim - snr_theory
    )

    print(
        f"Sai lệch              : "
        f"{difference:.3f} dB"
    )

    # Kiểm tra kích thước
    expected_samples = int(fs * duration)

    assert len(time_axis) == expected_samples
    assert len(x_ideal) == expected_samples
    assert len(x_jittered) == expected_samples
    assert len(error) == expected_samples

    # SNR mô phỏng phải gần SNR lý thuyết.
    # Cho tolerance 1 dB để tránh phụ thuộc
    # quá mạnh vào dữ liệu random.
    assert difference < 1.0

    print("KẾT QUẢ: PASS")


# ============================================================
# TEST 4: TRƯỜNG HỢP KHÔNG CÓ JITTER
# ============================================================

def test_zero_jitter():

    print("\n" + "=" * 60)
    print("TEST 4 - ZERO JITTER")
    print("=" * 60)

    result = apply_jitter_to_sine(
        frequency=1000,
        fs=20_000,
        duration=0.1,
        sigma_t=0.0,
        amplitude=1.0,
        random_seed=42
    )

    x_ideal = result["sine_ideal"]
    x_jittered = result["sine_jittered"]

    snr_db, error = calculate_snr(
        x_ideal,
        x_jittered
    )

    max_error = np.max(
        np.abs(error)
    )

    print(f"Max |error| : {max_error}")
    print(f"SNR         : {snr_db} dB")

    # Không jitter thì hai tín hiệu phải giống nhau.
    assert np.allclose(
        x_ideal,
        x_jittered
    )

    assert np.allclose(
        error,
        0
    )

    assert np.isinf(
        snr_db
    )

    print("KẾT QUẢ: PASS")


# ============================================================
# TEST 5: AUDIO
# ============================================================

def test_audio():

    print("\n" + "=" * 60)
    print("TEST 5 - AUDIO + SAMPLING JITTER")
    print("=" * 60)

    # File audio dùng để test.
    audio_path = (
        PROJECT_ROOT
        / "data"
        / "audio"
        / "sample.wav"
    )

    # Nếu chưa có audio thì không làm project crash.
    if not audio_path.exists():

        print(
            "CHƯA TEST AUDIO:"
            "\nKhông tìm thấy:"
        )

        print(audio_path)

        print(
            "\nHãy đặt file WAV tại:"
            "\ndata/audio/sample.wav"
        )

        return

    # --------------------------------------------------------
    # ĐỌC AUDIO
    # --------------------------------------------------------

    fs, audio = load_audio(
        audio_path,
        mono=False
    )

    info = get_audio_info(
        audio,
        fs
    )

    print("Thông tin audio:")

    print(
        f"Sampling rate : "
        f"{info['sample_rate']} Hz"
    )

    print(
        f"Số mẫu       : "
        f"{info['num_samples']}"
    )

    print(
        f"Thời lượng   : "
        f"{info['duration']:.3f} s"
    )

    print(
        f"Số channel   : "
        f"{info['channels']}"
    )

    print(
        f"Amplitude min: "
        f"{info['min_amplitude']:.6f}"
    )

    print(
        f"Amplitude max: "
        f"{info['max_amplitude']:.6f}"
    )

    # --------------------------------------------------------
    # ÁP DỤNG JITTER
    # --------------------------------------------------------

    # 100 ns
    sigma_t = 100e-9

    result = apply_jitter_to_audio(
        audio=audio,
        fs=fs,
        sigma_t=sigma_t,
        random_seed=42
    )

    x_ideal = result["audio_ideal"]
    x_jittered = result["audio_jittered"]

    jitter = result["jitter"]

    # --------------------------------------------------------
    # TÍNH SNR
    # --------------------------------------------------------

    snr_db, error = calculate_snr(
        x_ideal,
        x_jittered
    )

    print(
        f"\nSigma jitter : "
        f"{sigma_t:.6e} s"
    )

    print(
        f"Mean jitter  : "
        f"{np.mean(jitter):.6e} s"
    )

    print(
        f"Std jitter   : "
        f"{np.std(jitter):.6e} s"
    )

    print(
        f"Max |error|  : "
        f"{np.max(np.abs(error)):.6e}"
    )

    print(
        f"SNR audio    : "
        f"{snr_db:.3f} dB"
    )

    # --------------------------------------------------------
    # KIỂM TRA
    # --------------------------------------------------------

    assert x_ideal.shape == x_jittered.shape

    assert error.shape == x_ideal.shape

    assert np.isfinite(
        snr_db
    )

    print("KẾT QUẢ: PASS")


# ============================================================
# CHẠY TẤT CẢ TEST
# ============================================================

def run_all_tests():

    print("\n")
    print("#" * 60)
    print("SAMPLING JITTER PROJECT - CORE TEST")
    print("#" * 60)

    test_jitter()

    test_snr()

    test_sine()

    test_zero_jitter()

    test_audio()

    print("\n")
    print("#" * 60)
    print("HOÀN THÀNH TẤT CẢ TEST")
    print("#" * 60)


if __name__ == "__main__":
    run_all_tests()