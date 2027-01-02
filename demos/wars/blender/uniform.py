import math

import numpy

from sculpture import smoothstep, waves


class Uniform:
	def __init__(self):
		self.cloth = numpy.array((0.45, 0.43, 0.40))
		self.top, self.bottom = -1.22, -3.75
		self.shoulder_width = 2.05
		self.chest_depth = 0.95
		self.fade_from, self.fade_to = -2.75, -3.65
		self.rows, self.columns = 190, 300

	def half_width(self, z):
		slope = smoothstep(self.top, self.top - 0.25, z) * 0.28 + 0.52
		shoulder = (self.shoulder_width - 0.80) * numpy.sqrt(numpy.clip((self.top - 0.10 - z) / 0.85, 0.0, 1.0))
		return slope + shoulder + 0.06 * smoothstep(-2.2, -3.2, z)

	def depth(self, z):
		return 0.50 + (self.chest_depth - 0.50) * smoothstep(self.top, -2.55, z)

	def front(self, x, z):
		across = numpy.clip(numpy.abs(x) / self.half_width(z), 0.0, 1.0)
		return 0.18 - self.depth(z) * (1.0 - across ** 2.5) ** (1.0 / 2.5) - self.raised(x, z)

	def raised(self, x, z):
		return 0.0 * x

	def on_chest(self, x, z, lift):
		step = 0.01
		along_x = (float(self.front(x + step, z)) - float(self.front(x - step, z))) / (2 * step)
		along_z = (float(self.front(x, z + step)) - float(self.front(x, z - step))) / (2 * step)
		normal = numpy.array((along_x, -1.0, along_z)) / math.sqrt(1.0 + along_x ** 2 + along_z ** 2)
		return numpy.array((x, float(self.front(x, z)), z)) + normal * lift

	def fade(self, z):
		return 1.0 - smoothstep(self.fade_from, self.fade_to, z)

	def faded(self, shape):
		shape.colors *= self.fade(shape.points[:, 2])[:, None]
		return shape

	def paint(self, x, z, front):
		return numpy.broadcast_to(self.cloth, (*x.shape, 3)).copy()

	def _torso(self, shape):
		z = numpy.linspace(self.top, self.bottom, self.rows)[:, None]
		angle = numpy.linspace(-math.pi, math.pi, self.columns, endpoint=False)[None, :]
		sine, cosine = numpy.sin(angle), numpy.cos(angle)
		power = 2.0 / 2.5
		x = self.half_width(z) * numpy.sign(sine) * numpy.abs(sine) ** power
		y = 0.18 - self.depth(z) * numpy.sign(cosine) * numpy.abs(cosine) ** power
		front = smoothstep(0.0, 0.25, cosine)
		y = y - self.raised(x, z + 0.0 * angle) * front
		points = numpy.stack((x, y, z + 0.0 * angle), axis=-1)
		points[..., 1] += 0.012 * waves(points * (1.0, 0.3, 0.6), 21, 4.0)
		colors = self.paint(points[..., 0], points[..., 2], front)
		colors *= (1.0 + 0.05 * waves(points, 23, 3.0))[..., None]
		colors *= (1.0 - 0.45 * smoothstep(self.top - 0.28, self.top, points[..., 2]))[..., None]
		shape.grid(points, colors, closed=True, flipped=True)

	def add_details(self, scene):
		pass

	def build(self, scene):
		torso = type(scene).new_shape()
		self._torso(torso)
		scene.add("uniform", self.faded(torso))
		self.add_details(scene)
