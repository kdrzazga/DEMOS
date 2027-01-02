import math

from demos.mars_trip.globals import Constants
from solid import Solid


class Sojourner:

	def __init__(self):
		self.metal = Constants.METAL
		self.dark_metal = Constants.DARK_METAL
		self.gold = Constants.GOLD
		self.white = Constants.WHITE
		self.cell = Constants.SOLAR_CELL
		self.frame = Constants.FRAME
		self.black = Constants.BLACK
		self.wheel_radius = 0.065
		self.wheel_width = 0.079
		self.wheel_places = (0.235, 0.015, -0.225)
		self.wheel_side = 0.215

	def _wheel(self, center):
		wheel = Solid()
		x, y, z = center
		half = self.wheel_width / 2.0
		wheel.rod((x, y - half, z), (x, y + half, z), self.wheel_radius * 0.90, self.metal, 28)
		for side in (-1.0, 1.0):
			wheel.rod((x, y + side * half, z), (x, y + side * (half + 0.003), z), self.wheel_radius * 0.72, self.dark_metal, 24)
			wheel.rod((x, y + side * half, z), (x, y + side * (half + 0.010), z), self.wheel_radius * 0.24, self.gold, 14)
			for spoke in range(6):
				angle = math.tau * spoke / 6.0
				tip = self.wheel_radius * 0.72
				wheel.rod((x, y + side * (half + 0.004), z),
						  (x + math.cos(angle) * tip, y + side * (half + 0.004), z + math.sin(angle) * tip), 0.0035, self.metal, 6)
		for cleat in range(20):
			angle = math.tau * cleat / 20.0
			blade = Solid()
			blade.box((0.0, 0.0, self.wheel_radius * 0.94), (0.0035, self.wheel_width, self.wheel_radius * 0.14), self.metal)
			wheel.merge(blade.placed(tilt_y=math.degrees(angle), position=center))
		return wheel

	def _suspension(self, side):
		arms = Solid()
		front, middle, rear = self.wheel_places
		y = side * 0.150
		pivot = (-0.02, y, 0.155)
		bogie = (0.125, y, 0.135)
		arms.rod((pivot[0], side * 0.10, pivot[2]), (pivot[0], y + side * 0.008, pivot[2]), 0.016, self.dark_metal, 14)
		for start, end in ((pivot, bogie), (pivot, (rear, y, 0.135)), (bogie, (front, y, 0.135)), (bogie, (middle, y, 0.120))):
			arms.rod(start, end, 0.0085, self.metal, 10)
		arms.rod((bogie[0], y - 0.012, bogie[2]), (bogie[0], y + 0.012, bogie[2]), 0.014, self.gold, 14)
		for place in self.wheel_places:
			arms.rod((place, y, 0.140), (place, y, self.wheel_radius), 0.010, self.metal, 10)
			arms.rod((place, y, self.wheel_radius), (place, side * (self.wheel_side - self.wheel_width / 2.0), self.wheel_radius), 0.012,
					 self.dark_metal, 12)
		return arms

	def _solar_panel(self):
		panel = Solid()
		panel.box((0.0, 0.0, 0.232), (0.60, 0.40, 0.010), self.frame)
		across, along = 13, 8
		for column in range(across):
			for row in range(along):
				x, y = (column - (across - 1) / 2.0) * 0.0452, (row - (along - 1) / 2.0) * 0.0485
				if x < -0.20 and abs(y) < 0.04:
					continue
				panel.box((x, y, 0.2385), (0.042, 0.0455, 0.003), self.cell, Constants.SOLAR_CELL_TOP)
		panel.box((-0.245, 0.0, 0.240), (0.07, 0.085, 0.006), self.white)
		return panel

	def wheels(self):
		return [self._wheel((place, side * self.wheel_side, self.wheel_radius)) for side in (-1.0, 1.0) for place in self.wheel_places]

	def shape(self):
		rover = Solid()
		rover.box((0.0, 0.0, 0.155), (0.40, 0.23, 0.115), self.gold, self.white)
		rover.box((0.0, 0.0, 0.218), (0.44, 0.27, 0.014), self.white)
		rover.merge(self._solar_panel())
		for side in (-1.0, 1.0):
			rover.merge(self._suspension(side))
			rover.box((0.213, side * 0.075, 0.170), (0.030, 0.038, 0.034), self.dark_metal)
			rover.rod((0.226, side * 0.075, 0.170), (0.236, side * 0.075, 0.170), 0.012, self.black, 14)
		for spot in range(5):
			rover.rod((0.198, (spot - 2) * 0.022, 0.135), (0.208, (spot - 2) * 0.022, 0.135), 0.006, Constants.LASER_RED, 8)
		rover.rod((-0.262, 0.155, 0.235), (-0.262, 0.155, 0.300), 0.010, self.white, 12)
		rover.rod((-0.262, 0.155, 0.300), (-0.262, 0.155, 0.575), 0.0035, self.black, 8)
		rover.rod((-0.195, 0.0, 0.140), (-0.275, 0.0, 0.110), 0.010, self.metal, 10)
		rover.rod((-0.275, 0.0, 0.110), (-0.325, 0.0, 0.110), 0.026, self.dark_metal, 18)
		rover.rod((-0.325, 0.0, 0.110), (-0.338, 0.0, 0.110), 0.030, self.gold, 18)
		return rover
