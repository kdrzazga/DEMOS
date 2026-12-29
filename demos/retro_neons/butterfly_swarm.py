import math

from demos.retro_neons.billboard_dance import BillboardDance
from demos.retro_neons.butterfly_model import Butterfly, ButterflyModel, WingPaint
from lib.animals.butterfly import Butterfly2D
from lib.butterfly_credits import ButterfliesAnim
from lib.vector3 import Vector3


def eased(progress):
    progress = min(max(progress, 0.0), 1.0)
    return progress * progress * (3.0 - 2.0 * progress)


class EscapingButterflies(ButterfliesAnim):

    def create_variants(self):
        self.hues = [self.random.uniform(0.0, 360.0) for _ in range(self.variant_count)]
        self.hue_index_of_image = {}
        widths = [self.random.randint(self.minimum_width_pixels, self.maximum_width_pixels) for _ in self.hues]
        return {scale: [self._variant_image(width * scale, hue_index) for hue_index, width in enumerate(widths)]
                for scale in (1, self.large_scale, self.huge_scale)}

    def _variant_image(self, width_pixels, hue_index):
        butterfly = Butterfly2D(width_pixels)
        butterfly.shape.pattern.hue = self.hues[hue_index]
        butterfly.render()
        self.hue_index_of_image[id(butterfly.image)] = hue_index
        return butterfly.image

    def let_one_out(self):
        inner_area = self.area.inflate(-self.area.width * 0.3, -self.area.height * 0.3)
        visible = [index for index, flyer in enumerate(self.flyers)
                   if inner_area.collidepoint(self.flyer_position(flyer, self.lane_offsets[index]))]
        if not visible:
            return None
        index = self.random.choice(visible)
        flyer = self.flyers[index]
        escapee = Escapee(self.flyer_position(flyer, self.lane_offsets[index]), self.flyer_velocity(flyer),
                          flyer.image.get_width(), self.hue_index_of_image[id(flyer.image)])
        self.flyers[index] = self.create_flyer(0.0, index)
        return escapee


class Escapee:

    def __init__(self, pixel_position, pixel_velocity, pixel_width, hue_index):
        self.pixel_position = pixel_position
        self.pixel_velocity = pixel_velocity
        self.pixel_width = pixel_width
        self.hue_index = hue_index


class ScreenSurface:

    def __init__(self, wall_screen):
        bottom_left, bottom_right, _, top_left = wall_screen.corners
        self.normal = wall_screen.face.normal
        self.metres_per_pixel = wall_screen.width / wall_screen.pixel_width
        self.image_right = (bottom_left - bottom_right).normalized()
        self.image_down = (bottom_left - top_left).normalized()
        self.image_top_left = top_left + (bottom_right - bottom_left)

    def point(self, pixel_position):
        return self.image_top_left + self.direction(pixel_position)

    def direction(self, pixels):
        return (self.image_right * pixels[0] + self.image_down * pixels[1]) * self.metres_per_pixel


class OpenAir:

    def __init__(self):
        self.lowest = Vector3(-6.0, 4.0, -61.0)
        self.highest = Vector3(43.0, 20.0, 2.0)

    def nearest_inside(self, point):
        return Vector3(*(min(max(value, low), high) for value, low, high in zip(point, self.lowest, self.highest)))

    def random_point(self, randomness):
        return Vector3(*(randomness.uniform(low, high) for low, high in zip(self.lowest, self.highest)))


class CameraPass:

    def __init__(self, randomness):
        self.duration = randomness.uniform(4.0, 6.0)
        self.elapsed = 0.0
        self.distance = randomness.uniform(4.0, 8.0)
        self.side = randomness.choice((-1.0, 1.0))
        self.widest_share = 0.75
        self.height_share = randomness.uniform(-0.28, 0.28)

    @property
    def finished(self):
        return self.elapsed >= self.duration

    def goal(self, seconds, camera):
        self.elapsed += seconds
        across_share = self.side * self.widest_share * (2.0 * self.elapsed / self.duration - 1.0)
        return (camera.eye() + (camera.forward() + camera.right() * across_share
                                + camera.up() * self.height_share) * self.distance)


class Wandering:

    def __init__(self, randomness, open_air):
        self.duration = randomness.uniform(4.0, 8.0)
        self.elapsed = 0.0
        self.place = open_air.random_point(randomness)

    @property
    def finished(self):
        return self.elapsed >= self.duration

    def goal(self, seconds, camera):
        self.elapsed += seconds
        return self.place


class ParadePlace:

    def __init__(self, leader, number):
        self.leader = leader
        self.seconds_behind_leader = 1.3 + 0.32 * number
        self.angle = 2.4 * number
        self.distance_from_track = 1.7

    def wanted_velocity(self, position):
        velocity = self.leader.track_velocity(self.seconds_behind_leader)
        flat = Vector3(velocity.x, 0.0, velocity.z)
        sideways = flat.cross(Vector3(0.0, 1.0, 0.0)).normalized() if flat.length() > 0.01 else Vector3(1.0, 0.0, 0.0)
        place = (self.leader.track_position(self.seconds_behind_leader)
                 + sideways * (self.distance_from_track * math.cos(self.angle))
                 + Vector3(0.0, self.distance_from_track * math.sin(self.angle), 0.0))
        return velocity + (place - position) * 1.2


class FreeButterfly:

    def __init__(self, butterfly, velocity, screen_normal, open_air, randomness):
        self.butterfly = butterfly
        self.position = butterfly.position
        self.velocity = velocity
        self.screen_normal = screen_normal
        self.open_air = open_air
        self.randomness = randomness
        self.start_size = butterfly.size
        self.free_size = min(max(butterfly.size, 0.8), 1.5)
        self.growing_seconds = 2.0
        self.leaving_seconds = 1.2
        self.leaving_speed = 3.5
        self.turning_upright_seconds = 1.8
        self.slowest_cruise = 4.0
        self.fastest_cruise = 14.0
        self.cruise_gain = 0.6
        self.responsiveness = 2.2
        self.steepest_climb = 0.6
        self.banking = 0.06
        self.flutter_height = 0.14
        self.camera_clearance = 3.5
        self.age = 0.0
        self.errand = CameraPass(randomness)
        self.visits_camera_next = False
        self.departing = False
        self.parade_place = None
        self.dance_place = None
        self.balloons = ()
        self.balloon_push = 3.0
        self.fastest_catching_up = 16.0
        self.departure_height = 70.0
        self.departure_nearest_wall_z = -54.0

    @property
    def gone(self):
        return self.departing and self.position.y >= self.departure_height

    def depart(self):
        self.departing = True

    def update(self, seconds, camera):
        self.age += seconds
        responsiveness = self.responsiveness if self.dance_place is None else self.dance_place.responsiveness
        change = (self._wanted_velocity(seconds, camera) - self.velocity) * min(responsiveness * seconds, 1.0)
        self.velocity = self.velocity + change
        self.position = self.position + self.velocity * seconds
        acceleration = change * (1.0 / seconds) if seconds > 0.0 else Vector3(0.0, 0.0, 0.0)
        self._pose(acceleration)
        self.butterfly.update(seconds)

    def _wanted_velocity(self, seconds, camera):
        if self.age < self.leaving_seconds:
            return self.screen_normal * self.leaving_speed
        place = self.dance_place or self.parade_place
        wanted = self._velocity_toward(place) if place else self._velocity_on_errand(seconds, camera)
        wanted = wanted + self._push_away_from(camera.eye(), self.camera_clearance)
        for balloon in self.balloons:
            wanted = wanted + self._push_away_from(balloon.position, balloon.clearance) * self.balloon_push
        return wanted

    def _velocity_toward(self, place):
        wanted = place.wanted_velocity(self.position)
        return wanted * min(1.0, self.fastest_catching_up / max(wanted.length(), 0.01))

    def _velocity_on_errand(self, seconds, camera):
        toward_goal = self._goal(seconds, camera) - self.position
        distance = toward_goal.length()
        cruise = min(self.slowest_cruise + self.cruise_gain * distance, self.fastest_cruise)
        return toward_goal.normalized() * min(cruise, 2.0 * distance)

    def _push_away_from(self, obstacle, clearance):
        away = self.position - obstacle
        closeness = 1.0 - away.length() / clearance
        if closeness <= 0.0:
            return Vector3(0.0, 0.0, 0.0)
        return away.normalized() * (self.fastest_cruise * closeness)

    def _goal(self, seconds, camera):
        if self.departing:
            return Vector3(self.position.x, self.departure_height + 10.0,
                           max(self.position.z - 10.0, self.departure_nearest_wall_z))
        if self.errand.finished:
            self.errand = (CameraPass(self.randomness) if self.visits_camera_next
                           else Wandering(self.randomness, self.open_air))
            self.visits_camera_next = not self.visits_camera_next
        return self.open_air.nearest_inside(self.errand.goal(seconds, camera))

    def _pose(self, acceleration):
        upright = eased(self.age / self.turning_upright_seconds)
        upward = Vector3(0.0, 1.0, 0.0) + Vector3(acceleration.x, 0.0, acceleration.z) * self.banking
        self.butterfly.upward = (self.screen_normal * (1.0 - upright) + upward * upright).normalized()
        self.butterfly.heading = self._heading(upright)
        self.butterfly.size = (self.start_size + (self.free_size - self.start_size)
                               * eased(self.age / self.growing_seconds))
        if self.dance_place is not None:
            self._pose_for_dance(self.dance_place.closeness(self.position))
        flutter = self.flutter_height * self.butterfly.size * upright * -math.cos(self.butterfly.flap_phase)
        self.butterfly.position = self.position + Vector3(0.0, flutter, 0.0)

    def _pose_for_dance(self, closeness):
        normal = self.dance_place.normal
        self.butterfly.size += (self.dance_place.size - self.butterfly.size) * closeness
        self.butterfly.upward = (self.butterfly.upward * (1.0 - closeness) + normal * closeness).normalized()
        along_screen = self.velocity - normal * self.velocity.dot(normal)
        if along_screen.length() > 0.3:
            self.butterfly.heading = (self.butterfly.heading * (1.0 - closeness)
                                      + along_screen.normalized() * closeness).normalized()

    def _heading(self, upright):
        flat = Vector3(self.velocity.x, 0.0, self.velocity.z)
        if flat.length() < 0.3:
            return self.butterfly.heading
        steepest = self.steepest_climb * flat.length()
        level_heading = (flat + Vector3(0.0, min(max(self.velocity.y, -steepest), steepest), 0.0)).normalized()
        share = 0.12 + 0.1 * upright
        return (self.butterfly.heading * (1.0 - share) + level_heading * share).normalized()


class ButterflySwarm:

    def __init__(self, wall_screen, randomness):
        self.wall_screen = wall_screen
        self.surface = ScreenSurface(wall_screen)
        self.randomness = randomness
        self.open_air = OpenAir()
        self.model = ButterflyModel()
        self.paints = [WingPaint(hue) for hue in wall_screen.escaping_butterflies.hues]
        self.first_group_size = 5
        self.seconds_between_first = 0.7
        self.seconds_between_later = 1.0
        self.most_in_the_air = 24
        self.most_in_parade = 16
        self.parade_start_delay = 2.0
        self.seconds_between_joining = 0.6
        self.seconds_to_next_joining = self.parade_start_delay
        self.parade_count = 0
        self.releasing = False
        self.dance = None
        self.fast_forward_step_seconds = 0.05
        self.released_count = 0
        self.seconds_to_next = 0.0
        self.free_butterflies = []

    def prepare(self):
        self.model.prepare()
        for paint in self.paints:
            paint.prepare()

    def start_releasing(self):
        self.releasing = True

    def stop_releasing(self):
        self.releasing = False

    def dance_over_screen(self):
        if self.dance is not None:
            return
        self.dance = BillboardDance(self.wall_screen)
        dancers = [free for free in self.free_butterflies if not free.departing]
        for dancer, place in zip(dancers, self.dance.places(len(dancers))):
            dancer.dance_place = place

    def fast_forward(self, seconds, camera):
        for _ in range(round(seconds / self.fast_forward_step_seconds)):
            self.wall_screen.escaping_butterflies.update(self.fast_forward_step_seconds)
            self.update(self.fast_forward_step_seconds, camera)

    @property
    def first_group_released(self):
        return self.released_count >= self.first_group_size

    def update(self, seconds, camera):
        if self.releasing:
            self.seconds_to_next -= seconds
            if self.seconds_to_next <= 0.0:
                self._release_one()
        if self.dance is not None:
            self.dance.update(seconds)
        for free_butterfly in self.free_butterflies:
            free_butterfly.update(seconds, camera)
        self.free_butterflies = [free for free in self.free_butterflies if not free.gone]

    def keep_clear_of(self, balloons):
        for free in self.free_butterflies:
            free.balloons = balloons

    def join_parade(self, leader, seconds):
        self.seconds_to_next_joining -= seconds
        if self.seconds_to_next_joining > 0.0 or self.parade_count >= self.most_in_parade:
            return
        candidates = [free for free in self.free_butterflies
                      if not free.departing and free.parade_place is None and free.age >= free.turning_upright_seconds]
        if not candidates:
            return
        place = ParadePlace(leader, self.parade_count)
        track_position = leader.track_position(place.seconds_behind_leader)
        nearest = min(candidates, key=lambda free: (free.position - track_position).length())
        nearest.parade_place = place
        self.parade_count += 1
        self.seconds_to_next_joining = self.seconds_between_joining

    def _release_one(self):
        escapee = self.wall_screen.escaping_butterflies.let_one_out()
        if escapee is None:
            return
        self.free_butterflies.append(self._freed(escapee))
        self.released_count += 1
        self.seconds_to_next = (self.seconds_between_later if self.first_group_released
                                else self.seconds_between_first)
        staying = [free for free in self.free_butterflies if not free.departing]
        if len(staying) > self.most_in_the_air:
            next(free for free in staying if free.parade_place is None).depart()

    def _freed(self, escapee):
        velocity = self.surface.direction(escapee.pixel_velocity)
        butterfly = Butterfly(self.model, self.paints[escapee.hue_index], self.surface.point(escapee.pixel_position),
                              escapee.pixel_width * self.surface.metres_per_pixel)
        butterfly.heading = velocity.normalized()
        butterfly.upward = self.surface.normal
        butterfly.flap_frequency = self.randomness.uniform(2.2, 3.6)
        return FreeButterfly(butterfly, velocity, self.surface.normal, self.open_air, self.randomness)

    def draw(self):
        for free_butterfly in self.free_butterflies:
            free_butterfly.butterfly.draw()
