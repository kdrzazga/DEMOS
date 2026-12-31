import math
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))

from lib.model_viewer import ModelViewer
from lib.space.earth import Earth


class EarthTest(ModelViewer):
    def __init__(self, earth_class=Earth, title="Earth Test"):
        super().__init__(title, 900, 750)
        self.earth_class = earth_class
        self.field_of_view = 45.0
        self.far_plane = 1200.0
        self.sky_color = (0.01, 0.01, 0.04)
        self.light_position = (0.6, 0.45, 1.0, 0.0)
        self.light_ambient = (0.12, 0.14, 0.20, 1.0)
        self.scene_ambient = (0.10, 0.12, 0.18, 1.0)
        self.orbit_speed = 0.12

    def build(self):
        self.earth = self.earth_class(0.0, 0.0, 0.0, radius=6.0, spin_speed=26.0)

    def camera(self):
        reach = 232.0 + math.sin(self.elapsed * 0.16 - math.pi / 2.0) * 210.0
        return self.orbit_eye(reach, reach * 0.17), self.look_at

    def update(self, delta_seconds):
        self.earth.update(delta_seconds)

    def draw(self):
        self.earth.draw()


if __name__ == "__main__":
    EarthTest().run()
