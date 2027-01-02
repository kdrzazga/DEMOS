import numpy

from demos.mars_trip.globals import Constants
from height_field import HeightField
from noise import gradient_noise, layered_noise, ridged_noise, smoothstep


class OlympusMons:

	def __init__(self):
		self.summit = (0.1, 0.5)
		self.shield_radii = (4.5, 3.75)
		self.cliff_height = 0.30
		self.dome_height = 1.15
		self.calderas = ((0.10, 0.50, 0.66, 0.13), (0.34, 0.66, 0.36, 0.08), (-0.18, 0.24, 0.24, 0.10), (0.16, 0.40, 0.19, 0.07))
		self.craters = ((-5.3, 3.6, 0.20), (-5.2, -2.6, 0.16), (5.3, -3.2, 0.22), (4.6, -4.5, 0.17), (-2.8, -4.7, 0.15), (5.5, 3.9, 0.18),
						(1.9, -1.2, 0.09), (-2.3, 1.4, 0.08), (-4.9, 4.9, 0.12), (1.0, -5.0, 0.11))

	def _radial(self, angle, reach, rhythm, stretch, seed):
		return gradient_noise(numpy.cos(angle) * rhythm + 20.0 + reach * stretch, numpy.sin(angle) * rhythm + 20.0, seed)

	def build(self, scene):
		field = HeightField(12.0, 11.0, 540, 901)
		field.add_noise(0.07, 0.4, 6)
		across, up = field.x - self.summit[0], field.y - self.summit[1]
		angle = numpy.arctan2(up, across)
		round_reach = numpy.hypot(across / self.shield_radii[0], up / self.shield_radii[1])
		ragged = round_reach + 0.13 * self._radial(angle, 0.0, 1.9, 0.0, 903) + 0.055 * layered_noise(field.x * 1.8, field.y * 1.8, 905, 4)
		shield = smoothstep(1.02, 0.965, ragged)
		dome = numpy.clip(1.0 - round_reach, 0.0, 1.0) ** 1.35
		wandering = angle + 0.16 * layered_noise(field.x * 0.9, field.y * 0.9, 925, 4)
		flows = self._radial(wandering, round_reach, 7.0, 5.0, 907) + 0.5 * self._radial(wandering, round_reach, 17.0, 11.0, 909)
		flows *= 0.35 + smoothstep(-0.3, 0.5, layered_noise(field.x * 0.5, field.y * 0.5, 927, 3))
		terraces = numpy.sin(round_reach * 26.0 + 5.0 * layered_noise(field.x * 0.5, field.y * 0.5, 911, 3))
		flank = shield * smoothstep(0.14, 0.34, round_reach)
		field.heights += shield * self.cliff_height + self.dome_height * dome * shield
		field.heights += flank * (0.028 * flows + 0.022 * terraces + 0.050 * layered_noise(field.x * 1.3, field.y * 1.3, 913, 5))
		cliff = shield * (1.0 - shield) * 4.0
		field.heights += 0.09 * cliff * (ridged_noise(field.x * 2.6, field.y * 2.6, 915, 4) - 1.0)
		southern = smoothstep(0.3, -0.5, numpy.sin(angle) + 0.25 * numpy.cos(angle))
		apron = smoothstep(1.34, 1.02, ragged + 0.10 * self._radial(angle, 0.0, 7.0, 0.0, 917)) * (1.0 - shield) * southern
		field.heights += apron * (0.07 + 0.11 * numpy.abs(self._radial(angle, round_reach, 17.0, 2.0, 919)))
		for x, y, radius, depth in self.calderas:
			field.add_crater((x, y), radius, depth, 0.012, 0.80, 0.05, 0.25)
		for x, y, radius in self.craters:
			field.add_crater((x, y), radius, radius * 0.45, radius * 0.15, 0.25, 0.04)
		field.scatter_craters(90, 0.02, 0.08)
		field.add_noise(0.009, 5.0, 3, 97)
		field.paint_ground()
		field.paint(Constants.LIGHT_SAND, flank * 0.35)
		ring = smoothstep(0.66, 0.26, round_reach + 0.05 * layered_noise(field.x, field.y, 921, 4))
		field.paint(Constants.DARK_SAND, ring * 0.8)
		field.paint(Constants.DARK_DUST, smoothstep(0.50, 0.24, round_reach + 0.05 * layered_noise(field.x * 1.4, field.y * 1.4, 923, 4)) * 0.75)
		inside = smoothstep(0.62, 0.50, numpy.hypot(across, up))
		field.paint(Constants.SAND, inside * 0.65)
		field.paint(Constants.LIGHT_SAND, flank * smoothstep(0.15, 0.55, flows) * 0.25)
		field.paint(Constants.CLIFF, cliff * 0.65)
		field.paint(Constants.LIGHT_SAND, apron * 0.45)
		field.mottle(0.07, 1.6)
		field.shade_hollows(0.65)
		scene.add_terrain(field, 0.5)
