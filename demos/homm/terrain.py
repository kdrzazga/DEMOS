import numpy as np


def smoothstep(low, high, value):
    t = np.clip((value - low) / (high - low), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def distance_to_segment(x, z, start, end):
    dx, dz = end[0] - start[0], end[1] - start[1]
    t = np.clip(((x - start[0]) * dx + (z - start[1]) * dz) / (dx * dx + dz * dz), 0.0, 1.0)
    return np.hypot(x - start[0] - t * dx, z - start[1] - t * dz)


def grid_triangles(points):
    first = np.stack((points[:-1, :-1], points[1:, :-1], points[:-1, 1:]), axis=2)
    second = np.stack((points[:-1, 1:], points[1:, :-1], points[1:, 1:]), axis=2)
    return np.stack((first, second), axis=2).reshape(-1, 3, 3)


class Terrain:
    def __init__(self):
        self.half_size = 95
        self.cell = 1.0
        self.castle_center = (0.0, -20.0)
        self.castle_height = 7.0
        self.plateau_radius = 14.0
        self.hill_radius = 34.0
        self.water_level = -1.3
        self.bridge_center = 36.0
        self.bridge_half_length = 8.0
        self.bridge_half_width = 2.0
        self.square_center = (0.0, 20.0)
        self.square_radius = 6.5
        self.roads = [((0, -18), (0, 75)), ((-34, 20), (0, 20)), ((0, 20), (34, 18)), ((34, 18), (34, 10))]
        self.grass = np.array((0.45, 0.50, 0.20))
        self.dry_grass = np.array((0.64, 0.52, 0.22))
        self.road = np.array((0.60, 0.47, 0.32))
        self.cobble = np.array((0.58, 0.54, 0.49))
        self.bank = np.array((0.50, 0.40, 0.26))
        self.heather = np.array((0.47, 0.35, 0.42))

    def river_center(self, x):
        return 36.0 + 4.0 * np.sin(np.asarray(x) * 0.07)

    def river_distance(self, x, z):
        return np.abs(z - self.river_center(x))

    def road_distance(self, x, z):
        return np.minimum.reduce([distance_to_segment(x, z, *road) for road in self.roads])

    def height(self, x, z):
        x, z = np.asarray(x, dtype=float), np.asarray(z, dtype=float)
        hill = np.hypot(x - self.castle_center[0], z - self.castle_center[1])
        ground = self.castle_height * (1.0 - smoothstep(self.plateau_radius, self.hill_radius, hill))
        river = self.river_distance(x, z)
        ridge = 13.0 + 5.0 * np.sin(x * 0.11 + 1.0) * np.cos(z * 0.09) + 3.0 * np.sin(x * 0.23 + z * 0.17)
        ground = ground + ridge * smoothstep(56, 88, np.hypot(x, z)) * smoothstep(8, 34, river)
        return ground - 3.0 * (1.0 - smoothstep(3.0, 6.5, river))

    def bridge_deck(self, z):
        offset = (np.asarray(z, dtype=float) - self.bridge_center) / self.bridge_half_length
        return 0.05 + 1.3 * (1.0 - np.clip(offset * offset, 0.0, 1.0))

    def walking_height(self, x, z):
        on_bridge = (abs(x) <= self.bridge_half_width
                     and abs(z - self.bridge_center) <= self.bridge_half_length)
        return float(self.bridge_deck(z) if on_bridge else self.height(x, z))

    def surface_colors(self, x, z, generator):
        patches = 0.5 + 0.5 * np.sin(x * 0.19 + np.sin(z * 0.13) * 2.0) * np.cos(z * 0.21)
        colors = self.grass + (self.dry_grass - self.grass) * patches[:, None]

        def blend(target, amount):
            colors[:] += (target - colors) * np.asarray(amount)[:, None]

        blend(self.heather, smoothstep(58, 82, np.hypot(x, z)))
        blend(self.road, 1.0 - smoothstep(1.4, 2.4, self.road_distance(x, z)))
        blend(self.bank, 1.0 - smoothstep(4.5, 7.0, self.river_distance(x, z)))
        square = np.hypot(x - self.square_center[0], z - self.square_center[1])
        blend(self.cobble, 1.0 - smoothstep(self.square_radius - 0.7, self.square_radius + 0.3, square))
        courtyard = np.hypot(x - self.castle_center[0], z - self.castle_center[1])
        blend(self.cobble, 1.0 - smoothstep(10.5, 12.0, courtyard))
        return colors * generator.uniform(0.93, 1.06, (len(x), 1))

    def _sample_surfaces(self, triangles, spacing):
        edges = np.linalg.norm(triangles - np.roll(triangles, 1, axis=1), axis=2).max(axis=1)
        steps = (edges / spacing).astype(int) + 2
        samples = []
        for count in np.unique(steps):
            u, v = np.meshgrid(np.linspace(0, 1, count), np.linspace(0, 1, count))
            inside = u + v <= 1.0001
            weights = np.stack((1 - u[inside] - v[inside], u[inside], v[inside]), axis=1)
            samples.append(np.einsum("sc,tcd->tsd", weights, triangles[steps == count]).reshape(-1, 3))
        return np.concatenate(samples)

    def cast_shadows(self, occluders, sun_direction):
        points = self._sample_surfaces(occluders, 0.35)
        slant_x, slant_z = sun_direction[0] / sun_direction[1], sun_direction[2] / sun_direction[1]
        landing_x, landing_z = points[:, 0], points[:, 2]
        for _ in range(5):
            drop = np.maximum(points[:, 1] - self.height(landing_x, landing_z), 0.0)
            landing_x = points[:, 0] - slant_x * drop
            landing_z = points[:, 2] - slant_z * drop
        size = int(2 * self.half_size / self.cell)
        column = np.floor((landing_x + self.half_size) / self.cell).astype(int)
        row = np.floor((landing_z + self.half_size) / self.cell).astype(int)
        visible = (column >= 0) & (column < size) & (row >= 0) & (row < size)
        hits = np.bincount(row[visible] * size + column[visible], minlength=size * size)
        return np.clip(hits / 6.0, 0.0, 1.0)

    def build(self, mesh, occluders, sun_direction):
        generator = np.random.default_rng(7)
        axis = np.linspace(-self.half_size, self.half_size, int(2 * self.half_size / self.cell) + 1)
        x, z = np.meshgrid(axis, axis)
        triangles = grid_triangles(np.stack((x, self.height(x, z), z), axis=-1))
        middle = triangles.mean(axis=1)
        colors = self.surface_colors(middle[:, 0], middle[:, 2], generator)
        shadow = np.repeat(self.cast_shadows(occluders, sun_direction), 2)
        mesh.add_triangles(triangles, colors * (1.0 - 0.45 * shadow)[:, None])

    def water_triangles(self):
        x = np.linspace(-self.half_size, self.half_size, 96)
        across = np.linspace(-6.4, 6.4, 7)
        grid_x, grid_across = np.meshgrid(x, across)
        return grid_triangles(np.stack((grid_x, np.full_like(grid_x, self.water_level),
                                        self.river_center(grid_x) + grid_across), axis=-1))
