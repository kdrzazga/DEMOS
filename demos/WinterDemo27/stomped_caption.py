import math

from lib.people.footprints import Footprints
from lib.people.route import Route, RouteLeg


def polyline_length(points):
    return sum(math.dist(start, end) for start, end in zip(points, points[1:]))


class CaptionStomp:
    def __init__(self, fight, caption, ground_height, fight_spots, return_delay, rejoin_center, rejoin_targets):
        self.fight = fight
        self.rejoin_center = rejoin_center
        self.rejoin_targets = rejoin_targets
        self.fight_spots = fight_spots
        self.return_delay = return_delay
        self.caption = caption
        self.ground_height = ground_height
        self.start_time = 12.0
        self.wait_after_caption = 3.317
        self.stomp_duration = 15.0
        self.step_spacing = 0.12
        self.run_speed = 3.0
        self.return_speed = 3.5
        self.run_strides_per_second = 2.6
        self.approach_haste = (1.0, 1.0, 1.15)
        self.hop_speed = 3.0
        self.lane_margin = 1.0
        self.exit_reach = 13.0
        self.west_lane_offset = 0.7
        self.north_exit_distance = 7.0
        self.tree_dodge = (1.7, 0.85)
        self.west_tree_dodge = (0.125, 1.85)
        self.far_tree_dodge = (0.225, 1.25)
        self.caption_footprints = Footprints()
        self.state = "fighting"
        self.wait_end = None
        self.leave_time = None
        left_of_caption = caption.row_left(0) - 0.5
        self.assignments = ((0, 0, 3, ((left_of_caption + 0.575, caption.top_z - 4.25),)),
                            (0, 3, 6, ()),
                            (1, 0, 4, ((left_of_caption, caption.top_z - 0.6),
                                       (left_of_caption, caption.row_baseline(1)))))

    def _run_leg(self, points, speed=None, haste=1.0):
        run_speed = self.run_speed if speed is None else speed
        return RouteLeg(points, run_speed * haste, self.run_strides_per_second * haste, True)

    def _stomp_route(self, row_index, first_letter, end_letter, approach, haste):
        polylines = self.caption.polylines(row_index, first_letter, end_letter)
        stroke_length = sum(polyline_length(polyline) for polyline in polylines)
        stomp_speed = stroke_length / self.stomp_duration
        stomp_strides = stomp_speed / (2.0 * self.step_spacing)
        legs = [self._run_leg(list(approach) + [polylines[0][0]], haste=haste)]
        for index, polyline in enumerate(polylines):
            if index > 0:
                legs.append(RouteLeg([polyline[0]], self.hop_speed, self.run_strides_per_second, False))
            legs.append(RouteLeg(polyline[1:], stomp_speed, stomp_strides, True, self.caption_footprints))
        return Route(legs)

    def _exit_route(self, child, assignment_index):
        right_exit = self.caption.center_x + self.exit_reach
        if assignment_index == 0:
            lane = self.caption.top_z - self.lane_margin
            west_lane = self.caption.row_left(0) - self.west_lane_offset
            points = [(child.x, lane), (west_lane, lane), (west_lane, self.caption.bottom_z + self.north_exit_distance)]
        else:
            points = [(right_exit, child.z)]
        return Route([self._run_leg(points)])

    def _way_round_trees(self, assignment_index):
        lane = self.caption.top_z - self.lane_margin
        if assignment_index == 0:
            dodge_aside, dodge_up = self.west_tree_dodge
            west_lane = self.caption.row_left(0) - self.west_lane_offset
            return [(west_lane, lane), (self.caption.row_left(0) - dodge_aside, self.caption.top_z - dodge_up)]
        if assignment_index == 1:
            dodge_aside, dodge_up = self.tree_dodge
            return [(self.caption.row_right(0) + dodge_aside, self.caption.top_z - dodge_up)]
        dodge_aside, dodge_up = self.far_tree_dodge
        return [(self.caption.row_right(0) + dodge_aside, self.caption.top_z - dodge_up)]

    def _return_route(self, assignment_index):
        points = self._way_round_trees(assignment_index) + [self.fight_spots[assignment_index]]
        return Route([self._run_leg(points, self.return_speed)])

    def _all_arrived(self):
        return all(thrower.route is not None and thrower.route.finished() for thrower in self.fight.throwers)

    def update(self, time):
        if self.state == "fighting" and time >= self.start_time:
            for thrower, (row_index, first, end, approach), haste in zip(self.fight.throwers, self.assignments,
                                                                         self.approach_haste):
                thrower.stop_fighting()
                thrower.follow(self._stomp_route(row_index, first, end, approach, haste))
            self.state = "stomping"
        elif self.state == "stomping" and self._all_arrived():
            self.wait_end = time + self.wait_after_caption
            self.state = "waiting"
        elif self.state == "waiting" and time >= self.wait_end:
            for index, thrower in enumerate(self.fight.throwers):
                thrower.follow(self._exit_route(thrower.child, index))
            self.leave_time = time
            self.state = "leaving"
        elif self.state == "leaving" and time >= self.leave_time + self.return_delay:
            for index, thrower in enumerate(self.fight.throwers):
                thrower.follow(self._return_route(index))
            self.state = "returning"
        elif self.state == "returning":
            for thrower in self.fight.throwers:
                if not thrower.fighting and thrower.route.finished():
                    self.fight.rejoin(thrower, self.rejoin_center, self.rejoin_targets)
            if all(thrower.fighting for thrower in self.fight.throwers):
                self.state = "fighting_again"

    def caption_center(self):
        return (self.caption.center_x, self.ground_height(self.caption.center_x, self.caption.center_z),
                self.caption.center_z)
