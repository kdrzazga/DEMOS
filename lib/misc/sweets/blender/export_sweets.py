import os
import sys

SWEETS_FOLDER = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.abspath(os.path.join(SWEETS_FOLDER, "..", "..", "..")))

from lib.modelling.piece_export import export_pieces

export_pieces(os.path.join(SWEETS_FOLDER, "models", "sweets.npz"))
