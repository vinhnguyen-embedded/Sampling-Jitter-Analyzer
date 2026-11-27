"""Phase 1 scientific and public API regression checks."""

from dataclasses import replace
from math import sqrt, tau

import numpy as np
import pytest

from application.models import SineConfig
from application.sine_controller import simulate_sine
from src import (
    apply_jitter_to_audio,
    apply_jitter_to_sine,
    apply_jitter_to_time_axis,
    calculate_error,
    calculate_rms,
    calculate_signal_power,
    calculate_snr,
    calculate_snr_from_error,
    calculate_theoretical_jitter_snr,
    evaluate_sine_at_time,
    generate_jitter,
    generate_jittered_time_axis,
    generate_sigma_values,
    generate_sine_signal,
    generate_time_axis,
    sweep_audio_snr,
    sweep_sine_snr,
)
from src.jitter import MAX_SAMPLES


def test_zero_jitter_is_exact():
    result = simulate_sine(SineConfig(sigma_s=0))
    np.testing.assert_array_equal(result.t_ideal, result.t_jittered)
    np.testing.assert_array_equal(result.ideal, result.jittered)
    np.testing.assert_array_equal(result.delta_t, 0)
    np.testing.assert_array_equal(result.error, 0)
    assert result.error_rms == result.measured_sigma_s == result.measured_mean_s == 0
    assert result.snr_db == result.theoretical_snr_db == float("inf")
    assert result.theory_valid and not result.timestamps_reordered


def test_existing_stereo_zero_jitter_is_exact():
    audio = np.array([[0.0, 0.5], [-0.25, 0.0], [0.75, -0.5]])
    original = audio.copy()
    result = apply_jitter_to_audio(audio, 48_000, 0, random_seed=42)
    np.testing.assert_array_equal(audio, original)
    np.testing.assert_array_equal(result["audio_jittered"], original)
    np.testing.assert_array_equal(result["jittered_time_axis"], result["time_axis"])
    assert calculate_snr(original, result["audio_jittered"])[0] == float("inf")


def test_gaussian_realization_is_reproducible_and_scales_with_sigma():
    count = 100_000
    sigma = 2.0**-20
    delta = generate_jitter(count, sigma, 42)
    np.testing.assert_array_equal(delta, generate_jitter(count, sigma))
    np.testing.assert_array_equal(delta * 4, generate_jitter(count, sigma * 4, 42))
    assert not np.array_equal(delta, generate_jitter(count, sigma, 43))
    # Five standard errors for the mean and the large-N standard deviation.
    assert abs(delta.mean()) < 5 * sigma / sqrt(count)
    assert abs(delta.std() - sigma) < 5 * sigma / sqrt(2 * (count - 1))


def test_controller_returns_the_actual_generated_seed():
    config = SineConfig(duration_s=0.01, seed=None)
    fresh = simulate_sine(config)
    assert isinstance(fresh.config.seed, int)
    np.testing.assert_array_equal(fresh.delta_t, simulate_sine(fresh.config).delta_t)


def test_sine_uses_analytic_values_at_both_timestamps():
    config = SineConfig(frequency_hz=1_250, duration_s=0.02, amplitude=0.4, phase_rad=0.27)
    result = simulate_sine(config)
    expected_t = np.arange(960) / 48_000
    np.testing.assert_array_equal(result.t_ideal, expected_t)
    np.testing.assert_array_equal(result.t_jittered, expected_t + result.delta_t)
    for times, samples in [(expected_t, result.ideal), (result.t_jittered, result.jittered)]:
        expected = 0.4 * np.sin(tau * 1_250 * times + 0.27)
        np.testing.assert_allclose(samples, expected, rtol=0, atol=3e-14)
    np.testing.assert_array_equal(result.error, result.jittered - result.ideal)
    assert result.error_rms == pytest.approx(np.sqrt(np.mean(result.error**2)))
    assert result.measured_mean_s == pytest.approx(np.mean(result.delta_t), abs=1e-20)
    assert result.measured_sigma_s == pytest.approx(np.std(result.delta_t), rel=1e-14)
    assert result.sigma_over_sample_period == pytest.approx(0.48)
    assert result.sample_rate_hz == 48_000


@pytest.mark.parametrize("frequency", [0, -1, 24_000, 25_000])
def test_nyquist_validation(frequency):
    with pytest.raises(ValueError, match="fs/2"):
        apply_jitter_to_sine(frequency, 48_000, 1, 0)
    with pytest.raises(ValueError, match="fs/2"):
        generate_sine_signal(frequency, 48_000, 1)


@pytest.mark.parametrize(
    "field", ["frequency_hz", "sample_rate_hz", "duration_s", "sigma_s", "amplitude", "phase_rad", "seed"]
)
@pytest.mark.parametrize("value", [float("nan"), float("inf"), float("-inf")])
def test_sine_rejects_nonfinite_configuration(field, value):
    with pytest.raises(ValueError):
        simulate_sine(replace(SineConfig(duration_s=0.01), **{field: value}))


@pytest.mark.parametrize("bad", [np.array(1.0), np.empty((3, 0)), np.zeros((2, 3, 1)), [np.nan], [np.inf]])
def test_metrics_reject_invalid_signal_arrays(bad):
    for metric in [calculate_rms, calculate_signal_power]:
        with pytest.raises(ValueError):
            metric(bad)
    with pytest.raises(ValueError):
        calculate_snr(np.ones(1), bad)


def test_broadcasting_and_nonfinite_timestamps_are_rejected():
    for metric in [calculate_error, calculate_snr, calculate_snr_from_error]:
        with pytest.raises(ValueError, match="shape"):
            metric(np.zeros((4, 1)), np.zeros(4))
    with pytest.raises(ValueError, match="shape"):
        apply_jitter_to_time_axis(np.ones(4), np.ones((4, 1)))
    with pytest.raises(ValueError, match="finite"):
        apply_jitter_to_time_axis(np.ones(4), np.full(4, np.inf))
    with pytest.raises(ValueError, match="finite"):
        evaluate_sine_at_time([np.nan], 1_000)
    with pytest.raises(ValueError, match="finite"):
        generate_time_axis(10, np.inf)


@pytest.mark.parametrize("count", [0, -1, 1.5, MAX_SAMPLES + 1])
def test_sample_counts_out_of_range_fail_before_allocation(count):
    with pytest.raises(ValueError):
        generate_jittered_time_axis(count, 48_000, 1e-6)


@pytest.mark.parametrize("duration", [1e-5, (MAX_SAMPLES + 1) / 48_000, 1e308])
def test_sine_rejects_invalid_allocations(duration):
    with pytest.raises(ValueError, match="int"):
        generate_sine_signal(1_000, 48_000, duration)


def test_silence_undefined_even_with_nonzero_error():
    silent = np.zeros((4, 2))
    for compared in [silent, np.ones_like(silent)]:
        snr, error = calculate_snr(silent, compared)
        assert np.isnan(snr)
        np.testing.assert_array_equal(error, compared)
    result = simulate_sine(SineConfig(amplitude=0, sigma_s=0))
    assert np.isnan(result.snr_db) and np.isnan(result.theoretical_snr_db)
    assert not result.theory_valid


def test_scaled_metrics_avoid_false_zero_and_overflow_in_snr():
    reference = np.array([1e-200, -1e-200])
    assert calculate_snr(reference, reference)[0] == float("inf")
    assert calculate_snr_from_error(reference, reference * 0.1) == pytest.approx(20)
    assert calculate_rms(np.array([1e200, -1e200])) == pytest.approx(1e200)


def test_extreme_jitter_preserves_nominal_order_and_warns():
    config = SineConfig(sigma_s=1e-3, duration_s=0.01)
    result = simulate_sine(config)
    np.testing.assert_array_equal(result.t_jittered, result.t_ideal + result.delta_t)
    assert np.any(np.diff(result.t_jittered) < 0)
    assert result.timestamps_reordered
    assert not result.theory_valid
    assert len(result.warnings) == 3


@pytest.mark.parametrize("frequency", [1_000, 4_000, 8_000])
@pytest.mark.parametrize("sigma", [100e-9, 1e-6])
def test_small_jitter_snr_matches_theory(frequency, sigma):
    result = simulate_sine(SineConfig(frequency_hz=frequency, sigma_s=sigma))
    assert result.theory_valid
    expected = -20 * np.log10(tau * frequency * sigma)
    assert result.theoretical_snr_db == pytest.approx(expected)
    assert abs(result.snr_db - expected) < 1


def test_theory_invalid_when_phase_coverage_is_poor():
    result = simulate_sine(SineConfig(frequency_hz=1.0, duration_s=0.001, sigma_s=1e-6))
    assert not result.theory_valid
    assert any("phủ pha" in warning for warning in result.warnings)


def test_theory_cutoff_includes_the_boundary():
    sigma = 0.3 / (tau * 1_000)
    sweep = sweep_sine_snr(1_000, 48_000, 1, [0.99 * sigma, sigma, 1.01 * sigma])
    np.testing.assert_array_equal(sweep["theory_valid"], [True, False, False])


def test_silent_sweep_has_no_valid_snr_approximation():
    sweep = sweep_sine_snr(1_000, 48_000, 1, [0, 1e-6], amplitude=0)
    assert np.isnan(sweep["snr_simulated"]).all()
    assert np.isnan(sweep["snr_theoretical"]).all()
    assert not sweep["theory_valid"].any()


def test_snr_sweep_marks_log_domain_and_theory_and_preserves_fixed_seed():
    sigma = np.array([0, 100e-9, 1e-6, 100e-6])
    sweep = sweep_sine_snr(1_000, 48_000, 1, sigma)
    np.testing.assert_array_equal(sweep["positive_sigma"], [False, True, True, True])
    np.testing.assert_array_equal(sweep["theory_valid"], [True, True, True, False])
    assert sweep["snr_simulated"][0] == sweep["snr_theoretical"][0] == float("inf")
    for index, value in enumerate(sigma[1:], start=1):
        result = simulate_sine(SineConfig(sigma_s=value))
        assert sweep["snr_simulated"][index] == result.snr_db
    assert sweep["snr_simulated"][1] - sweep["snr_simulated"][2] == pytest.approx(20, abs=1)
    higher_frequency = simulate_sine(SineConfig(frequency_hz=4_000, sigma_s=1e-6))
    assert sweep["snr_simulated"][2] - higher_frequency.snr_db == pytest.approx(
        20 * np.log10(4), abs=1
    )


def test_sweep_without_fixed_seed_reuses_one_realization():
    sweep = sweep_sine_snr(1_000, 48_000, 0.02, [1e-6, 1e-6], random_seed=None)
    assert sweep["snr_simulated"][0] == sweep["snr_simulated"][1]


@pytest.mark.parametrize("bad", [[], 0, [[1e-6]], [np.nan], [np.inf], [-1]])
def test_sweep_rejects_invalid_sigma_grid(bad):
    with pytest.raises(ValueError):
        sweep_sine_snr(1_000, 48_000, 1, bad)
    with pytest.raises(ValueError):
        sweep_audio_snr(np.ones(4), 48_000, bad)


def test_sweep_zero_sigma_and_bounds():
    with pytest.raises(ValueError):
        generate_sigma_values(0, 1e-6)
    np.testing.assert_array_equal(generate_sigma_values(0, 1e-6, 2, False), [0, 1e-6])
    with pytest.raises(ValueError, match="evaluation limit"):
        sweep_sine_snr(1_000, 48_000, 200, np.full(20, 1e-6))
    sweep = sweep_audio_snr(np.ones((4, 2)), 48_000, [0])
    assert sweep["snr_values"][0] == float("inf")
    assert not sweep["positive_sigma"][0]


def test_theory_zero_and_nonfinite_inputs():
    assert calculate_theoretical_jitter_snr(1_000, 0) == float("inf")
    for frequency, sigma in [(np.inf, 0), (1_000, np.nan), (1_000, -1)]:
        with pytest.raises(ValueError):
            calculate_theoretical_jitter_snr(frequency, sigma)
