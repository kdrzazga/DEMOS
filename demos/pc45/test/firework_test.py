"""Standalone demo of a single Firework (pygame + OpenGL).

    python -m demos.pc45.test.firework_test

Watch the shaft climb at 135 degrees, burst into 75 sparks, and fade to black.
The firework relaunches when it finishes. ESC / window-close quits.
"""

import os
import sys

from OpenGL.GL import (
	glClear, glClearColor, glEnable, glLoadIdentity, glMatrixMode, glTranslatef,
	GL_COLOR_BUFFER_BIT, GL_DEPTH_BUFFER_BIT, GL_BLEND, GL_PROJECTION, GL_MODELVIEW,
)
from OpenGL.GLU import gluPerspective

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(
	os.path.dirname(os.path.abspath(__file__))))))

from demos.pc45.effects.fireworks import Firework
from lib.demo_viewer import DemoViewer


class FireworkTest(DemoViewer):

	def __init__(self):
		super().__init__(1000, 800, "Firework test")

	def setup(self):
		glClearColor(0.0, 0.0, 0.0, 1.0)
		glEnable(GL_BLEND)
		glMatrixMode(GL_PROJECTION)
		gluPerspective(45.0, self.width / self.height, 0.1, 100.0)
		glMatrixMode(GL_MODELVIEW)
		self.firework = self.make_firework()

	def make_firework(self):
		return Firework(0.0, 1.0, 0.0, angle_deg=110, color=(0.0, 0.9, 0.15))

	def step(self):
		self.firework.update()
		if self.firework.done:
			self.firework = self.make_firework()
		glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
		glLoadIdentity()
		glTranslatef(0.0, -0.5, -9.0)
		self.firework.draw()


if __name__ == "__main__":
	FireworkTest().run()
