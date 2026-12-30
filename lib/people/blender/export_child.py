import os

import bpy
import numpy

MODELS_FOLDER = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "models")


def values_of(collection, attribute, width):
    values = numpy.empty(len(collection) * width, dtype=numpy.float32)
    collection.foreach_get(attribute, values)
    return values.reshape(-1, width)


def swap_to_y_up(vectors):
    return numpy.column_stack((vectors[:, 0], vectors[:, 2], -vectors[:, 1]))


def piece_arrays(piece):
    mesh = piece.data
    mesh.calc_loop_triangles()
    placement = numpy.array(piece.matrix_local, dtype=numpy.float32)
    corner_vertices = numpy.empty(len(mesh.loops), dtype=numpy.int32)
    mesh.loops.foreach_get("vertex_index", corner_vertices)
    positions = values_of(mesh.vertices, "co", 3) @ placement[:3, :3].T + placement[:3, 3]
    normals = values_of(mesh.corner_normals, "vector", 3) @ numpy.linalg.inv(placement[:3, :3])
    normals /= numpy.maximum(numpy.linalg.norm(normals, axis=1, keepdims=True), 1e-6)
    shades = values_of(mesh.attributes["shade"].data, "value", 1)
    weights = values_of(mesh.attributes["weight"].data, "value", 1)
    corners = numpy.column_stack((swap_to_y_up(positions[corner_vertices]), swap_to_y_up(normals),
                                  shades[corner_vertices], weights[corner_vertices]))
    unique_corners, corner_indices = numpy.unique(corners.round(5), axis=0, return_inverse=True)
    triangles = numpy.empty(len(mesh.loop_triangles) * 3, dtype=numpy.int32)
    mesh.loop_triangles.foreach_get("loops", triangles)
    anchor = swap_to_y_up(placement[None, :3, 3])[0]
    return unique_corners.astype(numpy.float32), corner_indices.reshape(-1)[triangles].astype(numpy.uint32), anchor


def export_all(file_name):
    pieces = sorted((item for item in bpy.data.objects if "part" in item), key=lambda item: item.name)
    arrays = {"parts": [piece["part"] for piece in pieces],
              "slots": [piece["slot"] for piece in pieces],
              "mix_slots": [piece["mix_slot"] for piece in pieces],
              "stretches": [piece["stretch"] for piece in pieces],
              "styles": [piece["style"] for piece in pieces],
              "rigid": [bool(piece["rigid"]) for piece in pieces]}
    anchors = []
    for index, piece in enumerate(pieces):
        arrays["vertices_%d" % index], arrays["indices_%d" % index], anchor = piece_arrays(piece)
        anchors.append(anchor)
    arrays["anchors"] = numpy.array(anchors, dtype=numpy.float32)
    path = os.path.join(MODELS_FOLDER, file_name)
    numpy.savez_compressed(path, **arrays)
    print("exported", len(pieces), "pieces,", os.path.getsize(path) // 1024, "KB")


if __name__ == "__main__":
    export_all("child.npz")
