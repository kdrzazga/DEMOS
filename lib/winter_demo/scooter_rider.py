import math

from lib.people.child import Child
from lib.people.child_pose import SIDE_SIGNS, ChildPose
from lib.people.joint_transform import chain, rotation_x, rotation_z, translation


class StraddlingChild(Child):
    def __init__(self, *arguments, **look):
        self.leg_spread = 0.0
        self.settled_bones = None
        super().__init__(*arguments, **look)

    def settle(self):
        self.settled_bones = None
        self.settled_bones = self.skeleton()

    def skeleton(self):
        if self.settled_bones is not None:
            return self.settled_bones
        bones = super().skeleton()
        pelvis = translation(0.0, self._pelvis_height(), 0.0)
        for side, sign in SIDE_SIGNS.items():
            hip_swing, knee_bend = self.pose.leg(side)
            thigh = chain(pelvis, translation(sign * self.hip_x, 0.0, 0.0), rotation_z(sign * self.leg_spread),
                          rotation_x(-hip_swing))
            bones[side + "_thigh"] = thigh
            bones[side + "_shin"] = chain(thigh, translation(0.0, -self.thigh_length, 0.0), rotation_x(knee_bend))
        return bones


class ScooterRider:
    def __init__(self, look, scooter):
        self.child = StraddlingChild(0.0, 0.0, 0.0, **look)
        self.scooter = scooter
        self.sitting_lift = 0.055
        self.standing_lift = 0.15
        self.standing_shift = 0.10
        self.leg_spread = 27.0
        self.seated_leans = (18.0, 22.0, 26.0, 30.0)
        self.standing_leans = (30.0, 36.0, 42.0, 48.0, 54.0)
        self.foot_z = 0.02
        self.search_steps = (24.0, 12.0, 6.0, 3.0, 1.5, 0.8)
        self.child.leg_spread = self.leg_spread
        self.seated = self._best_settled(self.sitting_lift, 0.0, self.seated_leans)
        self.standing = self._best_settled(self.standing_lift, self.standing_shift, self.standing_leans)
        self.ride(0.0)

    def _hips(self, lift, shift):
        return self.scooter.seat_height + lift, self.scooter.seat_z + shift

    def _place(self, pose, hips):
        self.child.pose = pose
        self.child.y = hips[0] - self.child._pelvis_height() * self.child.size
        self.child.z = hips[1]

    def _leg_angles(self, hips):
        size, spread = self.child.size, math.cos(math.radians(self.leg_spread))
        drop = (hips[0] - self.scooter.board_height) / spread - self.child.ankle_height * size
        reach = self.foot_z - hips[1]
        thigh, shin = self.child.thigh_length * size, self.child.shin_length * size
        distance = min(math.hypot(drop, reach), (thigh + shin) * 0.995)
        bend = math.acos((thigh ** 2 + shin ** 2 - distance ** 2) / (2.0 * thigh * shin))
        forward = math.acos((thigh ** 2 + distance ** 2 - shin ** 2) / (2.0 * thigh * distance))
        return math.degrees(math.atan2(reach, drop) + forward), 180.0 - math.degrees(bend)

    def _grip_gap(self, side):
        grip = (SIDE_SIGNS[side] * self.scooter.grip_x, self.scooter.grip_height, self.scooter.grip_z)
        return math.dist(self.child.mitten_position(side), grip)

    def _reach_for_grip(self, pose, side):
        best = [55.0, 12.0, 40.0]
        limits = ((-20.0, 130.0), (-45.0, 60.0), (3.0, 125.0))
        pose.set_arm(side, *best)
        gap = self._grip_gap(side)
        for step in self.search_steps:
            improved = True
            while improved:
                improved = False
                for joint in range(3):
                    for change in (-step, step):
                        tried = list(best)
                        tried[joint] = max(limits[joint][0], min(limits[joint][1], tried[joint] + change))
                        pose.set_arm(side, *tried)
                        tried_gap = self._grip_gap(side)
                        if tried_gap < gap - 1e-5:
                            best, gap, improved = tried, tried_gap, True
        pose.set_arm(side, *best)
        pose.set_hand(side, wrist_bend=0.0, wrist_turn=0.0)
        return gap

    def _best_settled(self, lift, shift, leans):
        gap, pose, hips = min((self._settle(lift, shift, lean) for lean in leans), key=lambda settled: settled[0])
        return pose, hips

    def _settle(self, lift, shift, lean):
        hips = self._hips(lift, shift)
        pose = ChildPose()
        pose.waist_bend = lean
        pose.head_pitch = -lean * 0.8
        hip_swing, knee_bend = self._leg_angles(hips)
        for side in SIDE_SIGNS:
            pose.set_leg(side, hip_swing, knee_bend)
        self._place(pose, hips)
        gap = max(self._reach_for_grip(pose, side) for side in SIDE_SIGNS)
        return gap, pose, hips

    def ride(self, standing, head_turn=0.0, head_nod=0.0):
        pose = self.seated[0].blend(self.standing[0], standing)
        pose.head_turn = head_turn
        pose.head_pitch += head_nod
        hips = tuple(low + (high - low) * standing for low, high in zip(self.seated[1], self.standing[1]))
        self._place(pose, hips)
        self.child.settle()

    def draw(self):
        self.child.draw()
