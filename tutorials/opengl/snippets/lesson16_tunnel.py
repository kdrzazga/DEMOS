import math

import demos_path
import pygame
from OpenGL.GL import *

from lesson5_ball import Ball
from lib.drawing import draw_textured_quad
from lib.texture import upload_surface
from lib.tunnel import OpenGlTunnel
from tutorial_window import Scene, TutorialWindow


class MovingFloor:
    def __init__(self):
        surface = pygame.Surface((64, 64), pygame.SRCALPHA)
        surface.fill((40, 50, 90, 255))
        surface.fill((190, 200, 230, 255), (0, 0, 32, 32))
        surface.fill((190, 200, 230, 255), (32, 32, 32, 32))
        self.texture = upload_surface(surface, wrap=GL_REPEAT)
        self.corners = ((-4.0, -1.2, 4.0), (4.0, -1.2, 4.0),
                        (4.0, -1.2, -36.0), (-4.0, -1.2, -36.0))
        self.tiles = (0.0, 0.0, 4.0, 20.0)
        self.speed = 1.5
        self.travelled = 0.0
        self.has_fog = True

    def update(self, seconds):
        self.travelled += self.speed * seconds

    def enable_fog(self):
        glEnable(GL_FOG)
        glFogi(GL_FOG_MODE, GL_LINEAR)
        glFogf(GL_FOG_START, 3.0)
        glFogf(GL_FOG_END, 25.0)
        glFogfv(GL_FOG_COLOR, (0.0, 0.0, 0.0, 1.0))

    def draw(self):
        if self.has_fog:
            self.enable_fog()
        glEnable(GL_TEXTURE_2D)
        glBindTexture(GL_TEXTURE_2D, self.texture)
        glColor3f(1.0, 1.0, 1.0)
        glMatrixMode(GL_TEXTURE)
        glLoadIdentity()
        glTranslatef(0.0, self.travelled, 0.0)
        draw_textured_quad(*self.corners, texture_area=self.tiles)
        glLoadIdentity()
        glMatrixMode(GL_MODELVIEW)
        glDisable(GL_TEXTURE_2D)
        glDisable(GL_FOG)


class BallTunnel(OpenGlTunnel):
    def __init__(self):
        super().__init__()
        self.ball = Ball(0.6, (0.95, 0.45, 0.3))

    def draw_inside(self):
        height = -0.9 + 1.3 * abs(math.sin(2.0 * self.time))
        glDisable(GL_TEXTURE_2D)
        glEnable(GL_DEPTH_TEST)
        glPushMatrix()
        glTranslatef(0.0, height, -5.0)
        self.ball.draw()
        glPopMatrix()


class TunnelScene(Scene):
    def __init__(self):
        self.time = 0.0
        self.floor_duration = 8.0
        self.floor = MovingFloor()
        self.tunnel = BallTunnel()

    def shows_floor(self):
        return self.time < self.floor_duration

    def update(self, seconds):
        self.time += seconds
        if self.shows_floor():
            self.floor.update(seconds)
        else:
            self.tunnel.update(seconds)

    def draw(self):
        glClearColor(0.0, 0.0, 0.0, 1.0)
        glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
        if self.shows_floor():
            self.floor.draw()
        else:
            _left, _bottom, width, height = glGetIntegerv(GL_VIEWPORT)
            self.tunnel.draw(width, height)


if __name__ == "__main__":
    window = TutorialWindow("Lesson 16 - a tunnel")
    window.camera_distance = 4.0
    window.camera_tilt = 8.0
    window.spin_speed = 0.0
    window.run(TunnelScene())
