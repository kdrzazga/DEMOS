import os

import numpy
import pygame
from OpenGL.GL import glPopMatrix, glPushMatrix, glRotatef, glTranslatef

from lib.space.historical_earth import PLACES, HistoricalEarth, HistoricalMap


class DarkMap(HistoricalMap):
	def __init__(self, map_path, landmarks, **map_options):
		super().__init__(map_path, landmarks, **map_options)
		self.inland_sea_pixels = ((690, 152), (750, 165))
		self.sea_color = (9, 12, 18, 255)
		self.land_color = (47, 48, 52, 255)
		self.border_color = (88, 86, 82, 255)
		self.sea_tolerance = 12
		self.border_contrast = 40

	def _load_map(self):
		image = pygame.image.load(self.map_path)
		sea = image.get_at((0, 0))
		for pixel in self.inland_sea_pixels:
			pygame.draw.flood_fill(image, sea, pixel)
		raw = pygame.image.tobytes(image, "RGBA", False)
		return numpy.frombuffer(raw, dtype=numpy.uint8).reshape(image.get_height(), image.get_width(), 4)

	def equirectangular(self):
		colorful = super().equirectangular()
		pixels = colorful[:, :, :3].astype(numpy.int16)
		sea = numpy.all(numpy.abs(pixels - self.ocean_color[:3].astype(numpy.int16)) <= self.sea_tolerance, axis=2)
		dark = numpy.empty_like(colorful)
		dark[:] = self.land_color
		dark[self._contrast(pixels) > self.border_contrast] = self.border_color
		dark[sea] = self.sea_color
		self.ocean_color = numpy.array(self.sea_color, dtype=numpy.uint8)
		return dark

	@staticmethod
	def _contrast(pixels):
		contrast = numpy.zeros(pixels.shape[:2], dtype=numpy.int16)
		for axis in (0, 1):
			difference = numpy.abs(pixels - numpy.roll(pixels, 1, axis=axis)).max(axis=2)
			contrast = numpy.maximum(contrast, difference)
		return contrast


class DarkGlobe(HistoricalEarth):
	def __init__(self, radius):
		super().__init__(0.0, 0.0, 0.0, year="modern", years=("modern",), radius=radius, tilt=0.0,
		                 spin_speed=0.0, moon_enabled=False)
		self.lift = 0.0
		self.lean = 0.0

	def _historical_map(self, year, seam_longitude, warp_smoothing):
		setup = self.maps[year]
		resources = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "lib", "resources")
		coordinates = {name: (latitude, longitude) for name, latitude, longitude in PLACES}
		landmarks = tuple((name, *coordinates[name], *pixel) for name, pixel in setup["pixels"].items())
		return DarkMap(os.path.join(resources, setup["file"]), landmarks, seam_longitude=seam_longitude,
		               texture_width=setup["texture_width"], warp_smoothing=warp_smoothing,
		               polar_ice_latitude=setup["polar_ice_latitude"], ice_below_map=setup["ice_below_map"])

	def _build_halo(self, size=192):
		self.halo_color = (0.10, 0.12, 0.17)
		return super()._build_halo(size)

	def turn_to(self, orientation):
		self.spin = orientation.spin
		self.lean = orientation.lean

	def draw(self):
		glPushMatrix()
		glTranslatef(0.0, self.lift, 0.0)
		glRotatef(self.lean, 1.0, 0.0, 0.0)
		super().draw()
		glPopMatrix()
