import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "..")))

from demos.WinterDemo26.christmas_robin import ChristmasRobin
from lib.model_viewer import ModelViewer


class RobinTest(ModelViewer):
    def __init__(self):
        super().__init__("Christmas Robin Test")
        self.ground_size = 12.0
        self.orbit_speed = 0.35
        self.orbit_radius = 3.6
        self.orbit_height = 1.4
        self.look_at = (0.0, 0.55, 0.0)

    def build(self):
        placements = ((-1.15, 0.85, 0.0, 1), (0.0, 1.1, 0.5, 2), (1.15, 0.85, 1.0, 3))
        self.robins = [ChristmasRobin(x, 0.0, 0.0, size=size, hue=hue, head_bob=True, seed=seed)
                       for x, size, hue, seed in placements]

    def update(self, delta_seconds):
        for robin in self.robins:
            robin.update(delta_seconds)

    def draw(self):
        for robin in self.robins:
            robin.draw()


if __name__ == "__main__":
    RobinTest().run()
