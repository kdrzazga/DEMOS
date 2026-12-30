import math

from lib.animals.penguin import Penguin, PenguinPose
from lib.winter_demo.vector_math import ease


class WaddlingPenguin:
    def __init__(self, penguin, start, end_x, stops, delay, ground_height, camera_position):
        self.penguin = penguin
        self.start = start
        self.end_x = end_x
        self.stops = stops
        self.delay = delay
        self.ground_height = ground_height
        self.camera_position = camera_position
        self.speed = 0.55
        self.steps_per_second = 2.4 * (0.7 / penguin.height) ** 0.5
        self.waddle_angle = 9.0
        self.lean_angle = 5.0
        self.flipper_spread = 14.0
        self.flipper_flap = 8.0
        self.head_bob = 4.0
        self.walking_facing = 90.0
        self.turn_speed = 100.0
        self.shortest_turn = 0.6
        self.highest_look_up = 25.0
        self.wave_delay = 1.0
        self.wave_duration = 9.0
        self.wave_ramp = 0.3
        self.wave_lift = 110.0
        self.wave_swing = 35.0
        self.waves_per_second = 2.0
        self.widest_head_turn = 60.0
        self.head_turn_release = 130.0
        self.beak_calls = (1.6, 2.4, 3.2, 6.2, 7.0)
        self.beak_call_length = 0.6
        self.penguin.facing = self.walking_facing
        self.visible = False
        self.arrived = False

    def arrival_time(self):
        return self.delay + (self.end_x - self.start[0]) / self.speed

    def wave_start(self):
        return self.arrival_time() + self._turn_duration() + self.wave_delay

    def _turn_angle(self):
        camera_facing = math.degrees(math.atan2(self.camera_position[0] - self.end_x,
                                                self.camera_position[2] - self.start[1]))
        return camera_facing - self.walking_facing

    def _turn_duration(self):
        return max(self.shortest_turn, abs(self._turn_angle()) / self.turn_speed)

    def _head_turn_towards(self, eye):
        azimuth = math.degrees(math.atan2(eye[0] - self.penguin.x, eye[2] - self.penguin.z))
        offset = (azimuth - self.penguin.facing + 180.0) % 360.0 - 180.0
        releasing = (180.0 - abs(offset)) / (180.0 - self.head_turn_release)
        return math.copysign(min(abs(offset), self.widest_head_turn, self.widest_head_turn * releasing), offset)

    def _beak_opening(self, waving_for):
        return max(max(0.0, math.sin(math.pi * min(1.0, max(0.0, (waving_for - call) / self.beak_call_length))))
                   for call in self.beak_calls)

    def _look_up_towards(self, eye):
        eye_height = self.ground_height(self.end_x, self.start[1]) + self.penguin.head_center_y
        across = math.hypot(eye[0] - self.end_x, eye[2] - self.start[1])
        rise = math.degrees(math.atan2(eye[1] - eye_height, across))
        return min(self.highest_look_up, rise)

    def update(self, since_start, camera_eye):
        walking_for = since_start - self.delay
        standing_for = since_start - self.arrival_time()
        self.visible = walking_for >= 0.0 and (self.stops or standing_for < 0.0)
        if not self.visible:
            return
        self.arrived = self.stops and standing_for >= 0.0
        x = min(self.end_x, self.start[0] + self.speed * walking_for)
        z = self.start[1]
        self.penguin.x, self.penguin.z = x, z
        self.penguin.y = self.ground_height(x, z)
        turn = 0.0
        waving = 0.0
        if self.arrived:
            turn = ease(standing_for / self._turn_duration())
            self.penguin.facing = self.walking_facing + self._turn_angle() * turn
            waving_for = standing_for - self._turn_duration() - self.wave_delay
            waving = ease(waving_for / self.wave_ramp) * ease((self.wave_duration - waving_for) / self.wave_ramp)
        pose = self._waddle_pose(walking_for, 1.0 - turn, turn, camera_eye)
        if self.arrived:
            pose.head_turn = self._head_turn_towards(camera_eye) * turn
            pose.beak_open = self._beak_opening(waving_for)
        if waving > 0.0:
            self._wave(pose, standing_for, waving)
        self.penguin.pose = pose

    def _waddle_pose(self, walking_for, stepping, looking, camera_eye):
        swing = math.sin(math.pi * self.steps_per_second * walking_for) * stepping
        pose = PenguinPose()
        pose.waddle = self.waddle_angle * swing
        pose.lean = self.lean_angle * stepping
        pose.head_nod = self.head_bob * abs(swing) - self._look_up_towards(camera_eye) * looking
        pose.foot_lift["left"] = max(0.0, swing)
        pose.foot_lift["right"] = max(0.0, -swing)
        for side, sign in (("left", 1.0), ("right", -1.0)):
            pose.flipper_raise[side] = self.flipper_spread * stepping + self.flipper_flap * max(0.0, sign * swing)
        return pose

    def _wave(self, pose, standing_for, waving):
        for side, phase in (("left", 0.0), ("right", math.pi)):
            wave = self.wave_lift + self.wave_swing * math.sin(math.tau * self.waves_per_second * standing_for + phase)
            pose.flipper_raise[side] += (wave - pose.flipper_raise[side]) * waving

    def draw(self):
        if self.visible:
            self.penguin.draw()


class PenguinParade:
    def __init__(self, lane_z, start_x, center_x, exit_x, ground_height, camera_position):
        self.pair_gap = 0.5
        self.pair_stagger = 0.15
        self.trailing_distance = 10.0
        self.trailing_pace = 1.5
        tall_thin = Penguin(start_x, 0.0, lane_z, height=0.95, beak_size=0.6, obesity=0.75)
        short_fat = Penguin(start_x, 0.0, lane_z, height=0.6, beak_size=0.6, obesity=1.5)
        long_beak = Penguin(start_x, 0.0, lane_z, height=0.8, beak_size=1.8, obesity=1.0, santa_hat=True)
        first = WaddlingPenguin(tall_thin, (start_x, lane_z - self.pair_gap * 0.5), exit_x, False, 0.0,
                                ground_height, camera_position)
        stagger_delay = self.pair_stagger / first.speed
        second = WaddlingPenguin(short_fat, (start_x, lane_z + self.pair_gap * 0.5), exit_x, False, stagger_delay,
                                 ground_height, camera_position)
        trailing_delay = self.trailing_distance / first.speed
        third = WaddlingPenguin(long_beak, (start_x, lane_z), center_x, True, trailing_delay, ground_height,
                                camera_position)
        third.speed *= self.trailing_pace
        third.steps_per_second *= self.trailing_pace
        self.walkers = (first, second, third)

    def update(self, since_start, camera_eye):
        for walker in self.walkers:
            walker.update(since_start, camera_eye)

    def draw(self):
        for walker in self.walkers:
            walker.draw()
