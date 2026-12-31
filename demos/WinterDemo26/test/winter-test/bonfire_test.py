import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "..")))

from lib.model_viewer import ModelViewer
from lib.winter_demo.bonfire import Bonfire


class BonfireTest(ModelViewer):
    def __init__(self):
        super().__init__("Bonfire Test")
        self.field_of_view = 55.0
        self.sky_color = (0.05, 0.06, 0.10)
        self.ground_color = (0.10, 0.12, 0.16)
        self.ground_size = 20.0
        self.light_position = (2.0, 4.0, 2.0, 1.0)
        self.light_diffuse = (1.0, 0.9, 0.75, 1.0)
        self.light_ambient = (0.28, 0.24, 0.22, 1.0)
        self.scene_ambient = (0.2, 0.2, 0.2, 1.0)
        self.orbit_speed = 0.4
        self.orbit_radius = 5.0
        self.orbit_height = 2.6
        self.look_at = (0.0, 1.0, 0.0)

    def build(self):
        self.bonfire = Bonfire(0.0, 0.0, 0.0)

    def update(self, delta_seconds):
        self.bonfire.update(delta_seconds)

    def draw(self):
        self.bonfire.draw()


if __name__ == "__main__":
    BonfireTest().run()
