import math

import numpy


class Shape:
	def __init__(self):
		self.points = numpy.empty((0, 3))
		self.colors = numpy.empty((0, 3))
		self.faces = []

	def add(self, points, faces, colors):
		offset = len(self.points)
		points = numpy.asarray(points, dtype=float)
		self.points = numpy.vstack((self.points, points))
		self.colors = numpy.vstack((self.colors, numpy.broadcast_to(numpy.asarray(colors, dtype=float), points.shape)))
		self.faces += [tuple(int(index) + offset for index in face) for face in faces]

	def grid(self, points, colors, closed=False, flipped=False):
		rows, columns = points.shape[:2]
		number = numpy.arange(rows * columns).reshape(rows, columns)
		if closed:
			number = numpy.column_stack((number, number[:, 0]))
		faces = numpy.stack((number[:-1, :-1], number[:-1, 1:], number[1:, 1:], number[1:, :-1]), axis=-1).reshape(-1, 4)
		if flipped:
			faces = faces[:, ::-1]
		colors = numpy.broadcast_to(numpy.asarray(colors, dtype=float), points.shape)
		self.add(points.reshape(-1, 3), faces.tolist(), colors.reshape(-1, 3))

	def tube(self, path, radius, color, segments=10):
		path = numpy.asarray(path, dtype=float)
		radii = numpy.broadcast_to(radius, len(path))
		along = numpy.gradient(path, axis=0)
		along /= numpy.linalg.norm(along, axis=1, keepdims=True)
		helper = numpy.array((0.13, 0.97, 0.21)) if abs(along[0] @ (0.13, 0.97, 0.21)) < 0.9 else numpy.array((1.0, 0.0, 0.0))
		side = numpy.cross(along, helper)
		side /= numpy.linalg.norm(side, axis=1, keepdims=True)
		up = numpy.cross(along, side)
		angle = numpy.linspace(0.0, math.tau, segments, endpoint=False)
		ring = side[:, None] * numpy.cos(angle)[None, :, None] + up[:, None] * numpy.sin(angle)[None, :, None]
		offset = len(self.points)
		self.grid(path[:, None] + ring * radii[:, None, None], color, closed=True)
		last = offset + (len(path) - 1) * segments
		self.faces += [tuple(reversed(range(offset, offset + segments))), tuple(range(last, last + segments))]

	def ball(self, center, size, color, rows=10, columns=14):
		polar = numpy.linspace(0.02, math.pi - 0.02, rows)[:, None]
		around = numpy.linspace(0.0, math.tau, columns, endpoint=False)[None, :]
		points = numpy.stack((numpy.sin(polar) * numpy.cos(around), numpy.sin(polar) * numpy.sin(around),
		                      numpy.cos(polar) * numpy.ones_like(around)), axis=-1)
		self.grid(points * numpy.asarray(size) + numpy.asarray(center), color, closed=True, flipped=True)

	def plate(self, outline, place, thickness, color, edge_color=None):
		count = len(outline)
		front = [place(x, z, thickness) for x, z in outline]
		back = [place(x, z, 0.0) for x, z in outline]
		middle_x, middle_z = numpy.mean(outline, axis=0)
		faces = [(index, (index + 1) % count, 2 * count) for index in range(count)]
		faces += [(index + count, (index + 1) % count + count, (index + 1) % count, index) for index in range(count)]
		colors = [edge_color or color] * (2 * count) + [color]
		self.add(front + back + [place(middle_x, middle_z, thickness)], faces, colors)
