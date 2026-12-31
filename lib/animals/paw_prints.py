import math

import numpy
from OpenGL.GL import *


class PawPrints:
    def __init__(self, ground_height, size=1.0, largest_count=500):
        self.ground_height = ground_height
        self.color = (0.33, 0.35, 0.41)
        self.lift = 0.03
        self.slope_reach = 0.06
        self.largest_count = largest_count
        self.pads = ((0.0, -0.018, 0.026, 0.022, 8), (-0.030, 0.020, 0.010, 0.015, 6), (-0.011, 0.040, 0.010, 0.016, 6),
                     (0.011, 0.040, 0.010, 0.016, 6), (0.030, 0.020, 0.010, 0.015, 6))
        self.outline = self._outline() * size
        self.vertices = numpy.zeros((self.largest_count * len(self.outline), 3), dtype=numpy.float32)
        self.count = 0

    def _outline(self):
        points = []
        for middle_x, middle_z, half_width, half_length, segments in self.pads:
            rim = [(middle_x + math.sin(math.tau * segment / segments) * half_width,
                    middle_z + math.cos(math.tau * segment / segments) * half_length) for segment in range(segments + 1)]
            for start, end in zip(rim, rim[1:]):
                points += [(middle_x, middle_z), start, end]
        return numpy.array(points, dtype=numpy.float32)

    def add(self, x, z, facing):
        if self.count == self.largest_count:
            return
        heading = math.radians(facing)
        across = (math.cos(heading), -math.sin(heading))
        forward = (math.sin(heading), math.cos(heading))
        height = self.ground_height(x, z)
        rise_across, rise_forward = ((self.ground_height(x + along_x * self.slope_reach, z + along_z * self.slope_reach)
                                      - height) / self.slope_reach for along_x, along_z in (across, forward))
        first = self.count * len(self.outline)
        aside, ahead = self.outline[:, 0], self.outline[:, 1]
        self.vertices[first:first + len(self.outline)] = numpy.column_stack((
            x + across[0] * aside + forward[0] * ahead,
            height + self.lift + rise_across * aside + rise_forward * ahead,
            z + across[1] * aside + forward[1] * ahead))
        self.count += 1

    def draw(self):
        if self.count == 0:
            return
        glPushAttrib(GL_ENABLE_BIT | GL_POLYGON_BIT | GL_CURRENT_BIT)
        glDisable(GL_CULL_FACE)
        glEnable(GL_POLYGON_OFFSET_FILL)
        glPolygonOffset(-1.0, -2.0)
        glColor3f(*self.color)
        glNormal3f(0.0, 1.0, 0.0)
        glEnableClientState(GL_VERTEX_ARRAY)
        glVertexPointer(3, GL_FLOAT, 0, self.vertices)
        glDrawArrays(GL_TRIANGLES, 0, self.count * len(self.outline))
        glDisableClientState(GL_VERTEX_ARRAY)
        glPopAttrib()
