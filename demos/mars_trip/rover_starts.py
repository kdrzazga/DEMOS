class RoverStart:

	def __init__(self, place, turn, scale, front, rear, half_width, wheel_radius):
		self.place = place
		self.turn = turn
		self.scale = scale
		self.front = front * scale
		self.rear = rear * scale
		self.half_width = half_width * scale
		self.wheel_radius = wheel_radius * scale


ROVER_STARTS = {"chryse_planitia": RoverStart((0.95, -1.35), 184.0, 1.45, 0.31, 0.34, 0.26, 0.065),
				"meridiani": RoverStart((-0.5, -3.1), 205.0, 0.95, 1.12, 0.75, 0.61, 0.13),
				"jezero": RoverStart((2.5, -3.2), 200.0, 0.60, 2.02, 1.36, 1.30, 0.27),
				"utopia": RoverStart((2.9, -2.9), 218.0, 0.78, 1.03, 1.03, 0.77, 0.16),
				"gusev": RoverStart((-1.15, 1.75), 335.0, 0.60, 1.12, 0.75, 0.61, 0.13),
				"gale": RoverStart((0.75, -1.75), 180.0, 0.32, 2.08, 1.34, 1.34, 0.25)}
