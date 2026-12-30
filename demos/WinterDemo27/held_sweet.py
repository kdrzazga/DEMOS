import math

from lib.winter_demo.vector_math import ease


class HeldSweet:
    def __init__(self, child, sweet, hands, grip_height):
        self.child = child
        self.sweet = sweet
        self.hands = hands
        self.grip_height = grip_height
        self.full_size = sweet.size
        self.starting_scale = 0.4
        self.growth_time = 0.35
        self.visible = False

    def prepare(self):
        self.sweet.prepare()

    def _turn(self, held_for):
        raise NotImplementedError

    def update(self, held_for):
        self.visible = held_for >= 0.0
        if not self.visible:
            return
        self._turn(held_for)
        grown = self.starting_scale + (1.0 - self.starting_scale) * ease(held_for / self.growth_time)
        self.sweet.size = self.full_size * grown
        places = [self.child.mitten_position(side) for side in self.hands]
        hand_x, hand_y, hand_z = (sum(axis) / len(places) for axis in zip(*places))
        yaw, roll = math.radians(self.sweet.yaw), math.radians(self.sweet.roll)
        above_hand = -self.grip_height * self.sweet.size
        sideways = -math.sin(roll) * above_hand
        self.sweet.x = hand_x + sideways * math.cos(yaw)
        self.sweet.y = hand_y + math.cos(roll) * above_hand
        self.sweet.z = hand_z - sideways * math.sin(yaw)

    def draw(self):
        if self.visible:
            self.sweet.draw()
