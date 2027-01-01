import math

from lib.winter_demo.vector_math import ease


class PresentGlance:
    def __init__(self, opener):
        self.opener = opener
        self.first_gap = 40.0
        self.full_gap = 22.0
        self.leaving_gap = 0.0
        self.last_gap = -11.0
        self.strength = 0.5
        self.looking_away_fade = 1.0

    def _share(self):
        if not self.opener.standing_by():
            return 0.0
        gap = self.opener.group_gap()
        noticing = ease((self.first_gap - gap) / (self.first_gap - self.full_gap))
        leaving = ease((gap - self.last_gap) / (self.leaving_gap - self.last_gap))
        return self.strength * noticing * leaving

    def _angles(self, eye, target):
        x, y, z = (end - start for start, end in zip(eye, target))
        return math.atan2(x, z), math.atan2(y, math.hypot(x, z)), math.dist(eye, target)

    def turn(self, camera):
        share = self._share()
        if share <= 0.0:
            return
        yaw, pitch, distance = self._angles(camera.eye, camera.target)
        present_yaw, present_pitch, _ = self._angles(camera.eye, self.opener.present.mouth())
        turn = (present_yaw - yaw + math.pi) % math.tau - math.pi
        share *= ease((math.pi - abs(turn)) / self.looking_away_fade)
        yaw += turn * share
        pitch += (present_pitch - pitch) * share
        eye_x, eye_y, eye_z = camera.eye
        camera.target = (eye_x + math.sin(yaw) * math.cos(pitch) * distance, eye_y + math.sin(pitch) * distance,
                         eye_z + math.cos(yaw) * math.cos(pitch) * distance)
