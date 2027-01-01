import os

from OpenGL.GL import *

from lib.modelling.mesh_buffer import draw_mesh
from lib.modelling.mesh_list import compile_mesh
from lib.modelling.piece_model import PieceModel


class GingerbreadHut:
    def __init__(self, x, z, ground_height, size=1.0, facing=0.0):
        self.x = x
        self.z = z
        self.ground_height = ground_height
        self.size = size
        self.facing = facing
        self.model_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "models", "gingerbread_hut.npz")
        self.colors = {"ginger": (0.66, 0.39, 0.17), "sugar": (0.97, 0.95, 0.95), "icing": (0.96, 0.96, 0.98),
                       "pink": (0.97, 0.62, 0.68), "red": (0.85, 0.10, 0.12), "yellow": (0.97, 0.78, 0.12),
                       "green": (0.18, 0.62, 0.20), "blue": (0.12, 0.36, 0.82), "orange": (0.97, 0.45, 0.12),
                       "glow": (1.0, 0.86, 0.42), "cookie": (0.74, 0.42, 0.20)}
        self.display_list = None

    def draw(self):
        if self.display_list is None:
            self.display_list = compile_mesh(*PieceModel(self.model_path).part("hut", self.colors))
        glPushMatrix()
        glTranslatef(self.x, self.ground_height, self.z)
        glRotatef(self.facing, 0.0, 1.0, 0.0)
        glScalef(self.size, self.size, self.size)
        draw_mesh(self.display_list)
        glPopMatrix()
