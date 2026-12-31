import numpy
from OpenGL.GL import *

VERTEX_SOURCE = """
#version 120
varying vec3 eye_position;
varying vec3 eye_normal;
varying vec3 eye_east;
varying vec3 model_position;
varying vec2 map_point;
void main() {
    vec3 around = vec3(-gl_Vertex.z, 0.0, gl_Vertex.x);
    float reach = length(around);
    vec3 east = reach > 0.0001 ? around / reach : vec3(1.0, 0.0, 0.0);
    eye_position = (gl_ModelViewMatrix * gl_Vertex).xyz;
    eye_normal = gl_NormalMatrix * gl_Normal;
    eye_east = gl_NormalMatrix * east;
    model_position = gl_Vertex.xyz;
    map_point = gl_MultiTexCoord0.xy;
    gl_Position = gl_ModelViewProjectionMatrix * gl_Vertex;
}
"""

FRAGMENT_SOURCE = """
#version 120
uniform samplerCube surroundings;
uniform sampler2D decoration;
uniform mat3 eye_to_world;
uniform vec3 glass_color;
uniform vec3 reflector_color;
uniform vec3 metal_color;
uniform vec3 glitter_color;
uniform float bare_metal;
uniform float color_evenness;
varying vec3 eye_position;
varying vec3 eye_normal;
varying vec3 eye_east;
varying vec3 model_position;
varying vec2 map_point;

const vec2 relief_step = vec2(1.0 / 2048.0, 1.0 / 1024.0);

float random_value(vec3 cell) {
    return fract(sin(dot(cell, vec3(12.9898, 78.233, 37.719))) * 43758.5453);
}

float paint_height(vec2 point) {
    vec3 paint = texture2D(decoration, point).rgb;
    return paint.r + 0.35 * paint.g;
}

vec3 mirrored(vec3 bounced, float blur) {
    vec3 seen = textureCube(surroundings, eye_to_world * bounced, blur).rgb;
    float brightness = max(seen.r, max(seen.g, seen.b));
    return seen * (1.0 + 0.7 * smoothstep(0.85, 1.0, brightness));
}

void main() {
    vec3 view = normalize(eye_position);
    vec3 normal = normalize(eye_normal);
    vec3 east = normalize(eye_east);
    vec3 south = cross(normal, east);
    vec3 paint = texture2D(decoration, map_point).rgb * (1.0 - bare_metal);
    float slope_east = paint_height(map_point + vec2(relief_step.x, 0.0))
                     - paint_height(map_point - vec2(relief_step.x, 0.0));
    float slope_south = paint_height(map_point + vec2(0.0, relief_step.y))
                      - paint_height(map_point - vec2(0.0, relief_step.y));
    normal = normalize(normal - 0.8 * (1.0 - bare_metal) * (slope_east * east + slope_south * south));

    vec4 light_position = gl_LightSource[0].position;
    vec3 light = normalize(light_position.xyz - eye_position * light_position.w);
    vec3 light_color = gl_LightSource[0].diffuse.rgb;
    vec3 bounced = reflect(view, normal);
    float lit = max(dot(normal, light), 0.0);
    float glare = max(dot(bounced, light), 0.0);
    float facing = clamp(-dot(normal, view), 0.0, 1.0);
    float fresnel = 0.04 + 0.96 * pow(1.0 - facing, 5.0);

    vec3 sharp = mirrored(bounced, 0.0);
    vec3 silvering = mix(glass_color, reflector_color, paint.b);
    vec3 brightness = vec3(dot(sharp, vec3(0.30, 0.59, 0.11)));
    vec3 glass = mix(sharp, brightness, color_evenness) * silvering * 1.25 + glass_color * (0.05 + 0.10 * lit) * (1.0 - paint.b);
    glass = mix(glass, mix(sharp, brightness * silvering, color_evenness), fresnel * 0.85);
    glass += light_color * (pow(glare, 600.0) + 0.18 * pow(glare, 40.0));

    vec3 metal = mirrored(bounced, mix(2.5, 1.2, bare_metal)) * metal_color * 1.2;
    metal += metal_color * light_color * (0.22 * lit + 0.06);
    metal += mix(metal_color, vec3(1.0), 0.5) * light_color * 0.8 * pow(glare, 70.0);

    vec3 cell = floor(model_position * 120.0);
    vec3 scatter = vec3(random_value(cell), random_value(cell + 17.0), random_value(cell + 41.0)) * 2.0 - 1.0;
    vec3 flake_normal = normalize(normal + 0.7 * normalize(gl_NormalMatrix * (scatter + vec3(0.001))));
    float sparkle = pow(max(dot(reflect(view, flake_normal), light), 0.0), 24.0);
    vec3 glitter = glitter_color * (0.34 + 0.42 * lit + 0.22 * random_value(cell + 73.0));
    glitter = mix(glitter, mirrored(bounced, 3.5) * glitter_color, 0.35) + light_color * 1.4 * sparkle;

    vec3 color = mix(glass, glitter, paint.g);
    color = mix(color, metal, max(paint.r, bare_metal));
    float from_axis = length(model_position.xz);
    float under_cap = smoothstep(0.20, 0.40, from_axis);
    float near_cap = step(0.0, model_position.y) * (1.0 - bare_metal);
    color *= mix(1.0, mix(0.35, 1.0, under_cap), near_cap);
    gl_FragColor = vec4(color, 1.0);
}
"""


class GlassShader:
    def __init__(self):
        self.program = glCreateProgram()
        for kind, source in ((GL_VERTEX_SHADER, VERTEX_SOURCE), (GL_FRAGMENT_SHADER, FRAGMENT_SOURCE)):
            glAttachShader(self.program, self._compile(kind, source))
        glLinkProgram(self.program)
        if not glGetProgramiv(self.program, GL_LINK_STATUS):
            raise RuntimeError(glGetProgramInfoLog(self.program))
        self.locations = {name: glGetUniformLocation(self.program, name)
                          for name in ("surroundings", "decoration", "eye_to_world", "glass_color", "reflector_color",
                                       "metal_color", "glitter_color", "bare_metal", "color_evenness")}
        glUseProgram(self.program)
        glUniform1i(self.locations["decoration"], 0)
        glUniform1i(self.locations["surroundings"], 1)
        glUseProgram(0)

    def _compile(self, kind, source):
        shader = glCreateShader(kind)
        glShaderSource(shader, source.strip())
        glCompileShader(shader)
        if not glGetShaderiv(shader, GL_COMPILE_STATUS):
            raise RuntimeError(glGetShaderInfoLog(shader))
        return shader

    def use(self, view_matrix):
        glUseProgram(self.program)
        eye_to_world = numpy.ascontiguousarray(view_matrix[:3, :3], dtype=numpy.float32)
        glUniformMatrix3fv(self.locations["eye_to_world"], 1, GL_TRUE, eye_to_world)

    def set_color(self, name, color):
        glUniform3f(self.locations[name], *color)

    def set_bare_metal(self, bare):
        glUniform1f(self.locations["bare_metal"], 1.0 if bare else 0.0)

    def set_color_evenness(self, evenness):
        glUniform1f(self.locations["color_evenness"], evenness)

    def release(self):
        glUseProgram(0)
