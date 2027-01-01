from lesson10_first_demo import BouncingBallScene
from lesson11_helpers import HelpersScene
from lesson12_orbit_camera import CrateTownScene
from lesson13_smooth_movement import SmoothMovementScene
from lib.easing import ease
from lib.orbit_camera import OrbitCamera
from tutorial.lessons import Lesson


class FirstDemoLesson(Lesson):
    def __init__(self):
        super().__init__(10, "Your first demo", "lesson10_first_demo.py")
        self.library_files = ("lib/pygame_demo.py",)
        self.steps = [(0.0, "PygameDemo opens the window and calls setup() once"),
                      (3.0, "The first step() draws one frame: a still picture"),
                      (5.5, "Every next step() moves the ball a little"),
                      (10.5, "60 steps in a second look like smooth movement"),
                      (15.0, "ESC, the clock and the main loop come from PygameDemo")]
        self.first_step_start = 3.0
        self.slow_steps_start = 5.5
        self.build_duration = 10.5
        self.slow_step_seconds = 0.25
        self.waiting_seconds = 0.0
        self.scene = BouncingBallScene()

    def restart(self):
        super().restart()
        self.scene.time = 0.0
        self.waiting_seconds = 0.0

    def update(self, seconds):
        super().update(seconds)
        if self.is_built():
            self.scene.update(seconds)
        elif self.elapsed >= self.slow_steps_start:
            self.update_slowly(seconds)

    def update_slowly(self, seconds):
        self.waiting_seconds += seconds
        if self.waiting_seconds >= self.slow_step_seconds:
            self.waiting_seconds -= self.slow_step_seconds
            self.scene.update(self.slow_step_seconds)

    def draw(self):
        if self.elapsed >= self.first_step_start:
            self.scene.draw()


class HelpersLesson(Lesson):
    def __init__(self):
        super().__init__(11, "Shorter code with lib helpers", "lesson11_helpers.py")
        self.library_files = ("lib/drawing.py", "lib/texture.py", "lib/display_list.py")
        self.steps = [(0.0, "draw_box: a whole crate from two opposite corners"),
                      (3.5, "compile_display_list records it for fast drawing"),
                      (6.5, "upload_surface turns a picture into a texture"),
                      (9.5, "draw_textured_rectangle puts the texture on a sign"),
                      (12.5, "Press Tab to see how the helpers work inside")]
        self.sign_start = 6.5
        self.sign_fade_duration = 2.5
        self.scene = HelpersScene()

    def update(self, seconds):
        super().update(seconds)
        self.scene.sign.opacity = self.phase(self.sign_start, self.sign_fade_duration)

    def draw(self):
        self.scene.crate.draw()
        if self.scene.sign.opacity > 0.0:
            self.scene.sign.draw()


class OrbitCameraLesson(Lesson):
    def __init__(self):
        super().__init__(12, "Look around with the mouse", "lesson12_orbit_camera.py")
        self.library_files = ("lib/orbit_camera.py", "lib/demo_viewer.py")
        self.steps = [(0.0, "distance: glTranslatef moves the scene away from the eye"),
                      (3.0, "pitch: glRotatef around x lets you look from above"),
                      (6.0, "yaw: glRotatef around y turns the scene"),
                      (9.0, "Your turn: drag here with the mouse, zoom with the wheel"),
                      (15.0, "Leave the mouse for 3 seconds and it turns by itself")]
        self.build_duration = 9.0
        self.move_duration = 2.5
        self.start_distance = 14.0
        self.final_distance = 7.0
        self.final_pitch = 25.0
        self.final_yaw = 120.0
        self.scene = CrateTownScene()
        self.camera = self.scene.camera

    def restart(self):
        super().restart()
        self.follow_tour()

    def follow_tour(self):
        closeness = ease(self.phase(0.0, self.move_duration))
        distance = self.start_distance + (self.final_distance - self.start_distance) * closeness
        pitch = self.final_pitch * ease(self.phase(3.0, self.move_duration))
        yaw = self.final_yaw * ease(self.phase(6.0, self.move_duration))
        self.camera.set_view(yaw, pitch, distance)

    def take_over(self):
        self.elapsed = max(self.elapsed, self.build_duration)

    def drag(self, delta_x, delta_y):
        self.take_over()
        super().drag(delta_x, delta_y)

    def zoom(self, steps):
        self.take_over()
        super().zoom(steps)

    def update(self, seconds):
        super().update(seconds)
        if self.is_built():
            self.scene.update(seconds)
        else:
            self.follow_tour()

    def draw(self):
        self.scene.draw()


class SmoothMovementLesson(Lesson):
    def __init__(self):
        super().__init__(13, "Smooth movement", "lesson13_smooth_movement.py")
        self.library_files = ("lib/easing.py", "lib/demo_phases.py")
        self.steps = [(0.0, "Red moves at one speed: it starts and stops suddenly"),
                      (3.0, "Green uses ease(): a soft start and a soft stop"),
                      (6.0, "Blue: PhaseStepSequencer plays moves one after another"),
                      (12.0, "Right, up, wait, left, down - and again")]
        self.build_duration = 6.0
        self.camera = OrbitCamera(0.0, 10.0, 6.0)
        self.camera.nearest = 3.0
        self.camera.farthest = 15.0
        self.scene = SmoothMovementScene()

    def restart(self):
        super().restart()
        self.scene.time = 0.0
        self.camera.set_view(0.0, 10.0, 6.0)

    def update(self, seconds):
        super().update(seconds)
        self.scene.update(seconds)

    def draw(self):
        self.scene.draw_race()
        if self.is_built():
            self.scene.draw_tour()
