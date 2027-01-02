import math

from OpenGL.GL import GL_TRIANGLES, glBegin, glColor4f, glEnd, glVertex2f

from lib.easing import ease


class SiegeRing:
	def __init__(self, screen_scale, far_radius, near_radius):
		self.screen_scale = screen_scale
		self.wedges = 28
		self.far_radius = far_radius
		self.near_radius = near_radius
		self.wedge_length = 26.0
		self.wedge_half_width = 9.0
		self.color = (0.97, 0.93, 0.84)
		self.outline_color = (0.10, 0.04, 0.03)
		self.outline_width = 2.5

	def radius(self, closing):
		return (self.far_radius + (self.near_radius - self.far_radius) * ease(closing)) * self.screen_scale

	def draw(self, center, closing, opacity):
		radius = self.radius(closing)
		visible = opacity * min(1.0, closing * 4.0)
		glBegin(GL_TRIANGLES)
		for grown, color in ((self.outline_width, self.outline_color), (0.0, self.color)):
			glColor4f(*color, visible)
			for number in range(self.wedges):
				self._wedge(center, radius, math.tau * number / self.wedges, grown)
		glEnd()

	def _wedge(self, center, radius, angle, grown):
		out_x, out_y = math.cos(angle), math.sin(angle)
		tip = radius - 2.0 * grown * self.screen_scale
		tail = radius + (self.wedge_length + grown) * self.screen_scale
		half = (self.wedge_half_width + 1.5 * grown) * self.screen_scale
		glVertex2f(center[0] + out_x * tip, center[1] + out_y * tip)
		glVertex2f(center[0] + out_x * tail - out_y * half, center[1] + out_y * tail + out_x * half)
		glVertex2f(center[0] + out_x * tail + out_y * half, center[1] + out_y * tail - out_x * half)
