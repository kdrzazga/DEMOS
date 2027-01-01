import os

from OpenGL.GL import *

from lib.modelling.mesh_buffer import draw_mesh
from lib.modelling.mesh_list import compile_mesh
from lib.modelling.piece_model import PieceModel


class WoodenSled:
    def __init__(self):
        self.seat_height = 0.26
        self.rope_point = (0.0, 0.26, 1.22)
        self.colors = {"wood": (0.45, 0.26, 0.12), "dark_wood": (0.26, 0.14, 0.06), "rope": (0.72, 0.60, 0.40)}
        model_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "models", "wooden_sled.npz")
        self.display_list = compile_mesh(*PieceModel(model_path).part("sled", self.colors))

    def draw(self):
        draw_mesh(self.display_list)
