class CameraPath:
    def __init__(self, keyframes):
        self.times = [time for time, _, _ in keyframes]
        self.eyes = [eye for _, eye, _ in keyframes]
        self.targets = [target for _, _, target in keyframes]
        self.eye_tangents = self._tangents(self.eyes)
        self.target_tangents = self._tangents(self.targets)

    def duration(self):
        return self.times[-1]

    def _tangents(self, points):
        tangents = []
        for index in range(len(points)):
            if index == 0 or index == len(points) - 1:
                tangents.append((0.0, 0.0, 0.0))
                continue
            span = self.times[index + 1] - self.times[index - 1]
            tangents.append(tuple((after - before) / span
                                  for before, after in zip(points[index - 1], points[index + 1])))
        return tangents

    def _segment(self, time):
        for index in range(len(self.times) - 1):
            if time < self.times[index + 1]:
                return index
        return len(self.times) - 2

    def _hermite(self, points, tangents, index, progress, length):
        squared = progress * progress
        cubed = squared * progress
        start_weight = 2.0 * cubed - 3.0 * squared + 1.0
        start_tangent_weight = (cubed - 2.0 * squared + progress) * length
        end_weight = -2.0 * cubed + 3.0 * squared
        end_tangent_weight = (cubed - squared) * length
        return tuple(start_weight * start + start_tangent_weight * start_tangent
                     + end_weight * end + end_tangent_weight * end_tangent
                     for start, start_tangent, end, end_tangent in zip(points[index], tangents[index],
                                                                       points[index + 1], tangents[index + 1]))

    def view(self, time):
        time = max(0.0, min(self.duration(), time))
        index = self._segment(time)
        length = self.times[index + 1] - self.times[index]
        progress = (time - self.times[index]) / length
        return (self._hermite(self.eyes, self.eye_tangents, index, progress, length),
                self._hermite(self.targets, self.target_tangents, index, progress, length))
