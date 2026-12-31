import math

from lib.winter_demo.vector_math import lerp


class CameraTarget:
    def __init__(self):
        self.x = 0.0
        self.y = 0.0
        self.z = 0.0

    def move_to(self, position):
        self.x, self.y, self.z = position

    def chest_position(self):
        return self.x, self.y, self.z


class LensSnowball:
    def __init__(self, fight, lens_snow):
        self.fight = fight
        self.thrower = fight.throwers[0]
        self.lens_snow = lens_snow
        self.aiming_since = 11.0
        self.aiming_until = 15.0
        self.throw_speed = 7.5
        self.lens_distance = 0.16
        self.camera_target = CameraTarget()
        self.aiming = False
        self.usual_opponents = ()
        self.ball = None
        self.time_left = 0.0
        self.done = False

    def _aim_at_camera(self):
        if not self.aiming:
            self.aiming = True
            self.usual_opponents = self.thrower.opponents
            self.thrower.opponents = (self.camera_target,)
        self.thrower.target = self.camera_target

    def _stop_aiming(self):
        self.aiming = False
        self.thrower.opponents = self.usual_opponents

    def _take_thrown_ball(self):
        for ball in self.fight.flying_balls:
            if ball.thrower is self.thrower.child:
                self.fight.flying_balls.remove(ball)
                return ball
        return None

    def _fly(self, lens, dt):
        ball = self.ball
        self.time_left -= dt
        if self.time_left <= 0.0:
            self.ball = None
            self.done = True
            self.lens_snow.hit()
            return
        across_x, rise, across_z = (end - start for start, end in zip(ball.position, lens))
        ball.velocity = (across_x / self.time_left, rise / self.time_left + 0.5 * ball.gravity * self.time_left,
                         across_z / self.time_left)
        ball.update(dt)

    def update(self, elapsed, eye, target, dt):
        self.lens_snow.update(dt)
        if self.done:
            return
        lens = lerp(eye, target, self.lens_distance / math.dist(eye, target))
        if self.ball is not None:
            self._fly(lens, dt)
            return
        self.camera_target.move_to(lens)
        if self.aiming:
            self.thrower.target = self.camera_target
            self.ball = self._take_thrown_ball()
            if self.ball is not None:
                self._stop_aiming()
                self.time_left = math.dist(self.ball.position, lens) / self.throw_speed
            elif elapsed > self.aiming_until:
                self._stop_aiming()
                self.done = True
        elif self.aiming_since <= elapsed < self.aiming_until and self.thrower.held_ball is not None:
            self._aim_at_camera()

    def draw(self):
        if self.ball is not None:
            self.ball.draw()
