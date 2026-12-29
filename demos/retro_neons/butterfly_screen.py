import os

import numpy
import pygame

from demos.retro_neons.butterfly_swarm import EscapingButterflies
from demos.retro_neons.scene_mirror import SceneMirror
from lib.wall_screen import WallScreen
from lib.butterfly_credits import ButterflyCredits
from lib.particles import Texture2D


class ButterflyWallScreen(WallScreen):

    def __init__(self, face, across, rise, width, height):
        super().__init__(face, across, rise, width)
        self.place(height)
        self.glow_spread = (1.12, 1.25)
        self.glow_strength = 0.3
        self.glow_color = (1.0, 1.0, 1.0)
        self.backdrop_color = (0, 0, 0, 255)
        self.pixel_height = 360
        self.pixel_width = round(self.pixel_height * width / height)
        self.surface = pygame.Surface((self.pixel_width, self.pixel_height), pygame.SRCALPHA)
        self.credits = ButterflyCredits(0, 0, self.pixel_width, self.pixel_height)
        self.escaping_butterflies = EscapingButterflies(0, 0, self.pixel_width, self.pixel_height)
        self.escaping_butterflies.speed_factor = 2.0
        self.credits.butterflies = self.escaping_butterflies
        self.texture = None
        self.playing = False
        self.has_frame = False
        self.black = False
        self.writing = False
        self.black_color = (0, 0, 0, 255)
        self.thanks_lines = ("Thanks", "for watching")
        self.thanks_color = (255, 255, 255)
        self.thanks_share_of_width = 0.8
        self.letters_per_second = 14.0
        self.seconds_writing = 0.0
        self.written_letters = 0
        self.thanks_font_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "lib",
                                             "resources", "Topaznew.ttf")
        self.thanks_font = None

    def prepare(self):
        self.texture = Texture2D(self._painted())
        self.thanks_font = self._font_filling_width()

    def _font_filling_width(self):
        trial_size = 100
        widest = max(pygame.font.Font(self.thanks_font_path, trial_size).size(line)[0] for line in self.thanks_lines)
        return pygame.font.Font(self.thanks_font_path,
                                int(trial_size * self.thanks_share_of_width * self.pixel_width / widest))

    def turn_black(self):
        self.black = True
        self.has_frame = True
        self.glow_strength = 0.0
        self.texture.update(self._painted())

    def write_thanks(self):
        self.writing = True

    def _painted(self):
        if self.black:
            self._paint_thanks()
        else:
            self.surface.fill(self.backdrop_color)
            self.credits.draw(self.surface)
        return self._pixels()

    def _paint_thanks(self):
        self.surface.fill(self.black_color)
        letters_left = self.written_letters
        line_height = self.thanks_font.get_linesize()
        top = (self.pixel_height - line_height * len(self.thanks_lines)) // 2
        for line_number, line in enumerate(self.thanks_lines):
            left = (self.pixel_width - self.thanks_font.size(line)[0]) // 2
            written = self.thanks_font.render(line[:letters_left], True, self.thanks_color)
            self.surface.blit(written, (left, top + line_number * line_height))
            letters_left = max(letters_left - len(line), 0)

    def _write_on(self, seconds):
        self.seconds_writing += seconds
        due_letters = min(int(self.seconds_writing * self.letters_per_second), sum(map(len, self.thanks_lines)))
        if due_letters > self.written_letters:
            self.written_letters = due_letters
            self.texture.update(self._painted())

    def _pixels(self):
        top_row_first = pygame.image.tobytes(self.surface, "RGBA", False)
        return numpy.frombuffer(top_row_first, dtype=numpy.uint8).reshape(self.pixel_height, self.pixel_width, 4)

    def update(self, seconds):
        if self.black:
            if self.writing:
                self._write_on(seconds)
            return
        if not self.playing:
            return
        self.credits.update(seconds)
        self.texture.update(self._painted())
        self.has_frame = True

    def draw(self):
        if self.has_frame:
            with SceneMirror().readable_texturing():
                self.draw_picture(self.texture.id, self.glow_color)
