import math

from lib.people.child_pose import SIDE_SIGNS, ChildPose, other_side
from lib.people.route import Route, RouteLeg


def admiring_pose():
    pose = ChildPose()
    pose.waist_bend = 22.0
    pose.head_pitch = 25.0
    for side in SIDE_SIGNS:
        pose.set_arm(side, raise_forward=35.0, spread=12.0, elbow_bend=45.0)
    return pose


def cheering_pose(knee_bend):
    pose = ChildPose()
    pose.head_pitch = -10.0
    for side in SIDE_SIGNS:
        pose.set_arm(side, raise_forward=165.0, spread=25.0, elbow_bend=15.0)
        pose.set_leg(side, hip_swing=knee_bend * 0.5, knee_bend=knee_bend)
    return pose


def unpacking_pose(tugs_done, child_size):
    pose = ChildPose()
    pose.twist = 10.0 * math.sin(math.tau * tugs_done)
    pose.waist_bend = 58.0 + 75.0 * max(0.0, child_size - 0.9) + 4.0 * math.cos(math.tau * tugs_done * 2.0)
    pose.head_pitch = -12.0
    pose.head_turn = -pose.twist
    for side, sign in SIDE_SIGNS.items():
        hand_phase = math.tau * tugs_done + (0.0 if sign > 0.0 else math.pi)
        pulled = 0.5 - 0.5 * math.cos(hand_phase)
        plucking = math.sin(hand_phase * 3.0)
        pose.set_arm(side, raise_forward=94.0 - 30.0 * pulled, spread=2.0 + 28.0 * pulled,
                     elbow_bend=6.0 + 98.0 * pulled)
        pose.set_hand(side, wrist_bend=-35.0 + 60.0 * pulled + 12.0 * plucking, wrist_turn=30.0 * math.sin(hand_phase))
        pose.set_leg(side, hip_swing=12.0, knee_bend=24.0)
    return pose


def ribbon_pulling_pose(pulled, hand_side):
    grabbing = unpacking_pose(0.0, 0.9)
    grabbing.twist = 0.0
    grabbing.head_turn = 0.0
    grabbing.set_arm(hand_side, raise_forward=94.0, spread=2.0, elbow_bend=6.0)
    leaning_back = ChildPose()
    leaning_back.waist_bend = -8.0
    leaning_back.head_pitch = 12.0
    leaning_back.set_arm(hand_side, raise_forward=100.0, spread=-30.0, elbow_bend=45.0)
    leaning_back.set_arm(other_side(hand_side), raise_forward=30.0, spread=25.0, elbow_bend=50.0)
    for side in SIDE_SIGNS:
        leaning_back.set_leg(side, hip_swing=8.0, knee_bend=16.0)
    return grabbing.blend(leaning_back, pulled)


def reaching_inside_pose(child_size):
    pose = unpacking_pose(0.0, child_size)
    pose.twist = 0.0
    pose.head_turn = 0.0
    for side in SIDE_SIGNS:
        pose.set_arm(side, raise_forward=94.0, spread=8.0, elbow_bend=6.0)
    return pose


def hold_cane_up(pose, hand_side):
    pose.set_arm(hand_side, raise_forward=125.0, spread=20.0, elbow_bend=35.0)


def lifting_pose(knee_bend):
    pose = ChildPose()
    pose.waist_bend = -4.0
    pose.head_pitch = -8.0
    for side in SIDE_SIGNS:
        pose.set_arm(side, raise_forward=160.0, spread=30.0, elbow_bend=8.0)
        pose.set_leg(side, hip_swing=knee_bend * 0.5, knee_bend=knee_bend)
    return pose


class PresentGathering:
    def __init__(self, fight, present_spot):
        self.fight = fight
        self.present_spot = present_spot
        self.ring_radius = 0.75
        self.run_speed = 2.5
        self.strides_per_second = 2.6
        self.first_jump_delay = 0.3
        self.jump_stagger = 0.12
        self.jump_count = 3
        self.cheer_jump_count = 7
        self.jump_height = 0.35
        self.air_time = 0.45
        self.ground_time = 0.2
        self.landing_knee_bend = 45.0
        self.jumping_settle_speed = 14.0
        self.unpacking_settle_speed = 14.0
        self.tugs_per_second = 1.1
        self.tug_offset = 0.37
        self.ribbon_thrower = None
        self.ribbon_hand = "right"
        self.ribbon_pulled = None
        self.pulling_settle_speed = 12.0
        self.lollipop_thrower = None
        self.cane_thrower = None
        self.cane_hand = "left"
        self.reach_inside_time = 0.3
        self.lifting_time = 1.1
        self.lifting_settle_speed = 5.0
        self.lifted_jump_count = 5
        self.started = False
        self.cheering_since = None
        self.time = 0.0
        self.arrival_times = {}
        self.calm_settle_speeds = {}

    def _spot_for(self, child):
        center_x, center_z = self.present_spot
        away_x, away_z = child.x - center_x, child.z - center_z
        distance = math.hypot(away_x, away_z)
        if distance < 1e-6:
            away_x, away_z, distance = 1.0, 0.0, 1.0
        return (center_x + away_x / distance * self.ring_radius,
                center_z + away_z / distance * self.ring_radius)

    def start(self):
        self.started = True
        for thrower in self.fight.throwers:
            self.calm_settle_speeds[thrower] = thrower.settle_speed
            thrower.stop_fighting()
            thrower.settled_pose = admiring_pose()
            leg = RouteLeg([self._spot_for(thrower.child)], self.run_speed, self.strides_per_second, True)
            thrower.follow(Route([leg]))

    def assign_roles(self, camera_angle):
        def from_camera(thrower):
            angle = self.kid_angles()[self.fight.throwers.index(thrower)]
            return (angle - camera_angle + 180.0) % 360.0 - 180.0
        self.lollipop_thrower = max(self.fight.throwers, key=lambda thrower: abs(from_camera(thrower)))
        self.ribbon_thrower = min((thrower for thrower in self.fight.throwers if thrower is not self.lollipop_thrower),
                                  key=from_camera)
        self.cane_thrower = next(thrower for thrower in self.fight.throwers
                                 if thrower not in (self.lollipop_thrower, self.ribbon_thrower))

    def pull_ribbon(self, pulled):
        self.ribbon_pulled = pulled

    def sweets_held_for(self):
        return -1.0 if self.cheering_since is None else self.time - self.cheering_since - self.reach_inside_time

    def _lift_lollipop(self, thrower):
        lifted_for = self.sweets_held_for()
        phase, thrower.lift = self._jump_state(lifted_for - self.lifting_time, self.lifted_jump_count)
        if lifted_for < 0.0:
            thrower.settled_pose = reaching_inside_pose(thrower.child.size)
            thrower.settle_speed = self.unpacking_settle_speed
            return
        thrower.settled_pose = lifting_pose(self.landing_knee_bend if phase == "crouch" else 0.0)
        thrower.settle_speed = self.lifting_settle_speed if phase is None else self.jumping_settle_speed

    def cheer(self):
        self.cheering_since = self.time

    def kid_angles(self):
        center_x, center_z = self.present_spot
        return [math.degrees(math.atan2(thrower.child.x - center_x, thrower.child.z - center_z))
                for thrower in self.fight.throwers]

    def _jumps_duration(self, jump_count):
        return jump_count * (self.ground_time + self.air_time) + self.ground_time

    def _jump_state(self, jumping_for, jump_count):
        cycle = self.ground_time + self.air_time
        if jumping_for < 0.0 or jumping_for >= self._jumps_duration(jump_count):
            return None, 0.0
        within = jumping_for % cycle
        if within < self.ground_time:
            return "crouch", 0.0
        airborne = (within - self.ground_time) / self.air_time
        return "air", self.jump_height * 4.0 * airborne * (1.0 - airborne)

    def _settle_by_present(self, index, thrower, unpacking_for):
        calm_speed = self.calm_settle_speeds[thrower]
        if self.cheering_since is not None or unpacking_for < 0.0:
            thrower.settled_pose = admiring_pose()
            thrower.settle_speed = calm_speed
            return
        thrower.settled_pose = unpacking_pose(unpacking_for * self.tugs_per_second + index * self.tug_offset,
                                              thrower.child.size)
        thrower.settle_speed = calm_speed + (self.unpacking_settle_speed - calm_speed) * min(1.0, unpacking_for)

    def update(self, dt):
        if not self.started:
            return
        self.time += dt
        for index, thrower in enumerate(self.fight.throwers):
            if not thrower.route.finished():
                continue
            arrived = self.arrival_times.setdefault(thrower, self.time)
            if self.cheering_since is not None and thrower is self.lollipop_thrower:
                self._lift_lollipop(thrower)
                continue
            if self.cheering_since is None and thrower is self.ribbon_thrower and self.ribbon_pulled is not None:
                thrower.lift = 0.0
                thrower.settled_pose = ribbon_pulling_pose(self.ribbon_pulled, self.ribbon_hand)
                thrower.settle_speed = self.pulling_settle_speed
                continue
            if self.cheering_since is not None and thrower is self.cane_thrower and self.sweets_held_for() < 0.0:
                thrower.lift = 0.0
                thrower.settled_pose = reaching_inside_pose(thrower.child.size)
                thrower.settle_speed = self.unpacking_settle_speed
                continue
            jumping_for = self.time - arrived - self.first_jump_delay - index * self.jump_stagger
            jump_count = self.jump_count
            if self.cheering_since is not None:
                jumping_for = self.time - self.cheering_since - index * self.jump_stagger
                if thrower is self.cane_thrower:
                    jumping_for -= self.reach_inside_time
                jump_count = self.cheer_jump_count
            phase, lift = self._jump_state(jumping_for, jump_count)
            thrower.lift = lift
            if phase is None:
                self._settle_by_present(index, thrower, jumping_for - self._jumps_duration(jump_count))
                if self.cheering_since is not None and thrower is self.cane_thrower:
                    hold_cane_up(thrower.settled_pose, self.cane_hand)
                continue
            thrower.settle_speed = self.jumping_settle_speed
            knee_bend = self.landing_knee_bend if phase == "crouch" else 0.0
            thrower.settled_pose = cheering_pose(knee_bend)
            if self.cheering_since is not None and thrower is self.cane_thrower:
                hold_cane_up(thrower.settled_pose, self.cane_hand)
            if self.cheering_since is not None and thrower is self.ribbon_thrower:
                thrower.settled_pose.set_arm(self.ribbon_hand, raise_forward=150.0, spread=-40.0, elbow_bend=10.0)
