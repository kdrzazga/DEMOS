from demos.wars.leaders import Leader, Pose
from demos.wars.siege_ring import SiegeRing
from demos.wars.still_picture import StillPicture
from demos.wars.war_scene import Shot, WarScene
from lib.easing import clamp01, ease


class ChinaScene(WarScene):
	def __init__(self, moment, resources, viewport_width, viewport_height):
		super().__init__(moment, resources, viewport_width, viewport_height)
		self.rivals = Shot(5.5, 17.6, 0.7)
		self.map = Shot(17.3, 23.3, 0.7)
		self.siege = Shot(22.7, 27.7, 0.7)
		self.outcome = Shot(27.5, 31.9, 0.7)
		self.ring_start, self.ring_end = 18.6, 22.4
		self.map_picture = StillPicture(self.picture_path("changchun-map-1602612579.png"), (0.5, 0.5), (0.72, 0.68, 0.64))
		self.siege_picture = StillPicture(self.picture_path("changchun-siege.jpg"), (0.56, 0.42), (0.92, 0.88, 0.82))
		self.ring = SiegeRing(self.screen_scale, 300.0, 145.0)
		self.mao = Leader("mao_zedong", -3.0, 6.6, (Pose(0.0, 1.0, 12.0, 0.0, 0.0, 0.0),
		                                            Pose(12.0, 1.7, 50.0, 18.0, 2.5, 0.4)), 0.0)
		self.chiang = Leader("chiang_kai_shek", 3.0, 5.6, (Pose(0.0, 1.0, 6.0, 0.0, 0.0, 0.0),
		                                                   Pose(11.0, 1.7, 45.0, 22.0, 2.5, 0.4),
		                                                   Pose(28.7, 1.9, -48.0, -20.0, -2.5, 0.0),
		                                                   Pose(29.6, 2.4, -60.0, -20.0, -3.5, -3.2)), 2.4)
		self.chiang.leaves = 30.0
		self.leaders = ((self.mao, self.text_lines(("Mao Zedong", 34), ("Communists", 24))),
		                (self.chiang, self.text_lines(("Chiang Kai-shek", 34), ("Nationalists", 24))))
		self.siege_title = self.text_lines(("Siege of Changchun", 40), ("May to October 1948", 27))

	def plan(self):
		return Shot(0.4, 5.3), Shot(4.7, 32.6, 0.9), Shot(31.6, 34.8)

	def draw_content(self, spoken):
		self.draw_leaders(spoken, self.rivals, self.leaders)
		self.draw_leaders(spoken, self.outcome, self.leaders)
		self.draw_flat(lambda width, height: self._draw_siege(width, height, spoken))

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
		self.draw_lines(self.siege_title, width * 0.76, height - 120 * self.screen_scale, opacity)
