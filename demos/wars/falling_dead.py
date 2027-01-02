import ctypes

import numpy
from OpenGL.GL import *

from lib.shader import ShaderProgram

VERTEX_SOURCE = """
#version 120
attribute vec3 start;
attribute vec3 rest;
attribute vec3 flight;
uniform float time;
uniform float diameter;
uniform float viewport_height;
uniform float outward_reach;
uniform vec3 certain_color;
uniform vec3 possible_color;
uniform vec3 falling_color;
varying vec3 color;

void main() {
	float progress = clamp((time - flight.x) / flight.y, 0.0, 1.0);
	vec3 outside = start + normalize(start) * outward_reach * smoothstep(0.0, 0.3, progress);
	float inward = smoothstep(0.72, 1.0, progress);
	vec3 place = vec3(mix(outside.x, rest.x, inward), mix(outside.y, rest.y, progress * progress),
	                  mix(outside.z, rest.z, inward));
	vec3 resting_color = mix(possible_color, certain_color, flight.z);
	color = mix(falling_color * mix(0.45, 1.0, flight.z), resting_color, smoothstep(0.5, 1.0, progress));
	gl_Position = gl_ModelViewProjectionMatrix * vec4(place, 1.0);
	gl_PointSize = max(1.0, diameter * gl_ProjectionMatrix[1][1] * viewport_height * 0.5 / gl_Position.w);
}
"""

FRAGMENT_SOURCE = """
#version 120
varying vec3 color;

void main() {
	vec2 offset = gl_PointCoord * 2.0 - 1.0;
	float distance_squared = dot(offset, offset);
	if (distance_squared > 1.0) discard;
	float light = 0.55 + 0.45 * clamp(0.75 * sqrt(1.0 - distance_squared) - 0.5 * offset.y, 0.0, 1.0);
	gl_FragColor = vec4(color * light, 1.0);
}
"""


class FallingPaths:
	def __init__(self, timeline, globe_radius, floor_height, deaths_per_particle):
		self.globe_radius = globe_radius
		self.floor_height = floor_height
		self.deaths_per_particle = deaths_per_particle
		self.pile_radius = 9.0
		self.pile_height = 4.5
		self.start_spread = 0.12
		self.rest_spread = 0.05
		self.first_launch_delay = 0.4
		self.shortest_fall = 2.4
		self.longest_fall = 3.6
		self.random = numpy.random.default_rng(1945)
		self.vertices = self._vertices(timeline.moments)
		self.launches = self.vertices[:, 6]

	def _particles(self, millions):
		return round(millions * 1_000_000 / self.deaths_per_particle)

	def _vertices(self, moments):
		groups = [self._war_vertices(moment) for moment in moments]
		vertices = numpy.concatenate(groups)
		vertices[:, 3:6] = self._resting_places(len(vertices))
		return numpy.ascontiguousarray(vertices, dtype=numpy.float32)

	def _war_vertices(self, moment):
		war = moment.war
		count = self._particles(war.high_millions)
		vertices = numpy.zeros((count, 9))
		ground = moment.orientation.outward(war.latitude, war.longitude) * self.globe_radius
		vertices[:, 0:3] = ground + self.random.normal(0.0, self.start_spread, (count, 3))
		first_launch = moment.arrival + self.first_launch_delay
		launch_shares = (numpy.arange(count) + self.random.random(count)) / count
		vertices[:, 6] = first_launch + launch_shares * (moment.departure - first_launch)
		vertices[:, 7] = self.random.uniform(self.shortest_fall, self.longest_fall, count)
		vertices[:self._particles(war.low_millions), 8] = 1.0
		self.random.shuffle(vertices[:, 8])
		return vertices

	def _resting_places(self, count):
		growth = numpy.cbrt((numpy.arange(count) + 1.0) / count)
		distance_share = numpy.sqrt(self.random.random(count))
		angle = self.random.uniform(0.0, 2.0 * numpy.pi, count)
		distance = self.pile_radius * growth * distance_share
		height = self.pile_height * growth * (1.0 - distance_share ** 2)
		places = numpy.column_stack((distance * numpy.cos(angle), self.floor_height + height,
		                             distance * numpy.sin(angle)))
		return places + self.random.normal(0.0, self.rest_spread, (count, 3))

	def launched(self, time):
		return int(numpy.searchsorted(self.launches, time, side="right"))


class FallingDead:
	def __init__(self, paths, viewport_height):
		self.paths = paths
		self.viewport_height = viewport_height
		self.diameter = 0.11 * (paths.deaths_per_particle / 1000.0) ** (1.0 / 3.0)
		self.outward_reach = 2.5
		self.certain_color = (0.95, 0.90, 0.82)
		self.possible_color = (0.33, 0.31, 0.30)
		self.falling_color = (1.0, 0.55, 0.25)
		self.attributes = ("start", "rest", "flight")
		self.program = ShaderProgram(VERTEX_SOURCE.strip(), FRAGMENT_SOURCE.strip(), self.attributes)
		self.buffer = glGenBuffers(1)
		glBindBuffer(GL_ARRAY_BUFFER, self.buffer)
		glBufferData(GL_ARRAY_BUFFER, paths.vertices.nbytes, paths.vertices, GL_STATIC_DRAW)
		glBindBuffer(GL_ARRAY_BUFFER, 0)

	def draw(self, time):
		count = self.paths.launched(time)
		if count == 0:
			return
		glEnable(GL_POINT_SPRITE)
		glEnable(GL_VERTEX_PROGRAM_POINT_SIZE)
		self._use_program(time)
		self._bind_vertices()
		glDrawArrays(GL_POINTS, 0, count)
		self._release_vertices()
		self.program.release()
		glDisable(GL_VERTEX_PROGRAM_POINT_SIZE)
		glDisable(GL_POINT_SPRITE)

	def _use_program(self, time):
		self.program.use()
		self.program.set_float("time", time)
		self.program.set_float("diameter", self.diameter)
		self.program.set_float("viewport_height", self.viewport_height)
		self.program.set_float("outward_reach", self.outward_reach)
		self.program.set_vec3("certain_color", *self.certain_color)
		self.program.set_vec3("possible_color", *self.possible_color)
		self.program.set_vec3("falling_color", *self.falling_color)

	def _bind_vertices(self):
		glBindBuffer(GL_ARRAY_BUFFER, self.buffer)
		stride = self.paths.vertices.strides[0]
		for location in range(len(self.attributes)):
			glEnableVertexAttribArray(location)
			glVertexAttribPointer(location, 3, GL_FLOAT, GL_FALSE, stride, ctypes.c_void_p(location * 12))

	def _release_vertices(self):
		for location in range(len(self.attributes)):
			glDisableVertexAttribArray(location)
		glBindBuffer(GL_ARRAY_BUFFER, 0)
