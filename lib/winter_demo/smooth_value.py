import math


class SmoothValue:
    def __init__(self, value, quickness):
        self.value = value
        self.speed = 0.0
        self.quickness = quickness

    def approach(self, goal, dt):
        gap = self.value - goal
        push = (self.speed + self.quickness * gap) * dt
        fading = math.exp(-self.quickness * dt)
        self.speed = (self.speed - self.quickness * push) * fading
        self.value = goal + (gap + push) * fading
        return self.value
