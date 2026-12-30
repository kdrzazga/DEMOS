import math


class SleighLeg:
    def __init__(self, pause_before, start, end, speed):
        self.pause_before = pause_before
        self.start = start
        self.end = end
        self.duration = math.dist(start, end) / speed
        self.facing = math.degrees(math.atan2(end[0] - start[0], end[2] - start[2]))

    def position(self, progress):
        return tuple(start + (end - start) * progress for start, end in zip(self.start, self.end))


class SkySleighGlide:
    def __init__(self, ride, flight_points, speed):
        self.ride = ride
        self.legs = [SleighLeg(pause_before, start, end, speed) for pause_before, start, end in flight_points]
        self.visible = False
        self.leg_index = None
        self.progress = 0.0

    def duration(self):
        return sum(leg.pause_before + leg.duration for leg in self.legs)

    def leg_start(self, leg_index):
        return sum(leg.pause_before + leg.duration for leg in self.legs[:leg_index]) + self.legs[leg_index].pause_before

    def leg_end(self, leg_index):
        return self.leg_start(leg_index) + self.legs[leg_index].duration

    def hold_leg_until(self, leg_index, earliest_start):
        self.legs[leg_index].pause_before += max(0.0, earliest_start - self.leg_start(leg_index))

    def _current_leg(self, since_start):
        leg_start = 0.0
        for leg in self.legs:
            leg_start += leg.pause_before
            if leg_start <= since_start <= leg_start + leg.duration:
                return leg, (since_start - leg_start) / leg.duration
            leg_start += leg.duration
        return None, 0.0

    def update(self, since_start, dt):
        leg, progress = self._current_leg(since_start)
        self.visible = leg is not None
        self.leg_index = self.legs.index(leg) if self.visible else None
        self.progress = progress
        if not self.visible:
            return
        self.ride.update(dt)
        self.ride.x, self.ride.y, self.ride.z = leg.position(progress)
        self.ride.facing = leg.facing

    def draw(self):
        if self.visible:
            self.ride.draw()
