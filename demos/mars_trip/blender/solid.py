import math

import numpy


def turned(points, axis, degrees):
	angle = math.radians(degrees)
	sine, cosine = math.sin(angle), math.cos(angle)
	first, second = {"x": (1, 2), "y": (2, 0), "z": (0, 1)}[axis]
	result = numpy.array(points, dtype=float)
	result[:, first] = points[:, first] * cosine - points[:, second] * sine
	result[:, second] = points[:, first] * sine + points[:, second] * cosine
	return result


class Solid:

	def __init__(self):
		self.points = numpy.empty((0, 3))
		self.colors = numpy.empty((0, 3))
		self.faces = []

	def arrays(self):
		return self.points, self.faces, self.colors

	def add(self, points, faces, colors):
		offset = len(self.points)
		points = numpy.asarray(points, dtype=float)
		self.points = numpy.vstack((self.points, points))
		self.colors = numpy.vstack((self.colors, numpy.broadcast_to(numpy.asarray(colors, dtype=float), points.shape)))
		self.faces += [tuple(int(index) + offset for index in face) for face in faces]

	def merge(self, other):
		self.add(other.points, other.faces, other.colors)

	def placed(self, scale=1.0, turn=0.0, tilt_x=0.0, tilt_y=0.0, position=(0.0, 0.0, 0.0)):
		moved = Solid()
		points = turned(turned(turned(self.points * scale, "x", tilt_x), "y", tilt_y), "z", turn)
		moved.add(points + numpy.array(position), self.faces, self.colors)
		return moved

	def box(self, center, size, color, top_color=None):
		x, y, z = (numpy.array((-0.5, 0.5)) * extent for extent in size)
		corners = [(x[0], y[0]), (x[1], y[0]), (x[1], y[1]), (x[0], y[1])]
		points = numpy.array([(*corner, height) for height in z for corner in corners]) + numpy.array(center)
		faces = [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
		colors = [color] * 4 + [top_color or color] * 4
		self.add(points, faces, colors)

	def prism(self, outline, bottom, top, color):
		count = len(outline)
		points = [(x, y, height) for height in (bottom, top) for x, y in outline]
		faces = [tuple(reversed(range(count))), tuple(range(count, 2 * count))]
		faces += [(index, (index + 1) % count, (index + 1) % count + count, index + count) for index in range(count)]
		self.add(points, faces, color)

	def rod(self, start, end, radius, color, segments=10, end_radius=None):
		start, end = numpy.array(start, dtype=float), numpy.array(end, dtype=float)
		direction = (end - start) / numpy.linalg.norm(end - start)
		helper = numpy.array((0.0, 0.0, 1.0)) if abs(direction[2]) < 0.9 else numpy.array((1.0, 0.0, 0.0))
		side = numpy.cross(direction, helper)
		side /= numpy.linalg.norm(side)
		up = numpy.cross(side, direction)
		points = []
		for middle, size in ((start, radius), (end, radius if end_radius is None else end_radius)):
			for segment in range(segments):
				angle = 2.0 * math.pi * segment / segments
				points.append(middle + (side * math.cos(angle) + up * math.sin(angle)) * size)
		faces = [(index, index + segments, (index + 1) % segments + segments, (index + 1) % segments)
				 for index in range(segments)]
		faces += [tuple(range(segments)), tuple(reversed(range(segments, 2 * segments)))]
		self.add(points, faces, color)
