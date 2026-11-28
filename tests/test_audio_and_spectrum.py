import numpy as np
import pytest
from scipy.io import wavfile

from application.audio_controller import AudioConfig, audio_detail, simulate_audio
from services.audio_io import read_wav, write_float_wav
from services.audio_player import AudioPlayer, playback_buffers
from services.export import atomic_output
from src.interpolation import reconstruct
from src.spectrum import DB_FLOOR, amplitude_spectrum, power_density, spectrogram


@pytest.mark.parametrize("frequency", [1000, 5000, 10000])
def test_lanczos_improves_interior_fractional_delay(frequency):
    fs = 48_000
    samples = np.sin(2*np.pi*frequency*np.arange(8000)/fs)
    query = np.arange(40, 7960) + np.random.default_rng(42).uniform(-.8, .8, 7920)
    expected = np.sin(2*np.pi*frequency*query/fs)
    errors = []
    for method in ("linear", "lanczos"):
        result = reconstruct(samples, query, method=method)
        errors.append(np.sqrt(np.mean((result-expected)**2)))
    assert errors[1] < errors[0] * .6


def test_lanczos_matches_direct_kernel_for_multichannel_queries():
    rng = np.random.default_rng(42)
    source = rng.normal(size=(9000, 3))
    query = np.r_[rng.uniform(-20, 9020, 8500), -100, 0, 5, 8999, 10000,
                  np.nextafter(5., 0.), np.nextafter(5., 6.)]
    clipped = np.clip(query, -16, len(source) - 1 + 16)
    indices = np.floor(clipped).astype(int)[:, None] + np.arange(-15, 17)
    distance = clipped[:, None] - indices
    kernel = np.sinc(distance) * np.sinc(distance / 16)
    kernel[abs(distance) >= 16] = 0
    kernel /= kernel.sum(axis=1, keepdims=True)
    expected = np.einsum("ij,ijk->ik", kernel, source[indices.clip(0, len(source) - 1)])
    np.testing.assert_allclose(reconstruct(source, query, method="lanczos"), expected,
                               rtol=2e-14, atol=2e-14)


def test_lanczos_matches_direct_kernel_for_multichannel_queries():
    rng = np.random.default_rng(42)
    source = rng.normal(size=(9000, 3))
    query = np.r_[rng.uniform(-20, 9020, 8500), -100, 0, 5, 8999, 10000,
                  np.nextafter(5., 0.), np.nextafter(5., 6.)]
    clipped = np.clip(query, -16, len(source) - 1 + 16)
    indices = np.floor(clipped).astype(int)[:, None] + np.arange(-15, 17)
    distance = clipped[:, None] - indices
    kernel = np.sinc(distance) * np.sinc(distance / 16)
    kernel[abs(distance) >= 16] = 0
    kernel /= kernel.sum(axis=1, keepdims=True)
    expected = np.einsum("ij,ijk->ik", kernel, source[indices.clip(0, len(source) - 1)])
    np.testing.assert_allclose(reconstruct(source, query, method="lanczos"), expected,
                               rtol=2e-14, atol=2e-14)


def test_constant_edge_extension_and_channels():
    x = np.column_stack([np.arange(60), -np.arange(60)])
    q = np.array([-200, 200, 20])
    for method in ("linear", "lanczos"):
        np.testing.assert_allclose(reconstruct(x, q, method=method), x[[0, -1, 20]], atol=1e-12)


def test_analytic_source_zero_and_deterministic_residual():
    zero = simulate_audio(AudioConfig(sigma_s=0))
    np.testing.assert_array_equal(zero.ideal, zero.jittered)
    assert zero.snr_db == np.inf
    a = simulate_audio(AudioConfig(sigma_s=1e-6))
    b = simulate_audio(AudioConfig(sigma_s=1e-6))
    np.testing.assert_array_equal(a.error, b.error)
    np.testing.assert_array_equal(a.error, a.jittered-a.ideal)
    assert 29 < a.snr_db < 31


def test_pcm_unsigned_float_and_silent(tmp_path):
    path = tmp_path / "audio.wav"
    wavfile.write(path, 8000, np.array([0, 128, 255], dtype=np.uint8))
    fs, x = read_wav(path)
    assert fs == 8000
    np.testing.assert_array_equal(x, [-1, 0, 127/128])
    raw = np.array([[1.25, -.67], [-.1, 0], [.9, .2]])
    write_float_wav(path, fs, raw)
    np.testing.assert_allclose(read_wav(path)[1], raw, atol=1e-7)
    wavfile.write(path, fs, np.zeros((30, 2), dtype=np.int16))
    result = simulate_audio(AudioConfig(path=path, sigma_s=0))
    assert np.isnan(result.snr_db) and result.channels == 2
    wavfile.write(path, fs, np.array([0, np.nan], dtype=np.float32))
    with pytest.raises(ValueError):
        read_wav(path)


def test_fft_psd_and_identical_stft_grid():
    fs = 48000
    t = np.arange(48000)/fs
    f, y = amplitude_spectrum(.25*np.sin(2*np.pi*3000*t), fs)
    assert f[np.argmax(y)] == 3000
    assert max(y) == pytest.approx(20*np.log10(.25))
    f, p = power_density(.25*np.sin(2*np.pi*3000*t), fs)
    assert np.trapezoid(p, f) == pytest.approx(.25**2/2, rel=.01)
    _, silence = amplitude_spectrum(np.zeros(8), fs)
    assert np.all(silence == DB_FLOOR)
    r = simulate_audio(AudioConfig())
    views = audio_detail(r, 0, "stft", lambda: None)
    for axis in (0, 1):
        np.testing.assert_array_equal(views[0][axis], views[1][axis])
    assert spectrogram(np.zeros(2), fs)[2].shape == (2, 1)


class FakeStream:
    def __init__(self, callback, **_):
        self.callback = callback
        self.closed = False

    def start(self):
        pass

    def abort(self):
        pass

    def close(self):
        self.closed = True

    def pull(self, frames):
        out = np.zeros((frames, 2), dtype=np.float32)
        self.callback(out, frames, None, None)
        return out


def test_playback_ab_seek_gain_and_stop():
    ideal = np.column_stack([np.arange(12)/5, np.arange(12)/5])
    jittered = ideal * .9
    error = jittered - ideal
    buffers, attenuation = playback_buffers(ideal, jittered, error, 40)
    assert attenuation[0] < 0 and attenuation[1] < 0
    assert np.max(np.abs(buffers)) <= .55
    np.testing.assert_allclose(buffers[1], buffers[0] * .9, atol=1e-7)
    player = AudioPlayer(FakeStream)
    player.load(48000, buffers)
    player.play()
    stream = player.stream
    np.testing.assert_array_equal(stream.pull(3), buffers[0][:3])
    player.select(1)
    np.testing.assert_array_equal(stream.pull(2), buffers[1][3:5])
    player.pause()
    assert not stream.pull(3).any()
    assert player.position() == 5
    player.seek(7)
    player.select(2)
    player.play()
    np.testing.assert_array_equal(stream.pull(2), buffers[2][7:9])
    player.stop()
    assert player.position() == 0 and stream.closed


def test_stream_start_failure_closes_device():
    class BadStream(FakeStream):
        def start(self):
            raise RuntimeError("Device unavailable")

        def close(self):
            super().close()
            closed.append(True)

    closed = []
    player = AudioPlayer(BadStream)
    player.load(48000, (np.zeros((2, 2)),) * 3)
    with pytest.raises(RuntimeError, match="unavailable"):
        player.play()
    assert player.stream is None and closed


def test_cancelled_export_preserves_destination(tmp_path):
    target = tmp_path / "export.csv"
    target.write_bytes(b"existing")

    def cancel():
        raise RuntimeError("cancelled")

    with pytest.raises(RuntimeError, match="cancelled"):
        with atomic_output(target, cancel) as staged:
            staged.write_bytes(b"partial")
    assert target.read_bytes() == b"existing"
    assert list(tmp_path.iterdir()) == [target]
