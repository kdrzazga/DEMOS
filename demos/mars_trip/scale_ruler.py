import math

from OpenGL.GL import GL_QUADS, glBegin, glColor4f, glEnd, glVertex2f

from lib.pointed_name_label import OutlinedTextTexture, ScreenSpaceProjector


def rounded(value, digits=2):
	step = 10.0 ** (math.floor(math.log10(value)) - digits + 1)
	return round(value / step) * step


def length_text(meters):
	if meters >= 1000.0:
		return "%g km" % round(meters / 1000.0, 3)
	if meters >= 1.0:
		return "%g m" % round(meters, 3)
	return "%g cm" % round(meters * 100.0, 3)


def area_text(width, depth):
	unit, name = (1000.0, "km") if max(width, depth) >= 1000.0 else (1.0, "m")
	return "%g x %g %s" % (round(rounded(width / unit), 3), round(rounded(depth / unit), 3), name)


def ruler_length(longest):
	power = 10.0 ** math.floor(math.log10(longest))
	return next(step * power for step in (5.0, 2.0, 1.0) if step * power <= longest * 1.000001)


class ScaleRuler:

	def __init__(self):
		self.left = 24
		self.top = 20
		self.longest_pixels = 240.0
		self.bar_thickness = 4
		self.tick_height = 14
		self.divisions = 5
		self.gap = 28
		self.font_pixel_size = 24
		self.texts = {}

	def _text(self, text):
		if text not in self.texts:
			self.texts[text] = OutlinedTextTexture(text, self.font_pixel_size, envelope_pixel_width=1)
		return self.texts[text]

	def _box(self, left, top, right, bottom):
		glVertex2f(left, top)
		glVertex2f(right, top)
		glVertex2f(right, bottom)
		glVertex2f(left, bottom)

	def _boxes(self, length, bar_bottom):
		boxes = [(self.left, bar_bottom - self.bar_thickness, self.left + length, bar_bottom)]
		for division in range(self.divisions + 1):
			height = self.tick_height if division in (0, self.divisions) else self.tick_height * 0.6
			x = self.left + length * division / self.divisions
			boxes.append((x - 1.0, bar_bottom - height, x + 1.0, bar_bottom))
		return boxes

	def _draw_bar(self, length, bar_bottom):
		glBegin(GL_QUADS)
		for border, shade in ((1.0, 0.0), (0.0, 1.0)):
			glColor4f(shade, shade, shade, 1.0)
			for left, top, right, bottom in self._boxes(length, bar_bottom):
				self._box(left - border, top - border, right + border, bottom + border)
		glEnd()

	def draw(self, meters_per_unit, model_size, camera_distance):
		projector = ScreenSpaceProjector()
		pixels_per_unit = projector.projection_matrix[1][1] * projector.viewport_height / 2.0 / camera_distance
		pixels_per_meter = pixels_per_unit / meters_per_unit
		meters = ruler_length(self.longest_pixels / pixels_per_meter)
		length = meters * pixels_per_meter
		label = self._text(length_text(meters))
		area = self._text(area_text(model_size[0] * meters_per_unit, model_size[1] * meters_per_unit))
		bar_bottom = self.top + label.pixel_height + self.tick_height + 2
		projector.begin_pixel_overlay()
		self._draw_bar(length, bar_bottom)
		label.draw_with_top_left_at(self.left + (length - label.pixel_width) / 2.0, self.top, 1.0)
		area.draw_with_top_left_at(self.left + max(length, label.pixel_width) + self.gap, bar_bottom - area.pixel_height, 1.0)
		projector.end_pixel_overlay()
