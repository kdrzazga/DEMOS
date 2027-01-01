import math
import sys

import demos_path
from OpenGL.GL import *
from OpenGL.GLU import gluPerspective

from lesson5_ball import Ball
from lib.pygame_demo import PygameDemo
from tutorial_window import Scene


class BouncingBallScene(Scene):
    def __init__(self):
        self.ball = Ball(0.5, (0.95, 0.45, 0.3))
        self.floor_height = -1.2
        self.jump_height = 1.7
        self.jumps_per_second = 0.6
        self.time = 0.0

    def update(self, seconds):
        self.time += seconds

    def ball_height(self):
        angle = math.pi * self.jumps_per_second * self.time
        jump = self.jump_height * abs(math.sin(angle))
        return self.floor_height + self.ball.radius + jump

    def draw(self):
        glPushMatrix()
        glTranslatef(0.0, self.ball_height(), 0.0)
        self.ball.draw()
        glPopMatrix()


class FirstDemo(PygameDemo):
    def __init__(self, windowed, triggered):
        super().__init__(1280, 720, "My first demo",
                         windowed=windowed, triggered=triggered)

    def setup(self):
        glClearColor(0.04, 0.05, 0.09, 1.0)
        glEnable(GL_DEPTH_TEST)
        glMatrixMode(GL_PROJECTION)
        gluPerspective(45.0, self.width / self.height, 0.1, 100.0)
        glMatrixMode(GL_MODELVIEW)
        self.scene = BouncingBallScene()

    def step(self):
        self.scene.update(self.delta_seconds)
        glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
        glLoadIdentity()
        glTranslatef(0.0, 0.0, -5.5)
        self.scene.draw()


if __name__ == "__main__":
    FirstDemo(windowed="w" in sys.argv,
              triggered="t" in sys.argv).run()
