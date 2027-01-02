import math

import numpy
from OpenGL.GL import (
	GL_BLEND, GL_FALSE, GL_LIGHTING, GL_ONE, GL_SRC_ALPHA, GL_TEXTURE_2D, GL_TRUE, glBlendFunc, glDepthMask, glDisable,
	glEnable,
)

from lib.drawing import glow_disc
from lib.easing import clamp01, mix


class WarLights:
	def __init__(self, timeline, globe_radius):
		self.timeline = timeline
		self.ground_radius = globe_radius * 1.01
		self.smallest_glow = 0.25
		self.glow_per_cube_root_million = 0.45
		self.burning_color = (1.0, 0.36, 0.08)
		self.core_color = (1.0, 0.86, 0.66)
		self.ember_color = (0.55, 0.10, 0.03)
		self.ember_strength = 0.35
		self.visited_strength = 1.0
		self.running_strength = 0.7
		self.lighting_up_seconds = 0.5
		self.calming_seconds = 1.5
		self.pulse_speed = 2.2
		self.pulse_depth = 0.12

	def strength(self, moment, time, year):
		if time < moment.arrival:
			return 0.0
		lit = clamp01((time - moment.arrival) / self.lighting_up_seconds)
		calmed = clamp01((time - moment.departure) / self.calming_seconds)
		strength = self.visited_strength + (self.running_strength - self.visited_strength) * calmed
		return lit * (strength + (self.ember_strength - strength) * self._burnt_out(moment.war, year))

	@staticmethod
	def _burnt_out(war, year):
		return 0.0 if war.still_going_on else clamp01(year - war.last_year)

	def draw(self, time, lift):
		year = self.timeline.year_at(time)
		orientation = self.timeline.orientation_at(time)
		glDisable(GL_LIGHTING)
		glDisable(GL_TEXTURE_2D)
		glEnable(GL_BLEND)
		glBlendFunc(GL_SRC_ALPHA, GL_ONE)
		glDepthMask(GL_FALSE)
		for index, moment in enumerate(self.timeline.moments):
			strength = self.strength(moment, time, year)
			if strength > 0.0:
				pulse = 1.0 + self.pulse_depth * math.sin(time * self.pulse_speed + index)
				self._draw_light(moment.war, orientation, lift, strength * pulse, self._burnt_out(moment.war, year))
		glDepthMask(GL_TRUE)
		glDisable(GL_BLEND)

	def _draw_light(self, war, orientation, lift, strength, burnt_out):
		outward = orientation.outward(war.latitude, war.longitude)
		east = orientation.east(war.longitude)
		north = numpy.cross(outward, east)
		center = outward * self.ground_radius + numpy.array((0.0, lift, 0.0))
		radius = self.smallest_glow + self.glow_per_cube_root_million * war.high_millions ** (1.0 / 3.0)
		color = mix(self.burning_color, self.ember_color, burnt_out)
		glow_disc(center, radius, color, min(1.0, strength), color, east, north)
		glow_disc(center, radius * 0.35, self.core_color, min(1.0, strength) * (1.0 - burnt_out), color, east, north)
