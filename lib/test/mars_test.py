import math
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))

from lib.model_viewer import ModelViewer
from lib.space.mars import Mars


class MarsTest(ModelViewer):
    def __init__(self):
        super().__init__("Mars Test", 900, 750)
        self.field_of_view = 45.0
        self.far_plane = 200.0
        self.sky_color = (0.01, 0.01, 0.04)
        self.light_position = (0.65, 0.40, 1.0, 0.0)
        self.light_diffuse = (1.0, 0.96, 0.90, 1.0)
        self.light_ambient = (0.14, 0.13, 0.16, 1.0)
        self.scene_ambient = (0.10, 0.10, 0.14, 1.0)
        self.orbit_speed = 0.11
        self.orbit_radius = 18.0

    def build(self):
        self.mars = Mars(0.0, 0.0, 0.0, radius=6.0, spin_speed=7.0, seed=17)

    def camera(self):
        return self.orbit_eye(self.orbit_radius, 3.0 + math.sin(self.elapsed * 0.19) * 9.0), self.look_at

    def update(self, delta_seconds):
        self.mars.update(delta_seconds)

    def draw(self):
        self.mars.draw()


if __name__ == "__main__":
    MarsTest().run()
