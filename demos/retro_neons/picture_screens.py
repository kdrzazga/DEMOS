import math
import os

import numpy
import pygame
from OpenGL.GL import *

from lib.urban.neon.textures import TextureAtlas


class ScreenPicture:

    def __init__(self, file_name, region, circling):
        self.file_name = file_name
        self.region = region
        self.circling = circling
        self.visible_share = 0.7
        self.circle_radius_share = 0.15
        self.slots_when_circling = 4

    @property
    def slots(self):
        return self.slots_when_circling if self.circling else 1

    def texture_corners(self):
        region = self.region
        share = self.visible_share if self.circling else 1.0
        center_u = (region.left + region.right) / 2.0
        center_v = (region.bottom + region.top) / 2.0
        half_width = (region.right - region.left) / 2.0 * share
        half_height = (region.top - region.bottom) / 2.0 * share
        return ((center_u + half_width, center_v - half_height), (center_u - half_width, center_v - half_height),
                (center_u - half_width, center_v + half_height), (center_u + half_width, center_v + half_height))

    def circle_radius(self):
        return self.circle_radius_share * (self.region.top - self.region.bottom) if self.circling else 0.0


class PictureCollection:

    def __init__(self):
        folder = os.path.dirname(os.path.abspath(__file__))
        self.billboards_directory = os.path.join(folder, "resources", "billboards")
        self.shared_directory = os.path.join(folder, "..", "..", "lib", "resources")
        self.shared_file_names = ("K&Alogo.png", "dragon.png", "amiga-500-bootscreen.jpg", "amos-logo.png")
        self.reserved_file_names = ("FlashpartyLN.png", "flashpartySQ.png")
        self.picture_extensions = (".png", ".jpg", ".jpeg", ".bmp")
        self.atlas_size = 2048
        self.screen_aspect = 1.55
        self.background_color = (0, 0, 0)
        self.small_picture_pixels = 60000
        self.small_picture_share = (0.45, 0.4)

    def paths(self):
        billboard_names = sorted(name for name in os.listdir(self.billboards_directory)
                                 if name.lower().endswith(self.picture_extensions)
                                 and name not in self.reserved_file_names)
        return ([os.path.join(self.shared_directory, name) for name in self.shared_file_names]
                + [os.path.join(self.billboards_directory, name) for name in billboard_names])

    def store(self):
        paths = self.paths()
        atlas = TextureAtlas(self.atlas_size)
        cell_size = self._largest_cell(len(paths), atlas.padding)
        pictures = [self._stored(atlas, path, cell_size) for path in paths]
        return atlas.upload(), pictures

    def _stored(self, atlas, path, cell_size):
        image = pygame.image.load(path).convert_alpha()
        small = image.get_width() * image.get_height() < self.small_picture_pixels
        return ScreenPicture(os.path.basename(path), atlas.add(self._fitted(image, cell_size, small)), small)

    def _largest_cell(self, picture_count, padding):
        columns = 0
        rows = 0
        width = height = 0
        while columns * rows < picture_count:
            columns += 1
            width = self.atlas_size // columns - padding
            height = round(width / self.screen_aspect)
            rows = self.atlas_size // (height + padding)
        return width, height

    def _fitted(self, picture, cell_size, small):
        share_across, share_up = self.small_picture_share if small else (1.0, 1.0)
        scale = min(cell_size[0] * share_across / picture.get_width(),
                    cell_size[1] * share_up / picture.get_height())
        fitted = pygame.transform.smoothscale(picture, (max(1, round(picture.get_width() * scale)),
                                                        max(1, round(picture.get_height() * scale))))
        cell = pygame.Surface(cell_size, pygame.SRCALPHA)
        cell.fill(self.background_color)
        cell.blit(fitted, fitted.get_rect(center=cell.get_rect().center))
        return cell


class PlaylistMaker:

    def __init__(self, picture_count, randomness):
        self.picture_count = picture_count
        self.randomness = randomness
        self.playlist_length = min(6, picture_count)
        self.different_loops = math.perm(picture_count, self.playlist_length) // self.playlist_length

    def make(self, playlist_count):
        playlists = []
        used_loops = set()
        while len(playlists) < playlist_count:
            if len(used_loops) == self.different_loops:
                used_loops.clear()
            playlist = self.randomness.sample(range(self.picture_count), self.playlist_length)
            loop = self._starting_from_smallest(playlist)
            if loop not in used_loops:
                used_loops.add(loop)
                playlists.append(playlist)
        return numpy.array(playlists, dtype=numpy.int64).reshape(-1, self.playlist_length)

    @staticmethod
    def _starting_from_smallest(playlist):
        first = playlist.index(min(playlist))
        return tuple(playlist[first:] + playlist[:first])


class PictureScreens:

    def __init__(self, signs, randomness):
        self.randomness = randomness
        self.wall_offset = 0.2
        self.slowest_pictures_per_second = 2.0
        self.fastest_pictures_per_second = 4.0
        self.positions = numpy.array([tuple(corner + sign.facing * self.wall_offset)
                                      for sign in signs for corner in sign.corners],
                                     dtype=numpy.float32).reshape(-1, 3)
        self.rates = numpy.array([randomness.uniform(self.slowest_pictures_per_second,
                                                     self.fastest_pictures_per_second) for _ in signs])
        self.elapsed_slots = numpy.array([randomness.uniform(0.0, 1000.0) for _ in signs])
        self.atlas_texture = None
        self.picture_corners = None
        self.circle_radii = None
        self.pictures = []
        self.playlists = None
        self.playlist_slots = None
        self.first_slots = None
        self.texture_corners = None

    def prepare(self):
        self.atlas_texture, pictures = PictureCollection().store()
        self.show(pictures)

    def show(self, pictures):
        self.pictures = pictures
        self.picture_corners = numpy.array([picture.texture_corners() for picture in pictures])
        self.circle_radii = numpy.array([picture.circle_radius() for picture in pictures])
        slots_per_picture = numpy.array([picture.slots for picture in pictures])
        self.playlists = PlaylistMaker(len(pictures), self.randomness).make(len(self.rates))
        self.playlist_slots = slots_per_picture[self.playlists].astype(numpy.float64)
        self._start_playlists()

    def _start_playlists(self):
        self.first_slots = numpy.cumsum(self.playlist_slots, axis=1) - self.playlist_slots
        self.update(0.0)

    def hold_picture(self, file_name, near_point, seconds):
        if len(self.rates) == 0:
            return
        screen = self._screen_nearest(near_point)
        picture = [picture.file_name for picture in self.pictures].index(file_name)
        if picture not in self.playlists[screen]:
            self.playlists[screen, 0] = picture
        turn = list(self.playlists[screen]).index(picture)
        self.playlist_slots[screen, turn] = seconds * self.rates[screen]
        self._start_playlists()

    def hide_screen(self, near_point):
        self.positions.reshape(-1, 4, 3)[self._screen_nearest(near_point)] = 0.0

    def _screen_nearest(self, point):
        centers = self.positions.reshape(-1, 4, 3).mean(axis=1)
        return int(numpy.argmin(numpy.linalg.norm(centers - numpy.array(tuple(point)), axis=1)))

    def update(self, seconds):
        self.elapsed_slots = (self.elapsed_slots + self.rates * seconds) % self.playlist_slots.sum(axis=1)
        screens = numpy.arange(len(self.rates))
        turns = (self.elapsed_slots[:, None] >= self.first_slots).sum(axis=1) - 1
        shown = self.playlists[screens, turns]
        progress = (self.elapsed_slots - self.first_slots[screens, turns]) / self.playlist_slots[screens, turns]
        angles = 2.0 * numpy.pi * progress
        circling = numpy.stack((numpy.cos(angles), numpy.sin(angles)), axis=1) * self.circle_radii[shown][:, None]
        corners = self.picture_corners[shown] + circling[:, None, :]
        self.texture_corners = corners.reshape(-1, 2).astype(numpy.float32)

    def draw(self):
        if len(self.positions) == 0:
            return
        glPushAttrib(GL_ENABLE_BIT | GL_TEXTURE_BIT | GL_CURRENT_BIT)
        glDisable(GL_LIGHTING)
        glDisable(GL_BLEND)
        glEnable(GL_TEXTURE_2D)
        glTexEnvi(GL_TEXTURE_ENV, GL_TEXTURE_ENV_MODE, GL_MODULATE)
        self.atlas_texture.bind()
        glColor4f(1.0, 1.0, 1.0, 1.0)
        glEnableClientState(GL_VERTEX_ARRAY)
        glEnableClientState(GL_TEXTURE_COORD_ARRAY)
        glVertexPointer(3, GL_FLOAT, 0, self.positions)
        glTexCoordPointer(2, GL_FLOAT, 0, self.texture_corners)
        glDrawArrays(GL_QUADS, 0, len(self.positions))
        glDisableClientState(GL_TEXTURE_COORD_ARRAY)
        glDisableClientState(GL_VERTEX_ARRAY)
        glPopAttrib()
