import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "..")))

from lib.model_viewer import ModelViewer
from lib.winter_demo.sleigh import Sleigh
from lib.winter_demo.santa_claus import SantaClaus


class SleighTest(ModelViewer):
    def __init__(self):
        super().__init__("Sleigh Test", 1000, 700)
        self.ground_size = 14.0
        self.orbit_speed = 0.3
        self.orbit_radius = 5.6
        self.orbit_height = 2.3
        self.look_at = (0.0, 1.05, 0.0)

    def build(self):
        self.sleigh = Sleigh(0.0, 0.35, 0.0, size=1.0, seed=1)
        seat = self.sleigh.seat_position()
        self.santa = SantaClaus(seat[0], seat[1], seat[2], size=0.8, wave=True, seed=2)

    def update(self, delta_seconds):
        self.santa.update(delta_seconds)

    def draw(self):
        self.sleigh.draw()
        self.santa.draw()


if __name__ == "__main__":
    SleighTest().run()
