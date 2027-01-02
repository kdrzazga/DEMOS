import math

import numpy


def shifted(offset):
	matrix = numpy.eye(4)
	matrix[:3, 3] = offset
	return matrix


def turned_around(center, axis, radians):
	x, y, z = numpy.asarray(axis, dtype=float) / numpy.linalg.norm(axis)
	cross = numpy.array(((0.0, -z, y), (z, 0.0, -x), (-y, x, 0.0)))
	matrix = numpy.eye(4)
	matrix[:3, :3] += math.sin(radians) * cross + (1.0 - math.cos(radians)) * cross @ cross
	matrix[:3, 3] = center - matrix[:3, :3] @ center
	return matrix


def middle_of(positions):
	return (positions.min(axis=0) + positions.max(axis=0)) / 2.0


def eased(share):
	share = min(1.0, max(0.0, share))
	return share * share * (3.0 - 2.0 * share)
