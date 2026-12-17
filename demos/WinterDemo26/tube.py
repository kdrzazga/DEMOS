import math

from demos.WinterDemo26.vector_math import UP, cross, unit

from OpenGL.GL import *


def sweep_tube_3d(path, radius, sides):
    count = len(path)
    frames = []
    for index in range(count):
        previous = path[max(0, index - 1)]
        following = path[min(count - 1, index + 1)]
        tangent = unit(tuple(following[axis] - previous[axis] for axis in range(3)))
        side = unit(cross(tangent, UP))
        frames.append((path[index], side, cross(side, tangent)))
    for index in range(count - 1):
        glBegin(GL_QUAD_STRIP)
        for step in range(sides + 1):
            angle = math.tau * step / sides
            across = math.cos(angle)
            along = math.sin(angle)
            for center, side, lift in (frames[index + 1], frames[index]):
                normal = tuple(side[axis] * across + lift[axis] * along for axis in range(3))
                glNormal3f(*normal)
                glVertex3f(*(center[axis] + normal[axis] * radius for axis in range(3)))
        glEnd()


def sweep_tube(path, radius, sides):
    count = len(path)
    frames = []
    for index in range(count):
        previous = path[max(0, index - 1)]
        following = path[min(count - 1, index + 1)]
        tangent_y = following[0] - previous[0]
        tangent_z = following[1] - previous[1]
        length = math.hypot(tangent_y, tangent_z)
        if length == 0.0:
            tangent_y, tangent_z, length = 0.0, 1.0, 1.0
        frames.append((path[index][0], path[index][1], -tangent_z / length, tangent_y / length))
    for index in range(count - 1):
        glBegin(GL_QUAD_STRIP)
        for step in range(sides + 1):
            angle = math.tau * step / sides
            across = math.cos(angle)
            along = math.sin(angle)
            for center_y, center_z, normal_y, normal_z in (frames[index + 1], frames[index]):
                glNormal3f(across, along * normal_y, along * normal_z)
                glVertex3f(across * radius,
                           center_y + along * normal_y * radius,
                           center_z + along * normal_z * radius)
        glEnd()
