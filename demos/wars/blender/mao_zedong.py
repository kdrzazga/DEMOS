import math

import numpy

from sculpture import Head, capsule, ellipsoid, join, smoothstep, waves
from uniform import Uniform


class MaoHead(Head):
	def __init__(self):
		super().__init__()
		self.skull_width = 0.755
		self.jaw_width = 0.40
		self.jaw_radius = 0.185
		self.cheek_fullness = 0.025
		self.cheekbone = 0.95
		self.chin_width = 0.22
		self.nose_width = 0.135
		self.mouth_half_width = 0.255
		self.mouth_z = -0.62
		self.upper_opening, self.lower_opening = 0.042, 0.030
		self.brow_strength = 0.50
		self.neck_radius = 0.60
		self.mole = (0.045, -0.845)
		self.hair = numpy.array((0.085, 0.080, 0.078))

	def relief(self, points):
		mole = numpy.hypot(points[..., 0] - self.mole[0], points[..., 2] - self.mole[1])
		return self._hair_depth(points) + 0.014 * smoothstep(0.030, 0.008, mole) * (points[..., 1] < -0.5)

	def _extra(self, d, s):
		d = join(d, ellipsoid(s, (0.0, -0.26, -0.95), (0.42, 0.34, 0.16)), 0.18)
		return d

	def hair_mask(self, p):
		side, y, z = numpy.abs(p[..., 0]), p[..., 1], p[..., 2]
		rise = numpy.clip(z - 0.15, 0.0, None) / 0.76
		front = smoothstep(0.92, 1.16, ((side / 0.655) ** 2.8 + rise ** 2.8) ** (1.0 / 2.8))
		behind = smoothstep(-0.22, -0.08, y)
		lowest = numpy.where(y < 0.16, 0.10, -0.52)
		return numpy.maximum(front, behind) * smoothstep(lowest - 0.03, lowest + 0.05, z)

	def _hair_depth(self, p):
		side, y, z = numpy.abs(p[..., 0]), p[..., 1], p[..., 2]
		full = 0.26 * numpy.exp(-((z - 0.60) / 0.34) ** 2) * smoothstep(0.20, 0.70, side)
		crown = 0.13 * smoothstep(0.45, 0.95, z)
		nape = 0.035
		strands = 0.005 * numpy.sin(z * 46.0 + side * 30.0 + 1.6 * waves(p, 31, 3.0)) + 0.014 * waves(p, 33, 5.0)
		return numpy.sqrt(smoothstep(0.0, 0.75, self.hair_mask(p))) * (nape + numpy.sqrt(full ** 2 + crown ** 2) * 0.85 + strands)

	def _paint_hair(self, colors, points, side, y, z, front):
		mask = smoothstep(0.02, 0.12, self.hair_mask(points) * (1.0 + 0.12 * waves(points, 35, 30.0)))
		shine = 1.0 + 0.55 * numpy.sin(z * 60.0 + side * 38.0 + 3.5 * waves(points, 31, 5.0)) * 0.6
		colors = colors + (self.hair * shine[..., None] - colors) * mask[..., None]
		mole = numpy.hypot(points[..., 0] - self.mole[0], z - self.mole[1])
		return self.tint(colors, (0.28, 0.23, 0.20), smoothstep(0.030, 0.016, mole) * front)


class MaoUniform(Uniform):
	def __init__(self):
		super().__init__()
		self.cloth = numpy.array((0.47, 0.45, 0.42))
		self.seam = numpy.array((0.22, 0.21, 0.20))
		self.button = numpy.array((0.66, 0.63, 0.58))
		self.pocket_x, self.pocket_z = 0.92, -2.62
		self.has_lining = True

	def raised(self, x, z):
		placket = 0.018 * smoothstep(0.155, 0.135, x) * smoothstep(-0.115, -0.095, x)
		pocket = 0.022 * self._pocket_mask(x, z, 0.0)
		return placket + pocket

	def _pocket_mask(self, x, z, margin):
		side = numpy.abs(numpy.abs(x) - self.pocket_x)
		return smoothstep(0.47 + margin, 0.45 + margin, side) * smoothstep(self.pocket_z + 0.02 + margin, self.pocket_z + margin, z)

	def paint(self, x, z, front):
		colors = super().paint(x, z, front)
		placket = smoothstep(0.016, 0.004, numpy.abs(x - 0.145))
		edge = self._pocket_mask(x, z, 0.014) * (1.0 - self._pocket_mask(x, z, -0.006))
		dark = numpy.maximum(placket, edge) * front
		return colors + (self.seam - colors) * dark[..., None] * 0.8

	def _flap(self, shape, middle):
		across = numpy.linspace(-0.48, 0.48, 33)
		top = [(middle + x, self.pocket_z + 0.06) for x in across[::-1]]
		dip = [(middle + x, self.pocket_z - 0.15 - 0.07 * math.cos(x / 0.48 * math.pi) ** 2 * (abs(x) < 0.24)
		        - 0.03 * (abs(x) < 0.02)) for x in across]
		rows = [[self.on_chest(x, high + (low - high) * share, 0.050) for (x, high), (_, low) in zip(top[::-1], dip)]
		        for share in numpy.linspace(0.0, 1.0, 9)]
		colors = numpy.broadcast_to(self.cloth * 1.07, (9, 33, 3)).copy()
		colors[-1] = colors[0] = self.seam
		colors[:, (0, -1)] = self.seam
		shape.grid(numpy.array(rows), colors)
		self._button(shape, middle, self.pocket_z - 0.13, 0.055, 0.065)

	def _button(self, shape, x, z, radius, lift):
		center = self.on_chest(x, z, lift)
		shape.ball(center, (radius, 0.022, radius), self.button, 10, 20)
		for hole_x, hole_z in ((-0.2, 0.2), (0.2, 0.2), (-0.2, -0.2), (0.2, -0.2)):
			shape.ball(center + (hole_x * radius, -0.020, hole_z * radius), (0.10 * radius, 0.006, 0.10 * radius), self.seam, 5, 6)

	def _collar(self, shape):
		for direction in (1.0, -1.0):
			around = numpy.linspace(0.02, math.pi, 70)[None, :]
			fall = numpy.linspace(0.0, 1.0, 16)[:, None]
			point = numpy.exp(-((around - 0.42) / 0.26) ** 2)
			opening = smoothstep(0.0, 0.9, around)
			top = -1.36 + 0.34 * opening
			drop = 0.34 + 0.20 * point - 0.10 * smoothstep(0.30, 0.02, around)
			z = top - drop * fall
			wide = 0.66 + 0.24 * fall ** 1.3 + 0.03 * numpy.sin(fall * math.pi)
			x = direction * numpy.sin(around) * wide * 1.02
			y = 0.10 - numpy.cos(around) * (wide * 0.98 + 0.10 * fall)
			shade = 1.10 - 0.18 * fall
			colors = self.cloth * shade[..., None] * numpy.ones_like(around)[..., None]
			colors = colors.copy()
			colors[-1] = self.seam
			shape.grid(numpy.stack((x, y, z), axis=-1), colors, flipped=direction < 0.0)
			inside = numpy.stack((x * 0.965, 0.10 + (y - 0.10) * 0.965, z), axis=-1)
			shape.grid(inside, self.cloth * 0.55, flipped=direction > 0.0)
			if not self.has_lining:
				continue
			band = numpy.linspace(0.0, 1.0, 5)[:, None]
			white_z = top + 0.045 - 0.20 * band
			white = numpy.stack((direction * numpy.sin(around) * 0.64 + 0.0 * band, 0.10 - numpy.cos(around) * 0.63 + 0.0 * band, white_z), axis=-1)
			shape.grid(white, (0.82, 0.80, 0.76), flipped=direction < 0.0)

	def add_details(self, scene):
		shape = type(scene).new_shape()
		self._collar(shape)
		for z in (-1.98, -2.52, -3.06):
			self._button(shape, 0.02, z, 0.075, 0.035)
		for middle in (-self.pocket_x, self.pocket_x):
			self._flap(shape, middle)
		scene.add("uniform_details", self.faded(shape), 50)


class MaoZedong:
	def build(self, scene):
		MaoHead().build(scene)
		MaoUniform().build(scene)
