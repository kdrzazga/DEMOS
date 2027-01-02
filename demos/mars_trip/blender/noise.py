import numpy


def smoothstep(low, high, values):
	share = numpy.clip((values - low) / (high - low), 0.0, 1.0)
	return share * share * (3.0 - 2.0 * share)


def blend(first, second, amount):
	return first + (second - first) * amount


def _corner_angles(columns, rows, seed):
	mixed = (columns * 374761393 + rows * 668265263 + seed * 1274126177) & 0xFFFFFFFF
	mixed = ((mixed ^ (mixed >> 13)) * 1274126177) & 0xFFFFFFFF
	return ((mixed ^ (mixed >> 16)) & 0xFFFF) / 65536.0 * 2.0 * numpy.pi


def gradient_noise(x, y, seed):
	left, bottom = numpy.floor(x).astype(numpy.int64), numpy.floor(y).astype(numpy.int64)
	across, up = x - left, y - bottom

	def pull(column, row):
		angles = _corner_angles(left + column, bottom + row, seed)
		return numpy.cos(angles) * (across - column) + numpy.sin(angles) * (up - row)

	ease_across = across ** 3 * (across * (across * 6.0 - 15.0) + 10.0)
	ease_up = up ** 3 * (up * (up * 6.0 - 15.0) + 10.0)
	lower = blend(pull(0, 0), pull(1, 0), ease_across)
	upper = blend(pull(0, 1), pull(1, 1), ease_across)
	return blend(lower, upper, ease_up) * 1.5


def layered_noise(x, y, seed, octaves=5, roughness=0.5):
	total = numpy.zeros_like(x)
	strength = 1.0
	for octave in range(octaves):
		total += gradient_noise(x * 2.0 ** octave, y * 2.0 ** octave, seed + octave * 17) * strength
		strength *= roughness
	return total


def ridged_noise(x, y, seed, octaves=4):
	total = numpy.zeros_like(x)
	strength = 1.0
	for octave in range(octaves):
		ridge = 1.0 - numpy.abs(gradient_noise(x * 2.0 ** octave, y * 2.0 ** octave, seed + octave * 31))
		total += ridge ** 3 * strength
		strength *= 0.5
	return total
