"""Adapt sine DSP results to the application contract."""

from dataclasses import replace

import numpy as np

from application.models import SineConfig, SineResult
from src import apply_jitter_to_sine, calculate_rms, calculate_snr, calculate_theoretical_jitter_snr
from src.sine_processing import has_representative_sine_phase, is_small_jitter


def simulate_sine(config: SineConfig) -> SineResult:
    """Run one sine simulation and report the seed used to reproduce it."""
    if config.seed is None:
        config = replace(config, seed=np.random.SeedSequence().entropy)
    samples = apply_jitter_to_sine(
        frequency=config.frequency_hz,
        fs=config.sample_rate_hz,
        duration=config.duration_s,
        sigma_t=config.sigma_s,
        amplitude=config.amplitude,
        phase=config.phase_rad,
        random_seed=config.seed,
    )
    ideal = samples["sine_ideal"]
    jittered = samples["sine_jittered"]
    delta_t = samples["jitter"]
    t_jittered = samples["jittered_time_axis"]
    snr_db, error = calculate_snr(ideal, jittered)
    sigma_ratio = float(config.sigma_s) * float(config.sample_rate_hz)
    reordered = bool(np.any(t_jittered[1:] <= t_jittered[:-1]))
    jitter_peak = float(np.max(np.abs(delta_t)))
    if jitter_peak:
        scaled_jitter = delta_t / jitter_peak
        measured_mean = float(np.mean(scaled_jitter)) * jitter_peak
        measured_sigma = float(np.std(scaled_jitter)) * jitter_peak
    else:
        measured_mean = measured_sigma = 0.0

    warnings = []
    if sigma_ratio > 0.1:
        warnings.append("σₜ/Tₛ vượt 10%, mức jitter dùng để minh họa.")
    if reordered:
        warnings.append("Thời điểm lấy mẫu thực không tăng nghiêm ngặt. Mô hình minh họa giữ nguyên thứ tự chỉ số mẫu.")

    theoretical_snr_db = float("nan")
    theory_valid = False
    if not np.isnan(snr_db):
        theoretical_snr_db = calculate_theoretical_jitter_snr(config.frequency_hz, config.sigma_s)
        theory_valid = True
        if config.sigma_s != 0:
            if not is_small_jitter(config.frequency_hz, config.sigma_s):
                theory_valid = False
                warnings.append("Sai lệch pha RMS từ 0,3 rad trở lên, vượt vùng xấp xỉ SNR.")
            if not has_representative_sine_phase(
                config.frequency_hz, config.sample_rate_hz, ideal.size
            ):
                theory_valid = False
                warnings.append("Độ phủ pha của các mẫu chưa đủ để dùng xấp xỉ SNR.")

    return SineResult(
        config=config,
        t_ideal=samples["time_axis"],
        delta_t=delta_t,
        t_jittered=t_jittered,
        ideal=ideal,
        jittered=jittered,
        error=error,
        error_rms=calculate_rms(error),
        snr_db=snr_db,
        theoretical_snr_db=theoretical_snr_db,
        theory_valid=theory_valid,
        measured_mean_s=measured_mean,
        measured_sigma_s=measured_sigma,
        sigma_over_sample_period=sigma_ratio,
        timestamps_reordered=reordered,
        warnings=tuple(warnings),
    )
