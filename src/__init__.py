# src/__init__.py

from .jitter import (
    generate_time_axis,
    generate_jitter,
    apply_jitter_to_time_axis,
    generate_jittered_time_axis,
)

from .snr import (
    calculate_error,
    calculate_signal_power,
    calculate_rms,
    calculate_snr_from_error,
    calculate_snr,
)

from .sine_processing import (
    generate_sine_signal,
    evaluate_sine_at_time,
    apply_jitter_to_sine,
    calculate_theoretical_jitter_snr,
)

from .audio_processing import (
    load_audio,
    get_audio_info,
    interpolate_audio,
    apply_jitter_to_audio,
    audio_to_wav_bytes,
    save_audio,
)
from .analysis import (
    generate_sigma_values,
    sweep_sine_snr,
    sweep_audio_snr,
)