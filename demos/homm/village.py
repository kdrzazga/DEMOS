import math
import random


class Village:
    def __init__(self, terrain):
        self.terrain = terrain
        self.random = random.Random(23)
        self.stone = (0.57, 0.53, 0.49)
        self.warm_stone = (0.64, 0.59, 0.53)
        self.oak = (0.36, 0.23, 0.13)
        self.light_wood = (0.62, 0.44, 0.26)
        self.glass = (1.0, 0.82, 0.42)
        self.thatch = (0.76, 0.60, 0.30)
        self.slate = (0.31, 0.37, 0.46)
        self.rust_tile = (0.66, 0.30, 0.19)
        self.hot_iron = (1.0, 0.45, 0.12)
        self.houses = [
            (-26, 13.5, 0.0, (0.80, 0.70, 0.50), self.thatch, 1),
            (-18, 13.0, 0.0, (0.72, 0.48, 0.42), self.slate, 2),
            (-10, 13.5, 0.0, (0.62, 0.68, 0.50), self.rust_tile, 1),
            (18, 13.0, 0.0, (0.83, 0.64, 0.36), self.slate, 2),
            (26, 12.5, 0.0, (0.60, 0.66, 0.70), self.thatch, 1),
            (-9.5, 26.5, math.pi, (0.84, 0.76, 0.62), self.thatch, 1),
            (9.5, 27.0, math.pi, (0.70, 0.46, 0.38), self.slate, 2),
            (27, 26.5, math.pi, (0.66, 0.70, 0.52), self.rust_tile, 1),
        ]
        self.tavern_spot = (10, 12.8)
        self.smithy_spot = (18, 26.5)
        self.mill_spot = (-17, 25.2)
        self.windmill_spot = (34, 4)
        self.sail_height = 8.2
        self.sail_offset = 2.6
        self.windmill_yaw = 0.35
        self.stalls = [(-4.6, 16.6, 0.6, (0.20, 0.52, 0.50)), (4.6, 16.4, -0.6, (0.83, 0.57, 0.18)),
                       (-4.6, 23.6, 2.5, (0.56, 0.25, 0.38))]
        self.well_spot = (4.0, 23.0)
        self.tree_target = 230
        self.chimneys = []
        self.trees = []

    def build(self, mesh):
        for x, z, yaw, plaster, roof, floors in self.houses:
            with self._on_ground(mesh, x, z, yaw):
                self._house(mesh, 5.6, 4.6, plaster, roof, floors)
        self._tavern(mesh)
        self._smithy(mesh)
        self._watermill(mesh)
        self._windmill(mesh)
        for stall in self.stalls:
            self._stall(mesh, *stall)
        self._well(mesh)
        self._bridge(mesh)
        self._pasture(mesh)
        self._plant_trees(mesh)

    def wheel_center(self):
        return self.mill_spot[0], 0.5, self.mill_spot[1] + 3.6

    def sail_center(self):
        x, z = self.windmill_spot
        return (x + self.sail_offset * math.sin(self.windmill_yaw),
                float(self.terrain.height(x, z)) + self.sail_height,
                z + self.sail_offset * math.cos(self.windmill_yaw))

    def _on_ground(self, mesh, x, z, yaw=0.0):
        return mesh.placed(x, float(self.terrain.height(x, z)), z, yaw)

    def _window(self, mesh, x, y, z):
        mesh.box(x, y, z, 0.95, 1.0, 0.1, self.oak)
        mesh.box(x, y + 0.1, z + 0.03, 0.7, 0.8, 0.1, self.glass)
        for side in (-1, 1):
            mesh.box(x + side * 0.68, y, z + 0.02, 0.35, 1.0, 0.08, self.slate)

    def _pitched_roof(self, mesh, width, depth, plaster, roof):
        rise, reach = 2.4, depth / 2
        mesh.gable(0, 0, 0, depth, rise, width - 0.1, plaster)
        slope = math.atan2(rise, reach)
        run = math.hypot(rise, reach) + 0.55
        batten = tuple(channel * 0.82 for channel in roof)
        for side in (-1, 1):
            with mesh.placed(0, rise + 0.1, 0, roll=-side * slope):
                mesh.box(side * run / 2, -0.1, 0, run, 0.24, width + 0.9, roof)
                for row in range(1, 5):
                    mesh.box(side * run * row / 5, 0.1, 0, 0.08, 0.08, width + 0.9, batten)

    def _house(self, mesh, width, depth, plaster, roof, floors):
        wall_height = 2.5 * floors
        eaves = 0.6 + wall_height
        front = depth / 2
        mesh.box(0, -2.5, 0, width + 0.2, 3.1, depth + 0.2, self.stone)
        mesh.box(0, 0.6, 0, width, wall_height, depth, plaster)
        for x in (-width / 2, width / 2):
            for z in (-front, front):
                mesh.box(x, 0.6, z, 0.24, wall_height, 0.24, self.oak)
        for floor in range(1, floors + 1):
            mesh.box(0, 0.45 + 2.5 * floor, 0, width + 0.12, 0.2, depth + 0.12, self.oak)
        with mesh.placed(0, eaves, 0, math.pi / 2):
            self._pitched_roof(mesh, width, depth, plaster, roof)
        mesh.box(0, 0, front, 1.3, 2.4, 0.3, self.oak)
        mesh.box(0, 0.1, front + 0.08, 1.0, 2.1, 0.24, self.light_wood)
        mesh.box(0, -0.4, front + 0.5, 1.6, 0.5, 0.8, self.stone)
        for floor in range(floors):
            for x in (-width * 0.32, width * 0.32):
                self._window(mesh, x, 1.3 + floor * 2.5, front + 0.02)
                mesh.box(x, 1.1 + floor * 2.5, front + 0.2, 1.1, 0.2, 0.3, self.light_wood)
        chimney_x = width * 0.3
        mesh.box(chimney_x, eaves, -0.9, 0.7, 3.2, 0.7, self.stone)
        self.chimneys.append(mesh.world_point(chimney_x, eaves + 3.3, -0.9))

    def _barrel(self, mesh, x, z):
        mesh.frustum(x, 0, z, 0.3, 0.38, 0.45, self.light_wood, 8)
        mesh.frustum(x, 0.45, z, 0.38, 0.3, 0.45, self.light_wood, 8)
        mesh.frustum(x, 0.41, z, 0.4, 0.4, 0.08, self.oak, 8)

    def _tavern(self, mesh):
        with self._on_ground(mesh, *self.tavern_spot):
            self._house(mesh, 7.2, 5.2, (0.87, 0.78, 0.60), self.rust_tile, 2)
            mesh.box(1.2, 3.3, 3.2, 0.1, 0.1, 1.3, self.oak)
            mesh.box(1.2, 2.5, 3.4, 0.08, 0.8, 0.8, (0.20, 0.50, 0.46))
            mesh.ball(1.2, 2.9, 3.4, 0.1, 0.25, 0.25, (0.95, 0.76, 0.28))
            for x, z in ((-3.1, 3.4), (-2.3, 3.3), (3.3, 3.2)):
                self._barrel(mesh, x, z)

    def _smithy(self, mesh):
        with self._on_ground(mesh, *self.smithy_spot, math.pi):
            mesh.box(0, -1.5, 0, 6, 1.56, 5, self.stone)
            mesh.box(0, 0, -2.3, 6, 3, 0.4, self.stone)
            for side in (-1, 1):
                mesh.box(side * 2.8, 0, -1.0, 0.4, 3, 2.8, self.stone)
                mesh.box(side * 2.8, 0, 2.3, 0.3, 2.8, 0.3, self.oak)
            with mesh.placed(0, 2.95, 0, pitch=0.08):
                mesh.box(0, 0, 0, 6.8, 0.25, 5.6, self.slate)
            mesh.box(-1.6, 0, -1.5, 1.6, 1.1, 1.3, self.stone)
            mesh.box(-1.6, 1.1, -1.5, 1.2, 0.15, 0.9, self.hot_iron)
            mesh.box(-1.6, 2.2, -1.6, 1.1, 3.2, 1.0, self.stone)
            self.chimneys.append(mesh.world_point(-1.6, 5.5, -1.6))
            mesh.frustum(0.6, 0, 0.8, 0.35, 0.3, 0.6, self.oak, 8)
            mesh.box(0.6, 0.6, 0.8, 0.9, 0.25, 0.35, (0.25, 0.26, 0.30))
            self._barrel(mesh, 2.1, 1.2)
            for i in range(4):
                mesh.box(0.6 + i * 0.5, 1.5, -2.05, 0.08, 1.0, 0.08, (0.68, 0.70, 0.74))

    def _watermill(self, mesh):
        with self._on_ground(mesh, *self.mill_spot, math.pi):
            self._house(mesh, 5.4, 5.0, (0.75, 0.66, 0.52), self.thatch, 2)

    def build_wheel(self, mesh):
        with mesh.placed(pitch=math.pi / 2):
            mesh.frustum(0, -1.1, 0, 0.16, 0.16, 1.8, self.oak)
        for i in range(12):
            with mesh.placed(roll=math.tau * i / 12):
                mesh.box(0, 0, 0, 0.14, 2.1, 0.14, self.light_wood)
                mesh.box(0, 1.65, 0, 0.1, 0.65, 1.1, self.oak)
                for side in (-1, 1):
                    mesh.box(0, 1.75, side * 0.5, 1.02, 0.16, 0.1, self.light_wood)

    def _windmill(self, mesh):
        with self._on_ground(mesh, *self.windmill_spot, self.windmill_yaw):
            mesh.frustum(0, -2, 0, 2.9, 2.6, 3.0, self.stone, 10)
            mesh.frustum(0, 1, 0, 2.5, 1.6, 6.6, (0.90, 0.84, 0.72), 10)
            mesh.frustum(0, 7.6, 0, 1.95, 0.1, 2.3, self.rust_tile, 10)
            mesh.box(0, 8.05, 1.2, 0.3, 0.3, 2.8, self.oak)
            mesh.box(0, 0, 2.6, 1.2, 2.2, 0.5, self.oak)
            mesh.box(0, 4.4, 1.9, 0.7, 0.9, 0.3, self.glass)

    def build_sails(self, mesh):
        mesh.ball(0, 0, 0, 0.3, 0.3, 0.3, self.oak)
        for i in range(4):
            with mesh.placed(roll=math.tau * i / 4):
                mesh.box(0, 0, 0, 0.16, 5.6, 0.16, self.oak)
                mesh.box(0.55, 1.1, 0, 0.9, 4.3, 0.06, (0.93, 0.87, 0.74))
                for rung in range(6):
                    mesh.box(0.5, 1.1 + rung * 0.84, 0.05, 1.1, 0.08, 0.08, self.light_wood)

    def _stall(self, mesh, x, z, yaw, cloth):
        with self._on_ground(mesh, x, z, yaw):
            mesh.box(0, 0.7, 0.5, 2.6, 0.15, 0.9, self.light_wood)
            mesh.box(0, 0, 0.5, 2.4, 0.7, 0.7, self.oak)
            for side in (-1, 1):
                for end in (-0.7, 1.1):
                    mesh.box(side * 1.35, 0, end, 0.1, 2.3, 0.1, self.oak)
            with mesh.placed(0, 2.3, 0.2, pitch=0.2):
                for stripe in range(6):
                    tone = cloth if stripe % 2 else (0.93, 0.88, 0.76)
                    mesh.box(-1.25 + stripe * 0.5, 0, 0, 0.5, 0.08, 2.4, tone)
            for i in range(14):
                tone = self.random.choice(((0.85, 0.42, 0.14), (0.72, 0.18, 0.14), (0.72, 0.70, 0.24)))
                mesh.ball(-1.1 + (i % 7) * 0.36, 0.95, 0.3 + (i // 7) * 0.4, 0.14, 0.14, 0.14, tone, 6, 4)

    def _well(self, mesh):
        with self._on_ground(mesh, *self.well_spot):
            mesh.frustum(0, 0, 0, 0.95, 0.9, 0.85, self.stone, 10)
            mesh.frustum(0, 0.82, 0, 0.65, 0.65, 0.05, (0.10, 0.20, 0.26), 10)
            for side in (-1, 1):
                mesh.box(side * 0.8, 0.6, 0, 0.14, 1.8, 0.14, self.oak)
            mesh.gable(0, 2.35, 0, 2.2, 0.8, 1.7, self.rust_tile)
            mesh.box(0, 1.9, 0, 1.6, 0.12, 0.12, self.light_wood)

    def _bridge(self, mesh):
        center, half = self.terrain.bridge_center, self.terrain.bridge_half_length
        width = self.terrain.bridge_half_width
        segments = 16
        for i in range(segments):
            near = center - half + 2 * half * i / segments
            far = center - half + 2 * half * (i + 1) / segments
            near_top, far_top = (float(self.terrain.bridge_deck(z)) for z in (near, far))
            near_low, far_low = (self._arch_underside(z - center) for z in (near, far))
            tone = self.stone if i % 2 else self.warm_stone
            self._bridge_slab(mesh, width, near, far, near_low, far_low, near_top, far_top, tone)
            for side in (-1, 1):
                with mesh.placed(side * (width + 0.1)):
                    self._bridge_slab(mesh, 0.2, near, far, near_top - 0.3, far_top - 0.3,
                                      near_top + 0.75, far_top + 0.75, tone)

    def _arch_underside(self, offset):
        opening = 4.2
        if abs(offset) >= opening:
            return -3.2
        return -2.0 + 2.7 * math.sqrt(1.0 - (offset / opening) ** 2)

    def _bridge_slab(self, mesh, half_width, near, far, near_low, far_low, near_top, far_top, tone):
        points = [(side * half_width, y, z) for side in (-1, 1)
                  for y, z in ((near_low, near), (near_top, near), (far_top, far), (far_low, far))]
        mesh.solid(points, [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4),
                            (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], tone)

    def _pasture(self, mesh):
        left, right, near, far = 37, 51, 14, 25
        corners = ((left, near), (right, near), (right, far), (left, far))
        for start, end in zip(corners, corners[1:] + corners[:1]):
            self._fence(mesh, start, end)
        wool, hide = (0.93, 0.90, 0.83), (0.22, 0.19, 0.18)
        for _ in range(9):
            x, z = self.random.uniform(left + 1, right - 1), self.random.uniform(near + 1, far - 1)
            with self._on_ground(mesh, x, z, self.random.uniform(0, math.tau)):
                mesh.ball(0, 0.75, 0, 0.42, 0.4, 0.62, wool)
                mesh.ball(0, 0.85, 0.68, 0.17, 0.2, 0.25, hide, 6, 4)
                for side in (-0.2, 0.2):
                    for end in (-0.35, 0.35):
                        mesh.box(side, 0, end, 0.1, 0.5, 0.1, hide)

    def _fence(self, mesh, start, end):
        dx, dz = end[0] - start[0], end[1] - start[1]
        length = math.hypot(dx, dz)
        posts = round(length / 2)
        for i in range(posts):
            with self._on_ground(mesh, start[0] + dx * i / posts, start[1] + dz * i / posts):
                mesh.box(0, -0.3, 0, 0.15, 1.4, 0.15, self.oak)
        with self._on_ground(mesh, start[0] + dx / 2, start[1] + dz / 2, math.atan2(-dz, dx)):
            for height in (0.5, 0.9):
                mesh.box(0, height, 0, length, 0.1, 0.08, self.light_wood)

    def _occupied(self, x, z):
        buildings = [(house[0], house[1], 5.0) for house in self.houses]
        buildings += [(*self.tavern_spot, 5.8), (*self.smithy_spot, 5.0), (*self.mill_spot, 5.5),
                      (*self.windmill_spot, 7.0), (*self.terrain.castle_center, 17.0),
                      (*self.terrain.square_center, 9.0)]
        in_pasture = 35 < x < 53 and 12 < z < 27
        return (in_pasture
                or any(math.hypot(x - bx, z - bz) < radius for bx, bz, radius in buildings)
                or self.terrain.road_distance(x, z) < 3.6
                or self.terrain.river_distance(x, z) < 7.5)

    def _plant_trees(self, mesh):
        for _ in range(5000):
            if len(self.trees) == self.tree_target:
                break
            x, z = self.random.uniform(-82, 82), self.random.uniform(-82, 82)
            if self._occupied(x, z) or any(math.hypot(x - tx, z - tz) < 2.6 for tx, tz in self.trees):
                continue
            self.trees.append((x, z))
            with self._on_ground(mesh, x, z, self.random.uniform(0, math.tau)):
                if math.hypot(x, z) > 52 and self.random.random() < 0.6:
                    self._pine(mesh)
                else:
                    self._autumn_tree(mesh)

    def _pine(self, mesh):
        size = self.random.uniform(0.8, 1.4)
        mesh.frustum(0, -0.5, 0, 0.25 * size, 0.2 * size, 1.8 * size, self.oak, 6)
        for tier in range(3):
            tone = (0.14 + tier * 0.03, 0.32 + tier * 0.04, 0.26)
            mesh.frustum(0, (1.0 + tier * 1.3) * size, 0, (1.7 - tier * 0.45) * size, 0.05,
                         2.2 * size, tone, 7)

    def _autumn_tree(self, mesh):
        size = self.random.uniform(0.8, 1.3)
        tone = self.random.choice(((0.82, 0.42, 0.12), (0.86, 0.62, 0.16), (0.66, 0.24, 0.14), (0.55, 0.55, 0.20)))
        mesh.frustum(0, -0.5, 0, 0.3 * size, 0.16 * size, 2.9 * size, self.oak, 6)
        for _ in range(4):
            shade = self.random.uniform(0.85, 1.1)
            mesh.ball(self.random.uniform(-0.8, 0.8) * size, self.random.uniform(2.6, 3.9) * size,
                      self.random.uniform(-0.8, 0.8) * size, 1.2 * size, size, 1.2 * size,
                      tuple(channel * shade for channel in tone), 7, 4)
