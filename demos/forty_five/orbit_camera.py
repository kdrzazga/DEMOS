import math

import numpy as np

from demos.forty_five.rotation import rotation_x, rotation_y
from lib.orbit_camera import OrbitCamera


class BoardCamera(OrbitCamera):

	def __init__(self, field_of_view_degrees, aspect_ratio, yaw_degrees=0.0, pitch_degrees=0.0, distance=50.0):
		super().__init__(yaw_degrees, pitch_degrees, distance)
		self.field_of_view_degrees = field_of_view_degrees
		self.aspect_ratio = aspect_ratio
		self.nearest = 8.0
		self.farthest = 150.0
		self.idle_spin_degrees = 0.1
		self.idle_frames_before_spin = 300

	def world_to_eye_rotation(self):
		return rotation_x(self.pitch_degrees) @ rotation_y(self.yaw_degrees)

	def eye_to_world(self, eye_position, eye_rotation):
		inverse_rotation = self.world_to_eye_rotation().T
		world_position = inverse_rotation @ (np.asarray(eye_position) + np.array((0.0, 0.0, self.distance)))
		return world_position, inverse_rotation @ eye_rotation

	def view_point(self, fraction_x, fraction_y, depth):
		half_height = depth * math.tan(math.radians(self.field_of_view_degrees) / 2)
		return np.array((fraction_x * half_height * self.aspect_ratio, fraction_y * half_height, -depth))
