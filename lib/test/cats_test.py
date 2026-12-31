import math
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))

import pygame

from lib.flat_viewer import FlatViewer
from lib.specialFX.cats import CatAnim


class CatsTest(FlatViewer):

    def __init__(self):
        super().__init__(1000, 800, "CatDog test - r replays, esc quits", 12.0, (0.02, 0.02, 0.06))

    def build(self):
        visible_height = 2.0 * self.camera_distance * math.tan(math.radians(self.field_of_view / 2.0))
        visible_width = visible_height * self.width / self.height
        self.cat_dog_anim = CatAnim(area_center=(0.0, 0.0, 0.0), area_width=visible_width,
                                    area_height=visible_height, cat_size=1.0)

    def on_key(self, key):
        if key == pygame.K_r:
            self.cat_dog_anim.restart()

    def update(self, delta_seconds):
        self.cat_dog_anim.update(delta_seconds)

    def draw(self):
        self.cat_dog_anim.draw()


if __name__ == "__main__":
    CatsTest().run()
