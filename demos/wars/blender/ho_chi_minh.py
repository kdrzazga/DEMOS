import math

import numpy

from mao_zedong import MaoUniform
from sculpture import Head, capsule, carve, smoothstep, waves


class HoHead(Head):
	def __init__(self):
		super().__init__()
		self.skin = numpy.array((0.70, 0.63, 0.55))
		self.skull_width = 0.725
		self.jaw_width = 0.335
		self.jaw_radius = 0.125
		self.cheek_fullness = -0.065
		self.cheekbone = 1.22
		self.chin_width = 0.17
		self.nose_width = 0.140
		self.nose_length = -0.020
		self.mouth_half_width = 0.265
		self.mouth_z = -0.620
		self.upper_opening, self.lower_opening = 0.040, 0.028
		self.outer_eye_rise = 0.004
		self.ear_reach = 0.13
		self.neck_radius = 0.44
		self.hair = numpy.array((0.66, 0.64, 0.61))
		self.beard = numpy.array((0.80, 0.78, 0.74))
		self.brow_color = numpy.array((0.34, 0.32, 0.30))
		self.brow_strength = 0.80
		self.dice = numpy.random.default_rng(1890)

	def _extra(self, d, s):
		d = carve(d, capsule(s, (0.185, -0.800, -0.300), (0.365, -0.640, -0.620), 0.008, 0.008), 0.055)
		return carve(d, capsule(s, (0.17, -0.760, -0.070), (0.36, -0.690, -0.095), 0.006, 0.004), 0.035)

	def brow_line(self, side):
		return 0.280 + 0.060 * numpy.sin(numpy.clip((side - 0.08) / 0.46, 0.0, 1.0) * math.pi * 0.72), 0.040

	def relief(self, points):
		side, y, z = numpy.abs(points[..., 0]), points[..., 1], points[..., 2]
		front = smoothstep(-0.45, -0.60, y) * smoothstep(0.55, 0.40, side)
		forehead = sum(numpy.exp(-((z - height - 0.02 * numpy.cos(side * 7.0)) / 0.011) ** 2) for height in (0.47, 0.56, 0.65))
		crow = smoothstep(0.47, 0.52, side) * smoothstep(0.64, 0.56, side) * smoothstep(0.13, 0.05, numpy.abs(z - 0.08))
		feet = numpy.maximum(0.0, numpy.sin((z - 0.08) * 90.0 * (1.0 - 0.6 * (side - 0.47) / 0.17)))
		return self._hair_depth(points) - 0.0045 * forehead * front - 0.005 * crow * feet

	def hair_mask(self, p):
		side, y, z = numpy.abs(p[..., 0]), p[..., 1], p[..., 2]
		rise = numpy.clip(z - 0.10, 0.0, None) / 0.80
		front = smoothstep(0.93, 1.12, ((side / 0.680) ** 2.3 + rise ** 2.3) ** (1.0 / 2.3))
		behind = smoothstep(-0.20, -0.06, y)
		lowest = numpy.where(y < 0.14, 0.00, -0.55)
		return numpy.maximum(front, behind) * smoothstep(lowest - 0.04, lowest + 0.06, z)

	def _combed(self, p):
		flow = numpy.stack((p[..., 0], 0.10 * p[..., 1], p[..., 2] - 0.30 * p[..., 1]), axis=-1)
		return 0.45 * waves(flow, 61, 16.0) + 0.55 * waves(flow, 63, 48.0)

	def _hair_depth(self, p):
		side, z = numpy.abs(p[..., 0]), p[..., 2]
		full = 0.075 * numpy.exp(-((z - 0.50) / 0.40) ** 2) * smoothstep(0.25, 0.70, side) + 0.050 * smoothstep(0.55, 1.0, z)
		return numpy.sqrt(smoothstep(0.0, 0.8, self.hair_mask(p))) * (0.022 + full + 0.0060 * self._combed(p))

	def _paint_hair(self, colors, points, side, y, z, front):
		mask = smoothstep(0.03, 0.45, self.hair_mask(points) * (1.0 + 0.20 * waves(points, 65, 34.0)))
		grey = 0.72 + 0.34 * smoothstep(0.30, 0.70, side) * smoothstep(1.0, 0.5, z)
		strands = self.hair * (grey * (1.0 + 0.20 * self._combed(points)))[..., None]
		colors = colors + (strands - colors) * (mask * 0.94)[..., None]
		stubble = smoothstep(0.62, 0.30, side) * smoothstep(-0.48, -0.62, z) * smoothstep(-1.10, -0.95, z) * front
		stubble *= 1.0 - self._lip_mask(side, z) / 0.75
		spots = smoothstep(1.9, 2.4, waves(points, 67, 13.0)) * smoothstep(0.3, 0.6, z) * (1.0 - mask)
		colors = self.tint(colors, (0.44, 0.37, 0.31), spots * 0.6)
		return self.tint(colors, self.beard * 0.72, stubble * 0.55)

	def _front_of_face(self, x, z):
		x, z = numpy.asarray(x, dtype=float), numpy.asarray(z, dtype=float)
		y = numpy.full(x.shape, -1.3)
		for _ in range(60):
			y += 0.8 * self.body(numpy.stack((x, y, z), axis=-1))
		return y

	def _strand(self, shape, path, radius, brightness):
		share = numpy.linspace(0.0, 1.0, len(path))
		shape.tube(path, radius * (1.0 - 0.86 * share ** 1.6), self.beard * brightness, 5)

	def _chin_beard(self, shape):
		count = 560
		x = self.dice.normal(0.0, 0.130, count).clip(-0.31, 0.31)
		z = self.dice.uniform(-1.02, -0.755, count) + 0.35 * numpy.abs(x) * (self.dice.random(count) > 0.3)
		y = numpy.minimum(self._front_of_face(x, z), -0.45)
		share = numpy.linspace(0.0, 1.0, 10)
		for root_x, root_y, root_z in zip(x, y, z):
			length = self.dice.uniform(0.45, 0.86) * (1.0 - 1.1 * abs(root_x))
			end_x = root_x * 0.50 + self.dice.normal(0.0, 0.050)
			bulge = self.dice.uniform(0.05, 0.13)
			curl = self.dice.normal(0.0, 0.022)
			path = numpy.column_stack((root_x + (end_x - root_x) * share ** 1.3 + curl * numpy.sin(share * 5.5),
			                           root_y + 0.02 - bulge * numpy.sin(numpy.minimum(share * 1.7, 1.0) * math.pi / 2)
			                           + 0.10 * share ** 2 + curl * 0.6 * numpy.cos(share * 6.0),
			                           root_z - length * share ** 1.12))
			self._strand(shape, path, self.dice.uniform(0.0065, 0.0110), self.dice.uniform(0.74, 1.14))

	def _moustache(self, shape):
		count = 460
		direction = numpy.where(numpy.arange(count) % 2 == 0, 1.0, -1.0)
		reach = 0.245 * self.dice.random(count) ** 1.25
		z = self.mouth_z + 0.150 - 0.24 * reach + self.dice.uniform(-0.030, 0.028, count)
		share = numpy.linspace(0.0, 1.0, 9)
		for side, root, root_z in zip(direction, reach, z):
			length = self.dice.uniform(0.13, 0.24) * (0.45 + 2.5 * root)
			out = root + length * 0.55 * numpy.sin(share * math.pi * 0.5) * (1.0 - 0.9 * root)
			fall = root_z - length * (0.10 * share + 0.95 * share ** 2.0)
			face = self._front_of_face(side * out, fall)
			face = numpy.minimum(face, face[0] + 0.12)
			lift = 0.022 + 0.030 * numpy.sin(share * math.pi) + self.dice.uniform(0.0, 0.018)
			lift[0] = -0.01
			path = numpy.column_stack((side * out, numpy.minimum.accumulate(face[::-1])[::-1] * 0.25 + face * 0.75 - lift, fall))
			self._strand(shape, path, self.dice.uniform(0.0055, 0.0090), self.dice.uniform(0.72, 1.10))

	def _glasses(self, shape):
		frame, turn = (0.13, 0.11, 0.10), numpy.linspace(0.0, math.tau, 49)
		for side in (1.0, -1.0):
			middle, wide, tall = 0.325, 0.215, 0.185
			corner = 1.0 - 0.015 * numpy.cos(4.0 * (turn - math.pi / 4))
			x, z = middle + wide * corner * numpy.cos(turn), 0.055 + tall * corner * numpy.sin(turn)
			y = -0.875 + 0.28 * (x - 0.1) ** 2
			shape.tube(numpy.column_stack((side * x, y, z)), 0.020, frame, 8)
			arm = numpy.array(((0.540, -0.800, 0.125), (0.690, -0.730, 0.135), (0.775, -0.35, 0.120), (0.790, 0.02, 0.095), (0.765, 0.14, -0.02)))
			shape.tube(arm * (side, 1.0, 1.0), 0.019, frame, 8)
		shape.tube([(-0.115, -0.872, 0.085), (-0.05, -0.890, 0.105), (0.05, -0.890, 0.105), (0.115, -0.872, 0.085)], 0.017, frame, 8)

	def build(self, scene):
		super().build(scene)
		beard, glasses = type(scene).new_shape(), type(scene).new_shape()
		self._chin_beard(beard)
		self._moustache(beard)
		self._glasses(glasses)
		scene.add("beard", beard)
		scene.add("glasses", glasses)


class HoUniform(MaoUniform):
	def __init__(self):
		super().__init__()
		self.cloth = numpy.array((0.66, 0.63, 0.57))
		self.seam = numpy.array((0.40, 0.38, 0.34))
		self.button = numpy.array((0.24, 0.22, 0.20))
		self.shoulder_width = 1.85
		self.has_lining = False

	def _pocket_mask(self, x, z, margin):
		return 0.0 * x * z

	def add_details(self, scene):
		shape = type(scene).new_shape()
		self._collar(shape)
		for z in (-2.05, -2.62, -3.19):
			self._button(shape, 0.02, z, 0.060, 0.030)
		scene.add("uniform_details", self.faded(shape), 50)


class HoChiMinh:
	def build(self, scene):
		HoHead().build(scene)
		HoUniform().build(scene)
