import math

import numpy


def smoothstep(low, high, value):
	share = numpy.clip((value - low) / (high - low), 0.0, 1.0)
	return share * share * (3.0 - 2.0 * share)


def ellipsoid(points, center, size):
	offset, size = points - numpy.asarray(center), numpy.asarray(size)
	scaled = numpy.linalg.norm(offset / size, axis=-1)
	return scaled * (scaled - 1.0) / numpy.maximum(numpy.linalg.norm(offset / size ** 2, axis=-1), 1e-6)


def capsule(points, start, end, start_radius, end_radius=None):
	start, end = numpy.asarray(start, dtype=float), numpy.asarray(end, dtype=float)
	end_radius = start_radius if end_radius is None else end_radius
	share = numpy.clip((points - start) @ (end - start) / ((end - start) @ (end - start)), 0.0, 1.0)
	nearest = start + share[..., None] * (end - start)
	return numpy.linalg.norm(points - nearest, axis=-1) - (start_radius + (end_radius - start_radius) * share)


def join(first, second, softness):
	share = numpy.clip(0.5 + 0.5 * (second - first) / softness, 0.0, 1.0)
	return second + (first - second) * share - softness * share * (1.0 - share)


def carve(body, tool, softness):
	return -join(-body, tool, softness)


def waves(points, seed, frequency):
	dice = numpy.random.default_rng(seed)
	total = numpy.zeros(points.shape[:-1])
	for _ in range(14):
		total += numpy.sin(points @ (dice.normal(size=3) * frequency) + dice.uniform(0.0, math.tau))
	return total / 14.0 ** 0.5


class Head:
	def __init__(self):
		self.rows = 400
		self.columns = 440
		self.center = numpy.array((0.0, -0.05, -0.28))
		self.skin = numpy.array((0.74, 0.68, 0.61))
		self.dark = numpy.array((0.10, 0.09, 0.085))
		self.brow_color = self.dark
		self.lip = numpy.array((0.50, 0.42, 0.37))
		self.eye_white = numpy.array((0.80, 0.77, 0.71))
		self.iris = numpy.array((0.13, 0.11, 0.10))
		self.eye_x, self.eye_z, self.eye_y = 0.315, 0.09, -0.575
		self.eye_half_width = 0.145
		self.upper_opening, self.lower_opening = 0.048, 0.034
		self.outer_eye_rise = 0.018
		self.mouth_z = -0.615
		self.mouth_half_width = 0.28
		self.skull_width = 0.745
		self.jaw_width = 0.40
		self.jaw_radius = 0.15
		self.cheek_fullness = 0.0
		self.cheekbone = 1.0
		self.chin_width = 0.19
		self.nose_width = 0.120
		self.nose_length = 0.0
		self.ear_reach = 0.10
		self.gaze = 0.0

	def body(self, p):
		p = p.copy()
		side = numpy.abs(p[..., 0])
		s = numpy.stack((side, p[..., 1], p[..., 2]), axis=-1)
		d = ellipsoid(s, (0.0, 0.14, 0.34), (self.skull_width, 0.90, 0.81))
		d = join(d, ellipsoid(s, (0.0, -0.16, -0.26), (0.63, 0.55, 0.70)), 0.16)
		d = join(d, capsule(s, (self.jaw_width, 0.02, -0.52), (0.13, -0.47, -0.84), self.jaw_radius, 0.15), 0.18)
		d = join(d, ellipsoid(s, (0.0, -0.30, -0.70), (self.jaw_width + 0.10, 0.44, 0.30)), 0.20)
		d = join(d, ellipsoid(s, (0.0, -0.60, -0.90), (self.chin_width, 0.130, 0.13)), 0.22)
		d = join(d, ellipsoid(s, (0.40, -0.42, -0.14), (0.20 * self.cheekbone, 0.19, 0.19)), 0.24)
		d = join(d, ellipsoid(s, (0.36, -0.42, -0.50), (0.22 + self.cheek_fullness, 0.20 + self.cheek_fullness, 0.27)), 0.24)
		d = join(d, capsule(s, (0.13, -0.69, 0.265), (0.46, -0.57, 0.27), 0.070, 0.06), 0.13)
		d = carve(d, ellipsoid(s, (self.eye_x - 0.01, -0.90, self.eye_z + 0.015), (0.20, 0.155, 0.105)), 0.12)
		d = self._nose(d, s)
		d = self._mouth(d, s)
		d = self._extra(d, s)
		return self._eyes(d, s)

	def _nose(self, d, s):
		low = self.nose_length
		d = join(d, capsule(s, (0.0, -0.715, 0.20), (0.0, -0.845, -0.25 - low), 0.078, 0.100), 0.14)
		d = join(d, ellipsoid(s, (0.0, -0.862, -0.292 - low), (0.115, 0.088, 0.075)), 0.07)
		d = join(d, ellipsoid(s, (self.nose_width, -0.790, -0.318 - low), (0.066, 0.105, 0.062)), 0.075)
		return carve(d, ellipsoid(s, (0.062, -0.855, -0.392 - low), (0.036, 0.050, 0.026)), 0.03)

	def _mouth(self, d, s):
		z, w = self.mouth_z, self.mouth_half_width
		d = join(d, ellipsoid(s, (0.0, -0.60, z + 0.02), (w * 0.95, 0.165, 0.20)), 0.13)
		d = join(d, capsule(s, (0.012, -0.768, z + 0.044), (w * 0.90, -0.645, z + 0.012), 0.034, 0.012), 0.045)
		d = join(d, capsule(s, (0.0, -0.750, z - 0.050), (w * 0.74, -0.665, z - 0.030), 0.042, 0.018), 0.045)
		d = carve(d, capsule(s, (0.0, -0.815, z), (w, -0.690, z + 0.004), 0.008, 0.004), 0.020)
		d = carve(d, capsule(s, (0.0, -0.835, z + 0.17), (0.0, -0.825, z + 0.100), 0.016, 0.016), 0.04)
		return carve(d, ellipsoid(s, (0.0, -0.80, z - 0.135), (0.16, 0.055, 0.032)), 0.06)

	def _extra(self, d, s):
		return d

	def lid_heights(self, x):
		across = (x - self.eye_x) / self.eye_half_width
		arch = 1.0 - numpy.abs(across) ** 2.2
		middle = self.eye_z + self.outer_eye_rise * across
		return middle + self.upper_opening * arch, middle - self.lower_opening * arch

	def _eyes(self, d, s):
		center = (self.eye_x, self.eye_y, self.eye_z)
		lid = ellipsoid(s, center, (0.190, 0.178, 0.125))
		d = join(d, lid, 0.075)
		upper, lower = self.lid_heights(s[..., 0])
		fold = numpy.abs(s[..., 2] - (upper + 0.040)) - 0.004
		fold = numpy.maximum(fold, numpy.abs(s[..., 0] - self.eye_x) - self.eye_half_width)
		d = carve(d, numpy.maximum(fold, s[..., 1] + 0.60), 0.016)
		opening = numpy.maximum(numpy.maximum(s[..., 2] - upper, lower - s[..., 2]), s[..., 1] + 0.55)
		d = carve(d, opening, 0.006)
		return numpy.minimum(d, ellipsoid(s, center, (0.165, 0.158, 0.150)))

	def _directions(self):
		share = numpy.linspace(-1.0, 1.0, self.columns, endpoint=False)
		around = math.pi * (0.42 * share + 0.58 * share ** 3)
		rise = numpy.linspace(-1.0, 1.0, self.rows)
		polar = math.pi * 0.5 * (0.62 * rise + 0.38 * rise ** 3) * 0.9999
		around, polar = numpy.meshgrid(around, polar)
		return numpy.stack((numpy.sin(around) * numpy.cos(polar), -numpy.cos(around) * numpy.cos(polar),
		                    numpy.sin(polar)), axis=-1)

	def _surface(self, directions):
		reach = numpy.full(directions.shape[:-1], 1.75)
		for _ in range(46):
			reach -= 0.75 * self.body(self.center + directions * reach[..., None])
		return self.center + directions * reach[..., None]

	def _hollows(self, points, normals):
		shade = numpy.ones(points.shape[:-1])
		for reach, weight in ((0.03, 0.30), (0.10, 0.40), (0.22, 0.30)):
			free = numpy.clip(self.body(points + normals * reach) / reach, 0.0, 1.0)
			shade -= weight * (1.0 - free)
		return shade

	@staticmethod
	def _normals(points):
		down, across = numpy.gradient(points, axis=0), numpy.roll(points, -1, axis=1) - numpy.roll(points, 1, axis=1)
		normals = numpy.cross(across, down)
		return normals / numpy.maximum(numpy.linalg.norm(normals, axis=-1, keepdims=True), 1e-9)

	@staticmethod
	def tint(colors, target, share):
		return colors + (numpy.asarray(target) - colors) * share[..., None]

	def relief(self, points):
		return numpy.zeros(points.shape[:-1])

	def _paint(self, points, normals):
		x, y, z = points[..., 0], points[..., 1], points[..., 2]
		side, front = numpy.abs(x), smoothstep(-0.35, -0.5, y)
		colors = numpy.broadcast_to(self.skin, points.shape) * (1.0 + 0.025 * waves(points, 5, 9.0))[..., None]
		colors = self.tint(colors, self.lip, self._lip_mask(side, z) * front)
		colors = self.tint(colors, self.dark, smoothstep(0.016, 0.004, numpy.abs(z - self.mouth_z)) *
		                   smoothstep(self.mouth_half_width, self.mouth_half_width - 0.06, side) * front * 0.55)
		colors = self._paint_brows(colors, points, side, z, front)
		colors = self._paint_eyes(colors, x, side, z, front)
		colors = self._paint_hair(colors, points, side, y, z, front)
		return colors * (0.30 + 0.70 * self._hollows(points, normals))[..., None]

	def _lip_mask(self, side, z):
		w = self.mouth_half_width
		taper = numpy.sqrt(numpy.clip(1.0 - (side / w) ** 2, 0.0, 1.0))
		bow = 0.012 * numpy.exp(-((side - 0.05) / 0.035) ** 2)
		top, bottom = self.mouth_z + 0.056 * taper + bow, self.mouth_z - 0.076 * taper
		return smoothstep(0.012, -0.012, z - top) * smoothstep(-0.014, 0.014, z - bottom) * (taper > 0.0) * 0.75

	def brow_line(self, side):
		return 0.285 + 0.055 * numpy.sin(numpy.clip((side - 0.10) / 0.42, 0.0, 1.0) * math.pi * 0.72), 0.034

	def _paint_brows(self, colors, points, side, z, front):
		middle, thickness = self.brow_line(side)
		thickness = thickness * smoothstep(0.58, 0.30, side) + 0.006
		mask = smoothstep(thickness * 1.5, thickness * 0.5, numpy.abs(z - middle))
		mask *= smoothstep(0.08, 0.15, side) * smoothstep(0.56, 0.47, side) * front
		hairs = numpy.clip(0.86 + 0.14 * waves(points, 8, 120.0), 0.0, 1.0)
		return self.tint(colors, self.brow_color, mask * hairs * self.brow_strength)

	def _paint_eyes(self, colors, x, side, z, front):
		upper, lower = self.lid_heights(side)
		inside = numpy.minimum(upper - z, z - lower)
		open_eye = smoothstep(-0.004, 0.004, inside) * front * (numpy.abs(side - self.eye_x) < self.eye_half_width)
		colors = self.tint(colors, self.eye_white, open_eye)
		look = numpy.hypot(side - self.eye_x - numpy.sign(x) * self.gaze, z - self.eye_z - 0.010)
		colors = self.tint(colors, self.iris, smoothstep(0.066, 0.056, look) * open_eye)
		colors = self.tint(colors, (0.02, 0.02, 0.02), smoothstep(0.030, 0.022, look) * open_eye)
		glint = numpy.hypot(side - self.eye_x - numpy.sign(x) * (self.gaze - 0.022), z - self.eye_z - 0.030)
		colors = self.tint(colors, (1.0, 1.0, 1.0), smoothstep(0.014, 0.008, glint) * open_eye)
		near = numpy.abs(side - self.eye_x) < self.eye_half_width + 0.012
		lashes = smoothstep(0.014, 0.003, numpy.abs(z - upper - 0.004)) * front * near
		rim = smoothstep(0.009, 0.002, numpy.abs(z - lower + 0.003)) * front * near * 0.35
		return self.tint(self.tint(colors, self.dark, lashes * 0.85), self.dark, rim)

	def _paint_hair(self, colors, points, side, y, z, front):
		return colors

	def _ear(self, shape, direction):
		rows, columns = 26, 72
		reach = numpy.linspace(0.0, 1.0, rows)[:, None]
		angle = numpy.linspace(0.0, math.tau, columns, endpoint=False)[None, :]
		narrow = 1.0 - 0.34 * smoothstep(0.1, -1.0, numpy.sin(angle))
		back, rise = reach * numpy.cos(angle) * 0.160 * narrow, reach * numpy.sin(angle) * 0.290
		rim = numpy.exp(-((reach - 0.86) / 0.10) ** 2) * (1.0 - 0.75 * smoothstep(0.35, 0.95, -numpy.sin(angle)))
		inner = 0.6 * numpy.exp(-((numpy.hypot(back + 0.025, (rise + 0.01) * 0.72) - 0.088) / 0.022) ** 2)
		inner *= smoothstep(-0.9, 0.0, numpy.cos(angle))
		bowl = 0.8 * numpy.exp(-(((back + 0.045) / 0.045) ** 2 + ((rise + 0.035) / 0.075) ** 2))
		height = 0.030 + 0.030 * rim + 0.030 * inner - 0.055 * bowl
		height *= numpy.sqrt(numpy.clip(1.0 - reach ** 8, 0.0, 1.0))
		shade = 0.58 + 0.42 * numpy.clip((height - 0.0) / 0.055, 0.0, 1.0) - 0.22 * bowl
		lean = 0.62
		out = self.ear_reach * (back + 0.10) / 0.26
		x = self.skull_width - 0.055 + out + height * lean
		y = 0.02 + back * 0.86 + 0.0 * rise - height * 0.55
		z = -0.14 + rise
		front = numpy.stack((direction * x, y, z), axis=-1)
		rear = numpy.stack((direction * (x - 0.050 - height * lean * 0.6), y + 0.045, z), axis=-1)
		colors = self.skin * shade[..., None]
		shape.grid(front, colors, closed=True, flipped=direction < 0.0)
		shape.grid(rear, self.skin * 0.55, closed=True, flipped=direction > 0.0)

	def _neck(self, shape):
		heights = numpy.linspace(-0.55, -1.75, 24)[:, None]
		around = numpy.linspace(0.0, math.tau, 72, endpoint=False)[None, :]
		wide = self.neck_radius + 0.10 * smoothstep(-1.25, -1.75, heights)
		points = numpy.stack((numpy.sin(around) * wide, 0.10 - numpy.cos(around) * wide * 0.98,
		                      heights * numpy.ones_like(around)), axis=-1)
		under_chin = 1.0 - 0.60 * smoothstep(-1.25, -0.85, heights) * smoothstep(-0.2, 0.9, numpy.cos(around))
		muscle = 1.0 - 0.10 * numpy.exp(-(numpy.cos(around) - 0.9) ** 2 / 0.006)
		shape.grid(points, self.skin * (0.84 * under_chin * muscle)[..., None], closed=True, flipped=True)

	def build(self, scene):
		directions = self._directions()
		points = self._surface(directions)
		normals = self._normals(points)
		head, details = type(scene).new_shape(), type(scene).new_shape()
		raised = points + directions * self.relief(points)[..., None]
		head.grid(raised, self._paint(points, normals), closed=True)
		for direction in (1.0, -1.0):
			self._ear(details, direction)
		self._neck(details)
		scene.add("head", head)
		scene.add("ears_and_neck", details, 60)
