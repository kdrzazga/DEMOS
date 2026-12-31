import math

import numpy

from demos.WinterDemo27.sparkles import SparkleStars, view_axes


class SleighDust:
    def __init__(self, glide, leg_index, field_of_view, seed=0):
        self.glide = glide
        self.leg_index = leg_index
        self.random_generator = numpy.random.default_rng(seed)
        self.stars = SparkleStars()
        self.stars.hidden_by_scenery = False
        self.view_height_per_distance = 2.0 * math.tan(math.radians(field_of_view) * 0.5)
        self.fade_per_step = 0.10
        self.screen_share_per_step = 0.05
        self.sparkles_per_second = 420.0
        self.size_range = (0.25, 0.85)
        self.behind_sleigh = 1.1
        self.above_sleigh = 0.35
        self.spread = (0.6, 0.6, 0.6)
        self.drift = 0.45
        self.fall_speed_range = (4.2, 6.5)
        self.carried_speed = 1.6
        self.twinkle_speed_range = (6.0, 14.0)
        self.faintest_twinkle = 0.2
        self.palette = numpy.array(((1.0, 0.98, 0.88), (1.0, 0.84, 0.28), (1.0, 0.68, 0.12), (1.0, 0.92, 0.55)))
        self.unspent = 0.0
        self.previous_spot = None
        self.positions = numpy.empty((0, 3))
        self.velocities = numpy.empty((0, 3))
        self.ages = numpy.empty(0)
        self.heights_fallen = numpy.empty(0)
        self.screen_heights = numpy.empty(0)
        self.sizes = numpy.empty(0)
        self.twinkle_speeds = numpy.empty(0)
        self.twinkle_phases = numpy.empty(0)
        self.colors = numpy.empty((0, 3))

    def _heading(self):
        facing = math.radians(self.glide.ride.facing)
        return numpy.array((math.sin(facing), 0.0, math.cos(facing)))

    def _screen_height_at(self, spot, eye, target):
        _, up, forward = view_axes(eye, target)
        distance = max(1.0, (spot - numpy.asarray(eye)) @ forward)
        return self.view_height_per_distance * distance / up[1]

    def _spill(self, eye, target, dt):
        ride = self.glide.ride
        spot = numpy.array((ride.x, ride.y + self.above_sleigh * ride.size, ride.z))
        spot -= self._heading() * self.behind_sleigh * ride.size
        previous = spot if self.previous_spot is None else self.previous_spot
        self.previous_spot = spot
        self.unspent += self.sparkles_per_second * dt
        count = int(self.unspent)
        self.unspent -= count
        chance = self.random_generator
        along = chance.random((count, 1))
        velocities = chance.normal(0.0, self.drift, (count, 3)) + self._heading() * self.carried_speed
        velocities[:, 1] -= chance.uniform(*self.fall_speed_range, count)
        added = dict(positions=previous + (spot - previous) * along + chance.normal(0.0, 1.0, (count, 3)) * self.spread,
                     velocities=velocities, ages=(1.0 - along[:, 0]) * dt,
                     heights_fallen=numpy.zeros(count),
                     screen_heights=numpy.full(count, self._screen_height_at(spot, eye, target)),
                     sizes=chance.uniform(*self.size_range, count),
                     twinkle_speeds=chance.uniform(*self.twinkle_speed_range, count),
                     twinkle_phases=chance.uniform(0.0, math.tau, count),
                     colors=self.palette[chance.integers(0, len(self.palette), count)])
        for name, values in added.items():
            setattr(self, name, numpy.concatenate((getattr(self, name), values)))

    def _forget_faded(self):
        glowing = self.remaining_glow() > 0.0
        for name in ("positions", "velocities", "heights_fallen", "screen_heights", "sizes", "twinkle_speeds",
                     "twinkle_phases", "colors", "ages"):
            setattr(self, name, getattr(self, name)[glowing])

    def update(self, eye, target, dt):
        self.ages = self.ages + dt
        self.positions = self.positions + self.velocities * dt
        self.heights_fallen = self.heights_fallen - self.velocities[:, 1] * dt
        if self.glide.leg_index == self.leg_index:
            self._spill(eye, target, dt)
        else:
            self.previous_spot = None
        self._forget_faded()

    def remaining_glow(self):
        screen_share_fallen = self.heights_fallen / self.screen_heights
        return 1.0 - self.fade_per_step * screen_share_fallen / self.screen_share_per_step

    def opacities(self):
        twinkle = 0.5 + 0.5 * numpy.sin(self.ages * self.twinkle_speeds + self.twinkle_phases)
        return numpy.clip(self.remaining_glow(), 0.0, 1.0) * (self.faintest_twinkle + (1.0 - self.faintest_twinkle) * twinkle ** 2)

    def draw(self, eye, target):
        self.stars.draw(self.positions, self.sizes, self.colors, self.opacities(), eye, target)
