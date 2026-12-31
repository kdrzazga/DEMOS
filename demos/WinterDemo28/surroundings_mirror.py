from OpenGL.GL import *
from OpenGL.GLU import gluLookAt, gluPerspective


class SurroundingsMirror:
    def __init__(self, center, nearest):
        self.center = center
        self.nearest = nearest
        self.farthest = 200.0
        self.size = 512
        self.faces_per_refresh = 2
        self.next_face = 0
        self.complete = False
        self.face_views = (((1.0, 0.0, 0.0), (0.0, -1.0, 0.0)), ((-1.0, 0.0, 0.0), (0.0, -1.0, 0.0)),
                           ((0.0, 1.0, 0.0), (0.0, 0.0, 1.0)), ((0.0, -1.0, 0.0), (0.0, 0.0, -1.0)),
                           ((0.0, 0.0, 1.0), (0.0, -1.0, 0.0)), ((0.0, 0.0, -1.0), (0.0, -1.0, 0.0)))
        self.texture = self._create_texture()
        self.framebuffer = self._create_framebuffer()

    def _create_texture(self):
        texture = glGenTextures(1)
        glBindTexture(GL_TEXTURE_CUBE_MAP, texture)
        for face in range(len(self.face_views)):
            glTexImage2D(GL_TEXTURE_CUBE_MAP_POSITIVE_X + face, 0, GL_RGBA8, self.size, self.size, 0, GL_RGBA,
                         GL_UNSIGNED_BYTE, None)
        glTexParameteri(GL_TEXTURE_CUBE_MAP, GL_TEXTURE_MIN_FILTER, GL_LINEAR_MIPMAP_LINEAR)
        glTexParameteri(GL_TEXTURE_CUBE_MAP, GL_TEXTURE_MAG_FILTER, GL_LINEAR)
        for direction in (GL_TEXTURE_WRAP_S, GL_TEXTURE_WRAP_T, GL_TEXTURE_WRAP_R):
            glTexParameteri(GL_TEXTURE_CUBE_MAP, direction, GL_CLAMP_TO_EDGE)
        glGenerateMipmap(GL_TEXTURE_CUBE_MAP)
        glBindTexture(GL_TEXTURE_CUBE_MAP, 0)
        glEnable(GL_TEXTURE_CUBE_MAP_SEAMLESS)
        return texture

    def _create_framebuffer(self):
        previous_framebuffer = int(glGetIntegerv(GL_FRAMEBUFFER_BINDING))
        depth_buffer = glGenRenderbuffers(1)
        glBindRenderbuffer(GL_RENDERBUFFER, depth_buffer)
        glRenderbufferStorage(GL_RENDERBUFFER, GL_DEPTH_COMPONENT24, self.size, self.size)
        glBindRenderbuffer(GL_RENDERBUFFER, 0)
        framebuffer = glGenFramebuffers(1)
        glBindFramebuffer(GL_FRAMEBUFFER, framebuffer)
        glFramebufferRenderbuffer(GL_FRAMEBUFFER, GL_DEPTH_ATTACHMENT, GL_RENDERBUFFER, depth_buffer)
        self._attach_face(0)
        status = glCheckFramebufferStatus(GL_FRAMEBUFFER)
        glBindFramebuffer(GL_FRAMEBUFFER, previous_framebuffer)
        if status != GL_FRAMEBUFFER_COMPLETE:
            raise RuntimeError("Mirror framebuffer is incomplete: %s" % status)
        return framebuffer

    def _attach_face(self, face):
        glFramebufferTexture2D(GL_FRAMEBUFFER, GL_COLOR_ATTACHMENT0, GL_TEXTURE_CUBE_MAP_POSITIVE_X + face,
                               self.texture, 0)

    def _capture_face(self, face, draw_surroundings):
        self._attach_face(face)
        glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
        forward, up = self.face_views[face]
        glMatrixMode(GL_MODELVIEW)
        glLoadIdentity()
        gluLookAt(*self.center, *(position + step for position, step in zip(self.center, forward)), *up)
        draw_surroundings()

    def sees(self, face, place, radius):
        offset = tuple(end - start for start, end in zip(self.center, place))
        forward, _ = self.face_views[face]
        ahead = sum(part * along for part, along in zip(offset, forward))
        widest = max(abs(part) for part, along in zip(offset, forward) if along == 0.0)
        return widest - ahead < radius * 1.5

    def _faces_due(self, chosen_faces):
        if self.complete and chosen_faces is not None:
            return chosen_faces
        count = self.faces_per_refresh if self.complete else len(self.face_views)
        return [(self.next_face + step) % len(self.face_views) for step in range(count)]

    def refresh(self, draw_surroundings, chosen_faces=None):
        previous_framebuffer = int(glGetIntegerv(GL_FRAMEBUFFER_BINDING))
        glPushAttrib(GL_VIEWPORT_BIT)
        glMatrixMode(GL_PROJECTION)
        glPushMatrix()
        glLoadIdentity()
        gluPerspective(90.0, 1.0, self.nearest, self.farthest)
        glMatrixMode(GL_MODELVIEW)
        glPushMatrix()
        glBindFramebuffer(GL_FRAMEBUFFER, self.framebuffer)
        glViewport(0, 0, self.size, self.size)
        for face in self._faces_due(chosen_faces):
            self.next_face = face
            self._capture_face(face, draw_surroundings)
            self.next_face = (face + 1) % len(self.face_views)
        self.complete = True
        glBindFramebuffer(GL_FRAMEBUFFER, previous_framebuffer)
        glMatrixMode(GL_PROJECTION)
        glPopMatrix()
        glMatrixMode(GL_MODELVIEW)
        glPopMatrix()
        glPopAttrib()
        glBindTexture(GL_TEXTURE_CUBE_MAP, self.texture)
        glGenerateMipmap(GL_TEXTURE_CUBE_MAP)
        glBindTexture(GL_TEXTURE_CUBE_MAP, 0)
