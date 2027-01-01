import math
import random

import numpy
from OpenGL.GL import *

from lib.modelling.mesh_buffer import draw_mesh
from lib.modelling.mesh_list import compile_mesh
from lib.winter_demo.vector_math import ease


class SnowHill:
    def __init__(self, center, heading, land, seed=0):
        self.center = center
        self.heading = heading
        self.land = land
        self.random_generator = random.Random(seed)
        self.height = 5.4
        self.front_reach = 13.5
        self.back_reach = 9.0
        self.side_reach = 9.5
        self.plateau = 1.6
        self.side_plateau = 1.2
        self.grid_steps = 48
        self.edge_sink = 0.12
        self.bumps = [(self.random_generator.uniform(0.25, 0.6), self.random_generator.uniform(0.25, 0.6),
                       self.random_generator.uniform(0.0, math.tau), 0.14) for _ in range(4)]
        self.snow_color = numpy.array(land.snow_white)
        self.shaded_color = numpy.array(land.cyan_shades[2])
        self.track_color = numpy.array((0.46, 0.62, 0.74))
        self.track_offsets = (0.0, 2.6)
        self.display_list = self._compile()

    def world_spot(self, along, across):
        sine, cosine = math.sin(math.radians(self.heading)), math.cos(math.radians(self.heading))
        return (self.center[0] + along * sine + across * cosine, self.center[1] + along * cosine - across * sine)

    def _falloff(self, distance, plateau, reach):
        return 1.0 - ease((abs(distance) - plateau) / (reach - plateau))

    def _rise(self, along, across):
        share = (self._falloff(along, self.plateau, self.front_reach if along > 0.0 else self.back_reach)
                 * self._falloff(across, self.side_plateau, self.side_reach))
        ripple = sum(size * math.sin(along * first + across * second + phase) for first, second, phase, size in self.bumps)
        return share * (self.height + ripple)

    def surface_height(self, along, across):
        return self.land.surface_height(*self.world_spot(along, across)) + self._rise(along, across)

    def _track_strength(self, along, across):
        if not -1.0 < along < self.front_reach:
            return 0.0
        return max(math.exp(-((across - offset) / 0.45) ** 2) for offset in self.track_offsets)

    def _compile(self):
        steps = self.grid_steps
        positions, normals, colors, indices = [], [], [], []
        probe = 0.1
        for row in range(steps + 1):
            along = -self.back_reach + (self.front_reach + self.back_reach) * row / steps
            for column in range(steps + 1):
                across = self.side_reach * (2.0 * column / steps - 1.0)
                x, z = self.world_spot(along, across)
                rise = self._rise(along, across)
                sink = self.edge_sink * (1.0 - min(1.0, rise / 0.5))
                positions.append((x, self.surface_height(along, across) - sink, z))
                slope_along = (self.surface_height(along + probe, across) - self.surface_height(along - probe, across)) / (2 * probe)
                slope_across = (self.surface_height(along, across + probe) - self.surface_height(along, across - probe)) / (2 * probe)
                ahead = numpy.subtract(self.world_spot(1.0, 0.0), self.center)
                aside = numpy.subtract(self.world_spot(0.0, 1.0), self.center)
                lean = -slope_along * ahead - slope_across * aside
                normal = numpy.array((lean[0], 1.0, lean[1]))
                normals.append(normal / numpy.linalg.norm(normal))
                color = self.snow_color + (self.shaded_color - self.snow_color) * self.random_generator.uniform(0.0, 0.25)
                colors.append(color + (self.track_color - color) * 0.55 * self._track_strength(along, across))
        for row in range(steps):
            for column in range(steps):
                corner = row * (steps + 1) + column
                indices += [corner, corner + steps + 1, corner + 1, corner + 1, corner + steps + 1, corner + steps + 2]
        return compile_mesh(*(numpy.array(values, dtype=numpy.float32) for values in (positions, normals, colors)),
                            numpy.array(indices, dtype=numpy.uint32))

    def draw(self):
        draw_mesh(self.display_list)
