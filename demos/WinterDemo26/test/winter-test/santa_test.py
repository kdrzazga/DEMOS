import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "..")))

from lib.model_viewer import ModelViewer
from lib.winter_demo.santa_claus import SantaClaus


class SantaTest(ModelViewer):
    def __init__(self):
        super().__init__("Santa Claus Test")
        self.ground_size = 12.0
        self.orbit_speed = 0.35
        self.orbit_radius = 4.2
        self.orbit_height = 1.7
        self.look_at = (0.0, 0.95, 0.0)

    def build(self):
        self.santa = SantaClaus(0.0, 0.0, 0.0, size=1.0, wave=True, seed=1)

    def update(self, delta_seconds):
        self.santa.update(delta_seconds)

    def draw(self):
        self.santa.draw()


if __name__ == "__main__":
    SantaTest().run()
