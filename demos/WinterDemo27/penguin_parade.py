import math

from lib.animals.penguin import Penguin, PenguinPose


class WaddlingPenguin:
    def __init__(self, penguin, start, end_x, delay, ground_height):
        self.penguin = penguin
        self.start = start
        self.end_x = end_x
        self.delay = delay
        self.ground_height = ground_height
        self.speed = 0.55
        self.steps_per_second = 2.4 * (0.7 / penguin.height) ** 0.5
        self.waddle_angle = 9.0
        self.lean_angle = 5.0
        self.flipper_spread = 14.0
        self.flipper_flap = 8.0
        self.head_bob = 4.0
        self.penguin.facing = 90.0
        self.visible = False

    def update(self, since_start):
        walking_for = since_start - self.delay
        x = self.start[0] + self.speed * walking_for
        self.visible = walking_for >= 0.0 and x <= self.end_x
        if not self.visible:
            return
        z = self.start[1]
        self.penguin.x, self.penguin.z = x, z
        self.penguin.y = self.ground_height(x, z)
        self.penguin.pose = self._waddle_pose(walking_for)

    def _waddle_pose(self, walking_for):
        swing = math.sin(math.pi * self.steps_per_second * walking_for)
        pose = PenguinPose()
        pose.waddle = self.waddle_angle * swing
        pose.lean = self.lean_angle
        pose.head_nod = self.head_bob * abs(swing)
        pose.foot_lift["left"] = max(0.0, swing)
        pose.foot_lift["right"] = max(0.0, -swing)
        for side, sign in (("left", 1.0), ("right", -1.0)):
            pose.flipper_raise[side] = self.flipper_spread + self.flipper_flap * max(0.0, sign * swing)
        return pose

    def draw(self):
        if self.visible:
            self.penguin.draw()


class PenguinParade:
    def __init__(self, lane_z, start_x, end_x, ground_height):
        self.pair_gap = 0.5
        self.pair_stagger = 0.15
        self.trailing_distance = 10.0
        self.trailing_pace = 1.5
        tall_thin = Penguin(start_x, 0.0, lane_z, height=0.95, beak_size=0.6, obesity=0.75)
        short_fat = Penguin(start_x, 0.0, lane_z, height=0.6, beak_size=0.6, obesity=1.5)
        long_beak = Penguin(start_x, 0.0, lane_z, height=0.8, beak_size=1.8, obesity=1.0)
        first = WaddlingPenguin(tall_thin, (start_x, lane_z - self.pair_gap * 0.5), end_x, 0.0, ground_height)
        stagger_delay = self.pair_stagger / first.speed
        second = WaddlingPenguin(short_fat, (start_x, lane_z + self.pair_gap * 0.5), end_x, stagger_delay,
                                 ground_height)
        trailing_delay = self.trailing_distance / first.speed
        third = WaddlingPenguin(long_beak, (start_x, lane_z), end_x, trailing_delay, ground_height)
        third.speed *= self.trailing_pace
        third.steps_per_second *= self.trailing_pace
        self.walkers = (first, second, third)
        self.since_start = -1.0

    def duration(self):
        return max(walker.delay + (walker.end_x - walker.start[0]) / walker.speed for walker in self.walkers)

    def update(self, since_start):
        self.since_start = since_start
        for walker in self.walkers:
            walker.update(since_start)

    def draw(self):
        for walker in self.walkers:
            walker.draw()
