import pygame
from OpenGL.GL import *

from lib.winter_demo.snow_logo import SnowLogo
from lib.display_list import new_display_list


class TypedSnowText(SnowLogo):
    def __init__(self, text, center_x, top, width, ground_height):
        pygame.font.init()
        self.text = text
        self.font_name = "verdana"
        self.font_size = 96
        self.color = (16, 44, 120)
        self.letter_time = 0.07
        self.letters_shown = 0
        font = pygame.font.SysFont(self.font_name, self.font_size)
        surface = font.render(text, True, self.color)
        self.letter_ends = [min(1.0, font.size(text[:count])[0] / surface.get_width()) for count in range(len(text) + 1)]
        self.width = width
        self.depth = width * surface.get_height() / surface.get_width()
        self.left = center_x - width / 2.0
        self.top = top
        self.ground_height = ground_height
        self.lift = 0.035
        self.rows = 2
        self.texture = self._upload(surface)
        self.letter_lists = [self._compile_letter(start, end) for start, end in zip(self.letter_ends, self.letter_ends[1:])]

    def _compile_letter(self, start, end):
        with new_display_list() as display_list:
            for row in range(self.rows):
                glBegin(GL_QUAD_STRIP)
                for across in (start, end):
                    for down in ((row + 1) / self.rows, row / self.rows):
                        glTexCoord2f(across, 1.0 - down)
                        glVertex3f(*self._surface_point(across, down))
                glEnd()
        return display_list

    def duration(self):
        return self.letter_time * len(self.text)

    def update(self, typing_for):
        self.letters_shown = max(0, min(len(self.text), int(typing_for / self.letter_time)))

    def _draw_picture(self):
        for display_list in self.letter_lists[:self.letters_shown]:
            glCallList(display_list)
