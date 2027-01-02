import math

import numpy

from curiosity import Curiosity
from demos.mars_trip.globals import Constants
from demos.mars_trip.rover_starts import ROVER_STARTS
from height_field import HeightField
from ingenuity import Ingenuity
from noise import layered_noise, ridged_noise, smoothstep
from opportunity import Opportunity
from perseverance import Perseverance
from rocks import RockMaker, settle_rocks
from solid import Solid


class LandingSite:

	def __init__(self, name, rover, seed):
		self.start = ROVER_STARTS[name]
		self.rover = rover
		self.seed = seed
		self.side = 30.0
		self.columns = 480
		self.rock_reach = 11.5
		self.relief_ends = 14.0
		self.maker = RockMaker(seed)
		self.footprints = []
		self.clear = []
		turn = math.radians(self.start.turn)
		self.forward = numpy.array((math.cos(turn), math.sin(turn)))
		self.sideways = numpy.array((-math.sin(turn), math.cos(turn)))

	def ahead(self, distance, aside=0.0):
		return tuple(self.forward * distance + self.sideways * aside)

	def _keep_path_clear(self, backward, forward):
		for distance in numpy.arange(-backward, forward, 0.4):
			self.clear.append((*self.ahead(distance), self.start.half_width + 0.25))

	def _strew(self, name, scene, field, count, smallest, largest, proportions=None, dust=0.45, crowding=2.6):
		pile = Solid()
		placed = attempts = 0
		while placed < count and attempts < count * 30:
			attempts += 1
			size = smallest * (largest / smallest) ** (self.maker.dice.random() ** crowding)
			reach, angle = self.rock_reach * math.sqrt(self.maker.dice.random()), self.maker.dice.uniform(0.0, math.tau)
			x, y = reach * math.cos(angle), reach * math.sin(angle)
			if any(math.hypot(x - spot_x, y - spot_y) < radius + size for spot_x, spot_y, radius in self.clear):
				continue
			if any(math.hypot(x - spot_x, y - spot_y) < radius + size * 0.8 for spot_x, spot_y, radius in self.footprints):
				continue
			detail = 4 if size > 0.3 else 3 if size > 0.12 else 2
			rock = self.maker.rock(size, detail, dust=dust, proportions=proportions)
			sink = 0.1 if proportions else 0.25
			pile.merge(rock.placed(turn=self.maker.dice.uniform(0.0, 360.0), position=(x, y, field.height_at(x, y) + size * sink)))
			self.footprints.append((x, y, size))
			placed += 1
		scene.add_shape(name, pile, 32)

	def _boulder(self, scene, field, place, size):
		boulder = self.maker.rock(size, 5, 12, 0.3, 0.15, (1.2, 0.9, 0.85))
		scene.add_shape("boulder", boulder.placed(turn=30.0, position=(*place, field.height_at(*place) + size * 0.5)), 38)
		self.footprints.append((*place, size))

	def _track(self):
		points = [(0.0, 0.0)]
		for distance, aside in ((2.5, 0.1), (5.0, 0.7), (7.5, 1.9), (10.5, 3.9), (16.0, 8.0)):
			points.append(self.ahead(-distance, aside))
		return points

	def shape_ground(self, field):
		pass

	def add_things(self, scene, field):
		pass

	def build(self, scene):
		field = HeightField(self.side, self.side, self.columns, self.seed)
		field.add_noise(0.16, 0.13, 5)
		self.shape_ground(field)
		field.level((0.0, 0.0), 1.6)
		field.add_noise(0.012, 1.6, 3, 60)
		ruts = field.press_ruts(self._track(), self.start.wheel_side, 0.11, 0.030, 24.0)
		ruts *= smoothstep(-self.start.rear * 0.4, -self.start.rear, field.x * self.forward[0] + field.y * self.forward[1])
		reach = numpy.hypot(field.x, field.y)
		field.heights *= smoothstep(self.relief_ends, self.relief_ends * 0.6, reach)
		field.paint_ground()
		patches = layered_noise(field.x * 0.35, field.y * 0.35, self.seed + 30, 5, 0.6)
		field.paint(Constants.DARK_SAND, smoothstep(0.0, 0.7, patches) * 0.45)
		field.paint(Constants.DARK_SAND, ruts * 0.6)
		field.mottle(0.10, 1.4)
		scene.add_rover(self.rover, 1.0, self.start.turn, (0.0, 0.0, field.height_at(0.0, 0.0) - 0.01))
		self.add_things(scene, field)
		settle_rocks(field, self.footprints, 0.3)
		field.shade_hollows(0.5)
		scene.add("terrain", *field.surface())


class MeridianiSite(LandingSite):

	def __init__(self):
		super().__init__("meridiani_site", Opportunity(), 2001)

	def shape_ground(self, field):
		ripples = ridged_noise(field.x * 0.55 + field.y * 0.15, field.y * 0.22, 2003, 2) - 1.0
		field.heights += 0.05 * ripples

	def add_things(self, scene, field):
		self._boulder(scene, field, self.ahead(1.36, 0.10), 0.25)
		self._keep_path_clear(6.0, 2.0)
		self._strew("rocks", scene, field, 260, 0.02, 0.22, crowding=3.2)


class GusevSite(LandingSite):

	def __init__(self):
		super().__init__("gusev_site", Opportunity(), 2101)

	def shape_ground(self, field):
		field.add_crater(self.ahead(5.6), 1.9, 0.55, 0.16, 0.25, 0.06, 0.3)
		field.add_crater(self.ahead(-4.0, -6.0), 1.1, 0.30, 0.09, 0.25, 0.06)

	def add_things(self, scene, field):
		self._keep_path_clear(6.5, 4.0)
		self._strew("rocks", scene, field, 420, 0.03, 0.42, crowding=2.8)


class GaleSite(LandingSite):

	def __init__(self):
		super().__init__("gale_site", Curiosity(), 2201)
		self.maker.stone_colors = (Constants.CLIFF, Constants.DARK_SAND, Constants.STONES[1])

	def add_things(self, scene, field):
		self._boulder(scene, field, self.ahead(6.3, 0.3), 0.75)
		self._keep_path_clear(6.5, 5.0)
		self._strew("slabs", scene, field, 170, 0.08, 0.50, (1.3, 0.9, 0.34), crowding=1.8)
		self._strew("rocks", scene, field, 220, 0.025, 0.16)


class JezeroSite(LandingSite):

	def __init__(self):
		super().__init__("jezero_site", Perseverance(), 2301)
		self.helicopter_place = self.ahead(6.5, -0.3)

	def add_things(self, scene, field):
		x, y = self.helicopter_place
		scene.add_helicopter(Ingenuity(), 1.0, 18.0, (x, y, field.height_at(x, y) + 0.004))
		self.clear.append((x, y, 0.75))
		self._keep_path_clear(6.5, 6.0)
		dark_stones, self.maker.stone_colors = self.maker.stone_colors, (Constants.LIGHT_SAND, Constants.FRAME)
		self._strew("slabs", scene, field, 130, 0.10, 0.45, (1.3, 1.0, 0.26), 0.25, 1.6)
		self.maker.stone_colors = dark_stones
		self._strew("rocks", scene, field, 330, 0.02, 0.18)
