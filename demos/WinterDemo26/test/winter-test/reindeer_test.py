import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "..")))

from lib.model_viewer import ModelViewer
from lib.winter_demo.reindeer import Reindeer


class ReindeerTest(ModelViewer):
    def __init__(self):
        super().__init__("Reindeer Test", 1000, 700)
        self.ground_size = 14.0
        self.orbit_speed = 0.3
        self.orbit_radius = 5.0
        self.orbit_height = 2.1
        self.look_at = (0.0, 1.25, 0.0)

    def build(self):
        self.reindeer = Reindeer(0.0, 0.0, 0.0, size=1.0, gallop=True, seed=1)

    def update(self, delta_seconds):
        self.reindeer.update(delta_seconds)

    def draw(self):
        self.reindeer.draw()


if __name__ == "__main__":
    ReindeerTest().run()
