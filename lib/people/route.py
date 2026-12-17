import math


class RouteLeg:
    def __init__(self, points, speed, strides_per_second, printing, footprints=None):
        self.points = list(points)
        self.speed = speed
        self.strides_per_second = strides_per_second
        self.printing = printing
        self.footprints = footprints


class RouteStep:
    def __init__(self, position, heading, moving, strides_per_second, printing, footprints=None):
        self.position = position
        self.heading = heading
        self.moving = moving
        self.strides_per_second = strides_per_second
        self.printing = printing
        self.footprints = footprints


class Route:
    def __init__(self, legs):
        self.legs = [leg for leg in legs if leg.points]
        self.leg_index = 0
        self.point_index = 0
        self.heading = None

    def finished(self):
        return self.leg_index >= len(self.legs)

    def advance(self, position, dt):
        remaining_time = dt
        moved = False
        while remaining_time > 0.0 and not self.finished():
            leg = self.legs[self.leg_index]
            target = leg.points[self.point_index]
            offset_x, offset_z = target[0] - position[0], target[1] - position[1]
            distance = math.hypot(offset_x, offset_z)
            if distance > 1e-6:
                self.heading = math.degrees(math.atan2(offset_x, offset_z))
                moved = True
            reach = leg.speed * remaining_time
            if distance > reach:
                position = (position[0] + offset_x / distance * reach, position[1] + offset_z / distance * reach)
                remaining_time = 0.0
            else:
                position = target
                remaining_time -= distance / leg.speed
                self.point_index += 1
                if self.point_index >= len(leg.points):
                    self.point_index = 0
                    self.leg_index += 1
        if self.finished():
            last_leg = self.legs[-1] if self.legs else None
            strides = last_leg.strides_per_second if last_leg else 0.0
            return RouteStep(position, self.heading, moved, strides, False)
        leg = self.legs[self.leg_index]
        return RouteStep(position, self.heading, True, leg.strides_per_second, leg.printing, leg.footprints)
