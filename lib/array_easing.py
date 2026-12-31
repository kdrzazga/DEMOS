import numpy

from lib.easing import smooth_curve


def ease(values):
    return smooth_curve(numpy.clip(values, 0.0, 1.0))


def smoothstep(low, high, values):
    return ease((values - low) / (high - low))
