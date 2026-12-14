import math

UP = (0.0, 1.0, 0.0)


def clamp01(value):
    return max(0.0, min(1.0, value))


def ease(value):
    value = clamp01(value)
    return value * value * (3.0 - 2.0 * value)


def dot(first, second):
    return sum(first[axis] * second[axis] for axis in range(3))


def cross(first, second):
    return (first[1] * second[2] - first[2] * second[1],
            first[2] * second[0] - first[0] * second[2],
            first[0] * second[1] - first[1] * second[0])


def unit(vector):
    length = math.hypot(*vector)
    return tuple(value / length for value in vector)


def lerp(start, end, factor):
    return tuple(start[axis] + (end[axis] - start[axis]) * factor for axis in range(3))


def right_of(forward):
    return unit(cross(forward, UP))
