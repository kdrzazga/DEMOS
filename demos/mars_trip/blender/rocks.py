import bmesh
import numpy

from demos.mars_trip.globals import Constants
from noise import blend, layered_noise, smoothstep
from solid import Solid


class RockMaker:

	def __init__(self, seed):
		self.dice = numpy.random.default_rng(seed)
		self.stone_colors = Constants.STONES
		self.dust_color = Constants.SAND
		self.spheres = {}

	def _sphere(self, detail):
		if detail not in self.spheres:
			ball = bmesh.new()
			bmesh.ops.create_icosphere(ball, subdivisions=detail, radius=1.0)
			points = numpy.array([tuple(vertex.co) for vertex in ball.verts])
			faces = [tuple(vertex.index for vertex in face.verts) for face in ball.faces]
			ball.free()
			self.spheres[detail] = points, faces
		return self.spheres[detail]

	def rock(self, size, detail=3, cuts=9, dust=0.55, roughness=0.10, proportions=None):
		points, faces = self._sphere(detail)
		points = points.copy()
		for _ in range(cuts):
			facing = self.dice.normal(size=3)
			facing /= numpy.linalg.norm(facing)
			beyond = points @ facing - self.dice.uniform(0.45, 0.85)
			points -= numpy.outer(numpy.maximum(beyond, 0.0) * 0.94, facing)
		shift = self.dice.uniform(0.0, 50.0, 2)
		bumps = layered_noise(points[:, 0] * 2.2 + points[:, 2] * 1.3 + shift[0],
							  points[:, 1] * 2.2 - points[:, 2] * 1.7 + shift[1], 3, 4)
		points *= (1.0 + roughness * bumps)[:, None]
		if proportions is None:
			proportions = (self.dice.uniform(0.9, 1.5), self.dice.uniform(0.7, 1.1), self.dice.uniform(0.5, 0.95))
		stone = numpy.array(self.stone_colors[self.dice.integers(len(self.stone_colors))]) * self.dice.uniform(0.85, 1.2)
		facing_up = smoothstep(0.25, 0.75, points[:, 2] + 0.25 * bumps)
		colors = blend(stone, numpy.array(self.dust_color), (facing_up * dust)[:, None])
		colors *= (1.0 + 0.25 * bumps)[:, None]
		colors *= blend(0.5, 1.0, smoothstep(-0.35, 0.25, points[:, 2]))[:, None]
		rock = Solid()
		rock.add(points * numpy.array(proportions) * size, faces, numpy.clip(colors, 0.0, 1.0))
		return rock

	def strew(self, field, count, smallest, largest, keep_clear=(), crowding=2.6):
		pile = Solid()
		footprints = []
		while len(footprints) < count:
			size = smallest * (largest / smallest) ** (self.dice.random() ** crowding)
			x, y = self.dice.uniform(-0.49, 0.49) * field.width, self.dice.uniform(-0.49, 0.49) * field.depth
			if any(numpy.hypot(x - spot_x, y - spot_y) < radius + size for spot_x, spot_y, radius in keep_clear):
				continue
			detail = 4 if size > largest * 0.6 else 3 if size > largest * 0.25 else 2
			rock = self.rock(size, detail, dust=self.dice.uniform(0.15, 0.7))
			height = field.height_at(x, y) + size * self.dice.uniform(0.05, 0.3)
			pile.merge(rock.placed(turn=self.dice.uniform(0.0, 360.0), tilt_x=self.dice.uniform(-15, 15),
								   position=(x, y, height)))
			footprints.append((x, y, size))
		return pile, footprints


def settle_rocks(field, footprints, darkness=0.35):
	shade = numpy.ones_like(field.x)
	for x, y, size in footprints:
		reach = numpy.hypot(field.x - x, field.y - y) / size
		shade *= 1.0 - darkness * smoothstep(1.9, 0.9, reach)
		field.heights += size * 0.10 * numpy.exp(-(reach - 1.2) ** 2 * 5.0)
	field.colors *= shade[..., None]
