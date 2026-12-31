import demos_path
from OpenGL.GL import *

from lesson11_helpers import Crate
from lib.demo_phases import PhaseStepSequencer
from lib.easing import clamp01, ease, mix
from tutorial_window import Scene, TutorialWindow


class SmoothMovementScene(Scene):
    def __init__(self):
        self.time = 0.0
        self.race_duration = 2.0
        self.race_period = 3.0
        self.tour_duration = 6.0
        self.linear_crate = self.small_crate((0.95, 0.4, 0.35))
        self.eased_crate = self.small_crate((0.4, 0.85, 0.45))
        self.tour_crate = self.small_crate((0.4, 0.6, 1.0))

    def small_crate(self, color):
        return Crate((-0.2, -0.2, -0.2), (0.2, 0.2, 0.2), color)

    def update(self, seconds):
        self.time += seconds

    def draw_at(self, crate, position):
        glPushMatrix()
        glTranslatef(*position)
        crate.draw()
        glPopMatrix()

    def draw_race(self):
        race_time = self.time % self.race_period
        progress = race_time / self.race_duration
        linear_position = mix((-1.4, 1.0, 0.0), (1.4, 1.0, 0.0),
                              clamp01(progress))
        eased_position = mix((-1.4, 0.4, 0.0), (1.4, 0.4, 0.0),
                             ease(progress))
        self.draw_at(self.linear_crate, linear_position)
        self.draw_at(self.eased_crate, eased_position)

    def tour_position(self):
        steps = PhaseStepSequencer(self.time % self.tour_duration)
        right = ease(steps.advance(1.5))
        up = ease(steps.advance(1.0))
        steps.advance(0.5)
        left = ease(steps.advance(1.5))
        down = ease(steps.advance(1.0))
        x = -1.4 + 2.8 * (right - left)
        y = -1.0 + 0.7 * (up - down)
        return x, y, 0.0

    def draw_tour(self):
        self.draw_at(self.tour_crate, self.tour_position())

    def draw(self):
        self.draw_race()
        self.draw_tour()


if __name__ == "__main__":
    window = TutorialWindow("Lesson 13 - smooth movement")
    window.spin_speed = 0.0
    window.run(SmoothMovementScene())
