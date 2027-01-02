import os

import numpy
from OpenGL.GL import glPopMatrix, glPushMatrix, glRotatef, glTranslatef

from lib.modelling.mesh_buffer import MeshBuffer

MODELS_FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "models")


class Statue:
	def __init__(self, file_name, hidden_parts=()):
		self.head_parts = ("head", "ears_and_neck", "beard", "glasses")
		self.neck_depth = -0.10
		with numpy.load(os.path.join(MODELS_FOLDER, file_name + ".npz")) as arrays:
			self.meshes = {str(name): self._mesh(arrays, number) for number, name in enumerate(arrays["parts"])
			               if str(name) not in hidden_parts}

	@staticmethod
	def _mesh(arrays, number):
		normals = arrays[f"normals_{number}"].astype(numpy.float32) / 127.0
		colors = arrays[f"colors_{number}"].astype(numpy.float32) / 255.0
		return MeshBuffer(arrays[f"positions_{number}"], normals, colors, indices=arrays[f"indices_{number}"])

	def draw(self, head_turn):
		for name, mesh in self.meshes.items():
			if name not in self.head_parts:
				mesh.draw()
		glPushMatrix()
		glTranslatef(0.0, 0.0, self.neck_depth)
		glRotatef(head_turn, 0.0, 1.0, 0.0)
		glTranslatef(0.0, 0.0, -self.neck_depth)
		for name, mesh in self.meshes.items():
			if name in self.head_parts:
				mesh.draw()
		glPopMatrix()
