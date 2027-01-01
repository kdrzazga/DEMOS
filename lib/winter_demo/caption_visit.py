import math

from lib.winter_demo.vector_math import clamp01, ease


class FoxVisitor:
    def __init__(self, running_fox, start, stop, end, arrival, departure, turn_side):
        self.running_fox = running_fox
        self.start = start
        self.stop = stop
        self.end = end
        self.arrival = arrival
        self.departure = departure
        self.turn_side = turn_side
        self.turning_time = 0.7
        self.turning_steps = 0.5
        self.hurry = 1.5
        self.stride_length = 1.1
        self.stride_reach = 1.35
        self.arriving_facing = self._facing(start, stop)
        leaving = self._facing(stop, end) - self.arriving_facing
        self.turn = leaving % 360.0 if turn_side > 0.0 else -(-leaving % 360.0)

    def _facing(self, start, end):
        return math.degrees(math.atan2(end[0] - start[0], end[1] - start[1]))

    def outside(self, playing_for):
        return self.arrival[0] <= playing_for <= self.departure[1]

    def _place(self, playing_for):
        came = 1.0 - (1.0 - clamp01((playing_for - self.arrival[0]) / (self.arrival[1] - self.arrival[0]))) ** self.hurry
        turned = ease((playing_for - self.departure[0]) / self.turning_time)
        leaving_from = self.departure[0] + self.turning_time * 0.6
        gone = clamp01((playing_for - leaving_from) / (self.departure[1] - leaving_from)) ** self.hurry
        spot = [start + (stop - start) * came + (end - stop) * gone
                for start, stop, end in zip(self.start, self.stop, self.end)]
        walked = (math.dist(self.start, self.stop) * came + self.turning_steps * turned
                  + math.dist(self.stop, self.end) * gone)
        return (*spot, self.arriving_facing + self.turn * turned), walked

    def update(self, playing_for, elapsed, dt, ground_height, head_turn, sniffing):
        place, walked = self._place(playing_for)
        self.running_fox.place(*place, ground_height)
        self.running_fox.move(walked, self.stride_length, self.stride_reach, head_turn, elapsed, dt, sniffing)


class CaptionVisit:
    def __init__(self, mother, cub, edge, facing, side, start_time, ground_height, pace=1.0):
        self.edge = edge
        self.facing = math.radians(facing)
        self.side = side
        self.pace = pace
        self.start_time = start_time
        self.ground_height = ground_height
        self.sniffing_time = (2.5, 5.5)
        self.stoop_time = 0.4
        self.nuzzling_time = (5.0, 6.0)
        self.nuzzling_stoop = 0.55
        self.sniffing_sway = 9.0
        self.cub = FoxVisitor(cub, self._spot(6.6, 1.1), self._spot(0.42, 0.0), self._spot(8.6, 0.9),
                              arrival=(0.0, 2.6), departure=(6.1, 9.0), turn_side=side)
        self.mother = FoxVisitor(mother, self._spot(8.0, 2.0), self._spot(1.55, 0.75), self._spot(9.4, 1.6),
                                 arrival=(3.4, 5.0), departure=(6.0, 9.0), turn_side=side)
        self.started = set()

    def _spot(self, aside, nearer):
        aside *= self.side
        sine, cosine = math.sin(self.facing), math.cos(self.facing)
        return self.edge[0] + cosine * aside + sine * nearer, self.edge[1] - sine * aside + cosine * nearer

    def _stooping(self, span, playing_for):
        return ease((playing_for - span[0]) / self.stoop_time) * ease((span[1] - playing_for) / self.stoop_time)

    def _set_out(self, visitor):
        if visitor not in self.started:
            self.started.add(visitor)
            visitor.running_fox.rest()

    def _cub_head_turn(self, playing_for, sniffing):
        if self.mother.arrival[1] - 0.6 < playing_for < self.cub.departure[0]:
            mother = self.mother.running_fox.fox
            return self.cub.running_fox.turn_towards(mother.x, mother.z) * (1.0 - sniffing)
        return self.sniffing_sway * sniffing * math.sin(math.tau * 0.7 * playing_for)

    def _mother_head_turn(self, playing_for):
        if self.mother.departure[0] <= playing_for:
            return 0.0
        return self.mother.running_fox.turn_towards(self.cub.running_fox.fox.x, self.cub.running_fox.fox.z)

    def update(self, elapsed, dt):
        playing_for = (elapsed - self.start_time) * self.pace
        if self.cub.outside(playing_for):
            self._set_out(self.cub)
            sniffing = self._stooping(self.sniffing_time, playing_for)
            self.cub.update(playing_for, elapsed, dt, self.ground_height, self._cub_head_turn(playing_for, sniffing),
                            sniffing)
        if self.mother.outside(playing_for):
            self._set_out(self.mother)
            nuzzling = self.nuzzling_stoop * self._stooping(self.nuzzling_time, playing_for)
            self.mother.update(playing_for, elapsed, dt, self.ground_height, self._mother_head_turn(playing_for), nuzzling)
