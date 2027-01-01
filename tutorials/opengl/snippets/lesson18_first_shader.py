import demos_path
from OpenGL.GL import *

from lib.drawing import draw_textured_rectangle
from lib.shader import ShaderProgram
from tutorial_window import Scene, TutorialWindow

VERTEX_SOURCE = """#version 120
varying vec2 place;

void main() {
    place = gl_MultiTexCoord0.xy;
    gl_Position = gl_ModelViewProjectionMatrix * gl_Vertex;
}
"""

FRAGMENT_SOURCE = """#version 120
uniform float time;
varying vec2 place;

void main() {
    float from_center = distance(place, vec2(0.5, 0.5));
    float wave = sin(place.x * 7.0 + time)
               + sin(place.y * 5.0 - time * 1.3)
               + sin((place.x + place.y) * 6.0 + time * 0.7)
               + sin(from_center * 12.0 - time * 1.7);
    vec3 shifts = vec3(0.0, 2.1, 4.2);
    vec3 color = 0.5 + 0.5 * sin(3.14159 * wave / 4.0 + shifts);
    gl_FragColor = vec4(color, 1.0);
}
"""


class PlasmaScene(Scene):
    def __init__(self):
        self.time = 0.0
        self.program = ShaderProgram(VERTEX_SOURCE, FRAGMENT_SOURCE)

    def update(self, seconds):
        self.time += seconds

    def draw_shape(self):
        draw_textured_rectangle(-1.6, -1.1, 1.6, 1.3)

    def draw(self):
        self.program.use()
        self.program.set_float("time", self.time)
        self.draw_shape()
        self.program.release()


if __name__ == "__main__":
    window = TutorialWindow("Lesson 18 - first shader")
    window.run(PlasmaScene())
