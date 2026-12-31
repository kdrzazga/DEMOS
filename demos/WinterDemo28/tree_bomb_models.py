import copy
import math

import numpy

from demos.WinterDemo28.bomb_decoration import BombDecoration
from demos.WinterDemo28.bomb_shapes import FittingsShape, GlassShape, join_meshes, lathe_mesh, smooth_curve, wire_mesh
from demos.WinterDemo28.christmas_bomb import ChristmasBombModels
from demos.WinterDemo28.glass_shader import GlassShader
from lib.modelling.mesh_list import create_repeating_texture


class SmoothGlassShape(GlassShape):
    def __init__(self):
        super().__init__()
        self.bowl_depth = 0.0
        self.ray_depth = 0.0


class SmallDecoration(BombDecoration):
    def __init__(self, glass_shape):
        super().__init__(glass_shape)
        self.band_latitude = 1.04
        self.band_half_height = 0.028
        self.band_line = 0.006
        self.band_bead_count = 48
        self.band_bead_radius = 0.011
        self.top_star_latitude = 1.15
        self.top_star_radius = 0.035
        self.top_star_count = 12
        self.snow_cap_latitude = 1.33
        self.petal_start = 1.16
        self.petal_length = 0.28
        self.petal_width = 0.06
        self.petal_line = 0.006

    def pixels(self):
        azimuth, polar_angle = numpy.meshgrid((numpy.arange(self.width) + 0.5) * math.tau / self.width,
                                              (numpy.arange(self.height) + 0.5) * math.pi / self.height)
        latitude = 0.5 * math.pi - polar_angle
        star_arc = self._repeated_arc(azimuth, self.top_star_count, 0.0, numpy.cos(latitude))
        petal_outline, petal_filling = self._petals(azimuth, latitude)
        gold = numpy.maximum(self._bands(azimuth, latitude), petal_outline)
        gold = numpy.maximum(gold, self._star(star_arc, latitude - self.top_star_latitude, self.top_star_radius))
        glitter = numpy.maximum(self._snow_cap(azimuth, latitude), petal_filling) * (1.0 - gold)
        channels = numpy.stack((gold, glitter, numpy.zeros_like(gold)), axis=-1)
        return numpy.round(channels * 255.0).astype(numpy.uint8)


class LightFittingsShape(FittingsShape):
    def cap_mesh(self):
        cap = lathe_mesh(smooth_curve(self.cap_profile, 2), 60, self.cap_flutes // 2, self.cap_flute_depth,
                         self.fluted_heights)
        finial = lathe_mesh(smooth_curve(self.finial_profile, 2), 20)
        turn = numpy.linspace(-0.5 * numpy.pi, 1.5 * numpy.pi, 25)
        loop_path = numpy.stack((self.loop_radius * numpy.cos(turn),
                                 self.loop_center + self.loop_radius * numpy.sin(turn), numpy.zeros_like(turn)), axis=1)
        return join_meshes((cap, finial, wire_mesh(loop_path, (0.0, 0.0, 1.0), self.loop_thickness, 6)))

    def hook_mesh(self):
        path = numpy.concatenate((self._curl(self.lower_curl_center, self.lower_curl_radius, 390.0, 180.0),
                                  self._stem(),
                                  self._curl(self.upper_curl_center, self.upper_curl_radius, 0.0, 205.0)))
        return wire_mesh(path[::3], (1.0, 0.0, 0.0), self.hook_thickness, 6)


class TreeBombModels(ChristmasBombModels):
    def __init__(self):
        glass_shape = SmoothGlassShape()
        fittings_shape = LightFittingsShape()
        self.hang_height = fittings_shape.hang_height
        self.loop_top = fittings_shape.loop_top
        self.shader = GlassShader()
        self.decoration_texture = create_repeating_texture(SmallDecoration(glass_shape).pixels())
        self.glass_list = self._compile(*glass_shape.mesh(32, 56))
        self.reflected_glass_list = self.glass_list
        self.cap_list = self._compile(*fittings_shape.cap_mesh())
        self.hook_list = self._compile(*fittings_shape.hook_mesh())
        self.fine_glass_list = self._compile(*glass_shape.mesh(80, 140))

    def fine_version(self):
        fine_models = copy.copy(self)
        fine_models.glass_list = self.fine_glass_list
        return fine_models
