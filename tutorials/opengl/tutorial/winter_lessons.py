from random import Random

from OpenGL.GL import GL_LIGHTING, glDisable

from lesson14_snowman import SnowmanScene
from lesson15_falling_snow import FallingSnowScene
from lib.easing import ease
from lib.orbit_camera import OrbitCamera
from lib.winter_demo.snow import Snowflake
from tutorial.lessons import Lesson


def create_winter_camera():
    camera = OrbitCamera(0.0, 12.0, 7.5)
    camera.nearest = 3.0
    camera.farthest = 15.0
    camera.idle_spin_degrees = 0.3
    camera.idle_frames_before_spin = 180
    return camera


class SnowmanLesson(Lesson):
    def __init__(self):
        super().__init__(14, "A snowman from simple parts", "lesson14_snowman.py")
        self.library_files = ("lib/winter_demo/snowman.py",)
        self.steps = [(0.0, "Three spheres, all drawn in the same place"),
                      (2.5, "glTranslatef lifts each one, glPopMatrix goes back"),
                      (6.0, "An arm: go to the shoulder, turn, draw a cylinder"),
                      (10.0, "The Snowman from lib: the same way, only more parts"),
                      (14.0, "Press Tab to see how the hat and face are placed")]
        self.balls_start = 2.5
        self.balls_duration = 2.5
        self.arms_start = 6.0
        self.build_duration = 10.0
        self.camera = create_winter_camera()
        self.scene = SnowmanScene()
        self.snowman = self.scene.simple_snowman
        self.full_heights = self.snowman.heights
        self.full_arm_sides = self.snowman.arm_sides
        self.restart()

    def restart(self):
        super().restart()
        self.camera.set_view(0.0, 12.0, 7.5)
        self.scene.time = 0.0
        self.arrange_parts()

    def arrange_parts(self):
        lift = ease(self.phase(self.balls_start, self.balls_duration))
        lowest = self.full_heights[0]
        self.snowman.heights = tuple(lowest + (height - lowest) * lift for height in self.full_heights)
        self.snowman.arm_sides = self.full_arm_sides if self.elapsed >= self.arms_start else ()

    def update(self, seconds):
        super().update(seconds)
        self.scene.update(seconds)
        self.camera.spin_when_idle()
        self.arrange_parts()

    def draw(self):
        if self.is_built():
            self.scene.draw()
            return
        self.scene.enable_lighting()
        self.snowman.draw()
        glDisable(GL_LIGHTING)


class FallingSnowLesson(Lesson):
    def __init__(self):
        super().__init__(15, "Falling snow", "lesson15_falling_snow.py")
        self.library_files = ("lib/winter_demo/snow.py",)
        self.steps = [(0.0, "The snowmen of lesson 14 get a snowy ground"),
                      (2.5, "One snowflake: a few GL_LINES in a display list"),
                      (5.5, "The camera goes around, the flake always faces you"),
                      (10.5, "The same list is drawn again and again: 150 flakes"),
                      (15.0, "A flake that reaches the ground starts from the top")]
        self.showcase_start = 2.5
        self.walk_start = 5.5
        self.walk_duration = 4.5
        self.snowfall_start = 10.5
        self.snowfall_growth = 3.0
        self.is_camera_walking = True
        self.camera = create_winter_camera()
        self.scene = FallingSnowScene()
        self.all_flakes = self.scene.snow.flakes
        self.showcase_flake = self.create_showcase_flake()
        self.restart()

    def create_showcase_flake(self):
        flake = Snowflake(self.scene.snow.bounds, Random(7))
        flake.base_x = 0.0
        flake.y = 1.6
        flake.z = 0.0
        flake.size = 0.7
        flake.fall_speed = 0.0
        flake.sway_amplitude = 0.0
        flake.spin_speed = 15.0
        return flake

    def restart(self):
        super().restart()
        self.is_camera_walking = True
        self.scene.time = 0.0
        self.choose_flakes()
        self.move_camera()

    def choose_flakes(self):
        if self.elapsed < self.showcase_start:
            self.scene.snow.flakes = []
        elif self.elapsed < self.snowfall_start:
            self.scene.snow.flakes = [self.showcase_flake]
        else:
            share = self.phase(self.snowfall_start, self.snowfall_growth)
            self.scene.snow.flakes = self.all_flakes[:round(len(self.all_flakes) * share)]

    def move_camera(self):
        if self.is_camera_walking and self.elapsed < self.snowfall_start:
            yaw = 360.0 * ease(self.phase(self.walk_start, self.walk_duration))
            self.camera.set_view(yaw, 12.0, 7.5)
        else:
            self.camera.spin_when_idle()

    def drag(self, delta_x, delta_y):
        self.is_camera_walking = False
        super().drag(delta_x, delta_y)

    def zoom(self, steps):
        self.is_camera_walking = False
        super().zoom(steps)

    def update(self, seconds):
        super().update(seconds)
        self.choose_flakes()
        self.scene.update(seconds)
        self.move_camera()

    def draw(self):
        self.scene.draw()
