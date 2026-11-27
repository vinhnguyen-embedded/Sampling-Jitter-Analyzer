# src/audio_processing.py

from io import BytesIO
from pathlib import Path

import numpy as np
from scipy.io import wavfile

from src.jitter import generate_jittered_time_axis


def _convert_audio_to_float(audio: np.ndarray) -> np.ndarray:
    """
    Chuyển dữ liệu audio WAV về dạng float64.

    Với PCM integer:
        Giá trị được chuẩn hóa xấp xỉ về khoảng [-1, 1].

    Với audio dạng float:
        Giữ nguyên giá trị và chuyển sang float64.
    """

    audio = np.asarray(audio)

    # Audio đã ở dạng số thực
    if np.issubdtype(audio.dtype, np.floating):
        return audio.astype(np.float64)

    # Audio dạng integer có dấu: int16, int32,...
    if np.issubdtype(audio.dtype, np.signedinteger):
        info = np.iinfo(audio.dtype)

        scale = max(abs(info.min), abs(info.max))

        return audio.astype(np.float64) / scale

    # Audio dạng integer không dấu: ví dụ uint8
    if np.issubdtype(audio.dtype, np.unsignedinteger):
        info = np.iinfo(audio.dtype)

        midpoint = (info.max + 1) / 2.0

        return (
            audio.astype(np.float64) - midpoint
        ) / midpoint

    raise TypeError(f"Unsupported audio dtype: {audio.dtype}")


def load_audio(
    source,
    mono: bool = False
) -> tuple[int, np.ndarray]:
    """
    Đọc file WAV.

    Parameters
    ----------
    source :
        Đường dẫn file WAV hoặc file được upload từ Streamlit.

    mono : bool
        Nếu True:
            Audio stereo sẽ được chuyển thành mono.

        Nếu False:
            Giữ nguyên số channel.

    Returns
    -------
    fs : int
        Tần số lấy mẫu của audio (Hz).

    audio : np.ndarray
        Tín hiệu audio đã chuyển về float64.
    """

    # Nếu source là UploadedFile của Streamlit,
    # đưa con trỏ file về đầu trước khi đọc.
    if hasattr(source, "seek"):
        source.seek(0)

    fs, audio = wavfile.read(source)

    audio = _convert_audio_to_float(audio)

    # Kiểm tra cấu trúc audio
    if audio.ndim not in (1, 2) or not audio.size or not np.isfinite(audio).all():
        raise ValueError("WAV must contain finite mono or multichannel samples")

    # Stereo -> Mono nếu được yêu cầu
    if mono and audio.ndim == 2:
        audio = np.mean(audio, axis=1)

    return fs, audio


def get_audio_info(
    audio: np.ndarray,
    fs: int
) -> dict:
    """
    Trả về một số thông tin cơ bản của audio.

    Dùng để debug hoặc hiển thị lên giao diện.
    """

    if fs <= 0:
        raise ValueError("fs must be > 0")

    if len(audio) == 0:
        raise ValueError("audio must not be empty")

    num_samples = audio.shape[0]

    duration = num_samples / fs

    if audio.ndim == 1:
        channels = 1
    else:
        channels = audio.shape[1]

    return {
        "sample_rate": fs,
        "num_samples": num_samples,
        "duration": duration,
        "channels": channels,
        "min_amplitude": float(np.min(audio)),
        "max_amplitude": float(np.max(audio)),
    }


def interpolate_audio(
    audio: np.ndarray,
    time_axis: np.ndarray,
    new_time_axis: np.ndarray
) -> np.ndarray:
    """
    Nội suy tuyến tính tín hiệu audio tại các thời điểm mới.

    Đây là bước cần thiết để tính:

        x_jitter[n] = x(nTs + delta[n])

    Parameters
    ----------
    audio : np.ndarray
        Audio lý tưởng.

    time_axis : np.ndarray
        Thời gian lấy mẫu lý tưởng.

    new_time_axis : np.ndarray
        Thời gian lấy mẫu sau jitter.

    Returns
    -------
    np.ndarray
        Audio sau khi bị Sampling Jitter.
    """

    if len(audio) != len(time_axis):
        raise ValueError(
            "audio and time_axis must have the same length"
        )

    if len(time_axis) == 0:
        raise ValueError("time_axis must not be empty")

    # Jitter có thể làm mẫu đầu tiên < 0
    # hoặc mẫu cuối vượt quá thời lượng audio.
    #
    # Ta giới hạn chúng vào miền hợp lệ.
    new_time_axis = np.clip(
        new_time_axis,
        time_axis[0],
        time_axis[-1]
    )

    # Audio mono
    if audio.ndim == 1:
        return np.interp(
            new_time_axis,
            time_axis,
            audio
        )

    # Audio stereo / nhiều channel
    if audio.ndim == 2:

        jittered_audio = np.empty_like(
            audio,
            dtype=np.float64
        )

        for channel in range(audio.shape[1]):

            jittered_audio[:, channel] = np.interp(
                new_time_axis,
                time_axis,
                audio[:, channel]
            )

        return jittered_audio

    raise ValueError("Audio must be 1D or 2D")


def apply_jitter_to_audio(
    audio: np.ndarray,
    fs: int,
    sigma_t: float,
    random_seed: int | None = 42
) -> dict:
    """
    Áp dụng Sampling Jitter lên tín hiệu audio.

    Các bước:

        1. Tạo thời gian lý tưởng
        2. Sinh Gaussian Jitter
        3. Tạo thời gian lấy mẫu bị jitter
        4. Nội suy audio tại thời điểm mới

    Parameters
    ----------
    audio : np.ndarray
        Audio lý tưởng.

    fs : int
        Sampling frequency (Hz).

    sigma_t : float
        Độ lệch chuẩn jitter, đơn vị giây.

    random_seed : int | None
        Seed dùng để tái lập kết quả khi debug.

    Returns
    -------
    dict
        Chứa:
        - time_axis
        - jitter
        - jittered_time_axis
        - audio_ideal
        - audio_jittered
    """

    audio = np.asarray(
        audio,
        dtype=np.float64
    )

    if audio.ndim not in (1, 2) or not audio.size or not np.isfinite(audio).all():
        raise ValueError("audio must be a nonempty finite mono or multichannel array")

    num_samples = audio.shape[0]

    # Gọi hàm dùng chung từ jitter.py
    time_axis, jitter, jittered_time_axis = (
        generate_jittered_time_axis(
            num_samples=num_samples,
            fs=fs,
            sigma_t=sigma_t,
            random_seed=random_seed
        )
    )

    # Nội suy để tạo audio sau jitter
    audio_jittered = audio.copy() if sigma_t == 0 else interpolate_audio(
        audio=audio,
        time_axis=time_axis,
        new_time_axis=jittered_time_axis
    )

    return {
        "time_axis": time_axis,
        "jitter": jitter,
        "jittered_time_axis": jittered_time_axis,
        "audio_ideal": audio.copy(),
        "audio_jittered": audio_jittered
    }


def audio_to_wav_bytes(
    audio: np.ndarray,
    fs: int
) -> bytes:
    """
    Chuyển audio thành dữ liệu WAV trong RAM.

    Hàm này rất hữu ích cho Streamlit:

        st.audio(wav_bytes)

    Không cần phải tạo file WAV trên ổ đĩa.
    """

    if fs <= 0:
        raise ValueError("fs must be > 0")

    audio = np.asarray(
        audio,
        dtype=np.float64
    )

    # Tránh clipping
    audio = np.clip(
        audio,
        -1.0,
        1.0
    )

    # float -> PCM int16
    audio_int16 = (
        audio * 32767
    ).astype(np.int16)

    buffer = BytesIO()

    wavfile.write(
        buffer,
        fs,
        audio_int16
    )

    return buffer.getvalue()


def save_audio(
    output_path: str | Path,
    audio: np.ndarray,
    fs: int
) -> None:
    """
    Lưu tín hiệu audio thành file WAV.

    Đây là chức năng tùy chọn.
    """

    if fs <= 0:
        raise ValueError("fs must be > 0")

    audio = np.asarray(
        audio,
        dtype=np.float64
    )

    audio = np.clip(
        audio,
        -1.0,
        1.0
    )

    audio_int16 = (
        audio * 32767
    ).astype(np.int16)

    output_path = Path(output_path)

    # Tự tạo thư mục nếu chưa tồn tại
    output_path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    wavfile.write(
        output_path,
        fs,
        audio_int16
    )
