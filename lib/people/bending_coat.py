import numpy


class BendingCoat:
    def __init__(self):
        self.hem_height = -0.15
        self.straight_height = 0.22
        self.hem_share = 0.45
        self.angle_step = 4.0
        self.layers = []
        self.lists_by_step = {}

    def add_layer(self, positions, normals, compile_shape):
        self.layers.append((positions, normals, compile_shape))

    def _following_share(self, heights):
        climb = numpy.clip((heights - self.hem_height) / (self.straight_height - self.hem_height), 0.0, 1.0)
        softened = 0.5 * climb + 0.5 * climb * climb * (3.0 - 2.0 * climb)
        return self.hem_share + (1.0 - self.hem_share) * softened

    def _turned_back(self, vectors, cosines, sines):
        return numpy.column_stack((vectors[:, 0], vectors[:, 1] * cosines + vectors[:, 2] * sines,
                                   vectors[:, 2] * cosines - vectors[:, 1] * sines)).astype(numpy.float32)

    def _compile(self, waist_bend):
        display_lists = []
        for positions, normals, compile_shape in self.layers:
            angles = numpy.radians(waist_bend) * (1.0 - self._following_share(positions[:, 1]))
            cosines, sines = numpy.cos(angles), numpy.sin(angles)
            display_lists.append(compile_shape(self._turned_back(positions, cosines, sines),
                                               self._turned_back(normals, cosines, sines)))
        return display_lists

    def display_lists(self, waist_bend):
        step = round(waist_bend / self.angle_step)
        if step not in self.lists_by_step:
            self.lists_by_step[step] = self._compile(step * self.angle_step)
        return self.lists_by_step[step]
