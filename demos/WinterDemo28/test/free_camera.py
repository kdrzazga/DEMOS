import math

import pygame
from OpenGL.GLU import gluLookAt


class FreeCamera:
    def __init__(self, target, distance):
        self.start_target = target
        self.start_distance = distance
        self.start_yaw = 20.0
        self.start_pitch = 4.0
        self.nearest = 0.9
        self.farthest = 18.0
        self.lowest_eye = 0.5
        self.steepest_pitch = 88.0
        self.drag_degrees_per_pixel = 0.3
        self.keyboard_degrees_per_second = 80.0
        self.walk_speed = 2.5
        self.fast_factor = 3.0
        self.pan_per_pixel = 0.0015
        self.wheel_zoom = 0.9
        self.keyboard_zoom_per_second = 0.35
        self.reset()

    def reset(self):
        self.yaw = self.start_yaw
        self.pitch = self.start_pitch
        self.look_at(self.start_target, self.start_distance)

    def look_at(self, target, distance):
        self.target = list(target)
        self.distance = distance

    def _turn(self, yaw_degrees, pitch_degrees):
        self.yaw += yaw_degrees
        self.pitch = max(-self.steepest_pitch, min(self.steepest_pitch, self.pitch + pitch_degrees))

    def _zoom(self, factor):
        self.distance = max(self.nearest, min(self.farthest, self.distance * factor))

    def _move(self, sideways, upward, forward):
        yaw = math.radians(self.yaw)
        self.target[0] += sideways * math.cos(yaw) - forward * math.sin(yaw)
        self.target[1] += upward
        self.target[2] += -sideways * math.sin(yaw) - forward * math.cos(yaw)

    def handle_event(self, event):
        if event.type == pygame.MOUSEWHEEL:
            self._zoom(self.wheel_zoom ** event.y)
        elif event.type == pygame.MOUSEMOTION:
            moved_x, moved_y = event.rel
            if event.buttons[0]:
                self._turn(-moved_x * self.drag_degrees_per_pixel, moved_y * self.drag_degrees_per_pixel)
            elif event.buttons[1] or event.buttons[2]:
                pan = self.pan_per_pixel * self.distance
                self._move(-moved_x * pan, moved_y * pan, 0.0)

    def update(self, delta_seconds):
        pressed = pygame.key.get_pressed()

        def pull(positive_key, negative_key):
            return float(pressed[positive_key]) - float(pressed[negative_key])

        step = self.walk_speed * delta_seconds
        if pressed[pygame.K_LSHIFT] or pressed[pygame.K_RSHIFT]:
            step *= self.fast_factor
        self._move(pull(pygame.K_d, pygame.K_a) * step, pull(pygame.K_e, pygame.K_q) * step,
                   pull(pygame.K_w, pygame.K_s) * step)
        turn = self.keyboard_degrees_per_second * delta_seconds
        self._turn(pull(pygame.K_RIGHT, pygame.K_LEFT) * turn, pull(pygame.K_UP, pygame.K_DOWN) * turn)
        self._zoom(self.keyboard_zoom_per_second ** (pull(pygame.K_PAGEUP, pygame.K_PAGEDOWN) * delta_seconds))

    def apply(self):
        yaw = math.radians(self.yaw)
        pitch = math.radians(self.pitch)
        eye_x = self.target[0] + self.distance * math.cos(pitch) * math.sin(yaw)
        eye_y = max(self.lowest_eye, self.target[1] + self.distance * math.sin(pitch))
        eye_z = self.target[2] + self.distance * math.cos(pitch) * math.cos(yaw)
        gluLookAt(eye_x, eye_y, eye_z, *self.target, 0.0, 1.0, 0.0)
