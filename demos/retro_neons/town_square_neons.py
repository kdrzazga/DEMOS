import os

import numpy
import pygame

from lib.urban.neon.textures import SignArt


class NeonPicture:

    def __init__(self, file_name, glow_color):
        self.file_name = file_name
        self.glow_color = glow_color

    def load(self, directory):
        return pygame.image.load(os.path.join(directory, self.file_name)).convert_alpha()


class WhiteLetteredPicture(NeonPicture):

    def __init__(self, file_name):
        super().__init__(file_name, (255, 255, 255))
        self.darkest_letter_channel = 60

    def load(self, directory):
        image = super().load(directory)
        pixels = pygame.surfarray.pixels3d(image)
        letters = pixels.max(axis=2) > self.darkest_letter_channel
        pixels[letters] = 255
        pixels[~letters] = 0
        del pixels
        return image


class NeonPictureShelf:

    def __init__(self):
        self.directory = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "lib", "resources",
                                      "graffiti")
        self.pictures = (NeonPicture("ka+vertical.png", (255, 90, 60)),
                         NeonPicture("retro.png", (255, 255, 255)),
                         NeonPicture("demoscene1.png", (60, 140, 255)),
                         NeonPicture("ka+vertical3.png", (190, 230, 255)),
                         NeonPicture("demoscene2.png", (255, 180, 60)))
        self.white_retro = WhiteLetteredPicture("retro.png")
        self.tallest_pixels = 400
        self.background_color = (0, 0, 0, 255)

    def store(self, atlas):
        return [self._stored(atlas, picture) for picture in self.pictures]

    def store_white_retro(self, atlas):
        return self._stored(atlas, self.white_retro)

    def _stored(self, atlas, picture):
        image = picture.load(self.directory)
        image = image.subsurface(image.get_bounding_rect())
        scale = min(1.0, self.tallest_pixels / image.get_height())
        fitted = pygame.transform.smoothscale(image, (round(image.get_width() * scale),
                                                      round(image.get_height() * scale)))
        panel = pygame.Surface(fitted.get_size(), pygame.SRCALPHA)
        panel.fill(self.background_color)
        panel.blit(fitted, (0, 0))
        return SignArt(atlas.add(panel), picture.glow_color, panel.get_width() / panel.get_height())


class NeonFlash:

    def __init__(self, neons, sign_field, original_art, white_art):
        yellow = (0.78, 0.58, 0.0)
        bright_yellow = (1.0, 0.92, 0.15)
        white = (1.0, 1.0, 1.0)
        self.colors = numpy.array((yellow, bright_yellow, white, bright_yellow, white, bright_yellow, yellow))
        self.seconds_per_change = 0.4
        self.original_colors_share = 0.5
        self.original_glow_color = numpy.array((0.6, 0.95, 0.75))
        self.elapsed = 0.0
        self.sign_field = sign_field
        self.corner_indices = numpy.array([4 * index + corner for index, sign in enumerate(sign_field.signs)
                                           if sign in neons for corner in range(4)], dtype=numpy.int64)
        self.original_texture_corners = sign_field.texture_corners[self.corner_indices]
        self.white_texture_corners = self.original_texture_corners + numpy.array(
            (white_art.region.left - original_art.region.left, white_art.region.bottom - original_art.region.bottom),
            dtype=numpy.float32)

    @property
    def blinking_seconds(self):
        return (len(self.colors) - 1) * self.seconds_per_change

    @property
    def duration(self):
        return self.blinking_seconds / (1.0 - self.original_colors_share)

    @property
    def original_colors_seconds(self):
        return self.duration - self.blinking_seconds

    @property
    def showing_original_colors(self):
        return self.elapsed < self.original_colors_seconds

    def color(self):
        change, progress = divmod((self.elapsed - self.original_colors_seconds) / self.seconds_per_change, 1.0)
        start = min(int(change), len(self.colors) - 2)
        return self.colors[start] + (self.colors[start + 1] - self.colors[start]) * progress

    def update(self, seconds):
        self.elapsed = (self.elapsed + seconds) % self.duration
        if self.showing_original_colors:
            self.sign_field.texture_corners[self.corner_indices] = self.original_texture_corners
            self.sign_field.glow_colors[self.corner_indices, :3] *= self.original_glow_color
            return
        color = self.color()
        self.sign_field.texture_corners[self.corner_indices] = self.white_texture_corners
        self.sign_field.colors[self.corner_indices, :3] *= color
        self.sign_field.glow_colors[self.corner_indices, :3] *= color


class SquareArea:

    def __init__(self):
        self.left = -9.0
        self.right = 46.0
        self.near = 6.0
        self.far = -64.0
        self.front_row_near = -60.0
        self.front_row_right = 58.0

    def contains(self, point):
        right = self.front_row_right if point.z < self.front_row_near else self.right
        return self.left <= point.x <= right and self.far <= point.z <= self.near


class TownSquareNeons:

    def __init__(self, signs, vertical_glyph_arts):
        area = SquareArea()
        self.index_period = 7
        self.neons = tuple(sign for sign in signs
                           if sign.art in vertical_glyph_arts and area.contains(self._center(sign)))
        self.changed_neons = ()

    @property
    def count(self):
        return len(self.neons)

    @staticmethod
    def _center(sign):
        return (sign.corners[0] + sign.corners[2]) * 0.5

    def show_pictures(self, picture_arts):
        changed = []
        for index, neon in enumerate(self.neons):
            picture_number = index % self.index_period
            if picture_number < len(picture_arts):
                self._show_picture(neon, picture_arts[picture_number])
                changed.append(neon)
        self.changed_neons = tuple(changed)

    def showing(self, art):
        return tuple(neon for neon in self.changed_neons if neon.art is art)

    def _show_picture(self, neon, art):
        across = neon.corners[1] - neon.corners[0]
        upward = neon.corners[3] - neon.corners[0]
        width = min(across.length(), upward.length() * art.aspect)
        half_across = across.normalized() * (width / 2.0)
        half_up = upward.normalized() * (width / art.aspect / 2.0)
        center = self._center(neon)
        neon.corners = (center - half_across - half_up, center + half_across - half_up,
                        center + half_across + half_up, center - half_across + half_up)
        neon.art = art

    def _seen_from_behind(self, sign, eye):
        reading_side = (sign.corners[1] - sign.corners[0]).cross(sign.corners[3] - sign.corners[0])
        return (eye - self._center(sign)).dot(reading_side) < 0.0

    def make_readable_from(self, eye, sign_field):
        corners_per_sign = sign_field.texture_corners.reshape(-1, 4, 2)
        for index, sign in enumerate(sign_field.signs):
            if sign in self.changed_neons and self._seen_from_behind(sign, eye):
                corners_per_sign[index, :, 0] = corners_per_sign[index, (1, 0, 3, 2), 0]
