import math
import random
from OpenGL.GLU import *

from lib.people.snowball import SnowSplash
from lib.people.snowball_thrower import SnowballThrower
from lib.easing import ease


class SnowballFight:
    def __init__(self, children_with_sides, ground_height, meadow_center, seed=0):
        self.ground_height = ground_height
        self.random_generator = random.Random(seed)
        self.quadric = gluNewQuadric()
        gluQuadricNormals(self.quadric, GLU_SMOOTH)
        self.hit_radius = 0.3
        self.longest_flight = 4.0
        self.other_targets = ()
        self.other_target_share = 0.4
        self.throwers = [SnowballThrower(child, side, random.Random(self.random_generator.random()), self.quadric)
                         for child, side in children_with_sides]
        for thrower in self.throwers:
            thrower.opponents = tuple(other.child for other in self.throwers if other is not thrower)
        self.thrower_of = {thrower.child: thrower for thrower in self.throwers}
        self.standing_duration = 3.0
        self.running_duration = 3.0
        self.running_ramp = 0.4
        self.running_speed = 3.0
        self.circling_together = True
        self.time = 0.0
        self.circling_time = None
        self.circling_duration = 0.0
        for thrower in self.throwers:
            thrower.join_meadow(meadow_center, ground_height)
        self._match_angular_speed()
        self.flying_balls = []
        self.splashes = []

    def _match_angular_speed(self):
        average_radius = sum(thrower.orbit_radius for thrower in self.throwers) / len(self.throwers)
        self.angular_speed = self.running_speed / max(average_radius, 0.5)

    def rejoin(self, thrower, meadow_center, other_targets):
        self.circling_together = False
        thrower.follow(None)
        thrower.join_meadow(meadow_center, self.ground_height)
        thrower.other_targets = tuple(other_targets)
        thrower.other_target_share = self.other_target_share
        self.other_targets = tuple(set(self.other_targets) | set(other_targets))
        self._match_angular_speed()
        thrower.resume_fighting()

    def _hit_other_target(self, ball):
        return any(target.struck_by(ball.position, ball.radius) for target in self.other_targets)

    def _hit_child(self, ball):
        for child in self.thrower_of:
            if child is ball.thrower:
                continue
            if math.dist(ball.position, child.chest_position()) < self.hit_radius * child.size * child.build:
                return child
        return None

    def _landed(self, ball):
        x, y, z = ball.position
        return y - ball.radius <= self.ground_height(x, z) or ball.flight_time > self.longest_flight

    def _update_balls(self, dt):
        still_flying = []
        for ball in self.flying_balls:
            ball.update(dt)
            hit_child = self._hit_child(ball)
            if hit_child is not None:
                self.thrower_of[hit_child].flinch()
            if hit_child is not None or self._hit_other_target(ball) or self._landed(ball):
                self.splashes.append(SnowSplash(ball.position, self.random_generator, self.quadric))
            else:
                still_flying.append(ball)
        self.flying_balls = still_flying

    def run_circles(self, count):
        self.circling_time = 0.0
        self.circling_duration = count * math.tau / self.angular_speed + self.running_ramp
        return self.circling_duration

    def _circles_running_amount(self):
        time_left = self.circling_duration - self.circling_time
        return ease(min(self.circling_time, time_left) / self.running_ramp)

    def _advance_clock(self, dt):
        if self.circling_time is None:
            self.time += dt
            return
        self.circling_time += dt
        if self.circling_time >= self.circling_duration:
            self.circling_time = None
            self.time = 0.0

    def _running_amount(self):
        if self.circling_time is not None:
            return self._circles_running_amount()
        within_cycle = self.time % (self.standing_duration + self.running_duration)
        running_for = within_cycle - self.standing_duration
        if running_for <= 0.0:
            return 0.0
        return ease(min(running_for, self.running_duration - running_for) / self.running_ramp)

    def _shared_running_amount(self):
        running_amount = self._running_amount()
        if not self.circling_together:
            everyone_is_back = all(thrower.route is None for thrower in self.throwers)
            self.circling_together = everyone_is_back and running_amount == 0.0
        return running_amount if self.circling_together else 0.0

    def update(self, dt):
        self._advance_clock(dt)
        running_amount = self._shared_running_amount()
        angular_speed = self.angular_speed if self.circling_together else 0.0
        for thrower in self.throwers:
            released = thrower.update(dt, running_amount, angular_speed)
            if released is not None:
                self.flying_balls.append(released)
        self._update_balls(dt)
        for splash in self.splashes:
            splash.update(dt)
        self.splashes = [splash for splash in self.splashes if not splash.finished()]

    def draw(self):
        for thrower in self.throwers:
            thrower.child.draw()
            thrower.draw_held_ball()
        for ball in self.flying_balls:
            ball.draw()
        for splash in self.splashes:
            splash.draw()
