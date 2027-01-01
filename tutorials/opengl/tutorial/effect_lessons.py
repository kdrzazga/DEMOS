from OpenGL.GL import GL_LIGHTING, glColor3f, glDisable

from lesson16_tunnel import TunnelScene
from lesson17_saturn import SaturnScene
from lesson18_first_shader import PlasmaScene
from lib.orbit_camera import OrbitCamera
from tutorial.lessons import Lesson


class TunnelLesson(Lesson):
    def __init__(self):
        super().__init__(16, "A tunnel without moving", "lesson16_tunnel.py")
        self.library_files = ("lib/tunnel.py",)
        self.steps = [(0.0, "A long floor with a small texture repeated many times"),
                      (3.0, "Only the texture slides - it feels like walking"),
                      (6.5, "GL_FOG: the farther away, the darker"),
                      (10.5, "OpenGlTunnel from lib: the same trick on four walls"),
                      (15.0, "The ball never moves forward, only the walls slide")]
        self.slide_start = 3.0
        self.fog_start = 6.5
        self.shows_floor_grid = False
        self.camera = OrbitCamera(0.0, 8.0, 4.0)
        self.camera.nearest = 2.0
        self.camera.farthest = 8.0
        self.scene = TunnelScene()
        self.scene.floor_duration = 10.5
        self.full_speed = self.scene.floor.speed
        self.restart()

    def restart(self):
        super().restart()
        self.camera.set_view(0.0, 8.0, 4.0)
        self.scene.time = 0.0
        self.scene.floor.travelled = 0.0
        self.scene.tunnel.restart()
        self.choose_features()

    def choose_features(self):
        self.scene.floor.speed = self.full_speed if self.elapsed >= self.slide_start else 0.0
        self.scene.floor.has_fog = self.elapsed >= self.fog_start

    def update(self, seconds):
        super().update(seconds)
        self.choose_features()
        self.scene.update(seconds)

    def draw(self):
        self.scene.draw()


class SaturnLesson(Lesson):
    def __init__(self):
        super().__init__(17, "Saturn, its rings and moons", "lesson17_saturn.py")
        self.library_files = ("lib/space/saturn.py", "lib/space/moon.py")
        self.steps = [(0.0, "numpy calculates stripes, a sphere wears them"),
                      (4.0, "A moon: turn first, then move away - an orbit"),
                      (8.0, "The see-through ring is drawn last"),
                      (12.0, "Saturn from lib: richer clouds, real gaps in the rings"),
                      (17.0, "Titan is the big moon, Rhea the small, fast one")]
        self.moon_start = 4.0
        self.ring_start = 8.0
        self.shows_floor_grid = False
        self.camera = OrbitCamera(0.0, 20.0, 8.5)
        self.camera.nearest = 3.0
        self.camera.farthest = 20.0
        self.camera.idle_spin_degrees = 0.1
        self.camera.idle_frames_before_spin = 180
        self.scene = SaturnScene()
        self.scene.simple_duration = 12.0
        self.restart()

    def restart(self):
        super().restart()
        self.camera.set_view(0.0, 20.0, 8.5)
        self.scene.time = 0.0

    def update(self, seconds):
        super().update(seconds)
        self.scene.update(seconds)
        self.camera.spin_when_idle()

    def draw(self):
        if self.elapsed >= self.ring_start:
            self.scene.draw()
            return
        self.scene.enable_lighting()
        self.scene.simple_planet.draw_globe()
        if self.elapsed >= self.moon_start:
            self.scene.simple_planet.draw_moon()
        glDisable(GL_LIGHTING)


class PlasmaLesson(Lesson):
    def __init__(self):
        super().__init__(18, "Your first shader", "lesson18_first_shader.py")
        self.library_files = ("lib/shader.py", "lib/plasma.py")
        self.steps = [(0.0, "A plain rectangle: one colour, no shader"),
                      (3.0, "The fragment shader calculates a colour for each pixel"),
                      (7.0, "set_float sends the time, and the plasma moves"),
                      (12.0, "Every pixel is calculated again in every frame"),
                      (16.0, "Press Tab: ShaderProgram, and the same plasma in numpy")]
        self.shader_start = 3.0
        self.time_start = 7.0
        self.plain_color = (0.85, 0.88, 1.0)
        self.shows_floor_grid = False
        self.scene = PlasmaScene()

    def restart(self):
        super().restart()
        self.scene.time = 0.0

    def update(self, seconds):
        super().update(seconds)
        if self.elapsed >= self.time_start:
            self.scene.update(seconds)

    def draw(self):
        if self.elapsed >= self.shader_start:
            self.scene.draw()
            return
        glColor3f(*self.plain_color)
        self.scene.draw_shape()
