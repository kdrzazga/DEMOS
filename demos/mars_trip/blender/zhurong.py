import math

from demos.mars_trip.globals import Constants
from machine_parts import solar_panel, suspension, wheel
from solid import Solid


def round_outline(radius, corners, x=0.0, y=0.0):
	return [(x + radius * math.cos(math.tau * corner / corners), y + radius * math.sin(math.tau * corner / corners)) for corner in range(corners)]


class Zhurong:

	def __init__(self):
		self.wheel_radius = 0.16
		self.wheel_width = 0.21
		self.wheel_places = (0.86, 0.0, -0.86)
		self.wheel_side = 0.66
		self.deck_height = 0.80

	def _wings(self):
		wings = Solid()
		outline = [(0.06, -0.20), (0.62, -0.40), (0.88, -0.33), (1.00, -0.12), (1.00, 0.12), (0.88, 0.33), (0.62, 0.40), (0.06, 0.20)]
		for turn in (52.0, 128.0, 232.0, 308.0):
			angle = math.radians(turn)
			wing = solar_panel(outline, 0.0, 0.020, 0.058)
			wing.rod((-0.10, 0.0, 0.005), (0.08, 0.0, 0.005), 0.028, Constants.DARK_METAL, 12)
			wings.merge(wing.placed(turn=turn, tilt_y=-3.0, position=(math.cos(angle) * 0.60, math.sin(angle) * 0.60, self.deck_height + 0.02)))
		return wings

	def _mast(self):
		mast = Solid()
		x = 0.48
		mast.rod((x, 0.0, 0.82), (x, 0.0, 0.98), 0.060, Constants.DARK_METAL, 20)
		mast.rod((x, 0.0, 0.98), (x, 0.0, 1.62), 0.036, Constants.DARK_METAL, 20)
		mast.rod((x, -0.14, 1.66), (x, 0.14, 1.66), 0.050, Constants.METAL, 20)
		mast.box((x, 0.0, 1.76), (0.10, 0.42, 0.05), Constants.DARK_METAL)
		for side in (-0.17, 0.0, 0.17):
			mast.box((x + 0.02, side, 1.82), (0.13, 0.085, 0.085), Constants.GOLD)
			mast.rod((x + 0.085, side, 1.82), (x + 0.125, side, 1.82), 0.030, Constants.BLACK, 16)
		return mast

	def _deck(self):
		deck = Solid()
		top = self.deck_height
		deck.prism(round_outline(0.60, 28), top - 0.05, top, Constants.GOLD)
		for side in (-0.24, 0.24):
			deck.prism(round_outline(0.205, 28, -0.10, side), top, top + 0.012, Constants.WHITE)
			deck.prism(round_outline(0.175, 28, -0.10, side), top + 0.012, top + 0.018, Constants.METAL)
		deck.rod((0.44, -0.30, top), (0.44, -0.30, top + 0.28), 0.085, Constants.GOLD, 26)
		deck.rod((0.40, 0.32, top), (0.40, 0.32, top + 0.10), 0.070, Constants.DARK_METAL, 20)
		deck.box((0.40, 0.32, top + 0.20), (0.15, 0.17, 0.20), Constants.WHITE)
		deck.rod((0.475, 0.32, top + 0.20), (0.485, 0.32, top + 0.20), 0.060, Constants.BLACK, 20)
		return deck

	def wheels(self):
		return [wheel((place, side * self.wheel_side, self.wheel_radius), self.wheel_radius, self.wheel_width, Constants.METAL, Constants.DARK_METAL, 20)
				for side in (-1.0, 1.0) for place in self.wheel_places]

	def shape(self):
		rover = Solid()
		rover.box((0.0, 0.0, 0.62), (1.05, 0.70, 0.28), Constants.DARK_GOLD, Constants.GOLD)
		for side in (-0.20, 0.16):
			rover.box((0.55, side, 0.60), (0.08, 0.15, 0.17), Constants.GOLD)
		for part in (self._deck(), self._wings(), self._mast()):
			rover.merge(part)
		for side in (-1.0, 1.0):
			rover.merge(suspension(side, self.wheel_places, self.wheel_side, self.wheel_radius, (0.22, 0.42, 0.56), (-0.42, 0.42, 0.48), 0.028))
		return rover


class ZhurongLander:

	def __init__(self):
		self.platform_radius = 0.84
		self.platform_bottom = 0.66
		self.platform_top = 0.78
		self.ramp_end = 2.55

	def _legs(self):
		legs = Solid()
		for turn in (45.0, 135.0, 225.0, 315.0):
			leg = Solid()
			leg.rod((0.62, 0.0, 0.68), (1.08, 0.0, 0.08), 0.050, Constants.WHITE, 18)
			for side in (-0.26, 0.26):
				leg.rod((0.46, side, 0.66), (1.00, 0.0, 0.16), 0.028, Constants.WHITE, 14)
			leg.rod((1.08, 0.0, 0.05), (1.08, 0.0, 0.10), 0.10, Constants.GOLD, 24, 0.06)
			leg.rod((1.08, 0.0, 0.0), (1.08, 0.0, 0.05), 0.12, Constants.WHITE, 28, 0.17)
			legs.merge(leg.placed(turn=turn))
		return legs

	def _ramps(self):
		ramps = Solid()
		start_x, start_z, end_x, end_z = 0.78, self.platform_top, self.ramp_end, 0.03
		for inner, outer in ((0.16, 0.46), (-0.46, -0.16)):
			for side in (inner, outer):
				ramps.rod((start_x, side, start_z), (end_x, side, end_z), 0.016, Constants.METAL, 12)
				ramps.rod((start_x, side, start_z + 0.08), (end_x - 0.12, side, end_z + 0.09), 0.009, Constants.METAL, 8)
				for step in range(9):
					share = (step + 0.5) / 9.0
					x, z = start_x + (end_x - start_x) * share, start_z + (end_z - start_z) * share
					ramps.rod((x, side, z), (x, side, z + 0.08), 0.007, Constants.METAL, 8)
			ramps.rod((end_x, inner, end_z), (end_x, outer, end_z), 0.016, Constants.METAL, 12)
			ramps.rod((start_x, inner, start_z), (start_x, outer, start_z), 0.016, Constants.METAL, 12)
		return ramps

	def _equipment(self):
		equipment = Solid()
		top = self.platform_top
		for x, y, width, depth, height, color in ((-0.10, 0.28, 0.34, 0.24, 0.18, Constants.DARK_METAL), (0.26, 0.32, 0.24, 0.22, 0.17, Constants.BLACK),
												  (-0.02, -0.30, 0.20, 0.16, 0.12, Constants.GOLD), (0.28, -0.34, 0.16, 0.18, 0.15, Constants.METAL),
												  (-0.52, 0.10, 0.20, 0.30, 0.10, Constants.FRAME), (0.56, 0.0, 0.14, 0.22, 0.09, Constants.DARK_METAL)):
			equipment.box((x, y, top + height / 2.0), (width, depth, height), color)
		for x, y in ((-0.38, -0.34), (-0.56, -0.12), (-0.40, 0.44)):
			equipment.rod((x, y, top), (x, y, top + 0.07), 0.05, Constants.METAL, 20, 0.11)
			equipment.rod((x, y, top + 0.07), (x, y, top + 0.15), 0.11, Constants.METAL, 20, 0.05)
		corners = round_outline(self.platform_radius * 0.95, 16)
		for (x, y), (next_x, next_y) in zip(corners, corners[1:] + corners[:1]):
			equipment.rod((x, y, top), (x, y, top + 0.13), 0.012, Constants.WHITE, 8)
			equipment.rod((x, y, top + 0.13), (next_x, next_y, top + 0.13), 0.010, Constants.METAL, 8)
		for turn in range(0, 360, 45):
			nozzle = Solid()
			nozzle.rod((0.80, 0.0, 0.70), (0.93, 0.0, 0.66), 0.030, Constants.DARK_METAL, 14, 0.055)
			if turn:
				equipment.merge(nozzle.placed(turn=turn + 22.5))
		return equipment

	def _flag(self):
		flag = Solid()
		y = -0.80
		flag.box((0.0, y, 0.53), (0.44, 0.012, 0.29), Constants.FLAG_RED)
		flag.box((-0.14, y - 0.008, 0.60), (0.055, 0.006, 0.055), Constants.GOLD)
		for x, z in ((-0.07, 0.645), (-0.045, 0.610), (-0.045, 0.570), (-0.07, 0.540)):
			flag.box((x, y - 0.008, z), (0.018, 0.006, 0.018), Constants.GOLD)
		return flag

	def shape(self):
		lander = Solid()
		lander.prism(round_outline(self.platform_radius, 16), self.platform_bottom, self.platform_top, Constants.WHITE)
		lander.prism(round_outline(0.52, 16), 0.46, self.platform_bottom, Constants.DARK_GOLD)
		lander.rod((0.0, 0.0, 0.48), (0.0, 0.0, 0.26), 0.09, Constants.DARK_METAL, 24, 0.20)
		for part in (self._legs(), self._ramps(), self._equipment(), self._flag()):
			lander.merge(part)
		return lander
