from contextlib import contextmanager

from OpenGL.GL import GL_COMPILE, glEndList, glGenLists, glNewList


@contextmanager
def new_display_list():
    display_list = glGenLists(1)
    glNewList(display_list, GL_COMPILE)
    try:
        yield display_list
    finally:
        glEndList()


def compile_display_list(draw, *arguments):
    with new_display_list() as display_list:
        draw(*arguments)
    return display_list
