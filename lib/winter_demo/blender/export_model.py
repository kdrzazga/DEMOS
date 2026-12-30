import os
import sys

import bpy

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..")))

from lib.modelling.piece_export import export_pieces

export_pieces(os.path.splitext(bpy.data.filepath)[0] + ".npz")
