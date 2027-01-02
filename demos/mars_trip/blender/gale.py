import numpy

from curiosity import Curiosity
from demos.mars_trip.globals import Constants
from demos.mars_trip.rover_starts import ROVER_STARTS
from height_field import HeightField
from noise import blend, gradient_noise, layered_noise, ridged_noise, smoothstep
from rocks import RockMaker, settle_rocks
from solid import Solid


class Gale:

	def __init__(self):
		self.crater_place = (0.0, 0.5)
		self.crater_radius = 3.55
		start = ROVER_STARTS["gale"]
		self.rover_place, self.rover_turn, self.rover_scale = start.place, start.turn, start.scale
		self.track = ((0.75, -1.75), (1.35, -1.72), (1.9, -1.45), (2.3, -1.0))
		self.boulder_place = (-0.75, -1.80)
		self.peak_place = (-0.15, 0.85)
		self.craters = ((-4.3, -3.9, 0.62, 0.22, 0.45), (-5.1, 3.7, 0.50, 0.16, 0.5), (4.9, 3.9, 0.55, 0.18, 0.5), (3.4, -4.1, 0.34, 0.15, 0.35),
						(0.6, -4.3, 0.26, 0.11, 0.3), (-1.9, -4.0, 0.20, 0.09, 0.3), (5.3, -1.7, 0.30, 0.12, 0.35), (4.6, -3.0, 0.16, 0.07, 0.2))

	def _add_mountain(self, field, level):
		x, y = self.crater_place
		across, up = field.x - x, field.y - y - 0.15
		wobble = 0.22 * layered_noise(field.x * 0.8, field.y * 0.8, 411, 5, 0.55)
		reach = numpy.hypot(across / 2.60, up / 1.90) + wobble
		bite = numpy.hypot((across + 0.9) / 0.9, (up + 0.95) / 0.65)
		reach += 0.30 * smoothstep(1.1, 0.2, bite)
		slope = smoothstep(1.05, 0.15, reach)
		eastern = smoothstep(0.1, 1.0, across)
		steps = 7.0
		climbing = slope * steps
		layered = (numpy.floor(climbing) + smoothstep(0.35, 1.0, climbing - numpy.floor(climbing))) / steps
		shape = blend(slope, layered, 0.35 + 0.45 * eastern)
		peak = numpy.hypot((field.x - self.peak_place[0]) / 1.45, (field.y - self.peak_place[1]) / 0.95)
		peak += 0.16 * layered_noise(field.x * 1.6, field.y * 1.6, 417, 4)
		summit = smoothstep(1.1, 0.0, peak)
		ridges = ridged_noise(field.x * 1.9 + 0.3 * field.y, field.y * 1.5, 413, 4) - 1.0
		flank = slope * (1.0 - slope) * 4.0
		mountain = 0.58 * shape + 0.62 * summit ** 1.3 * smoothstep(0.0, 0.5, slope) + 0.10 * ridges * numpy.maximum(flank, summit * 0.5)
		field.heights += mountain
		return reach, slope, summit

	def _place_rover(self, scene, field):
		x, y = self.rover_place
		scene.add_rover(Curiosity(), self.rover_scale, self.rover_turn, (x, y, field.height_at(x, y) - 0.006))

	def _place_rocks(self, scene, field):
		maker = RockMaker(71)
		maker.stone_colors = (Constants.CLIFF, Constants.DARK_SAND, Constants.STONES[1])
		x, y = self.boulder_place
		boulder = maker.rock(0.15, 4, 11, 0.3, 0.16, (1.2, 0.9, 0.8))
		scene.add_shape("boulder", boulder.placed(turn=-25.0, position=(x, y, field.height_at(x, y) + 0.07)), 38)
		footprints = [(x, y, 0.15)]
		slabs = Solid()
		while len(footprints) < 90:
			x, y, size = maker.dice.uniform(-1.9, 2.1), maker.dice.uniform(-2.25, -1.25), maker.dice.uniform(0.018, 0.055)
			if numpy.hypot(x - self.rover_place[0], y - self.rover_place[1]) < 0.58 + size:
				continue
			if any(numpy.hypot(x - other_x, y - other_y) < size + other_size for other_x, other_y, other_size in footprints):
				continue
			slab = maker.rock(size, 2, 8, 0.4, 0.12, (1.3, maker.dice.uniform(0.7, 1.1), 0.38))
			slabs.merge(slab.placed(turn=maker.dice.uniform(0.0, 360.0), position=(x, y, field.height_at(x, y) + size * 0.1)))
			footprints.append((x, y, size))
		scene.add_shape("slabs", slabs, 32)
		settle_rocks(field, footprints, 0.25)

	def build(self, scene):
		field = HeightField(12.0, 10.4, 540, 401)
		field.add_noise(0.14, 0.4, 6)
		field.heights += 0.03 * (ridged_noise(field.x * 1.2, field.y * 1.2, 403, 4) - 1.0)
		for x, y, radius, depth, flat in self.craters:
			field.add_crater((x, y), radius, depth, radius * 0.16, flat, 0.07, 0.4)
		reach = field.add_crater(self.crater_place, self.crater_radius, 0.48, 0.16, 0.80, 0.07, 0.5)
		ring = smoothstep(0.86, 0.98, reach) * smoothstep(1.55, 1.08, reach)
		field.heights += 0.10 * ring * (ridged_noise(field.x * 1.7, field.y * 1.7, 405, 4) - 0.9)
		floor = smoothstep(0.80, 0.68, reach)
		level = numpy.median(field.heights[reach < 0.6])
		field.heights = blend(field.heights, level + (field.heights - level) * 0.35, floor)
		mountain_reach, slope, summit = self._add_mountain(field, level)
		field.scatter_craters(200, 0.03, 0.13)
		field.level(self.rover_place, 0.5)
		field.add_noise(0.011, 5.0, 3, 95)
		ruts = field.press_ruts(self.track, self.rover_scale * 1.12, 0.045, 0.012, 75.0)
		field.paint_ground()
		field.paint(Constants.LIGHT_SAND, smoothstep(0.35, 1.1, field.steepness()) * 0.35)
		field.paint(Constants.SAND, floor * 0.6)
		moat = smoothstep(0.90, 1.08, mountain_reach) * smoothstep(0.86, 0.70, reach)
		northern = smoothstep(-0.9, 0.5, field.y - self.crater_place[1] + 0.5 * numpy.abs(field.x) + 0.5 * layered_noise(field.x, field.y, 421, 4))
		field.paint(Constants.DARK_DUST, moat * northern * 0.9)
		skirt_line = smoothstep(1.16, 1.05, mountain_reach) * smoothstep(0.92, 1.02, mountain_reach)
		field.paint(Constants.DARK_DUST, skirt_line * 0.55)
		field.paint(Constants.LIGHT_SAND, smoothstep(0.25, 0.85, slope) * 0.55)
		field.paint(Constants.DARK_SAND, smoothstep(0.1, 0.5, -(field.x + 0.5) * 0.5) * slope * (1.0 - summit) * 0.5)
		field.paint(Constants.LIGHT_SAND, smoothstep(0.55, 0.95, summit) * 0.6)
		field.paint(Constants.DARK_SAND, ruts * 0.6)
		field.mottle(0.08, 1.7)
		self._place_rover(scene, field)
		self._place_rocks(scene, field)
		field.shade_hollows(0.65)
		scene.add_terrain(field, 0.5)
