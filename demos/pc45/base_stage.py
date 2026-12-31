from OpenGL.GL import *

from lib.texture import create_texture


class BaseStage:

	def __init__(self, win_w, win_h, res_path, fov):
		self.win_w = win_w
		self.win_h = win_h
		self.res_path = res_path
		self.fov = fov
		self.frame = 0

	def make_texture(self):
		tex = create_texture(wrap=GL_CLAMP_TO_EDGE)
		return tex
