import math

import bmesh
import bpy

from lib.modelling.shapes import TO_BLENDER


class PieceScene:
    def __init__(self, preview_colors):
        self.preview_colors = preview_colors
        self.materials = {}
        self.pieces = {}

    def _material(self, slot):
        if slot not in self.materials:
            material = bpy.data.materials.new(slot)
            material.use_nodes = True
            surface = next(node for node in material.node_tree.nodes if node.type == "BSDF_PRINCIPLED")
            surface.inputs["Base Color"].default_value = (*(channel ** 2.2 for channel in self.preview_colors[slot]), 1.0)
            surface.inputs["Roughness"].default_value = 0.8
            self.materials[slot] = material
        return self.materials[slot]

    def add(self, part, name, shape, slot, mix_slot=None, second_mix_slot=None, sharp_angle=None):
        mesh = bpy.data.meshes.new(part + "_" + name)
        mesh.from_pydata([TO_BLENDER @ point for point in shape.points], [], shape.faces)
        surface = bmesh.new()
        surface.from_mesh(mesh)
        bmesh.ops.recalc_face_normals(surface, faces=surface.faces)
        surface.to_mesh(mesh)
        surface.free()
        mesh.shade_smooth()
        if sharp_angle is not None:
            mesh.set_sharp_from_angle(angle=math.radians(sharp_angle))
        for attribute, values in (("shade", shape.shades), ("weight", shape.weights),
                                  ("second_weight", shape.second_weights)):
            mesh.attributes.new(attribute, "FLOAT", "POINT").data.foreach_set("value", values)
        mesh.materials.append(self._material(slot))
        piece = bpy.data.objects.new(part + "_" + name, mesh)
        piece["part"] = part
        piece["slot"] = slot
        piece["mix_slot"] = mix_slot or slot
        piece["second_mix_slot"] = second_mix_slot or slot
        bpy.context.scene.collection.objects.link(piece)
        self.pieces.setdefault(part, []).append(piece)

    def report(self):
        for part, pieces in self.pieces.items():
            print(part, "triangles", sum(len(polygon.vertices) - 2 for piece in pieces for polygon in piece.data.polygons))
