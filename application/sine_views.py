"""Plot data preparation for sine pages."""

import numpy as np

from application.sine_controller import simulate_sine
from src import evaluate_sine_at_time, sweep_sine_snr
from src.spectrum import amplitude_spectrum


def capture_sine(config, periods):
    result = simulate_sine(config)
    end = min(periods / config.frequency_hz, result.t_ideal[-1])
    count = max(2, int(np.searchsorted(result.t_ideal, end, side="right")))
    actual = result.t_jittered[:count]
    nominal = result.t_ideal[:count]
    reference_t = np.linspace(min(nominal[0], actual.min()), max(nominal[-1], actual.max()), 1200)
    reference = evaluate_sine_at_time(reference_t, config.frequency_hz, config.amplitude, config.phase_rad)
    return result, count, reference_t, reference


def marker_indices(count):
    """Limit displayed markers while retaining the full viewport and arrays."""
    return np.arange(0, count, max(1, int(np.ceil(count / 1400))))


def sine_detail(result, kind, check):
    config = result.config
    if kind == "Phổ":
        spectra = []
        for samples in (result.ideal, result.jittered, result.error):
            check()
            spectra.append(amplitude_spectrum(samples, result.sample_rate_hz))
        return spectra
    if kind == "Quét SNR":
        sigmas = np.unique(np.r_[np.geomspace(1e-8, 1e-4, 17), config.sigma_s])
        # Each point is cancellable and uses the same realization.
        parts = []
        for sigma in sigmas:
            check()
            parts.append(sweep_sine_snr(config.frequency_hz, config.sample_rate_hz,
                                        config.duration_s, [sigma], config.amplitude,
                                        config.phase_rad, config.seed))
        return {key: np.concatenate([part[key] for part in parts]) for key in parts[0]}
    bins, edges = np.histogram(result.delta_t * 1e6, bins=48)
    return (edges[1:] + edges[:-1]) / 2, bins
