import math

from demos.WinterDemo27.forest import Forest


class FrontForest(Forest):
    def __init__(self, land, path, meadow_center, models, seed=0):
        self.path = path
        self.meadow_radius = 18.5
        self.tree_count = 46
        self.nearest_to_path = 2.9
        self.farthest_from_path = 12.0
        super().__init__(land, meadow_center, seed=seed, models=models)

    def _fits(self, x, z, positions):
        if math.dist((x, z), self.clearing_center) < self.meadow_radius:
            return False
        if not self.nearest_to_path < self.path.distance_to(x, z) < self.farthest_from_path:
            return False
        return all(math.dist((x, z), other) > self.tree_spacing for other in positions)

    def _lay_out_positions(self):
        positions = []
        reach = self.farthest_from_path
        ends = (self.path.spot(0.0), self.path.spot(self.path.length))
        ranges = [(min(end[axis] for end in ends) - reach, max(end[axis] for end in ends) + reach) for axis in (0, 1)]
        for _ in range(self.placement_attempts):
            if len(positions) >= self.tree_count:
                break
            x, z = (self.random_generator.uniform(*limits) for limits in ranges)
            if self._fits(x, z, positions):
                positions.append((x, z))
        return positions
