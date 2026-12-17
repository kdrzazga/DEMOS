import math

from lib.people.child_pose import hit_pose, release_pose, scooping_snow_pose, standing_pose, wind_up_pose
from lib.people.snowball import Snowball


def smooth(progress):
    progress = max(0.0, min(1.0, progress))
    return progress * progress * (3.0 - 2.0 * progress)


class SnowballThrower:
    def __init__(self, child, throwing_side, random_generator, quadric):
        self.child = child
        self.throwing_side = throwing_side
        self.random_generator = random_generator
        self.quadric = quadric
        self.opponents = ()
        self.target = None
        self.held_ball = None
        self.turn_speed = 220.0
        self.throw_speed = 9.0
        self.shortest_flight = 0.25
        self.aim_spread = 0.3
        self.idle_range = (0.4, 1.8)
        self.flinch_duration = 0.45
        self.flinch_strength = 0.75
        self.flinch_time = 0.0
        self.hit_pose = hit_pose()
        self.turning_phases = ("idle", "crouch", "pack", "rise", "wind_up")
        self.phase_plan = (("idle", standing_pose(), None),
                           ("crouch", scooping_snow_pose(), 0.7),
                           ("pack", scooping_snow_pose(), 0.6),
                           ("rise", standing_pose(), 0.5),
                           ("wind_up", wind_up_pose(throwing_side), 0.5),
                           ("throw", release_pose(throwing_side), 0.2),
                           ("follow_through", release_pose(throwing_side), 0.35),
                           ("recover", standing_pose(), 0.6))
        self.phase_index = 0
        self.phase_time = 0.0
        self.phase_length = self.random_generator.uniform(0.0, 2.5)
        self.phase_start_pose = standing_pose()
        self.base_pose = standing_pose()
        self.ground_height = None
        self.meadow_center = (child.x, child.z)
        self.orbit_radius = 0.0
        self.orbit_angle = 0.0
        self.running_amount = 0.0
        self.stride_phase = 0.0
        self.strides_per_second = 2.6
        self.running_hip_swing = 38.0
        self.running_knee_bend = (20.0, 60.0)
        self.running_turn_speed = 500.0
        self.largest_upper_body_twist = 60.0

    def _phase_name(self):
        return self.phase_plan[self.phase_index][0]

    def _enter_next_phase(self):
        self.phase_start_pose = self.base_pose
        self.phase_index = (self.phase_index + 1) % len(self.phase_plan)
        self.phase_time = 0.0
        name, _, length = self.phase_plan[self.phase_index]
        self.phase_length = self.random_generator.uniform(*self.idle_range) if length is None else length
        if name == "crouch":
            self.target = self.random_generator.choice(self.opponents)
        elif name == "pack":
            self.held_ball = Snowball(self.child, self.quadric)

    def join_meadow(self, center, ground_height):
        self.meadow_center = center
        self.ground_height = ground_height
        offset_x, offset_z = self.child.x - center[0], self.child.z - center[1]
        self.orbit_radius = math.hypot(offset_x, offset_z)
        self.orbit_angle = math.atan2(offset_z, offset_x)

    def _target_heading(self):
        return math.degrees(math.atan2(self.target.x - self.child.x, self.target.z - self.child.z))

    def _run_heading(self):
        return math.degrees(math.atan2(-math.sin(self.orbit_angle), math.cos(self.orbit_angle)))

    def _turn_towards(self, wanted, turn_speed, dt):
        difference = (wanted - self.child.facing + 180.0) % 360.0 - 180.0
        largest_turn = turn_speed * dt
        self.child.facing += max(-largest_turn, min(largest_turn, difference))

    def _turn(self, dt):
        if self.running_amount > 0.5:
            self._turn_towards(self._run_heading(), self.running_turn_speed, dt)
        elif self.target is not None and self._phase_name() in self.turning_phases:
            self._turn_towards(self._target_heading(), self.turn_speed, dt)

    def _run_around(self, angular_speed, dt):
        if self.running_amount <= 0.0:
            return
        self.orbit_angle += angular_speed * self.running_amount * dt
        self.stride_phase += math.tau * self.strides_per_second * self.running_amount * dt
        self.child.x = self.meadow_center[0] + math.cos(self.orbit_angle) * self.orbit_radius
        self.child.z = self.meadow_center[1] + math.sin(self.orbit_angle) * self.orbit_radius
        if self.ground_height is not None:
            self.child.y = self.ground_height(self.child.x, self.child.z)

    def _with_running(self, pose):
        if self.running_amount <= 0.0:
            return pose
        running = pose.blend(pose, 0.0)
        amount = self.running_amount
        relaxed_knee, lifted_knee = self.running_knee_bend
        for side, stride_offset in (("left", 0.0), ("right", math.pi)):
            swing = math.sin(self.stride_phase + stride_offset)
            hip_swing, knee_bend = pose.leg(side)
            running_knee = relaxed_knee + (lifted_knee - relaxed_knee) * max(0.0, -swing)
            running.set_leg(side, hip_swing + (self.running_hip_swing * swing - hip_swing) * amount,
                            knee_bend + (running_knee - knee_bend) * amount)
        running.waist_bend *= 1.0 - amount
        running.head_pitch *= 1.0 - amount
        if self.target is not None:
            towards_target = (self._target_heading() - self.child.facing + 180.0) % 360.0 - 180.0
            twist = max(-self.largest_upper_body_twist, min(self.largest_upper_body_twist, towards_target))
            running.twist += twist * amount
        return running

    def _aimed_velocity(self, start):
        aim = self.target.chest_position()
        aim = (aim[0] + self.random_generator.gauss(0.0, self.aim_spread),
               aim[1] + self.random_generator.gauss(0.0, self.aim_spread * 0.5),
               aim[2] + self.random_generator.gauss(0.0, self.aim_spread))
        across_x, rise, across_z = (aim[0] - start[0], aim[1] - start[1], aim[2] - start[2])
        flight = max(self.shortest_flight, math.hypot(across_x, across_z) / self.throw_speed)
        gravity = self.held_ball.gravity
        return across_x / flight, (rise + 0.5 * gravity * flight * flight) / flight, across_z / flight

    def _release(self):
        ball = self.held_ball
        start = self.child.mitten_position(self.throwing_side)
        ball.launch(start, self._aimed_velocity(start))
        self.held_ball = None
        return ball

    def flinch(self):
        self.flinch_time = self.flinch_duration

    def _flinch_amount(self):
        if self.flinch_time <= 0.0:
            return 0.0
        return math.sin(math.pi * self.flinch_time / self.flinch_duration) * self.flinch_strength

    def _phase_progress(self):
        return smooth(self.phase_time / max(self.phase_length, 1e-6))

    def update(self, dt, running_amount=0.0, angular_speed=0.0):
        released = None
        self.running_amount = running_amount
        self._run_around(angular_speed, dt)
        self.phase_time += dt
        self.flinch_time = max(0.0, self.flinch_time - dt)
        if self.phase_time >= self.phase_length:
            if self._phase_name() == "throw" and self.held_ball is not None:
                released = self._release()
            self._enter_next_phase()
        self._turn(dt)
        if self._phase_name() == "pack" and self.held_ball is not None:
            self.held_ball.growth = self._phase_progress()
        _, phase_pose, _ = self.phase_plan[self.phase_index]
        self.base_pose = self.phase_start_pose.blend(phase_pose, self._phase_progress())
        self.child.pose = self._with_running(self.base_pose.blend(self.hit_pose, self._flinch_amount()))
        self.child.update(dt)
        return released

    def draw_held_ball(self):
        if self.held_ball is not None:
            self.held_ball.draw_at(self.child.mitten_position(self.throwing_side))
