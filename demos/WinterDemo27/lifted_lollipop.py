import math

from demos.WinterDemo27.held_sweet import HeldSweet
from lib.misc.sweets.lollipop import Lollipop


class LiftedLollipop(HeldSweet):
    def __init__(self, child):
        super().__init__(child, Lollipop(0.475, (0.98, 0.76, 0.16), (0.84, 0.10, 0.16), (0.97, 0.95, 0.90)),
                         ("left", "right"), -0.38)
        self.turning_angle = 14.0
        self.turning_speed = 2.4

    def _turn(self, held_for):
        self.sweet.yaw = self.child.facing + self.turning_angle * math.sin(self.turning_speed * held_for)
