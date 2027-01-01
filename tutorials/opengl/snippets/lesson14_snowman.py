import math

import demos_path
from OpenGL.GL import *
from OpenGL.GLU import gluCylinder, gluNewQuadric, gluSphere

from lib.winter_demo.snowman import Snowman
from tutorial_window import Scene, TutorialWindow


class SimpleSnowman:
    def __init__(self, x, ground_height):
        self.x = x
        self.ground_height = ground_height
        self.radii = (0.6, 0.42, 0.3)
        self.heights = (0.55, 1.35, 1.92)
        self.arm_sides = (-1.0, 1.0)
        self.arm_lift = 25.0
        self.snow_color = (0.97, 0.98, 1.0)
        self.stick_color = (0.45, 0.28, 0.13)
        self.quadric = gluNewQuadric()

    def wave(self, time):
        self.arm_lift = 25.0 + 20.0 * math.sin(4.0 * time)

    def draw_balls(self):
        glColor3f(*self.snow_color)
        for radius, height in zip(self.radii, self.heights):
            glPushMatrix()
            glTranslatef(0.0, height, 0.0)
            gluSphere(self.quadric, radius, 24, 24)
            glPopMatrix()

    def draw_arm(self, side):
        glColor3f(*self.stick_color)
        glPushMatrix()
        glTranslatef(side * 0.35, 1.45, 0.0)
        glRotatef(side * 90.0, 0.0, 1.0, 0.0)
        glRotatef(-self.arm_lift, 1.0, 0.0, 0.0)
        gluCylinder(self.quadric, 0.035, 0.02, 0.75, 8, 2)
        glPopMatrix()

    def draw(self):
        glPushMatrix()
        glTranslatef(self.x, self.ground_height, 0.0)
        self.draw_balls()
        for side in self.arm_sides:
            self.draw_arm(side)
        glPopMatrix()


class SnowmanScene(Scene):
    def __init__(self):
        self.time = 0.0
        self.light_position = (3.0, 4.0, 5.0, 0.0)
        self.ambient_light = (0.25, 0.25, 0.3, 1.0)
        self.simple_snowman = SimpleSnowman(-1.1, -1.2)
        self.lib_snowman = Snowman(1.1, 0.0, -1.2, scale=0.55)

    def update(self, seconds):
        self.time += seconds
        self.simple_snowman.wave(self.time)

    def enable_lighting(self):
        glEnable(GL_LIGHTING)
        glEnable(GL_LIGHT0)
        glEnable(GL_COLOR_MATERIAL)
        glLightfv(GL_LIGHT0, GL_POSITION, self.light_position)
        glLightfv(GL_LIGHT0, GL_AMBIENT, self.ambient_light)

    def draw(self):
        self.enable_lighting()
        self.simple_snowman.draw()
        self.lib_snowman.draw()
        glDisable(GL_LIGHTING)


if __name__ == "__main__":
    window = TutorialWindow("Lesson 14 - a snowman")
    window.camera_distance = 7.5
    window.run(SnowmanScene())
