import math

import demos_path
import numpy
from OpenGL.GL import *
from OpenGL.GLU import gluNewQuadric, gluQuadricTexture, gluSphere

from lib.particles import Texture2D
from lib.space.saturn import Saturn
from tutorial_window import Scene, TutorialWindow


class SimplePlanet:
    def __init__(self):
        self.radius = 0.9
        self.ring_inner = 1.3
        self.ring_outer = 2.1
        self.ring_color = (0.85, 0.75, 0.55)
        self.moon_orbit = 2.6
        self.spin = 0.0
        self.moon_angle = 0.0
        self.quadric = gluNewQuadric()
        gluQuadricTexture(self.quadric, GL_TRUE)
        self.texture = Texture2D(self.striped_pixels())

    def striped_pixels(self):
        longitude, latitude = numpy.meshgrid(
            numpy.linspace(0.0, 360.0, 256),
            numpy.linspace(-90.0, 90.0, 128))
        wobble = 40.0 * numpy.sin(numpy.radians(3.0 * longitude))
        angle = numpy.radians(14.0 * latitude + wobble)
        light_share = 0.5 + 0.5 * numpy.sin(angle)
        dark = numpy.array((150.0, 105.0, 60.0))
        light = numpy.array((235.0, 205.0, 150.0))
        pixels = numpy.full((128, 256, 4), 255.0)
        pixels[:, :, :3] = (dark + (light - dark)
                            * light_share[:, :, None])
        return pixels

    def update(self, seconds):
        self.spin += 20.0 * seconds
        self.moon_angle += 45.0 * seconds

    def draw_globe(self):
        glPushMatrix()
        glRotatef(self.spin, 0.0, 1.0, 0.0)
        glRotatef(-90.0, 1.0, 0.0, 0.0)
        glEnable(GL_TEXTURE_2D)
        glBindTexture(GL_TEXTURE_2D, self.texture.id)
        glColor3f(1.0, 1.0, 1.0)
        gluSphere(self.quadric, self.radius, 48, 32)
        glDisable(GL_TEXTURE_2D)
        glPopMatrix()

    def draw_moon(self):
        glPushMatrix()
        glRotatef(self.moon_angle, 0.0, 1.0, 0.0)
        glTranslatef(self.moon_orbit, 0.0, 0.0)
        glColor3f(0.75, 0.75, 0.72)
        gluSphere(self.quadric, 0.15, 24, 16)
        glPopMatrix()

    def draw_ring(self):
        glDisable(GL_LIGHTING)
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
        glDepthMask(GL_FALSE)
        glBegin(GL_QUAD_STRIP)
        for step in range(97):
            angle = 2.0 * math.pi * step / 96
            x, z = math.cos(angle), math.sin(angle)
            glColor4f(*self.ring_color, 0.7)
            glVertex3f(self.ring_inner * x, 0.0, self.ring_inner * z)
            glColor4f(*self.ring_color, 0.15)
            glVertex3f(self.ring_outer * x, 0.0, self.ring_outer * z)
        glEnd()
        glDepthMask(GL_TRUE)
        glDisable(GL_BLEND)
        glEnable(GL_LIGHTING)

    def draw(self):
        self.draw_globe()
        self.draw_moon()
        self.draw_ring()


class SaturnScene(Scene):
    def __init__(self):
        self.time = 0.0
        self.simple_duration = 8.0
        self.sun_position = (4.0, 2.0, 4.0, 0.0)
        self.ambient_light = (0.1, 0.1, 0.13, 1.0)
        self.simple_planet = SimplePlanet()
        self.saturn = Saturn(0.0, 0.0, 0.0, radius=0.8,
                             texture_width=512, texture_height=256,
                             moon_size_boost=5.0,
                             moon_orbit_compression=0.5,
                             moon_orbit_scale=0.85)

    def current_planet(self):
        if self.time < self.simple_duration:
            return self.simple_planet
        return self.saturn

    def update(self, seconds):
        self.time += seconds
        self.current_planet().update(seconds)

    def enable_lighting(self):
        glEnable(GL_LIGHTING)
        glEnable(GL_LIGHT0)
        glEnable(GL_COLOR_MATERIAL)
        glLightfv(GL_LIGHT0, GL_POSITION, self.sun_position)
        glLightfv(GL_LIGHT0, GL_AMBIENT, self.ambient_light)

    def draw(self):
        self.enable_lighting()
        self.current_planet().draw()
        glDisable(GL_LIGHTING)


if __name__ == "__main__":
    window = TutorialWindow("Lesson 17 - Saturn")
    window.camera_distance = 8.5
    window.spin_speed = 5.0
    window.run(SaturnScene())
