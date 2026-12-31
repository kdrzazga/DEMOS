import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))

import pygame

from lib.demo_viewer import DemoViewer
from lib.graffitti.kna2.komoda_amiga_plus_animation import KomodaAmigaPlusAnimation


class GraffitiKna2TestApp(DemoViewer):

	def __init__(self):
		super().__init__(1280, 720, "Graffiti - KOMODA AND AMIGA PLUS   "
		                 "[SPACE restart, P pause, G finished, B blink, W blink wave, 0-9 background, ESC quit]")

	def setup(self):
		self.c64_colors = [(0, 0, 0), (255, 255, 255), (104, 55, 43), (112, 164, 178), (111, 61, 134),
		                   (88, 141, 67), (53, 40, 121), (184, 199, 111), (111, 79, 37), (67, 57, 0)]
		self.animation = KomodaAmigaPlusAnimation((self.width, self.height))
		self.key_actions = {
			pygame.K_SPACE: self.animation.restart,
			pygame.K_p: self.animation.toggle_pause,
			pygame.K_g: self.animation.show_finished,
			pygame.K_b: self.animation.blink,
			pygame.K_w: self.animation.blink_wave,
		}

	def on_key(self, key):
		if key in self.key_actions:
			self.key_actions[key]()
		if pygame.K_0 <= key <= pygame.K_9:
			self._use_c64_background(key - pygame.K_0)

	def _use_c64_background(self, color_index):
		self.animation.wall_color = tuple(channel / 255.0 for channel in self.c64_colors[color_index])

	def step(self):
		self.animation.update(self.delta_seconds)
		self.animation.render()


if __name__ == "__main__":
	GraffitiKna2TestApp().run()
