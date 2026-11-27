"""Typed sine simulation inputs and outputs. Time quantities are in seconds."""

from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray


@dataclass(frozen=True)
class SineConfig:
    frequency_hz: float = 1_000.0
    sample_rate_hz: float = 48_000.0
    duration_s: float = 1.0
    sigma_s: float = 10e-6
    amplitude: float = 1.0
    phase_rad: float = 0.0
    seed: int | None = 42


@dataclass(frozen=True)
class SineResult:
    """Treat the returned arrays as read-only."""

    config: SineConfig
    t_ideal: NDArray[np.float64]
    delta_t: NDArray[np.float64]
    t_jittered: NDArray[np.float64]
    ideal: NDArray[np.float64]
    jittered: NDArray[np.float64]
    error: NDArray[np.float64]
    error_rms: float
    snr_db: float
    theoretical_snr_db: float
    theory_valid: bool
    measured_mean_s: float
    measured_sigma_s: float
    sigma_over_sample_period: float
    timestamps_reordered: bool
    warnings: tuple[str, ...]

    @property
    def sample_rate_hz(self) -> float:
        return self.config.sample_rate_hz
