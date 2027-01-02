import numpy

from demos.mars_trip.globals import Constants
from demos.mars_trip.rover_starts import ROVER_STARTS
from height_field import HeightField
from noise import blend, gradient_noise, layered_noise, ridged_noise, smoothstep
from opportunity import Opportunity


class Gusev:

	def __init__(self):
		self.crater_place = (-0.4, 1.3)
		self.crater_radius = 2.55
		self.valley = ((0.0, -0.6), (0.35, -1.35), (1.0, -1.9), (1.9, -2.2), (2.55, -2.75), (2.5, -3.5), (2.1, -4.2), (2.3, -4.9), (2.8, -7.0))
		start = ROVER_STARTS["gusev"]
		self.rover_place, self.rover_turn, self.rover_scale = start.place, start.turn, start.scale
		self.track = ((-1.15, 1.75), (-1.6, 1.96), (-1.95, 2.3), (-1.9, 2.75))
		self.volcano_place = (-4.5, 4.2)
		self.craters = ((-4.9, 0.9, 0.46, 0.18, 0.3), (-4.35, 0.6, 0.30, 0.13, 0.3), (-4.6, -1.5, 0.50, 0.24, 0.35), (2.5, 3.9, 0.55, 0.16, 0.5),
						(3.9, 2.4, 0.38, 0.17, 0.3), (-2.9, 4.1, 0.42, 0.12, 0.5), (-2.7, -2.3, 0.33, 0.13, 0.4), (-0.7, -2.6, 0.40, 0.17, 0.35),
						(-1.7, -3.9, 0.48, 0.10, 0.6), (4.5, -1.2, 0.42, 0.14, 0.45), (0.4, -4.1, 0.34, 0.14, 0.4), (4.7, -4.0, 0.52, 0.18, 0.4),
						(-4.6, -4.1, 0.40, 0.09, 0.6), (5.1, 4.2, 0.34, 0.14, 0.3), (0.9, -1.15, 0.30, 0.10, 0.4), (4.2, 0.6, 0.22, 0.09, 0.3))

	def _add_volcano(self, field):
		reach = field.distance_from(self.volcano_place, 0.10)
		cone = 0.62 * smoothstep(1.25, 0.20, reach)
		grooves = ridged_noise(field.x * 2.5, field.y * 2.5, 61, 3) - 1.0
		field.heights += cone + 0.08 * grooves * smoothstep(1.2, 0.8, reach) * smoothstep(0.25, 0.5, reach)
		field.heights -= 0.24 * smoothstep(0.42, 0.28, reach)

	def _carve_valley(self, field, level):
		distance, _, along = field.distance_to_line(self.valley)
		ragged = distance + 0.07 * layered_noise(field.x * 2.2, field.y * 2.2, 71, 4)
		width = 0.25 + 0.05 * gradient_noise(along * 1.1, along * 0.0 + 0.4, 72)
		floor = smoothstep(width * 1.55, width * 0.75, ragged)
		bottom = level + 0.02 + 0.03 * along
		field.heights = blend(field.heights, numpy.minimum(field.heights, bottom), floor)
		return floor, floor * (1.0 - floor) * 4.0

	def _place_rover(self, scene, field):
		x, y = self.rover_place
		scene.add_rover(Opportunity(), self.rover_scale, self.rover_turn, (x, y, field.height_at(x, y) - 0.006))

	def build(self, scene):
		field = HeightField(12.0, 10.6, 520, 211)
		field.add_noise(0.13, 0.4, 6)
		field.heights += 0.035 * (ridged_noise(field.x * 0.9, field.y * 0.9, 213, 4) - 1.0)
		for x, y, radius, depth, flat in self.craters:
			field.add_crater((x, y), radius, depth, radius * 0.16, flat, 0.07, 0.4)
		self._add_volcano(field)
		reach = field.add_crater(self.crater_place, self.crater_radius, 0.30, 0.15, 0.80, 0.08, 0.45)
		floor_share = smoothstep(0.86, 0.72, reach)
		level = field.height_at(*self.crater_place)
		field.heights = blend(field.heights, level + (field.heights - level) * 0.25, floor_share)
		valley_floor, valley_bank = self._carve_valley(field, level)
		mouth = numpy.hypot(field.x - 0.0, field.y + 0.35)
		field.heights += field.add_knobs(70, (-0.7, 0.7, -0.75, 0.15), 0.04, 0.10, 0.9, 75) * smoothstep(0.9, 0.5, mouth)
		field.add_crater((0.75, 1.15), 0.42, 0.04, 0.04, 0.75, 0.05)
		field.add_crater((-0.7, 2.5), 0.07, 0.05, 0.02, 0.1)
		field.scatter_craters(260, 0.03, 0.17)
		field.level(self.rover_place, 0.6)
		field.add_noise(0.011, 5.0, 3, 80)
		ruts = field.press_ruts(self.track, self.rover_scale * 0.52, 0.045, 0.012, 75.0)
		field.paint_ground()
		field.paint(Constants.LIGHT_SAND, smoothstep(0.4, 1.2, field.steepness()) * 0.45)
		field.paint(Constants.SAND, floor_share * 0.75)
		streak = numpy.hypot((field.x + 0.25 + 0.35 * (field.y - 2.2)) / 0.75, (field.y - 2.2) / 1.25)
		streak += 0.30 * layered_noise(field.x * 1.2, field.y * 1.2, 82, 4)
		field.paint(Constants.DARK_DUST, smoothstep(1.05, 0.35, streak) * smoothstep(0.95, 0.80, reach) * 0.85)
		trail = numpy.hypot((field.x + 1.1) / 0.32, (field.y - 0.2) / 0.75) + 0.3 * layered_noise(field.x * 2.0, field.y * 2.0, 83, 4)
		field.paint(Constants.DARK_DUST, smoothstep(1.0, 0.3, trail) * floor_share * 0.6)
		field.paint(Constants.DARK_SAND, valley_floor * 0.6)
		field.paint(Constants.CLIFF, valley_bank * 0.35)
		field.paint(Constants.DARK_SAND, ruts * 0.6)
		field.mottle(0.08, 1.6)
		self._place_rover(scene, field)
		field.shade_hollows(0.65)
		scene.add_terrain(field, 0.5)
