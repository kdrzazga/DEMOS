import numpy

from demos.mars_trip.globals import Constants
from demos.mars_trip.rover_starts import ROVER_STARTS
from height_field import HeightField
from noise import blend, gradient_noise, layered_noise, ridged_noise, smoothstep
from pathfinder_lander import PathfinderLander
from rocks import RockMaker, settle_rocks
from sojourner import Sojourner


class ChrysePlanitia:

	def __init__(self):
		self.crater_place = (3.3, 2.5)
		self.crater_radius = 1.35
		self.scarp = ((-7.5, -1.6), (-6.0, -0.7), (-4.3, 0.5), (-2.6, 1.9), (-1.0, 3.4), (0.3, 4.6), (1.4, 6.2))
		self.ripple_spacing = 0.33
		self.lander_place = (-1.3, -3.1)
		self.lander_turn = 185.0
		self.lander_scale = 1.30
		self.yogi_place = (2.35, -1.45)
		self.yogi_size = 0.85
		start = ROVER_STARTS["chryse_planitia"]
		self.rover_place, self.rover_turn, self.rover_scale = start.place, start.turn, start.scale
		self.track = ((-0.95, -1.35), (-0.6, -1.75), (0.1, -1.60), (0.95, -1.35))
		self.small_craters = ((-5.2, -3.9, 0.22, 0.09), (-4.9, -2.5, 0.11, 0.06), (5.2, -0.6, 0.20, 0.10), (-5.1, 4.1, 0.24, 0.10),
							  (1.0, 1.9, 0.13, 0.07), (5.5, 4.5, 0.17, 0.08), (-1.4, 0.3, 0.16, 0.08), (4.4, -4.2, 0.25, 0.08))

	def _add_crater(self, field):
		reach = field.add_crater(self.crater_place, self.crater_radius, 0.46, 0.20, 0.62, 0.03, 0.6)
		outside = smoothstep(0.98, 1.25, reach)
		angle = numpy.arctan2(field.y - self.crater_place[1], field.x - self.crater_place[0])
		rays = numpy.abs(gradient_noise(angle * 13.0, reach * 1.6, 77))
		field.heights += 0.05 * rays * smoothstep(2.3, 1.4, reach) * outside
		slump = smoothstep(0.60, 0.70, reach) * smoothstep(0.92, 0.80, reach)
		field.heights += 0.025 * slump * numpy.sin(reach * 55.0 + 9.0 * gradient_noise(field.x * 1.5, field.y * 1.5, 4))
		return reach

	def _add_dunes(self, field):
		distance, side, along = field.distance_to_line(self.scarp)
		edge = distance * side + 0.10 * layered_noise(field.x * 1.3, field.y * 1.3, 15, 4)
		descent, rise = smoothstep(-0.45, 0.12, edge), smoothstep(1.70, 2.35, edge)
		wall = descent * (1.0 - descent) * 4.0
		crags = ridged_noise(field.x * 2.0, field.y * 2.0, 44, 4) - 1.0
		field.heights += -0.60 * descent + 0.45 * rise + 0.11 * crags * wall
		place = along + edge * 0.28 + 0.22 * gradient_noise(along * 0.9, edge * 1.1, 8) + 0.05 * gradient_noise(along * 4.0, edge * 2.0, 9)
		number = numpy.floor(place / self.ripple_spacing)
		phase = place / self.ripple_spacing - number
		crest = numpy.where(phase < 0.68, (phase / 0.68) ** 1.6, ((1.0 - phase) / 0.32) ** 1.2)
		reach = 1.68 + 0.34 * gradient_noise(number * 0.61 + 0.3, number * 0.0 + 0.5, 18)
		bed = smoothstep(0.02, 0.28, edge) * smoothstep(reach, reach - 0.55, edge)
		field.heights += 0.19 * crest * bed
		return edge, wall, crags, bed, crest

	def _level_landing_site(self, field):
		for (x, y), radius in ((self.lander_place, 1.9), (self.rover_place, 0.85)):
			level = field.height_at(x, y)
			nearness = smoothstep(radius * 1.5, radius * 0.8, numpy.hypot(field.x - x, field.y - y))
			field.heights = blend(field.heights, level, nearness)

	def _press_tracks(self, field):
		distance, _, along = field.distance_to_line(self.track)
		ruts = numpy.exp(-((distance - 0.31) / 0.055) ** 2)
		field.heights -= ruts * (0.026 + 0.010 * numpy.sin(along * 75.0))
		return ruts

	def _place_machines(self, scene, field):
		scene.add_rover(Sojourner(), self.rover_scale, self.rover_turn, (*self.rover_place, field.height_at(*self.rover_place) - 0.01))
		place = (*self.lander_place, field.height_at(*self.lander_place) + 0.02)
		lander, airbags = PathfinderLander().parts()
		scene.add_shape("lander", lander.placed(self.lander_scale, self.lander_turn, position=place), 35)
		scene.add_shape("airbags", airbags.placed(self.lander_scale, self.lander_turn, position=place))

	def _place_rocks(self, scene, field):
		maker = RockMaker(21)
		x, y = self.yogi_place
		yogi = maker.rock(self.yogi_size, 5, 12, 0.35, 0.16, (1.15, 0.95, 0.98))
		yogi.colors = blend(yogi.colors, numpy.array(Constants.DARK_SAND), 0.35)
		scene.add_shape("yogi", yogi.placed(turn=35.0, tilt_y=-8.0, position=(x, y, field.height_at(x, y) + self.yogi_size * 0.5)), 38)
		clear = [(x, y, self.yogi_size * 1.15), (*self.rover_place, 0.65), (*self.lander_place, 1.75)]
		clear += [(*point, 0.45) for point in self.track] + [(-1.45, -1.1, 0.75)]
		clear += [(*self.crater_place, self.crater_radius * 1.25)]
		clear += [(first_x - 0.75, first_y + 0.75, 1.25) for first_x, first_y in self.scarp]
		pile, footprints = maker.strew(field, 520, 0.035, 0.30, clear)
		scene.add_shape("rocks", pile, 32)
		settle_rocks(field, footprints + [(x, y, self.yogi_size)])

	def build(self, scene):
		field = HeightField(12.0, 10.0, 500, 37)
		field.add_noise(0.14, 0.3, 5)
		drifts = layered_noise(field.x * 0.6 + field.y * 0.2, field.y * 1.2, 25, 3)
		field.heights += 0.07 * smoothstep(0.0, 0.8, drifts)
		edge, wall, crags, bed, crest = self._add_dunes(field)
		for x, y, radius, depth in self.small_craters:
			field.add_crater((x, y), radius, depth, radius * 0.14, 0.2, 0.04)
		reach = self._add_crater(field)
		self._level_landing_site(field)
		field.add_noise(0.009, 5.0, 3, 77)
		ruts = self._press_tracks(field)
		field.paint_ground()
		field.paint(Constants.LIGHT_SAND, smoothstep(0.0, 0.8, drifts) * 0.4)
		halo = smoothstep(1.35, 1.7, reach) * smoothstep(2.5, 1.8, reach + 0.25 * layered_noise(field.x, field.y, 12, 4))
		field.paint(Constants.DARK_DUST, halo * 0.65)
		field.paint(Constants.LIGHT_SAND, smoothstep(0.70, 0.95, reach) * smoothstep(1.40, 1.02, reach) * 0.75)
		field.paint(Constants.SAND, smoothstep(0.72, 0.58, reach) * 0.9)
		field.paint(Constants.CLIFF, wall * smoothstep(0.2, -0.4, crags) * 0.75)
		field.paint(Constants.DUNE, bed * 0.9)
		field.paint(Constants.DUNE_CREST, bed * smoothstep(0.25, 0.85, crest))
		field.paint(Constants.DARK_SAND, ruts * 0.7)
		field.mottle(0.07, 2.0)
		self._place_machines(scene, field)
		self._place_rocks(scene, field)
		field.shade_hollows(0.5)
		scene.add_terrain(field, 0.5)
