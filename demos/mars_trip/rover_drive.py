import math
import os

import numpy

from demos.mars_trip.mars_model import MODELS_FOLDER
from demos.mars_trip.motion import middle_of, turned_around


class GroundMap:

	def __init__(self, positions):
		self.low = positions[:, (0, 2)].min(axis=0)
		self.high = positions[:, (0, 2)].max(axis=0)
		self.cell = max(0.06, 2.4 * math.sqrt(numpy.prod(self.high - self.low) / len(positions)))
		self.shape = tuple(numpy.ceil((self.high - self.low) / self.cell).astype(int))
		places = numpy.minimum(((positions[:, (0, 2)] - self.low) / self.cell).astype(int), numpy.array(self.shape) - 1)
		numbers = places[:, 0] * self.shape[1] + places[:, 1]
		size = self.shape[0] * self.shape[1]
		totals = numpy.bincount(numbers, positions[:, 1], size)
		self.heights = (totals / numpy.maximum(numpy.bincount(numbers, minlength=size), 1)).reshape(self.shape)
		self.slopes = numpy.hypot(*numpy.gradient(self.heights, self.cell))

	def sample(self, grid, x, z):
		column = numpy.clip((x - self.low[0]) / self.cell - 0.5, 0.0, self.shape[0] - 1.001)
		row = numpy.clip((z - self.low[1]) / self.cell - 0.5, 0.0, self.shape[1] - 1.001)
		left, near = numpy.floor(column).astype(int), numpy.floor(row).astype(int)
		across, up = column - left, row - near
		return ((grid[left, near] * (1.0 - across) + grid[left + 1, near] * across) * (1.0 - up)
				+ (grid[left, near + 1] * (1.0 - across) + grid[left + 1, near + 1] * across) * up)

	def height(self, x, z):
		return self.sample(self.heights, x, z)

	def slope(self, x, z):
		return self.sample(self.slopes, x, z)

	def contains(self, x, z):
		return (x > self.low[0]) & (x < self.high[0]) & (z > self.low[1]) & (z < self.high[1])


class RoverDrive:

	def __init__(self, file_name, start):
		self.start = start
		self.speed = 0.0125 * math.sqrt(start.front + start.rear)
		self.steepest_slope = 0.5
		self.climbable_share = 0.5
		self.safety_gap = 0.03
		self.ground_parts = ("terrain", "base")
		self.travelled = 0.0
		self.blocked_by = None
		turn = math.radians(start.turn)
		self.origin = numpy.array((start.place[0], -start.place[1]))
		self.forward = numpy.array((math.cos(turn), -math.sin(turn)))
		self.sideways = numpy.array((-math.sin(turn), -math.cos(turn)))
		with numpy.load(os.path.join(MODELS_FOLDER, file_name + ".npz")) as arrays:
			names = [str(name) for name in arrays["parts"]]
			self.ground = GroundMap(arrays["positions_%d" % names.index("terrain")])
			obstacles = [(name, arrays["positions_%d" % number], arrays["indices_%d" % number])
						 for number, name in enumerate(names) if name not in self.ground_parts and not name.startswith("rover")]
			self.wheel_centers = {name: middle_of(arrays["positions_%d" % number])
								  for number, name in enumerate(names) if name.startswith("rover_wheel")}
		self.start_height = self.ground.height(*self.origin)
		self.farthest, self.front_obstacle = self._reach(1.0, start.front, obstacles)
		self.rearmost, self.rear_obstacle = self._reach(-1.0, start.rear, obstacles)
		self.rearmost = -self.rearmost

	def _surface_points(self, positions, indices):
		triangles = positions[indices.reshape(-1, 3)]
		starts = triangles.reshape(-1, 3)
		ends = numpy.roll(triangles, -1, axis=1).reshape(-1, 3)
		lengths = numpy.linalg.norm(ends - starts, axis=1)
		points = [starts]
		for share in numpy.linspace(0.05, 0.95, 19):
			long_edges = lengths > 0.08
			points.append(starts[long_edges] + (ends[long_edges] - starts[long_edges]) * share)
		return numpy.concatenate(points)

	def _reach(self, direction, nose, obstacles):
		reach, obstacle = self._ground_reach(direction, nose)
		for name, positions, indices in obstacles:
			points = self._surface_points(positions, indices)
			offsets = points[:, (0, 2)] - self.origin
			ahead, aside = offsets @ self.forward * direction, offsets @ self.sideways
			height = points[:, 1] - self.ground.height(points[:, 0], points[:, 2])
			in_the_way = (ahead > 0.0) & (numpy.abs(aside) < self.start.half_width + self.safety_gap)
			in_the_way &= height > self.start.wheel_radius * self.climbable_share
			if in_the_way.any():
				distance = max(0.0, float(ahead[in_the_way].min()) - nose - self.safety_gap)
				if distance < reach:
					reach, obstacle = distance, name.split("_")[0]
		return reach, obstacle

	def _ground_reach(self, direction, nose):
		aside = numpy.linspace(-self.start.half_width, self.start.half_width, 25)
		for ahead in numpy.arange(nose, 20.0, 0.02):
			places = self.origin + self.forward * direction * ahead + self.sideways * aside[:, None]
			x, z = places[:, 0], places[:, 1]
			if not self.ground.contains(x, z).all():
				return max(0.0, ahead - nose - self.safety_gap), "edge"
			if (self.ground.slope(x, z) > self.steepest_slope).any():
				return max(0.0, ahead - nose - self.safety_gap), "steep ground"
		return 0.0, "edge"

	def drive(self, direction):
		wanted = self.travelled + direction * self.speed
		self.travelled = min(self.farthest, max(self.rearmost, wanted))
		self.blocked_by = None
		if wanted > self.farthest:
			self.blocked_by = self.front_obstacle
		elif wanted < self.rearmost:
			self.blocked_by = self.rear_obstacle

	def placements(self):
		body = self.placement()
		axle = numpy.cross((0.0, 1.0, 0.0), (self.forward[0], 0.0, self.forward[1]))
		rolled = self.travelled / self.start.wheel_radius
		wheels = {name: body @ turned_around(center, axle, rolled) for name, center in self.wheel_centers.items()}
		return {"rover": body, **wheels}

	def placement(self):
		x, z = self.origin + self.forward * self.travelled
		half_length, half_width = self.start.front * 0.7, self.start.half_width * 0.85
		ends = [self.ground.height(x + self.forward[0] * step, z + self.forward[1] * step) for step in (-half_length, half_length)]
		sides = [self.ground.height(x + self.sideways[0] * step, z + self.sideways[1] * step) for step in (-half_width, half_width)]
		ahead = numpy.array((self.forward[0], (ends[1] - ends[0]) / (2.0 * half_length), self.forward[1]))
		ahead /= numpy.linalg.norm(ahead)
		aside = numpy.array((self.sideways[0], (sides[1] - sides[0]) / (2.0 * half_width), self.sideways[1]))
		up = numpy.cross(ahead, aside)
		up /= numpy.linalg.norm(up) * (1.0 if up[1] > 0.0 else -1.0)
		aside = numpy.cross(up, ahead) * (1.0 if numpy.cross(up, ahead) @ aside > 0.0 else -1.0)
		level = numpy.array(((self.forward[0], 0.0, self.forward[1]), (0.0, 1.0, 0.0), (self.sideways[0], 0.0, self.sideways[1])))
		rotation = numpy.array((ahead, up, aside)).T @ level
		place = numpy.array((x, (sum(ends) + sum(sides)) / 4.0, z))
		matrix = numpy.eye(4)
		matrix[:3, :3] = rotation
		matrix[:3, 3] = place - rotation @ numpy.array((self.origin[0], self.start_height, self.origin[1]))
		return matrix
