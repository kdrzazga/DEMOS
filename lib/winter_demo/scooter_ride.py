import math

from OpenGL.GL import *


def group_middle(rides):
    shares = [ride.group_share() for ride in rides]
    return sum(ride.distance * share for ride, share in zip(rides, shares)) / sum(shares)


class ScooterRide:
    def __init__(self, scooter, rider, course, hills, lane, head_start, own_hills, phase=0.0):
        self.scooter = scooter
        self.rider = rider
        self.course = course
        self.hills = hills
        self.lane = lane
        self.head_start = head_start
        self.own_hills = own_hills
        self.phase = phase
        self.speed = 10.0
        self.along_drift = 1.1
        self.along_drift_speed = 0.37
        self.lane_drift = 0.30
        self.lane_drift_speed = 0.9
        self.gravity = 7.0
        self.longest_step = 1.0 / 90.0
        self.airborne_gap = 0.05
        self.turn_lean = 7.0
        self.tilt_speed = 9.0
        self.air_tilt_speed = 2.6
        self.nose_lift_share = 0.55
        self.spring_stiffness = 190.0
        self.spring_damping = 15.0
        self.landing_push = 0.42
        self.deepest_squat = 0.13
        self.hanging_tracks = 0.07
        self.hanging = 0.0
        self.get_up_distance = 6.0
        self.get_up_speed = 4.5
        self.elapsed = 0.0
        self.parked = False
        self.squat = 0.0
        self.squat_speed = 0.0
        self.standing = 0.0
        self.landing_strength = 0.0
        self.airborne = False
        self.jump_count = 0
        self.distance = self._distance_at(0.0)
        self._steer()
        self._feel_ground()
        self.y = self._ground()
        self.pitch = self._ground_pitch()
        self.roll = self._ground_roll()
        self.climb_speed = -math.tan(math.radians(self.pitch)) * self.speed

    def group_share(self):
        return 1.0

    def _distance_at(self, elapsed):
        return (self.head_start + self.speed * elapsed
                + self.along_drift * math.sin(elapsed * self.along_drift_speed + self.phase))

    def _current_lane(self):
        return self.lane + self.lane_drift * math.sin(self.elapsed * self.lane_drift_speed + self.phase * 2.0)

    def _steer(self):
        self.x, self.z = self.course.spot(self.distance, self._current_lane())
        self.heading = self.course.heading(self.distance)

    def _height_beside(self, along, across):
        sine, cosine = math.sin(self.heading), math.cos(self.heading)
        return self.hills.surface_height(self.x + sine * along + cosine * across, self.z + cosine * along - sine * across)

    def _feel_ground(self):
        across, along = self.scooter.track_spots[1]
        self.front_height, self.back_height = self._height_beside(along, 0.0), self._height_beside(-along, 0.0)
        self.left_height, self.right_height = self._height_beside(0.0, across), self._height_beside(0.0, -across)

    def _ground(self):
        return (self.front_height + self.back_height) / 2.0

    def _ground_pitch(self):
        reach = self.scooter.track_spots[0][1]
        rise = self.front_height - self.back_height
        return -math.degrees(math.atan2(rise, 2.0 * reach))

    def _ground_roll(self):
        reach = self.scooter.track_spots[1][0]
        rise = self.left_height - self.right_height
        bend = self.course.heading(self.distance + 2.0) - self.course.heading(self.distance - 2.0)
        bend = (bend + math.pi) % math.tau - math.pi
        return math.degrees(math.atan2(rise, 2.0 * reach)) - self.turn_lean * bend * 2.0

    def _fly_or_land(self, dt):
        ground = self._ground()
        free_height = self.y + self.climb_speed * dt - 0.5 * self.gravity * dt * dt
        if free_height > ground:
            self.y = free_height
            self.climb_speed -= self.gravity * dt
            if not self.airborne and free_height - ground > self.airborne_gap:
                self.airborne = True
                self.jump_count += 1
            return
        ground_speed = (ground - self.y) / dt
        if self.airborne:
            self.airborne = False
            self.landing_strength = max(self.landing_strength, self._landing_impact())
            self.squat_speed += self.landing_strength * self.landing_push
        self.y = ground
        self.climb_speed = max(-self.speed, min(self.speed, ground_speed))

    def _landing_impact(self):
        ground_slope = -math.tan(math.radians(self._ground_pitch()))
        return max(0.0, ground_slope * self.speed - self.climb_speed)

    def _settle_tilt(self, dt):
        if self.airborne:
            wanted_pitch = -math.degrees(math.atan2(self.climb_speed, self.speed)) * self.nose_lift_share
            wanted_roll, tilt_speed = 0.0, self.air_tilt_speed
        else:
            wanted_pitch, wanted_roll, tilt_speed = self._ground_pitch(), self._ground_roll(), self.tilt_speed
        share = 1.0 - math.exp(-tilt_speed * dt)
        self.pitch += (wanted_pitch - self.pitch) * share
        self.roll += (wanted_roll - self.roll) * share

    def _settle_springs(self, dt):
        self.squat_speed -= (self.squat * self.spring_stiffness + self.squat_speed * self.spring_damping) * dt
        self.squat = max(-0.03, min(self.deepest_squat, self.squat + self.squat_speed * dt))
        wanted_hanging = self.hanging_tracks if self.airborne else 0.0
        self.hanging += (wanted_hanging - self.hanging) * (1.0 - math.exp(-12.0 * dt))

    def nearest_jump(self):
        return min((self.course.gap_ahead(self.distance, hill.distance) for hill in self.own_hills), key=abs,
                   default=math.inf)

    def _stand_or_sit(self, dt):
        getting_ready = 0.0 < self.nearest_jump() < self.get_up_distance
        wanted = 1.0 if self.airborne or getting_ready else 0.0
        largest_change = self.get_up_speed * dt
        self.standing += max(-largest_change, min(largest_change, wanted - self.standing))

    def update(self, dt):
        self.landing_strength = 0.0
        steps = max(1, math.ceil(dt / self.longest_step))
        for _ in range(steps):
            self._advance(dt / steps)
        self.scooter.front_droop = self.scooter.rear_droop = self.hanging - self.squat
        eased = self.standing * self.standing * (3.0 - 2.0 * self.standing)
        glance, nod = self._look(1.0 - eased)
        self.rider.ride(eased, head_turn=glance, head_nod=nod)

    def _look(self, seated):
        return 24.0 * math.sin(self.elapsed * 0.8 + self.phase * 3.0) * seated, self.squat * 90.0

    def _move(self, dt):
        self.elapsed += dt
        before = self.distance
        self.distance = self._distance_at(self.elapsed)
        self.scooter.drive(self.distance - before)
        self._steer()

    def _advance(self, dt):
        if dt <= 0.0:
            return
        self._move(dt)
        self._feel_ground()
        self._fly_or_land(dt)
        self._settle_tilt(dt)
        self._settle_springs(dt)
        self._stand_or_sit(dt)

    def position(self):
        return self.x, self.y, self.z

    def track_contact(self, side, along=-0.95):
        sine, cosine = math.sin(self.heading), math.cos(self.heading)
        across = side * self.scooter.track_spots[1][0]
        return self.x + sine * along + cosine * across, self.z + cosine * along - sine * across

    def in_view(self, view_cone):
        return view_cone.touches((self.x, self.y + 0.7, self.z), 1.8)

    def draw(self):
        glPushMatrix()
        glTranslatef(self.x, self.y - self.squat, self.z)
        glRotatef(math.degrees(self.heading), 0.0, 1.0, 0.0)
        glRotatef(self.pitch, 1.0, 0.0, 0.0)
        glRotatef(self.roll, 0.0, 0.0, 1.0)
        self.scooter.draw()
        self.rider.draw()
        glPopMatrix()
