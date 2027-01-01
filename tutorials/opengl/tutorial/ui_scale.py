import pygame


class UiScale:
    def __init__(self, factor):
        self.factor = factor

    @classmethod
    def fitting(cls, window_size, designed_size):
        return cls(min(actual / designed for actual, designed in zip(window_size, designed_size)))

    def pixels(self, designed_pixels):
        return max(1, round(designed_pixels * self.factor))

    def font(self, name, designed_size, bold=False):
        return pygame.font.SysFont(name, self.pixels(designed_size), bold=bold)
