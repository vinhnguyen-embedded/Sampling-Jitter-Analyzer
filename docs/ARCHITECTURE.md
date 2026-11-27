# Architecture — target v1

## Boundaries
Use a small layered architecture. `ui` -> `application` -> `src` (DSP); application also uses services. UI may consume typed result/config models but must not compute DSP. Services handle I/O/playback/export and may use pure DSP utilities, never UI. Qt worker integration belongs in application/UI adapters, not DSP. No circular dependencies. No new modules solely to satisfy this tree: create them when needed.

```
app.py                         # QApplication, wiring, launch
src/                           # existing public DSP API
  jitter.py                    # nominal times, Gaussian timing errors
  sine_processing.py           # analytic sampling
  audio_processing.py          # jitter on sampled audio
  interpolation.py             # linear / windowed sinc or polyphase reconstruction
  snr.py                       # error, power, RMS, SNR
  spectrum.py                  # FFT, PSD, STFT
  analysis.py                  # sweeps
  signal_generator.py          # analytic test signals
application/
  models.py                    # configs, results and metadata
  sine_controller.py
  audio_controller.py
  workers.py                   # Qt worker bridge, cancellation, generation IDs
ui/
  main_window.py
  theme.py                     # single source for tokens and QSS
  pages/                       # overview, explorer, sine, audio, guide/about
  widgets/                     # plot, parameters, metrics, transport, states
services/
  audio_io.py
  audio_player.py
  export.py
assets/                        # preserve existing logo; local licensed assets
outputs/                       # ignored generated files
tests/                        # unit + GUI smoke tests (directory name: tests)
```

Keep compatibility with the current `src/__init__.py` exports, including `apply_jitter_to_sine`, `apply_jitter_to_audio`, `calculate_snr`, and sweep functions. Existing I/O wrappers can delegate to new services where that avoids duplication. Migrate progressively, don't move files for cosmetic reasons. Retain a runnable entry point during migration or document the temporary limitation.

## Contracts
Use dataclasses for new application-level requests/results. DSP helpers may retain dict returns for compatibility; adapt them once at the application boundary. Arrays are NumPy floating-point, time-major `(N,)` or `(N,C)`; sampling rate in Hz, time/duration/sigma in seconds, frequency in Hz. Input arrays are not mutated; avoid unnecessary copies. Treat returned arrays as read-only by convention. Validate finite parameters, samples and shapes. Configuration includes seed (default 42; optional new realization). Result includes configuration, `t_ideal`, `delta_t`, `t_jittered`, ideal and jittered sample values, error, RMS, simulated SNR, measured mean/std, sample rate and warnings. Sine adds theoretical approximation and its validity; audio adds channel metadata and interpolation method. Heavy derived data may be computed lazily and cached per result ID.

## Flow and responsiveness

AnalysisCache is a Qt-thread owner of result-scoped payloads. It deduplicates requests, prioritizes the latest queued key, and delegates computation to TaskRunner. Only accepted results invalidate that generation. FFT viewport reduction belongs to the UI and uses the original computed arrays.
User -> validated config -> controller -> DSP -> result -> UI. Changing config marks a result stale or reruns lightweight Explorer. Reuse the same standard-normal realization when varying sigma for educational comparisons; explicit regenerate changes seed. Heavy analysis uses QThreadPool/QRunnable or QThread with Qt signals, job IDs, progress, cooperative cancellation between chunks and stale-result rejection. No GUI access from workers. Stop playback on replacement/close. No concurrent jobs writing the same file. Bound duration/sample counts and plot data independently; use min/max envelope for long audio overview, exact samples for zoom. Never downsample analysis inputs merely to make plots fast. Use current viewport and selected channels consistently.

## Compatibility and launch
Audit existing tests and requirements first. Support Windows first, aim for portability without OS-specific hacks. Prefer existing compatible interpreter; if wheels unavailable, offer a separate supported Python environment and ask before changing it. Add only necessary dependencies. `python app.py` is the intended launch and `python -m pytest` the test entry after dependencies are available. Document exact verified setup in README. Keep generated outputs ignored and exports explicitly user-triggered.
