import numpy

from demos.mars_trip.globals import Constants
from noise import blend, gradient_noise, layered_noise, smoothstep


class HeightField:

	def __init__(self, width, depth, columns, seed):
		self.width = width
		self.depth = depth
		self.columns = columns
		self.rows = max(2, round(columns * depth / width))
		self.seed = seed
		self.x, self.y = numpy.meshgrid(numpy.linspace(-width / 2.0, width / 2.0, self.columns),
										numpy.linspace(-depth / 2.0, depth / 2.0, self.rows))
		self.heights = numpy.zeros_like(self.x)
		self.colors = numpy.zeros((*self.x.shape, 3))

	def add_noise(self, strength, frequency, octaves=5, seed_shift=0):
		self.heights += strength * layered_noise(self.x * frequency, self.y * frequency, self.seed + seed_shift, octaves)

	def distance_from(self, center, raggedness=0.0):
		across, up = self.x - center[0], self.y - center[1]
		distance = numpy.hypot(across, up)
		if raggedness:
			safe = numpy.maximum(distance, 1e-6)
			wobble = gradient_noise(across / safe * 2.5 + center[0] * 7.0, up / safe * 2.5 + center[1] * 7.0, self.seed + 5)
			wobble += 0.5 * gradient_noise(across / safe * 7.0 + center[0], up / safe * 7.0 + center[1], self.seed + 6)
			distance = distance * (1.0 + raggedness * wobble)
		return distance

	def add_crater(self, center, radius, depth, rim, flat_floor=0.3, raggedness=0.06, gullies=0.0):
		reach = self.distance_from(center, raggedness) / radius
		ground = self.heights[reach < 1.0].mean() if (reach < 1.0).any() else 0.0
		climb = numpy.clip((reach - flat_floor) / (1.0 - flat_floor), 0.0, 1.0)
		wall = climb ** 1.7
		if gullies:
			angle = numpy.arctan2(self.y - center[1], self.x - center[0])
			wander = 0.25 * gradient_noise(self.x / radius * 4.0, self.y / radius * 4.0, self.seed + 8)
			grooves = gradient_noise(numpy.cos(angle + wander) * 4.0 + 40.0, numpy.sin(angle + wander) * 4.0 + reach * 2.0, self.seed + 9)
			grooves += 0.6 * gradient_noise(numpy.cos(angle + wander) * 11.0, numpy.sin(angle + wander) * 11.0 + reach * 4.0, self.seed + 10)
			wall = wall - gullies * grooves * climb * (1.0 - climb) * 1.6
		inside = ground - depth + (depth + rim) * wall + (self.heights - ground) * 0.25
		outside = self.heights + rim * numpy.maximum(reach, 1.0) ** -3.2 * smoothstep(3.2, 1.6, reach)
		self.heights = blend(inside, outside, smoothstep(0.93, 1.07, reach))
		return reach

	def scatter_craters(self, count, smallest, largest, depth_share=0.28):
		dice = numpy.random.default_rng(self.seed + 100)
		for _ in range(count):
			radius = smallest * (largest / smallest) ** (dice.random() ** 2.5)
			center = (dice.uniform(-0.48, 0.48) * self.width, dice.uniform(-0.48, 0.48) * self.depth)
			self.add_crater(center, radius, radius * depth_share, radius * 0.07, 0.1, 0.03)

	def add_knobs(self, count, area, smallest, largest, steepness, seed):
		dice = numpy.random.default_rng(seed)
		left, right, bottom, top = area
		warped_x = self.x + 0.09 * layered_noise(self.x * 3.5, self.y * 3.5, seed, 3)
		warped_y = self.y + 0.09 * layered_noise(self.x * 3.5, self.y * 3.5, seed + 9, 3)
		knobs = numpy.zeros_like(self.x)
		for _ in range(count):
			x, y = dice.uniform(left, right), dice.uniform(bottom, top)
			radius, turn, stretch = dice.uniform(smallest, largest), dice.uniform(0.0, numpy.pi), dice.uniform(1.0, 1.7)
			forward = (warped_x - x) * numpy.cos(turn) + (warped_y - y) * numpy.sin(turn)
			sideways = (warped_y - y) * numpy.cos(turn) - (warped_x - x) * numpy.sin(turn)
			reach = numpy.hypot(forward / stretch, sideways) / radius
			knobs = numpy.maximum(knobs, smoothstep(1.0, 0.1, reach) * radius * steepness * dice.uniform(0.6, 1.1))
		return knobs

	def distance_to_line(self, points):
		nearest = numpy.full_like(self.x, numpy.inf)
		side = numpy.zeros_like(self.x)
		along = numpy.zeros_like(self.x)
		travelled = 0.0
		for (start_x, start_y), (end_x, end_y) in zip(points, points[1:]):
			step_x, step_y = end_x - start_x, end_y - start_y
			length = numpy.hypot(step_x, step_y)
			share = numpy.clip(((self.x - start_x) * step_x + (self.y - start_y) * step_y) / length ** 2, 0.0, 1.0)
			off_x, off_y = self.x - start_x - share * step_x, self.y - start_y - share * step_y
			distance = numpy.hypot(off_x, off_y)
			closer = distance < nearest
			nearest = numpy.where(closer, distance, nearest)
			side = numpy.where(closer, numpy.sign(step_x * off_y - step_y * off_x), side)
			along = numpy.where(closer, travelled + share * length, along)
			travelled += length
		return nearest, side, along

	def height_at(self, x, y):
		column = numpy.clip((x / self.width + 0.5) * (self.columns - 1), 0, self.columns - 1.001)
		row = numpy.clip((y / self.depth + 0.5) * (self.rows - 1), 0, self.rows - 1.001)
		left, bottom = int(column), int(row)
		lower = blend(self.heights[bottom, left], self.heights[bottom, left + 1], column - left)
		upper = blend(self.heights[bottom + 1, left], self.heights[bottom + 1, left + 1], column - left)
		return float(blend(lower, upper, row - bottom))

	def level(self, place, radius):
		height = self.height_at(*place)
		nearness = smoothstep(radius * 1.5, radius * 0.8, numpy.hypot(self.x - place[0], self.y - place[1]))
		self.heights = blend(self.heights, height, nearness)

	def press_ruts(self, path, half_gap, width, depth, cleat_rhythm):
		distance, _, along = self.distance_to_line(path)
		ruts = numpy.exp(-((distance - half_gap) / width) ** 2)
		self.heights -= ruts * depth * (1.0 + 0.4 * numpy.sin(along * cleat_rhythm))
		return ruts

	def blurred_heights(self, radius):
		margin = int(radius / self.width * self.columns * 3) + 2
		padded = numpy.pad(self.heights, margin, mode="reflect" if margin < self.rows else "symmetric")
		spacing = self.width / (self.columns - 1)
		across = numpy.fft.rfftfreq(padded.shape[1], spacing)
		up = numpy.fft.fftfreq(padded.shape[0], spacing)[:, None]
		keep = numpy.exp(-2.0 * (numpy.pi * radius) ** 2 * (across ** 2 + up ** 2))
		blurred = numpy.fft.irfft2(numpy.fft.rfft2(padded) * keep, padded.shape)
		return blurred[margin:-margin, margin:-margin]

	def steepness(self):
		spacing = self.width / (self.columns - 1)
		up, across = numpy.gradient(self.heights, spacing)
		return numpy.hypot(across, up)

	def paint(self, color, amount=1.0):
		share = numpy.broadcast_to(amount, self.x.shape)[..., None]
		self.colors = blend(self.colors, numpy.array(color), share)

	def paint_ground(self):
		patches = layered_noise(self.x * 0.5, self.y * 0.5, self.seed + 40, 5, 0.6)
		self.paint(Constants.SAND)
		self.paint(Constants.DARK_SAND, smoothstep(0.0, 0.8, patches) * 0.55)
		self.paint(Constants.LIGHT_SAND, smoothstep(0.0, 0.8, -patches) * 0.5)

	def mottle(self, strength, frequency, seed_shift=50):
		patches = layered_noise(self.x * frequency, self.y * frequency, self.seed + seed_shift, 5, 0.6)
		self.colors *= (1.0 + strength * patches)[..., None]

	def shade_hollows(self, strength):
		shade = numpy.ones_like(self.x)
		for radius in (0.04, 0.12, 0.35):
			hollow = (self.heights - self.blurred_heights(radius)) / radius
			shade *= numpy.clip(1.0 + strength * hollow, 0.55, 1.25)
		shaded = self.colors * numpy.clip(shade, 0.45, 1.18)[..., None]
		self.colors = shaded / numpy.maximum(shaded.max(axis=-1, keepdims=True), 1.0)

	def surface(self):
		points = numpy.column_stack((self.x.ravel(), self.y.ravel(), self.heights.ravel()))
		numbers = numpy.arange(self.columns * self.rows).reshape(self.rows, self.columns)
		faces = numpy.stack((numbers[:-1, :-1], numbers[:-1, 1:], numbers[1:, 1:], numbers[1:, :-1]), axis=-1)
		return points, faces.reshape(-1, 4), self.colors.reshape(-1, 3)

	def skirt(self, thickness, top_color, bottom_color):
		numbers = numpy.arange(self.columns * self.rows).reshape(self.rows, self.columns)
		border = numpy.concatenate((numbers[0, :-1], numbers[:-1, -1], numbers[-1, :0:-1], numbers[:0:-1, 0]))
		top = numpy.column_stack((self.x.ravel(), self.y.ravel(), self.heights.ravel()))[border]
		levels = 7
		floor = self.heights.min() - thickness
		rings, colors = [], []
		for level in range(levels):
			share = level / (levels - 1)
			ring = top.copy()
			ring[:, 2] = blend(top[:, 2], floor, share)
			rings.append(ring)
			layer = blend(numpy.array(top_color), numpy.array(bottom_color), share) * (1.0 if level % 2 else 0.82)
			colors.append(numpy.tile(layer, (len(border), 1)))
		count = len(border)
		start = numpy.arange(count)
		following = (start + 1) % count
		faces = [numpy.column_stack((start + level * count + count, following + level * count + count,
									 following + level * count, start + level * count)) for level in range(levels - 1)]
		return numpy.concatenate(rings), numpy.concatenate(faces), numpy.concatenate(colors)
