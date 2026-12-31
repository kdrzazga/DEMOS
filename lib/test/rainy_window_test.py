import os
import sys

import pygame
from OpenGL.GL import *

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))

from lib.demo_viewer import DemoViewer
from lib.rainy_window import RainyWindow


class RainyWindowTest(DemoViewer):

	def __init__(self):
		super().__init__(1280, 720, "Rainy Window")

	def setup(self):
		self.longest_frame_seconds = 0.1
		self.rainfall_step = 1.25
		self.blue_shade_step = 0.1
		self.picture_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "resources", "NRG26.jpg")
		self.caption = ("Rainy Window - {:.0f} droplets/s, {} running, blue shade {:.1f}  "
		                "(UP/DOWN rainfall, U/D blue shade, X dry the pane, SPACE pause, ESC quit)")
		self.caption_refresh_seconds = 0.5
		self.seconds_since_caption = 0.0
		self.rainy_window = RainyWindow(pygame.image.load(self.picture_path), (self.width, self.height))
		self.frozen = False
		self.show_caption()

	def show_caption(self):
		size = len(self.rainy_window.running_drops)
		caption_format = self.caption.format(self.rainy_window.droplets_per_second, size,
		                                     self.rainy_window.blue_shade)
		pygame.display.set_caption(caption_format)

	def on_key(self, key):
		if key == pygame.K_SPACE:
			self.frozen = not self.frozen
		elif key == pygame.K_UP:
			self.rainy_window.change_rainfall(self.rainfall_step)
		elif key == pygame.K_DOWN:
			self.rainy_window.change_rainfall(1.0 / self.rainfall_step)
		elif key == pygame.K_u:
			self.rainy_window.change_blue_shade(self.blue_shade_step)
		elif key == pygame.K_d:
			self.rainy_window.change_blue_shade(-self.blue_shade_step)
		elif key == pygame.K_x:
			self.rainy_window.dry()
		self.show_caption()

	def update(self, seconds):
		if not self.frozen:
			self.rainy_window.update(min(seconds, self.longest_frame_seconds))
		self.seconds_since_caption += seconds
		if self.seconds_since_caption >= self.caption_refresh_seconds:
			self.seconds_since_caption = 0.0
			self.show_caption()

	def draw(self):
		glClear(GL_COLOR_BUFFER_BIT)
		self.rainy_window.render()

	def step(self):
		self.update(self.delta_seconds)
		self.draw()


if __name__ == "__main__":
	RainyWindowTest().run()
