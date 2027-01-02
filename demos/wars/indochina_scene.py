from demos.wars.divided_vietnam import DividedVietnam
from demos.wars.leaders import Leader, Pose
from demos.wars.siege_ring import SiegeRing
from demos.wars.still_picture import StillPicture
from demos.wars.war_scene import Shot, WarScene
from lib.easing import clamp01, ease


class IndochinaScene(WarScene):
	def __init__(self, moment, resources, viewport_width, viewport_height):
		super().__init__(moment, resources, viewport_width, viewport_height)
		self.leader = Shot(3.4, 12.6)
		self.map = Shot(12.1, 20.9)
		self.surrender = Shot(20.4, 23.5)
		self.victory = Shot(23.0, 25.2, 0.5)
		self.division = Shot(24.7, 29.5)
		self.zoom_start, self.zoom_end = 15.5, 19.2
		self.ring_start, self.ring_end = 18.5, 20.2
		self.parting_start, self.parting_end = 25.2, 26.6
		self.map_zoom = 1.18
		self.map_picture = StillPicture(self.picture_path("MAP_Dien_Bien_Phu.jpg"), (0.411, 0.560), (0.86, 0.84, 0.80))
		self.surrender_picture = StillPicture(self.picture_path("Dien_Bien_Phu.jpg"), (0.55, 0.40), (0.92, 0.88, 0.82))
		self.victory_picture = StillPicture(self.picture_path("Dien_Bien_Phu2.jpg"), (0.52, 0.42), (0.92, 0.88, 0.82))
		self.ring = SiegeRing(self.screen_scale, 430.0, 250.0)
		self.vietnam = DividedVietnam(self.screen_scale)
		self.ho = Leader("ho_chi_minh", 0.0, 3.5, (Pose(0.0, 1.0, -26.0, 0.0, 0.0, 0.0),
		                                           Pose(4.4, 2.2, 0.0, 4.0, 0.0, 0.0),
		                                           Pose(9.0, 2.6, 24.0, 12.0, 1.0, 0.0)), 1.0, ("glasses",))
		self.leaders = ((self.ho, self.text_lines(("Ho Chi Minh", 34), ("Viet Minh", 24))),)
		self.battle_title = self.text_lines(("Dien Bien Phu", 40), ("March to May 1954", 27))
		self.north_name = self.text_lines(("North Vietnam", 32))
		self.south_name = self.text_lines(("South Vietnam", 32))
		self.parallel_name = self.text_lines(("17th parallel, 1954", 24))

	def plan(self):
		return Shot(0.2, 3.3), Shot(2.7, 29.9, 0.7), Shot(29.0, 30.9)

	def draw_content(self, spoken):
		self.draw_leaders(spoken, self.leader, self.leaders)
		self.draw_flat(lambda width, height: self._draw_pictures(width, height, spoken))

	def _draw_pictures(self, width, height, spoken):
		if self.map.opacity(spoken) > 0.0:
			self._draw_map(width, height, spoken, self.map.opacity(spoken))
		for shot, picture in ((self.surrender, self.surrender_picture), (self.victory, self.victory_picture)):
			if shot.opacity(spoken) > 0.0:
				picture.draw(width, height, 1.12 - 0.09 * shot.progress(spoken), shot.opacity(spoken))
		if self.division.opacity(spoken) > 0.0:
			self._draw_division(width, height, spoken, self.division.opacity(spoken))

	def _draw_map(self, width, height, spoken, opacity):
		zoom = 1.0 + (self.map_zoom - 1.0) * ease((spoken - self.zoom_start) / (self.zoom_end - self.zoom_start))
		self.map_picture.draw(width, height, zoom, opacity)
		closing = clamp01((spoken - self.ring_start) / (self.ring_end - self.ring_start))
		if closing > 0.0:
			self.ring.draw(self.map_picture.focus_on_screen(width, height, zoom), closing, opacity)
		self.draw_lines(self.battle_title, width * 0.15, height - 120 * self.screen_scale, opacity * min(1.0, closing * 4.0))

	def _draw_division(self, width, height, spoken, opacity):
		parting = ease((spoken - self.parting_start) / (self.parting_end - self.parting_start))
		top = height / 2 - 283 * self.screen_scale
		self.vietnam.draw(width / 2, top, parting, opacity)
		line = self.vietnam.parallel_height(top)
		named = opacity * parting
		self.draw_lines(self.north_name, width * 0.70, line - 110 * self.screen_scale, named)
		self.draw_lines(self.south_name, width * 0.70, line + 70 * self.screen_scale, named)
		self.draw_lines(self.parallel_name, width * 0.29, line - 15 * self.screen_scale, named)
