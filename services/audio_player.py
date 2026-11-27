"""One output stream and a shared frame cursor for A/B and residual playback."""

from threading import Lock

import numpy as np


def playback_buffers(ideal, jittered, error, gain_db, volume=0.55):
    peak = max(1.0, float(np.max(np.abs(ideal))), float(np.max(np.abs(jittered))))
    gain = 10 ** (gain_db / 20)
    error_peak = float(np.max(np.abs(error)))
    error_scale = min(gain, 1 / error_peak) if error_peak else gain
    arrays = (ideal * (volume / peak), jittered * (volume / peak), error * (volume * error_scale))
    return tuple(np.asarray(x, dtype=np.float32).reshape(len(x), -1) for x in arrays), (
        -20 * np.log10(peak), 20 * np.log10(error_scale / gain)
    )


class AudioPlayer:
    def __init__(self, stream_factory=None):
        self.factory = stream_factory
        self.lock = Lock()
        self.stream = None
        self.buffers = ()
        self.cursor = 0
        self.mode = 0
        self.playing = False
        self.device_status = ""

    def load(self, fs, buffers):
        self.stop()
        self.fs, self.buffers = fs, buffers

    def update_buffers(self, buffers):
        with self.lock:
            self.buffers = buffers

    def select(self, mode):
        with self.lock:
            self.mode = mode

    def seek(self, frame):
        with self.lock:
            self.cursor = min(max(0, int(frame)), len(self.buffers[0]) - 1)

    def position(self):
        with self.lock:
            return self.cursor

    def _callback(self, out, frames, _time, status):
        out.fill(0)
        with self.lock:
            if status:
                self.device_status = str(status)
            if not self.playing:
                return
            buffer = self.buffers[self.mode]
            end = min(len(buffer), self.cursor + frames)
            out[:end - self.cursor] = buffer[self.cursor:end]
            self.cursor = end
            if end == len(buffer):
                self.playing = False

    def play(self):
        if not self.buffers:
            return
        if self.stream is None:
            factory = self.factory
            if factory is None:
                from sounddevice import OutputStream
                factory = OutputStream
            stream = factory(samplerate=self.fs, channels=self.buffers[0].shape[1],
                             dtype="float32", callback=self._callback)
            try:
                stream.start()
            except Exception:
                stream.close()
                raise
            self.stream = stream
        with self.lock:
            if self.cursor >= len(self.buffers[0]):
                self.cursor = 0
            self.device_status = ""
            self.playing = True

    def pause(self):
        with self.lock:
            self.playing = False

    def stop(self):
        self.pause()
        if self.stream is not None:
            stream, self.stream = self.stream, None
            try:
                stream.abort()
            finally:
                stream.close()
        self.cursor = 0
