import math

from lib.people.footprints import Footprints
from lib.people.route import Route, RouteLeg


class StompFont:
    def __init__(self):
        self.strokes = {
            "W": (((0.0, 1.0), (0.25, 0.0), (0.5, 0.6), (0.75, 0.0), (1.0, 1.0)),),
            "I": (((0.5, 1.0), (0.5, 0.0)),),
            "N": (((0.0, 0.0), (0.0, 1.0), (1.0, 0.0), (1.0, 1.0)),),
            "T": (((0.0, 1.0), (1.0, 1.0)), ((0.5, 1.0), (0.5, 0.0))),
            "E": (((1.0, 1.0), (0.0, 1.0), (0.0, 0.0), (1.0, 0.0)), ((0.0, 0.5), (0.75, 0.5))),
            "R": (((0.0, 0.0), (0.0, 1.0), (0.75, 1.0), (1.0, 0.85), (1.0, 0.65), (0.75, 0.5), (0.0, 0.5)),
                  ((0.4, 0.5), (1.0, 0.0))),
            "D": (((0.0, 0.0), (0.0, 1.0), (0.6, 1.0), (1.0, 0.75), (1.0, 0.25), (0.6, 0.0), (0.0, 0.0)),),
            "M": (((0.0, 0.0), (0.0, 1.0), (0.5, 0.4), (1.0, 1.0), (1.0, 0.0)),),
            "O": (((0.3, 0.0), (0.7, 0.0), (1.0, 0.3), (1.0, 0.7), (0.7, 1.0), (0.3, 1.0), (0.0, 0.7), (0.0, 0.3),
                   (0.3, 0.0)),),
        }


class StompedCaption:
    def __init__(self, center_x, center_z, rows=("WINTER", "DEMO")):
        self.center_x = center_x
        self.center_z = center_z
        self.rows = rows
        self.font = StompFont()
        self.letter_width = 1.4
        self.letter_height = 2.1
        self.letter_gap = 0.55
        self.row_gap = 1.1
        caption_height = len(rows) * self.letter_height + (len(rows) - 1) * self.row_gap
        self.top_z = center_z - caption_height * 0.5
        self.bottom_z = center_z + caption_height * 0.5

    def row_left(self, row_index):
        letters = len(self.rows[row_index])
        row_width = letters * self.letter_width + (letters - 1) * self.letter_gap
        return self.center_x - row_width * 0.5

    def row_right(self, row_index):
        letters = len(self.rows[row_index])
        return self.row_left(row_index) + letters * self.letter_width + (letters - 1) * self.letter_gap

    def row_baseline(self, row_index):
        return self.top_z + row_index * (self.letter_height + self.row_gap) + self.letter_height

    def polylines(self, row_index, first_letter, end_letter):
        baseline = self.row_baseline(row_index)
        result = []
        for letter_index in range(first_letter, end_letter):
            letter = self.rows[row_index][letter_index]
            left = self.row_left(row_index) + letter_index * (self.letter_width + self.letter_gap)
            for stroke in self.font.strokes[letter]:
                result.append([(left + across * self.letter_width, baseline - up * self.letter_height)
                               for across, up in stroke])
        return result


def polyline_length(points):
    return sum(math.dist(start, end) for start, end in zip(points, points[1:]))


class CaptionStomp:
    def __init__(self, fight, caption, ground_height):
        self.fight = fight
        self.caption = caption
        self.ground_height = ground_height
        self.start_time = 12.0
        self.wait_after_caption = 2.0
        self.stomp_duration = 15.0
        self.step_spacing = 0.12
        self.run_speed = 3.0
        self.run_strides_per_second = 2.6
        self.hop_speed = 3.0
        self.lane_margin = 1.0
        self.exit_reach = 13.0
        self.caption_footprints = Footprints()
        self.state = "fighting"
        self.wait_end = None
        self.leave_time = None
        left_of_caption = caption.row_left(0) - 0.5
        self.assignments = ((0, 0, 3, ()),
                            (0, 3, 6, ()),
                            (1, 0, 4, ((left_of_caption, caption.top_z - 0.6),
                                       (left_of_caption, caption.row_baseline(1)))))

    def _run_leg(self, points):
        return RouteLeg(points, self.run_speed, self.run_strides_per_second, True)

    def _stomp_route(self, row_index, first_letter, end_letter, approach):
        polylines = self.caption.polylines(row_index, first_letter, end_letter)
        stroke_length = sum(polyline_length(polyline) for polyline in polylines)
        stomp_speed = stroke_length / self.stomp_duration
        stomp_strides = stomp_speed / (2.0 * self.step_spacing)
        legs = [self._run_leg(list(approach) + [polylines[0][0]])]
        for index, polyline in enumerate(polylines):
            if index > 0:
                legs.append(RouteLeg([polyline[0]], self.hop_speed, self.run_strides_per_second, False))
            legs.append(RouteLeg(polyline[1:], stomp_speed, stomp_strides, True, self.caption_footprints))
        return Route(legs)

    def _exit_route(self, child, assignment_index):
        left_exit = self.caption.center_x - self.exit_reach
        right_exit = self.caption.center_x + self.exit_reach
        if assignment_index == 0:
            lane = self.caption.top_z - self.lane_margin
            points = [(child.x, lane), (left_exit, lane)]
        else:
            points = [(right_exit, child.z)]
        return Route([self._run_leg(points)])

    def _all_arrived(self):
        return all(thrower.route is not None and thrower.route.finished() for thrower in self.fight.throwers)

    def update(self, time):
        if self.state == "fighting" and time >= self.start_time:
            for thrower, (row_index, first, end, approach) in zip(self.fight.throwers, self.assignments):
                thrower.stop_fighting()
                thrower.follow(self._stomp_route(row_index, first, end, approach))
            self.state = "stomping"
        elif self.state == "stomping" and self._all_arrived():
            self.wait_end = time + self.wait_after_caption
            self.state = "waiting"
        elif self.state == "waiting" and time >= self.wait_end:
            for index, thrower in enumerate(self.fight.throwers):
                thrower.follow(self._exit_route(thrower.child, index))
            self.leave_time = time
            self.state = "leaving"

    def caption_center(self):
        return (self.caption.center_x, self.ground_height(self.caption.center_x, self.caption.center_z),
                self.caption.center_z)
