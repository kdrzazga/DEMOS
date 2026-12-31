import math

from lib.winter_demo.snowman_array import SnowmanArray
from lib.winter_demo.vector_math import ease


class SnowmanFans:
    def __init__(self, course, hills, rides, first_distance, last_distance, count=30):
        self.course = course
        self.rides = rides
        self.side = 1.0
        self.lane = 7.0
        self.lane_scatter = 0.35
        self.watching_distance = 16.0
        self.widest_turn = 65.0
        self.cheering_distance = 10.0
        self.hop_height = 0.24
        self.hop_speed = 8.5
        self.wiggle = 9.0
        self.elapsed = 0.0
        self.distances, spots = [], []
        for index in range(count):
            distance = first_distance + (last_distance - first_distance) * index / (count - 1)
            lane = self.side * (self.lane + self.lane_scatter * math.sin(index * 2.4))
            x, z = course.spot(distance, lane)
            spots.append((x, z, math.degrees(course.heading(distance)) - self.side * 90.0))
            self.distances.append(distance)
        self.snowmen = SnowmanArray().create(spots, hills.surface_height)
        self.resting = [(snowman.ground_height, snowman.facing) for snowman in self.snowmen]

    def _nearest_ride(self, snowman):
        return min(self.rides, key=lambda ride: math.hypot(ride.x - snowman.x, ride.z - snowman.z))

    def update(self, dt):
        self.elapsed += dt
        for index, (snowman, (ground, facing)) in enumerate(zip(self.snowmen, self.resting)):
            ride = self._nearest_ride(snowman)
            gap = math.hypot(ride.x - snowman.x, ride.z - snowman.z) - self.lane / 2.0
            turn = math.degrees(math.atan2(ride.x - snowman.x, ride.z - snowman.z)) - facing
            turn = max(-self.widest_turn, min(self.widest_turn, (turn + 180.0) % 360.0 - 180.0))
            cheering = ease(1.0 - gap / self.cheering_distance)
            rhythm = self.elapsed * self.hop_speed + index * 1.9
            snowman.facing = (facing + turn * ease((1.0 - gap / self.watching_distance) * 2.0)
                              + self.wiggle * cheering * math.sin(rhythm * 0.5))
            snowman.ground_height = ground + self.hop_height * cheering * abs(math.sin(rhythm))

    def warm_up(self):
        for snowman in self.snowmen:
            snowman.draw()

    def draw(self, view_cone):
        for snowman in self.snowmen:
            height = snowman.height()
            if view_cone.touches((snowman.x, snowman.ground_height + height / 2.0, snowman.z), height):
                snowman.draw()
