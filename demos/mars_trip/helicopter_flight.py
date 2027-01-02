import math
import os

import numpy

from demos.mars_trip.mars_model import MODELS_FOLDER
from demos.mars_trip.motion import eased, middle_of, shifted, turned_around


class HelicopterFlight:

	def __init__(self, file_name):
		self.spin_up_seconds = 2.0
		self.climb_seconds = 3.0
		self.circle_seconds = 10.0
		self.landing_seconds = 3.5
		self.spin_down_seconds = 2.5
		self.altitude = 1.9
		self.circle_radius = 2.0
		self.rotor_turns_per_second = 3.7
		self.lean_degrees = 14.0
		self.seconds = None
		self.rotor_angle = 0.0
		with numpy.load(os.path.join(MODELS_FOLDER, file_name + ".npz")) as arrays:
			names = [str(name) for name in arrays["parts"]]
			self.hub = middle_of(arrays["positions_%d" % names.index("helicopter_rotor_lower")])
		self.circling_from = self.spin_up_seconds + self.climb_seconds
		self.landing_from = self.circling_from + self.circle_seconds
		self.stopping_from = self.landing_from + self.landing_seconds
		self.finished_at = self.stopping_from + self.spin_down_seconds

	def start(self):
		if self.seconds is None:
			self.seconds = 0.0

	def advance(self, elapsed):
		if self.seconds is None:
			return
		self.seconds += elapsed
		self.rotor_angle += math.tau * self.rotor_turns_per_second * self._rotor_power() * elapsed
		if self.seconds >= self.finished_at:
			self.seconds = None

	def _rotor_power(self):
		return eased(self.seconds / self.spin_up_seconds) * eased((self.finished_at - self.seconds) / self.spin_down_seconds)

	def _offset(self, seconds):
		climb = eased((seconds - self.spin_up_seconds) / self.climb_seconds)
		landing = eased((seconds - self.landing_from) / self.landing_seconds)
		angle = math.tau * eased((seconds - self.circling_from) / self.circle_seconds)
		return numpy.array((self.circle_radius * math.sin(angle), self.altitude * (climb - landing),
							-self.circle_radius * (1.0 - math.cos(angle))))

	def _lean(self):
		step = 0.02
		course = self._offset(self.seconds + step) - self._offset(self.seconds - step)
		course[1] = 0.0
		speed = numpy.linalg.norm(course) / (2.0 * step)
		if speed < 1e-6:
			return numpy.eye(4)
		top_speed = math.tau * self.circle_radius * 1.5 / self.circle_seconds
		return turned_around(self.hub, numpy.cross((0.0, 1.0, 0.0), course), math.radians(self.lean_degrees) * speed / top_speed)

	def placements(self):
		body = numpy.eye(4) if self.seconds is None else shifted(self._offset(self.seconds)) @ self._lean()
		upright = (0.0, 1.0, 0.0)
		return {"helicopter": body,
				"helicopter_rotor_lower": body @ turned_around(self.hub, upright, self.rotor_angle),
				"helicopter_rotor_upper": body @ turned_around(self.hub, upright, -self.rotor_angle)}
