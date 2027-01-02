import os
import sys

import pygame

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")))

import OpenGL

OpenGL.ERROR_CHECKING = False

from OpenGL.GL import *

from demos.forty_five.scene import setup_scene
from demos.mars_trip.globals import Constants
from demos.mars_trip.mars_model import MarsModel
from lib.orbit_camera import OrbitCamera
from lib.pygame_demo import PygameDemo


class Exhibit:

	def __init__(self, title, file_name, view):
		self.title = title
		self.file_name = file_name
		self.view = view
		self.model = None

	def load(self):
		if self.model is None:
			self.model = MarsModel(self.file_name)


class MarsModelViewer(PygameDemo):

	def __init__(self):
		super().__init__(1280, 800, "Mars models", windowed=True)

	def setup(self):
		pygame.mouse.set_visible(True)
		self.exhibits = (Exhibit("Terra Sirenum", "terra_sirenum", (0.0, 45.0, 15.0)),
						 Exhibit("Chryse Planitia", "chryse_planitia", (0.0, 35.0, 15.0)),
						 Exhibit("Ares Vallis", "ares_vallis", (0.0, 40.0, 16.0)))
		self.sun_direction = (-0.80, 0.55, -0.45, 0.0)
		self.camera = OrbitCamera()
		self.camera.lowest_pitch = 2.0
		self.camera.highest_pitch = 89.0
		self.camera.nearest = 3.0
		self.camera.farthest = 40.0
		self.camera.idle_spin_degrees = 0.15
		self.camera.idle_frames_before_spin = 120
		setup_scene(self.width / self.height, 40.0, Constants.SKY)
		glLightfv(GL_LIGHT0, GL_AMBIENT, (*Constants.SHADOW_LIGHT, 1.0))
		glLightfv(GL_LIGHT0, GL_DIFFUSE, (*Constants.SUNLIGHT, 1.0))
		glMaterialfv(GL_FRONT_AND_BACK, GL_SPECULAR, (0.0, 0.0, 0.0, 1.0))
		self.show(0)

	def show(self, number):
		self.number = number % len(self.exhibits)
		exhibit = self.exhibits[self.number]
		pygame.display.set_caption("Loading " + exhibit.title)
		exhibit.load()
		self.camera.set_view(*exhibit.view)
		pygame.display.set_caption("%d  %s   |   keys 1-%d: models   drag: turn   wheel: zoom   Esc: quit"
								   % (self.number + 1, exhibit.title, len(self.exhibits)))

	def handle_event(self, event):
		if event.type == pygame.MOUSEMOTION and event.buttons[0]:
			self.camera.drag(*event.rel)
		elif event.type == pygame.MOUSEWHEEL:
			self.camera.zoom(event.y)
		elif event.type == pygame.KEYDOWN:
			self.choose(event)

	def choose(self, event):
		if event.key == pygame.K_RIGHT:
			self.show(self.number + 1)
		elif event.key == pygame.K_LEFT:
			self.show(self.number - 1)
		elif event.unicode.isdecimal() and 1 <= int(event.unicode) <= len(self.exhibits):
			self.show(int(event.unicode) - 1)

	def step(self):
		self.camera.spin_when_idle()
		glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
		self.camera.apply()
		glLightfv(GL_LIGHT0, GL_POSITION, self.sun_direction)
		self.exhibits[self.number].model.draw()


if __name__ == "__main__":
	MarsModelViewer().run()
