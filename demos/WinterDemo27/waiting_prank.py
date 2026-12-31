import random


class WaitingPrank:
    def __init__(self, fight, caption_stomp, seed=0):
        self.caption_stomp = caption_stomp
        self.prankster = fight.throwers[0]
        self.victim = fight.throwers[2]
        self.random_generator = random.Random(seed)
        self.strokes_before_end = 2
        self.aim_spread = 0.05
        self.state = "waiting"
        self.usual_habits = None

    def _caption_almost_done(self):
        if self.caption_stomp.state == "waiting":
            return True
        if self.caption_stomp.state != "stomping" or not self.prankster.route.finished():
            return False
        route = self.victim.route
        if route.finished():
            return True
        strokes_left = len(route.legs[-1].points) - route.point_index
        return route.leg_index == len(route.legs) - 1 and strokes_left <= self.strokes_before_end

    def _start(self):
        kid = self.prankster
        self.usual_habits = (kid.opponents, kid.aim_spread, kid.random_generator)
        kid.opponents = (self.victim.child,)
        kid.aim_spread = self.aim_spread
        kid.random_generator = self.random_generator
        kid.resume_fighting()
        kid.phase_length = 0.0
        self.state = "throwing"

    def _finish(self):
        kid = self.prankster
        kid.opponents, kid.aim_spread, kid.random_generator = self.usual_habits
        kid.stop_fighting()
        self.state = "done"

    def _has_thrown(self):
        return self.prankster.phase_plan[self.prankster.phase_index][0] == "recover"

    def update(self):
        if self.state == "waiting" and self._caption_almost_done():
            self._start()
        elif self.state == "throwing" and (self._has_thrown() or self.caption_stomp.leave_time is not None):
            self._finish()
