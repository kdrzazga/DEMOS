import os

from OpenGL.GL import GL_DEPTH_BUFFER_BIT, glClear, glColor4f

from demos.wars.leaders import Leader, LeadersView, Pose
from demos.wars.siege_ring import SiegeRing
from demos.wars.still_picture import StillPicture
from lib.drawing import draw_rectangle
from lib.easing import clamp01, ease
from lib.pointed_name_label import OutlinedTextTexture, ScreenSpaceProjector


class Shot:
	def __init__(self, start, end, fade_seconds):
		self.start = start
		self.end = end
		self.fade_seconds = fade_seconds

	def opacity(self, time):
		return min(ease((time - self.start) / self.fade_seconds), ease((self.end - time) / self.fade_seconds))

	def progress(self, time):
		return clamp01((time - self.start) / (self.end - self.start))


class ChinaScene:
	def __init__(self, moment, resources, viewport_width, viewport_height):
		self.moment = moment
		self.dive_start, self.dive_end = 0.4, 5.3
		self.return_start, self.return_end = 31.6, 34.8
		self.cover = Shot(4.7, 32.6, 0.9)
		self.rivals = Shot(5.5, 17.6, 0.7)
		self.map = Shot(17.3, 23.3, 0.7)
		self.siege = Shot(22.7, 27.7, 0.7)
		self.outcome = Shot(27.5, 31.9, 0.7)
		self.ring_start, self.ring_end = 18.6, 22.4
		self.screen_scale = viewport_height / 720.0
		folder = os.path.join(resources, moment.war.folder)
		self.map_picture = StillPicture(os.path.join(folder, "changchun-map-1602612579.png"), (0.5, 0.5), (0.72, 0.68, 0.64))
		self.siege_picture = StillPicture(os.path.join(folder, "changchun-siege.jpg"), (0.56, 0.42), (0.92, 0.88, 0.82))
		self.ring = SiegeRing(self.screen_scale)
		self.view = LeadersView(viewport_width / viewport_height)
		self.mao = Leader("mao_zedong", -3.0, 6.6, (Pose(0.0, 1.0, 12.0, 0.0, 0.0, 0.0),
		                                            Pose(12.0, 1.7, 50.0, 18.0, 2.5, 0.4)), 0.0)
		self.chiang = Leader("chiang_kai_shek", 3.0, 5.6, (Pose(0.0, 1.0, 6.0, 0.0, 0.0, 0.0),
		                                                   Pose(11.0, 1.7, 45.0, 22.0, 2.5, 0.4),
		                                                   Pose(28.7, 1.9, -48.0, -20.0, -2.5, 0.0),
		                                                   Pose(29.6, 2.4, -60.0, -20.0, -3.5, -3.2)), 2.4)
		self.chiang.leaves = 30.0
		self.main_color, self.quiet_color = (232, 226, 214), (176, 171, 161)
		self.mao_name = self._lines(("Mao Zedong", 34), ("Communists", 24))
		self.chiang_name = self._lines(("Chiang Kai-shek", 34), ("Nationalists", 24))
		self.siege_title = self._lines(("Siege of Changchun", 40), ("May to October 1948", 27))

	def _lines(self, *lines):
		return [OutlinedTextTexture(text, max(10, round(size * self.screen_scale)), font_name="timesnewroman",
		                            text_color=self.main_color if number == 0 else self.quiet_color)
		        for number, (text, size) in enumerate(lines)]

	def _spoken(self, time):
		return time - self.moment.lecture_start

	def covering(self, time):
		return self.cover.opacity(self._spoken(time))

	def closeness(self, time):
		spoken = self._spoken(time)
		dive = ease((spoken - self.dive_start) / (self.dive_end - self.dive_start))
		return dive * (1.0 - ease((spoken - self.return_start) / (self.return_end - self.return_start)))

	def draw(self, time):
		covering = self.covering(time)
		if covering <= 0.0:
			return
		spoken = self._spoken(time)
		self._draw_flat(lambda width, height: self._draw_darkness(width, height, covering))
		glClear(GL_DEPTH_BUFFER_BIT)
		self._draw_leaders(spoken, self.rivals)
		self._draw_leaders(spoken, self.outcome)
		self._draw_flat(lambda width, height: self._draw_siege(width, height, spoken))

	@staticmethod
	def _draw_flat(draw):
		projector = ScreenSpaceProjector()
		projector.begin_pixel_overlay()
		draw(projector.viewport_width, projector.viewport_height)
		projector.end_pixel_overlay()

	@staticmethod
	def _draw_darkness(width, height, covering):
		glColor4f(0.0, 0.0, 0.0, covering)
		draw_rectangle(0, 0, width, height)

	def _draw_leaders(self, spoken, shot):
		brightness = shot.opacity(spoken)
		if brightness <= 0.0:
			return
		leaders = (self.mao, self.chiang)
		self.view.draw(leaders, spoken, brightness)
		self._draw_flat(lambda width, height: self._draw_names(width, height, leaders, spoken, brightness))

	def _draw_names(self, width, height, leaders, spoken, brightness):
		for leader, lines in zip(leaders, (self.mao_name, self.chiang_name)):
			self._draw_lines(lines, self.view.screen_share(leader.standing_at(spoken)) * width, height - 100 * self.screen_scale,
			                 leader.light(spoken) * brightness)

	@staticmethod
	def _draw_lines(lines, middle, top, opacity):
		if opacity <= 0.0:
			return
		for line in lines:
			line.draw_with_top_left_at(middle - line.pixel_width / 2, top, opacity)
			top += line.pixel_height

	def _draw_siege(self, width, height, spoken):
		map_opacity, siege_opacity = self.map.opacity(spoken), self.siege.opacity(spoken)
		if map_opacity > 0.0:
			self._draw_map(width, height, spoken, map_opacity)
		if siege_opacity > 0.0:
			self.siege_picture.draw(width, height, 1.16 - 0.12 * self.siege.progress(spoken), siege_opacity)

	def _draw_map(self, width, height, spoken, opacity):
		zoom = 1.0 + 0.45 * ease(self.map.progress(spoken))
		self.map_picture.draw(width, height, zoom, opacity)
		closing = clamp01((spoken - self.ring_start) / (self.ring_end - self.ring_start))
		self.ring.draw((width / 2, height / 2), closing, opacity)
		self._draw_lines(self.siege_title, width / 2, height - 120 * self.screen_scale, opacity)
