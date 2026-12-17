import math


class SnowmanTarget:
    def __init__(self, snowman):
        self.snowman = snowman
        self.x = snowman.x
        self.z = snowman.z
        self.balls = [((snowman.x, snowman.ground_height + height, snowman.z), radius)
                      for height, radius in snowman._balls()]

    def chest_position(self):
        center, _ = self.balls[-2]
        return center

    def struck_by(self, position, radius):
        return any(math.dist(position, center) < ball_radius + radius for center, ball_radius in self.balls)
