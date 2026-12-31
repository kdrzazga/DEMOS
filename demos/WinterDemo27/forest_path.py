import math
import random

from OpenGL.GL import *

from lib.winter_demo.vector_math import clamp01, ease
from lib.display_list import new_display_list


class ForestPath:
    def __init__(self, meadow_end, destination, land, seed=0):
        self.meadow_end = meadow_end
        self.land = land
        self.length = 44.0
        self.bend_reach = 1.6
        self.straight_part = 16.0
        self.half_width = 1.7
        self.fade_length = 4.0
        self.step = 0.4
        self.lift = 0.05
        self.trodden_color = (0.49, 0.48, 0.46)
        self.bank_color = land.snow_white
        self.profile = ((-1.0, 0.0, 0.0), (-0.78, 0.16, 0.9), (-0.55, 0.07, 1.0), (-0.28, 0.0, 1.0), (0.0, 0.03, 1.0),
                        (0.28, 0.0, 1.0), (0.55, 0.07, 1.0), (0.78, 0.16, 0.9), (1.0, 0.0, 0.0))
        self.random_generator = random.Random(seed)
        span = math.dist(meadow_end, destination)
        self.direction = ((destination[0] - meadow_end[0]) / span, (destination[1] - meadow_end[1]) / span)
        self.side = (-self.direction[1], self.direction[0])
        self.display_list = self._compile()

    def spot(self, before_end):
        winding = ease((before_end - self.straight_part) / 8.0)
        aside = self.bend_reach * winding * math.sin((before_end - self.straight_part) * 0.24)
        return tuple(end - along * before_end + across * aside
                     for end, along, across in zip(self.meadow_end, self.direction, self.side))

    def height_across(self, aside):
        offset = aside / self.half_width
        for (start, low, _), (end, high, _) in zip(self.profile, self.profile[1:]):
            if start <= offset <= end:
                return self.lift + low + (high - low) * (offset - start) / (end - start)
        return 0.0

    def distance_to(self, x, z):
        steps = int(self.length)
        return min(math.dist((x, z), self.spot(index)) for index in range(steps + 1))

    def _row(self, before_end):
        x, z = self.spot(before_end)
        next_x, next_z = self.spot(before_end - 0.1)
        reach = math.dist((x, z), (next_x, next_z))
        across_x, across_z = -(next_z - z) / reach, (next_x - x) / reach
        visibility = ease(before_end / self.fade_length) * ease((self.length - before_end) / self.fade_length)
        points = []
        for offset, height, opacity in self.profile:
            jitter = self.random_generator.uniform(-0.05, 0.05)
            aside = (offset + jitter * (abs(offset) > 0.5)) * self.half_width
            point_x, point_z = x + across_x * aside, z + across_z * aside
            bump = height * self.random_generator.uniform(0.75, 1.25)
            points.append((point_x, self.land.surface_height(point_x, point_z) + self.lift + bump * visibility, point_z,
                           self._color(offset), opacity * visibility))
        return points

    def _color(self, offset):
        bank_share = clamp01((abs(offset) - 0.45) / 0.3)
        shade = self.random_generator.uniform(0.92, 1.06)
        return tuple((trodden + (bank - trodden) * bank_share) * shade
                     for trodden, bank in zip(self.trodden_color, self.bank_color))

    def _normal(self, rows, row, column):
        ahead, behind = rows[min(row + 1, len(rows) - 1)][column], rows[max(row - 1, 0)][column]
        points = rows[row]
        right, left = points[min(column + 1, len(points) - 1)], points[max(column - 1, 0)]
        along = [ahead[axis] - behind[axis] for axis in range(3)]
        across = [right[axis] - left[axis] for axis in range(3)]
        normal = (along[1] * across[2] - along[2] * across[1], along[2] * across[0] - along[0] * across[2],
                  along[0] * across[1] - along[1] * across[0])
        length = math.copysign(math.hypot(*normal), normal[1])
        return tuple(part / length for part in normal)

    def _compile(self):
        rows = [self._row(index * self.step) for index in range(int(self.length / self.step) + 1)]
        normals = [[self._normal(rows, row, column) for column in range(len(self.profile))] for row in range(len(rows))]
        with new_display_list() as display_list:
            glPushAttrib(GL_ENABLE_BIT | GL_DEPTH_BUFFER_BIT | GL_COLOR_BUFFER_BIT | GL_CURRENT_BIT)
            glDisable(GL_CULL_FACE)
            glEnable(GL_BLEND)
            glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
            glDepthMask(GL_FALSE)
            for row in range(len(rows) - 1):
                glBegin(GL_QUAD_STRIP)
                for column in range(len(self.profile)):
                    for index in (row, row + 1):
                        x, y, z, color, opacity = rows[index][column]
                        glColor4f(*color, opacity)
                        glNormal3f(*normals[index][column])
                        glVertex3f(x, y, z)
                glEnd()
            glPopAttrib()
        return display_list

    def draw(self):
        glCallList(self.display_list)
