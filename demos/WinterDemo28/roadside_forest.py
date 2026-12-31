import math
import random

from lib.winter_demo.tree2 import Tree2, Tree2Models


class RoadsideForest:
    def __init__(self, course, hills, seed=0):
        self.course = course
        self.hills = hills
        self.tree_count = 210
        self.reach = 105.0
        self.course_clearance = 13.0
        self.tree_spacing = 2.8
        self.light_model_distance = 26.0
        self.reflected_distance = 50.0
        self.random_generator = random.Random(seed)
        self.models = Tree2Models()
        self.trees = self._plant(self.models)

    def _has_room(self, x, z, spots):
        if self.course.distance_from(x, z) < self.course_clearance:
            return False
        return all(math.hypot(x - other_x, z - other_z) > self.tree_spacing for other_x, other_z in spots)

    def _plant(self, models):
        spots = []
        while len(spots) < self.tree_count:
            x, z = (self.random_generator.uniform(-self.reach, self.reach) for _ in range(2))
            if math.hypot(x, z) < self.reach and self._has_room(x, z, spots):
                spots.append((x, z))
        return [Tree2(x, z, self.hills.surface_height(x, z) - 0.08, models, seed=index)
                for index, (x, z) in enumerate(spots)]

    def average_height(self):
        return sum(tree.height for tree in self.trees) / len(self.trees)

    def make_room(self, x, z, radius):
        self.trees = [tree for tree in self.trees if math.hypot(tree.x - x, tree.z - z) > radius + tree.crown_radius]

    def _in_view(self, tree, view_cone):
        half_height = tree.height / 2.0
        return view_cone.touches((tree.x, tree.ground_height + half_height, tree.z), half_height + tree.crown_radius)

    def _distance(self, tree, view_cone):
        return math.dist((tree.x, tree.z), view_cone.eye[::2])

    def draw_reflected(self, view_cone):
        for tree in self.trees:
            if self._distance(tree, view_cone) < self.reflected_distance and self._in_view(tree, view_cone):
                tree.draw(light=True)

    def draw(self, view_cone):
        for tree in self.trees:
            if self._in_view(tree, view_cone):
                tree.draw(light=self._distance(tree, view_cone) > self.light_model_distance)
