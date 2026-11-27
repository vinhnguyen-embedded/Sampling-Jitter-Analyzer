"""WAV boundary. Float exports preserve amplitude without peak normalization."""

from pathlib import Path

import numpy as np
from scipy.io import wavfile

from src.audio_processing import load_audio
from services.export import atomic_output

MAX_AUDIO_FRAMES = 3_000_000
MAX_AUDIO_VALUES = 6_000_000


def read_wav(path):
    path = Path(path)
    if not path.is_file() or path.stat().st_size > 50_000_000:
        raise ValueError("Cần một tệp WAV có dung lượng tối đa 50 MB.")
    fs, samples = load_audio(path)
    if not 2 <= len(samples) <= MAX_AUDIO_FRAMES or samples.size > MAX_AUDIO_VALUES:
        raise ValueError("WAV cần ít nhất 2 frame, tối đa 3 triệu frame và 6 triệu giá trị kênh.")
    if not np.isfinite(samples).all():
        raise ValueError("WAV chứa giá trị không hữu hạn.")
    if fs <= 0 or (samples.ndim == 2 and not 1 <= samples.shape[1] <= 8):
        raise ValueError("WAV cần tần số dương và tối đa 8 kênh.")
    return fs, samples


def write_float_wav(path, fs, samples, cancel=lambda: None):
    with np.errstate(over="ignore"):
        data = np.asarray(samples, dtype=np.float32)
    if not np.isfinite(data).all():
        raise ValueError("Biên độ vượt miền WAV float32.")
    with atomic_output(path, cancel) as temporary:
        wavfile.write(temporary, int(fs), data)
