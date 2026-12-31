import math

from lib.people.child_pose import SIDE_SIGNS, ChildPose, other_side
from lib.winter_demo.pulled_ribbon import PulledRibbon
from lib.winter_demo.scooter_ride import group_middle
from lib.winter_demo.vector_math import clamp01, ease


class EmptySeat:
    def ride(self, standing, head_turn=0.0, head_nod=0.0):
        pass

    def draw(self):
        pass


class RibbonOpener:
    def __init__(self, ride, course, hills, rides, penguins):
        self.ride = ride
        self.course = course
        self.hills = hills
        self.rides = rides
        self.penguins = penguins
        self.present = ride.present
        self.child = ride.rider.child
        self.dismount_time = 0.6
        self.dismount_side = 1.15
        self.dismount_hop = 0.25
        self.walking_speed = 2.6
        self.strides_per_second = 2.2
        self.stride_swing = 32.0
        self.standing_distance = 0.82
        self.penguin_room = 0.95
        self.scooter_room = 1.9
        self.turning_time = 0.3
        self.pulling_gap = 27.0
        self.pull_start = 0.35
        self.pull_time = 1.1
        self.jump_delay = 0.1
        self.jump_count = 7
        self.jump_height = 0.4
        self.air_time = 0.47
        self.ground_time = 0.2
        self.landing_knee_bend = 45.0
        self.resting_time = 3.0
        self.pose_speed = 13.0
        self.hand_side = "right"
        self.ribbon = None
        self.standing_for = None
        self.pulling_for = None
        self.walking_for = 0.0
        self.away_from_seat = 0.0
        self.resting = False

    def group_gap(self):
        distance = self.course.nearest_distance(*self.present.target) - group_middle(self.rides)
        half_lap = self.course.length / 2.0
        return (distance + half_lap) % self.course.length - half_lap

    def standing_by(self):
        return self.ribbon is not None

    def _spot_beside(self, side):
        sine, cosine = math.sin(self.ride.heading), math.cos(self.ride.heading)
        x = self.ride.x + side * cosine * self.dismount_side
        z = self.ride.z - side * sine * self.dismount_side
        return x, z

    def _standing_spots(self):
        center_x, center_z = self.present.target
        for degrees in range(0, 360, 10):
            angle = math.radians(degrees)
            spot = (center_x + math.sin(angle) * self.standing_distance,
                    center_z + math.cos(angle) * self.standing_distance)
            free_of_penguins = all(math.dist(spot, visitor.stop) > self.penguin_room
                                   for visitor in self.penguins.visitors)
            if free_of_penguins and math.dist(spot, (self.ride.x, self.ride.z)) > self.scooter_room:
                yield spot

    def _leave_seat(self):
        spots = list(self._standing_spots())
        self.beside, self.stand = min(((self._spot_beside(side), spot) for side in (1.0, -1.0) for spot in spots),
                                      key=lambda way: math.dist(*way))
        sine, cosine = math.sin(self.ride.heading), math.cos(self.ride.heading)
        self.seat = (self.ride.x + sine * self.child.z, self.ride.y + self.child.y, self.ride.z + cosine * self.child.z)
        self.child.facing = math.degrees(self.ride.heading)
        self.seat_facing = self.child.facing
        self.walking_facing = self._facing_towards(self.beside, self.stand)
        self.present_facing = self._facing_towards(self.stand, self.present.target)
        self.pose = self.child.pose
        self.leg_spread = self.child.leg_spread
        self.ride.rider = EmptySeat()
        self.ribbon = PulledRibbon(self.present, self.hills.surface_height)
        self.grabbing = self._grabbing_pose()

    def _facing_towards(self, start, end):
        return math.degrees(math.atan2(end[0] - start[0], end[1] - start[1]))

    def _turned(self, start, end, progress):
        return start + ((end - start + 180.0) % 360.0 - 180.0) * ease(progress)

    def _place(self, x, z, lift=0.0):
        self.child.x, self.child.z = x, z
        self.child.y = self.hills.surface_height(x, z) + lift

    def _bent_pose(self, waist_bend, raise_forward):
        pose = ChildPose()
        pose.waist_bend = waist_bend
        pose.head_pitch = -8.0
        for side in SIDE_SIGNS:
            pose.set_arm(side, raise_forward=raise_forward, spread=0.0, elbow_bend=12.0)
            pose.set_leg(side, hip_swing=10.0, knee_bend=20.0)
        return pose

    def _grabbing_pose(self):
        child, before = self.child, (self.child.x, self.child.y, self.child.z, self.child.facing, self.child.pose)
        child.settled_bones = None
        child.leg_spread = 0.0
        self._place(*self.stand)
        child.facing = self.present_facing
        knot = self.present.mouth()
        poses = [self._bent_pose(waist, arm) for waist in range(10, 66, 5) for arm in range(30, 151, 8)]

        def missed_by(pose):
            child.pose = pose
            return math.dist(child.mitten_position(self.hand_side), knot)
        chosen = min(poses, key=missed_by)
        child.x, child.y, child.z, child.facing, child.pose = before
        return chosen

    def _pulling_pose(self, pulled):
        leaning_back = ChildPose()
        leaning_back.waist_bend = -8.0
        leaning_back.head_pitch = 12.0
        leaning_back.set_arm(self.hand_side, raise_forward=100.0, spread=-30.0, elbow_bend=45.0)
        leaning_back.set_arm(other_side(self.hand_side), raise_forward=30.0, spread=25.0, elbow_bend=50.0)
        for side in SIDE_SIGNS:
            leaning_back.set_leg(side, hip_swing=8.0, knee_bend=16.0)
        return self.grabbing.blend(leaning_back, pulled)

    def _walking_pose(self):
        pose = ChildPose()
        for side, sign in SIDE_SIGNS.items():
            swing = sign * math.sin(math.tau * self.strides_per_second * self.walking_for)
            pose.set_leg(side, self.stride_swing * swing, 10.0 + 35.0 * max(0.0, -swing))
            pose.set_arm(side, raise_forward=10.0 - 30.0 * swing, spread=12.0, elbow_bend=45.0)
        return pose

    def _jumping_pose(self, knee_bend):
        pose = ChildPose()
        pose.head_pitch = -10.0
        for side in SIDE_SIGNS:
            pose.set_arm(side, raise_forward=160.0, spread=-28.0, elbow_bend=12.0)
            pose.set_leg(side, hip_swing=knee_bend * 0.5, knee_bend=knee_bend)
        return pose

    def _admiring_pose(self):
        pose = ChildPose()
        pose.waist_bend = 14.0
        pose.head_pitch = 18.0
        for side in SIDE_SIGNS:
            pose.set_arm(side, raise_forward=35.0, spread=14.0, elbow_bend=50.0)
        return pose

    def _dismount(self):
        progress = clamp01(self.away_from_seat / self.dismount_time)
        x, z = (start + (end - start) * ease(progress) for start, end in zip((self.seat[0], self.seat[2]), self.beside))
        ground = self.hills.surface_height(*self.beside)
        hop = self.dismount_hop * 4.0 * progress * (1.0 - progress)
        self.child.x, self.child.z = x, z
        self.child.y = self.seat[1] + (ground - self.seat[1]) * ease(progress) + hop
        self.child.leg_spread = self.leg_spread * (1.0 - ease(progress))
        self.child.facing = self._turned(self.seat_facing, self.walking_facing, progress)
        return ChildPose()

    def _walk(self, dt):
        self.walking_for += dt
        walked = clamp01(self.walking_for * self.walking_speed / math.dist(self.beside, self.stand))
        self._place(*(start + (end - start) * walked for start, end in zip(self.beside, self.stand)))
        if walked >= 1.0:
            self.standing_for = 0.0
        return self._walking_pose()

    def _jump(self, jumping_for):
        cycle = self.ground_time + self.air_time
        if jumping_for >= self.jump_count * cycle + self.ground_time:
            return self._admiring_pose()
        within = jumping_for % cycle
        if within < self.ground_time:
            return self._jumping_pose(self.landing_knee_bend)
        airborne = (within - self.ground_time) / self.air_time
        self._place(*self.stand, lift=self.jump_height * 4.0 * airborne * (1.0 - airborne))
        return self._jumping_pose(0.0)

    def _stand_by_present(self, dt):
        self.standing_for += dt
        self.child.facing = self._turned(self.walking_facing, self.present_facing, self.standing_for / self.turning_time)
        self._place(*self.stand)
        if self.pulling_for is None:
            if self.standing_for < self.turning_time or self.group_gap() > self.pulling_gap:
                return self._admiring_pose()
            self.pulling_for = 0.0
        self.pulling_for += dt
        jumping_for = self.pulling_for - self.ribbon.duration() - self.jump_delay
        if jumping_for < 0.0:
            return self._pulling_pose(ease((self.pulling_for - self.pull_start) / self.pull_time))
        jumps_time = self.jump_count * (self.ground_time + self.air_time)
        self.resting = jumping_for > jumps_time + self.resting_time
        return self._jump(jumping_for)

    def update(self, dt):
        if self.resting or not self.ride.parked:
            return
        if not self.standing_by():
            self._leave_seat()
        self.child.settled_bones = None
        self.away_from_seat += dt
        if self.away_from_seat < self.dismount_time:
            wanted = self._dismount()
        elif self.standing_for is None:
            self.child.leg_spread = 0.0
            self.child.facing = self.walking_facing
            wanted = self._walk(dt)
        else:
            wanted = self._stand_by_present(dt)
        self.pose = self.pose.blend(wanted, 1.0 - math.exp(-self.pose_speed * dt))
        self.child.pose = self.pose
        self.child.settle()
        if self.pulling_for is not None:
            self.ribbon.update(self.pulling_for, self.child.mitten_position(self.hand_side), dt)

    def draw(self):
        if self.standing_by():
            self.child.draw()
            self.ribbon.draw()
