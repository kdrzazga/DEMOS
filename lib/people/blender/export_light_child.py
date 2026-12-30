import os
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from export_child import export_all

KEPT_SHARE = 0.10
FEWEST_TRIANGLES = 28
SMALLEST_PIECE = 0.03


def is_noticeable(piece):
    return piece["style"] != "freckles" and max(piece.dimensions) > SMALLEST_PIECE


def simplify(piece):
    piece.data = piece.data.copy()
    piece.data.calc_loop_triangles()
    triangles = len(piece.data.loop_triangles)
    decimation = piece.modifiers.new("light", "DECIMATE")
    decimation.ratio = min(1.0, max(KEPT_SHARE, FEWEST_TRIANGLES / triangles))
    evaluated = piece.evaluated_get(bpy.context.evaluated_depsgraph_get())
    light_mesh = bpy.data.meshes.new_from_object(evaluated)
    piece.modifiers.clear()
    piece.data = light_mesh


for piece in [item for item in bpy.data.objects if "part" in item]:
    if is_noticeable(piece):
        simplify(piece)
    else:
        bpy.data.objects.remove(piece)
bpy.context.view_layer.update()
export_all("child_light.npz")
