import math
import os

import bpy
import numpy

from shape import Shape

MODELS_FOLDER = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "models")


class StatueScene:
	new_shape = Shape

	def __init__(self):
		bpy.ops.wm.read_factory_settings(use_empty=True)
		self.material = bpy.data.materials.new("painted")
		self.material.use_nodes = True
		nodes = self.material.node_tree.nodes
		surface = next(node for node in nodes if node.type == "BSDF_PRINCIPLED")
		surface.inputs["Roughness"].default_value = 0.7
		paint = nodes.new("ShaderNodeVertexColor")
		paint.layer_name = "paint"
		self.material.node_tree.links.new(paint.outputs["Color"], surface.inputs["Base Color"])

	def add(self, name, shape, sharp_angle=None):
		mesh = bpy.data.meshes.new(name)
		mesh.from_pydata([tuple(point) for point in shape.points.tolist()], [], shape.faces)
		mesh.shade_smooth()
		if sharp_angle is not None:
			mesh.set_sharp_from_angle(angle=math.radians(sharp_angle))
		layer = mesh.color_attributes.new("paint", "BYTE_COLOR", "POINT")
		opaque = numpy.ones((len(shape.points), 4), dtype=numpy.float32)
		opaque[:, :3] = numpy.clip(shape.colors, 0.0, 1.0)
		layer.data.foreach_set("color_srgb", opaque.ravel())
		mesh.materials.append(self.material)
		bpy.context.scene.collection.objects.link(bpy.data.objects.new(name, mesh))

	def save(self, model_name):
		os.makedirs(MODELS_FOLDER, exist_ok=True)
		bpy.context.preferences.filepaths.save_version = 0
		bpy.ops.wm.save_as_mainfile(filepath=os.path.join(MODELS_FOLDER, model_name + ".blend"), compress=True)
