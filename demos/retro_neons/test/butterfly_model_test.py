import math
import os
import sys

import pygame
from OpenGL.GL import *
from OpenGL.GLU import gluPerspective

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..")))

from demos.retro_neons.butterfly_model import Butterfly, ButterflyModel, WingPaint
from lib.pygame_demo import PygameDemo
from lib.vector3 import Vector3


class CirclingButterfly:

    def __init__(self, butterfly, start_angle):
        self.butterfly = butterfly
        self.angle = start_angle
        self.radius = 4.2
        self.bob_height = 0.5
        self.radians_per_second = 0.6

    def update(self, seconds):
        self.angle += self.radians_per_second * seconds
        sine, cosine = math.sin(self.angle), math.cos(self.angle)
        self.butterfly.position = Vector3(self.radius * cosine, self.bob_height * math.sin(3.0 * self.angle),
                                          self.radius * sine)
        climb = 3.0 * self.bob_height * math.cos(3.0 * self.angle)
        self.butterfly.heading = Vector3(-self.radius * sine, climb, self.radius * cosine)
        self.butterfly.update(seconds)


class ButterflyModelTest(PygameDemo):

    def __init__(self):
        self.background_color = (0.03, 0.04, 0.09, 1.0)
        self.camera_distance = 9.0
        self.yaw_degrees = 25.0
        self.pitch_degrees = 35.0
        self.spin_degrees_per_second = 15.0
        self.degrees_per_pixel = 0.4
        self.hue = 25.0
        self.hue_step = 15.0
        self.frequency_step = 0.25
        self.flapping = True
        self.model = None
        self.large_butterfly = None
        self.circling_butterflies = []
        super().__init__(1280, 720, "Butterfly model - drag rotate, SPACE flap, UP/DOWN speed, LEFT/RIGHT hue, ESC quit",
                         fps=60, windowed=True)

    def setup(self):
        glEnable(GL_DEPTH_TEST)
        glMatrixMode(GL_PROJECTION)
        glLoadIdentity()
        gluPerspective(45.0, self.width / self.height, 0.1, 100.0)
        glMatrixMode(GL_MODELVIEW)
        self.model = ButterflyModel()
        self.model.prepare()
        self.large_butterfly = Butterfly(self.model, self._painted(self.hue), Vector3(0.0, 0.0, 0.0), 4.0)
        for index in range(6):
            small_butterfly = Butterfly(self.model, self._painted(60.0 * index), Vector3(0.0, 0.0, 0.0), 1.1)
            small_butterfly.flap_frequency = 2.0 + 0.3 * index
            self.circling_butterflies.append(CirclingButterfly(small_butterfly, math.pi / 3.0 * index))

    @staticmethod
    def _painted(hue):
        paint = WingPaint(hue)
        paint.prepare()
        return paint

    def handle_event(self, event):
        if event.type == pygame.MOUSEMOTION and event.buttons[0]:
            self.yaw_degrees += event.rel[0] * self.degrees_per_pixel
            self.pitch_degrees += event.rel[1] * self.degrees_per_pixel
        elif event.type == pygame.KEYDOWN:
            self._handle_key(event.key)

    def _handle_key(self, key):
        if key == pygame.K_SPACE:
            self.flapping = not self.flapping
        elif key == pygame.K_UP:
            self.large_butterfly.flap_frequency += self.frequency_step
        elif key == pygame.K_DOWN:
            self.large_butterfly.flap_frequency = max(0.0, self.large_butterfly.flap_frequency - self.frequency_step)
        elif key in (pygame.K_LEFT, pygame.K_RIGHT):
            self.hue += self.hue_step if key == pygame.K_RIGHT else -self.hue_step
            self.large_butterfly.paint.discard()
            self.large_butterfly.paint = self._painted(self.hue)

    def step(self):
        seconds = self.clock.get_time() / 1000.0
        if not pygame.mouse.get_pressed()[0]:
            self.yaw_degrees += self.spin_degrees_per_second * seconds
        if self.flapping:
            self.large_butterfly.update(seconds)
        for circling in self.circling_butterflies:
            circling.update(seconds)
        self._draw()

    def _draw(self):
        glClearColor(*self.background_color)
        glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
        glLoadIdentity()
        glTranslatef(0.0, 0.0, -self.camera_distance)
        glRotatef(self.pitch_degrees, 1.0, 0.0, 0.0)
        glRotatef(self.yaw_degrees, 0.0, 1.0, 0.0)
        self.large_butterfly.draw()
        for circling in self.circling_butterflies:
            circling.butterfly.draw()


if __name__ == "__main__":
    ButterflyModelTest().run()
