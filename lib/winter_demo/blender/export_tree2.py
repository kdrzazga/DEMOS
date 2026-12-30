import os

import bpy
import numpy

MODELS_FOLDER = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "models")


def corner_values(collection, attribute, width, count):
    values = numpy.empty(count * width, dtype=numpy.float32)
    collection.foreach_get(attribute, values)
    return values.reshape(count, width)


def swap_to_y_up(vectors):
    return numpy.column_stack((vectors[:, 0], vectors[:, 2], -vectors[:, 1]))


def mesh_arrays(tree):
    mesh = tree.data
    mesh.calc_loop_triangles()
    corner_count = len(mesh.loops)
    corner_vertices = numpy.empty(corner_count, dtype=numpy.int32)
    mesh.loops.foreach_get("vertex_index", corner_vertices)
    positions = corner_values(mesh.vertices, "co", 3, len(mesh.vertices))[corner_vertices]
    normals = corner_values(mesh.corner_normals, "vector", 3, corner_count)
    colors = corner_values(mesh.color_attributes["Color"].data, "color", 4, len(mesh.vertices))[corner_vertices]
    corners = numpy.column_stack((swap_to_y_up(positions), swap_to_y_up(normals), colors[:, :3]))
    unique_corners, corner_indices = numpy.unique(corners.round(4), axis=0, return_inverse=True)
    triangles = numpy.empty(len(mesh.loop_triangles) * 3, dtype=numpy.int32)
    mesh.loop_triangles.foreach_get("loops", triangles)
    return unique_corners.astype(numpy.float32), corner_indices.reshape(-1)[triangles].astype(numpy.uint32)


def export_all(file_name):
    arrays = {}
    trees = sorted((item for item in bpy.data.objects if item.name.startswith("tree2_")), key=lambda item: item.name)
    for index, tree in enumerate(trees):
        arrays["vertices_%d" % index], arrays["indices_%d" % index] = mesh_arrays(tree)
    path = os.path.join(MODELS_FOLDER, file_name)
    numpy.savez_compressed(path, **arrays)
    print("exported", len(trees), "trees,", os.path.getsize(path) // 1024, "KB")


if __name__ == "__main__":
    export_all("tree2.npz")
