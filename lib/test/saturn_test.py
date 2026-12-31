import math
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))

from lib.model_viewer import ModelViewer
from lib.space.saturn import Saturn


class SaturnTest(ModelViewer):
    def __init__(self):
        super().__init__("Saturn Test", 1000, 750)
        self.field_of_view = 45.0
        self.far_plane = 300.0
        self.sky_color = (0.01, 0.01, 0.04)
        self.light_position = (0.7, 0.5, 1.0, 0.0)
        self.light_diffuse = (1.0, 0.97, 0.90, 1.0)
        self.light_ambient = (0.16, 0.16, 0.20, 1.0)
        self.scene_ambient = (0.12, 0.12, 0.16, 1.0)
        self.orbit_speed = 0.13

    def build(self):
        self.saturn = Saturn(0.0, 0.0, 0.0, radius=6.0, spin_speed=8.0, seed=11)

    def camera(self):
        height = 7.0 + math.sin(self.elapsed * 0.17) * 12.0
        distance = 75.0 + math.sin(self.elapsed * 0.21 - math.pi / 2.0) * 25.0
        return self.orbit_eye(distance, height), self.look_at

    def update(self, delta_seconds):
        self.saturn.update(delta_seconds)

    def draw(self):
        self.saturn.draw()


if __name__ == "__main__":
    SaturnTest().run()
