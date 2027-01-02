import os
import sys

import pygame

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")))

import OpenGL

OpenGL.ERROR_CHECKING = False

from OpenGL.GL import *

from demos.forty_five.scene import setup_scene
from demos.mars_trip.globals import Constants
from demos.mars_trip.helicopter_flight import HelicopterFlight
from demos.mars_trip.mars_model import MarsModel
from demos.mars_trip.place_scales import METERS_PER_UNIT
from demos.mars_trip.rover_drive import RoverDrive
from demos.mars_trip.rover_starts import ROVER_STARTS
from demos.mars_trip.scale_ruler import ScaleRuler
from lib.orbit_camera import OrbitCamera
from lib.pygame_demo import PygameDemo


class Exhibit:

	def __init__(self, title, file_name, view):
		self.title = title
		self.file_name = file_name
		self.view = view
		self.model = None
		self.drive = None
		self.flight = None

	def load(self):
		if self.model is None:
			self.model = MarsModel(self.file_name)
			if self.file_name in ROVER_STARTS:
				self.drive = RoverDrive(self.file_name, ROVER_STARTS[self.file_name])
			if "helicopter" in self.model.meshes:
				self.flight = HelicopterFlight(self.file_name)

	def draw(self):
		placements = {}
		for machine in (self.drive, self.flight):
			if machine is not None:
				placements.update(machine.placements())
		self.model.draw(placements)


class MarsModelViewer(PygameDemo):

	def __init__(self):
		super().__init__(1280, 800, "Mars models", windowed=True)

	def setup(self):
		pygame.mouse.set_visible(True)
		self.exhibits = (Exhibit("Terra Sirenum", "terra_sirenum", (0.0, 45.0, 15.0)),
						 Exhibit("Chryse Planitia", "chryse_planitia", (0.0, 35.0, 15.0)),
						 Exhibit("Ares Vallis", "ares_vallis", (0.0, 40.0, 16.0)),
						 Exhibit("Gusev crater", "gusev", (0.0, 42.0, 16.0)),
						 Exhibit("Meridiani Planum", "meridiani", (0.0, 35.0, 15.0)),
						 Exhibit("Gale crater", "gale", (0.0, 38.0, 16.0)),
						 Exhibit("Jezero crater", "jezero", (0.0, 35.0, 15.0)),
						 Exhibit("Utopia Planitia", "utopia", (0.0, 35.0, 15.0)),
						 Exhibit("Olympus Mons", "olympus_mons", (0.0, 36.0, 16.0)),
						 Exhibit("Arsia Mons", "arsia_mons", (0.0, 38.0, 16.0)),
						 Exhibit("Valles Marineris", "valles_marineris", (0.0, 42.0, 15.0)))
		self.model_keys = "1234567890-"[:len(self.exhibits)]
		self.sun_direction = (-0.80, 0.55, -0.45, 0.0)
		self.ruler = ScaleRuler()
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
		self.update_caption()

	def update_caption(self):
		exhibit = self.exhibits[self.number]
		caption = "%d  %s   |   keys 1-9, 0, -: models   drag: turn   wheel: zoom   Esc: quit" % (
			self.number + 1, exhibit.title)
		if exhibit.drive is not None:
			caption += "   W/S: drive"
			if exhibit.flight is not None:
				caption += "   Space: fly"
			if exhibit.drive.blocked_by is not None:
				caption += "   |   stopped: " + exhibit.drive.blocked_by
		pygame.display.set_caption(caption)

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
		elif event.key == pygame.K_SPACE:
			self.launch_helicopter()
		elif event.unicode and event.unicode in self.model_keys:
			self.show(self.model_keys.index(event.unicode))

	def launch_helicopter(self):
		flight = self.exhibits[self.number].flight
		if flight is not None:
			flight.start()

	def fly_helicopter(self):
		flight = self.exhibits[self.number].flight
		if flight is not None:
			flight.advance(min(self.delta_seconds, 0.1))

	def drive_rover(self):
		drive = self.exhibits[self.number].drive
		keys = pygame.key.get_pressed()
		direction = int(keys[pygame.K_w]) - int(keys[pygame.K_s])
		if drive is None or direction == 0:
			return
		previous_obstacle = drive.blocked_by
		drive.drive(direction)
		self.camera.frames_since_drag = 0
		if drive.blocked_by != previous_obstacle:
			self.update_caption()

	def step(self):
		self.drive_rover()
		self.fly_helicopter()
		self.camera.spin_when_idle()
		glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
		self.camera.apply()
		glLightfv(GL_LIGHT0, GL_POSITION, self.sun_direction)
		exhibit = self.exhibits[self.number]
		exhibit.draw()
		self.ruler.draw(METERS_PER_UNIT[exhibit.file_name], (exhibit.model.width, exhibit.model.depth), self.camera.distance)


if __name__ == "__main__":
	MarsModelViewer().run()
