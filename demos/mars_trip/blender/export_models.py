import os
import sys

import bpy
import numpy

MODELS_FOLDER = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "models")


def values_of(collection, attribute, width, kind=numpy.float32):
	values = numpy.empty(len(collection) * width, dtype=kind)
	collection.foreach_get(attribute, values)
	return values.reshape(-1, width)


def swap_to_y_up(vectors):
	return numpy.column_stack((vectors[:, 0], vectors[:, 2], -vectors[:, 1]))


def part_arrays(item, graph):
	mesh = item.evaluated_get(graph).data
	mesh.calc_loop_triangles()
	placement = numpy.array(item.matrix_world, dtype=numpy.float32)
	corner_vertices = values_of(mesh.loops, "vertex_index", 1, numpy.int32)[:, 0]
	positions = values_of(mesh.vertices, "co", 3) @ placement[:3, :3].T + placement[:3, 3]
	normals = values_of(mesh.corner_normals, "vector", 3) @ numpy.linalg.inv(placement[:3, :3])
	normals /= numpy.maximum(numpy.linalg.norm(normals, axis=1, keepdims=True), 1e-6)
	paint = mesh.color_attributes["paint"]
	colors = values_of(paint.data, "color_srgb", 4)[:, :3]
	if paint.domain == "POINT":
		colors = colors[corner_vertices]
	corners = numpy.column_stack((swap_to_y_up(positions[corner_vertices]).round(4), (swap_to_y_up(normals) * 127.0).round(),
								  (colors * 255.0).round()))
	unique_corners, corner_numbers = numpy.unique(corners, axis=0, return_inverse=True)
	triangles = values_of(mesh.loop_triangles, "loops", 3, numpy.int32).ravel()
	return unique_corners, corner_numbers.reshape(-1)[triangles].astype(numpy.uint32)


def export_model(name):
	bpy.ops.wm.open_mainfile(filepath=os.path.join(MODELS_FOLDER, name + ".blend"))
	graph = bpy.context.evaluated_depsgraph_get()
	parts = sorted((item for item in bpy.data.objects if item.type == "MESH" and not item.hide_render), key=lambda item: item.name)
	arrays = {"parts": numpy.array([part.name.split(".")[0] for part in parts])}
	for number, part in enumerate(parts):
		corners, indices = part_arrays(part, graph)
		arrays["positions_%d" % number] = corners[:, :3].astype(numpy.float32)
		arrays["normals_%d" % number] = corners[:, 3:6].astype(numpy.int8)
		arrays["colors_%d" % number] = corners[:, 6:9].astype(numpy.uint8)
		arrays["indices_%d" % number] = indices
	path = os.path.join(MODELS_FOLDER, name + ".npz")
	numpy.savez_compressed(path, **arrays)
	print("exported", name, len(parts), "parts,", os.path.getsize(path) // 1024, "KB", flush=True)


def export_models(arguments):
	names = arguments or sorted(name[:-6] for name in os.listdir(MODELS_FOLDER) if name.endswith(".blend"))
	for name in names:
		export_model(name)


export_models(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
