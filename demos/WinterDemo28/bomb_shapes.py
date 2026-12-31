import math

import numpy


def polar_around(points, azimuth):
    toward_center = points[..., 0] * math.cos(azimuth) + points[..., 2] * math.sin(azimuth)
    sideways = points[..., 2] * math.cos(azimuth) - points[..., 0] * math.sin(azimuth)
    return numpy.arccos(numpy.clip(toward_center, -1.0, 1.0)), numpy.arctan2(points[..., 1], sideways)


def sphere_points(polar_angle, azimuth):
    return numpy.stack((numpy.sin(polar_angle) * numpy.cos(azimuth), numpy.cos(polar_angle),
                        numpy.sin(polar_angle) * numpy.sin(azimuth)), axis=-1)


def normalized(vectors):
    return vectors / numpy.maximum(numpy.linalg.norm(vectors, axis=-1, keepdims=True), 1e-12)


def grid_mesh(points, normals):
    rows, columns = points.shape[:2]
    down, around = numpy.meshgrid(numpy.linspace(0.0, 1.0, rows), numpy.linspace(0.0, 1.0, columns), indexing="ij")
    first = (numpy.arange(rows - 1)[:, None] * columns + numpy.arange(columns - 1)[None, :]).ravel()
    indices = numpy.stack((first, first + 1, first + columns, first + 1, first + columns + 1, first + columns), axis=1)
    return (points.reshape(-1, 3).astype(numpy.float32), normals.reshape(-1, 3).astype(numpy.float32),
            numpy.stack((around, down), axis=-1).reshape(-1, 2).astype(numpy.float32),
            indices.ravel().astype(numpy.uint32))


def join_meshes(meshes):
    offsets = numpy.cumsum([0] + [len(mesh[0]) for mesh in meshes[:-1]])
    positions, normals, map_points = (numpy.concatenate([mesh[column] for mesh in meshes]) for column in range(3))
    indices = numpy.concatenate([mesh[3] + offset for mesh, offset in zip(meshes, offsets)]).astype(numpy.uint32)
    return positions, normals, map_points, indices


def smooth_curve(control_points, steps_per_span):
    controls = numpy.array(control_points, dtype=float)
    padded = numpy.concatenate((2.0 * controls[:1] - controls[1:2], controls, 2.0 * controls[-1:] - controls[-2:-1]))
    step = (numpy.arange(steps_per_span) / steps_per_span)[:, None]
    spans = []
    for before, start, end, after in zip(padded, padded[1:], padded[2:], padded[3:]):
        spans.append(0.5 * (2.0 * start + (end - before) * step
                            + (2.0 * before - 5.0 * start + 4.0 * end - after) * step ** 2
                            + (3.0 * start - before - 3.0 * end + after) * step ** 3))
    return numpy.concatenate(spans + [controls[-1:]])


def lathe_mesh(profile, columns, flute_count=0, flute_depth=0.0, fluted_heights=(0.0, 0.0)):
    azimuth = numpy.linspace(0.0, math.tau, columns, endpoint=False)
    heights = numpy.repeat(profile[:, 1:2], columns, axis=1)
    lowest, highest = fluted_heights
    fluted = numpy.zeros_like(heights)
    if flute_count:
        fluted = numpy.sin(math.pi * numpy.clip((heights - lowest) / (highest - lowest), 0.0, 1.0)) ** 0.5
    radii = numpy.maximum(profile[:, 0:1], 1e-4) * (1.0 + flute_depth * fluted * numpy.cos(flute_count * azimuth))
    points = numpy.stack((radii * numpy.cos(azimuth), heights, radii * numpy.sin(azimuth)), axis=-1)
    around = numpy.roll(points, -1, axis=1) - numpy.roll(points, 1, axis=1)
    down = numpy.gradient(points, axis=0)
    normals = normalized(numpy.cross(around, down))
    return grid_mesh(numpy.concatenate((points, points[:, :1]), axis=1),
                     numpy.concatenate((normals, normals[:, :1]), axis=1))


def wire_mesh(path, plane_normal, thickness, sides):
    path = numpy.array(path, dtype=float)
    tangents = normalized(numpy.gradient(path, axis=0))
    sideways = numpy.broadcast_to(numpy.array(plane_normal, dtype=float), path.shape)
    outward = numpy.cross(tangents, sideways)
    turn = numpy.linspace(0.0, math.tau, sides + 1)[None, :, None]
    normals = sideways[:, None, :] * numpy.cos(turn) + outward[:, None, :] * numpy.sin(turn)
    radii = numpy.full(len(path), thickness)
    radii[0] = radii[-1] = 0.0
    return grid_mesh(path[:, None, :] + normals * radii[:, None, None], normals)


class GlassShape:
    def __init__(self):
        self.bowl_azimuths = tuple(math.radians(degrees) for degrees in (90.0, 210.0, 330.0))
        self.bowl_reach = 0.54
        self.bowl_depth = 0.30
        self.ray_count = 12
        self.ray_depth = 0.012
        self.slope_step = 0.002

    def _surface(self, polar_angle, azimuth):
        points = sphere_points(polar_angle, azimuth)
        radius = numpy.ones(points.shape[:-1])
        for bowl_azimuth in self.bowl_azimuths:
            angle, turn = polar_around(points, bowl_azimuth)
            reach = numpy.clip(angle / self.bowl_reach, 0.0, 1.0)
            radius -= self.bowl_depth * (1.0 - reach ** 2) ** 2
            rays = numpy.sin(math.pi * reach) ** 2
            radius += self.ray_depth * rays * numpy.cos(self.ray_count * turn)
        return points * radius[..., None]

    def mesh(self, rows, columns):
        polar_angle, azimuth = numpy.meshgrid(numpy.linspace(0.0, math.pi, rows + 1),
                                              numpy.linspace(0.0, math.tau, columns + 1), indexing="ij")
        off_pole = numpy.clip(polar_angle, 2.0 * self.slope_step, math.pi - 2.0 * self.slope_step)
        around = (self._surface(off_pole, azimuth + self.slope_step)
                  - self._surface(off_pole, azimuth - self.slope_step))
        down = (self._surface(off_pole + self.slope_step, azimuth)
                - self._surface(off_pole - self.slope_step, azimuth))
        return grid_mesh(self._surface(polar_angle, azimuth), normalized(numpy.cross(around, down)))


class FittingsShape:
    def __init__(self):
        self.cap_profile = ((0.0, 1.205), (0.08, 1.203), (0.16, 1.192), (0.195, 1.172), (0.208, 1.14), (0.21, 1.07),
                            (0.214, 1.02), (0.236, 1.004), (0.252, 0.988), (0.25, 0.968), (0.238, 0.955))
        self.cap_flutes = 28
        self.cap_flute_depth = 0.045
        self.fluted_heights = (1.01, 1.175)
        self.finial_profile = ((0.0, -0.95), (0.105, -0.972), (0.122, -1.0), (0.096, -1.026), (0.046, -1.042),
                               (0.044, -1.056), (0.074, -1.084), (0.084, -1.118), (0.066, -1.156), (0.034, -1.198),
                               (0.013, -1.245), (0.0, -1.262))
        self.finial_flutes = 10
        self.finial_flute_depth = 0.05
        self.finial_fluted_heights = (-1.24, -1.06)
        self.loop_center = 1.29
        self.loop_radius = 0.12
        self.loop_thickness = 0.018
        self.hook_thickness = 0.014
        self.lower_curl_radius = 0.09
        self.upper_curl_radius = 0.16
        self.stem_height = 0.42
        self.loop_top = self.loop_center + self.loop_radius
        self.lower_curl_center = self.loop_top - self.loop_thickness - self.hook_thickness + self.lower_curl_radius
        self.upper_curl_center = self.lower_curl_center + self.stem_height
        self.hang_height = self.upper_curl_center + self.upper_curl_radius - self.hook_thickness

    def cap_mesh(self):
        cap = lathe_mesh(smooth_curve(self.cap_profile, 4), 168, self.cap_flutes, self.cap_flute_depth,
                         self.fluted_heights)
        finial = lathe_mesh(smooth_curve(self.finial_profile, 4), 80, self.finial_flutes, self.finial_flute_depth,
                            self.finial_fluted_heights)
        turn = numpy.linspace(-0.5 * math.pi, 1.5 * math.pi, 97)
        loop_path = numpy.stack((self.loop_radius * numpy.cos(turn),
                                 self.loop_center + self.loop_radius * numpy.sin(turn), numpy.zeros_like(turn)), axis=1)
        return join_meshes((cap, finial, wire_mesh(loop_path, (0.0, 0.0, 1.0), self.loop_thickness, 16)))

    def _curl(self, center, radius, start_degrees, end_degrees):
        turn = numpy.radians(numpy.linspace(start_degrees, end_degrees, 49))
        return numpy.stack((numpy.zeros_like(turn), center + radius * numpy.sin(turn), radius * numpy.cos(turn)), axis=1)

    def _stem(self):
        climb = numpy.linspace(0.0, 1.0, 34)[1:-1]
        crossing = climb * climb * (3.0 - 2.0 * climb)
        depth = -self.lower_curl_radius + (self.lower_curl_radius + self.upper_curl_radius) * crossing
        return numpy.stack((numpy.zeros_like(climb), self.lower_curl_center + self.stem_height * climb, depth), axis=1)

    def hook_mesh(self):
        path = numpy.concatenate((self._curl(self.lower_curl_center, self.lower_curl_radius, 390.0, 180.0),
                                  self._stem(),
                                  self._curl(self.upper_curl_center, self.upper_curl_radius, 0.0, 205.0)))
        return wire_mesh(path, (1.0, 0.0, 0.0), self.hook_thickness, 14)
