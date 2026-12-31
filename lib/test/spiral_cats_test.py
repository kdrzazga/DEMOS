import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))

import pygame

from lib.flat_viewer import FlatViewer
from lib.specialFX.spiral_cats import SpiralCatsAnim


class SpiralCatsTest(FlatViewer):

    def __init__(self):
        super().__init__(1000, 800, "Spiral + cats test - r replays, esc quits", 16.0, (0.02, 0.02, 0.06))

    def configure_window(self):
        pygame.display.gl_set_attribute(pygame.GL_STENCIL_SIZE, 8)

    def build(self):
        self.spiral_cats_anim = SpiralCatsAnim(self.camera_distance, self.field_of_view, self.width / self.height)
        self.spiral_cats_anim.restart()

    def on_key(self, key):
        if key == pygame.K_r:
            self.spiral_cats_anim.restart()

    def update(self, delta_seconds):
        self.spiral_cats_anim.update(delta_seconds)
        if self.spiral_cats_anim.is_finished():
            self.spiral_cats_anim.restart()

    def draw(self):
        self.spiral_cats_anim.draw()


if __name__ == "__main__":
    SpiralCatsTest().run()
