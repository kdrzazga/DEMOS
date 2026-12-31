import pygame
from OpenGL.GL import *
from OpenGL.GLU import gluPerspective

from lib.demo_viewer import DemoViewer
from lib.graffitti.swaying_surface import SwayingSurface


class GraffitiViewer(DemoViewer):

	def __init__(self, name, graffiti_class, surface_height, wave_stagger_seconds):
		self.graffiti_class = graffiti_class
		self.surface_height = surface_height
		self.wave_stagger_seconds = wave_stagger_seconds
		super().__init__(1280, 720, f"Graffiti - {name}   "
		                 "[SPACE restart, P pause, G finished, B blink, W blink wave, ESC quit]")

	def setup(self):
		self.camera_distance = 7.2
		self.hold_seconds = 4.0
		self.elapsed_seconds = 0.0
		self.sway_seconds = 0.0
		self.frozen = False
		self.showing_finished = False
		self.graffiti = self.graffiti_class()
		self.surface = SwayingSurface(self.surface_height * self.graffiti.aspect_ratio, self.surface_height)

	def _set_camera(self):
		glViewport(0, 0, self.width, self.height)
		glMatrixMode(GL_PROJECTION)
		glLoadIdentity()
		gluPerspective(45.0, self.width / self.height, 0.1, 100.0)
		glMatrixMode(GL_MODELVIEW)
		glLoadIdentity()
		glTranslatef(0.0, 0.0, -self.camera_distance)

	def on_key(self, key):
		if key == pygame.K_SPACE:
			self.showing_finished = False
			self._restart_graffiti()
		elif key == pygame.K_p:
			self.frozen = not self.frozen
		elif key == pygame.K_g:
			self.showing_finished = True
			self.elapsed_seconds = max(self.elapsed_seconds, self.graffiti.duration_seconds)
		elif key == pygame.K_b:
			self.graffiti.blink_all_outlines(self.elapsed_seconds)
		elif key == pygame.K_w:
			self.graffiti.blink_all_outlines(self.elapsed_seconds, self.wave_stagger_seconds)

	def _restart_graffiti(self):
		self.elapsed_seconds = 0.0
		self.graffiti.reset_outline_blinks()

	def _advance_graffiti(self, frame_seconds):
		self.elapsed_seconds += frame_seconds
		if self.showing_finished:
			return
		if self.elapsed_seconds > self.graffiti.duration_seconds + self.hold_seconds:
			self._restart_graffiti()

	def step(self):
		frame_seconds = 0.0 if self.frozen else self.delta_seconds
		self._advance_graffiti(frame_seconds)
		self.sway_seconds += frame_seconds
		self.graffiti.render(self.elapsed_seconds)
		self.surface.update(self.sway_seconds)
		self._set_camera()
		glClearColor(0.05, 0.05, 0.09, 1.0)
		glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
		self.surface.render(self.graffiti.texture)
