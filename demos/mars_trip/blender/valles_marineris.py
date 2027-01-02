import numpy

from demos.mars_trip.globals import Constants
from height_field import HeightField
from noise import gradient_noise, layered_noise, ridged_noise, smoothstep


class VallesMarineris:

	def __init__(self):
		self.depth = 0.72
		self.wall_width = 0.62
		self.canyons = (((-3.1, -7.5), (-2.9, -4.0), (-2.2, -1.8), (-1.1, 0.6), (-0.85, 2.6), (-1.0, 4.2), (-1.3, 7.5)),
						((2.3, -7.5), (2.1, -4.2), (1.7, -2.2), (0.9, -0.5), (0.0, 0.2)),
						((1.5, 1.4), (1.1, 2.8), (0.75, 4.2), (0.5, 7.5)))
		self.canyon_widths = (1.15, 1.02, 0.42)
		self.basins = ((-2.7, -0.4, 2.45, 1.95, 15.0), (1.75, 1.0, 1.75, 1.15, -12.0), (3.6, 0.2, 1.35, 0.95, -30.0), (4.4, 3.4, 1.15, 0.58, -35.0))
		self.grabens = (((0.0, 7.0), (0.15, 3.4), (0.35, 2.0)), ((-2.5, 7.0), (-2.3, 4.4), (-2.45, 2.6)), ((4.6, -7.0), (4.4, -3.4), (4.7, -1.2)))
		self.craters = ((-5.0, 3.4, 0.30), (-4.3, 4.6, 0.16), (-5.5, -3.9, 0.24), (5.3, -2.0, 0.20), (3.6, -4.3, 0.26), (2.6, 4.2, 0.28), (-3.4, 2.7, 0.14),
						(-0.55, -3.9, 0.17), (5.5, 1.9, 0.15), (3.3, 2.4, 0.11), (-5.6, 1.5, 0.13))

	def _outside_distance(self, field):
		outside = numpy.full_like(field.x, numpy.inf)
		for path, width in zip(self.canyons, self.canyon_widths):
			outside = numpy.minimum(outside, field.distance_to_line(path)[0] - width)
		for x, y, length, width, degrees in self.basins:
			turn = numpy.radians(degrees)
			forward = (field.x - x) * numpy.cos(turn) + (field.y - y) * numpy.sin(turn)
			sideways = (field.y - y) * numpy.cos(turn) - (field.x - x) * numpy.sin(turn)
			outside = numpy.minimum(outside, (numpy.hypot(forward / length, sideways / width) - 1.0) * (length + width) / 2.0)
		return outside

	def build(self, scene):
		field = HeightField(12.0, 10.6, 570, 1101)
		field.add_noise(0.06, 0.4, 6)
		for path in self.grabens:
			distance = field.distance_to_line(path)[0] + 0.03 * layered_noise(field.x * 2.0, field.y * 2.0, 1103, 3)
			field.heights -= 0.07 * smoothstep(0.10, 0.04, distance)
		for x, y, radius in self.craters:
			field.add_crater((x, y), radius, radius * 0.42, radius * 0.15, 0.3, 0.05)
		field.scatter_craters(130, 0.02, 0.08)
		outside = self._outside_distance(field)
		outside += 0.20 * layered_noise(field.x * 0.9, field.y * 0.9, 1105, 3)
		spurs = ridged_noise(field.x * 1.7, field.y * 1.7, 1107, 2) - 0.8
		outside += 0.24 * spurs * smoothstep(0.75, 0.10, numpy.abs(outside + 0.25))
		drop = numpy.clip(-outside / self.wall_width, 0.0, 1.0)
		wall = smoothstep(0.02, 0.35, drop) * smoothstep(1.0, 0.7, drop)
		profile = 1.0 - (1.0 - drop) ** 1.9
		floor = smoothstep(0.80, 1.0, drop)
		hills = 0.08 * layered_noise(field.x * 1.0, field.y * 1.0, 1109, 4) + 0.06 * (ridged_noise(field.x * 1.5 + 0.4 * field.y, field.y * 0.8, 1111, 4) - 1.0)
		field.heights += -self.depth * profile + floor * hills + 0.03 * wall * (ridged_noise(field.x * 3.0, field.y * 3.0, 1113, 3) - 1.0)
		mesas = field.add_knobs(46, (-4.4, 4.2, -5.2, 2.0), 0.12, 0.34, 0.85, 1115)
		field.heights += mesas * floor
		field.add_noise(0.008, 5.0, 3, 99)
		field.paint_ground()
		field.paint(Constants.LIGHT_SAND, smoothstep(0.35, 0.02, outside) * smoothstep(-0.03, 0.02, outside) * 0.5)
		field.paint(Constants.CLIFF, smoothstep(0.02, 0.15, drop) * (1.0 - floor) * 0.60)
		field.paint(Constants.SAND, smoothstep(0.35, 0.9, drop) * (1.0 - floor) * 0.4)
		field.paint(Constants.DARK_SAND, floor * 0.60)
		patches = layered_noise(field.x * 0.9, field.y * 0.9, 1117, 5, 0.6)
		field.paint(Constants.DARK_DUST, smoothstep(0.05, 0.65, patches) * floor * 0.6)
		field.paint(Constants.LIGHT_SAND, numpy.maximum(smoothstep(0.05, 0.25, mesas), smoothstep(0.15, 0.7, -patches)) * floor * 0.45)
		field.mottle(0.07, 1.8)
		field.shade_hollows(0.55)
		scene.add_terrain(field, 0.4)
