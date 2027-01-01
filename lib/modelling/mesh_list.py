import numpy
from OpenGL.GL import *
from OpenGL.GLU import gluBuild2DMipmaps

from lib.display_list import compile_display_list, new_display_list
from lib.modelling.mesh_buffer import MeshBuffer, mesh_storage
from lib.texture import create_texture


def merge_pieces(pieces):
    positions, normals, colors = (numpy.concatenate([piece[column] for piece in pieces]).astype(numpy.float32)
                                  for column in range(3))
    offsets = numpy.cumsum([0] + [len(piece[0]) for piece in pieces[:-1]])
    indices = numpy.concatenate([piece[3] + offset for piece, offset in zip(pieces, offsets)]).astype(numpy.uint32)
    return positions, normals, colors, indices


def create_repeating_texture(pixels):
    texture = create_texture(GL_LINEAR_MIPMAP_LINEAR, wrap=GL_REPEAT)
    glPixelStorei(GL_UNPACK_ALIGNMENT, 1)
    height, width = pixels.shape[:2]
    gluBuild2DMipmaps(GL_TEXTURE_2D, GL_RGB, width, height, GL_RGB, GL_UNSIGNED_BYTE, pixels.tobytes())
    glBindTexture(GL_TEXTURE_2D, 0)
    return texture


def compile_textured_mesh(positions, normals, colors, texture_coordinates, texture):
    if mesh_storage.in_buffers:
        return MeshBuffer(positions, normals, colors, texture_coordinates, texture=texture)
    glEnableClientState(GL_VERTEX_ARRAY)
    glEnableClientState(GL_NORMAL_ARRAY)
    glEnableClientState(GL_COLOR_ARRAY)
    glEnableClientState(GL_TEXTURE_COORD_ARRAY)
    glVertexPointer(3, GL_FLOAT, 0, positions)
    glNormalPointer(GL_FLOAT, 0, normals)
    glColorPointer(3, GL_FLOAT, 0, colors)
    glTexCoordPointer(2, GL_FLOAT, 0, texture_coordinates)
    with new_display_list() as display_list:
        glEnable(GL_TEXTURE_2D)
        glTexEnvi(GL_TEXTURE_ENV, GL_TEXTURE_ENV_MODE, GL_MODULATE)
        glBindTexture(GL_TEXTURE_2D, texture)
        glDrawArrays(GL_TRIANGLES, 0, len(positions))
        glBindTexture(GL_TEXTURE_2D, 0)
        glDisable(GL_TEXTURE_2D)
    glDisableClientState(GL_TEXTURE_COORD_ARRAY)
    glDisableClientState(GL_COLOR_ARRAY)
    glDisableClientState(GL_NORMAL_ARRAY)
    glDisableClientState(GL_VERTEX_ARRAY)
    return display_list


def compile_mesh(positions, normals, colors, indices):
    if mesh_storage.in_buffers:
        return MeshBuffer(positions, normals, colors, indices=indices)
    glEnableClientState(GL_VERTEX_ARRAY)
    glEnableClientState(GL_NORMAL_ARRAY)
    glEnableClientState(GL_COLOR_ARRAY)
    glVertexPointer(3, GL_FLOAT, 0, positions)
    glNormalPointer(GL_FLOAT, 0, normals)
    glColorPointer(3, GL_FLOAT, 0, colors)
    display_list = compile_display_list(glDrawElements, GL_TRIANGLES, len(indices), GL_UNSIGNED_INT, indices)
    glDisableClientState(GL_COLOR_ARRAY)
    glDisableClientState(GL_NORMAL_ARRAY)
    glDisableClientState(GL_VERTEX_ARRAY)
    return display_list
