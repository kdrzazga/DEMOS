import numpy
from OpenGL.GL import *

from lib.winter_demo.vector_math import clamp01, ease


class LensSnow:
    def __init__(self, aspect, seed=0):
        self.aspect = aspect
        self.texture_height = 360
        self.center = (0.53, 0.56)
        self.clump_count = 34
        self.speck_count = 110
        self.splat_time = 0.07
        self.stay_time = 0.45
        self.melt_time = 1.4
        self.starting_scale = 0.55
        self.slide = 0.07
        self.thinnest_visible = 0.05
        self.edge_sharpness = 4.0
        self.packing = 0.75
        self.border_fade = 0.04
        self.snow_color = (0.95, 0.975, 1.0)
        self.random_generator = numpy.random.default_rng(seed)
        self.since_impact = None
        self.texture = None

    def _smooth_noise(self, shape, cells):
        rows, columns = shape
        lattice = self.random_generator.random((cells + 2, int(cells * self.aspect) + 3))
        down = numpy.linspace(0.0, cells, rows)
        across = numpy.linspace(0.0, cells * self.aspect, columns)
        row, column = down.astype(int), across.astype(int)
        fade_down = (down - row)[:, None]
        fade_across = (across - column)[None, :]
        fade_down = fade_down * fade_down * (3.0 - 2.0 * fade_down)
        fade_across = fade_across * fade_across * (3.0 - 2.0 * fade_across)
        top = lattice[row][:, column] * (1.0 - fade_across) + lattice[row][:, column + 1] * fade_across
        bottom = lattice[row + 1][:, column] * (1.0 - fade_across) + lattice[row + 1][:, column + 1] * fade_across
        return top * (1.0 - fade_down) + bottom * fade_down

    def _add_lump(self, thickness, across, up, middle, radius, stretch, angle, weight):
        shifted_x, shifted_y = across - middle[0], up - middle[1]
        along = shifted_x * numpy.cos(angle) + shifted_y * numpy.sin(angle)
        aside = shifted_y * numpy.cos(angle) - shifted_x * numpy.sin(angle)
        distance = (along / (radius * stretch)) ** 2 + (aside / radius) ** 2
        thickness += weight * numpy.clip(1.0 - distance, 0.0, 1.0) ** 2

    def picture(self):
        rows, columns = self.texture_height, int(self.texture_height * self.aspect)
        across, up = numpy.meshgrid(numpy.linspace(0.0, self.aspect, columns), numpy.linspace(0.0, 1.0, rows))
        thickness = numpy.zeros((rows, columns))
        center_x, center_y = self.center[0] * self.aspect, self.center[1]
        chance = self.random_generator
        for _ in range(self.clump_count):
            angle, reach = chance.uniform(0.0, numpy.pi * 2.0), abs(chance.normal(0.0, 0.17))
            middle = center_x + numpy.cos(angle) * reach, center_y + numpy.sin(angle) * reach
            self._add_lump(thickness, across, up, middle, chance.uniform(0.07, 0.16), chance.uniform(1.0, 1.7), angle,
                           chance.uniform(0.35, 0.8))
        for _ in range(self.speck_count):
            angle, reach = chance.uniform(0.0, numpy.pi * 2.0), chance.uniform(0.22, 0.75)
            middle = center_x + numpy.cos(angle) * reach, center_y + numpy.sin(angle) * reach
            self._add_lump(thickness, across, up, middle, chance.uniform(0.008, 0.034), chance.uniform(1.0, 2.6), angle,
                           chance.uniform(0.4, 0.9))
        rough = 0.55 * self._smooth_noise(thickness.shape, 9) + 0.3 * self._smooth_noise(thickness.shape, 26) \
            + 0.25 * self._smooth_noise(thickness.shape, 70)
        thickness = 1.0 - numpy.exp(-self.packing * thickness * (0.35 + 1.1 * rough))
        to_border = numpy.minimum(numpy.minimum(across, self.aspect - across), numpy.minimum(up, 1.0 - up))
        thickness *= numpy.clip(to_border / self.border_fade, 0.0, 1.0)
        thickness /= thickness.max()
        slope_up, slope_across = numpy.gradient(thickness)
        relief = numpy.clip(0.90 + (slope_across - slope_up) * 4.5 + (rough - 0.55) * 0.3, 0.62, 1.05)
        shades = numpy.clip(relief[:, :, None] * numpy.array(self.snow_color), 0.0, 1.0)
        return (numpy.concatenate((shades, thickness[:, :, None]), axis=2) * 255.0).astype(numpy.uint8)

    def prepare(self):
        if self.texture is not None:
            return
        picture = self.picture()
        self.texture = glGenTextures(1)
        glBindTexture(GL_TEXTURE_2D, self.texture)
        for setting, value in ((GL_TEXTURE_MIN_FILTER, GL_LINEAR), (GL_TEXTURE_MAG_FILTER, GL_LINEAR),
                               (GL_TEXTURE_WRAP_S, GL_CLAMP_TO_EDGE), (GL_TEXTURE_WRAP_T, GL_CLAMP_TO_EDGE)):
            glTexParameteri(GL_TEXTURE_2D, setting, value)
        glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA, picture.shape[1], picture.shape[0], 0, GL_RGBA, GL_UNSIGNED_BYTE,
                     picture.tobytes())
        glBindTexture(GL_TEXTURE_2D, 0)

    def hit(self):
        self.since_impact = 0.0

    def update(self, dt):
        if self.since_impact is not None:
            self.since_impact += dt

    def visible(self):
        return self.since_impact is not None and self.since_impact < self.stay_time + self.melt_time

    def melted(self):
        return clamp01((self.since_impact - self.stay_time) / self.melt_time)

    def melted_thickness(self):
        return self.thinnest_visible + (1.0 - self.thinnest_visible) * self.melted()

    def corners(self):
        scale = self.starting_scale + (1.0 - self.starting_scale) * ease(self.since_impact / self.splat_time)
        fallen = self.slide * self.melted() ** 2
        return [(across, up, self.center[0] + (across - self.center[0]) * scale,
                 self.center[1] + (up - self.center[1]) * scale - fallen)
                for across, up in ((0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0))]

    def _show_only_thick_snow(self):
        glTexEnvi(GL_TEXTURE_ENV, GL_TEXTURE_ENV_MODE, GL_COMBINE)
        glTexEnvi(GL_TEXTURE_ENV, GL_COMBINE_RGB, GL_REPLACE)
        glTexEnvi(GL_TEXTURE_ENV, GL_SOURCE0_RGB, GL_TEXTURE)
        glTexEnvi(GL_TEXTURE_ENV, GL_COMBINE_ALPHA, GL_SUBTRACT)
        glTexEnvi(GL_TEXTURE_ENV, GL_SOURCE0_ALPHA, GL_TEXTURE)
        glTexEnvi(GL_TEXTURE_ENV, GL_SOURCE1_ALPHA, GL_PRIMARY_COLOR)
        glTexEnvf(GL_TEXTURE_ENV, GL_ALPHA_SCALE, self.edge_sharpness)

    def draw(self):
        if not self.visible():
            return
        self.prepare()
        glMatrixMode(GL_PROJECTION)
        glPushMatrix()
        glLoadIdentity()
        glOrtho(0.0, 1.0, 0.0, 1.0, -1.0, 1.0)
        glMatrixMode(GL_MODELVIEW)
        glPushMatrix()
        glLoadIdentity()
        glPushAttrib(GL_ENABLE_BIT | GL_COLOR_BUFFER_BIT | GL_CURRENT_BIT | GL_TEXTURE_BIT)
        for feature in (GL_DEPTH_TEST, GL_LIGHTING, GL_FOG, GL_CULL_FACE):
            glDisable(feature)
        glEnable(GL_TEXTURE_2D)
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
        glBindTexture(GL_TEXTURE_2D, self.texture)
        self._show_only_thick_snow()
        glColor4f(1.0, 1.0, 1.0, self.melted_thickness())
        glBegin(GL_QUADS)
        for texture_x, texture_y, x, y in self.corners():
            glTexCoord2f(texture_x, texture_y)
            glVertex2f(x, y)
        glEnd()
        glPopAttrib()
        glPopMatrix()
        glMatrixMode(GL_PROJECTION)
        glPopMatrix()
        glMatrixMode(GL_MODELVIEW)
