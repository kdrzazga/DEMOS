import math
import os
import sys

import pygame
from pygame.locals import K_SPACE

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))

from lib.space.historical_earth import HistoricalEarth
from lib.test.earth_test import EarthTest


class HistoricalEarthTest(EarthTest):
    """Camera holds still near the globe while it spins the marked cities past; SPACE flips the map's year."""

    def __init__(self, cities):
        super().__init__(earth_class=HistoricalEarth, title="Historical Earth Test")
        self.cities = cities
        self.camera_distance = 19.0
        self.camera_elevation = 30.0
        self.spin_speed = 12.0

    def build(self):
        super().build()
        self.earth.spin_speed = self.spin_speed
        self.earth.moon_enabled = False
        for city, height_share in self.cities:
            self.earth.mark_city(city, height=self.earth.sign_size * height_share)
        self._show_caption()

    def _show_caption(self):
        pygame.display.set_caption(f"{self.title} - {self.earth.year} (SPACE switches year)")

    def on_key(self, key):
        if key == K_SPACE:
            years = self.earth.years
            self.earth.show_year(years[(years.index(self.earth.year) + 1) % len(years)])
            self._show_caption()

    def camera(self):
        elevation = math.radians(self.camera_elevation)
        eye = (0.0, math.sin(elevation) * self.camera_distance, math.cos(elevation) * self.camera_distance)
        return eye, self.look_at


def main():
    # Auschwitz stands just south of Lodz, in front of it as seen from the south, so its sign is kept low.
    HistoricalEarthTest((("Lodz", 1.0), ("Auschwitz", 0.55), ("Bergen-Belsen", 1.0),
                         ("New York", 1.0), ("Toronto", 1.0), ("Monte Sereno", 1.0))).run()


if __name__ == "__main__":
    main()
