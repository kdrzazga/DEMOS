import numpy
from OpenGL.GL import *

from lib.winter_demo.snow_tracks import SnowTracks


class LastingTracks(SnowTracks):
    def __init__(self, ride, hills):
        super().__init__(ride, hills)
        self.stretch_length = 60
        self.finished_stretches = []

    def _fades(self, count):
        return numpy.full(count, self.opacity)

    def _finish_stretch(self):
        display_list = glGenLists(1)
        points, shades, indices = self.geometry()
        if len(indices) > 0:
            self._use_arrays(points, shades)
            glNewList(display_list, GL_COMPILE)
            glDrawElements(GL_QUADS, len(indices), GL_UNSIGNED_INT, indices)
            glEndList()
            self._release_arrays()
            self.finished_stretches.append(display_list)
        last_mark = self.marks[-1]
        self.marks.clear()
        self.marks.append(last_mark)

    def update(self):
        super().update()
        if len(self.marks) >= self.stretch_length:
            self._finish_stretch()

    def _draw_marks(self):
        for display_list in self.finished_stretches:
            glCallList(display_list)
        super()._draw_marks()
