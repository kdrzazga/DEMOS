import numpy
from OpenGL.GL import *


class ShaderProgram:

    def __init__(self, vertex_source, fragment_source, attributes=()):
        self.handle = glCreateProgram()
        self.locations = {}
        shaders = [self.compile(GL_VERTEX_SHADER, vertex_source), self.compile(GL_FRAGMENT_SHADER, fragment_source)]
        for shader in shaders:
            glAttachShader(self.handle, shader)
        for attribute_location, name in enumerate(attributes):
            glBindAttribLocation(self.handle, attribute_location, name)
        glLinkProgram(self.handle)
        if not glGetProgramiv(self.handle, GL_LINK_STATUS):
            raise RuntimeError("Shader link failed:\n" + glGetProgramInfoLog(self.handle).decode(errors="replace"))
        for shader in shaders:
            glDeleteShader(shader)

    @staticmethod
    def compile(kind, source):
        shader = glCreateShader(kind)
        glShaderSource(shader, source)
        glCompileShader(shader)
        if not glGetShaderiv(shader, GL_COMPILE_STATUS):
            kind_name = "Vertex" if kind == GL_VERTEX_SHADER else "Fragment"
            raise RuntimeError(f"{kind_name} shader compile failed:\n"
                               + glGetShaderInfoLog(shader).decode(errors="replace"))
        return shader

    def use(self):
        glUseProgram(self.handle)

    @staticmethod
    def release():
        glUseProgram(0)

    def location(self, name):
        if name not in self.locations:
            self.locations[name] = glGetUniformLocation(self.handle, name)
        return self.locations[name]

    def set_int(self, name, value):
        glUniform1i(self.location(name), int(value))

    def set_float(self, name, value):
        glUniform1f(self.location(name), float(value))

    def set_vec2(self, name, x, y):
        glUniform2f(self.location(name), float(x), float(y))

    def set_vec3(self, name, x, y, z):
        glUniform3f(self.location(name), float(x), float(y), float(z))

    def set_vec2_array(self, name, values):
        self._set_array(glUniform2fv, name, values, 2)

    def set_vec3_array(self, name, values):
        self._set_array(glUniform3fv, name, values, 3)

    def set_vec4_array(self, name, values):
        self._set_array(glUniform4fv, name, values, 4)

    def _set_array(self, upload, name, values, components):
        data = numpy.asarray(values, dtype=numpy.float32).reshape(-1, components)
        if len(data):
            upload(self.location(name), len(data), data)

    def set_mat3(self, name, matrix):
        glUniformMatrix3fv(self.location(name), 1, GL_TRUE, numpy.ascontiguousarray(matrix, dtype=numpy.float32))

    def set_mat4(self, name, matrix):
        glUniformMatrix4fv(self.location(name), 1, GL_TRUE, numpy.ascontiguousarray(matrix, dtype=numpy.float32))
