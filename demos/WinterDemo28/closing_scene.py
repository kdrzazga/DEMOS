import math
import os

from OpenGL.GL import *

from lib.winter_demo.caption_layout import StompedCaption
from lib.winter_demo.ice_caption import IceCaption
from lib.winter_demo.snow_logo import SnowLogo
from lib.winter_demo.typed_snow_text import TypedSnowText
from lib.winter_demo.vector_math import clamp01, ease


class ClosingScene:
    def __init__(self, course, hills, distance, lane, end_time):
        self.hills = hills
        self.size = 0.7
        self.slowing_start = end_time - 8.0
        self.stop_time = end_time - 4.0
        self.first_letter_time = self.slowing_start + 0.9
        self.eye_height = 6.9
        self.eye_back = 5.6
        self.view_center = 1.3
        self.ice_color = (0.0, 0.70, 0.82, 0.62)
        self.ice_core_color = (0.08, 0.82, 0.92)
        self.ice_rim_color = (0.72, 1.0, 1.0, 0.80)
        self.ice_glow_color = (0.45, 1.0, 1.0, 0.30)
        self.field_of_view = 47.0
        self.lowest = 0.6
        self.logo_fade = 0.5
        self.room_radius = 7.0
        self.elapsed = 0.0
        self.last_eye = None
        self.start_view = None
        self.x, self.z = course.spot(distance, lane)
        track_x, track_z = course.spot(distance, 0.0)
        self.facing = math.atan2(track_x - self.x, track_z - self.z)
        self.turning_side = math.copysign(1.0, lane)
        self.ground = hills.surface_height(self.x, self.z)
        self._lay_out()

    def _lay_out(self):
        layout = StompedCaption(0.0, 0.0)
        self.layout = layout
        self.caption = IceCaption(layout, self._local_ground, seed=27)
        self.caption.drop_interval = 0.23
        self._color_letters()
        self.text = TypedSnowText("was delivered to you by", 0.0, layout.bottom_z + 0.45, 9.0, self._local_ground)
        logo_width = 5.6
        logo_top = self.text.top + self.text.depth + 0.15
        logo_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "lib", "resources", "K&Alogo.png")
        self.logo = SnowLogo(logo_path, logo_width / 2.0, logo_top, logo_width, self._local_ground)
        self.text_time = self.first_letter_time + self.caption.duration() + 0.1
        self.logo_time = self.text_time + self.text.duration() + 0.1

    def _color_letters(self):
        for placed_letter in self.caption.placed_letters:
            letter = placed_letter.letter
            letter.shell_color = self.ice_color
            letter.core_color = self.ice_core_color
            letter.rim_color = self.ice_rim_color
            letter.crack_glow_color = self.ice_glow_color

    def _world_spot(self, local_x, local_z):
        sine, cosine = math.sin(self.facing) * self.size, math.cos(self.facing) * self.size
        return self.x + cosine * local_x + sine * local_z, self.z - sine * local_x + cosine * local_z

    def first_letter_edge(self):
        layout = self.layout
        return self._world_spot(layout.row_left(0), layout.top_z + layout.letter_height * 0.5)

    def _local_ground(self, local_x, local_z):
        return (self.hills.surface_height(*self._world_spot(local_x, local_z)) - self.ground) / self.size

    def _resting_view(self):
        target_x, target_z = self._world_spot(0.0, self.view_center)
        target = (target_x, self.hills.surface_height(target_x, target_z), target_z)
        eye = (target_x + math.sin(self.facing) * self.eye_back, target[1] + self.eye_height,
               target_z + math.cos(self.facing) * self.eye_back)
        return eye, target

    def _angles(self, eye, target):
        x, y, z = (end - start for start, end in zip(eye, target))
        return math.atan2(x, z), math.atan2(y, math.hypot(x, z))

    def _remember_ride(self, dt, camera):
        if self.last_eye is not None and dt > 0.0:
            self.start_velocity = tuple((now - before) / dt for before, now in zip(self.last_eye, camera.eye))
        self.last_eye = camera.eye
        self.start_eye = camera.eye
        self.start_view = self._angles(camera.eye, camera.target)
        self.start_zoom = camera.zoom

    def update(self, dt, camera):
        self.elapsed += dt
        if self.elapsed < self.slowing_start:
            self._remember_ride(dt, camera)
            return
        self.caption.update(self.elapsed - self.first_letter_time, dt)
        self.text.update(self.elapsed - self.text_time)
        self._slow_down(camera)

    def _slow_down(self, camera):
        slowing_time = self.stop_time - self.slowing_start
        progress = clamp01((self.elapsed - self.slowing_start) / slowing_time)
        resting_eye, resting_target = self._resting_view()
        arrived = ease(progress)
        coasting = progress * (1.0 - progress) ** 2 * slowing_time
        x, y, z = (start + (end - start) * arrived + speed * coasting
                   for start, end, speed in zip(self.start_eye, resting_eye, self.start_velocity))
        camera.eye = (x, max(y, self.hills.surface_height(x, z) + self.lowest), z)
        resting_yaw, resting_pitch = self._angles(resting_eye, resting_target)
        yaw, pitch = self.start_view
        turn = (resting_yaw - yaw) * self.turning_side % math.tau * self.turning_side
        yaw += turn * arrived
        pitch += (resting_pitch - pitch) * arrived
        camera.target = (camera.eye[0] + math.sin(yaw) * math.cos(pitch) * 10.0, camera.eye[1] + math.sin(pitch) * 10.0,
                         camera.eye[2] + math.cos(yaw) * math.cos(pitch) * 10.0)
        camera.zoom = self.start_zoom + (self.field_of_view - self.start_zoom) * arrived

    def warm_up(self):
        for placed_letter in self.caption.placed_letters:
            placed_letter.draw(0.0)

    def draw(self):
        if self.elapsed < self.slowing_start:
            return
        glPushMatrix()
        glTranslatef(self.x, self.ground, self.z)
        glRotatef(math.degrees(self.facing), 0.0, 1.0, 0.0)
        glScalef(self.size, self.size, self.size)
        self.text.draw(1.0)
        self.logo.draw(ease((self.elapsed - self.logo_time) / self.logo_fade))
        self.caption.draw()
        glPopMatrix()
