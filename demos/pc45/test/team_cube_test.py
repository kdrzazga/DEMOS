"""Standalone demo of the TeamCube (pygame + OpenGL).

    python -m demos.pc45.test.team_cube_test

Shows the four team photos on the side walls of a slowly spinning cube, placed
in the bottom-right corner of the window at ~15% of the window size.
ESC / window-close quits.
"""

import os
import sys

from OpenGL.GL import *
from OpenGL.GLU import gluPerspective

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(
	os.path.dirname(os.path.abspath(__file__))))))

from demos.pc45.team_cube import TeamCube
from lib.demo_viewer import DemoViewer


class TeamCubeTest(DemoViewer):

	def __init__(self):
		super().__init__(1000, 800, "Team cube test")

	def setup(self):
		self.resources = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "resources")
		self.images = (
			"team/DonEstridge.png",
			"team/mark-dean.png",
			"team/DennisL.Moeller.png",
			"team/wiliamLowe.png",
		)
		self.cube_fraction = 0.15
		self.margin = 20
		self.cube = TeamCube(self.resources, self.images)

	def step(self):
		glViewport(0, 0, self.width, self.height)
		glClearColor(0.08, 0.09, 0.11, 1.0)
		glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)

		cube_width = int(self.width * self.cube_fraction)
		cube_height = int(self.height * self.cube_fraction)
		glViewport(self.margin, self.margin, cube_width, cube_height)
		glMatrixMode(GL_PROJECTION)
		glLoadIdentity()
		gluPerspective(45.0, cube_width / cube_height, 0.1, 100.0)
		glMatrixMode(GL_MODELVIEW)
		glLoadIdentity()
		glEnable(GL_DEPTH_TEST)
		glTranslatef(0.0, 0.0, -4.5)
		glRotatef(18.0, 1.0, 0.0, 0.0)
		self.cube.update()
		self.cube.draw()

	def finish(self):
		self.cube.destroy()


if __name__ == "__main__":
	TeamCubeTest().run()
