SIDE_SIGNS = {"left": 1.0, "right": -1.0}


class ChildPose:
    def __init__(self):
        self.waist_bend = 0.0
        self.twist = 0.0
        self.head_pitch = 0.0
        self.head_turn = 0.0
        for side in SIDE_SIGNS:
            self.set_arm(side, raise_forward=5.0, spread=12.0, elbow_bend=15.0)
            self.set_hand(side, wrist_bend=0.0, wrist_turn=0.0)
            self.set_leg(side, hip_swing=0.0, knee_bend=0.0)

    def set_arm(self, side, raise_forward, spread, elbow_bend):
        setattr(self, side + "_shoulder_raise", raise_forward)
        setattr(self, side + "_shoulder_spread", spread)
        setattr(self, side + "_elbow_bend", elbow_bend)
        return self

    def set_hand(self, side, wrist_bend, wrist_turn):
        setattr(self, side + "_wrist_bend", wrist_bend)
        setattr(self, side + "_wrist_turn", wrist_turn)
        return self

    def set_leg(self, side, hip_swing, knee_bend):
        setattr(self, side + "_hip_swing", hip_swing)
        setattr(self, side + "_knee_bend", knee_bend)
        return self

    def arm(self, side):
        return (getattr(self, side + "_shoulder_raise"),
                getattr(self, side + "_shoulder_spread"),
                getattr(self, side + "_elbow_bend"))

    def hand(self, side):
        return getattr(self, side + "_wrist_bend"), getattr(self, side + "_wrist_turn")

    def leg(self, side):
        return getattr(self, side + "_hip_swing"), getattr(self, side + "_knee_bend")

    def blend(self, other, progress):
        blended = ChildPose()
        for name, value in vars(self).items():
            setattr(blended, name, value + (getattr(other, name) - value) * progress)
        return blended


def other_side(side):
    return "right" if side == "left" else "left"


def standing_pose():
    return ChildPose()


def scooping_snow_pose():
    pose = ChildPose()
    pose.waist_bend = 80.0
    pose.head_pitch = -50.0
    for side in SIDE_SIGNS:
        pose.set_arm(side, raise_forward=82.0, spread=8.0, elbow_bend=10.0)
        pose.set_leg(side, hip_swing=35.0, knee_bend=75.0)
    return pose


def wind_up_pose(throwing_side="right"):
    pose = ChildPose()
    pose.twist = SIDE_SIGNS[throwing_side] * 25.0
    pose.waist_bend = -8.0
    pose.head_turn = -pose.twist
    pose.set_arm(throwing_side, raise_forward=160.0, spread=25.0, elbow_bend=90.0)
    pose.set_arm(other_side(throwing_side), raise_forward=60.0, spread=20.0, elbow_bend=30.0)
    pose.set_leg(other_side(throwing_side), hip_swing=20.0, knee_bend=10.0)
    pose.set_leg(throwing_side, hip_swing=-20.0, knee_bend=15.0)
    return pose


def release_pose(throwing_side="right"):
    pose = ChildPose()
    pose.twist = -SIDE_SIGNS[throwing_side] * 20.0
    pose.waist_bend = 20.0
    pose.head_pitch = -15.0
    pose.head_turn = -pose.twist
    pose.set_arm(throwing_side, raise_forward=100.0, spread=10.0, elbow_bend=10.0)
    pose.set_arm(other_side(throwing_side), raise_forward=20.0, spread=25.0, elbow_bend=40.0)
    pose.set_leg(other_side(throwing_side), hip_swing=25.0, knee_bend=20.0)
    pose.set_leg(throwing_side, hip_swing=-25.0, knee_bend=10.0)
    return pose


def hit_pose():
    pose = ChildPose()
    pose.waist_bend = -14.0
    pose.head_pitch = 12.0
    for side in SIDE_SIGNS:
        pose.set_arm(side, raise_forward=45.0, spread=35.0, elbow_bend=75.0)
    return pose
