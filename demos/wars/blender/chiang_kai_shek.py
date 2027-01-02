import math

import numpy

from sculpture import Head, smoothstep, waves
from uniform import Uniform


class ChiangHead(Head):
	def __init__(self):
		super().__init__()
		self.skull_width = 0.735
		self.jaw_width = 0.35
		self.jaw_radius = 0.135
		self.cheek_fullness = -0.045
		self.cheekbone = 1.10
		self.chin_width = 0.19
		self.nose_width = 0.122
		self.mouth_half_width = 0.285
		self.mouth_z = -0.635
		self.upper_opening, self.lower_opening = 0.050, 0.036
		self.brow_strength = 0.90
		self.ear_reach = 0.15
		self.neck_radius = 0.50

	def brow_line(self, side):
		return 0.285 + 0.050 * numpy.sin(numpy.clip((side - 0.08) / 0.46, 0.0, 1.0) * math.pi * 0.80), 0.042

	def _paint_hair(self, colors, points, side, y, z, front):
		grain = 0.85 + 0.15 * waves(points, 41, 110.0)
		hairline = 0.80 - 0.10 * smoothstep(0.1, 0.5, side)
		scalp = numpy.maximum(smoothstep(hairline - 0.06, hairline + 0.10, z),
		                      smoothstep(-0.42, -0.22, y) * smoothstep(-0.45, 0.05, z))
		colors = self.tint(colors, (0.36, 0.33, 0.30), scalp * 0.75 * grain)
		taper = smoothstep(0.315, 0.20, side)
		middle = self.mouth_z + 0.135 - 0.10 * (side / 0.30) ** 2
		moustache = smoothstep(0.060, 0.025, numpy.abs(z - middle)) * taper * smoothstep(0.004, 0.035, side) * front
		hairs = numpy.clip(0.80 + 0.20 * waves(points, 43, 100.0), 0.0, 1.0)
		return self.tint(colors, self.dark, moustache * hairs * 0.80)


class ChiangUniform(Uniform):
	def __init__(self):
		super().__init__()
		self.cloth = numpy.array((0.085, 0.082, 0.080))
		self.sash = numpy.array((0.40, 0.37, 0.34))
		self.braid = numpy.array((0.72, 0.67, 0.58))
		self.gold = numpy.array((0.80, 0.74, 0.63))
		self.shoulder_width = 2.15

	def _sash_mask(self, x, z):
		across = (x - 0.28) * 0.80 + (-1.95 - z) * 0.60 - 0.10
		return smoothstep(0.34, 0.325, numpy.abs(across)) * smoothstep(-1.45, -1.60, z)

	def raised(self, x, z):
		return 0.025 * self._sash_mask(x, z)

	def paint(self, x, z, front):
		colors = super().paint(x, z, front)
		weave = 1.0 + 0.08 * numpy.sin((x * 0.6 - z * 0.8) * 90.0)
		return colors + (self.sash * weave[..., None] - colors) * (self._sash_mask(x, z) * front)[..., None]

	def _collar(self, shape):
		dice = numpy.random.default_rng(7)
		blossoms = [(dice.uniform(0.34, 1.75), dice.uniform(0.25, 0.75), dice.uniform(0.050, 0.085)) for _ in range(16)]
		for direction in (1.0, -1.0):
			around = numpy.linspace(0.05, math.pi, 260)[None, :]
			fall = numpy.linspace(0.0, 1.0, 64)[:, None]
			opening = smoothstep(0.0, 1.1, around)
			z = -1.42 + 0.44 * opening - (0.34 + 0.16 * opening) * fall
			wide = 0.57 + 0.17 * fall
			points = numpy.stack((direction * numpy.sin(around) * wide, 0.10 - numpy.cos(around) * wide * 1.02,
			                      z * numpy.ones_like(around)), axis=-1)
			edge = numpy.minimum(numpy.minimum(fall, 1.0 - fall), (around - 0.05) * 1.3)
			trim = smoothstep(0.075, 0.060, edge) + smoothstep(0.018, 0.010, numpy.abs(edge - 0.125))
			flowers = numpy.zeros_like(edge)
			for place, height, size in blossoms:
				far = numpy.hypot((around - place) * 0.65, (fall - height) * 0.45)
				turn = numpy.arctan2((fall - height) * 0.45, (around - place) * 0.65)
				petals = size * (0.70 + 0.30 * numpy.cos(5.0 * turn))
				flowers = numpy.maximum(flowers, smoothstep(petals, petals * 0.85, far) * smoothstep(0.012, 0.018, far))
			vine = smoothstep(0.045, 0.028, numpy.abs(fall - 0.5 - 0.22 * numpy.sin(around * 9.0)))
			light = numpy.clip(numpy.maximum(numpy.maximum(trim, flowers), vine * (edge > 0.14) * 0.8), 0.0, 1.0)
			colors = self.cloth + (self.gold - self.cloth) * light[..., None]
			shape.grid(points, colors, flipped=direction < 0.0)
			shape.grid(points * (0.94, 0.94, 1.0) + (0.0, 0.006, 0.0), self.cloth * 0.8, flipped=direction > 0.0)

	def _epaulette(self, shape, direction):
		inner, outer = numpy.array((0.80, 0.10, -1.33)), numpy.array((2.02, 0.10, -1.72))
		along = (outer - inner) / numpy.linalg.norm(outer - inner)
		up = numpy.array((-along[2], 0.0, along[0]))
		mirror = numpy.array((direction, 1.0, 1.0))
		share, across = numpy.meshgrid(numpy.linspace(0.0, 1.0, 20), numpy.linspace(-1.0, 1.0, 21), indexing="ij")
		wide = 0.20 + 0.06 * share
		lift = 0.10 - 0.05 * across ** 2
		board = inner + (outer - inner) * share[..., None] + up * lift[..., None]
		board[..., 1] += across * wide
		edge = numpy.abs(across) > 0.78
		shade = numpy.where(edge, 1.0, 0.74 + 0.14 * numpy.sin(share * 60.0) * numpy.sin(across * 14.0))
		shape.grid(board * mirror, self.gold * shade[..., None], flipped=direction > 0.0)
		skirt = board[:, (0, -1)].copy()
		for column, flip in ((0, direction > 0.0), (1, direction < 0.0)):
			low = skirt[:, column] - up * 0.07
			shape.grid(numpy.stack((skirt[:, column], low), axis=1) * mirror, self.gold * 0.6, flipped=flip)
		center = outer + along * 0.16 + up * 0.06
		angle = numpy.linspace(0.0, math.tau, 60, endpoint=False)[None, :]
		reach = numpy.linspace(0.0, 1.0, 14)[:, None]
		height = 0.075 * numpy.sqrt(numpy.clip(1.0 - (reach * 0.92) ** 2, 0.0, 1.0)) + 0.05 * numpy.exp(-((reach - 0.86) / 0.09) ** 2)
		spread = numpy.stack((numpy.cos(angle) * reach * 0.44, numpy.sin(angle) * reach * 0.50), axis=-1)
		pad = center + along * spread[..., :1] + numpy.array((0.0, 1.0, 0.0)) * spread[..., 1:] + up * height[..., None]
		ridges = 0.80 + 0.20 * numpy.cos(angle * 30.0) * smoothstep(0.7, 0.8, reach)
		shape.grid(pad * mirror, self.gold * ridges[..., None], closed=True, flipped=direction < 0.0)
		for place in ((0.0, 0.0), (-0.16, -0.10), (0.14, -0.14)):
			star = center + along * place[0] + numpy.array((0.0, place[1], 0.0)) + up * 0.095
			self._star(shape, star * mirror, along * mirror, numpy.array((0.0, -1.0, 0.0)), 0.085, 5, 0.45, (0.95, 0.91, 0.82))
		for turn in numpy.linspace(-0.62 * math.pi, 0.62 * math.pi, 27):
			start = center + along * math.cos(turn) * 0.43 + numpy.array((0.0, math.sin(turn) * 0.49, 0.0)) + up * 0.03
			out = along * math.cos(turn) + numpy.array((0.0, math.sin(turn), 0.0))
			steps = numpy.linspace(0.0, 1.0, 9)[:, None]
			path = start + out * (0.075 * numpy.sin(steps * math.pi * 0.5)) + numpy.array((0.0, 0.0, -0.80)) * steps ** 1.25
			ripple = 0.034 + 0.005 * numpy.cos(numpy.linspace(0.0, 1.0, 9) * 40.0)
			shape.tube(path * mirror, ripple, self.gold * (0.78 + 0.16 * math.cos(turn * 7.0)), 8)

	def _star(self, shape, center, right, up, radius, points, waist, color):
		right, up = right / numpy.linalg.norm(right), up / numpy.linalg.norm(up)
		normal = numpy.cross(right, up)
		if normal @ (0.0, -1.0, 0.6) < 0.0:
			right, normal = -right, -normal
		rim = []
		for index in range(points * 2):
			angle = math.pi * index / points + math.pi / 2
			reach = radius * (1.0 if index % 2 == 0 else waist)
			rim.append(center + (right * math.cos(angle) + up * math.sin(angle)) * reach)
		count = len(rim)
		dark = numpy.asarray(color) * 0.62
		colors = [numpy.asarray(color) * (1.0 if index % 2 == 0 else 0.62) for index in range(count)] + [color]
		shape.add(rim + [center + normal * radius * 0.28], [(index, (index + 1) % count, count) for index in range(count)], colors)
		shape.add(rim + [center - normal * 0.01], [((index + 1) % count, index, count) for index in range(count)], dark)

	def _medal(self, shape, x, z, radius, rays, ribbon):
		if ribbon:
			outline = [(x - 0.10, z + radius + 0.34), (x - 0.10, z + radius + 0.06), (x, z + radius - 0.03),
			           (x + 0.10, z + radius + 0.06), (x + 0.10, z + radius + 0.34)]
			shape.plate(outline, lambda a, b, lift: self.on_chest(a, b, 0.03 + lift), 0.02, (0.50, 0.47, 0.43))
			for stripe in (-0.055, 0.055):
				edge = [(x + stripe - 0.014, z + radius + 0.335), (x + stripe - 0.014, z + radius + 0.06),
				        (x + stripe + 0.014, z + radius + 0.06), (x + stripe + 0.014, z + radius + 0.335)]
				shape.plate(edge, lambda a, b, lift: self.on_chest(a, b, 0.05 + lift), 0.006, (0.82, 0.79, 0.73))
		right, up = numpy.array((1.0, 0.0, 0.0)), numpy.array((0.0, 0.0, 1.0))
		self._star(shape, self.on_chest(x, z, 0.055), right, up, radius, rays, 0.70, self.gold)
		self._star(shape, self.on_chest(x, z, 0.080), right, up, radius * 0.72, rays // 2, 0.55, (0.93, 0.89, 0.80))
		shape.ball(self.on_chest(x, z, 0.095), (radius * 0.34, 0.035, radius * 0.34), (0.26, 0.25, 0.25), 10, 20)
		self._star(shape, self.on_chest(x, z, 0.135), right, up, radius * 0.26, 12, 0.55, (0.95, 0.93, 0.88))

	def _braided(self, shape, corners, radius):
		corners = numpy.asarray(corners, dtype=float)
		share = numpy.linspace(0.0, 1.0, len(corners))
		fine = numpy.linspace(0.0, 1.0, 190)
		plan = numpy.column_stack([numpy.interp(fine, share, corners[:, column]) for column in range(2)])
		soft = numpy.ones(25) / 25.0
		padded = numpy.vstack((numpy.repeat(plan[:1], 12, axis=0), plan, numpy.repeat(plan[-1:], 12, axis=0)))
		plan = numpy.column_stack([numpy.convolve(padded[:, column], soft, "valid") for column in range(2)])
		length = numpy.concatenate(([0.0], numpy.cumsum(numpy.linalg.norm(numpy.diff(plan, axis=0), axis=1))))
		heading = numpy.gradient(plan, axis=0)
		heading /= numpy.linalg.norm(heading, axis=1, keepdims=True)
		for strand in range(3):
			phase = length * 15.0 + strand * math.tau / 3.0
			sway, lift = numpy.sin(phase) * radius * 1.15, 0.085 + numpy.sin(2.0 * phase) * radius * 0.55
			path = [self.on_chest(x - direction[1] * shift, z + direction[0] * shift, height)
			        for (x, z), direction, shift, height in zip(plan, heading, sway, lift)]
			shape.tube(path, radius * 0.80, self.braid * (0.92 + 0.08 * strand), 8)

	def _cords(self, shape):
		self._braided(shape, [(-1.50, -1.78), (-1.52, -2.25), (-1.45, -2.80), (-1.12, -3.12), (-0.78, -2.95),
		                      (-0.48, -2.55), (-0.22, -2.20), (-0.05, -1.98)], 0.048)
		self._braided(shape, [(-1.36, -1.72), (-1.30, -2.20), (-1.18, -2.62), (-0.95, -2.78), (-0.66, -2.58),
		                      (-0.36, -2.24), (-0.10, -1.98)], 0.036)
		for x, end in ((-0.14, -2.72), (0.04, -2.62)):
			path = [self.on_chest(x + 0.02 * math.sin(z * 5.0), z, 0.11) for z in numpy.linspace(-2.0, end, 20)]
			shape.tube(path, 0.032, self.braid, 8)
			shape.ball(self.on_chest(x, end - 0.06, 0.12), (0.075, 0.065, 0.10), self.braid, 10, 14)
			shape.ball(self.on_chest(x, end + 0.22, 0.12), (0.062, 0.055, 0.075), self.braid, 10, 14)
		shape.ball(self.on_chest(-0.03, -1.93, 0.07), (0.085, 0.07, 0.085), (0.86, 0.81, 0.71), 12, 18)

	def add_details(self, scene):
		shape = type(scene).new_shape()
		self._collar(shape)
		for direction in (1.0, -1.0):
			self._epaulette(shape, direction)
		self._cords(shape)
		for x, z, radius, rays, ribbon in ((0.46, -2.58, 0.19, 10, True), (0.86, -2.58, 0.235, 16, True),
		                                   (1.28, -2.58, 0.21, 12, True), (0.80, -3.12, 0.30, 24, False)):
			self._medal(shape, x, z, radius, rays, ribbon)
		scene.add("uniform_details", self.faded(shape), 50)


class ChiangKaiShek:
	def build(self, scene):
		ChiangHead().build(scene)
		ChiangUniform().build(scene)
