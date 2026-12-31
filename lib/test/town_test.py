import os
import sys
from pygame.locals import K_1, K_2, K_3, K_4, K_5, K_6

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))

from lib.model_viewer import ModelViewer
from lib.urban.town_builder import TownBuilder


class TownTest(ModelViewer):
    def __init__(self):
        super().__init__("Town Test", 1000, 720)
        self.near_plane = 0.5
        self.far_plane = 900.0
        self.ground_color = (0.58, 0.62, 0.68)
        self.orbit_speed = 0.16
        self.height_ratio = 0.42
        self.selected = 0
        self.choices = (K_1, K_2, K_3, K_4, K_5, K_6)
        self.layouts = (("compact 3 x 2", TownBuilder(seed=1)),
                        ("dense grid 12 x 9", TownBuilder(blocks_across=12, blocks_deep=9,
                                                         quarter_rows=4, quarter_columns=4,
                                                         floor_range=(1, 3), road_width=5.0, seed=2)),
                        ("tall downtown 2 x 2", TownBuilder(blocks_across=2, blocks_deep=2,
                                                            quarter_rows=3, quarter_columns=4,
                                                            floor_range=(3, 6), windows_range=(3, 5),
                                                            road_width=9.0, seed=3)),
                        ("wide suburb 4 x 2", TownBuilder(blocks_across=4, blocks_deep=2,
                                                          quarter_rows=1, quarter_columns=5,
                                                          floor_range=(1, 2), windows_range=(2, 3),
                                                          road_width=6.0, house_spacing=(2.6, 3.0),
                                                          seed=4)),
                        ("compact 3 x 2 at density 0.45", TownBuilder(density=0.45, seed=1)),
                        ("dense grid 12 x 9 at density 0.7",
                         TownBuilder(blocks_across=12, blocks_deep=9, quarter_rows=4,
                                     quarter_columns=4, floor_range=(1, 3), road_width=5.0,
                                     density=0.7, seed=2)))

    def build(self):
        self.towns = tuple(builder.build() for _, builder in self.layouts)
        self.ground_size = max(town.width + town.depth for town in self.towns)
        self._announce()

    def _announce(self):
        name, builder = self.layouts[self.selected]
        town = self.towns[self.selected]
        plots = sum(quarter.plot_count() for quarter in town.quarters)
        print("%d. %s -- %.0f x %.0f, %d quarters, %d roads, %d of %d plots built (density %.2f)"
              % (self.selected + 1, name, town.width, town.depth, len(town.quarters),
                 len(town.roads), town.house_count(), plots, builder.density))

    def on_key(self, key):
        if key in self.choices and self.choices.index(key) != self.selected:
            self.selected = self.choices.index(key)
            self._announce()

    def camera(self):
        town = self.towns[self.selected]
        radius = self.framing_radius(town.width, town.depth, 0.35)
        return self.orbit_eye(radius, radius * self.height_ratio), (0.0, town.tallest() * 0.4, 0.0)

    def draw(self):
        self.towns[self.selected].draw()


if __name__ == "__main__":
    print('Press key 1, 2, 3, 4, 5 or 6')
    TownTest().run()
