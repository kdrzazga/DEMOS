import os
import sys
import math
from pygame.locals import K_1, K_2, K_r

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "..")))

from demos.WinterDemo26.desk import Desk
from lib.model_viewer import ModelViewer


class DeskTest(ModelViewer):
    def __init__(self):
        super().__init__("Desk Test", 1100, 700)
        self.field_of_view = 55.0
        self.near_plane = 0.05
        self.sky_color = (0.07, 0.03, 0.10)
        self.ground_color = (0.12, 0.08, 0.14)
        self.ground_size = 20.0
        self.light_position = (1.0, 5.0, 2.0, 1.0)
        self.light_diffuse = (0.75, 0.45, 0.95, 1.0)
        self.light_ambient = (0.22, 0.12, 0.26, 1.0)
        self.scene_ambient = (0.2, 0.2, 0.2, 1.0)
        self.orbit_speed = 0.4
        self.orbit_radius = 3.2
        self.orbit_height = 1.8
        self.look_at = (0.0, 0.6, 0.0)
        self.rows = 4
        self.columns = 3
        self.row_spacing = 1.9
        self.column_spacing = 2.8
        self.item_delay = 0.1
        self.desk_start_delay = 0.3
        self.build_started = 0.0
        self.hall_view = True

    def build(self):
        self.single_desk = Desk(0.0, 0.0, 0.0, seed=1)
        self.desks = [Desk((column - (self.columns - 1) / 2.0) * self.column_spacing, 0.0, -row * self.row_spacing,
                           laptop_count=2 + (row + column) % 2, seed=row * 10 + column)
                      for row in range(self.rows) for column in range(self.columns)]

    def camera(self):
        if not self.hall_view:
            return super().camera()
        sway = math.sin(self.elapsed * 0.3) * 0.6
        return (sway, 1.5, self.single_desk.depth + 1.6), (sway * 0.5, 0.6, -4.0)

    def _desk_visible(self, desk_index):
        return self.elapsed - self.build_started >= desk_index * self.desk_start_delay

    def _visible_items(self, desk_index):
        desk_elapsed = self.elapsed - self.build_started - desk_index * self.desk_start_delay
        return int(desk_elapsed // self.item_delay)

    def _draw_building_desk(self, desk, desk_index):
        if self._desk_visible(desk_index):
            desk.draw(self._screen_glow(desk_index), self._visible_items(desk_index))

    def _screen_glow(self, index):
        return 0.85 + 0.15 * math.sin(self.elapsed * 4.0 + index * 1.7)

    def on_key(self, key):
        if key in (K_1, K_2, K_r):
            self.build_started = self.elapsed
        if key in (K_1, K_2):
            self.hall_view = key == K_1

    def update(self, delta_seconds):
        for desk in self.desks:
            desk.update(delta_seconds)
        self.single_desk.update(delta_seconds)

    def draw(self):
        if self.hall_view:
            for index, desk in enumerate(self.desks):
                self._draw_building_desk(desk, index)
        else:
            self._draw_building_desk(self.single_desk, 0)


if __name__ == "__main__":
    print("Press 1 for the rows of desks, 2 to orbit a single desk, R to rebuild")
    DeskTest().run()
