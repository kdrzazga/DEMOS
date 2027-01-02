import numpy

from demos.mars_trip.globals import Constants
from height_field import HeightField
from noise import gradient_noise, layered_noise, ridged_noise, smoothstep


class TerraSirenum:

	def __init__(self):
		self.picture_scale = 12.0 / 474.0

	def _place(self, across, down):
		return (across - 237.0) * self.picture_scale, (50.0 - down) * self.picture_scale

	def build(self, scene):
		scale = self.picture_scale
		field = HeightField(12.0, 5.7, 560, 11)
		field.add_noise(0.10, 0.5, 6)
		ridges = ridged_noise(field.x * 1.1 + field.y * 0.6, field.y * 0.9 - field.x * 0.5, 23, 5)
		rugged = smoothstep(-1.2, 1.0, field.x) * smoothstep(5.4, 3.4, field.x)
		field.heights += 0.13 * (ridges - 1.0) * (0.25 + 0.75 * rugged)
		ghost = self._place(345, 47)
		field.add_crater(ghost, 21 * scale, 0.10, 0.05, 0.6, 0.10)
		basin = self._place(135, 65)
		reach = field.add_crater(basin, 98 * scale, 0.36, 0.13, 0.70, 0.05, 0.35)
		second = self._place(292, 8)
		second_reach = field.add_crater(second, 46 * scale, 0.30, 0.10, 0.58, 0.05, 0.35)
		field.add_crater(self._place(195, 46), 23 * scale, 0.22, 0.09, 0.42, 0.05, 0.3)
		for across, down, radius in ((123, 37, 5), (236, 17, 9), (363, 100, 5), (400, 138, 6), (455, 128, 6), (437, 62, 5),
									 (385, 125, 4), (120, 118, 3), (330, 118, 4), (20, 20, 4), (30, 120, 5)):
			field.add_crater(self._place(across, down), radius * scale, radius * scale * 0.5, radius * scale * 0.15, 0.1, 0.03)
		field.scatter_craters(90, 0.02, 0.07)
		field.add_noise(0.012, 5.0, 3, 70)
		field.paint_ground()
		eastward = smoothstep(0.5, 5.5, field.x + 0.6 * gradient_noise(field.x * 0.6, field.y * 0.6, 3))
		field.paint(Constants.DARK_SAND, 0.5 * eastward)
		field.paint(Constants.LIGHT_SAND, smoothstep(0.4, 1.3, field.steepness()) * 0.4)
		field.paint(Constants.SAND, smoothstep(0.78, 0.6, reach) * 0.7)
		field.paint(Constants.SAND, smoothstep(0.7, 0.5, second_reach) * 0.7)
		dust = self._place(118, 70)
		spread = numpy.hypot((field.x - dust[0]) / 1.0, (field.y - dust[1]) / 0.75)
		spread += 0.45 * layered_noise(field.x * 1.3, field.y * 1.3, 91, 5, 0.6)
		field.paint(Constants.DARK_DUST, smoothstep(1.0, 0.25, spread) * smoothstep(0.85, 0.7, reach) * 0.85)
		field.mottle(0.10, 1.5)
		field.shade_hollows(0.7)
		scene.add_terrain(field, 0.5)
