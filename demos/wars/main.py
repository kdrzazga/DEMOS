import os
import sys

import numpy
import pygame

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")))

import OpenGL

OpenGL.ERROR_CHECKING = False

from OpenGL.GL import *
from OpenGL.GLU import gluLookAt, gluPerspective

from demos.wars.captions import Captions
from demos.wars.china_scene import ChinaScene
from demos.wars.dark_globe import DarkGlobe
from demos.wars.falling_dead import FallingDead, FallingPaths
from demos.wars.indochina_scene import IndochinaScene
from demos.wars.lectures import Lectures, Narrator
from demos.wars.timeline import Timeline
from demos.wars.war_lights import WarLights
from demos.wars.war_records import WARS
from lib.drawing import glow_disc
from lib.easing import mix
from lib.pygame_demo import PygameDemo


class WarsDemo(PygameDemo):
	def __init__(self, windowed=False, triggered=False):
		super().__init__(1280, 720, "Wars since 1945", fps=60, opengl=True, windowed=windowed, triggered=triggered)

	def setup(self):
		self.deaths_per_particle = 1000
		self.globe_radius = 6.0
		self.floor_height = -12.0
		self.floor_radius = 18.0
		self.floor_color = (0.075, 0.072, 0.075)
		self.field_of_view = 45.0
		self.near_clip = 1.0
		self.far_clip = 120.0
		self.globe_eye, self.globe_target = (0.0, 2.0, 34.0), (0.0, -3.2, 0.0)
		self.pile_eye, self.pile_target = (0.0, -5.5, 19.0), (0.0, -8.5, 0.0)
		self.close_eye, self.close_target = (0.0, 2.2, 14.0), (0.0, 1.4, 0.0)
		self.globe_departure_height = 16.0
		self.light_direction = (-0.5, 0.6, 0.8, 0.0)
		self.light_ambient = (0.35, 0.35, 0.38, 1.0)
		self.light_diffuse = (0.95, 0.93, 0.90, 1.0)
		self.longest_frame = 0.1
		self.elapsed = 0.0
		self.viewport_width, self.viewport_height = pygame.display.get_surface().get_size()
		self.resources = os.path.join(os.path.dirname(os.path.abspath(__file__)), "resources")
		self.lectures = Lectures(WARS, self.resources, os.path.join(self.resources, "lectures"),
		                         os.path.join(self.resources, "wars.txt"))
		self._report_missing_lectures()
		self.timeline = Timeline(WARS, self.lectures.seconds)
		self.narrator = Narrator(self.timeline, self.lectures)
		self.globe = DarkGlobe(self.globe_radius)
		self.lights = WarLights(self.timeline, self.globe_radius)
		self.falling_dead = FallingDead(FallingPaths(self.timeline, self.globe_radius, self.floor_height,
		                                             self.deaths_per_particle), self.viewport_height)
		self.captions = Captions(self.timeline, self.viewport_height)
		self.scenes = [scene(moment, self.resources, self.viewport_width, self.viewport_height)
		               for scene, moment in zip((ChinaScene, IndochinaScene), self.timeline.moments)]
		self._init_gl()

	def _report_missing_lectures(self):
		missing = self.lectures.missing_numbers()
		if missing and self.shortcuts_enabled():
			print("No recording, length estimated from wars.txt:", *missing, flush=True)

	def _init_gl(self):
		for feature in (GL_DEPTH_TEST, GL_LIGHT0, GL_COLOR_MATERIAL, GL_NORMALIZE):
			glEnable(feature)
		glColorMaterial(GL_FRONT_AND_BACK, GL_AMBIENT_AND_DIFFUSE)
		glShadeModel(GL_SMOOTH)
		glLightfv(GL_LIGHT0, GL_DIFFUSE, self.light_diffuse)
		glLightfv(GL_LIGHT0, GL_AMBIENT, self.light_ambient)
		glClearColor(0.0, 0.0, 0.0, 1.0)
		glMatrixMode(GL_PROJECTION)
		glLoadIdentity()
		gluPerspective(self.field_of_view, self.viewport_width / self.viewport_height, self.near_clip, self.far_clip)
		glMatrixMode(GL_MODELVIEW)

	def handle_event(self, event):
		if event.type != pygame.KEYDOWN:
			return
		if event.key == pygame.K_RIGHT:
			self.elapsed = self.timeline.neighbour_start(self.elapsed, 1)
		elif event.key == pygame.K_LEFT:
			self.elapsed = self.timeline.neighbour_start(self.elapsed, -1)
		elif event.key == pygame.K_END:
			self.elapsed = self.timeline.today_reached

	def step(self):
		self.elapsed += min(self.delta_seconds, self.longest_frame)
		self.narrator.update(self.elapsed)
		self._draw()

	def finish(self):
		self.narrator.silence()

	def _draw(self):
		turn = self.timeline.turn_to_pile(self.elapsed)
		covering = max(scene.covering(self.elapsed) for scene in self.scenes)
		self._place_camera(turn, max(scene.closeness(self.elapsed) for scene in self.scenes))
		self._draw_floor()
		if turn < 1.0:
			self._draw_globe(self.globe_departure_height * turn)
		self.falling_dead.draw(self.elapsed)
		for scene in self.scenes:
			scene.draw(self.elapsed)
		self.captions.draw(self.elapsed, covering)

	def _place_camera(self, turn, closeness):
		globe_eye = mix(self.globe_eye, self.close_eye, closeness)
		globe_target = mix(self.globe_target, self.close_target, closeness)
		glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
		glLoadIdentity()
		gluLookAt(*mix(globe_eye, self.pile_eye, turn), *mix(globe_target, self.pile_target, turn),
		          0.0, 1.0, 0.0)
		glLightfv(GL_LIGHT0, GL_POSITION, self.light_direction)

	def _draw_floor(self):
		glDisable(GL_LIGHTING)
		glDisable(GL_TEXTURE_2D)
		glDepthMask(GL_FALSE)
		glow_disc(numpy.array((0.0, self.floor_height, 0.0)), self.floor_radius, self.floor_color, 1.0,
		          (0.0, 0.0, 0.0), numpy.array((1.0, 0.0, 0.0)), numpy.array((0.0, 0.0, -1.0)), segments=48)
		glDepthMask(GL_TRUE)

	def _draw_globe(self, lift):
		self.globe.lift = lift
		self.globe.turn_to(self.timeline.orientation_at(self.elapsed))
		self.globe.draw()
		self.lights.draw(self.elapsed, lift)


if __name__ == "__main__":
	arguments = [argument.lower() for argument in sys.argv[1:]]
	WarsDemo(windowed=any(argument in ("w", "window", "windowed") for argument in arguments),
	         triggered=any(argument in ("t", "trigger", "triggered") for argument in arguments)).run()
