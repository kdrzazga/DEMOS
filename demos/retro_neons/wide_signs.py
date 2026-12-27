import math
import os

import pygame
from OpenGL.GL import *

from lib.urban.neon.textures import GlTexture


class WideSign:

    def __init__(self, sign, picture_path, background_color):
        self.picture_path = picture_path
        self.background_color = background_color
        self.wall_offset = 0.2
        self.picture_lift = 0.05
        self.facing = sign.facing
        self.bottom_left = sign.corners[0] + sign.facing * self.wall_offset
        self.across = sign.corners[1] - sign.corners[0]
        self.upward = sign.corners[3] - sign.corners[0]
        self.picture_share_across = 1.0
        self.picture_share_up = 1.0
        self.texture = None

    def prepare(self):
        picture = pygame.image.load(self.picture_path).convert_alpha()
        self.texture = GlTexture(picture, repeating=False)
        picture_aspect = picture.get_width() / picture.get_height()
        relative_aspect = picture_aspect * self.upward.length() / self.across.length()
        self.picture_share_across = min(1.0, relative_aspect)
        self.picture_share_up = min(1.0, 1.0 / relative_aspect)

    def update(self, seconds):
        pass

    def picture_position(self):
        return 0.5

    def picture_corners(self):
        left = self.picture_position() * (1.0 - self.picture_share_across)
        bottom = 0.5 * (1.0 - self.picture_share_up)
        return self._corners(left, bottom, self.picture_share_across, self.picture_share_up, self.picture_lift)

    def _corners(self, left, bottom, width, height, lift):
        start = self.bottom_left + self.facing * lift + self.across * left + self.upward * bottom
        across = self.across * width
        upward = self.upward * height
        return start, start + across, start + across + upward, start + upward

    def draw(self):
        glDisable(GL_TEXTURE_2D)
        glColor4f(*self.background_color, 1.0)
        glBegin(GL_QUADS)
        for corner in self._corners(0.0, 0.0, 1.0, 1.0, 0.0):
            glVertex3f(*corner)
        glEnd()
        glEnable(GL_TEXTURE_2D)
        self.texture.bind()
        glColor4f(1.0, 1.0, 1.0, 1.0)
        glBegin(GL_QUADS)
        for corner, (u, v) in zip(self.picture_corners(), ((1.0, 0.0), (0.0, 0.0), (0.0, 1.0), (1.0, 1.0))):
            glTexCoord2f(u, v)
            glVertex3f(*corner)
        glEnd()


class SlidingPictureSign(WideSign):

    def __init__(self, sign, picture_path, background_color):
        super().__init__(sign, picture_path, background_color)
        self.there_and_back_seconds = 5.0
        self.elapsed_seconds = 0.0

    def update(self, seconds):
        self.elapsed_seconds = (self.elapsed_seconds + seconds) % self.there_and_back_seconds

    def picture_position(self):
        return 0.5 - 0.5 * math.cos(2.0 * math.pi * self.elapsed_seconds / self.there_and_back_seconds)


class WideSigns:

    def __init__(self, glyph_signs, logo_spots, balloon_spots):
        resources = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "lib", "resources")
        self.logo_path = os.path.join(resources, "K&Alogo.png")
        self.balloon_path = os.path.join(resources, "baloon.png")
        self.logo_background = (0.0, 0.0, 0.0)
        self.balloon_background = (1.0, 1.0, 1.0)
        self.free_signs = list(glyph_signs)
        self.signs = [WideSign(self._take_nearest(spot), self.logo_path, self.logo_background)
                      for spot in logo_spots]
        self.signs += [SlidingPictureSign(self._take_nearest(spot), self.balloon_path, self.balloon_background)
                       for spot in balloon_spots]

    def _take_nearest(self, spot):
        nearest = min(self.free_signs, key=lambda sign: ((sign.corners[0] + sign.corners[2]) * 0.5 - spot).length())
        self.free_signs.remove(nearest)
        return nearest

    def prepare(self):
        for sign in self.signs:
            sign.prepare()

    def update(self, seconds):
        for sign in self.signs:
            sign.update(seconds)

    def draw(self):
        glPushAttrib(GL_ENABLE_BIT | GL_COLOR_BUFFER_BIT | GL_TEXTURE_BIT | GL_CURRENT_BIT)
        glDisable(GL_LIGHTING)
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
        glTexEnvi(GL_TEXTURE_ENV, GL_TEXTURE_ENV_MODE, GL_MODULATE)
        for sign in self.signs:
            sign.draw()
        glPopAttrib()
