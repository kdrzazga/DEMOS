import math
import os

import bpy
import numpy

from demos.mars_trip.globals import Constants
MODELS_FOLDER = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "models")


class MarsScene:

	def __init__(self):
		bpy.ops.wm.read_factory_settings(use_empty=True)
		self.material = bpy.data.materials.new("painted")
		self.material.use_nodes = True
		nodes = self.material.node_tree.nodes
		surface = next(node for node in nodes if node.type == "BSDF_PRINCIPLED")
		surface.inputs["Roughness"].default_value = 0.9
		paint = nodes.new("ShaderNodeVertexColor")
		paint.layer_name = "paint"
		self.material.node_tree.links.new(paint.outputs["Color"], surface.inputs["Base Color"])

	def add(self, name, points, faces, colors, sharp_angle=None):
		mesh = bpy.data.meshes.new(name)
		mesh.from_pydata([tuple(point) for point in numpy.asarray(points).tolist()], [],
						 [tuple(face) for face in (faces.tolist() if isinstance(faces, numpy.ndarray) else faces)])
		mesh.shade_smooth()
		if sharp_angle is not None:
			mesh.set_sharp_from_angle(angle=math.radians(sharp_angle))
		layer = mesh.color_attributes.new("paint", "BYTE_COLOR", "POINT")
		opaque = numpy.ones((len(points), 4), dtype=numpy.float32)
		opaque[:, :3] = numpy.clip(colors, 0.0, 1.0)
		layer.data.foreach_set("color_srgb", opaque.ravel())
		mesh.materials.append(self.material)
		item = bpy.data.objects.new(name, mesh)
		bpy.context.scene.collection.objects.link(item)
		return item

	def add_shape(self, name, shape, sharp_angle=None):
		return self.add(name, *shape.arrays(), sharp_angle)

	def add_rover(self, rover, scale, turn, position):
		self.add_shape("rover", rover.shape().placed(scale, turn, position=position), 35)
		for number, wheel in enumerate(rover.wheels()):
			self.add_shape("rover_wheel_%d" % number, wheel.placed(scale, turn, position=position), 35)

	def add_helicopter(self, helicopter, scale, turn, position):
		self.add_shape("helicopter", helicopter.shape().placed(scale, turn, position=position), 35)
		for name, rotor in helicopter.rotors().items():
			self.add_shape("helicopter_rotor_" + name, rotor.placed(scale, turn, position=position), 35)

	def add_terrain(self, field, thickness):
		self.add("terrain", *field.surface())
		self.add("base", *field.skirt(thickness, Constants.GROUND_TOP, Constants.GROUND_BOTTOM), sharp_angle=40)

	def save(self, model_name):
		os.makedirs(MODELS_FOLDER, exist_ok=True)
		bpy.context.preferences.filepaths.save_version = 0
		bpy.ops.wm.save_as_mainfile(filepath=os.path.join(MODELS_FOLDER, model_name + ".blend"), compress=True)
		triangles = sum(len(polygon.vertices) - 2 for item in bpy.data.objects for polygon in item.data.polygons)
		print("built", model_name, triangles, "triangles", flush=True)
