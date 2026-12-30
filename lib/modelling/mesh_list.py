import numpy
from OpenGL.GL import *


def merge_pieces(pieces):
    positions, normals, colors = (numpy.concatenate([piece[column] for piece in pieces]).astype(numpy.float32)
                                  for column in range(3))
    offsets = numpy.cumsum([0] + [len(piece[0]) for piece in pieces[:-1]])
    indices = numpy.concatenate([piece[3] + offset for piece, offset in zip(pieces, offsets)]).astype(numpy.uint32)
    return positions, normals, colors, indices


def compile_mesh(positions, normals, colors, indices):
    glEnableClientState(GL_VERTEX_ARRAY)
    glEnableClientState(GL_NORMAL_ARRAY)
    glEnableClientState(GL_COLOR_ARRAY)
    glVertexPointer(3, GL_FLOAT, 0, positions)
    glNormalPointer(GL_FLOAT, 0, normals)
    glColorPointer(3, GL_FLOAT, 0, colors)
    display_list = glGenLists(1)
    glNewList(display_list, GL_COMPILE)
    glDrawElements(GL_TRIANGLES, len(indices), GL_UNSIGNED_INT, indices)
    glEndList()
    glDisableClientState(GL_COLOR_ARRAY)
    glDisableClientState(GL_NORMAL_ARRAY)
    glDisableClientState(GL_VERTEX_ARRAY)
    return display_list
