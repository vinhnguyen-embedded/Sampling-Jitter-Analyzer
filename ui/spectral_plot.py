"""Viewport-only extrema reduction for dense traces."""
import numpy as np


def visible_extrema(x, y, low, high, bins):
    start = max(0, np.searchsorted(x, low) - 1)
    stop = min(len(x), np.searchsorted(x, high, side="right") + 1)
    step = max(1, (stop - start + bins - 1) // bins)
    if step == 1:
        return x[start:stop], y[start:stop]
    values = y[start:stop]
    count = len(values) // step
    blocks = values[:count * step].reshape(count, step)
    bases = start + np.arange(count) * step
    indices = np.sort(np.column_stack((bases + blocks.argmin(axis=1),
                                       bases + blocks.argmax(axis=1))), axis=1).ravel()
    indices = np.r_[indices, np.arange(start + count*step, stop)]
    return x[indices], y[indices]


class SpectralViewport:
    def __init__(self, graph):
        self.graph = graph
        self.series = ()
        graph.getViewBox().sigXRangeChanged.connect(self.refresh)
        graph.getViewBox().sigResized.connect(self.refresh)

    def display(self, series):
        self.series = series
        x = series[0][0]
        self.graph.setXRange(float(x[0]), float(x[-1]), padding=.01)
        self.refresh()
        self.graph.enableAutoRange(axis="y")

    def refresh(self, *_):
        low, high = self.graph.viewRange()[0]
        bins = min(1200, max(320, self.graph.width()))
        for x, y, curve in self.series:
            curve.setData(*visible_extrema(x, y, low, high, bins))
