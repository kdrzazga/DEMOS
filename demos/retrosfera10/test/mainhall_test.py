import os
import sys

from OpenGL.GL import (
	GL_AMBIENT_AND_DIFFUSE, GL_COLOR_MATERIAL, GL_DEPTH_TEST, GL_FRONT_AND_BACK, GL_LIGHT0, GL_LIGHTING, GL_NORMALIZE,
	glColorMaterial, glEnable,
)

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))))

from lib.demo_phases import Camera
from lib.demo_viewer import DemoViewer
from demos.retrosfera10.phases.cosmic import InterPhaseDataHandover
from demos.retrosfera10.phases.main_hall import MainHallDemoPhase


class MainHallTestApp(DemoViewer):

	def __init__(self):
		super().__init__(1280, 800, "Main hall test - ESC quit")

	def setup(self):
		glEnable(GL_DEPTH_TEST)
		glEnable(GL_LIGHTING)
		glEnable(GL_LIGHT0)
		glEnable(GL_COLOR_MATERIAL)
		glColorMaterial(GL_FRONT_AND_BACK, GL_AMBIENT_AND_DIFFUSE)
		glEnable(GL_NORMALIZE)
		self.phase = MainHallDemoPhase(Camera(self.width, self.height))
		self.phase.begin(InterPhaseDataHandover(None, 1.0, 0.0))

	def step(self):
		self.phase.update(self.delta_seconds)
		self.phase.render()

	def finish(self):
		self.phase.hall.release()


if __name__ == "__main__":
	MainHallTestApp().run()
