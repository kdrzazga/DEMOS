import os
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from build_tree2 import SEEDS, SpruceBuilder
from export_tree2 import export_all


class LightSpruceBuilder(SpruceBuilder):
    def __init__(self, seed):
        super().__init__(seed)
        self.widest_tooth = 1

    def _add_sprig(self, start, direction, length, width, crown_radius):
        first_vertex, first_face = len(self.vertices), len(self.faces)
        super()._add_sprig(start, direction, length, width, crown_radius)
        del self.faces[first_face:]
        tip = first_vertex + self.sprig_teeth
        left = tip + 1 + 2 * self.widest_tooth
        self.faces.append((first_vertex, left, tip))
        self.faces.append((tip, left + 1, first_vertex))

    def _tube(self, centers, radii, sides, dark, light):
        first_vertex, first_face = len(self.vertices), len(self.faces)
        super()._tube(centers, radii, sides, dark, light)
        if sides == self.trunk_sides:
            return
        del self.faces[first_face:]
        last_ring = first_vertex + sides * (len(centers) - 1)
        for side in range(sides):
            following = (side + 1) % sides
            self.faces.append((first_vertex + side, first_vertex + following, last_ring + side))


bpy.ops.wm.read_factory_settings(use_empty=True)
for index, seed in enumerate(SEEDS):
    tree = LightSpruceBuilder(seed).build("tree2_%d" % index)
    print("light tree", index, "triangles", len(tree.data.polygons))
export_all("tree2_light.npz")
