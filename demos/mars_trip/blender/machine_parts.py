import math

import numpy

from demos.mars_trip.globals import Constants
from solid import Solid


def wheel(center, radius, width, tread_color, hub_color, cleats=24, spokes=6):
	x, y, z = center
	half = width / 2.0
	result = Solid()
	result.rod((x, y - half, z), (x, y + half, z), radius * 0.95, tread_color, 30)
	for side in (-1.0, 1.0):
		face = y + side * half
		result.rod((x, face, z), (x, face + side * 0.004, z), radius * 0.80, Constants.DARK_METAL, 26)
		result.rod((x, face, z), (x, face + side * radius * 0.14, z), radius * 0.26, hub_color, 14)
		for spoke in range(spokes):
			angle = math.tau * spoke / spokes
			result.rod((x, face + side * 0.006, z),
					   (x + math.cos(angle) * radius * 0.82, face + side * 0.006, z + math.sin(angle) * radius * 0.82),
					   radius * 0.05, tread_color, 6)
	for cleat in range(cleats):
		blade = Solid()
		blade.box((0.0, 0.0, radius * 0.96), (radius * 0.05, width, radius * 0.10), tread_color)
		result.merge(blade.placed(tilt_y=360.0 * cleat / cleats, position=center))
	return result


def inside_outline(outline, x, y):
	following = outline[1:] + outline[:1]
	return all((end_x - start_x) * (y - start_y) - (end_y - start_y) * (x - start_x) > 0.0
			   for (start_x, start_y), (end_x, end_y) in zip(outline, following))


def solar_panel(outline, bottom, thickness, cell_size, margin=0.012):
	panel = Solid()
	panel.prism(outline, bottom, bottom + thickness, Constants.FRAME)
	lows, highs = numpy.min(outline, axis=0), numpy.max(outline, axis=0)
	half = cell_size * 0.5 + margin
	for x in numpy.arange(lows[0] + half, highs[0], cell_size * 1.08):
		for y in numpy.arange(lows[1] + half, highs[1], cell_size * 1.08):
			if all(inside_outline(outline, x + across, y + up) for across in (-half, half) for up in (-half, half)):
				panel.box((x, y, bottom + thickness + 0.002), (cell_size, cell_size, 0.005), Constants.SOLAR_CELL,
						  Constants.SOLAR_CELL_TOP)
	return panel


def suspension(side, wheel_places, wheel_side, wheel_radius, pivot, bogie, thickness, color=Constants.METAL):
	arms = Solid()
	front, middle, rear = wheel_places
	y = side * pivot[1]
	wheel_y = side * wheel_side
	hinge, joint = (pivot[0], y, pivot[2]), (bogie[0], y, bogie[2])
	knee = wheel_radius * 2.35
	arms.rod((pivot[0], 0.0, pivot[2]), (pivot[0], y * 1.05, pivot[2]), thickness * 1.5, Constants.DARK_METAL, 14)
	for start, end in ((hinge, joint), (hinge, (front, wheel_y, knee)), (joint, (middle, wheel_y, knee)), (joint, (rear, wheel_y, knee))):
		arms.rod(start, end, thickness, color, 12)
	arms.rod((bogie[0], y - side * thickness * 2, bogie[2]), (bogie[0], y + side * thickness * 2, bogie[2]), thickness * 1.6, Constants.GOLD, 14)
	for place in wheel_places:
		arms.rod((place, wheel_y, knee + thickness), (place, wheel_y, wheel_radius * 1.04), thickness * 1.1, color, 12)
	return arms
