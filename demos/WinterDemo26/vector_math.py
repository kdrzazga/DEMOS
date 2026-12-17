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


def shifted(point, *moves):
    return tuple(point[axis] + sum(direction[axis] * distance for direction, distance in moves) for axis in range(3))


def position_of(body):
    return body.x, body.y, body.z


def right_of(forward):
    return unit(cross(forward, UP))


def direction_at(heading, dive):
    return math.sin(heading) * math.cos(dive), -math.sin(dive), math.cos(heading) * math.cos(dive)


def facing_degrees(direction):
    return math.degrees(math.atan2(direction[0], direction[2]))


def pitch_degrees(direction):
    return math.degrees(math.atan2(-direction[1], math.hypot(direction[0], direction[2])))
