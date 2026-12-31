from OpenGL.GL import *

from lib.texture import create_texture


class SolidTexture:

	def __init__(self):
		self.texture = create_texture(GL_NEAREST, GL_NEAREST)
		glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA, 1, 1, 0, GL_RGBA, GL_UNSIGNED_BYTE, bytes(4))

	def fill(self, color, opacity):
		premultiplied_pixel = bytes(round(channel * opacity * 255) for channel in (*color, 1.0))
		glBindTexture(GL_TEXTURE_2D, self.texture)
		glTexSubImage2D(GL_TEXTURE_2D, 0, 0, 0, 1, 1, GL_RGBA, GL_UNSIGNED_BYTE, premultiplied_pixel)
