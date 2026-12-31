def clamp01(value):
    return max(0.0, min(1.0, value))


def smooth_curve(progress):
    return progress * progress * (3.0 - 2.0 * progress)


def ease(progress):
    return smooth_curve(clamp01(progress))


def smoothstep(low, high, value):
    return ease((value - low) / (high - low))


def ease_in_cubic(progress):
    return progress ** 3


def ease_out_cubic(progress):
    return 1.0 - (1.0 - progress) ** 3


def mix(start, end, amount):
    return tuple(first + (second - first) * amount for first, second in zip(start, end))
