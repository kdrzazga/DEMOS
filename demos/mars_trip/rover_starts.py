class RoverStart:

	def __init__(self, place, turn, scale, front, rear, half_width, wheel_radius, wheel_side):
		self.place = place
		self.turn = turn
		self.scale = scale
		self.front = front * scale
		self.rear = rear * scale
		self.half_width = half_width * scale
		self.wheel_radius = wheel_radius * scale
		self.wheel_side = wheel_side * scale


ROVER_STARTS = {"chryse_planitia": RoverStart((0.95, -1.35), 184.0, 1.45, 0.31, 0.34, 0.26, 0.065, 0.215),
				"utopia": RoverStart((2.9, -2.9), 218.0, 0.78, 1.03, 1.03, 0.77, 0.16, 0.66),
				"gusev_site": RoverStart((0.0, 0.0), 335.0, 1.0, 1.12, 0.75, 0.61, 0.13, 0.52),
				"meridiani_site": RoverStart((0.0, 0.0), 205.0, 1.0, 1.12, 0.75, 0.61, 0.13, 0.52),
				"gale_site": RoverStart((0.0, 0.0), 180.0, 1.0, 2.08, 1.34, 1.34, 0.25, 1.12),
				"jezero_site": RoverStart((0.0, 0.0), 200.0, 1.0, 2.02, 1.36, 1.30, 0.27, 1.12)}
