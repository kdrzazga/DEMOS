import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))

from lib.model_viewer import ModelViewer
from lib.urban.house import House


class HouseTest(ModelViewer):
    def __init__(self):
        super().__init__("House Test")
        self.far_plane = 200.0
        self.ground_size = 40.0
        self.orbit_speed = 0.28
        self.orbit_radius = 27.0
        self.orbit_height = 9.5
        self.look_at = (0.0, 4.5, 0.0)
        self.street_gap = 1.4

    def build(self):
        placements = ((1, 2, (0.40, 0.38, 0.36)),
                      (2, 3, (0.60, 0.60, 0.60)),
                      (3, 4, (0.44, 0.30, 0.26)),
                      (4, 5, (0.30, 0.34, 0.40)))
        self.houses = []
        cursor = 0.0
        for floor_count, windows_per_floor, color in placements:
            house = House(0.0, 0.0, 0.0, floor_count, windows_per_floor=windows_per_floor, color=color)
            cursor += house.width / 2.0
            house.x = cursor
            cursor += house.width / 2.0 + self.street_gap
            self.houses.append(house)
        middle = (cursor - self.street_gap) / 2.0
        for house in self.houses:
            house.x -= middle

    def draw(self):
        for house in self.houses:
            house.draw()


if __name__ == "__main__":
    HouseTest().run()
