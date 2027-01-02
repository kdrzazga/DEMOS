import pygame
from OpenGL.GL import GL_CLAMP_TO_EDGE, GL_TEXTURE_2D, glBindTexture, glColor4f, glDisable, glEnable

from lib.drawing import draw_textured_rectangle
from lib.texture import upload_surface


class StillPicture:
	def __init__(self, path, focus, tone):
		surface = pygame.image.load(path)
		self.width, self.height = surface.get_size()
		self.texture = upload_surface(surface.convert_alpha(), wrap=GL_CLAMP_TO_EDGE)
		self.focus = focus
		self.tone = tone

	def frame(self, screen_width, screen_height, zoom):
		scale = max(screen_width / self.width, screen_height / self.height) * zoom
		width, height = self.width * scale, self.height * scale
		left = min(0.0, max(screen_width - width, screen_width / 2 - self.focus[0] * width))
		top = min(0.0, max(screen_height - height, screen_height / 2 - self.focus[1] * height))
		return left, top, width, height

	def focus_on_screen(self, screen_width, screen_height, zoom):
		left, top, width, height = self.frame(screen_width, screen_height, zoom)
		return left + self.focus[0] * width, top + self.focus[1] * height

	def draw(self, screen_width, screen_height, zoom, opacity):
		left, top, width, height = self.frame(screen_width, screen_height, zoom)
		glEnable(GL_TEXTURE_2D)
		glBindTexture(GL_TEXTURE_2D, self.texture)
		glColor4f(*self.tone, opacity)
		draw_textured_rectangle(left, top, left + width, top + height)
		glDisable(GL_TEXTURE_2D)
