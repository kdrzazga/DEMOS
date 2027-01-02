import numpy

from demos.mars_trip.globals import Constants
from demos.mars_trip.rover_starts import ROVER_STARTS
from height_field import HeightField
from ingenuity import Ingenuity
from noise import blend, gradient_noise, layered_noise, ridged_noise, smoothstep
from perseverance import Perseverance
from rocks import RockMaker, settle_rocks


class Jezero:

	def __init__(self):
		self.crater_place = (-1.5, 1.7)
		self.crater_radius = 2.35
		self.inlet = ((-7.0, 4.6), (-5.6, 3.9), (-4.9, 3.3), (-4.2, 3.0), (-3.3, 2.75))
		self.outlet = ((0.5, 2.6), (1.3, 3.1), (1.9, 3.0), (2.5, 3.5), (3.2, 3.3), (3.9, 3.9), (4.7, 3.8), (5.4, 4.3), (7.0, 4.4))
		self.delta_place = (-3.35, 2.75)
		self.mountain_place = (1.0, -0.15)
		start = ROVER_STARTS["jezero"]
		self.rover_place, self.rover_turn, self.rover_scale = start.place, start.turn, start.scale
		self.helicopter_place = (-0.9, -3.5)
		self.helicopter_scale = 1.35
		self.track = ((2.5, -3.2), (3.5, -2.75), (4.6, -2.6), (7.0, -2.9))

	def _carve(self, field, path, width, level, climb, seed):
		distance, _, along = field.distance_to_line(path)
		ragged = distance + 0.06 * layered_noise(field.x * 2.5, field.y * 2.5, seed, 4)
		floor = smoothstep(width * 1.6, width * 0.7, ragged)
		field.heights = blend(field.heights, numpy.minimum(field.heights, level + climb * along), floor)
		return floor

	def _add_delta(self, field, reach):
		across, up = field.x - self.delta_place[0], field.y - self.delta_place[1]
		angle = numpy.arctan2(up, across) + 0.45
		distance = numpy.hypot(across, up)
		lobes = 1.25 + 0.30 * gradient_noise(angle * 2.6, angle * 0.0 + 0.3, 521) + 0.10 * layered_noise(field.x * 3.0, field.y * 3.0, 523, 3)
		fan = smoothstep(1.0, 0.86, distance / lobes) * smoothstep(1.25, 0.75, numpy.abs(angle)) * smoothstep(0.98, 0.86, reach)
		channels = numpy.abs(gradient_noise(angle * 7.0, distance * 1.3, 525))
		field.heights += fan * (0.17 - 0.05 * distance + 0.05 * smoothstep(0.0, 0.25, channels))
		return fan

	def _place_machines(self, scene, field):
		x, y = self.rover_place
		scene.add_rover(Perseverance(), self.rover_scale, self.rover_turn, (x, y, field.height_at(x, y) - 0.012))
		x, y = self.helicopter_place
		scene.add_helicopter(Ingenuity(), self.helicopter_scale, 18.0, (x, y, field.height_at(x, y) - 0.003))

	def _place_rocks(self, scene, field):
		clear = [(*self.rover_place, 1.15), (*self.helicopter_place, 0.55), (*self.crater_place, 2.75), (*self.mountain_place, 1.0)]
		clear += [(*point, 0.75) for point in self.track[1:3]]
		paving = RockMaker(53)
		paving.stone_colors = (Constants.LIGHT_SAND, Constants.FRAME)
		slabs = [(x, y, radius) for x, y, radius in clear]
		pile, footprints = self._strew_slabs(paving, field, slabs)
		scene.add_shape("slabs", pile, 32)
		stones, stone_footprints = RockMaker(51).strew(field, 420, 0.022, 0.12, clear, 3.0)
		scene.add_shape("rocks", stones, 32)
		settle_rocks(field, stone_footprints)
		settle_rocks(field, footprints, 0.2)

	def _strew_slabs(self, maker, field, clear):
		pile, footprints = maker.strew(field, 1, 0.1, 0.11, clear)
		while len(footprints) < 75:
			x, y = maker.dice.uniform(-5.7, 5.7), maker.dice.uniform(-4.8, -1.4)
			size = maker.dice.uniform(0.07, 0.21)
			if any(numpy.hypot(x - spot_x, y - spot_y) < radius + size for spot_x, spot_y, radius in clear):
				continue
			slab = maker.rock(size, 3, 8, 0.25, 0.12, (1.3, maker.dice.uniform(0.8, 1.2), 0.26))
			pile.merge(slab.placed(turn=maker.dice.uniform(0.0, 360.0), position=(x, y, field.height_at(x, y) + size * 0.06)))
			footprints.append((x, y, size))
		return pile, footprints

	def build(self, scene):
		field = HeightField(12.0, 10.2, 530, 501)
		field.add_noise(0.12, 0.4, 6)
		rugged = smoothstep(1.2, 3.2, field.x) * smoothstep(-1.9, -0.9, field.y)
		field.heights += field.add_knobs(230, (1.6, 6.2, -1.6, 5.3), 0.07, 0.24, 0.95, 503) * rugged
		field.heights += 0.04 * (ridged_noise(field.x * 1.2, field.y * 1.2, 505, 4) - 1.0) * smoothstep(-2.0, -0.8, field.y)
		reach = field.add_crater(self.crater_place, self.crater_radius, 0.42, 0.16, 0.76, 0.06, 0.45)
		level = numpy.median(field.heights[reach < 0.6])
		floor = smoothstep(0.84, 0.70, reach)
		field.heights = blend(field.heights, level + (field.heights - level) * 0.4, floor)
		mountain = field.distance_from(self.mountain_place, 0.10)
		field.heights += 0.60 * smoothstep(1.05, 0.10, mountain) - 0.10 * smoothstep(0.20, 0.08, mountain)
		inlet = self._carve(field, self.inlet[::-1], 0.17, level + 0.16, 0.05, 511)
		outlet = self._carve(field, self.outlet, 0.13, level + 0.20, -0.02, 513)
		fan = self._add_delta(field, reach)
		dark_reach = field.add_crater((-0.75, 1.45), 0.13, 0.11, 0.03, 0.2)
		field.scatter_craters(80, 0.025, 0.09)
		field.level(self.rover_place, 1.15)
		field.level(self.helicopter_place, 0.6)
		field.add_noise(0.008, 5.0, 3, 97)
		ruts = field.press_ruts(self.track, self.rover_scale * 1.12, 0.10, 0.022, 60.0)
		field.paint_ground()
		field.paint(Constants.LIGHT_SAND, smoothstep(0.4, 1.2, field.steepness()) * 0.4)
		field.paint(Constants.DARK_SAND, floor * 0.35)
		patches = layered_noise(field.x * 1.1, field.y * 1.1, 531, 5, 0.6)
		field.paint(Constants.DARK_DUST, smoothstep(0.0, 0.6, patches + 0.25 * smoothstep(0.35, 0.75, reach)) * floor * 0.7)
		field.paint(Constants.LIGHT_SAND, fan * 0.85)
		field.paint(Constants.DARK_SAND, numpy.maximum(inlet, outlet) * (1.0 - fan) * 0.6)
		field.paint(Constants.DARK_DUST, smoothstep(0.9, 0.5, dark_reach) * 0.9)
		field.paint(Constants.DARK_SAND, ruts * 0.75)
		field.mottle(0.08, 1.8)
		self._place_machines(scene, field)
		self._place_rocks(scene, field)
		field.shade_hollows(0.6)
		scene.add_terrain(field, 0.5)
