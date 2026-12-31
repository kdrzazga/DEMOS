import pygame
from OpenGL.GL import (
    GL_LINEAR, GL_RGBA, GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_TEXTURE_MIN_FILTER, GL_TEXTURE_WRAP_S,
    GL_TEXTURE_WRAP_T, GL_UNSIGNED_BYTE, glBindTexture, glGenTextures, glTexImage2D, glTexParameteri,
)


def create_texture(min_filter=GL_LINEAR, mag_filter=GL_LINEAR, wrap=None):
    texture = glGenTextures(1)
    glBindTexture(GL_TEXTURE_2D, texture)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, min_filter)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, mag_filter)
    if wrap is not None:
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, wrap)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, wrap)
    return texture


def upload_surface(surface, min_filter=GL_LINEAR, mag_filter=GL_LINEAR, wrap=None, flipped=False):
    texture = create_texture(min_filter, mag_filter, wrap)
    glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA, *surface.get_size(), 0, GL_RGBA, GL_UNSIGNED_BYTE,
                 pygame.image.tobytes(surface, "RGBA", flipped))
    return texture
