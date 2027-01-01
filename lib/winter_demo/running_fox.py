import math

from lib.animals.fox import FoxPose, blended_pose, sniffing_pose, trotting_pose
from lib.winter_demo.vector_math import clamp01, ease


class CubDash:
    def __init__(self, start_time, lead, dash_time):
        self.start_time = start_time
        self.lead = lead
        self.dash_time = dash_time

    def travelled(self, route, elapsed, behind):
        beside_mother = route.travelled(elapsed) - behind
        dashing_for = elapsed - self.start_time
        starting_point = route.travelled(self.start_time) - behind
        if dashing_for < 0.0 or not 0.0 < starting_point < route.length:
            return beside_mother
        return max(beside_mother, starting_point + self.lead * ease(dashing_for / self.dash_time))


class RunningFox:
    def __init__(self, fox, paw_prints, stride_share=1.0, aside=0.0, behind=0.0, glance_delay=0.0, dash=None):
        self.fox = fox
        self.paw_prints = paw_prints
        self.stride_share = stride_share
        self.aside = aside
        self.behind = behind
        self.glance_delay = glance_delay
        self.dash = dash
        self.gait = trotting_pose
        self.watching_distance = 16.0
        self.widest_head_turn = 80.0
        self.widest_look_up = 10.0
        self.head_turn_speed = 150.0
        self.glance_period = 5.0
        self.full_trot_speed = 1.4
        self.slowing_speed = 7.0
        self.waiting_lead = 1.2
        self.wagging_swing = 14.0
        self.wags_per_second = 2.0
        self.outside = False
        self.side = 1.0
        self.rest()

    def rest(self):
        self.head_turn = 0.0
        self.steps_taken = -1
        self.effort = 1.0
        self.last_walked = None

    def set_out(self, route, eye):
        self.rest()
        middle = route.length / 2.0
        x, z = route.spot(middle)
        heading = math.radians(route.facing(middle))
        self.side = math.copysign(1.0, (eye[0] - x) * math.cos(heading) - (eye[2] - z) * math.sin(heading))

    def turn_towards(self, x, z):
        turn = math.degrees(math.atan2(x - self.fox.x, z - self.fox.z)) - self.fox.facing
        turn = (turn + 180.0) % 360.0 - 180.0
        return max(-self.widest_head_turn, min(self.widest_head_turn, turn))

    def _head_turn_to(self, route, eye, elapsed):
        if math.hypot(eye[0] - self.fox.x, eye[2] - self.fox.z) > self.watching_distance:
            return route.glance_width * math.sin(math.tau * (elapsed - self.glance_delay) / self.glance_period)
        return self.turn_towards(eye[0], eye[2])

    def _leave_prints(self, stride_phase):
        steps = math.floor((stride_phase - math.pi / 2.0) / math.pi)
        if steps > self.steps_taken:
            self.steps_taken = steps
            landing_side = "left" if steps % 2 == 0 else "right"
            for x, z in self.fox.landing_paws(landing_side):
                self.paw_prints.add(x, z, self.fox.facing)

    def _settle_effort(self, walked, dt):
        if self.last_walked is not None and dt > 0.0:
            wanted = clamp01((walked - self.last_walked) / dt / self.full_trot_speed)
            self.effort += (wanted - self.effort) * (1.0 - math.exp(-self.slowing_speed * dt))
            self.effort = 1.0 if self.effort > 0.99 else self.effort
        self.last_walked = walked

    def _standing_pose(self, elapsed):
        pose = FoxPose()
        pose.tail_lift = 6.0
        pose.tail_swing = self.wagging_swing * math.sin(math.tau * self.wags_per_second * elapsed)
        return pose

    def place(self, x, z, facing, ground_height):
        self.outside = True
        self.fox.x, self.fox.z, self.fox.facing = x, z, facing
        self.fox.y = ground_height(x, z)

    def move(self, walked, stride_length, stride_reach, head_turn, elapsed, dt, sniffing=0.0):
        self._settle_effort(walked, dt)
        largest_change = self.head_turn_speed * dt
        change = head_turn - self.head_turn
        self.head_turn += max(-largest_change, min(largest_change, change))
        stride_phase = math.tau * walked / (stride_length * self.stride_share)
        pose = self.gait(stride_phase, stride_reach)
        if self.effort < 1.0:
            pose = blended_pose(self._standing_pose(elapsed), pose, self.effort)
        if sniffing > 0.0:
            pose = blended_pose(pose, sniffing_pose(elapsed), sniffing)
        pose.head_turn = self.head_turn
        pose.head_nod -= self.widest_look_up * abs(self.head_turn) / self.widest_head_turn
        self.fox.pose = pose
        self.fox.stand_on_paws()
        self._leave_prints(stride_phase)

    def run(self, route, elapsed, eye, dt, ground_height, mother=None):
        travelled = route.travelled(elapsed) - self.behind
        if self.dash is not None:
            travelled = self.dash.travelled(route, elapsed, self.behind)
        x, z = route.spot(travelled)
        facing = route.facing(travelled)
        aside = self.side * self.aside
        self.place(x + math.cos(math.radians(facing)) * aside, z - math.sin(math.radians(facing)) * aside, facing,
                   ground_height)
        head_turn = self._head_turn_to(route, eye, elapsed)
        if mother is not None and travelled - route.travelled(elapsed) > self.waiting_lead:
            head_turn = self.turn_towards(mother.x, mother.z)
        self.move(travelled, route.stride_length, route.stride_reach, head_turn, elapsed, dt)

    def draw(self, view_cone):
        if self.outside and view_cone.touches((self.fox.x, self.fox.y + 0.4, self.fox.z), 1.2):
            self.fox.draw()
