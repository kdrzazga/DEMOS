import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "..")))

from lib.model_viewer import ModelViewer
from lib.winter_demo.santa_ride import SantaRide


class SantaRideTest(ModelViewer):
    def __init__(self):
        super().__init__("Santa Ride Test", 1100, 700)
        self.sky_color = (0.30, 0.36, 0.46)
        self.orbit_speed = 0.28
        self.orbit_radius = 7.4
        self.orbit_height = 2.6
        self.look_at = (0.0, 1.05, 1.2)

    def build(self):
        self.ride = SantaRide(0.0, 0.0, 0.0, size=1.0, bob=True, seed=1)

    def update(self, delta_seconds):
        self.ride.update(delta_seconds)

    def draw(self):
        self.ride.draw()


if __name__ == "__main__":
    SantaRideTest().run()
