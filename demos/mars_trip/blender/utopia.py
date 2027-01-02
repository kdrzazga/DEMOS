import numpy

from demos.mars_trip.globals import Constants
from demos.mars_trip.rover_starts import ROVER_STARTS
from height_field import HeightField
from noise import gradient_noise, layered_noise, ridged_noise, smoothstep
from rocks import RockMaker, settle_rocks
from zhurong import Zhurong, ZhurongLander


class Utopia:

	def __init__(self):
		self.crater_place = (-1.7, 1.9)
		self.crater_radius = 1.50
		self.rippled_crater_place = (-4.75, 3.75)
		self.lander_place = (-2.2, -2.9)
		self.lander_turn = -6.0
		self.lander_scale = 1.15
		start = ROVER_STARTS["utopia"]
		self.rover_place, self.rover_turn, self.rover_scale = start.place, start.turn, start.scale
		self.track = ((0.85, -3.22), (1.7, -3.55), (2.5, -3.5), (2.9, -2.9), (3.5, -2.2), (4.6, -1.9), (7.0, -2.2))

	def _add_rippled_crater(self, field):
		reach = field.add_crater(self.rippled_crater_place, 1.0, 0.32, 0.16, 0.70, 0.05, 0.3)
		bed = smoothstep(0.82, 0.66, reach)
		place = field.x * 4.2 + field.y * 1.3 + 0.7 * gradient_noise(field.x * 1.2, field.y * 1.2, 611)
		crest = (0.5 + 0.5 * numpy.sin(place * 2.0 * numpy.pi)) ** 1.6
		field.heights += 0.05 * crest * bed
		return bed * smoothstep(0.2, 0.8, crest)

	def _add_crescent_dunes(self, field):
		dice = numpy.random.default_rng(617)
		dunes = numpy.zeros_like(field.x)
		spots = []
		while len(spots) < 78:
			x, y = dice.uniform(0.9, 5.7), dice.uniform(-0.7, 4.7)
			if any(numpy.hypot((x - other_x) * 0.8, y - other_y) < 0.30 for other_x, other_y in spots):
				continue
			spots.append((x, y))
			half_length, thickness = dice.uniform(0.15, 0.36), dice.uniform(0.045, 0.075)
			turn = dice.normal(-0.45, 0.16)
			forward = (field.x - x) * numpy.cos(turn) + (field.y - y) * numpy.sin(turn)
			sideways = (field.y - y) * numpy.cos(turn) - (field.x - x) * numpy.sin(turn)
			curved = sideways + forward ** 2 * 1.1 / half_length * 0.6 + 0.03 * gradient_noise(field.x * 5.0, field.y * 5.0, 619)
			taper = smoothstep(1.0, 0.3, numpy.abs(forward) / half_length)
			gentle = numpy.where(curved > 0.0, curved / (thickness * 0.7), curved / (thickness * 1.6))
			dunes = numpy.maximum(dunes, numpy.exp(-gentle ** 2) * taper)
		field.heights += 0.085 * dunes
		return dunes

	def _place_machines(self, scene, field):
		x, y = self.lander_place
		lander = ZhurongLander().shape().placed(self.lander_scale, self.lander_turn, position=(x, y, field.height_at(x, y) - 0.005))
		scene.add_shape("lander", lander, 35)
		x, y = self.rover_place
		scene.add_rover(Zhurong(), self.rover_scale, self.rover_turn, (x, y, field.height_at(x, y) - 0.012))

	def _place_rocks(self, scene, field):
		clear = [(*self.lander_place, 1.5), (0.0, -3.1, 0.9), (*self.rover_place, 1.1), (*self.crater_place, 2.6), (3.3, 2.0, 2.9)]
		clear += [(*point, 0.65) for point in self.track]
		pile, footprints = RockMaker(61).strew(field, 330, 0.020, 0.11, clear, 3.4)
		scene.add_shape("rocks", pile, 32)
		settle_rocks(field, footprints)

	def build(self, scene):
		field = HeightField(12.0, 10.0, 560, 601)
		field.add_noise(0.07, 0.35, 5)
		ripples = self._add_rippled_crater(field)
		apron = field.distance_from(self.crater_place, 0.08) / self.crater_radius
		field.heights += 0.30 * smoothstep(1.95, 0.95, apron)
		reach = field.add_crater(self.crater_place, self.crater_radius, 0.50, 0.14, 0.62, 0.05, 0.6)
		lumps = ridged_noise(field.x * 3.2, field.y * 3.2, 605, 4) - 1.0
		field.heights += 0.045 * lumps * smoothstep(0.85, 1.0, reach) * smoothstep(1.9, 1.3, reach)
		for x, y, radius in ((-0.35, 0.55, 0.14), (-3.9, 1.3, 0.12), (-4.9, -0.9, 0.16), (-5.2, -3.9, 0.20), (4.9, -4.3, 0.18), (0.3, 4.4, 0.10)):
			field.add_crater((x, y), radius, radius * 0.45, radius * 0.14, 0.2)
		dunes = self._add_crescent_dunes(field)
		field.scatter_craters(60, 0.02, 0.07)
		field.level(self.lander_place, 1.5)
		field.level((0.1, -3.14), 1.1)
		field.level(self.rover_place, 1.1)
		field.add_noise(0.008, 5.0, 3, 99)
		ruts = field.press_ruts(self.track, self.rover_scale * 0.66, 0.085, 0.022, 55.0)
		field.paint_ground()
		field.paint(Constants.LIGHT_SAND, smoothstep(0.80, 0.95, reach) * smoothstep(1.25, 1.0, reach) * 0.7)
		eastern = smoothstep(0.1, 1.2, field.x - self.crater_place[0] - 0.5 * (field.y - self.crater_place[1]))
		slope = smoothstep(1.02, 1.12, reach) * smoothstep(1.95, 1.35, reach + 0.2 * layered_noise(field.x, field.y, 621, 4))
		field.paint(Constants.DARK_DUST, slope * eastern * 0.85)
		field.paint(Constants.DARK_SAND, smoothstep(0.7, 2.0, field.x) * smoothstep(-1.2, 0.0, field.y) * 0.5)
		field.paint(Constants.DUNE, smoothstep(0.12, 0.45, dunes) * 0.9)
		field.paint(Constants.DUNE_CREST, numpy.maximum(smoothstep(0.35, 0.85, dunes), ripples * 0.7))
		field.paint(Constants.DARK_SAND, ruts * 0.7)
		field.mottle(0.07, 1.9)
		self._place_machines(scene, field)
		self._place_rocks(scene, field)
		field.shade_hollows(0.5)
		scene.add_terrain(field, 0.5)
