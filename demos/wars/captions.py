from lib.easing import clamp01
from lib.pointed_name_label import OutlinedTextTexture, ScreenSpaceProjector
from lib.drawing import draw_rectangle
from OpenGL.GL import glColor4f

from demos.wars.war_records import dead_text


class Captions:
	def __init__(self, timeline, viewport_height):
		self.timeline = timeline
		self.screen_scale = viewport_height / 720.0
		self.font_name = "timesnewroman"
		self.left = 44
		self.year_top = 28
		self.war_top = 130
		self.line_gap = 8
		self.year_size = 76
		self.name_size = 36
		self.detail_size = 27
		self.note_size = 21
		self.closing_size = 40
		self.main_color = (232, 226, 214)
		self.quiet_color = (150, 146, 138)
		self.fade_seconds = 0.5
		self.black_seconds = 2.0
		self.uncover_seconds = 2.5
		self.legend_start = 2.5
		self.closing_delay = 2.0
		self.closing_fade_seconds = 2.0
		self.digits = {digit: self._text(digit, self.year_size, self.main_color) for digit in "0123456789"}
		self.war_lines = [self._war_lines(moment.war) for moment in timeline.moments]
		self.legend_lines = [self._text("Every point is 1,000 dead", self.detail_size, self.main_color),
		                     self._text("Bright: the lowest estimate", self.note_size, self.quiet_color),
		                     self._text("Dim: up to the highest estimate", self.note_size, self.quiet_color)]
		self.closing_lines = self._closing_lines([moment.war for moment in timeline.moments])

	def _text(self, text, size, color):
		return OutlinedTextTexture(text, max(10, round(size * self.screen_scale)), text_color=color,
		                           font_name=self.font_name)

	def _war_lines(self, war):
		lines = [self._text(war.name, self.name_size, self.main_color),
		         self._text(war.years_text(), self.detail_size, self.quiet_color),
		         self._text(war.toll_text(), self.detail_size, self.main_color)]
		if war.note:
			lines.append(self._text(war.note, self.note_size, self.quiet_color))
		return lines

	def _closing_lines(self, wars):
		low = round(sum(war.low_millions for war in wars), 1)
		high = round(sum(war.high_millions for war in wars), 1)
		return [self._text(dead_text(low, high), self.closing_size, self.main_color),
		        self._text(f"in {len(wars)} wars since 1945", self.detail_size, self.quiet_color)]

	def draw(self, time, scene_covering=0.0):
		shown = 1.0 - scene_covering
		projector = ScreenSpaceProjector()
		projector.begin_pixel_overlay()
		self._draw_black(time, projector)
		self._draw_year(time, shown)
		self._draw_lines(self.legend_lines, self._opacity_between(time, self.legend_start,
		                                                         self.timeline.intro_seconds))
		for moment, lines in zip(self.timeline.moments, self.war_lines):
			self._draw_lines(lines, self._opacity_between(time, moment.arrival, moment.departure) * shown)
		self._draw_closing(time, projector.viewport_width)
		projector.end_pixel_overlay()

	def _opacity_between(self, time, start, end):
		return min(clamp01((time - start) / self.fade_seconds), clamp01((end + self.fade_seconds - time) / self.fade_seconds))

	def _draw_black(self, time, projector):
		darkness = 1.0 - clamp01((time - self.black_seconds) / self.uncover_seconds)
		if darkness > 0.0:
			glColor4f(0.0, 0.0, 0.0, darkness)
			draw_rectangle(0, 0, projector.viewport_width, projector.viewport_height)

	def _draw_year(self, time, opacity):
		if opacity <= 0.0:
			return
		left = self.left * self.screen_scale
		for digit in str(int(self.timeline.year_at(time))):
			texture = self.digits[digit]
			texture.draw_with_top_left_at(left, self.year_top * self.screen_scale, opacity)
			left += texture.pixel_width

	def _draw_lines(self, lines, opacity):
		if opacity <= 0.0:
			return
		top = self.war_top * self.screen_scale
		for line in lines:
			line.draw_with_top_left_at(self.left * self.screen_scale, top, opacity)
			top += line.pixel_height + self.line_gap * self.screen_scale

	def _draw_closing(self, time, viewport_width):
		opacity = clamp01((time - self.timeline.pile_reached - self.closing_delay) / self.closing_fade_seconds)
		if opacity <= 0.0:
			return
		top = self.war_top * self.screen_scale
		for line in self.closing_lines:
			line.draw_with_top_left_at((viewport_width - line.pixel_width) / 2, top, opacity)
			top += line.pixel_height + self.line_gap * self.screen_scale
