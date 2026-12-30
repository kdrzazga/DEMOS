import math
import random

from lib.misc.sweets.candy import Candy
from lib.misc.sweets.choco_bar import ChocoBar
from lib.misc.sweets.lollipop import Lollipop
from lib.winter_demo.vector_math import ease


class Obstacle:
    def __init__(self, x, z, radius, top):
        self.x = x
        self.z = z
        self.radius = radius
        self.top = top

    def touches(self, point):
        return point[1] < self.top and math.hypot(point[0] - self.x, point[2] - self.z) < self.radius


class FlyingSweet:
    def __init__(self, sweet, start, landing, apex, delay, flight_time, resting_yaw, tumble):
        self.sweet = sweet
        self.start = start
        self.landing = landing
        self.apex = apex
        self.delay = delay
        self.flight_time = flight_time
        self.resting_yaw = resting_yaw
        self.tumble = tumble
        self.full_size = sweet.size
        self.starting_scale = 0.35
        self.growth_share = 0.3
        self.visible = False

    def position(self, progress):
        x, y, z = (start + (end - start) * progress for start, end in zip(self.start, self.landing))
        return x, y + 4.0 * self.apex * progress * (1.0 - progress), z

    def update(self, since_burst):
        flying_for = since_burst - self.delay
        self.visible = flying_for >= 0.0
        if not self.visible:
            return
        progress = min(1.0, flying_for / self.flight_time)
        sweet = self.sweet
        sweet.x, sweet.y, sweet.z = self.position(progress)
        sweet.size = self.full_size * (self.starting_scale
                                       + (1.0 - self.starting_scale) * ease(progress / self.growth_share))
        unsettled = 1.0 - progress
        yaw_spin, pitch_spin, roll_spin = self.tumble
        sweet.yaw = self.resting_yaw + yaw_spin * unsettled
        sweet.pitch = sweet.resting_pitch() + pitch_spin * unsettled
        sweet.roll = roll_spin * unsettled

    def draw(self):
        if self.visible:
            self.sweet.draw()


class SweetBurst:
    def __init__(self, count, ground_height, seed=0):
        self.ground_height = ground_height
        self.random_generator = random.Random(seed)
        self.colors = ((0.84, 0.10, 0.16), (0.12, 0.58, 0.28), (0.14, 0.36, 0.82), (0.98, 0.76, 0.16),
                       (0.66, 0.24, 0.74), (0.96, 0.48, 0.12), (0.95, 0.42, 0.66), (0.10, 0.66, 0.70),
                       (0.97, 0.95, 0.90), (0.45, 0.26, 0.14))
        self.size_ranges = {Candy: (0.20, 0.27), ChocoBar: (0.24, 0.32), Lollipop: (0.28, 0.36)}
        self.two_color_every = 3
        self.release_time = 1.7
        self.forward_share = 0.68
        self.forward_spread = 34.0
        self.landing_distances = (1.1, 4.6)
        self.apex_range = (1.1, 2.3)
        self.flight_time_range = (1.2, 1.9)
        self.landing_gap = 0.30
        self.fine_model_distance = 2.4
        self.snow_sink = 0.004
        self.path_checks = 24
        self.placement_attempts = 600
        self.sweets = self._create_sweets(count)
        self.flying = []

    def _create_sweets(self, count):
        sweets = []
        kinds = (Candy, ChocoBar, Lollipop)
        color_count = len(self.colors)
        for index in range(count):
            kind = kinds[index % len(kinds)]
            variant = index // len(kinds)
            dominating = (variant + index % len(kinds) * 3) % color_count
            first_support = (dominating + 3 + variant // color_count + variant % 3) % color_count
            second_support = (first_support + 2 + variant % 4) % color_count
            if second_support == dominating:
                second_support = (second_support + 1) % color_count
            third_color = None if variant % self.two_color_every == 2 else self.colors[second_support]
            sweets.append(kind(self.random_generator.uniform(*self.size_ranges[kind]), self.colors[dominating],
                               self.colors[first_support], third_color))
        return sweets

    def prepare(self):
        for sweet in self.sweets:
            sweet.prepare()

    def _random_flight(self, sweet, start, forward_angle, delay):
        generator = self.random_generator
        if generator.random() < self.forward_share:
            angle = forward_angle + generator.gauss(0.0, self.forward_spread)
        else:
            angle = generator.uniform(0.0, 360.0)
        distance = generator.uniform(*self.landing_distances)
        x = start[0] + math.sin(math.radians(angle)) * distance
        z = start[2] + math.cos(math.radians(angle)) * distance
        landing = (x, self.ground_height(x, z) + sweet.resting_lift() - self.snow_sink, z)
        tumble = tuple(generator.choice((-1.0, 1.0)) * generator.uniform(300.0, 760.0) for _ in range(3))
        return FlyingSweet(sweet, start, landing, generator.uniform(*self.apex_range), delay,
                           generator.uniform(*self.flight_time_range), generator.uniform(0.0, 360.0), tumble)

    def _is_clear(self, flight, obstacles, eye, eye_clearance):
        if any(math.dist(flight.landing, other.landing) < self.landing_gap for other in self.flying):
            return False
        points = [flight.position(step / self.path_checks) for step in range(1, self.path_checks + 1)]
        return not any(math.dist(point, eye) < eye_clearance or any(obstacle.touches(point) for obstacle in obstacles)
                       for point in points)

    def _nearest_to(self, eye, flight):
        return min(math.dist(flight.position(step / self.path_checks), eye) for step in range(self.path_checks + 1))

    def launch(self, start, forward_angle, obstacles, eye, eye_clearance):
        for index, sweet in enumerate(self.sweets):
            delay = self.release_time * index / len(self.sweets)
            for _ in range(self.placement_attempts):
                flight = self._random_flight(sweet, start, forward_angle, delay)
                if self._is_clear(flight, obstacles, eye, eye_clearance):
                    break
            sweet.lightweight = self._nearest_to(eye, flight) > self.fine_model_distance
            self.flying.append(flight)

    def update(self, since_burst):
        for flight in self.flying:
            flight.update(since_burst)

    def draw(self):
        for flight in self.flying:
            flight.draw()
