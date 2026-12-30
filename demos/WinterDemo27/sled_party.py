import math

from OpenGL.GL import *

from lib.people.child_pose import SIDE_SIGNS, ChildPose
from lib.winter_demo.vector_math import clamp01, ease
from lib.winter_demo.wooden_sled import WoodenSled


class SledParty:
    def __init__(self, hill, children, first_ride):
        self.hill = hill
        self.children = children
        self.first_ride = first_ride
        self.sled = WoodenSled()
        self.size = 1.3
        self.ride_length = 17.0
        self.turn_radius = 1.3
        self.ride_time = 6.0
        self.leave_sled_time = 1.0
        self.climb_time = 10.5
        self.board_time = 1.0
        self.seat_offsets = (0.56, 0.0, -0.56)
        self.sitting_lift = 0.05
        self.rope_length = 1.6
        self.walking_gap = 1.0
        self.strides_per_second = 2.0
        self.rope_color = (0.40, 0.30, 0.18)
        self.widest_view_angle = 55.0
        self.loop_length = 2.0 * self.ride_length + math.tau * self.turn_radius
        self.sled_frame = None
        self.child_frames = []
        self.rope_held = False
        self.update(0.0)

    def cycle_time(self):
        return self.ride_time + self.leave_sled_time + self.climb_time + self.board_time

    def _spot_on_loop(self, distance):
        distance %= self.loop_length
        half_turn = math.pi * self.turn_radius
        if distance < self.ride_length:
            return distance, 0.0, 0.0
        distance -= self.ride_length
        if distance < half_turn:
            angle = distance / self.turn_radius
            return (self.ride_length + math.sin(angle) * self.turn_radius,
                    self.turn_radius * (1.0 - math.cos(angle)), math.degrees(angle))
        distance -= half_turn
        if distance < self.ride_length:
            return self.ride_length - distance, 2.0 * self.turn_radius, 180.0
        angle = (distance - self.ride_length) / self.turn_radius
        return (-math.sin(angle) * self.turn_radius, self.turn_radius * (1.0 + math.cos(angle)),
                180.0 + math.degrees(angle))

    def _frame_at(self, distance):
        along, across, turn = self._spot_on_loop(distance)
        x, z = self.hill.world_spot(along, across)
        reach = 0.7 * self.size
        ahead_along = math.cos(math.radians(turn)) * reach
        ahead_across = math.sin(math.radians(turn)) * reach
        front = self.hill.surface_height(along + ahead_along, across + ahead_across)
        back = self.hill.surface_height(along - ahead_along, across - ahead_across)
        pitch = math.degrees(math.atan2(back - front, 2.0 * reach))
        return x, (front + back) / 2.0, z, self.hill.heading + turn, pitch

    def _ride_distance(self, progress):
        return self.ride_length * ease(progress ** 1.25)

    def _seated_pose(self, index, moment, excitement):
        pose = ChildPose()
        pose.waist_bend = -10.0 * excitement
        pose.head_pitch = 6.0
        for side, sign in SIDE_SIGNS.items():
            pose.set_leg(side, hip_swing=95.0, knee_bend=55.0)
            pose.set_arm(side, raise_forward=62.0, spread=8.0, elbow_bend=25.0)
        cheering = ChildPose()
        for name, value in vars(pose).items():
            setattr(cheering, name, value)
        for side, sign in SIDE_SIGNS.items():
            cheering.set_arm(side, raise_forward=165.0 + 10.0 * math.sin(moment * 9.0 + sign + index), spread=18.0, elbow_bend=8.0)
        return pose.blend(cheering, excitement if index > 0 else 0.0)

    def _walking_pose(self, index, moment, pulling):
        pose = ChildPose()
        pose.waist_bend = 16.0
        pose.head_pitch = -12.0
        phase = math.tau * self.strides_per_second * moment + index * 1.7
        for side, sign in SIDE_SIGNS.items():
            swing = math.sin(phase) * sign
            pose.set_leg(side, hip_swing=30.0 * swing + 8.0, knee_bend=18.0 + 35.0 * max(0.0, -swing))
            pose.set_arm(side, raise_forward=-30.0 * swing, spread=12.0, elbow_bend=35.0)
        if pulling:
            pose.set_arm("right", raise_forward=-35.0, spread=10.0, elbow_bend=5.0)
        return pose

    def _seat_frame(self, index, pose):
        x, y, z, heading, pitch = self.sled_frame
        child = self.children[index]
        child.pose = pose
        lift = (self.sled.seat_height + self.sitting_lift) * self.size + (0.07 - child._pelvis_height()) * child.size
        offset = self.seat_offsets[index] * self.size
        tilt, turn = math.radians(pitch), math.radians(heading)
        forward = offset * math.cos(tilt) + lift * math.sin(tilt)
        return (x + math.sin(turn) * forward, y + lift * math.cos(tilt) - offset * math.sin(tilt),
                z + math.cos(turn) * forward, heading, pitch)

    def _walking_frame(self, index, sled_distance):
        order = len(self.children) - 1 - index
        ahead = (1.22 + self.rope_length + order * self.walking_gap) * self.size
        along, across, turn = self._spot_on_loop(sled_distance + ahead)
        x, z = self.hill.world_spot(along, across)
        return x, self.hill.surface_height(along, across), z, self.hill.heading + turn, 0.0

    def _place_child(self, index, seated, walking, walking_share):
        x, y, z, heading, pitch = (start + (end - start) * walking_share for start, end in zip(seated, walking))
        hop = 0.25 * self.size * math.sin(math.pi * walking_share)
        self.child_frames[index] = (x, y + hop, z, heading, pitch)

    def update(self, elapsed):
        moment = (elapsed - self.first_ride) % self.cycle_time()
        riding_for = clamp01(moment / self.ride_time)
        climbing_since = moment - self.ride_time - self.leave_sled_time
        climbed = clamp01(climbing_since / self.climb_time)
        leaving = ease((moment - self.ride_time) / self.leave_sled_time)
        boarding = ease((climbing_since - self.climb_time) / self.board_time)
        climb_length = self.loop_length - self.ride_length
        climb_share = climbed + 0.04 * math.sin(math.tau * climbed)
        distance = self._ride_distance(riding_for) + climb_length * climb_share
        self.sled_frame = self._frame_at(distance)
        excitement = ease((riding_for - 0.15) / 0.15) * (1.0 - ease((riding_for - 0.75) / 0.15))
        walking_share = leaving * (1.0 - boarding)
        self.rope_held = 0.0 < climbed < 1.0
        self.child_frames = [None] * len(self.children)
        for index, child in enumerate(self.children):
            seated_pose = self._seated_pose(index, moment, excitement)
            seated = self._seat_frame(index, seated_pose)
            walking = list(self._walking_frame(index, distance))
            walking[3] = seated[3] + (walking[3] - seated[3] + 180.0) % 360.0 - 180.0
            is_puller = index == len(self.children) - 1
            child.pose = seated_pose.blend(self._walking_pose(index, moment, is_puller), walking_share)
            self._place_child(index, seated, walking, walking_share)

    def in_view(self, eye, target):
        view_x, view_z = target[0] - eye[0], target[2] - eye[2]
        sled_x, sled_z = self.sled_frame[0] - eye[0], self.sled_frame[2] - eye[2]
        angle = math.atan2(view_x * sled_z - view_z * sled_x, view_x * sled_x + view_z * sled_z)
        return abs(math.degrees(angle)) < self.widest_view_angle

    def _enter_frame(self, frame):
        x, y, z, heading, pitch = frame
        glTranslatef(x, y, z)
        glRotatef(heading, 0.0, 1.0, 0.0)
        glRotatef(pitch, 1.0, 0.0, 0.0)

    def _rope_ends(self):
        x, y, z, heading, pitch = self.sled_frame
        reach = self.sled.rope_point[2] * self.size
        turn, tilt = math.radians(heading), math.radians(pitch)
        front = (x + math.sin(turn) * reach * math.cos(tilt),
                 y + self.sled.rope_point[1] * self.size - reach * math.sin(tilt),
                 z + math.cos(turn) * reach * math.cos(tilt))
        child_x, child_y, child_z, child_heading, _ = self.child_frames[-1]
        back = math.radians(child_heading)
        return front, (child_x - math.sin(back) * 0.3 * self.size, child_y + 0.5 * self.size,
                       child_z - math.cos(back) * 0.3 * self.size)

    def _draw_rope(self):
        glPushAttrib(GL_ENABLE_BIT | GL_CURRENT_BIT)
        glDisable(GL_LIGHTING)
        glColor3f(*self.rope_color)
        glBegin(GL_LINES)
        for point in self._rope_ends():
            glVertex3f(*point)
        glEnd()
        glPopAttrib()

    def draw(self):
        glPushMatrix()
        self._enter_frame(self.sled_frame)
        glScalef(self.size, self.size, self.size)
        self.sled.draw()
        glPopMatrix()
        for child, frame in zip(self.children, self.child_frames):
            glPushMatrix()
            self._enter_frame(frame)
            child.draw()
            glPopMatrix()
        if self.rope_held:
            self._draw_rope()
