import math
from collections import deque

import numpy
from OpenGL.GL import *


class SnowTracks:
    def __init__(self, ride, hills):
        self.ride = ride
        self.hills = hills
        self.half_width = 0.13
        self.spacing = 0.35
        self.longest = 230
        self.lift = 0.025
        self.color = (0.50, 0.66, 0.80)
        self.opacity = 0.60
        self.fading_share = 0.4
        self.marks = deque(maxlen=self.longest)
        self.last_mark = None

    def update(self):
        if self.last_mark is not None and self.ride.distance - self.last_mark < self.spacing:
            return
        self.last_mark = self.ride.distance
        across_x, across_z = math.cos(self.ride.heading), -math.sin(self.ride.heading)
        edges = []
        for side in (-1.0, 1.0):
            x, z = self.ride.track_contact(side)
            edges += [(x + across_x * reach, z + across_z * reach) for reach in (-self.half_width, self.half_width)]
        edges = numpy.array(edges)
        heights = self.hills.heights(edges[:, 0], edges[:, 1]) + self.lift
        self.marks.append((numpy.column_stack((edges[:, 0], heights, edges[:, 1])), not self.ride.airborne))

    def _fades(self, count):
        ages = numpy.arange(count, 0, -1) / self.longest
        return numpy.clip((1.0 - ages) / self.fading_share, 0.0, 1.0) * self.opacity

    def geometry(self):
        points = numpy.array([mark for mark, _ in self.marks], dtype=numpy.float32)
        pressed = numpy.array([touching for _, touching in self.marks])
        fades = self._fades(len(points))
        shades = numpy.empty((len(points), 4, 4), dtype=numpy.float32)
        shades[:, :, :3] = self.color
        shades[:, :, 3] = fades[:, None]
        joined = numpy.flatnonzero(pressed[:-1] & pressed[1:])
        corners = numpy.array([(edge, edge + 1, edge + 5, edge + 4) for edge in (0, 2)])
        indices = (joined[:, None, None] * 4 + corners).ravel()
        return points.reshape(-1, 3), shades.reshape(-1, 4), indices.astype(numpy.uint32)

    def _use_arrays(self, points, shades):
        glEnableClientState(GL_VERTEX_ARRAY)
        glEnableClientState(GL_COLOR_ARRAY)
        glVertexPointer(3, GL_FLOAT, 0, points)
        glColorPointer(4, GL_FLOAT, 0, shades)

    def _release_arrays(self):
        glDisableClientState(GL_COLOR_ARRAY)
        glDisableClientState(GL_VERTEX_ARRAY)

    def _draw_marks(self):
        if len(self.marks) < 2:
            return
        points, shades, indices = self.geometry()
        if len(indices) == 0:
            return
        self._use_arrays(points, shades)
        glDrawElements(GL_QUADS, len(indices), GL_UNSIGNED_INT, indices)
        self._release_arrays()

    def draw(self):
        glPushAttrib(GL_ENABLE_BIT | GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT | GL_CURRENT_BIT | GL_POLYGON_BIT)
        for feature in (GL_LIGHTING, GL_TEXTURE_2D, GL_CULL_FACE):
            glDisable(feature)
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
        glDepthMask(GL_FALSE)
        glEnable(GL_POLYGON_OFFSET_FILL)
        glPolygonOffset(-4.0, -4.0)
        self._draw_marks()
        glPopAttrib()
