import os
import sys
import math
from pygame.locals import K_1, K_2
from OpenGL.GL import GL_LIGHT_MODEL_TWO_SIDE, GL_TRUE, glLightModeli

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "..")))

from demos.WinterDemo26.hall import Hall
from lib.model_viewer import ModelViewer


class HallTest(ModelViewer):
    def __init__(self):
        super().__init__("Hall Test", 1100, 700)
        self.field_of_view = 70.0
        self.far_plane = 300.0
        self.sky_color = (0.10, 0.10, 0.14)
        self.light_position = (0.3, 1.0, 0.5, 0.0)
        self.orbit_speed = 0.2
        self.orbit_radius = 45.0
        self.orbit_height = 30.0
        self.look_at = (0.0, 5.0, 0.0)
        self.inside_view = True

    def build(self):
        glLightModeli(GL_LIGHT_MODEL_TWO_SIDE, GL_TRUE)
        self.hall = Hall(0.0, 0.0, 0.0)

    def camera(self):
        if not self.inside_view:
            return super().camera()
        sway = math.sin(self.elapsed * 0.4) * 4.0
        eye = (sway, 2.4, self.hall.length / 2.0 - 3.0)
        target = (sway * 0.3, 6.0 + math.sin(self.elapsed * 0.25) * 2.5, -self.hall.length / 2.0)
        return eye, target

    def on_key(self, key):
        if key in (K_1, K_2):
            self.inside_view = key == K_1

    def draw(self):
        self.hall.draw()


if __name__ == "__main__":
    print("Press 1 for the inside view, 2 to orbit outside")
    HallTest().run()
