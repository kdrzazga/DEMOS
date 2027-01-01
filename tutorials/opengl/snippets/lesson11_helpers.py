from pathlib import Path

import demos_path
import pygame
from OpenGL.GL import *

from lib.display_list import compile_display_list
from lib.drawing import draw_box, draw_textured_rectangle
from lib.texture import upload_surface
from tutorial_window import Scene, TutorialWindow


class Crate:
    def __init__(self, min_corner, max_corner, color):
        self.color = color
        self.light_position = (3.0, 4.0, 5.0, 0.0)
        self.ambient_light = (0.25, 0.25, 0.3, 1.0)
        self.display_list = compile_display_list(
            draw_box, min_corner, max_corner)

    def draw(self):
        glEnable(GL_LIGHTING)
        glEnable(GL_LIGHT0)
        glEnable(GL_COLOR_MATERIAL)
        glLightfv(GL_LIGHT0, GL_POSITION, self.light_position)
        glLightfv(GL_LIGHT0, GL_AMBIENT, self.ambient_light)
        glColor3f(*self.color)
        glCallList(self.display_list)
        glDisable(GL_LIGHTING)


class Sign:
    def __init__(self, picture_path, width, bottom):
        image = pygame.image.load(str(picture_path))
        surface = image.convert_alpha()
        self.texture = upload_surface(surface, flipped=True)
        self.half_width = width / 2.0
        self.bottom = bottom
        self.top = bottom + (width * surface.get_height()
                             / surface.get_width())
        self.opacity = 1.0

    def draw(self):
        glEnable(GL_TEXTURE_2D)
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
        glBindTexture(GL_TEXTURE_2D, self.texture)
        glColor4f(1.0, 1.0, 1.0, self.opacity)
        draw_textured_rectangle(-self.half_width, self.bottom,
                                self.half_width, self.top)
        glDisable(GL_BLEND)
        glDisable(GL_TEXTURE_2D)


class HelpersScene(Scene):
    def __init__(self):
        self.crate = Crate((-1.2, -1.2, -0.5), (1.2, -0.4, 0.5),
                           (0.8, 0.55, 0.3))
        picture_path = Path(__file__).with_name("KnAshort.png")
        self.sign = Sign(picture_path, 2.6, -0.4)

    def draw(self):
        self.crate.draw()
        self.sign.draw()


if __name__ == "__main__":
    window = TutorialWindow("Lesson 11 - helpers from lib")
    window.run(HelpersScene())
