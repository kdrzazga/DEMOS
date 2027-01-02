import math

import bpy
import numpy

from demos.mars_trip.globals import Constants
from noise import blend, layered_noise, smoothstep
from rocks import RockMaker
from solid import Solid, turned


class PathfinderLander:

	def __init__(self):
		self.side = 1.0
		self.inner_radius = self.side / (2.0 * math.sqrt(3.0))
		self.frame = Constants.FRAME
		self.cell = Constants.SOLAR_CELL
		self.cell_top = Constants.SOLAR_CELL_TOP
		self.gold = Constants.GOLD
		self.white = Constants.WHITE
		self.dark = Constants.BLACK
		self.cloth = Constants.AIRBAG
		self.dust = Constants.SAND
		self.open_share = 0.62
		self.petal_turns = (30.0, 150.0, 270.0)

	def _petal(self, with_cells):
		half = self.side / 2.0
		tip = self.side * math.sqrt(3.0) / 2.0
		petal = Solid()
		petal.prism([(0.0, -half), (tip * 0.94, -0.07), (tip * 0.94, 0.07), (0.0, half)], 0.0, 0.035, self.frame)
		if with_cells:
			size = 0.064
			for column in range(12):
				for row in range(-7, 8):
					x, y = 0.055 + column * size * 1.04, row * size * 1.04
					allowed = half * (1.0 - (x + size * 0.5) / (tip * 1.02)) + 0.012
					if abs(y) + size * 0.5 < allowed:
						petal.box((x, y, 0.037), (size * 0.95, size * 0.95, 0.005), self.cell, self.cell_top)
		return petal

	def _airbags(self, turn):
		tip = self.side * math.sqrt(3.0) / 2.0
		half = self.side / 2.0
		dice = numpy.random.default_rng(int(turn) + 3)
		spots = []
		for share in numpy.linspace(0.04, self.open_share if turn == self.petal_turns[2] else 1.0, 8):
			for side in (-1.0, 1.0):
				x, y = tip * share, side * (half * (1.0 - share) + 0.05)
				spots.append((x, y, dice.uniform(0.10, 0.17)))
		maker = RockMaker(int(turn) + 9)
		heap = Solid()
		for x, y, size in spots:
			lump = maker.rock(size, 3, 0, 0.0, 0.25, (1.25, 1.05, 0.75))
			heap.merge(lump.placed(turn=dice.uniform(0, 360), position=(x, y, 0.005)))
		mesh = bpy.data.meshes.new("heap")
		mesh.from_pydata(heap.points.tolist(), [], heap.faces)
		lumps = bpy.data.objects.new("heap", mesh)
		bpy.context.scene.collection.objects.link(lumps)
		joining = lumps.modifiers.new("join", "REMESH")
		joining.mode = "VOXEL"
		joining.voxel_size = 0.018
		relaxing = lumps.modifiers.new("relax", "SMOOTH")
		relaxing.factor = 0.5
		relaxing.iterations = 10
		bpy.context.view_layer.update()
		cloth = lumps.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
		points = numpy.array([tuple(vertex.co) for vertex in cloth.vertices])
		normals = numpy.array([tuple(vertex.normal) for vertex in cloth.vertices])
		faces = [tuple(polygon.vertices) for polygon in cloth.polygons]
		bpy.data.objects.remove(lumps)
		folds = layered_noise(points[:, 0] * 4.0 + points[:, 2] * 3.0, points[:, 1] * 4.0 - points[:, 2] * 3.0, int(turn) + 21, 3)
		creases = 1.0 - numpy.abs(layered_noise(points[:, 0] * 10.0 - points[:, 2] * 6.0, points[:, 1] * 10.0, int(turn) + 31, 2))
		points += normals * (0.030 * folds + 0.014 * creases)[:, None]
		colors = blend(numpy.array(self.cloth), numpy.array(self.dust), (smoothstep(0.06, -0.05, points[:, 2]) * 0.8)[:, None])
		colors = colors * (0.72 + 0.30 * creases + 0.12 * folds)[:, None]
		bags = Solid()
		bags.add(points, faces, numpy.clip(colors, 0.0, 1.0))
		return bags

	def _ramp(self):
		ramp = Solid()
		length, width = 1.05, 0.34
		ramp.box((length / 2.0, 0.0, 0.0), (length, width, 0.008), self.gold)
		for side in (-1.0, 1.0):
			ramp.rod((0.0, side * width / 2.0, 0.008), (length, side * width / 2.0, 0.008), 0.014, self.white, 10)
		for line in range(1, 10):
			ramp.box((length * line / 10.0, 0.0, 0.006), (0.006, width * 0.96, 0.006), Constants.DARK_GOLD)
		return ramp

	def _instruments(self):
		tools = Solid()
		hexagon = [(0.17 * math.cos(math.tau * corner / 6.0), 0.17 * math.sin(math.tau * corner / 6.0)) for corner in range(6)]
		tools.prism(hexagon, 0.035, 0.20, self.gold)
		tools.prism(hexagon, 0.20, 0.215, self.white)
		tools.rod((0.0, 0.0, 0.21), (0.0, 0.0, 0.62), 0.030, self.dark, 16)
		for band in range(7):
			tools.rod((0.0, 0.0, 0.25 + band * 0.052), (0.0, 0.0, 0.262 + band * 0.052), 0.036, self.frame, 16)
		tools.rod((0.0, -0.055, 0.68), (0.0, 0.055, 0.68), 0.052, self.white, 20)
		for side in (-1.0, 1.0):
			tools.rod((0.045, side * 0.035, 0.68), (0.060, side * 0.035, 0.68), 0.014, self.dark, 14)
		tools.rod((-0.02, 0.10, 0.21), (-0.06, 0.20, 0.36), 0.010, self.white, 10)
		tools.rod((-0.060, 0.200, 0.360), (-0.072, 0.214, 0.385), 0.125, self.white, 32, 0.135)
		tools.rod((-0.072, 0.214, 0.385), (-0.073, 0.2155, 0.388), 0.118, Constants.FRAME, 32)
		tools.rod((0.09, -0.11, 0.21), (0.09, -0.11, 0.62), 0.006, self.white, 8)
		return tools

	def _mast(self):
		mast = Solid()
		mast.rod((0.62, 0.0, 0.035), (0.62, 0.0, 1.05), 0.010, self.white, 10)
		for height in (0.45, 0.70, 0.95):
			mast.rod((0.62, 0.0, height), (0.70, 0.0, height + 0.03), 0.016, self.gold, 10, 0.003)
		return mast

	def parts(self):
		lander, bags = Solid(), Solid()
		corner = self.side / math.sqrt(3.0)
		lander.prism([(corner * math.cos(math.radians(angle)), corner * math.sin(math.radians(angle))) for angle in (90, 210, 330)],
					 0.0, 0.035, self.frame)
		lander.merge(self._instruments())
		for number, turn in enumerate(self.petal_turns):
			angle = math.radians(turn)
			hinge = (self.inner_radius * math.cos(angle), self.inner_radius * math.sin(angle), 0.07)
			lander.merge(self._petal(True).placed(turn=turn, tilt_y=3.0, position=hinge))
			bags.merge(self._airbags(turn).placed(turn=turn, position=(hinge[0], hinge[1], 0.05)))
			if number == 1:
				lander.merge(self._mast().placed(turn=turn, position=hinge))
		angle = math.radians(self.petal_turns[2])
		start = self.inner_radius + 0.48
		lander.merge(self._ramp().placed(turn=self.petal_turns[2], tilt_y=9.0,
										 position=(start * math.cos(angle), start * math.sin(angle), 0.19)))
		return lander, bags
