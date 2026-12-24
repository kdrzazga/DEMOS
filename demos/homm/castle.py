import math
import random


class Castle:
    def __init__(self, terrain):
        self.terrain = terrain
        self.random = random.Random(11)
        self.ring_radius = 12.0
        self.wall_height = 4.6
        self.wall_thickness = 1.6
        self.sandstone = (0.80, 0.64, 0.43)
        self.pale_stone = (0.88, 0.75, 0.55)
        self.dark_stone = (0.60, 0.46, 0.32)
        self.copper = (0.22, 0.56, 0.49)
        self.dark_copper = (0.16, 0.43, 0.40)
        self.oak = (0.34, 0.21, 0.12)
        self.iron = (0.20, 0.20, 0.23)
        self.glass = (0.98, 0.80, 0.38)
        self.flame = (1.0, 0.62, 0.18)
        self.flag_points = []
        self.patrols = []

    def build(self, mesh):
        x, z = self.terrain.castle_center
        with mesh.placed(x, self.terrain.castle_height, z):
            self._curtain_wall(mesh)
            self._gatehouse(mesh)
            self._keep(mesh)
            self._great_hall(mesh)
            self._chapel(mesh)

    def _masonry(self, mesh, width, height, depth, count):
        for _ in range(count):
            tone = self.random.choice((self.pale_stone, self.dark_stone))
            y = self.random.uniform(0.2, height - 0.6)
            side = self.random.choice((-1, 1))
            if self.random.random() < width / (width + depth):
                x = self.random.uniform(-width / 2 + 0.5, width / 2 - 0.5)
                mesh.box(x, y, side * depth / 2, 0.7, 0.3, 0.06, tone)
            else:
                z = self.random.uniform(-depth / 2 + 0.5, depth / 2 - 0.5)
                mesh.box(side * width / 2, y, z, 0.06, 0.3, 0.7, tone)

    def _wall(self, mesh, start, end):
        dx, dz = end[0] - start[0], end[1] - start[1]
        length = math.hypot(dx, dz)
        with mesh.placed((start[0] + end[0]) / 2, 0, (start[1] + end[1]) / 2, math.atan2(-dz, dx)):
            mesh.box(0, -2, 0, length, self.wall_height + 2, self.wall_thickness, self.sandstone)
            mesh.box(0, -2, 0, length, 2.6, self.wall_thickness + 0.5, self.dark_stone)
            self._masonry(mesh, length, self.wall_height, self.wall_thickness, int(length * 2))
            edge = self.wall_thickness / 2 - 0.12
            count = int(length / 1.1)
            for side in (-1, 1):
                mesh.box(0, self.wall_height, side * edge, length, 0.45, 0.25, self.pale_stone)
                for i in range(count):
                    x = (i + 0.5) * length / count - length / 2
                    mesh.box(x, self.wall_height + 0.45, side * edge, 0.55, 0.5, 0.25, self.pale_stone)
            if length > 8:
                reach = length / 2 - 2.6
                self.patrols.append((mesh.world_point(-reach, self.wall_height, 0),
                                     mesh.world_point(reach, self.wall_height, 0)))

    def _round_tower(self, mesh, x, z, radius, height, roof_height, base=-2.0):
        mesh.frustum(x, base, z, radius * 1.15, radius, height - base, self.sandstone, 10)
        mesh.frustum(x, height - 0.2, z, radius, radius * 1.22, 0.6, self.pale_stone, 10)
        mesh.frustum(x, height + 0.4, z, radius * 1.22, radius * 1.22, 0.8, self.sandstone, 10)
        mesh.frustum(x, height + 1.2, z, radius * 1.45, radius * 0.75, roof_height * 0.4, self.copper, 10)
        mesh.frustum(x, height + 1.2 + roof_height * 0.4, z, radius * 0.75, 0.04, roof_height * 0.6,
                     self.dark_copper, 10)
        floor = max(base, 0)
        for i in range(5):
            with mesh.placed(x, 0, z, math.tau * i / 5 + 0.3):
                mesh.box(0, floor + (height - floor) * 0.6, radius * 1.02, 0.22, 0.9, 0.25, self.iron)
        top = height + 1.2 + roof_height
        mesh.box(x, top - 0.2, z, 0.08, 1.5, 0.08, self.oak)
        self.flag_points.append(mesh.world_point(x, top + 1.2, z))

    def _curtain_wall(self, mesh):
        corners = [(self.ring_radius * math.cos(math.radians(60 * i)),
                    self.ring_radius * math.sin(math.radians(60 * i))) for i in range(6)]
        for i in range(6):
            if i == 1:
                self._wall(mesh, corners[1], (2.6, corners[1][1]))
                self._wall(mesh, (-2.6, corners[2][1]), corners[2])
            else:
                self._wall(mesh, corners[i], corners[(i + 1) % 6])
        for i, (x, z) in enumerate(corners):
            self._round_tower(mesh, x, z, 1.8, 6.6 + (i % 3) * 0.8, 4.2)

    def _gatehouse(self, mesh):
        z = self.ring_radius * math.sin(math.radians(60))
        for side in (-1, 1):
            mesh.box(side * 2.7, -2, z, 2.2, 9.2, 3.4, self.pale_stone)
            mesh.gable(side * 2.7, 7.2, z, 2.7, 2.4, 3.9, self.copper)
            mesh.box(side * 2.7, 4.6, z + 1.72, 0.4, 1.1, 0.08, self.glass)
            mesh.box(side * 2.0, 2.4, z + 1.95, 0.1, 0.5, 0.5, self.oak)
            mesh.frustum(side * 2.0, 2.8, z + 2.1, 0.08, 0.2, 0.35, self.flame, 6)
            mesh.wedge([(side * 1.65, 2.4), (side * 1.65, 3.7), (side * 0.5, 3.7)],
                       z - 1.2, z + 1.2, self.sandstone)
        mesh.box(0, 3.6, z, 3.4, 2.2, 2.6, self.sandstone)
        mesh.box(0, 5.8, z, 3.4, 0.4, 3.0, self.pale_stone)
        for i in range(5):
            mesh.box(-1.2 + i * 0.6, 2.7, z + 0.5, 0.1, 1.0, 0.1, self.iron)
        mesh.box(0, 3.0, z + 0.5, 3.0, 0.1, 0.1, self.iron)

    def _keep(self, mesh):
        with mesh.placed(0, 0, -3.4):
            mesh.box(0, -1, 0, 7.6, 2.2, 7.6, self.dark_stone)
            mesh.box(0, 0, 0, 7, 10, 7, self.sandstone)
            self._masonry(mesh, 7, 10, 7, 90)
            mesh.box(0, 6.2, 0, 7.3, 0.3, 7.3, self.pale_stone)
            mesh.box(0, 10, 0, 7.8, 0.7, 7.8, self.pale_stone)
            mesh.gable(0, 10.7, 0, 6.4, 5.0, 6.0, self.copper)
            for side in (-1, 1):
                for step in range(6):
                    mesh.box(0, 10.7 + step * 0.95, side * 3.1, 6.6 - step * 1.15, 0.95, 0.5, self.pale_stone)
                for end in (-1, 1):
                    self._round_tower(mesh, side * 3.5, end * 3.5, 0.95, 11.6, 3.6, base=7.0)
                    mesh.frustum(side * 3.5, 5.6, end * 3.5, 0.1, 1.09, 1.4, self.dark_stone, 10)
            for quarter in range(4):
                with mesh.placed(yaw=quarter * math.pi / 2):
                    for x in (-1.8, 0, 1.8):
                        mesh.box(x, 7.2, 3.5, 0.75, 1.7, 0.12, self.pale_stone)
                        mesh.box(x, 7.35, 3.54, 0.45, 1.4, 0.14, self.glass)
                    for x in (-1.8, 1.8):
                        mesh.box(x, 3.6, 3.54, 0.35, 1.2, 0.14, self.glass)
            mesh.box(0, 0, 3.6, 2.2, 3.2, 0.3, self.pale_stone)
            mesh.box(0, 0, 3.7, 1.5, 2.6, 0.3, self.oak)
            for step in range(3):
                mesh.box(0, 0, 4.0 + step * 0.35, 2.6, 0.6 - step * 0.2, 0.36, self.dark_stone)

    def _great_hall(self, mesh):
        with mesh.placed(-6.6, 0, -0.5):
            mesh.box(0, 0, 0, 3.4, 3.4, 7, self.pale_stone)
            mesh.gable(0, 3.4, 0, 4.1, 2.6, 7.5, self.copper)
            for z in (-2.2, 0, 2.2):
                mesh.box(1.72, 1.2, z, 0.08, 1.4, 0.6, self.glass)
                mesh.box(1.85, 0, z + 1.1, 0.4, 2.6, 0.4, self.dark_stone)
            mesh.box(0, 0, 3.55, 1.2, 2.2, 0.12, self.oak)

    def _chapel(self, mesh):
        with mesh.placed(6.6, 0, -0.5):
            mesh.box(0, 0, -0.6, 3.2, 3.6, 5.4, self.pale_stone)
            mesh.gable(0, 3.6, -0.6, 3.8, 3.0, 5.8, self.dark_copper)
            mesh.box(0, 0, 2.8, 2.0, 6.4, 2.0, self.sandstone)
            mesh.frustum(0, 6.4, 2.8, 1.5, 0.04, 5.0, self.copper, 4)
            mesh.box(0, 4.6, 3.8, 0.7, 1.1, 0.08, self.iron)
            mesh.box(0, 0, 3.82, 0.9, 2.0, 0.1, self.oak)
            for z in (-2.4, -0.8, 0.8):
                mesh.box(-1.62, 1.3, z, 0.08, 1.6, 0.5, self.glass)
