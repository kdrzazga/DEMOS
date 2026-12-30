import math

from demos.WinterDemo27.held_sweet import HeldSweet
from lib.misc.sweets.candy_cane import CandyCane


class HeldCandyCane(HeldSweet):
    def __init__(self, child, hand, camera_angle):
        super().__init__(child, CandyCane(0.425, (0.86, 0.08, 0.12), (0.98, 0.97, 0.95)), (hand,), -0.26)
        self.camera_angle = camera_angle
        self.waving_angle = 13.0
        self.waving_speed = 5.0

    def _turn(self, held_for):
        self.sweet.yaw = self.camera_angle
        self.sweet.roll = self.waving_angle * math.sin(self.waving_speed * held_for)
