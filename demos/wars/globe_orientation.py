import math

import numpy


class GlobeOrientation:
	def __init__(self, longitude, latitude):
		self.lean_share = 0.6
		self.longitude = longitude
		self.latitude = latitude

	@property
	def spin(self):
		return -self.longitude

	@property
	def lean(self):
		return self.latitude * self.lean_share

	def _turned(self, x, y, z):
		spin, lean = math.radians(self.spin), math.radians(self.lean)
		spun_x = x * math.cos(spin) + z * math.sin(spin)
		spun_z = z * math.cos(spin) - x * math.sin(spin)
		return numpy.array((spun_x,
		                    y * math.cos(lean) - spun_z * math.sin(lean),
		                    y * math.sin(lean) + spun_z * math.cos(lean)))

	def outward(self, latitude, longitude):
		latitude, longitude = math.radians(latitude), math.radians(longitude)
		return self._turned(math.cos(latitude) * math.sin(longitude), math.sin(latitude),
		                    math.cos(latitude) * math.cos(longitude))

	def east(self, longitude):
		longitude = math.radians(longitude)
		return self._turned(math.cos(longitude), 0.0, -math.sin(longitude))
