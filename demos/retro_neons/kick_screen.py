import numpy
import pygame

from demos.retro_neons.scene1_kick import Scene1Kick
from demos.retro_neons.scene_mirror import SceneMirror
from lib.particles import Texture2D
from lib.wall_screen import WallScreen


class KickWallScreen(WallScreen):

    def __init__(self, face, across, rise, width, height):
        super().__init__(face, across, rise, width)
        self.place(height)
        self.glow_spread = (1.12, 1.25)
        self.glow_strength = 0.3
        self.glow_color = (1.0, 1.0, 1.0)
        self.scene_frames_per_second = 60
        self.tune_start_frame = 250
        self.pixel_height = 990
        self.pixel_width = round(self.pixel_height * width / height)
        self.surface = pygame.Surface((self.pixel_width, self.pixel_height), 0, 32)
        self.scene = None
        self.texture = None
        self.switched_on = False
        self.pending_frames = 0.0

    def prepare(self):
        self.scene = Scene1Kick(self.pixel_width, self.pixel_height)
        self.texture = Texture2D(self._painted())

    def switch_on(self):
        self.switched_on = True

    @property
    def finished(self):
        return self.scene.finished

    @property
    def tune_due(self):
        return self.scene.frame >= self.tune_start_frame

    @property
    def appeared_letter_count(self):
        return self.scene.scroll.appeared_letter_count

    def _painted(self):
        self.scene.draw(self.surface)
        top_row_first = pygame.image.tobytes(self.surface, "RGBA", False)
        return numpy.frombuffer(top_row_first, dtype=numpy.uint8).reshape(self.pixel_height, self.pixel_width, 4)

    def update(self, seconds):
        if not self.switched_on or self.finished:
            return
        self.pending_frames += seconds * self.scene_frames_per_second
        if self.pending_frames < 1.0:
            return
        while self.pending_frames >= 1.0 and not self.finished:
            self.pending_frames -= 1.0
            self.scene.update()
        self.texture.update(self._painted())

    def draw(self):
        with SceneMirror().readable_texturing():
            self.draw_picture(self.texture.id, self.glow_color)
