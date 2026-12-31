import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))

import pygame

from lib.flat_viewer import FlatViewer
from lib.specialFX.spiral import Spiral, SpiralAnim


class SpiralTest(FlatViewer):

    def __init__(self):
        super().__init__(1000, 800, "Spiral test - a replays movement, r still spiral replay, space next step, "
                                    "0-6 show steps, esc quits", 16.0, (0.02, 0.02, 0.06))

    def configure_window(self):
        pygame.display.gl_set_attribute(pygame.GL_STENCIL_SIZE, 8)

    def build(self):
        self.spiral = Spiral(center=(0.0, 0.0, 0.0), turn_spacing=1.0, turns=5)
        self.spiral_anim = SpiralAnim(self.spiral, self.camera_distance, self.field_of_view, self.width / self.height)
        self.spiral_anim.restart()
        self.movement_playing = True

    def on_key(self, key):
        if key == pygame.K_a:
            self.spiral_anim.restart()
            self.movement_playing = True
        elif key == pygame.K_r:
            self.movement_playing = False
            self.spiral.show_steps(6)
            self.spiral.restart()
        elif key == pygame.K_SPACE:
            self.movement_playing = False
            self.spiral.show_next_step()
        elif pygame.K_0 <= key <= pygame.K_6:
            self.movement_playing = False
            self.spiral.show_steps(key - pygame.K_0)

    def update(self, delta_seconds):
        if self.movement_playing:
            self.spiral_anim.update(delta_seconds)
            if self.spiral_anim.is_finished():
                self.spiral_anim.restart()
        else:
            self.spiral.update(delta_seconds)

    def draw(self):
        if self.movement_playing:
            self.spiral_anim.draw()
        else:
            self.spiral.draw()


if __name__ == "__main__":
    SpiralTest().run()
