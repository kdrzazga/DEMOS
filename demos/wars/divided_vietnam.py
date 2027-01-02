import math

import pygame
from OpenGL.GL import GL_CLAMP_TO_EDGE, GL_LINES, GL_TEXTURE_2D, glBegin, glBindTexture, glColor4f, glDisable, glEnable, glEnd, glLineWidth, glVertex2f

from lib.drawing import draw_textured_rectangle
from lib.texture import upload_surface


class VietnamHalf:
	def __init__(self, outline, map_scale, origin, color):
		self.supersampling = 4
		places = [((longitude - origin[0]) * math.cos(math.radians(16.0)) * map_scale, (origin[1] - latitude) * map_scale)
		          for longitude, latitude in outline]
		self.left = math.floor(min(x for x, _ in places)) - 2
		self.top = math.floor(min(y for _, y in places)) - 2
		self.width = math.ceil(max(x for x, _ in places)) + 2 - self.left
		self.height = math.ceil(max(y for _, y in places)) + 2 - self.top
		surface = pygame.Surface((self.width * self.supersampling, self.height * self.supersampling), pygame.SRCALPHA)
		surface.fill((*color, 0))
		pygame.draw.polygon(surface, (*color, 255), [((x - self.left) * self.supersampling, (y - self.top) * self.supersampling)
		                                             for x, y in places])
		self.texture = upload_surface(pygame.transform.smoothscale(surface, (self.width, self.height)), wrap=GL_CLAMP_TO_EDGE)

	def draw(self, left, top, opacity):
		glEnable(GL_TEXTURE_2D)
		glBindTexture(GL_TEXTURE_2D, self.texture)
		glColor4f(1.0, 1.0, 1.0, opacity)
		left, top = left + self.left, top + self.top
		draw_textured_rectangle(left, top, left + self.width, top + self.height)
		glDisable(GL_TEXTURE_2D)


class DividedVietnam:
	def __init__(self, screen_scale):
		self.screen_scale = screen_scale
		self.map_scale = 38.0 * screen_scale
		self.origin = (102.14, 23.4)
		self.parallel = 17.02
		self.widest_gap = 34.0 * screen_scale
		self.line_reach = 190.0 * screen_scale
		self.dash = 12.0 * screen_scale
		self.line_color = (0.90, 0.36, 0.20)
		self.width = 7.26 * math.cos(math.radians(16.0)) * self.map_scale
		self.north = VietnamHalf(self._north_outline(), self.map_scale, self.origin, (196, 178, 150))
		self.south = VietnamHalf(self._south_outline(), self.map_scale, self.origin, (132, 126, 116))

	@staticmethod
	def _north_outline():
		return ((102.14, 22.40), (102.70, 22.70), (103.50, 22.60), (103.97, 22.50), (104.80, 22.85), (105.33, 23.35),
		        (106.00, 22.97), (106.70, 22.80), (106.60, 22.35), (107.00, 21.90), (107.99, 21.54), (107.40, 21.28),
		        (106.80, 20.85), (106.60, 20.30), (106.10, 19.95), (105.80, 19.30), (105.70, 18.75), (106.10, 18.30),
		        (106.50, 17.95), (106.50, 17.60), (107.12, 17.02), (106.55, 17.02), (106.10, 17.35), (105.70, 17.75),
		        (105.15, 18.30), (105.10, 18.65), (104.50, 18.98), (103.95, 19.25), (104.60, 19.65), (104.80, 19.90),
		        (104.40, 20.40), (103.80, 20.80), (103.20, 20.80), (102.90, 21.25), (102.95, 21.70), (102.70, 21.75))

	@staticmethod
	def _south_outline():
		return ((106.55, 17.02), (107.12, 17.02), (107.70, 16.50), (108.30, 16.15), (108.80, 15.35), (109.10, 14.40),
		        (109.25, 13.50), (109.40, 12.70), (109.20, 11.90), (108.90, 11.45), (108.10, 10.90), (107.20, 10.45),
		        (106.80, 10.35), (106.60, 9.75), (106.20, 9.35), (105.30, 8.80), (104.75, 8.60), (104.85, 9.50),
		        (105.05, 10.00), (104.50, 10.40), (105.10, 10.95), (105.90, 10.95), (106.20, 11.00), (105.85, 11.60),
		        (106.40, 11.70), (107.00, 12.00), (107.50, 12.35), (107.55, 13.20), (107.40, 14.30), (107.60, 14.60),
		        (107.60, 15.30), (107.20, 15.90), (106.85, 16.50))

	def draw(self, middle, top, parting, opacity):
		left = middle - self.width / 2
		gap = self.widest_gap * parting
		self.north.draw(left, top - gap / 2, opacity)
		self.south.draw(left, top + gap / 2, opacity)
		self._draw_parallel(left + (106.83 - self.origin[0]) * math.cos(math.radians(16.0)) * self.map_scale,
		                    self.parallel_height(top), parting, opacity * parting)

	def parallel_height(self, top):
		return top + (self.origin[1] - self.parallel) * self.map_scale

	def _draw_parallel(self, middle, height, parting, opacity):
		glLineWidth(max(1.0, 2.5 * self.screen_scale))
		glColor4f(*self.line_color, opacity)
		glBegin(GL_LINES)
		dashes = int(self.line_reach * parting / (2.0 * self.dash))
		for number in range(-dashes, dashes + 1):
			glVertex2f(middle + (2 * number - 0.5) * self.dash, height)
			glVertex2f(middle + (2 * number + 0.5) * self.dash, height)
		glEnd()
