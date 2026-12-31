import math

import numpy
from OpenGL.GL import *

from lib.modelling.mesh_list import compile_mesh


def smooth_step(values):
    values = numpy.clip(values, 0.0, 1.0)
    return values * values * (3.0 - 2.0 * values)


class JumpHill:
    def __init__(self, course, distance, lane):
        self.distance = distance
        self.lane = lane
        self.height = 1.3
        self.climb_length = 7.0
        self.drop_length = 2.4
        self.steepening = 1.7
        self.half_width = 1.0
        self.side_slope = 1.3
        self.x, self.z = course.spot(distance, lane)
        self.heading = course.heading(distance)

    def reach(self):
        return self.climb_length + self.half_width + self.side_slope

    def heights(self, x, z):
        offset_x, offset_z = x - self.x, z - self.z
        sine, cosine = math.sin(self.heading), math.cos(self.heading)
        along = offset_x * sine + offset_z * cosine
        across = numpy.abs(offset_x * cosine - offset_z * sine)
        climbed = numpy.clip(along / self.climb_length + 1.0, 0.0, 1.0) ** self.steepening
        fallen = 1.0 - smooth_step(along / self.drop_length)
        return self.height * climbed * fallen * (1.0 - smooth_step((across - self.half_width) / self.side_slope))


class SnowHills:
    def __init__(self, jump_hills, seed=0):
        self.jump_hills = jump_hills
        self.waves = ((1.15, 0.115, 0.060, 0.4), (0.85, -0.070, 0.135, 1.9), (0.40, 0.190, -0.165, 0.7),
                      (0.12, 0.42, 0.37, 2.6))
        self.mountain_start = 88.0
        self.mountain_width = 130.0
        self.mountain_height = 34.0
        self.mountain_peaks = ((3, 0.30, 0.6), (7, 0.22, 2.0), (12, 0.12, 4.1))
        self.near_extent = 78.0
        self.near_step = 0.7
        self.hill_step = 0.14
        self.hill_margin = 0.6
        self.buried_rim = 0.05
        self.far_extent = 290.0
        self.far_growth = 1.16
        self.snow_color = (0.60, 0.665, 0.685)
        self.hollow_color = (0.50, 0.63, 0.73)
        self.sparkle = 0.018
        self.slope_step = 0.05
        self.random_generator = numpy.random.default_rng(seed)
        self.display_lists = self._compile()

    def _natural_heights(self, x, z):
        height = sum(size * numpy.sin(along_x * x + along_z * z + phase) for size, along_x, along_z, phase in self.waves)
        reach, around = numpy.hypot(x, z), numpy.arctan2(x, z)
        peaks = 0.75 + sum(size * numpy.sin(count * around + phase) for count, size, phase in self.mountain_peaks)
        return height + self.mountain_height * peaks * smooth_step((reach - self.mountain_start) / self.mountain_width)

    def heights(self, x, z):
        x, z = numpy.asarray(x, dtype=float), numpy.asarray(z, dtype=float)
        height = self._natural_heights(x, z)
        for hill in self.jump_hills:
            height = height + hill.heights(x, z)
        return height

    def land_height(self, x, z):
        if math.hypot(x, z) > self.mountain_start:
            return float(self._natural_heights(x, z))
        return sum(size * math.sin(along_x * x + along_z * z + phase) for size, along_x, along_z, phase in self.waves)

    def surface_height(self, x, z):
        height = self.land_height(x, z)
        for hill in self.jump_hills:
            if math.hypot(x - hill.x, z - hill.z) < hill.reach():
                height += float(hill.heights(x, z))
        return height

    def _axis(self):
        near = numpy.arange(0.0, self.near_extent + self.near_step, self.near_step)
        far, step = [near[-1]], self.near_step
        while far[-1] < self.far_extent:
            step *= self.far_growth
            far.append(far[-1] + min(step, 9.0))
        half = numpy.concatenate((near, far[1:]))
        return numpy.concatenate((-half[:0:-1], half))

    def land_mesh(self):
        axis = self._axis()
        x, z = numpy.meshgrid(axis, axis)
        return self._mesh(x, z, self._natural_heights)

    def hill_mesh(self, hill):
        along = numpy.arange(-hill.climb_length - self.hill_margin, hill.drop_length + self.hill_margin, self.hill_step)
        side = hill.half_width + hill.side_slope + self.hill_margin
        along, across = numpy.meshgrid(along, numpy.arange(-side, side, self.hill_step), indexing="ij")
        x = hill.x + math.sin(hill.heading) * along + math.cos(hill.heading) * across
        z = hill.z + math.cos(hill.heading) * along - math.sin(hill.heading) * across
        return self._mesh(x, z, lambda x, z: self._hill_surface(hill, x, z))

    def _hill_surface(self, hill, x, z):
        raised = hill.heights(x, z)
        return self._natural_heights(x, z) + raised - self.buried_rim * (1.0 - smooth_step(raised / self.buried_rim))

    def _mesh(self, x, z, surface):
        y = surface(x, z)
        step = self.slope_step
        slope_x = (surface(x + step, z) - surface(x - step, z)) / (2.0 * step)
        slope_z = (surface(x, z + step) - surface(x, z - step)) / (2.0 * step)
        normals = numpy.stack((-slope_x, numpy.ones_like(y), -slope_z), axis=-1)
        normals /= numpy.linalg.norm(normals, axis=-1, keepdims=True)
        highness = smooth_step((y + 2.2) / 4.4)[..., None]
        colors = numpy.array(self.hollow_color) * (1.0 - highness) + numpy.array(self.snow_color) * highness
        colors = colors + self.random_generator.uniform(-self.sparkle, self.sparkle, y.shape)[..., None]
        corners = numpy.arange(y.size).reshape(y.shape)
        first, second = corners[:-1, :-1].ravel(), corners[:-1, 1:].ravel()
        third, fourth = corners[1:, 1:].ravel(), corners[1:, :-1].ravel()
        indices = numpy.stack((first, fourth, third, first, third, second), axis=1).ravel()
        positions = numpy.stack((x, y, z), axis=-1)
        return (positions.reshape(-1, 3).astype(numpy.float32), normals.reshape(-1, 3).astype(numpy.float32),
                colors.reshape(-1, 3).astype(numpy.float32), indices.astype(numpy.uint32))

    def _compile(self):
        return [compile_mesh(*mesh) for mesh in (self.land_mesh(), *map(self.hill_mesh, self.jump_hills))]

    def draw(self):
        for display_list in self.display_lists:
            glCallList(display_list)
