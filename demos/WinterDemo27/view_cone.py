import math


class ViewCone:
    def __init__(self, eye, target, field_of_view, aspect):
        self.eye = eye
        distance = math.dist(eye, target)
        self.direction = tuple((end - start) / distance for start, end in zip(eye, target))
        self.half_angle = math.atan(math.tan(math.radians(field_of_view) / 2.0) * math.hypot(1.0, aspect))

    def touches(self, center, radius):
        offset = tuple(place - start for place, start in zip(center, self.eye))
        distance = math.hypot(*offset)
        if distance <= radius:
            return True
        ahead = sum(part * along for part, along in zip(offset, self.direction)) / distance
        angle = math.acos(max(-1.0, min(1.0, ahead)))
        return angle < self.half_angle + math.asin(radius / distance)
