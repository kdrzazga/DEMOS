from demos.mars_trip.globals import Constants
from machine_parts import solar_panel
from solid import Solid


class Ingenuity:

	def __init__(self):
		self.blade_length = 0.60
		self.foot_reach = 0.29

	def _rotor(self, height, turn, pitch):
		rotor = Solid()
		rotor.rod((0.0, 0.0, height - 0.022), (0.0, 0.0, height + 0.022), 0.032, Constants.DARK_METAL, 18)
		outline = [(0.03, -0.012), (0.16, -0.045), (0.34, -0.042), (0.58, -0.018), (self.blade_length, 0.0), (0.58, 0.014), (0.34, 0.030),
				   (0.16, 0.032), (0.03, 0.012)]
		for half_turn in (0.0, 180.0):
			blade = Solid()
			blade.prism(outline, -0.004, 0.004, Constants.DARK_METAL)
			rotor.merge(blade.placed(tilt_x=pitch, turn=turn + half_turn, position=(0.0, 0.0, height)))
		return rotor

	def _legs(self):
		legs = Solid()
		for side_x in (-1.0, 1.0):
			for side_y in (-1.0, 1.0):
				hip = (side_x * 0.065, side_y * 0.065, 0.315)
				knee = (side_x * 0.155, side_y * 0.155, 0.185)
				foot = (side_x * self.foot_reach, side_y * self.foot_reach, 0.012)
				legs.rod(hip, knee, 0.0105, Constants.BLACK, 12)
				legs.rod(knee, foot, 0.0080, Constants.DARK_METAL, 12, 0.0060)
				legs.rod((foot[0], foot[1], 0.0), (foot[0], foot[1], 0.014), 0.026, Constants.METAL, 16)
		return legs

	def rotors(self):
		return {"lower": self._rotor(0.400, 24.0, 11.0), "upper": self._rotor(0.480, -38.0, -11.0)}

	def shape(self):
		helicopter = Solid()
		helicopter.box((0.0, 0.0, 0.235), (0.150, 0.135, 0.135), Constants.METAL, Constants.WHITE)
		helicopter.box((0.0, 0.0, 0.312), (0.175, 0.160, 0.016), Constants.DARK_METAL)
		helicopter.rod((0.076, 0.0, 0.215), (0.084, 0.0, 0.215), 0.020, Constants.BLACK, 14)
		helicopter.rod((0.0, 0.0, 0.31), (0.0, 0.0, 0.56), 0.013, Constants.METAL, 16)
		helicopter.merge(self._legs())
		helicopter.merge(solar_panel([(-0.21, -0.083), (0.21, -0.083), (0.21, 0.083), (-0.21, 0.083)], 0.560, 0.010, 0.040, 0.003))
		helicopter.rod((0.0, 0.0, 0.575), (0.0, 0.0, 0.680), 0.0025, Constants.BLACK, 6)
		return helicopter
