import os

import numpy
import pygame

from demos.retro_neons.c64_wall_screen import FadingInClip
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
        self.video_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "resources", "KA+.mp4")
        self.video_picture_width = 960
        self.video_fade_in_seconds = 3.0
        self.video = None

    def prepare(self):
        self.scene = Scene1Kick(self.pixel_width, self.pixel_height)
        self.texture = Texture2D(self._painted())

    def switch_on(self):
        self.switched_on = True

    def skip_to_video(self):
        self.scene.skip_to_end()

    @property
    def finished(self):
        return self.video is not None and self.video.finished

    @property
    def video_playing(self):
        return self.video is not None

    @property
    def tune_due(self):
        return self.scene.frame >= self.tune_start_frame

    @property
    def appeared_letter_count(self):
        return self.scene.scroll.appeared_letter_count

    @property
    def scrolled_share(self):
        return self.appeared_letter_count / len(self.scene.scroll.letters)

    def _painted(self):
        self.scene.draw(self.surface)
        top_row_first = pygame.image.tobytes(self.surface, "RGBA", False)
        return numpy.frombuffer(top_row_first, dtype=numpy.uint8).reshape(self.pixel_height, self.pixel_width, 4)

    def update(self, seconds):
        if not self.switched_on or self.finished:
            return
        if self.scene.finished:
            self._play_video()
        else:
            self._play_scene(seconds)

    def _play_video(self):
        if self.video is None:
            self.video = FadingInClip(self.video_path, self.width / self.height, self.video_picture_width,
                                      self.video_fade_in_seconds)
        self.video.update()

    def _play_scene(self, seconds):
        self.pending_frames += seconds * self.scene_frames_per_second
        if self.pending_frames < 1.0:
            return
        while self.pending_frames >= 1.0 and not self.scene.finished:
            self.pending_frames -= 1.0
            self.scene.update()
        self.texture.update(self._painted())

    def draw(self):
        shown_texture = self.texture if self.video is None else self.video.texture
        with SceneMirror().readable_texturing():
            self.draw_picture(shown_texture.id, self.glow_color)
