import os

from OpenGL.GL import GL_DEPTH_BUFFER_BIT, glClear, glColor4f

from demos.wars.leaders import LeadersView
from lib.drawing import draw_rectangle
from lib.easing import clamp01, ease
from lib.pointed_name_label import OutlinedTextTexture, ScreenSpaceProjector


class Shot:
	def __init__(self, start, end, fade_seconds=0.7):
		self.start = start
		self.end = end
		self.fade_seconds = fade_seconds

	def opacity(self, time):
		return min(ease((time - self.start) / self.fade_seconds), ease((self.end - time) / self.fade_seconds))

	def progress(self, time):
		return clamp01((time - self.start) / (self.end - self.start))


class WarScene:
	def __init__(self, moment, resources, viewport_width, viewport_height):
		self.moment = moment
		self.folder = os.path.join(resources, moment.war.folder)
		self.screen_scale = viewport_height / 720.0
		self.view = LeadersView(viewport_width / viewport_height)
		self.main_color, self.quiet_color = (232, 226, 214), (176, 171, 161)
		self.dive, self.cover, self.homecoming = self.plan()

	def plan(self):
		raise NotImplementedError

	def draw_content(self, spoken):
		raise NotImplementedError

	def picture_path(self, file_name):
		return os.path.join(self.folder, file_name)

	def text_lines(self, *lines):
		return [OutlinedTextTexture(text, max(10, round(size * self.screen_scale)), font_name="timesnewroman",
		                            text_color=self.main_color if number == 0 else self.quiet_color)
		        for number, (text, size) in enumerate(lines)]

	def _spoken(self, time):
		return time - self.moment.lecture_start

	def covering(self, time):
		return self.cover.opacity(self._spoken(time))

	def closeness(self, time):
		spoken = self._spoken(time)
		return ease(self.dive.progress(spoken)) * (1.0 - ease(self.homecoming.progress(spoken)))

	def draw(self, time):
		covering = self.covering(time)
		if covering <= 0.0:
			return
		self.draw_flat(lambda width, height: self._draw_darkness(width, height, covering))
		glClear(GL_DEPTH_BUFFER_BIT)
		self.draw_content(self._spoken(time))

	@staticmethod
	def draw_flat(draw):
		projector = ScreenSpaceProjector()
		projector.begin_pixel_overlay()
		draw(projector.viewport_width, projector.viewport_height)
		projector.end_pixel_overlay()

	@staticmethod
	def _draw_darkness(width, height, covering):
		glColor4f(0.0, 0.0, 0.0, covering)
		draw_rectangle(0, 0, width, height)

	def draw_leaders(self, spoken, shot, named_leaders):
		brightness = shot.opacity(spoken)
		if brightness <= 0.0:
			return
		self.view.draw([leader for leader, _ in named_leaders], spoken, brightness)
		self.draw_flat(lambda width, height: self._draw_names(width, height, named_leaders, spoken, brightness))

	def _draw_names(self, width, height, named_leaders, spoken, brightness):
		for leader, lines in named_leaders:
			self.draw_lines(lines, self.view.screen_share(leader.standing_at(spoken)) * width,
			                height - 100 * self.screen_scale, leader.light(spoken) * brightness)

	@staticmethod
	def draw_lines(lines, middle, top, opacity):
		if opacity <= 0.0:
			return
		for line in lines:
			line.draw_with_top_left_at(middle - line.pixel_width / 2, top, opacity)
			top += line.pixel_height
