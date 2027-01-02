import math

from demos.mars_trip.globals import Constants
from perseverance import Perseverance
from solid import Solid


class Curiosity(Perseverance):

	def __init__(self):
		super().__init__()
		self.wheel_radius = 0.25
		self.wheel_width = 0.42
		self.strut_color = Constants.DARK_METAL
		self.rim_corners = 48
		self.tread_count = 24
		self.spoke_count = 6

	def _rim(self):
		rim = Solid()
		half = self.wheel_width / 2.0
		rings = ((self.wheel_radius * 0.96, -half), (self.wheel_radius * 0.96, half), (self.wheel_radius * 0.88, half), (self.wheel_radius * 0.88, -half))
		corners = self.rim_corners
		points = [(math.cos(math.tau * corner / corners) * radius, y, math.sin(math.tau * corner / corners) * radius)
				  for radius, y in rings for corner in range(corners)]
		faces = []
		for ring in range(4):
			following_ring = (ring + 1) % 4
			for corner in range(corners):
				following = (corner + 1) % corners
				faces.append((ring * corners + corner, following_ring * corners + corner, following_ring * corners + following, ring * corners + following))
		rim.add(points, faces, Constants.DARK_METAL)
		return rim

	def _wheel(self, center):
		result = self._rim()
		half = self.wheel_width / 2.0
		surface = self.wheel_radius * 0.965
		zigzag = [(-1.0, 0.0), (-0.5, 0.11), (0.0, 0.0), (0.5, 0.11), (1.0, 0.0)]
		for tread in range(self.tread_count):
			angle = math.tau * tread / self.tread_count
			ridge = [(math.cos(angle + bend) * surface, share * half, math.sin(angle + bend) * surface) for share, bend in zigzag]
			for start, end in zip(ridge, ridge[1:]):
				result.rod(start, end, 0.011, Constants.BLACK, 6)
		result.rod((0.0, -half * 0.55, 0.0), (0.0, half * 0.55, 0.0), self.wheel_radius * 0.26, Constants.METAL, 20)
		for spoke in range(self.spoke_count):
			angle = math.tau * spoke / self.spoke_count
			curve = [(math.cos(angle + bend) * self.wheel_radius * reach, math.sin(angle + bend) * self.wheel_radius * reach)
					 for reach, bend in ((0.24, 0.0), (0.50, 0.28), (0.74, 0.30), (0.90, 0.0))]
			for side in (-0.35, 0.35):
				for (x, z), (next_x, next_z) in zip(curve, curve[1:]):
					result.rod((x, side * half, z), (next_x, side * half, next_z), 0.012, Constants.METAL, 8)
		return result.placed(position=center)

	def wheels(self):
		return [self._wheel((place, side * self.wheel_side, self.wheel_radius)) for side in (-1.0, 1.0) for place in self.wheel_places]

	def _deck(self):
		deck = super()._deck()
		x, y = -0.62, -0.38
		for side_x in (-0.06, 0.06):
			for side_y in (-0.06, 0.06):
				deck.rod((x + side_x * 1.4, y + side_y * 1.4, 1.30), (x + side_x, y + side_y, 1.50), 0.012, Constants.METAL, 8)
		deck.rod((x, y, 1.48), (x, y, 1.84), 0.125, Constants.DARK_METAL, 26)
		return deck

	def _arm(self):
		arm = Solid()
		shoulder, elbow, wrist = (0.95, 0.30, 0.82), (1.40, 0.42, 1.34), (1.84, 0.16, 0.74)
		arm.rod(shoulder, elbow, 0.052, Constants.DARK_METAL, 14)
		arm.rod(elbow, wrist, 0.048, Constants.METAL, 14)
		for joint in (shoulder, elbow, wrist):
			arm.rod((joint[0], joint[1] - 0.09, joint[2]), (joint[0], joint[1] + 0.09, joint[2]), 0.082, Constants.DARK_METAL, 20)
		arm.rod((1.84, 0.16, 0.74), (1.84, 0.16, 0.50), 0.075, Constants.DARK_METAL, 18)
		for tool in range(5):
			angle = math.tau * tool / 5.0
			tip = (1.84 + math.cos(angle) * 0.22, 0.16 + math.sin(angle) * 0.22, 0.48)
			arm.rod((1.84, 0.16, 0.50), tip, 0.062, Constants.GOLD if tool == 1 else Constants.DARK_METAL, 16)
		return arm
