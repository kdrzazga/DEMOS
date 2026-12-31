import math

import numpy
from OpenGL.GL import *

from lib.winter_demo.sparkles import view_axes


class TravellingSnow:
    def __init__(self, flake_count=750, seed=0):
        self.space = numpy.array((36.0, 16.0, 36.0))
        self.wind = (0.7, 0.0, 0.35)
        self.color = (0.98, 0.99, 1.0)
        self.opacity = 0.95
        self.line_width = 1.6
        self.edge_fade = numpy.array((5.0, 1.5, 5.0))
        self.closest = 0.8
        self.near_fade = 1.6
        chance = numpy.random.default_rng(seed)
        self.positions = chance.uniform(0.0, 1.0, (flake_count, 3)) * self.space
        self.sizes = chance.uniform(0.07, 0.17, flake_count)
        self.fall_speeds = chance.uniform(1.6, 3.4, flake_count)
        self.sway_reach = chance.uniform(0.2, 0.8, flake_count)
        self.sway_speeds = chance.uniform(0.5, 1.5, flake_count)
        self.sway_phases = chance.uniform(0.0, math.tau, flake_count)
        self.spins = chance.uniform(0.0, math.tau, flake_count)
        self.spin_speeds = chance.uniform(-1.6, 1.6, flake_count)
        self.fallen = numpy.zeros(flake_count, dtype=bool)
        self.time = 0.0
        self.falling = False
        self.shape = self._flake_shape()

    def _flake_shape(self):
        points = []
        for arm in range(6):
            angle = math.tau * arm / 6.0
            points += [(0.0, 0.0), (math.cos(angle), math.sin(angle))]
            base = (math.cos(angle) * 0.6, math.sin(angle) * 0.6)
            for branch_angle in (angle - math.pi / 3.0, angle + math.pi / 3.0):
                points += [base, (base[0] + math.cos(branch_angle) * 0.25, base[1] + math.sin(branch_angle) * 0.25)]
        return numpy.array(points)

    def start(self):
        self.falling = True

    def update(self, dt, eye):
        if not self.falling:
            return
        self.time += dt
        self.spins += self.spin_speeds * dt
        self.positions += numpy.array(self.wind) * dt
        self.positions[:, 1] -= self.fall_speeds * dt
        below = numpy.floor((self.positions - numpy.array(eye)) / self.space + 0.5)
        self.fallen |= below[:, 1] < 0.0
        self.positions -= below * self.space

    def _opacities(self, offsets):
        to_edge = ((self.space / 2.0 - numpy.abs(offsets)) / self.edge_fade).min(axis=1)
        distance = numpy.linalg.norm(offsets, axis=1)
        return (self.opacity * numpy.clip(to_edge, 0.0, 1.0)
                * numpy.clip((distance - self.closest) / self.near_fade, 0.0, 1.0))

    def geometry(self, eye, target):
        right, up, _ = view_axes(eye, target)
        sway = numpy.sin(self.time * self.sway_speeds + self.sway_phases) * self.sway_reach
        spots = self.positions[self.fallen].copy()
        spots[:, 0] += sway[self.fallen]
        sines = (numpy.sin(self.spins[self.fallen]) * self.sizes[self.fallen])[:, None]
        cosines = (numpy.cos(self.spins[self.fallen]) * self.sizes[self.fallen])[:, None]
        across = cosines * self.shape[:, 0] - sines * self.shape[:, 1]
        upward = sines * self.shape[:, 0] + cosines * self.shape[:, 1]
        vertices = spots[:, None, :] + across[:, :, None] * right + upward[:, :, None] * up
        shades = numpy.empty((len(spots), len(self.shape), 4), dtype=numpy.float32)
        shades[:, :, :3] = self.color
        shades[:, :, 3] = self._opacities(spots - numpy.array(eye))[:, None]
        return vertices.reshape(-1, 3).astype(numpy.float32), shades.reshape(-1, 4)

    def draw(self, eye, target):
        if not self.fallen.any():
            return
        vertices, shades = self.geometry(eye, target)
        glPushAttrib(GL_ENABLE_BIT | GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT | GL_CURRENT_BIT | GL_LINE_BIT)
        for feature in (GL_LIGHTING, GL_TEXTURE_2D):
            glDisable(feature)
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
        glEnable(GL_LINE_SMOOTH)
        glLineWidth(self.line_width)
        glDepthMask(GL_FALSE)
        glEnableClientState(GL_VERTEX_ARRAY)
        glEnableClientState(GL_COLOR_ARRAY)
        glVertexPointer(3, GL_FLOAT, 0, vertices)
        glColorPointer(4, GL_FLOAT, 0, shades)
        glDrawArrays(GL_LINES, 0, len(vertices))
        glDisableClientState(GL_COLOR_ARRAY)
        glDisableClientState(GL_VERTEX_ARRAY)
        glPopAttrib()
