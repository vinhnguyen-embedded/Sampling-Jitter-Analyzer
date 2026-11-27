"""Explicit research exports with atomic replacement on success."""

import os
from contextlib import contextmanager
from pathlib import Path
from tempfile import NamedTemporaryFile
from threading import Lock

import numpy as np

_commit_lock = Lock()


@contextmanager
def atomic_output(path, cancel):
    target = Path(path)
    with NamedTemporaryFile(dir=target.parent, prefix=".sampling-", delete=False) as file:
        staged = Path(file.name)
    try:
        yield staged
        with _commit_lock:
            cancel()
            os.replace(staged, target)
    finally:
        staged.unlink(missing_ok=True)


def sine_csv(path, result, cancel):
    with atomic_output(path, cancel) as staged, staged.open("w", encoding="utf-8", newline="") as file:
        file.write("t_ideal_s,delta_t_s,t_jittered_s,ideal,jittered,error\n")
        arrays = (result.t_ideal, result.delta_t, result.t_jittered, result.ideal,
                  result.jittered, result.error)
        for first in range(0, len(result.t_ideal), 8192):
            cancel()
            np.savetxt(file, np.column_stack([x[first:first + 8192] for x in arrays]), delimiter=",")
