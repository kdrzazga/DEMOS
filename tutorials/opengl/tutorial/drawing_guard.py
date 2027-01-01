from OpenGL.GL import *
from OpenGL.error import GLError


class UnfinishedDrawingError(Exception):
    pass


class DrawingGuard:
    def __init__(self):
        self.most_pending_errors = 16
        self.attribute_depth = 0
        self.matrix_depth = 0

    def __enter__(self):
        self.attribute_depth = glGetIntegerv(GL_ATTRIB_STACK_DEPTH)
        self.matrix_depth = glGetIntegerv(GL_MODELVIEW_STACK_DEPTH)
        glPushAttrib(GL_ALL_ATTRIB_BITS)
        return self

    def __exit__(self, error_type, error, traceback):
        problems = []
        if self.close_shape():
            problems.append("glBegin without glEnd")
        if glGetIntegerv(GL_LIST_INDEX):
            self.ignore_errors(glEndList)
            problems.append("glNewList without glEndList")
        glUseProgram(0)
        if self.restore_matrices():
            problems.append("glPushMatrix without glPopMatrix")
        while glGetIntegerv(GL_ATTRIB_STACK_DEPTH) > self.attribute_depth:
            glPopAttrib()
        self.forget_pending_errors()
        if error is None and problems:
            raise UnfinishedDrawingError(", ".join(problems))

    def close_shape(self):
        try:
            glEnd()
        except GLError:
            return False
        return True

    def ignore_errors(self, command):
        try:
            command()
        except GLError:
            pass

    def restore_matrices(self):
        was_deeper = False
        glMatrixMode(GL_MODELVIEW)
        while glGetIntegerv(GL_MODELVIEW_STACK_DEPTH) > self.matrix_depth:
            glPopMatrix()
            was_deeper = True
        return was_deeper

    def forget_pending_errors(self):
        for _attempt in range(self.most_pending_errors):
            if glGetError() == GL_NO_ERROR:
                return
