import numpy

from demos.mars_trip.globals import Constants
from height_field import HeightField
from noise import blend, gradient_noise, layered_noise, ridged_noise, smoothstep


class AresVallis:

	def __init__(self):
		self.main_valley = ((-4.6, 7.0), (-3.6, 4.4), (-2.3, 2.5), (-0.6, 1.0), (1.0, 0.0), (2.4, -1.1), (3.2, -2.4),
							(3.5, -3.6), (3.8, -6.0))
		self.side_valley = ((-2.6, 2.9), (-2.7, 1.2), (-2.6, -0.6), (-2.5, -2.0), (-2.7, -3.4), (-3.1, -6.0))
		self.islands = ((-3.35, 3.35, 0.62, 0.17, 122.0), (-2.15, 2.75, 0.60, 0.15, 132.0), (-1.55, 1.55, 0.72, 0.17, 140.0),
						(-0.35, 1.25, 0.62, 0.15, 150.0), (0.35, 0.10, 0.66, 0.16, 150.0), (1.55, -0.10, 0.60, 0.15, 140.0),
						(2.05, -1.15, 0.58, 0.15, 132.0))
		self.craters = ((1.7, 4.0, 0.98, 0.24, 0.70), (4.6, 2.6, 0.62, 0.24, 0.5), (5.0, 0.9, 0.46, 0.18, 0.5), (3.1, 2.1, 0.18, 0.08, 0.2),
						(-0.95, -2.45, 0.40, 0.14, 0.55), (0.10, -1.95, 0.74, 0.28, 0.55), (1.35, -3.75, 0.58, 0.25, 0.5),
						(0.92, -4.20, 0.24, 0.12, 0.35), (0.72, -4.52, 0.12, 0.06, 0.2), (0.15, -3.45, 0.18, 0.08, 0.25),
						(4.7, -3.9, 0.36, 0.16, 0.4), (-5.0, 1.3, 0.24, 0.09, 0.3), (-4.6, 2.6, 0.15, 0.06, 0.2))

	def _carve(self, field, path, half_width, depth, seed):
		distance, _, along = field.distance_to_line(path)
		ragged = distance + 0.15 * layered_noise(field.x * 1.5, field.y * 1.5, seed, 4)
		floor = smoothstep(half_width * 1.30, half_width * 0.92, ragged)
		bank = floor * (1.0 - floor) * 4.0
		terrace = smoothstep(half_width * 2.0, half_width * 1.4, ragged) * 0.10
		grooves = layered_noise(along * 0.5, distance * 5.0 + 0.5 * gradient_noise(along * 0.7, distance, seed + 5), seed + 7, 3)
		buttresses = ridged_noise(field.x * 2.3, field.y * 2.3, seed + 3, 4) - 1.0
		field.heights = blend(field.heights - terrace, -depth + 0.035 * grooves, floor) + 0.09 * buttresses * bank
		return floor, bank

	def _add_islands(self, field):
		hills = numpy.zeros_like(field.x)
		for x, y, length, width, degrees in self.islands:
			turn = numpy.radians(degrees)
			forward = ((field.x - x) * numpy.cos(turn) + (field.y - y) * numpy.sin(turn)) / length
			sideways = ((field.y - y) * numpy.cos(turn) - (field.x - x) * numpy.sin(turn)) / width
			taper = numpy.clip(1.0 + 0.45 * forward, 0.3, 1.5)
			reach = numpy.hypot(forward, sideways / taper) + 0.17 * layered_noise(field.x * 3.0, field.y * 3.0, 41, 3)
			hills = numpy.maximum(hills, smoothstep(1.0, 0.25, reach) * 0.34)
			field.heights -= 0.05 * numpy.exp(-(reach - 1.35) ** 2 * 9.0)
		field.heights += hills
		return hills

	def build(self, scene):
		field = HeightField(12.0, 10.0, 500, 97)
		field.add_noise(0.13, 0.35, 6)
		field.heights += 0.04 * (ridged_noise(field.x * 0.9 + field.y * 0.5, field.y * 1.5, 99, 4) - 1.0)
		side_floor, side_bank = self._carve(field, self.side_valley, 0.36, 0.40, 101)
		main_floor, main_bank = self._carve(field, self.main_valley, 0.95, 0.55, 111)
		floors, banks = numpy.maximum(side_floor, main_floor), numpy.maximum(side_bank, main_bank)
		hills = self._add_islands(field)
		chaos = smoothstep(-3.1, -3.6, field.x + 0.3 * layered_noise(field.x, field.y, 57, 3)) * smoothstep(0.2, -0.5, field.y)
		field.heights -= 0.28 * chaos
		knobs = field.add_knobs(300, (-6.2, -3.1, -5.2, 0.2), 0.08, 0.20, 1.35, 43) * chaos
		field.heights += knobs
		for x, y, radius, depth, flat in self.craters:
			field.add_crater((x, y), radius, depth, radius * 0.12, flat, 0.06, 0.8)
		field.scatter_craters(90, 0.03, 0.10)
		field.add_noise(0.009, 5.0, 3, 130)
		field.paint_ground()
		field.paint(Constants.DARK_SAND, floors * 0.35)
		field.paint(Constants.CLIFF, banks * 0.5)
		field.paint(Constants.LIGHT_SAND, numpy.maximum(smoothstep(0.08, 0.3, hills), smoothstep(0.08, 0.25, knobs)) * 0.7)
		field.mottle(0.07, 1.8)
		field.shade_hollows(0.6)
		scene.add_terrain(field, 0.5)
