import os
import sys
from pygame.locals import K_1, K_2, K_3, K_4, K_5

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))

from lib.model_viewer import ModelViewer
from lib.urban.city_factory import CityFactory


class CityTest(ModelViewer):
    def __init__(self):
        super().__init__("City Test", 1000, 720)
        self.near_plane = 0.5
        self.far_plane = 2600.0
        self.ground_color = (0.58, 0.62, 0.68)
        self.orbit_speed = 0.12
        self.height_ratio = 0.46
        self.selected = 0
        self.choices = (K_1, K_2, K_3, K_4, K_5)
        self.plans = (("seed 1", 1, "single"), ("seed 2", 2, "single"), ("seed 3", 3, "single"),
                      ("seed 1 tripled", 1, "triple"), ("big city 11 x 11", 1, "big"))

    def build(self):
        self.cities = tuple(self._create_city(seed, kind) for _, seed, kind in self.plans)
        self.ground_size = max(city.width + city.depth for city in self.cities)
        self._announce()

    def _create_city(self, seed, kind):
        factory = CityFactory(seed=seed, name="Namysłów") #UFT-8
        if kind == "triple":
            return factory.create_with_dense_center_triple()
        if kind == "big":
            return factory.create_big_city()
        return factory.create_with_dense_center()

    def _announce(self):
        city = self.cities[self.selected]
        print("%s -- %.0f x %.0f, %d towns, %d quarters, %d houses"
              % (self.plans[self.selected][0], city.width, city.depth,
                 city.town_count(), city.quarter_count(), city.house_count()))
        for row in range(city.rows):
            line = []
            for column in range(city.columns):
                town = city.town_at(row, column)
                line.append("  .  " if town is None else "%5d" % town.house_count())
            print("   " + " ".join(line))

    def on_key(self, key):
        if key in self.choices and self.choices.index(key) != self.selected:
            self.selected = self.choices.index(key)
            self._announce()

    def camera(self):
        city = self.cities[self.selected]
        radius = self.framing_radius(city.width, city.depth, 0.3)
        return self.orbit_eye(radius, radius * self.height_ratio), (0.0, city.tallest() * 0.4, 0.0)

    def draw(self):
        self.cities[self.selected].draw()


if __name__ == "__main__":
    print('Press key 1, 2 or 3 to switch seed, 4 for the tripled city, 5 for the big one')
    CityTest().run()
