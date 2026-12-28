import os

import pygame

from lib.urban.neon.textures import SignArt


class NeonPicture:

    def __init__(self, file_name, glow_color):
        self.file_name = file_name
        self.glow_color = glow_color


class NeonPictureShelf:

    def __init__(self):
        self.directory = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "lib", "resources",
                                      "graffiti")
        self.pictures = (NeonPicture("ka+vertical.png", (255, 90, 60)),
                         NeonPicture("retro.png", (150, 240, 190)),
                         NeonPicture("demoscene1.png", (60, 140, 255)),
                         NeonPicture("ka+vertical3.png", (190, 230, 255)),
                         NeonPicture("demoscene2.png", (255, 180, 60)))
        self.tallest_pixels = 450
        self.background_color = (0, 0, 0, 255)

    def store(self, atlas):
        return [self._stored(atlas, picture) for picture in self.pictures]

    def _stored(self, atlas, picture):
        image = pygame.image.load(os.path.join(self.directory, picture.file_name)).convert_alpha()
        image = image.subsurface(image.get_bounding_rect())
        scale = min(1.0, self.tallest_pixels / image.get_height())
        fitted = pygame.transform.smoothscale(image, (round(image.get_width() * scale),
                                                      round(image.get_height() * scale)))
        panel = pygame.Surface(fitted.get_size(), pygame.SRCALPHA)
        panel.fill(self.background_color)
        panel.blit(fitted, (0, 0))
        return SignArt(atlas.add(panel), picture.glow_color, panel.get_width() / panel.get_height())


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
