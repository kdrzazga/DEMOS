import numpy

from demos.mars_trip.globals import Constants
from height_field import HeightField
from noise import blend, gradient_noise, layered_noise, ridged_noise, smoothstep


class ArsiaMons:

	def __init__(self):
		self.summit = (0.0, 0.4)
		self.shield_radius = 5.2
		self.caldera_radius = 1.55
		self.dome_height = 1.15
		self.pits = ((-2.9, -1.6, 0.085), (-3.5, -0.6, 0.070), (-2.2, 2.9, 0.075), (2.9, 2.6, 0.070), (3.4, 0.4, 0.090), (2.5, -2.3, 0.075), (0.9, -3.1, 0.095))

	def _broken_flank(self, field, degrees, spread, start, end, seed):
		across, up = field.x - self.summit[0], field.y - self.summit[1]
		direction = numpy.radians(degrees)
		along = across * numpy.cos(direction) + up * numpy.sin(direction)
		aside = up * numpy.cos(direction) - across * numpy.sin(direction) + 0.18 * layered_noise(field.x * 1.1, field.y * 1.1, seed, 3)
		width = spread * (0.45 + 0.55 * smoothstep(start, end, along))
		zone = smoothstep(width, width * 0.35, numpy.abs(aside)) * smoothstep(start, start + 0.25, along) * smoothstep(end, end - 0.7, along)
		hollows = smoothstep(0.02, 0.42, gradient_noise(along * 1.9, aside * 4.2, seed + 1) + 0.5 * gradient_noise(along * 4.0, aside * 8.0, seed + 2))
		field.heights -= zone * (0.05 + 0.22 * hollows)
		return zone * hollows

	def build(self, scene):
		field = HeightField(12.0, 11.0, 540, 1001)
		field.add_noise(0.07, 0.4, 6)
		across, up = field.x - self.summit[0], field.y - self.summit[1]
		angle = numpy.arctan2(up, across)
		distance = numpy.hypot(across, up)
		reach = distance / self.shield_radius + 0.05 * gradient_noise(numpy.cos(angle) * 1.5 + 9.0, numpy.sin(angle) * 1.5, 1003)
		dome = smoothstep(1.06, 0.12, reach) ** 1.15
		wandering = angle + 0.15 * layered_noise(field.x * 0.9, field.y * 0.9, 1025, 4)
		grooves = gradient_noise(numpy.cos(wandering) * 8.0 + 30.0, numpy.sin(wandering) * 8.0 + reach * 6.0, 1005)
		grooves += 0.5 * gradient_noise(numpy.cos(wandering) * 19.0 + 30.0, numpy.sin(wandering) * 19.0 + reach * 12.0, 1007)
		grooves *= 0.35 + smoothstep(-0.3, 0.5, layered_noise(field.x * 0.5, field.y * 0.5, 1027, 3))
		flank = smoothstep(0.34, 0.48, reach) * smoothstep(1.05, 0.85, reach)
		field.heights += self.dome_height * dome + flank * (0.032 * grooves + 0.055 * layered_noise(field.x * 1.2, field.y * 1.2, 1009, 5))
		edge_reach = distance / self.caldera_radius
		cracks = smoothstep(0.55, 0.95, numpy.sin(edge_reach * 30.0 + 2.5 * layered_noise(field.x * 0.9, field.y * 0.9, 1011, 3)))
		crack_zone = smoothstep(1.02, 1.10, edge_reach) * smoothstep(1.55, 1.25, edge_reach) * smoothstep(-0.9, 0.5, -numpy.cos(angle - 0.5))
		field.heights -= 0.035 * cracks * crack_zone
		northern = self._broken_flank(field, 62.0, 0.75, 1.50, 4.3, 1013)
		southern = self._broken_flank(field, 256.0, 0.85, 1.50, 4.3, 1017)
		caldera = field.add_crater(self.summit, self.caldera_radius, 0.30, 0.03, 0.84, 0.035, 0.45)
		floor = smoothstep(0.90, 0.80, caldera)
		level = numpy.median(field.heights[caldera < 0.6])
		field.heights = blend(field.heights, level + (field.heights - level) * 0.3, floor)
		terrace = smoothstep(0.86, 0.90, caldera) * smoothstep(0.99, 0.95, caldera)
		field.heights += 0.05 * terrace
		lobes = smoothstep(-5.9, -3.9, field.x) * smoothstep(-2.4, -3.6, field.x) * smoothstep(-4.6, -2.0, field.y) * smoothstep(3.6, 1.4, field.y)
		field.heights += lobes * 0.05 * (ridged_noise(field.x * 1.8, field.y * 1.8, 1021, 4) - 0.8)
		holes = numpy.zeros_like(field.x)
		for x, y, radius in self.pits:
			hole = smoothstep(radius * 1.25, radius * 0.75, field.distance_from((x, y), 0.06))
			field.heights -= 0.38 * hole
			holes = numpy.maximum(holes, hole)
		for x, y, radius in ((-5.2, -4.4, 0.20), (5.2, 4.5, 0.17), (4.9, -4.3, 0.24), (-4.7, 4.6, 0.15), (5.4, -1.0, 0.13)):
			field.add_crater((x, y), radius, radius * 0.45, radius * 0.15, 0.25, 0.04)
		field.scatter_craters(60, 0.02, 0.07)
		field.add_noise(0.009, 5.0, 3, 98)
		field.paint_ground()
		field.paint(Constants.LIGHT_SAND, smoothstep(0.1, 0.6, grooves) * flank * 0.35)
		dusky = smoothstep(0.75, 0.42, reach + 0.10 * layered_noise(field.x * 0.9, field.y * 0.9, 1023, 4)) * smoothstep(0.30, 0.36, reach)
		field.paint(Constants.DARK_SAND, dusky * 0.6)
		field.paint(Constants.LIGHT_SAND, floor * 0.55)
		field.paint(Constants.DARK_SAND, smoothstep(0.55, 0.15, numpy.hypot(field.x - 0.75, field.y - 0.95)) * floor * 0.7)
		field.paint(Constants.LIGHT_SAND, smoothstep(0.90, 0.98, caldera) * smoothstep(1.18, 1.03, caldera) * 0.6)
		field.paint(Constants.CLIFF, numpy.maximum(northern, southern) * 0.55)
		field.paint(Constants.DARK_SAND, cracks * crack_zone * 0.6)
		field.paint(Constants.BLACK, smoothstep(0.35, 0.8, holes) * 0.92)
		field.mottle(0.07, 1.6)
		field.shade_hollows(0.65)
		field.paint(Constants.BLACK, smoothstep(0.55, 0.95, holes) * 0.8)
		scene.add_terrain(field, 0.5)
