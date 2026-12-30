import math
import os
import random

import bpy
from mathutils import Matrix, Vector

UP = Vector((0.0, 0.0, 1.0))
MODELS_FOLDER = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "models")

SEEDS = (11, 23, 37, 58)


class SpruceBuilder:
    def __init__(self, seed):
        self.random_generator = random.Random(seed)
        self.vertices = []
        self.faces = []
        self.normals = []
        self.colors = []

        self.height = 3.95
        self.crown_radius = 1.15
        self.trunk_radius = 0.115
        self.trunk_sides = 8
        self.trunk_rings = 9
        self.trunk_sway = 0.035
        self.lowest_branch = 0.62
        self.whorl_count = 17
        self.branch_sides = 3
        self.branch_steps = 3
        self.sprig_teeth = 4
        self.sprig_tooth_angle = 40.0

        self.bark_dark = Vector((0.20, 0.12, 0.07))
        self.bark_light = Vector((0.38, 0.25, 0.15))
        self.needle_inner = Vector((0.02, 0.09, 0.055))
        self.needle_outer = Vector((0.065, 0.26, 0.125))
        self.needle_tip = Vector((0.20, 0.42, 0.19))

        self.sway_phase = self.random_generator.uniform(0.0, math.tau)

    def _add_vertex(self, position, normal, color):
        self.vertices.append(position.copy())
        self.normals.append(normal.normalized())
        self.colors.append((color.x, color.y, color.z, 1.0))
        return len(self.vertices) - 1

    def _trunk_center(self, height):
        climb = height / self.height
        offset = self.trunk_sway * math.sin(climb * 5.0 + self.sway_phase) * climb
        return Vector((offset, offset * 0.6, height))

    def _trunk_thickness(self, height):
        climb = height / self.height
        root_flare = 0.55 * max(0.0, 1.0 - height / 0.22) ** 2
        return self.trunk_radius * ((1.0 - climb) ** 0.9 + 0.04 + root_flare)

    def _tube(self, centers, radii, sides, dark, light):
        rings = []
        for index, center in enumerate(centers):
            ahead = centers[min(index + 1, len(centers) - 1)] - centers[max(index - 1, 0)]
            frame = ahead.to_track_quat("Z", "Y").to_matrix()
            ring = []
            for side in range(sides):
                around = math.tau * side / sides
                outward = frame @ Vector((math.cos(around), math.sin(around), 0.0))
                roughness = self.random_generator.uniform(0.88, 1.12)
                shade = dark.lerp(light, self.random_generator.random())
                ring.append(self._add_vertex(center + outward * radii[index] * roughness, outward, shade))
            rings.append(ring)
        for lower, upper in zip(rings, rings[1:]):
            for side in range(sides):
                following = (side + 1) % sides
                self.faces.append((lower[side], lower[following], upper[following]))
                self.faces.append((lower[side], upper[following], upper[side]))

    def _add_trunk(self):
        heights = [0.0, 0.08, 0.22] + [0.22 + (self.height * 0.985 - 0.22) * ring / (self.trunk_rings - 3)
                                       for ring in range(1, self.trunk_rings - 2)]
        self._tube([self._trunk_center(height) for height in heights],
                   [self._trunk_thickness(height) for height in heights],
                   self.trunk_sides, self.bark_dark, self.bark_light)

    def _needle_normal(self, position, side_direction):
        outward = Vector((position.x, position.y, 0.0))
        outward = outward.normalized() if outward.length > 0.02 else Vector((0.0, 0.0, 1.0))
        return outward * 0.75 + UP * 0.75 + side_direction * 0.35

    def _needle_color(self, position, crown_radius, tip):
        exposure = min(1.0, math.hypot(position.x, position.y) / max(crown_radius, 0.05))
        color = self.needle_inner.lerp(self.needle_outer, exposure ** 1.3)
        color = color.lerp(self.needle_tip, 0.55 * tip * (0.35 + 0.65 * exposure))
        return color * self.random_generator.uniform(0.78, 1.18)

    def _add_sprig(self, start, direction, length, width, crown_radius):
        direction = direction.normalized()
        sideways = direction.cross(UP)
        sideways = sideways.normalized() if sideways.length > 0.01 else Vector((1.0, 0.0, 0.0))
        above = sideways.cross(direction)
        sag = length * 0.10
        rib = []
        for step in range(self.sprig_teeth + 1):
            progress = step / self.sprig_teeth
            position = start + direction * length * progress - UP * sag * progress ** 2
            rib.append(self._add_vertex(position, self._needle_normal(position, above * 0.6),
                                        self._needle_color(position, crown_radius, progress * 0.4)))
        lean = math.radians(self.sprig_tooth_angle)
        for step in range(self.sprig_teeth):
            progress = step / self.sprig_teeth
            reach = width * (1.0 - 0.62 * progress) * self.random_generator.uniform(0.85, 1.2)
            base = self.vertices[rib[step]]
            for sign in (-1.0, 1.0):
                apex = (base + direction * reach * math.cos(lean) * self.random_generator.uniform(1.1, 1.8) + sideways * sign * reach * math.sin(lean)
                        - above * reach * self.random_generator.uniform(0.35, 0.85))
                tooth = self._add_vertex(apex, self._needle_normal(apex, sideways * sign),
                                         self._needle_color(apex, crown_radius, 1.0))
                corners = (rib[step], tooth, rib[step + 1])
                self.faces.append(corners if sign < 0.0 else corners[::-1])

    def _branch_point(self, root, outward, length, rise, sag, lift, progress):
        return (root + outward * length * progress
                + UP * length * (rise * progress - sag * progress ** 2 + lift * progress ** 3))

    def _add_branch(self, height, azimuth, length, climb):
        outward = Vector((math.cos(azimuth), math.sin(azimuth), 0.0))
        root = self._trunk_center(height)
        rise = -0.10 + 0.95 * climb ** 1.4 + self.random_generator.uniform(-0.07, 0.07)
        sag = 0.42 * (1.0 - climb)
        lift = 0.26 * (1.0 - climb)
        path = [self._branch_point(root, outward, length, rise, sag, lift, step / self.branch_steps)
                for step in range(self.branch_steps + 1)]
        thickness = 0.010 + 0.016 * length
        self._tube(path, [thickness * (1.0 - 0.8 * step / self.branch_steps) for step in range(self.branch_steps + 1)],
                   self.branch_sides, self.bark_dark, self.bark_light)

        pair_count = max(2, round(length * 5.6))
        for pair in range(pair_count):
            progress = 0.10 + 0.82 * (pair + 0.5) / pair_count
            here = self._branch_point(root, outward, length, rise, sag, lift, progress)
            ahead = self._branch_point(root, outward, length, rise, sag, lift, progress + 0.05) - here
            for sign in (-1.0, 1.0):
                turn = sign * math.radians(self.random_generator.uniform(42.0, 62.0))
                twig_direction = Matrix.Rotation(turn, 3, "Z") @ ahead.normalized()
                twig_direction.z -= self.random_generator.uniform(0.25, 0.85) * (1.0 - 0.75 * climb)
                twig_length = (0.13 + 0.34 * length * (1.0 - progress) ** 0.8) * self.random_generator.uniform(0.85, 1.15)
                self._add_sprig(here, twig_direction, twig_length, 0.10 + 0.22 * twig_length, length)
        for start_progress in (0.12, 0.42, 0.70):
            here = self._branch_point(root, outward, length, rise, sag, lift, start_progress)
            there = self._branch_point(root, outward, length, rise, sag, lift, min(1.08, start_progress + 0.42))
            self._add_sprig(here + UP * 0.02, there - here, (there - here).length, 0.17, length)

    def _crown_reach(self, height):
        climb = (height - self.lowest_branch) / (self.height - self.lowest_branch)
        return self.crown_radius * (0.05 + 0.95 * (1.0 - climb) ** 0.92), climb

    def _add_crown(self):
        turn = self.random_generator.uniform(0.0, math.tau)
        for whorl in range(self.whorl_count):
            fraction = whorl / self.whorl_count
            height = self.lowest_branch + (self.height - 0.16 - self.lowest_branch) * fraction ** 0.92
            reach, climb = self._crown_reach(height)
            branch_count = round(7.0 - 2.5 * climb)
            turn += 2.4
            for branch in range(branch_count):
                azimuth = turn + math.tau * (branch + self.random_generator.uniform(-0.22, 0.22)) / branch_count
                branch_height = height + self.random_generator.uniform(-0.09, 0.09)
                length = reach * self.random_generator.uniform(0.80, 1.03)
                self._add_branch(branch_height, azimuth, length, climb)

    def _add_leader(self):
        top = self._trunk_center(self.height * 0.94)
        for index in range(5):
            azimuth = math.tau * index / 5
            direction = Vector((math.cos(azimuth) * 0.45, math.sin(azimuth) * 0.45, 1.0))
            self._add_sprig(top, direction, 0.17, 0.06, 0.12)
        self._add_sprig(top, Vector((0.02, 0.0, 1.0)), self.height - top.z, 0.06, 0.12)

    def build(self, name):
        self._add_trunk()
        self._add_crown()
        self._add_leader()
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(self.vertices, [], self.faces)
        color_attribute = mesh.color_attributes.new("Color", "FLOAT_COLOR", "POINT")
        for index, color in enumerate(self.colors):
            color_attribute.data[index].color = color
        mesh.shade_smooth()
        mesh.normals_split_custom_set_from_vertices(self.normals)
        tree = bpy.data.objects.new(name, mesh)
        bpy.context.scene.collection.objects.link(tree)
        return tree


def display_color_material():
    material = bpy.data.materials.new("tree_colors")
    material.use_nodes = True
    nodes = material.node_tree.nodes
    links = material.node_tree.links
    surface = next(node for node in nodes if node.type == "BSDF_PRINCIPLED")
    surface.inputs["Roughness"].default_value = 0.9
    attribute = nodes.new("ShaderNodeAttribute")
    attribute.attribute_name = "Color"
    gamma = nodes.new("ShaderNodeGamma")
    gamma.inputs["Gamma"].default_value = 2.2
    links.new(attribute.outputs["Color"], gamma.inputs["Color"])
    links.new(gamma.outputs["Color"], surface.inputs["Base Color"])
    return material


def build_all():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    material = display_color_material()
    for index, seed in enumerate(SEEDS):
        tree = SpruceBuilder(seed).build("tree2_%d" % index)
        tree.data.materials.append(material)
        tree.location.x = index * 3.0
        print(tree.name, "triangles", len(tree.data.polygons), "vertices", len(tree.data.vertices))
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(MODELS_FOLDER, "tree2.blend"), compress=True)


if __name__ == "__main__":
    build_all()
