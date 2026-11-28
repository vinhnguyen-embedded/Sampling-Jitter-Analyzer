"""Audio simulation and derivations. Arrays remain on the nominal sample grid."""

from dataclasses import dataclass
from pathlib import Path

import numpy as np

from services.audio_io import read_wav
from src.interpolation import reconstruct
from src.jitter import apply_jitter_to_time_axis, generate_jitter, generate_jittered_time_axis
from src.signal_generator import TONES, test_signal
from src.snr import calculate_rms, calculate_snr
from src.spectrum import power_density, spectrogram


@dataclass(frozen=True)
class AudioConfig:
    source: str = "tone5"
    path: Path | None = None
    sigma_s: float = 10e-6
    method: str = "lanczos"
    seed: int = 42


@dataclass(frozen=True)
class AudioResult:
    config: AudioConfig
    fs: int
    t: np.ndarray
    delta_t: np.ndarray
    t_jittered: np.ndarray
    ideal: np.ndarray
    jittered: np.ndarray
    error: np.ndarray
    snr_db: float
    rms: float
    mean_s: float
    measured_sigma_s: float
    warnings: tuple[str, ...]

    @property
    def channels(self):
        return self.ideal.shape[1] if self.ideal.ndim == 2 else 1


def _evaluate(config, source, fs, t, tj, cancel):
    if config.path is None:
        return test_signal(config.source, tj, fs, len(t) / fs)
    return reconstruct(source, tj * fs, method=config.method, cancel=cancel)


def simulate_audio(config: AudioConfig, cancel=lambda: None) -> AudioResult:
    fs, source = read_wav(config.path) if config.path is not None else (48_000, None)
    count = len(source) if source is not None else fs * 4
    t, delta, tj = generate_jittered_time_axis(count, fs, config.sigma_s, config.seed)
    cancel()
    ideal = source if source is not None else test_signal(config.source, t, fs, count / fs)
    jittered = ideal.copy() if config.sigma_s == 0 else _evaluate(config, ideal, fs, t, tj, cancel)
    snr, error = calculate_snr(ideal, jittered)
    warnings = []
    if config.sigma_s * fs > 0.1:
        warnings.append("σₜ/Tₛ trên 10% · mức minh họa.")
    if np.any(tj[1:] <= tj[:-1]):
        warnings.append("Có timestamp bị đảo · giữ nguyên chỉ số mẫu.")
    if source is not None and config.sigma_s:
        margin = 16 if config.method == "lanczos" else 0
        edges = np.count_nonzero((tj * fs < margin) | (tj * fs > count - 1 - margin))
        warnings.append(f"Mở rộng đầu mút · {edges:,} frame gần hoặc ngoài biên.")
    return AudioResult(config, fs, t, delta, tj, ideal, jittered, error, snr,
                       calculate_rms(error), float(delta.mean()), float(delta.std()), tuple(warnings))


def audio_sweep(result, cancel):
    sigmas = np.unique(np.r_[np.geomspace(1e-8, 1e-4, 9), result.config.sigma_s])
    realization = generate_jitter(len(result.t), 1, result.config.seed)
    values = []
    for sigma in sigmas:
        cancel()
        if sigma == result.config.sigma_s:
            values.append(result.snr_db)
            continue
        tj = apply_jitter_to_time_axis(result.t, sigma * realization)
        y = _evaluate(result.config, result.ideal, result.fs, result.t, tj, cancel)
        values.append(calculate_snr(result.ideal, y)[0])
    return sigmas, np.array(values)


def channel_samples(result, channel):
    return tuple(x if x.ndim == 1 else x[:, channel] for x in
                 (result.ideal, result.jittered, result.error))


def audio_detail(result, channel, kind, cancel):
    np_arrays = channel_samples(result, channel)
    output = []
    for samples in np_arrays[:2] if kind == "stft" else np_arrays:
        cancel()
        output.append(spectrogram(samples, result.fs) if kind == "stft" else power_density(samples, result.fs))
    return output


def minmax_envelope(t, samples, max_bins=1800):
    if len(t) <= max_bins * 2:
        return t, samples
    size = int(np.ceil(len(t) / max_bins))
    starts = np.arange(0, len(t), size)
    return np.repeat(t[starts], 2), np.column_stack(
        [np.minimum.reduceat(samples, starts), np.maximum.reduceat(samples, starts)]
    ).ravel()


def initial_selection(result):
    """Choose active waveform frames and a useful zoom for analytic tones."""
    fs, source = result.fs, result.config.source
    if result.config.path is None:
        start = min(.04, len(result.t) / fs)
        width = 8 / TONES[source] if source in TONES else .012
        return start, min(start + width, len(result.t) / fs)
    x = result.ideal
    block = max(1, fs // 25)
    starts = np.arange(0, len(x), block)
    channel = x if x.ndim == 1 else x[:, 0]
    peaks = np.maximum(np.maximum.reduceat(channel, starts), -np.minimum.reduceat(channel, starts))
    active = np.flatnonzero(peaks >= max(1e-10, peaks.max() * .15))
    first = int(starts[active[0]]) if active.size else 0
    return first / fs, min(len(x), first + block) / fs
