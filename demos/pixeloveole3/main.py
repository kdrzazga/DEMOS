import os
import sys

import pygame

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))

from lib.pygame_demo import PygameDemo
from demos.pixeloveole3.logo_phases import build_logo_phases
from demos.pixeloveole3.logo_show import LogoShow
from demos.pixeloveole3.stage2 import build_stage2_phases


class PixeloveOle3(PygameDemo):

	def setup(self):
		self.width, self.height = pygame.display.get_surface().get_size()
		self.longest_frame = 0.1
		self.show = LogoShow(self.width, self.height)
		self.phases = build_logo_phases(self.show) + build_stage2_phases(self.show)
		self.phase_index = 0
		self.current_phase().begin(None)

	def current_phase(self):
		return self.phases[self.phase_index]

	def advance_phase(self):
		handover = self.current_phase().handover()
		self.phase_index += 1
		self.current_phase().begin(handover)

	def step(self):
		phase = self.current_phase()
		phase.update(min(self.longest_frame, self.delta_seconds))
		phase.render()
		if phase.done and self.phase_index < len(self.phases) - 1:
			self.advance_phase()

	def render_paused(self):
		self.show.render_blank()


if __name__ == "__main__":
	PixeloveOle3(1280, 720, "Pixelove Ole 3", windowed=True).run()
