import math

import numpy
from OpenGL.GL import *

from lib.winter_demo.sparkles import view_axes


class SnowSpray:
    def __init__(self, hills, capacity=1400, seed=0):
        self.hills = hills
        self.capacity = capacity
        self.gravity = 5.5
        self.air_drag = 1.3
        self.puffs_per_second = 95.0
        self.puffs_per_landing = 130
        self.softest_landing = 1.0
        self.hardest_landing = 6.0
        self.puff_growth = 1.3
        self.opacity = 0.62
        self.color = (0.95, 0.98, 1.0)
        self.rim_points = 8
        self.random_generator = numpy.random.default_rng(seed)
        self.positions = numpy.zeros((capacity, 3))
        self.velocities = numpy.zeros((capacity, 3))
        self.ages = numpy.full(capacity, numpy.inf)
        self.lifetimes = numpy.ones(capacity)
        self.sizes = numpy.zeros(capacity)
        self.next_slot = 0
        self.owed = {}
        around = numpy.arange(self.rim_points) * math.tau / self.rim_points
        self.outline = numpy.concatenate((numpy.zeros((1, 2)), numpy.stack((numpy.cos(around), numpy.sin(around)), axis=1)))
        rim = numpy.arange(self.rim_points)
        self.fan = numpy.stack((numpy.zeros_like(rim), rim + 1, (rim + 1) % self.rim_points + 1), axis=1).ravel()

    def _throw(self, spots, velocities, lifetimes, sizes):
        slots = (self.next_slot + numpy.arange(len(spots))) % self.capacity
        self.next_slot = (self.next_slot + len(spots)) % self.capacity
        self.positions[slots] = spots
        self.velocities[slots] = velocities
        self.ages[slots] = 0.0
        self.lifetimes[slots] = lifetimes
        self.sizes[slots] = sizes

    def _behind(self, ride, count):
        chance = self.random_generator
        sides = chance.choice((-1.0, 1.0), count)
        spots = numpy.array([(x, 0.0, z) for x, z in (ride.track_contact(side) for side in (-1.0, 1.0))])
        spots = spots[(sides > 0.0).astype(int)] + chance.normal(0.0, 0.07, (count, 3)) * (1.0, 0.0, 1.0)
        spots[:, 1] = ride.y + chance.uniform(0.02, 0.14, count)
        return sides, spots

    def _directed(self, ride, forward, upward, sideways):
        sine, cosine = math.sin(ride.heading), math.cos(ride.heading)
        return numpy.stack((sine * forward + cosine * sideways, upward, cosine * forward - sine * sideways), axis=1)

    def follow(self, ride, dt):
        chance = self.random_generator
        if not ride.airborne:
            owed = self.owed.get(ride, 0.0) + self.puffs_per_second * dt
            count = int(owed)
            self.owed[ride] = owed - count
            if count > 0:
                sides, spots = self._behind(ride, count)
                velocities = self._directed(ride, chance.uniform(0.5, 4.5, count), chance.uniform(0.7, 2.7, count),
                                            sides * chance.uniform(-0.2, 1.1, count))
                self._throw(spots, velocities, chance.uniform(0.45, 1.05, count), chance.uniform(0.05, 0.15, count))
        if ride.landing_strength > self.softest_landing:
            force = min(1.0, ride.landing_strength / self.hardest_landing)
            count = int(self.puffs_per_landing * force)
            sides, spots = self._behind(ride, count)
            spots += self._directed(ride, chance.uniform(0.0, 1.9, count), numpy.zeros(count), numpy.zeros(count))
            velocities = self._directed(ride, chance.uniform(2.0, 8.0, count), chance.uniform(0.8, 3.6, count) * (0.5 + force / 2),
                                        sides * chance.uniform(0.6, 3.6, count))
            self._throw(spots, velocities, chance.uniform(0.6, 1.4, count), chance.uniform(0.08, 0.24, count))

    def update(self, dt):
        self.ages += dt
        flying = self.ages < self.lifetimes
        self.velocities[flying] *= math.exp(-self.air_drag * dt)
        self.velocities[flying, 1] -= self.gravity * dt
        self.positions[flying] += self.velocities[flying] * dt
        ground = self.hills.heights(self.positions[flying, 0], self.positions[flying, 2])
        self.positions[flying, 1] = numpy.maximum(self.positions[flying, 1], ground)

    def geometry(self, eye, target):
        flying = self.ages < self.lifetimes
        life = self.ages[flying] / self.lifetimes[flying]
        right, up, _ = view_axes(eye, target)
        spokes = self.outline[:, :1] * right + self.outline[:, 1:] * up
        sizes = self.sizes[flying] * (1.0 + self.puff_growth * life)
        vertices = self.positions[flying][:, None, :] + sizes[:, None, None] * spokes[None]
        shades = numpy.zeros((len(life), self.rim_points + 1, 4), dtype=numpy.float32)
        shades[:, :, :3] = self.color
        shades[:, 0, 3] = self.opacity * (1.0 - life) ** 1.2
        indices = (numpy.arange(len(life))[:, None] * (self.rim_points + 1) + self.fan).ravel()
        return vertices.reshape(-1, 3).astype(numpy.float32), shades.reshape(-1, 4), indices.astype(numpy.uint32)

    def draw(self, eye, target):
        vertices, shades, indices = self.geometry(eye, target)
        if len(indices) == 0:
            return
        glPushAttrib(GL_ENABLE_BIT | GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT | GL_CURRENT_BIT)
        for feature in (GL_LIGHTING, GL_TEXTURE_2D, GL_CULL_FACE):
            glDisable(feature)
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
        glDepthMask(GL_FALSE)
        glEnableClientState(GL_VERTEX_ARRAY)
        glEnableClientState(GL_COLOR_ARRAY)
        glVertexPointer(3, GL_FLOAT, 0, vertices)
        glColorPointer(4, GL_FLOAT, 0, shades)
        glDrawElements(GL_TRIANGLES, len(indices), GL_UNSIGNED_INT, indices)
        glDisableClientState(GL_COLOR_ARRAY)
        glDisableClientState(GL_VERTEX_ARRAY)
        glPopAttrib()
