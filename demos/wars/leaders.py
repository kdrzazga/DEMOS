import math

from OpenGL.GL import *
from OpenGL.GLU import gluLookAt, gluPerspective

from demos.wars.statue import Statue
from lib.easing import ease


class Pose:
	def __init__(self, start, seconds, body_turn, head_turn, lean, step):
		self.start = start
		self.seconds = seconds
		self.values = (body_turn, head_turn, lean, step)


class Leader:
	def __init__(self, file_name, place, appears, poses, sway_phase, hidden_parts=()):
		self.statue = Statue(file_name, hidden_parts)
		self.place = place
		self.appears = appears
		self.poses = poses
		self.sway_phase = sway_phase
		self.leaves = None
		self.appearing_seconds = 1.0
		self.leaving_seconds = 1.9
		self.head_lead_seconds = 0.35
		self.body_sway, self.body_sway_speed = 3.5, 1.15
		self.head_sway, self.head_sway_speed = 2.5, 0.8
		self.lean_sway, self.lean_sway_speed = 1.1, 0.9

	@property
	def toward_middle(self):
		return -1.0 if self.place > 0.0 else 1.0

	def light(self, time):
		leaving = 0.0 if self.leaves is None else ease((time - self.leaves) / self.leaving_seconds)
		return ease((time - self.appears) / self.appearing_seconds) * (1.0 - leaving)

	def _posed(self, number, time):
		value = self.poses[0].values[number]
		for pose in self.poses[1:]:
			value += (pose.values[number] - value) * ease((time - pose.start) / pose.seconds)
		return value

	def _sway(self, size, speed, time, offset):
		return size * math.sin(speed * time + self.sway_phase + offset)

	def body_turn(self, time):
		return self.toward_middle * self._posed(0, time) + self._sway(self.body_sway, self.body_sway_speed, time, 0.0)

	def head_turn(self, time):
		return (self.toward_middle * self._posed(1, time + self.head_lead_seconds)
		        + self._sway(self.head_sway, self.head_sway_speed, time, 1.3))

	def lean(self, time):
		return -self.toward_middle * self._posed(2, time) + self._sway(self.lean_sway, self.lean_sway_speed, time, 2.1)

	def standing_at(self, time):
		return self.place + self.toward_middle * self._posed(3, time)


class LeadersView:
	def __init__(self, aspect):
		self.aspect = aspect
		self.field_of_view = 30.0
		self.eye = (0.0, -0.9, 13.2)
		self.target = (0.0, -1.35, 0.0)
		self.base_height = -3.7
		self.light_from_middle, self.light_height, self.light_from_front = 0.5, 0.65, 0.85
		self.key_light = (1.0, 0.96, 0.90)
		self.ambient_light = (0.20, 0.20, 0.22)

	def draw(self, leaders, time, brightness):
		glPushAttrib(GL_ENABLE_BIT | GL_LIGHTING_BIT | GL_CURRENT_BIT)
		self._begin_projection()
		glEnable(GL_LIGHTING)
		glEnable(GL_DEPTH_TEST)
		glDisable(GL_TEXTURE_2D)
		glDisable(GL_BLEND)
		for leader in leaders:
			light = leader.light(time) * brightness
			if light > 0.0:
				self._draw_leader(leader, time, light)
		self._end_projection()
		glPopAttrib()

	def _draw_leader(self, leader, time, light):
		glLightfv(GL_LIGHT0, GL_POSITION, (leader.toward_middle * self.light_from_middle, self.light_height,
		                                   self.light_from_front, 0.0))
		glLightfv(GL_LIGHT0, GL_DIFFUSE, (*(channel * light for channel in self.key_light), 1.0))
		glLightfv(GL_LIGHT0, GL_AMBIENT, (*(channel * light for channel in self.ambient_light), 1.0))
		glPushMatrix()
		glTranslatef(leader.standing_at(time), self.base_height, 0.0)
		glRotatef(leader.lean(time), 0.0, 0.0, 1.0)
		glTranslatef(0.0, -self.base_height, 0.0)
		glRotatef(leader.body_turn(time), 0.0, 1.0, 0.0)
		leader.statue.draw(leader.head_turn(time))
		glPopMatrix()

	def _begin_projection(self):
		glMatrixMode(GL_PROJECTION)
		glPushMatrix()
		glLoadIdentity()
		gluPerspective(self.field_of_view, self.aspect, 2.0, 40.0)
		glMatrixMode(GL_MODELVIEW)
		glPushMatrix()
		glLoadIdentity()
		gluLookAt(*self.eye, *self.target, 0.0, 1.0, 0.0)

	def _end_projection(self):
		glPopMatrix()
		glMatrixMode(GL_PROJECTION)
		glPopMatrix()
		glMatrixMode(GL_MODELVIEW)

	def screen_share(self, place):
		half_width = self.eye[2] * 0.26795 * self.aspect
		return 0.5 + 0.5 * place / half_width
