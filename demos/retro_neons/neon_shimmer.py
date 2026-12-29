import numpy
import pygame


class NeonShimmer:

    def __init__(self, sprite, start_frame):
        self.sprite = sprite
        self.start_frame = start_frame
        self.neon_colors = ((0, 255, 240), (255, 20, 147), (255, 255, 0), (57, 255, 20), (150, 0, 255))
        self.band_cycle_pixels = 700
        self.band_slant = 0.5
        self.pixels_per_frame = 12
        self.appear_frames = 15
        self.brightening = 1.5
        self.elapsed_frames = 0
        self.bright_picture = self._create_bright_picture()
        self.color_bands = self._create_color_bands()

    def _create_bright_picture(self):
        picture = pygame.transform.smoothscale(self.sprite.image, self.sprite.drawn_size)
        pixels = pygame.surfarray.pixels3d(picture)
        pixels[:] = numpy.minimum(pixels * self.brightening, 255).astype(numpy.uint8)
        del pixels
        return picture

    def _create_color_bands(self):
        width, height = self.bright_picture.get_size()
        across, down = numpy.ogrid[:width + self.band_cycle_pixels, :height]
        position = ((across + down * self.band_slant) / self.band_cycle_pixels % 1.0) * len(self.neon_colors)
        closed_cycle = numpy.array((*self.neon_colors, self.neon_colors[0]), dtype=numpy.float64)
        color_positions = numpy.arange(len(closed_cycle))
        channels = [numpy.interp(position, color_positions, closed_cycle[:, channel]) for channel in range(3)]
        bands = pygame.Surface((width + self.band_cycle_pixels, height), 0, 32)
        pygame.surfarray.blit_array(bands, numpy.stack(channels, axis=2).astype(numpy.uint8))
        return bands

    def update(self, frame):
        self.elapsed_frames = max(0, frame - self.start_frame)

    def draw(self, surface):
        if self.elapsed_frames == 0:
            return
        band_offset = self.elapsed_frames * self.pixels_per_frame % self.band_cycle_pixels
        shimmering_picture = self.bright_picture.copy()
        shimmering_picture.blit(self.color_bands, (-band_offset, 0), special_flags=pygame.BLEND_RGB_MULT)
        shimmering_picture.set_alpha(round(255 * min(1.0, self.elapsed_frames / self.appear_frames)))
        surface.blit(shimmering_picture, self.sprite.area_on(surface))
