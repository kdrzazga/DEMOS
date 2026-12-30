import math

from lib.people.child_pose import SIDE_SIGNS, hit_pose, release_pose, scooping_snow_pose, standing_pose, wind_up_pose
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
        self.other_targets = ()
        self.other_target_share = 0.0
        self.nearby_target_count = 4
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
        self.turning_phases = ("idle", "crouch", "pack", "rise", "wind_up", "throw")
        self.widest_running_throw = 70.0
        self.widest_standing_throw = 15.0
        self.aim_twist = 0.0
        self.twist_speed = 360.0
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
        self.fighting = True
        self.resume_delay_range = (0.2, 0.8)
        self.route = None
        self.route_heading = None
        self.lift = 0.0
        self.route_ramp_speed = 5.0
        self.settle_speed = 4.0
        self.settled_pose = standing_pose()
        self.footprints = None
        self.route_footprints = None
        self.printing = True
        self.running_arm_swing = 35.0
        self.running_elbow_bend = 70.0

    def _phase_name(self):
        return self.phase_plan[self.phase_index][0]

    def _enter_next_phase(self):
        self.phase_start_pose = self.base_pose
        self.phase_index = (self.phase_index + 1) % len(self.phase_plan)
        self.phase_time = 0.0
        name, _, length = self.phase_plan[self.phase_index]
        self.phase_length = self.random_generator.uniform(*self.idle_range) if length is None else length
        if name == "crouch":
            self.target = self._choose_target()
        elif name == "pack":
            self.held_ball = Snowball(self.child, self.quadric)
        elif name == "wind_up":
            self._prefer_reachable_target()

    def _is_running(self):
        return self.running_amount > 0.5

    def _angle_to(self, target):
        heading = math.degrees(math.atan2(target.x - self.child.x, target.z - self.child.z))
        return (heading - self.child.facing + 180.0) % 360.0 - 180.0

    def _would_run_away_from_throw(self):
        if not self.fighting or self._phase_name() != "throw":
            return False
        away = (self._target_heading() - self._run_heading() + 180.0) % 360.0 - 180.0
        return abs(away) > self.widest_running_throw

    def _prefer_reachable_target(self):
        if self._is_running() and abs(self._angle_to(self.target)) > self.widest_running_throw:
            candidates = self.opponents + tuple(self.other_targets)
            self.target = min(candidates, key=lambda target: abs(self._angle_to(target)))

    def _is_waiting_to_aim(self):
        if self._phase_name() != "wind_up" or self.target is None:
            return False
        self._prefer_reachable_target()
        widest = self.widest_running_throw if self._is_running() else self.widest_standing_throw
        return abs(self._angle_to(self.target)) > widest

    def _choose_target(self):
        if self.other_targets and self.random_generator.random() < self.other_target_share:
            nearest = sorted(self.other_targets,
                             key=lambda target: math.hypot(target.x - self.child.x, target.z - self.child.z))
            return self.random_generator.choice(nearest[:self.nearby_target_count])
        return self.random_generator.choice(self.opponents)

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

    def stop_fighting(self):
        self.fighting = False
        self.held_ball = None
        self.target = None

    def resume_fighting(self):
        self.fighting = True
        self.phase_index = 0
        self.phase_time = 0.0
        self.phase_length = self.random_generator.uniform(*self.resume_delay_range)
        self.phase_start_pose = self.base_pose

    def follow(self, route):
        self.route = route

    def _turn(self, dt):
        if self.route is not None and self.route_heading is not None and self.running_amount > 0.3:
            self._turn_towards(self.route_heading, self.running_turn_speed, dt)
        elif self.route is None and self._is_running():
            if not self._would_run_away_from_throw():
                self._turn_towards(self._run_heading(), self.running_turn_speed, dt)
        elif self.fighting and self.target is not None and self._phase_name() in self.turning_phases:
            self._turn_towards(self._target_heading(), self.turn_speed, dt)

    def _twist_towards_target(self, dt):
        wanted = 0.0 if self.target is None else self._angle_to(self.target)
        wanted = max(-self.largest_upper_body_twist, min(self.largest_upper_body_twist, wanted))
        largest_change = self.twist_speed * dt
        self.aim_twist += max(-largest_change, min(largest_change, wanted - self.aim_twist))

    def _run_around(self, angular_speed, dt):
        if self.running_amount <= 0.0:
            return
        self.orbit_angle += angular_speed * self.running_amount * dt
        self.child.x = self.meadow_center[0] + math.cos(self.orbit_angle) * self.orbit_radius
        self.child.z = self.meadow_center[1] + math.sin(self.orbit_angle) * self.orbit_radius
        self.printing = True
        self.route_footprints = None
        self._stride(dt, self.strides_per_second)

    def _follow_route(self, dt):
        step = self.route.advance((self.child.x, self.child.z), dt)
        wanted_amount = 1.0 if step.moving else 0.0
        largest_change = self.route_ramp_speed * dt
        self.running_amount += max(-largest_change, min(largest_change, wanted_amount - self.running_amount))
        self.child.x, self.child.z = step.position
        self.route_heading = step.heading
        self.printing = step.printing
        self.route_footprints = step.footprints
        self._stride(dt, step.strides_per_second)

    def _ground_at(self, x, z):
        return self.child.y if self.ground_height is None else self.ground_height(x, z)

    def _stride(self, dt, strides_per_second):
        previous_phase = self.stride_phase
        self.stride_phase += math.tau * strides_per_second * self.running_amount * dt
        if self._current_footprints() is None or not self.printing:
            return
        for side, stride_offset in (("left", 0.0), ("right", math.pi)):
            step_before = math.floor((previous_phase + stride_offset - math.pi * 0.5) / math.tau)
            step_after = math.floor((self.stride_phase + stride_offset - math.pi * 0.5) / math.tau)
            if step_after != step_before:
                self._plant_foot(side)

    def _plant_foot(self, side):
        heading = math.radians(self.child.facing)
        hip_offset = SIDE_SIGNS[side] * self.child.hip_x * self.child.size
        x = self.child.x + hip_offset * math.cos(heading)
        z = self.child.z - hip_offset * math.sin(heading)
        self._current_footprints().add(x, self._ground_at(x, z), z, self.child.facing)

    def _current_footprints(self):
        return self.footprints if self.route_footprints is None else self.route_footprints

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
        if not self.fighting:
            for side, stride_offset in (("left", 0.0), ("right", math.pi)):
                swing = -math.sin(self.stride_phase + stride_offset)
                raise_forward, spread, elbow_bend = pose.arm(side)
                running.set_arm(side, raise_forward + (self.running_arm_swing * swing - raise_forward) * amount,
                                spread, elbow_bend + (self.running_elbow_bend - elbow_bend) * amount)
        running.waist_bend *= 1.0 - amount
        running.head_pitch *= 1.0 - amount
        running.twist += self.aim_twist * amount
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

    def _advance_throw_cycle(self, dt):
        released = None
        self.phase_time += dt
        if self.phase_time >= self.phase_length and self._is_waiting_to_aim():
            self.phase_time = self.phase_length
        elif self.phase_time >= self.phase_length:
            if self._phase_name() == "throw" and self.held_ball is not None:
                released = self._release()
            self._enter_next_phase()
        if self._phase_name() == "pack" and self.held_ball is not None:
            self.held_ball.growth = self._phase_progress()
        _, phase_pose, _ = self.phase_plan[self.phase_index]
        self.base_pose = self.phase_start_pose.blend(phase_pose, self._phase_progress())
        return released

    def update(self, dt, running_amount=0.0, angular_speed=0.0):
        released = None
        if self.route is not None:
            self._follow_route(dt)
        else:
            largest_change = self.route_ramp_speed * dt
            self.running_amount += max(-largest_change, min(largest_change, running_amount - self.running_amount))
            self._run_around(angular_speed, dt)
        self.child.y = self._ground_at(self.child.x, self.child.z) + self.lift
        self.flinch_time = max(0.0, self.flinch_time - dt)
        if self.fighting:
            released = self._advance_throw_cycle(dt)
        else:
            self.base_pose = self.base_pose.blend(self.settled_pose, min(1.0, self.settle_speed * dt))
        self._turn(dt)
        self._twist_towards_target(dt)
        self.child.pose = self._with_running(self.base_pose.blend(self.hit_pose, self._flinch_amount()))
        self.child.update(dt)
        return released

    def draw_held_ball(self):
        if self.held_ball is not None:
            self.held_ball.draw_at(self.child.mitten_position(self.throwing_side))
