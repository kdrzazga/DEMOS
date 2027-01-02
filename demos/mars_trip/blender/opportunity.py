from demos.mars_trip.globals import Constants
from machine_parts import solar_panel, suspension, wheel
from solid import Solid


class Opportunity:

	def __init__(self):
		self.wheel_radius = 0.13
		self.wheel_width = 0.17
		self.wheel_places = (0.66, -0.06, -0.62)
		self.wheel_side = 0.52
		self.deck_height = 0.62

	def _deck(self):
		deck = Solid()
		outlines = [[(-0.48, -0.40), (0.52, -0.30), (0.52, 0.30), (-0.48, 0.40)], [(-1.05, -0.20), (-0.50, -0.38), (-0.50, 0.38), (-1.05, 0.20)],
					[(-0.48, 0.42), (0.36, 0.34), (0.10, 1.12), (-0.42, 1.12)], [(-0.42, -1.12), (0.10, -1.12), (0.36, -0.34), (-0.48, -0.42)]]
		for outline in outlines:
			deck.merge(solar_panel(outline, self.deck_height, 0.022, 0.066))
		return deck

	def _mast(self):
		mast = Solid()
		x, y = 0.42, 0.0
		mast.rod((x, y, 0.62), (x, y, 0.74), 0.075, Constants.WHITE, 20)
		mast.rod((x, y, 0.74), (x, y, 1.30), 0.045, Constants.WHITE, 20)
		mast.rod((x, y, 1.26), (x, y, 1.34), 0.062, Constants.METAL, 20)
		mast.box((x, y, 1.37), (0.12, 0.44, 0.07), Constants.WHITE)
		mast.box((x, y, 1.45), (0.08, 0.34, 0.07), Constants.DARK_METAL)
		for side, size in ((-0.17, 0.040), (0.17, 0.040), (-0.08, 0.026), (0.08, 0.026)):
			mast.rod((x + 0.05, side, 1.38), (x + 0.12, side, 1.38), size, Constants.WHITE, 18)
			mast.rod((x + 0.12, side, 1.38), (x + 0.124, side, 1.38), size * 0.75, Constants.BLACK, 18)
		return mast

	def _antennas(self):
		antennas = Solid()
		antennas.rod((-0.30, 0.22, 0.64), (-0.30, 0.22, 1.16), 0.014, Constants.WHITE, 12)
		antennas.rod((-0.30, 0.22, 1.08), (-0.30, 0.22, 1.18), 0.024, Constants.METAL, 12)
		antennas.rod((-0.28, -0.24, 0.64), (-0.28, -0.24, 0.76), 0.035, Constants.METAL, 14)
		antennas.rod((-0.28, -0.24, 0.83), (-0.25, -0.26, 0.855), 0.145, Constants.GOLD, 32)
		antennas.rod((-0.28, -0.24, 0.75), (-0.28, -0.24, 0.83), 0.022, Constants.DARK_METAL, 12)
		return antennas

	def _arm(self):
		arm = Solid()
		shoulder, elbow, wrist = (0.48, 0.18, 0.44), (0.86, 0.24, 0.52), (1.02, 0.02, 0.36)
		arm.rod(shoulder, elbow, 0.022, Constants.METAL, 12)
		arm.rod(elbow, wrist, 0.019, Constants.METAL, 12)
		for joint in (shoulder, elbow, wrist):
			arm.rod((joint[0], joint[1], joint[2] - 0.04), (joint[0], joint[1], joint[2] + 0.04), 0.034, Constants.DARK_METAL, 14)
		for reach_x, reach_y in ((0.10, 0.0), (-0.07, 0.07), (0.0, -0.11)):
			arm.rod(wrist, (wrist[0] + reach_x, wrist[1] + reach_y, wrist[2] - 0.02), 0.030, Constants.FRAME, 14)
		return arm

	def wheels(self):
		return [wheel((place, side * self.wheel_side, self.wheel_radius), self.wheel_radius, self.wheel_width, Constants.METAL, Constants.FRAME)
				for side in (-1.0, 1.0) for place in self.wheel_places]

	def shape(self):
		rover = Solid()
		rover.box((0.02, 0.0, 0.45), (0.86, 0.50, 0.24), Constants.DARK_GOLD, Constants.GOLD)
		rover.box((0.02, 0.0, 0.585), (0.94, 0.56, 0.05), Constants.GOLD, Constants.FRAME)
		for part in (self._deck(), self._mast(), self._antennas(), self._arm()):
			rover.merge(part)
		for side in (-1.0, 1.0):
			rover.merge(suspension(side, self.wheel_places, self.wheel_side, self.wheel_radius, (0.16, 0.34, 0.44), (-0.34, 0.34, 0.37), 0.022))
		return rover
