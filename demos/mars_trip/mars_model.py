import os

import numpy
from OpenGL.GL import glMultMatrixd, glPopMatrix, glPushMatrix

from lib.modelling.mesh_buffer import MeshBuffer

MODELS_FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "models")


class MarsModel:

	def __init__(self, file_name, hidden_parts=()):
		with numpy.load(os.path.join(MODELS_FOLDER, file_name + ".npz")) as arrays:
			part_names = [str(name) for name in arrays["parts"]]
			self.meshes = {name: self._mesh(arrays, number) for number, name in enumerate(part_names) if name not in hidden_parts}
			terrain = arrays["positions_%d" % part_names.index("terrain")]
			self.width, _, self.depth = terrain.max(axis=0) - terrain.min(axis=0)

	def _mesh(self, arrays, number):
		return MeshBuffer(*self._surface(arrays, number), indices=arrays["indices_%d" % number])

	def _surface(self, arrays, number):
		positions = arrays["positions_%d" % number]
		normals = arrays["normals_%d" % number].astype(numpy.float32) / 127.0
		colors = arrays["colors_%d" % number].astype(numpy.float32) / 255.0
		return positions, normals, colors

	def draw(self, placements):
		for name, mesh in self.meshes.items():
			if name in placements:
				glPushMatrix()
				glMultMatrixd(placements[name].T.copy())
				mesh.draw()
				glPopMatrix()
			else:
				mesh.draw()
