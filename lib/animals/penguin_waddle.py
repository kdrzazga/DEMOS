import math

from lib.animals.penguin import PenguinPose


class PenguinWaddle:
    def __init__(self, penguin):
        self.steps_per_second = 2.4 * (0.7 / penguin.height) ** 0.5
        self.waddle_angle = 9.0
        self.lean_angle = 5.0
        self.flipper_spread = 14.0
        self.flipper_flap = 8.0
        self.head_bob = 4.0

    def pose(self, walking_for, stepping):
        swing = math.sin(math.pi * self.steps_per_second * walking_for) * stepping
        pose = PenguinPose()
        pose.waddle = self.waddle_angle * swing
        pose.lean = self.lean_angle * stepping
        pose.head_nod = self.head_bob * abs(swing)
        pose.foot_lift["left"] = max(0.0, swing)
        pose.foot_lift["right"] = max(0.0, -swing)
        for side, sign in (("left", 1.0), ("right", -1.0)):
            pose.flipper_raise[side] = self.flipper_spread * stepping + self.flipper_flap * max(0.0, sign * swing)
        return pose
