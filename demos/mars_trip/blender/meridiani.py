import numpy

from demos.mars_trip.globals import Constants
from demos.mars_trip.rover_starts import ROVER_STARTS
from height_field import HeightField
from noise import blend, gradient_noise, layered_noise, ridged_noise, smoothstep
from opportunity import Opportunity
from rocks import RockMaker, settle_rocks


class Meridiani:

	def __init__(self):
		self.crater_place = (1.7, 1.7)
		self.crater_radius = 2.45
		self.small_crater_place = (-3.0, 3.9)
		self.ring_crater_place = (-4.4, -3.3)
		self.ghost_place = (4.7, -2.6)
		start = ROVER_STARTS["meridiani"]
		self.rover_place, self.rover_turn, self.rover_scale = start.place, start.turn, start.scale
		self.track = ((-0.5, -3.1), (0.6, -2.55), (1.9, -2.45), (3.0, -3.1), (4.2, -4.2), (5.2, -5.4))

	def _add_mesas(self, field):
		region = numpy.hypot((field.x + 4.7) / 2.1, (field.y - 0.7) / 2.3)
		rough = layered_noise(field.x * 0.9, field.y * 0.9, 311, 5, 0.55)
		plateau = smoothstep(0.02, 0.16, rough + 0.35 * smoothstep(1.3, 0.3, region) - 0.25) * smoothstep(1.35, 0.95, region)
		steps = 5.0
		climbing = plateau * steps
		layers = (numpy.floor(climbing) + smoothstep(0.55, 1.0, climbing - numpy.floor(climbing))) / steps
		field.heights += 0.25 * layers + 0.03 * plateau * (ridged_noise(field.x * 2.6, field.y * 2.6, 313, 4) - 1.0)
		return plateau

	def _add_main_crater(self, field):
		reach = field.add_crater(self.crater_place, self.crater_radius, 0.44, 0.11, 0.62, 0.11, 0.5)
		angle = numpy.arctan2(field.y - self.crater_place[1], field.x - self.crater_place[0])
		scallops = gradient_noise(numpy.cos(angle) * 5.0 + 9.0, numpy.sin(angle) * 5.0, 317)
		bench = smoothstep(0.66, 0.72, reach + 0.05 * scallops) * smoothstep(0.98, 0.88, reach + 0.05 * scallops)
		field.heights += 0.05 * bench * (ridged_noise(field.x * 3.0, field.y * 3.0, 319, 4) - 0.8)
		floor = smoothstep(0.74, 0.60, reach)
		ripples = ridged_noise(field.x * 2.0 + field.y * 0.8, field.y * 4.0 - field.x, 321, 3) - 1.0
		field.heights += 0.035 * ripples * floor
		return reach

	def _add_ring_crater(self, field):
		reach = field.add_crater(self.ring_crater_place, 1.15, 0.22, 0.12, 0.72, 0.04, 0.3)
		rings = smoothstep(0.80, 0.70, reach)
		field.heights += rings * (0.10 * (1.0 - reach) + 0.022 * numpy.sin(reach * 42.0))
		return rings, reach

	def _place_rover(self, scene, field):
		x, y = self.rover_place
		scene.add_rover(Opportunity(), self.rover_scale, self.rover_turn, (x, y, field.height_at(x, y) - 0.012))

	def _place_rocks(self, scene, field):
		maker = RockMaker(33)
		place = (-1.72, -3.50)
		boulder = maker.rock(0.24, 4, 11, 0.25, 0.16, (1.2, 0.9, 0.85))
		scene.add_shape("boulder", boulder.placed(turn=20.0, position=(*place, field.height_at(*place) + 0.13)), 38)
		clear = [(*self.rover_place, 1.15), (*place, 0.35), (*self.crater_place, 2.9), (*self.ring_crater_place, 1.4), (-4.7, 0.7, 2.1)]
		clear += [(*point, 0.55) for point in self.track[1:]]
		pile, footprints = maker.strew(field, 300, 0.025, 0.13, clear, 3.2)
		scene.add_shape("rocks", pile, 32)
		settle_rocks(field, footprints + [(*place, 0.24)])

	def build(self, scene):
		field = HeightField(12.0, 10.0, 520, 301)
		field.add_noise(0.09, 0.35, 5)
		plateau = self._add_mesas(field)
		field.add_crater(self.ghost_place, 1.25, 0.05, 0.05, 0.85, 0.05)
		small_reach = field.add_crater(self.small_crater_place, 0.72, 0.30, 0.09, 0.35, 0.05, 0.4)
		field.add_crater((-1.75, 4.35), 0.24, 0.10, 0.04, 0.3)
		field.add_crater((5.2, 3.7), 0.22, 0.09, 0.03, 0.3)
		ring_share, ring_reach = self._add_ring_crater(field)
		reach = self._add_main_crater(field)
		field.scatter_craters(45, 0.03, 0.12)
		field.level(self.rover_place, 1.15)
		field.add_noise(0.009, 5.0, 3, 90)
		ruts = field.press_ruts(self.track, self.rover_scale * 0.52, 0.075, 0.022, 70.0)
		field.paint_ground()
		field.paint(Constants.LIGHT_SAND, numpy.maximum(plateau * 0.85, smoothstep(1.5, 1.0, ring_reach) * 0.5))
		field.paint(Constants.DARK_SAND, ring_share * smoothstep(-0.2, 0.8, numpy.sin(ring_reach * 42.0)) * 0.5)
		field.paint(Constants.LIGHT_SAND, smoothstep(0.66, 0.80, reach) * smoothstep(1.35, 1.0, reach) * 0.85)
		red_cliff = smoothstep(0.84, 0.92, reach) * smoothstep(1.03, 0.96, reach)
		red_cliff *= smoothstep(-0.25, 0.25, gradient_noise(field.x * 0.9, field.y * 0.9, 331) + 0.15)
		field.paint(Constants.CLIFF, red_cliff * 0.65)
		dark = reach + 0.16 * layered_noise(field.x * 1.3, field.y * 1.3, 333, 4)
		field.paint(Constants.DARK_DUST, smoothstep(0.80, 0.52, dark) * 0.95)
		spot = numpy.hypot(field.x - self.small_crater_place[0] + 0.22, field.y - self.small_crater_place[1]) / 0.32
		field.paint(Constants.DARK_DUST, smoothstep(1.0, 0.5, spot) * smoothstep(0.95, 0.7, small_reach) * 0.9)
		field.paint(Constants.DARK_SAND, ruts * 0.7)
		field.mottle(0.07, 1.8)
		self._place_rover(scene, field)
		self._place_rocks(scene, field)
		field.shade_hollows(0.6)
		scene.add_terrain(field, 0.5)
