import math

from lib.animals.penguin_waddle import PenguinWaddle
from lib.winter_demo.penguin_pair import hatless_penguin_pair
from lib.winter_demo.scooter_ride import group_middle
from lib.winter_demo.vector_math import clamp01, ease


class PenguinVisitor:
    def __init__(self, penguin, hills, rides, start, stop, present_spot, speed, late_by):
        self.penguin = penguin
        self.hills = hills
        self.rides = rides
        self.start = start
        self.stop = stop
        self.speed = speed
        self.late_by = late_by
        self.waddle = PenguinWaddle(penguin)
        self.waddle.steps_per_second *= 1.45
        self.path_length = math.dist(start, stop)
        self.walking_facing = math.degrees(math.atan2(stop[0] - start[0], stop[1] - start[1]))
        facing_present = math.degrees(math.atan2(present_spot[0] - stop[0], present_spot[1] - stop[1]))
        self.turn = (facing_present - self.walking_facing + 180.0) % 360.0 - 180.0
        self.turn_time = 0.8
        self.present_nod = 14.0
        self.noticing_distance = 15.0
        self.widest_head_turn = 60.0
        self.wave_lift = 75.0
        self.wave_swing = 30.0
        self.waves_per_second = 2.2
        self.joy_time = 4.0
        self.time = 0.0

    def _nearest_ride(self):
        return min(self.rides, key=lambda ride: math.hypot(ride.x - self.penguin.x, ride.z - self.penguin.z))

    def _joy(self, noticing, standing_for):
        fresh_joy = ease(standing_for / 0.4) * ease((self.joy_time - standing_for) / 0.6)
        return max(fresh_joy, noticing if standing_for > 0.0 else 0.0)

    def update(self, dt, before_arrival):
        self.time += dt
        before_arrival += self.late_by
        walked = clamp01(1.0 - before_arrival * self.speed / self.path_length)
        standing_for = max(0.0, -before_arrival)
        turned = ease(standing_for / self.turn_time)
        penguin = self.penguin
        penguin.x, penguin.z = (start + (stop - start) * walked for start, stop in zip(self.start, self.stop))
        penguin.y = self.hills.surface_height(penguin.x, penguin.z)
        penguin.facing = self.walking_facing + self.turn * turned
        pose = self.waddle.pose(walked * self.path_length / self.speed, 1.0 - turned)
        ride = self._nearest_ride()
        gap = math.hypot(ride.x - penguin.x, ride.z - penguin.z)
        noticing = ease((1.0 - gap / self.noticing_distance) * 2.0)
        towards_ride = math.degrees(math.atan2(ride.x - penguin.x, ride.z - penguin.z)) - penguin.facing
        towards_ride = (towards_ride + 180.0) % 360.0 - 180.0
        reachable = ease((180.0 - abs(towards_ride)) / 50.0)
        pose.head_turn = max(-self.widest_head_turn, min(self.widest_head_turn, towards_ride)) * noticing * reachable
        pose.head_nod += self.present_nod * turned * (1.0 - noticing)
        joy = self._joy(noticing, standing_for)
        for side, phase in (("left", 0.0), ("right", math.pi)):
            wave = self.wave_lift + self.wave_swing * math.sin(math.tau * self.waves_per_second * self.time + phase)
            pose.flipper_raise[side] += (wave - pose.flipper_raise[side]) * joy
        penguin.pose = pose


class PenguinVisitors:
    def __init__(self, course, hills, rides, present, trees):
        self.course = course
        self.hills = hills
        self.rides = rides
        self.present = present
        self.trees = trees
        self.penguins = hatless_penguin_pair()
        self.speed = 0.8
        self.path_length = 16.0
        self.pair_gap = 0.9
        self.standing_distance = 1.15
        self.standing_spread = 38.0
        self.arrival_gap = 22.0
        self.path_angles = range(-60, 61, 5)
        self.enough_room = 1.2
        self.rider_goal = None
        self.visitors = ()

    def _middle(self):
        return group_middle(self.rides)

    def _gap_to_present(self):
        return (self.course.nearest_distance(*self.present.target) - self._middle()) % self.course.length

    def _room_along(self, spot, direction):
        room = self.enough_room
        for tree in self.trees:
            across_x, across_z = tree.x - spot[0], tree.z - spot[1]
            along = max(0.0, min(self.path_length, across_x * direction[0] + across_z * direction[1]))
            room = min(room, math.hypot(across_x - direction[0] * along, across_z - direction[1] * along)
                       - tree.crown_radius)
        return room

    def _choose_direction(self, spot, outward):
        directions = []
        for angle in self.path_angles:
            turned = outward + math.radians(angle)
            direction = (math.sin(turned), math.cos(turned))
            directions.append((self._room_along(spot, direction), -abs(angle), turned))
        return max(directions)[2]

    def _set_out(self):
        spot = self.present.target
        distance = self._middle() + self._gap_to_present()
        inner = self.course.spot(distance, 0.0)
        outward = math.atan2(spot[0] - inner[0], spot[1] - inner[1])
        chosen = self._choose_direction(spot, outward)
        self.rider_goal = distance + self.course.length - self.arrival_gap
        visitors = []
        for penguin, side, late_by in zip(self.penguins, (-1.0, 1.0), (0.0, 0.5)):
            standing = chosen + side * math.radians(self.standing_spread)
            stop = (spot[0] + math.sin(standing) * self.standing_distance,
                    spot[1] + math.cos(standing) * self.standing_distance)
            start = (spot[0] + math.sin(chosen) * self.path_length + side * math.cos(chosen) * self.pair_gap / 2.0,
                     spot[1] + math.cos(chosen) * self.path_length - side * math.sin(chosen) * self.pair_gap / 2.0)
            visitors.append(PenguinVisitor(penguin, self.hills, self.rides, start, stop, spot, self.speed, late_by))
        self.visitors = tuple(visitors)

    def _before_arrival(self):
        return (self.rider_goal - self._middle()) / self.rides[0].speed

    def walking(self):
        return bool(self.visitors) and self._before_arrival() < self.path_length / self.speed

    def update(self, dt):
        if not self.present.landed:
            return
        if not self.visitors:
            self._set_out()
        if self.walking():
            for visitor in self.visitors:
                visitor.update(dt, self._before_arrival())

    def warm_up(self):
        for penguin in self.penguins:
            penguin.draw()

    def draw(self):
        if self.walking():
            for penguin in self.penguins:
                penguin.draw()
