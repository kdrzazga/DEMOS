import math
import random

from lib.winter_demo.tree2 import Tree2, Tree2Models


class Forest:
    def __init__(self, land, clearing_center, seed=27, models=None):
        self.land = land
        self.models = models or Tree2Models()
        self.clearing_center = clearing_center
        self.random_generator = random.Random(seed)
        self.original_positions = ((-8.0, -4.0), (-5.5, 3.0), (6.5, -6.0), (9.0, 2.5),
                                   (-10.0, -9.0), (3.0, 8.0), (-2.0, -11.0), (11.0, -1.0),
                                   (-12.0, -14.0), (1.0, 13.0), (-4.0, -14.0), (12.0, -12.0))
        self.density_factor = 4
        self.area = (-24.0, 24.0, -30.0, 12.0)
        self.tree_spacing = 2.4
        self.clearing_radius = 7.0
        self.view_corridor_half_angle = 45.0
        self.view_corridor_length = 16.0
        self.placement_attempts = 20000
        self.moved_off_hut_view = {17: (13.4, -0.5), 19: (19.3, -6.6)}
        self.light_model_distance = 24.0
        self.positions = self._lay_out_positions()
        self.trees = self._plant_trees()

    def _in_view_corridor(self, x, z):
        offset_x = x - self.clearing_center[0]
        offset_z = z - self.clearing_center[1]
        if offset_z <= 0.0 or math.hypot(offset_x, offset_z) > self.view_corridor_length:
            return False
        return abs(math.degrees(math.atan2(offset_x, offset_z))) < self.view_corridor_half_angle

    def _too_close(self, x, z, positions):
        if math.hypot(x - self.clearing_center[0], z - self.clearing_center[1]) < self.clearing_radius:
            return True
        return any(math.hypot(x - other_x, z - other_z) < self.tree_spacing for other_x, other_z in positions)

    def _lay_out_positions(self):
        positions = [(x, z) for x, z in self.original_positions if not self._in_view_corridor(x, z)]
        wanted = len(self.original_positions) * self.density_factor
        min_x, max_x, min_z, max_z = self.area
        for _ in range(self.placement_attempts):
            if len(positions) >= wanted:
                break
            x = self.random_generator.uniform(min_x, max_x)
            z = self.random_generator.uniform(min_z, max_z)
            if self._in_view_corridor(x, z) or self._too_close(x, z, positions):
                continue
            positions.append((x, z))
        for index, spot in self.moved_off_hut_view.items():
            positions[index] = spot
        return positions

    def _plant_trees(self):
        return [Tree2(x, z, self.land.surface_height(x, z), self.models, seed=index + 1)
                for index, (x, z) in enumerate(self.positions)]

    def draw(self, view_cone):
        for tree in self.trees:
            half_height = tree.height / 2.0
            if view_cone.touches((tree.x, tree.ground_height + half_height, tree.z), half_height + tree.crown_radius):
                tree.draw(light=math.dist((tree.x, tree.z), view_cone.eye[::2]) > self.light_model_distance)
