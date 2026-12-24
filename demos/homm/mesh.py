import math
from contextlib import contextmanager

import numpy as np


def rotation_y(yaw):
    c, s = math.cos(yaw), math.sin(yaw)
    return np.array([[c, 0, s, 0], [0, 1, 0, 0], [-s, 0, c, 0], [0, 0, 0, 1]], dtype=float)


def rotation_x(angle):
    c, s = math.cos(angle), math.sin(angle)
    return np.array([[1, 0, 0, 0], [0, c, -s, 0], [0, s, c, 0], [0, 0, 0, 1]], dtype=float)


def rotation_z(angle):
    c, s = math.cos(angle), math.sin(angle)
    return np.array([[c, -s, 0, 0], [s, c, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]], dtype=float)


def translation(x, y, z):
    matrix = np.eye(4)
    matrix[:3, 3] = x, y, z
    return matrix


class Mesh:
    def __init__(self):
        self.matrix = np.eye(4)
        self.triangle_batches = []
        self.color_batches = []

    @contextmanager
    def placed(self, x=0.0, y=0.0, z=0.0, yaw=0.0, pitch=0.0, roll=0.0):
        outer_matrix = self.matrix
        self.matrix = (outer_matrix @ translation(x, y, z) @ rotation_y(yaw)
                       @ rotation_x(pitch) @ rotation_z(roll))
        try:
            yield self
        finally:
            self.matrix = outer_matrix

    def world_point(self, x, y, z):
        return (self.matrix @ np.array([x, y, z, 1.0]))[:3]

    def add_triangles(self, triangles, colors):
        self.triangle_batches.append(np.asarray(triangles, dtype=float).reshape(-1, 3, 3))
        self.color_batches.append(np.asarray(colors, dtype=float).reshape(-1, 3))

    def solid(self, points, faces, color):
        world = np.asarray(points, dtype=float) @ self.matrix[:3, :3].T + self.matrix[:3, 3]
        triangles = np.array([world[[face[0], face[i], face[i + 1]]]
                              for face in faces for i in range(1, len(face) - 1)])
        normals = np.cross(triangles[:, 1] - triangles[:, 0], triangles[:, 2] - triangles[:, 0])
        solid_faces = (normals * normals).sum(axis=1) > 1e-14
        triangles, normals = triangles[solid_faces], normals[solid_faces]
        outward = triangles.mean(axis=1) - world.mean(axis=0)
        inverted = (normals * outward).sum(axis=1) < 0
        triangles[inverted] = triangles[inverted][:, ::-1]
        self.add_triangles(triangles, np.tile(color, (len(triangles), 1)))

    def box(self, x, y, z, width, height, depth, color):
        w, d = width / 2, depth / 2
        points = [(x + side * w, y + level * height, z + end * d)
                  for level in (0, 1) for side, end in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        self.solid(points, [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4),
                            (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], color)

    def frustum(self, x, y, z, bottom_radius, top_radius, height, color, sides=8):
        angles = [math.tau * (i + 0.5) / sides for i in range(sides)]
        points = [(x + radius * math.cos(angle), y + level, z + radius * math.sin(angle))
                  for radius, level in ((bottom_radius, 0), (top_radius, height)) for angle in angles]
        faces = [tuple(range(sides)), tuple(range(sides, 2 * sides))]
        faces += [(i, (i + 1) % sides, sides + (i + 1) % sides, sides + i) for i in range(sides)]
        self.solid(points, faces, color)

    def wedge(self, triangle_xy, near, far, color):
        points = [(x, y, z) for z in (near, far) for x, y in triangle_xy]
        self.solid(points, [(0, 1, 2), (3, 4, 5), (0, 1, 4, 3), (1, 2, 5, 4), (2, 0, 3, 5)], color)

    def gable(self, x, y, z, width, height, depth, color):
        profile = [(x - width / 2, y), (x + width / 2, y), (x, y + height)]
        self.wedge(profile, z - depth / 2, z + depth / 2, color)

    def ball(self, x, y, z, radius_x, radius_y, radius_z, color, sides=8, rings=5):
        points, faces = [], []
        for ring in range(rings + 1):
            polar = math.pi * ring / rings
            for side in range(sides):
                angle = math.tau * side / sides
                points.append((x + radius_x * math.sin(polar) * math.cos(angle),
                               y + radius_y * math.cos(polar),
                               z + radius_z * math.sin(polar) * math.sin(angle)))
        for ring in range(rings):
            for side in range(sides):
                following = (side + 1) % sides
                faces.append((ring * sides + side, ring * sides + following,
                              (ring + 1) * sides + following, (ring + 1) * sides + side))
        self.solid(points, faces, color)

    def triangles(self):
        return np.concatenate(self.triangle_batches)

    def vertex_arrays(self):
        triangles = self.triangles()
        normals = np.cross(triangles[:, 1] - triangles[:, 0], triangles[:, 2] - triangles[:, 0])
        normals /= np.maximum(np.linalg.norm(normals, axis=1, keepdims=True), 1e-12)
        colors = np.clip(np.concatenate(self.color_batches), 0.0, 1.0)
        return (np.ascontiguousarray(triangles.reshape(-1, 3), dtype=np.float32),
                np.repeat(normals, 3, axis=0).astype(np.float32),
                np.repeat(colors, 3, axis=0).astype(np.float32))
