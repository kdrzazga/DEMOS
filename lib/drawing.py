import math

from OpenGL.GL import *


def draw_quad(*corners):
    glBegin(GL_QUADS)
    for corner in corners:
        glVertex3f(*corner)
    glEnd()


def draw_textured_quad(*corners, texture_area=(0.0, 0.0, 1.0, 1.0)):
    start_u, start_v, end_u, end_v = texture_area
    texture_corners = ((start_u, start_v), (end_u, start_v), (end_u, end_v), (start_u, end_v))
    glBegin(GL_QUADS)
    for texture_corner, corner in zip(texture_corners, corners):
        glTexCoord2f(*texture_corner)
        glVertex3f(*corner)
    glEnd()


def rectangle_corners(start_x, start_y, end_x, end_y, z):
    return (start_x, start_y, z), (end_x, start_y, z), (end_x, end_y, z), (start_x, end_y, z)


def draw_rectangle(start_x, start_y, end_x, end_y, z=0.0):
    draw_quad(*rectangle_corners(start_x, start_y, end_x, end_y, z))


def draw_textured_rectangle(start_x, start_y, end_x, end_y, z=0.0, texture_area=(0.0, 0.0, 1.0, 1.0)):
    draw_textured_quad(*rectangle_corners(start_x, start_y, end_x, end_y, z), texture_area=texture_area)


def draw_box(min_corner, max_corner):
    x0, y0, z0 = min_corner
    x1, y1, z1 = max_corner
    faces = (
        ((0.0, 1.0, 0.0), ((x0, y1, z0), (x0, y1, z1), (x1, y1, z1), (x1, y1, z0))),
        ((0.0, -1.0, 0.0), ((x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1))),
        ((0.0, 0.0, 1.0), ((x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1))),
        ((0.0, 0.0, -1.0), ((x1, y0, z0), (x0, y0, z0), (x0, y1, z0), (x1, y1, z0))),
        ((1.0, 0.0, 0.0), ((x1, y0, z1), (x1, y0, z0), (x1, y1, z0), (x1, y1, z1))),
        ((-1.0, 0.0, 0.0), ((x0, y0, z0), (x0, y0, z1), (x0, y1, z1), (x0, y1, z0))),
    )
    glBegin(GL_QUADS)
    for normal, corners in faces:
        glNormal3f(*normal)
        for corner in corners:
            glVertex3f(*corner)
    glEnd()


def glow_disc(center, radius, core_color, core_alpha, rim_color, right, up, segments=20, rim_alpha=0.0):
    glBegin(GL_TRIANGLE_FAN)
    glColor4f(*core_color, core_alpha)
    glVertex3f(*center)
    glColor4f(*rim_color, rim_alpha)
    for step in range(segments + 1):
        angle = 2.0 * math.pi * step / segments
        glVertex3f(*(center + (right * math.cos(angle) + up * math.sin(angle)) * radius))
    glEnd()
