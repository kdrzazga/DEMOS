import math

from demos.retro_neons.flight import FlightCamera
from lib.vector3 import Vector3


def eased(progress):
    progress = min(max(progress, 0.0), 1.0)
    return progress * progress * (3.0 - 2.0 * progress)


class ContinuedShot:

    def __init__(self, tour, seconds_already_shown):
        self.tour = tour
        self.seconds_already_shown = seconds_already_shown

    def eye_and_target(self, seconds):
        return self.tour.eye_and_target(self.seconds_already_shown + seconds)


class SwayingSignShot:

    def __init__(self, sign_view, distance):
        self.sign_view = sign_view
        self.distance = distance
        self.sideways_degrees = 16.0
        self.upward_degrees = 7.0
        self.sideways_seconds = 5.0
        self.upward_seconds = 3.5

    def eye_and_target(self, seconds):
        sideways = math.radians(self.sideways_degrees) * math.sin(2.0 * math.pi * seconds / self.sideways_seconds)
        upward = math.radians(self.upward_degrees) * math.sin(2.0 * math.pi * seconds / self.upward_seconds)
        direction = (self.sign_view.normal + self.sign_view.across * math.tan(sideways)
                     + self.sign_view.upward * math.tan(upward)).normalized()
        return self.sign_view.center + direction * self.distance, self.sign_view.center


class BalloonShot:

    def __init__(self, balloon, companion, eye):
        self.balloon = balloon
        self.companion = companion
        self.eye = eye
        self.eye_for_two = Vector3(8.0, 17.0, 1.0)
        self.middle_for_two = Vector3(25.0, 0.0, -33.0)
        self.following_two_share = 0.25
        self.moving_to_two_seconds = 6.0
        self.circle_middle = Vector3(19.0, 19.0, -32.0)
        self.following_share = 0.6

    def eye_and_target(self, seconds):
        target = self._followed(self.balloon.position)
        two_share = eased(self.companion.flight_seconds / self.moving_to_two_seconds)
        if two_share == 0.0:
            return self.eye, target
        middle = (self.balloon.position + self.companion.position) * 0.5
        followed_middle = self.middle_for_two + (middle - self.middle_for_two) * self.following_two_share
        target_for_two = Vector3(followed_middle.x, middle.y, followed_middle.z)
        return self.eye + (self.eye_for_two - self.eye) * two_share, target + (target_for_two - target) * two_share

    def _followed(self, place):
        return self.circle_middle + (place - self.circle_middle) * self.following_share


class StillShot:

    def __init__(self, eye, target):
        self.eye = eye
        self.target = target

    def eye_and_target(self, seconds):
        return self.eye, self.target


class Cut:

    def __init__(self, start_seconds, turning_seconds, shot):
        self.start_seconds = start_seconds
        self.turning_seconds = turning_seconds
        self.shot = shot


class CutTour:

    def __init__(self):
        self.holds_final_view = True
        self.duration = math.inf
        self.cuts = ()

    def eye_and_target(self, seconds):
        view = self.cuts[0].shot.eye_and_target(seconds - self.cuts[0].start_seconds)
        for cut in self.cuts[1:]:
            if seconds < cut.start_seconds:
                break
            since_cut = seconds - cut.start_seconds
            view = self._between(view, cut.shot.eye_and_target(since_cut), eased(since_cut / cut.turning_seconds))
        return view

    @staticmethod
    def _between(earlier, later, share):
        if share >= 1.0:
            return later
        (start_eye, start_target), (end_eye, end_target) = earlier, later
        start_yaw, start_pitch = FlightCamera.heading_of(start_target - start_eye)
        end_yaw, end_pitch = FlightCamera.heading_of(end_target - end_eye)
        yaw = math.radians(start_yaw + ((end_yaw - start_yaw + 180.0) % 360.0 - 180.0) * share)
        pitch = math.radians(start_pitch + (end_pitch - start_pitch) * share)
        start_distance = (start_target - start_eye).length()
        distance = start_distance + ((end_target - end_eye).length() - start_distance) * share
        eye = start_eye + (end_eye - start_eye) * share
        direction = Vector3(math.sin(yaw) * math.cos(pitch), math.sin(pitch), math.cos(yaw) * math.cos(pitch))
        return eye, eye + direction * distance


class BalloonTour(CutTour):

    def __init__(self, arcs, arcs_seconds, sign_view, balloon, companion):
        super().__init__()
        self.sign_share_of_view = 0.8
        self.video_eye = Vector3(17.0, 9.8, -43.9)
        self.square_eye = Vector3(19.0, 12.0, 1.0)
        self.travel_to_sign_seconds = 4.0
        self.sway_before_glowing_seconds = 1.5
        self.stay_after_leaving_seconds = 0.2
        self.travel_to_square_seconds = 3.5
        self.first_balloon_scene_seconds = 4.0
        self.glance_turning_seconds = 1.3
        self.glance_seconds = 1.5
        self.glowing_start_seconds = self.travel_to_sign_seconds + self.sway_before_glowing_seconds
        sign_distance = sign_view.distance_filling(self.sign_share_of_view, arcs.field_of_view, arcs.view_aspect)
        balloon_shot = BalloonShot(balloon, companion, self.square_eye)
        follow_start = (self.glowing_start_seconds + balloon.seconds_before_leaving
                        + self.stay_after_leaving_seconds)
        glance_start = follow_start + self.travel_to_square_seconds + self.first_balloon_scene_seconds
        return_start = glance_start + self.glance_turning_seconds + self.glance_seconds
        self.cuts = (Cut(-1.0, 0.5, ContinuedShot(arcs, arcs_seconds - 1.0)),
                     Cut(0.0, self.travel_to_sign_seconds, SwayingSignShot(sign_view, sign_distance)),
                     Cut(follow_start, self.travel_to_square_seconds, balloon_shot),
                     Cut(glance_start, self.glance_turning_seconds, StillShot(self.video_eye, arcs.screen_view.center)),
                     Cut(return_start, self.glance_turning_seconds, balloon_shot))
