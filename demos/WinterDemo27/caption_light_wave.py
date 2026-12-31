import math

import numpy
from OpenGL.GL import *

from demos.WinterDemo27.sparkles import view_axes


class CaptionLightWave:
    def __init__(self, ice_caption, glide, leg_index):
        self.glide = glide
        self.leg_index = leg_index
        self.color = (1.0, 0.93, 0.55)
        self.brightest = 0.95
        self.half_width = 0.09
        self.faintest = 0.01
        self.piece_length = 0.08
        self.vertices = numpy.concatenate([self._lit_faces(placed) for placed in ice_caption.placed_letters])

    def _bar_faces(self, bar):
        for start_index, end_index in bar.segment_indices():
            start_ring, end_ring = bar.rings[start_index], bar.rings[end_index]
            pieces = max(1, math.ceil(bar.segment_length(start_index, end_index) / self.piece_length))
            shares = numpy.linspace(0.0, 1.0, pieces + 1)[:, None]
            edges = [numpy.array(start_ring.at(*corner)) * (1.0 - shares) + numpy.array(end_ring.at(*corner)) * shares
                     for corner in bar.profile]
            for lower, upper in zip(edges, edges[1:]):
                yield numpy.stack((lower[:-1], upper[:-1], upper[1:], lower[1:]), axis=1).reshape(-1, 3)
        if not bar.closed:
            for ring in (bar.rings[0], bar.rings[-1]):
                outline = numpy.array([ring.at(*corner) for corner in bar.profile])
                yield outline[[0, 1, 4, 5]]
                yield outline[[1, 2, 3, 4]]

    def _lit_faces(self, placed):
        local = numpy.concatenate([face for bar in placed.letter.shell_bars for face in self._bar_faces(bar)])
        tilt_x, tilt_z = math.atan(placed.slope_x), -math.atan(placed.slope_z)
        about_x = numpy.array(((1.0, 0.0, 0.0), (0.0, math.cos(tilt_z), -math.sin(tilt_z)),
                               (0.0, math.sin(tilt_z), math.cos(tilt_z))))
        about_z = numpy.array(((math.cos(tilt_x), -math.sin(tilt_x), 0.0), (math.sin(tilt_x), math.cos(tilt_x), 0.0),
                               (0.0, 0.0, 1.0)))
        return local @ (about_z @ about_x).T + (placed.center_x, placed.base_height, placed.center_z)

    def _screen_x(self, points, eye, target):
        right, _, forward = view_axes(eye, target)
        away = numpy.asarray(points, dtype=float) - numpy.asarray(eye)
        return away @ right / (away @ forward)

    def opacities(self, eye, target):
        ride = self.glide.ride
        santa = self._screen_x(((ride.x, ride.y, ride.z),), eye, target)[0]
        from_santa = (self._screen_x(self.vertices, eye, target) - santa) / self.half_width
        return self.brightest * numpy.exp(-from_santa ** 2)

    def lit_quads(self, eye, target):
        opacities = self.opacities(eye, target).reshape(-1, 4)
        lit = opacities.max(axis=1) > self.faintest
        shades = numpy.empty((numpy.count_nonzero(lit) * 4, 4), dtype=numpy.float32)
        shades[:, :3] = self.color
        shades[:, 3] = opacities[lit].reshape(-1)
        return self.vertices.reshape(-1, 4, 3)[lit].reshape(-1, 3).astype(numpy.float32), shades

    def draw(self, eye, target):
        if self.glide.leg_index != self.leg_index:
            return
        vertices, shades = self.lit_quads(eye, target)
        if len(vertices) == 0:
            return
        glPushAttrib(GL_ENABLE_BIT | GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT | GL_CURRENT_BIT | GL_POLYGON_BIT)
        for feature in (GL_LIGHTING, GL_TEXTURE_2D, GL_CULL_FACE):
            glDisable(feature)
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
        glDepthMask(GL_FALSE)
        glDepthFunc(GL_LEQUAL)
        glEnable(GL_POLYGON_OFFSET_FILL)
        glPolygonOffset(-2.0, -2.0)
        glEnableClientState(GL_VERTEX_ARRAY)
        glEnableClientState(GL_COLOR_ARRAY)
        glVertexPointer(3, GL_FLOAT, 0, vertices)
        glColorPointer(4, GL_FLOAT, 0, shades)
        glDrawArrays(GL_QUADS, 0, len(vertices))
        glDisableClientState(GL_COLOR_ARRAY)
        glDisableClientState(GL_VERTEX_ARRAY)
        glPopAttrib()
