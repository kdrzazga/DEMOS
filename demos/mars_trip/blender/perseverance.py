import math

from demos.mars_trip.globals import Constants
from machine_parts import suspension, wheel
from solid import Solid


class Perseverance:

	def __init__(self):
		self.wheel_radius = 0.27
		self.wheel_width = 0.34
		self.wheel_places = (1.12, 0.02, -1.08)
		self.wheel_side = 1.12
		self.strut_color = Constants.METAL

	def _mast(self):
		mast = Solid()
		x, y = 0.72, -0.40
		mast.rod((x, y, 1.12), (x, y, 1.24), 0.11, Constants.DARK_METAL, 20)
		mast.rod((x, y, 1.24), (x, y, 1.86), 0.060, Constants.WHITE, 20)
		mast.rod((x, y, 1.80), (x, y, 1.92), 0.090, Constants.DARK_METAL, 20)
		mast.box((x + 0.02, y, 2.12), (0.34, 0.50, 0.30), Constants.WHITE)
		mast.rod((x + 0.18, y + 0.10, 2.14), (x + 0.25, y + 0.10, 2.14), 0.105, Constants.METAL, 26)
		mast.rod((x + 0.25, y + 0.10, 2.14), (x + 0.254, y + 0.10, 2.14), 0.082, Constants.BLACK, 26)
		for side in (-0.22, 0.22):
			mast.box((x + 0.08, y + side, 1.92), (0.16, 0.10, 0.12), Constants.DARK_METAL)
			mast.rod((x + 0.16, y + side, 1.92), (x + 0.19, y + side, 1.92), 0.034, Constants.BLACK, 16)
		return mast

	def _arm(self):
		arm = Solid()
		shoulder, elbow, wrist = (0.95, 0.30, 0.78), (1.50, 0.42, 1.10), (1.72, -0.06, 0.78)
		arm.rod(shoulder, elbow, 0.055, Constants.METAL, 14)
		arm.rod(elbow, wrist, 0.048, Constants.METAL, 14)
		for joint in (shoulder, elbow, wrist):
			arm.rod((joint[0], joint[1], joint[2] - 0.09), (joint[0], joint[1], joint[2] + 0.09), 0.080, Constants.DARK_METAL, 18)
		arm.rod((1.72, -0.20, 0.72), (1.72, 0.10, 0.72), 0.150, Constants.METAL, 22)
		arm.rod((1.72, -0.06, 0.72), (1.98, -0.06, 0.70), 0.060, Constants.GOLD, 16)
		arm.box((1.72, -0.28, 0.74), (0.20, 0.16, 0.22), Constants.WHITE)
		return arm

	def _power_source(self):
		source = Solid()
		start, end = (-0.98, 0.0, 0.98), (-1.50, 0.0, 1.16)
		source.rod(start, end, 0.17, Constants.DARK_METAL, 20)
		for fin in range(8):
			angle = math.tau * fin / 8.0
			sideways, up = math.cos(angle) * 0.23, math.sin(angle) * 0.23
			source.rod((start[0], sideways, start[2] + up), (end[0], sideways, end[2] + up), 0.022, Constants.METAL, 8)
		source.rod((-1.50, 0.0, 1.16), (-1.53, 0.0, 1.17), 0.19, Constants.WHITE, 20)
		return source

	def _deck(self):
		deck = Solid()
		deck.box((-0.05, 0.0, 1.10), (1.90, 1.24, 0.05), Constants.WHITE)
		hexagon = [(-0.42 + 0.27 * math.cos(math.tau * corner / 6), 0.34 + 0.27 * math.sin(math.tau * corner / 6)) for corner in range(6)]
		deck.rod((-0.42, 0.34, 1.12), (-0.42, 0.34, 1.26), 0.05, Constants.DARK_METAL, 14)
		deck.prism(hexagon, 1.26, 1.30, Constants.FRAME)
		deck.rod((-0.62, -0.38, 1.12), (-0.62, -0.38, 1.38), 0.085, Constants.METAL, 18)
		deck.rod((0.10, -0.15, 1.125), (0.10, -0.15, 1.15), 0.17, Constants.DARK_METAL, 28)
		for x, y, size in ((0.45, 0.38, 0.22), (0.05, 0.42, 0.14), (-0.15, -0.44, 0.18)):
			deck.box((x, y, 1.16), (size, size * 0.8, 0.09), Constants.DARK_METAL, Constants.METAL)
		for number in range(5):
			deck.rod((-0.85 + number * 0.09, -0.10, 1.13), (-0.85 + number * 0.09, 0.14, 1.13), 0.016, Constants.GOLD, 8)
		return deck

	def wheels(self):
		return [wheel((place, side * self.wheel_side, self.wheel_radius), self.wheel_radius, self.wheel_width, Constants.METAL, Constants.DARK_METAL, 40)
				for side in (-1.0, 1.0) for place in self.wheel_places]

	def shape(self):
		rover = Solid()
		rover.box((0.0, 0.0, 0.86), (1.75, 1.08, 0.44), Constants.WHITE)
		rover.box((0.0, 0.0, 0.63), (1.55, 0.90, 0.05), Constants.DARK_METAL)
		rover.box((0.89, 0.18, 0.86), (0.08, 0.50, 0.26), Constants.DARK_METAL)
		for number in range(4):
			rover.box((-0.55 + number * 0.34, -0.545, 0.88), (0.24, 0.02, 0.24), Constants.METAL)
			rover.box((-0.55 + number * 0.34, 0.545, 0.88), (0.24, 0.02, 0.24), Constants.METAL)
		for part in (self._deck(), self._mast(), self._arm(), self._power_source()):
			rover.merge(part)
		for side in (-1.0, 1.0):
			rover.merge(suspension(side, self.wheel_places, self.wheel_side, self.wheel_radius, (0.28, 0.66, 0.88), (-0.52, 0.66, 0.74), 0.045, self.strut_color))
		return rover
