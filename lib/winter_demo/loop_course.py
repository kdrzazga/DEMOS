import math

import numpy


class LoopCourse:
    def __init__(self, center=(0.0, 0.0), radius=46.0):
        self.center = center
        self.radius = radius
        self.waves = ((2, 0.17, 0.4), (3, 0.11, 2.1), (5, 0.035, 0.9))
        self.samples = 1440
        self.x, self.z = self._outline()
        self.length = 0.0
        self.distances = self._measure()
        self.headings = self._measure_headings()

    def _outline(self):
        around = numpy.linspace(0.0, math.tau, self.samples + 1)
        reach = numpy.ones_like(around)
        for count, height, phase in self.waves:
            reach += height * numpy.sin(count * around + phase)
        return (self.center[0] + numpy.sin(around) * reach * self.radius,
                self.center[1] + numpy.cos(around) * reach * self.radius)

    def _measure(self):
        steps = numpy.hypot(numpy.diff(self.x), numpy.diff(self.z))
        distances = numpy.concatenate(((0.0,), numpy.cumsum(steps)))
        self.length = float(distances[-1])
        return distances

    def _measure_headings(self):
        along_x = numpy.gradient(self.x, self.distances)
        along_z = numpy.gradient(self.z, self.distances)
        for along in (along_x, along_z):
            along[0] = along[-1] = (along[0] + along[-1]) / 2.0
        return numpy.unwrap(numpy.arctan2(along_x, along_z))

    def heading(self, distance):
        return float(numpy.interp(distance % self.length, self.distances, self.headings))

    def spot(self, distance, lane=0.0):
        distance %= self.length
        x = float(numpy.interp(distance, self.distances, self.x))
        z = float(numpy.interp(distance, self.distances, self.z))
        heading = float(numpy.interp(distance, self.distances, self.headings))
        return x + math.cos(heading) * lane, z - math.sin(heading) * lane

    def gap_ahead(self, distance, goal):
        return (goal - distance + self.length / 2.0) % self.length - self.length / 2.0

    def nearest_distance(self, x, z):
        return float(self.distances[numpy.hypot(self.x - x, self.z - z).argmin()])

    def distance_from(self, x, z):
        return float(numpy.hypot(self.x - x, self.z - z).min())
