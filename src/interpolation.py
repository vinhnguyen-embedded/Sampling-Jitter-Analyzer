"""Reconstruction on a uniform source grid with constant endpoint extension."""

import numpy as np


def reconstruct(audio, positions, *, method="linear", cancel=lambda: None):
    """Evaluate at fractional sample indices, preserving query order and channels.

    Lanczos uses a normalized 32-tap sinc kernel with radius 16. Indices
    beyond the recording are extended with endpoint values.
    """
    audio = np.asarray(audio, dtype=np.float64)
    positions = np.asarray(positions, dtype=np.float64)
    if audio.ndim not in (1, 2) or not audio.size or not np.isfinite(audio).all():
        raise ValueError("Nguồn nội suy phải là mảng mono hoặc đa kênh hữu hạn.")
    if positions.ndim != 1 or not np.isfinite(positions).all():
        raise ValueError("Vị trí nội suy phải là mảng 1D hữu hạn.")
    if method not in ("linear", "lanczos"):
        raise ValueError("Phương pháp nội suy không hợp lệ.")
    source = audio[:, None] if audio.ndim == 1 else audio
    output = np.empty((len(positions), source.shape[1]))
    if method == "linear":
        grid = np.arange(len(source), dtype=np.float64)
        for start in range(0, len(positions), 65536):
            cancel()
            region = slice(start, start + 65536)
            for index, channel in enumerate(source.T):
                output[region, index] = np.interp(positions[region], grid, channel)
        return output[:, 0] if audio.ndim == 1 else output
    radius = 16
    offsets = np.arange(1 - radius, radius + 1)
    signs = np.where(offsets % 2 == 0, 1., -1.)
    center = radius - 1
    for start in range(0, len(positions), 4096):
        cancel()
        stop = start + 4096
        query = np.clip(positions[start:stop], -radius, len(audio) - 1 + radius)
        left = np.floor(query).astype(np.int64)
        phase = query - left
        distance = phase[:, None] - offsets
        window = np.sinc(distance / radius)
        # sin(π(phase - offset)) = (-1)**offset * sin(π*phase).
        # Evaluate the center separately for the removable singularity at zero.
        distance[:, center] = 1
        weights = np.sin(np.pi * phase)[:, None] * signs / (np.pi * distance)
        weights[:, center] = np.sinc(phase)
        weights[phase == 0, -1] = 0
        weights *= window
        indices = left[:, None] + offsets
        weights /= weights.sum(axis=1, keepdims=True)
        samples = source[indices.clip(0, len(audio) - 1)]
        output[start:stop] = np.einsum("ij,ijk->ik", weights, samples)
    return output[:, 0] if audio.ndim == 1 else output
