import math
import os

import numpy
from OpenGL.GL import *
from OpenGL.GLU import gluPerspective

from demos.mars_trip.helicopter_flight import HelicopterFlight
from demos.mars_trip.mars_model import MODELS_FOLDER, MarsModel
from demos.mars_trip.globals import Constants
from demos.mars_trip.rover_drive import RoverDrive
from demos.mars_trip.rover_starts import ROVER_STARTS


class GroundSpot:

	def __init__(self, file_name, place):
		x, z = place[0], -place[1]
		with numpy.load(os.path.join(MODELS_FOLDER, file_name + ".npz")) as arrays:
			number = [str(name) for name in arrays["parts"]].index("terrain")
			positions = arrays["positions_%d" % number].astype(float)
			normals, colors = arrays["normals_%d" % number], arrays["colors_%d" % number]
			triangles = arrays["indices_%d" % number].reshape(-1, 3)
		first, second, third = (positions[triangles[:, corner]] for corner in range(3))
		to_second, to_third = second - first, third - first
		offset_x, offset_z = x - first[:, 0], z - first[:, 2]
		area = to_second[:, 0] * to_third[:, 2] - to_second[:, 2] * to_third[:, 0]
		area = numpy.where(numpy.abs(area) < 1e-12, numpy.nan, area)
		second_share = (offset_x * to_third[:, 2] - offset_z * to_third[:, 0]) / area
		third_share = (to_second[:, 0] * offset_z - to_second[:, 2] * offset_x) / area
		inside = numpy.nan_to_num(numpy.minimum(numpy.minimum(second_share, third_share), 1.0 - second_share - third_share), nan=-1.0)
		chosen = int(inside.argmax())
		shares = numpy.array((1.0 - second_share[chosen] - third_share[chosen], second_share[chosen], third_share[chosen]))
		self.position = shares @ positions[triangles[chosen]]
		self.color = shares @ colors[triangles[chosen]] / 255.0
		normal = shares @ normals[triangles[chosen]].astype(float)
		self.smooth_normal = normal / numpy.linalg.norm(normal)
		facing = numpy.cross(to_second[chosen], to_third[chosen])
		self.normal = facing / numpy.linalg.norm(facing) * (1.0 if facing[1] > 0.0 else -1.0)
		self.tilt = self._rotation_from_upright(self.normal)

	def _rotation_from_upright(self, normal):
		x, y, z = normal
		cross = numpy.array(((0.0, -x, 0.0), (x, 0.0, z), (0.0, -z, 0.0)))
		return numpy.eye(3) + cross + cross @ cross / (1.0 + y)


class SiteModel(MarsModel):

	def __init__(self, file_name, spot):
		self.spot = spot
		self.blending_from = 9.0
		self.blended_at = 14.5
		super().__init__(file_name)

	def _surface(self, arrays, number):
		positions, normals, colors = super()._surface(arrays, number)
		if str(arrays["parts"][number]) != "terrain":
			return positions, normals, colors
		distance = numpy.hypot(positions[:, 0], positions[:, 2])
		share = numpy.clip((distance - self.blending_from) / (self.blended_at - self.blending_from), 0.0, 1.0)
		share = (share * share * (3.0 - 2.0 * share))[:, None]
		surrounding_normal = self.spot.tilt.T @ self.spot.smooth_normal
		blended_normals = normals + (surrounding_normal - normals) * share
		blended_colors = colors + (self.spot.color - colors) * share
		return positions, blended_normals.astype(numpy.float32), blended_colors.astype(numpy.float32)


class LandingSite:

	def __init__(self, landscape_name, place, meters_per_unit):
		site_name = landscape_name + "_site"
		self.meters_per_unit = meters_per_unit
		self.spot = GroundSpot(landscape_name, place)
		self.model = SiteModel(site_name, self.spot)
		self.drive = RoverDrive(site_name, ROVER_STARTS[site_name])
		self.flight = HelicopterFlight(site_name) if "helicopter" in self.model.meshes else None
		self.eye_height = 0.7
		self.visible_within_meters = 1500.0
		self.dot_from_meters = 600.0
		self.dot_pixels = 2.0
		self.nearest_meters = 2.5
		self.patch_reach = 80.0

	def rover_in_landscape(self):
		x, z = self.drive.forward * self.drive.travelled
		return self.spot.position + self.spot.tilt @ numpy.array((x, self.eye_height, z)) / self.meters_per_unit

	def camera_target(self, distance, whole_view_distance):
		closeness = max(0.0, 1.0 - (distance / whole_view_distance) ** 2)
		return self.rover_in_landscape() * closeness

	def landscape_near_plane(self, distance):
		return min(1.0, max(0.08 * distance, 8.0 / self.meters_per_unit))

	def view_matrix(self, camera, target):
		yaw, pitch = math.radians(camera.yaw_degrees), math.radians(camera.pitch_degrees)
		turned = numpy.array(((math.cos(yaw), 0.0, math.sin(yaw)), (0.0, 1.0, 0.0), (-math.sin(yaw), 0.0, math.cos(yaw))))
		pitched = numpy.array(((1.0, 0.0, 0.0), (0.0, math.cos(pitch), -math.sin(pitch)), (0.0, math.sin(pitch), math.cos(pitch))))
		view = numpy.eye(4)
		view[:3, :3] = pitched @ turned
		view[:3, 3] = view[:3, :3] @ ((self.spot.position - target) * self.meters_per_unit)
		view[2, 3] -= camera.distance * self.meters_per_unit
		return view

	def draw(self, camera, target, field_of_view, aspect, sun_direction):
		distance = camera.distance * self.meters_per_unit
		if distance > self.dot_from_meters:
			self._draw_dot(camera.distance)
		if distance > self.visible_within_meters:
			return
		glClear(GL_DEPTH_BUFFER_BIT)
		glMatrixMode(GL_PROJECTION)
		glPushMatrix()
		glLoadIdentity()
		gluPerspective(field_of_view, aspect, 0.05 * distance, distance + self.patch_reach)
		glMatrixMode(GL_MODELVIEW)
		glPushMatrix()
		view = self.view_matrix(camera, target)
		direction = numpy.eye(4)
		direction[:3, :3] = view[:3, :3]
		glLoadMatrixd(direction.T.copy())
		glLightfv(GL_LIGHT0, GL_POSITION, sun_direction)
		tilt = numpy.eye(4)
		tilt[:3, :3] = self.spot.tilt
		glLoadMatrixd((view @ tilt).T.copy())
		placements = self.drive.placements()
		if self.flight is not None:
			placements.update(self.flight.placements())
		self.model.draw(placements)
		glPopMatrix()
		glMatrixMode(GL_PROJECTION)
		glPopMatrix()
		glMatrixMode(GL_MODELVIEW)

	def _draw_dot(self, distance):
		glPushAttrib(GL_ENABLE_BIT | GL_CURRENT_BIT | GL_POINT_BIT)
		glDisable(GL_LIGHTING)
		glPointSize(self.dot_pixels)
		glColor3f(*Constants.WHITE)
		x, y, z = self.rover_in_landscape()
		glBegin(GL_POINTS)
		glVertex3f(x, y + 0.003 * distance, z)
		glEnd()
		glPopAttrib()
