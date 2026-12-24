import os
import sys
from contextlib import contextmanager

import numpy as np

from demos.homm.mesh import Mesh
from demos.homm.town import Town


class PlacedCollector:
    def __init__(self):
        self.mesh = Mesh()

    @contextmanager
    def place(self, x=0.0, y=0.0, z=0.0, yaw=0.0, pitch=0.0, roll=0.0, scale=1.0):
        with self.mesh.placed(x, y, z, yaw, pitch, roll):
            self.mesh.matrix = self.mesh.matrix @ np.diag((scale, scale, scale, 1.0))
            yield

    def collect(self, part):
        matrix = self.mesh.matrix
        for triangles, colors in zip(part.triangle_batches, part.color_batches):
            self.mesh.add_triangles(triangles @ matrix[:3, :3].T + matrix[:3, 3], colors)


def merge_town(town):
    collector = PlacedCollector()
    collector.collect(town.ground)
    collector.collect(town.buildings)
    for part in town.moving_parts(collector.place):
        collector.collect(part)
    water = town.terrain.water_triangles()
    collector.mesh.add_triangles(water, np.tile(town.water_color, (len(water), 1)))
    return collector.mesh


def write_ply(mesh, path):
    vertices, _, colors = mesh.vertex_arrays()
    z_up = np.stack((vertices[:, 0], -vertices[:, 2], vertices[:, 1]), axis=1)
    vertex_records = np.empty(len(vertices), dtype=[("position", "<f4", 3), ("color", "u1", 3)])
    vertex_records["position"] = z_up
    vertex_records["color"] = np.round(colors * 255)
    face_records = np.empty(len(vertices) // 3, dtype=[("count", "u1"), ("indices", "<i4", 3)])
    face_records["count"] = 3
    face_records["indices"] = np.arange(len(vertices)).reshape(-1, 3)
    header = ("ply\nformat binary_little_endian 1.0\n"
              f"element vertex {len(vertex_records)}\n"
              "property float x\nproperty float y\nproperty float z\n"
              "property uchar red\nproperty uchar green\nproperty uchar blue\n"
              f"element face {len(face_records)}\n"
              "property list uchar int vertex_indices\nend_header\n")
    with open(path, "wb") as file:
        file.write(header.encode("ascii"))
        file.write(vertex_records.tobytes())
        file.write(face_records.tobytes())


if __name__ == "__main__":
    default_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "copperhollow.ply")
    output_path = sys.argv[1] if len(sys.argv) > 1 else default_path
    write_ply(merge_town(Town()), output_path)
    print(output_path)
