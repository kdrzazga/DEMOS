import pygame
from OpenGL.GL import *

from demos.forty_five.scene import setup_scene
from lib.pygame_demo import PygameDemo
from lib.orbit_camera import OrbitCamera


class OrbitViewer(PygameDemo):

	def __init__(self, title, windowed=False, triggered=False):
		super().__init__(1280, 800, title, fps=60, windowed=windowed, triggered=triggered)

	def configure_orbit(self, yaw, pitch, distance, min_distance, max_distance):
		self.fov = 40.0
		self.background = (0.0, 0.0, 0.0)
		self.light_direction = (-0.35, 1.0, 0.7, 0.0)
		self.camera = OrbitCamera(yaw, pitch, distance)
		self.camera.highest_pitch = 89.0
		self.camera.nearest = min_distance
		self.camera.farthest = max_distance
		self.camera.idle_spin_degrees = 0.15
		self.camera.idle_frames_before_spin = 180

	def setup(self):
		pygame.mouse.set_visible(True)
		setup_scene(self.width / self.height, self.fov, self.background)
		self.build_model()

	def build_model(self):
		raise NotImplementedError

	def handle_model_event(self, event):
		return

	def update_model(self):
		return

	def draw_model(self):
		raise NotImplementedError

	def handle_event(self, event):
		if event.type == pygame.MOUSEMOTION and event.buttons[0]:
			self.camera.drag(*event.rel)
		elif event.type == pygame.MOUSEWHEEL:
			self.camera.zoom(event.y)
		else:
			self.handle_model_event(event)

	def step(self):
		self.camera.spin_when_idle()
		self.update_model()

		glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
		self.camera.apply()
		glLightfv(GL_LIGHT0, GL_POSITION, self.light_direction)
		self.draw_model()
