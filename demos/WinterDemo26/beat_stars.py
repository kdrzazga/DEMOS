import math
from OpenGL.GL import *

from demos.WinterDemo26.vector_math import cross, dot, right_of, unit


class BeatStars:
    def __init__(self, stars, field_of_view, aspect):
        self.stars = stars
        self.half_height = math.tan(math.radians(field_of_view / 2.0))
        self.half_width = self.half_height * aspect
        self.ray_length = 0.022
        self.diagonal_share = 0.45
        self.ray_width = 1.5
        self.core_size = 4.0
        self.shine_share = 0.6
        self.most_stars = 5
        self.fewest_stars = 3
        self.star_separation = 0.35
        self.pick_reach = 0.80
        self.keep_reach = 0.90
        self.preferred_distance = 0.5
        self.brightness_preference = 0.4
        self.pick_margin = math.radians(3.0)
        self.shining_stars = []
        self.beat_number = None
        self.shine = 0.0
        self.right = (1.0, 0.0, 0.0)
        self.up = (0.0, 1.0, 0.0)
        self.forward = (0.0, 0.0, -1.0)

    def _aim_camera(self, eye, target):
        self.forward = unit(tuple(target[axis] - eye[axis] for axis in range(3)))
        self.right = right_of(self.forward)
        self.up = cross(self.right, self.forward)

    def _screen_position(self, point):
        depth = dot(point, self.forward)
        if depth <= 0.0:
            return None
        return (dot(point, self.right) / (depth * self.half_width),
                dot(point, self.up) / (depth * self.half_height))

    def _shadows(self, eye, obstacles):
        shadows = []
        for center, radius in obstacles:
            offset = tuple(center[axis] - eye[axis] for axis in range(3))
            distance = math.sqrt(dot(offset, offset))
            cover = math.asin(min(1.0, radius / distance)) if distance > 0.0 else math.pi
            shadows.append((unit(offset) if distance > 0.0 else self.forward, cover))
        return shadows

    def _visible(self, point, reach, shadows, margin):
        position = self._screen_position(point)
        if position is None or max(abs(position[0]), abs(position[1])) > reach:
            return False
        direction = unit(point)
        return all(math.acos(max(-1.0, min(1.0, dot(direction, toward)))) > cover + margin
                   for toward, cover in shadows)

    def _preference(self, star):
        point, twinkle = star
        position = self._screen_position(point)
        return abs(math.hypot(*position) - self.preferred_distance) - twinkle * self.brightness_preference

    def _apart_from_shining(self, star):
        position = self._screen_position(star[0])
        return all(math.dist(position, self._screen_position(shining[0])) >= self.star_separation
                   for shining in self.shining_stars)

    def _add_stars(self, group, wanted, shadows):
        candidates = [star for star in group if self._visible(star[0], self.pick_reach, shadows, self.pick_margin)]
        for star in sorted(candidates, key=self._preference):
            if len(self.shining_stars) >= wanted:
                return
            if self._apart_from_shining(star):
                self.shining_stars.append(star)

    def _refresh_stars(self, shadows):
        self.shining_stars = [star for star in self.shining_stars
                              if self._visible(star[0], self.keep_reach, shadows, 0.0)]
        self._add_stars(self.stars.bright_stars, self.most_stars, shadows)
        self._add_stars(self.stars.faint_stars, self.fewest_stars, shadows)

    def update(self, beat, eye, target, obstacles):
        self._aim_camera(eye, target)
        beat_number = math.floor(beat)
        if beat_number != self.beat_number:
            self.beat_number = beat_number
            self._refresh_stars(self._shadows(eye, obstacles))
        self.shine = max(0.0, 1.0 - (beat - beat_number) / self.shine_share) ** 1.5

    def _ray_tip(self, point, across, along):
        reach = self.stars.radius * self.half_height * self.ray_length * self.shine
        return tuple(point[axis] + (self.right[axis] * across + self.up[axis] * along) * reach for axis in range(3))

    def _draw_rays(self, point, brightness):
        red, green, blue = self.stars.color
        diagonal = self.diagonal_share * math.sqrt(0.5)
        glBegin(GL_LINES)
        for across, along in ((1.0, 0.0), (-1.0, 0.0), (0.0, 1.0), (0.0, -1.0),
                              (diagonal, diagonal), (-diagonal, diagonal),
                              (diagonal, -diagonal), (-diagonal, -diagonal)):
            glColor4f(red, green, blue, brightness)
            glVertex3f(*point)
            glColor4f(red, green, blue, 0.0)
            glVertex3f(*self._ray_tip(point, across, along))
        glEnd()

    def draw(self, brightness, eye):
        if not self.shining_stars or self.shine <= 0.0 or brightness <= 0.01:
            return
        glow = brightness * self.shine
        glPushAttrib(GL_ENABLE_BIT | GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT | GL_LINE_BIT
                     | GL_POINT_BIT | GL_CURRENT_BIT)
        glDisable(GL_LIGHTING)
        glDisable(GL_FOG)
        glDisable(GL_TEXTURE_2D)
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE)
        glDepthMask(GL_FALSE)
        glPushMatrix()
        glTranslatef(*eye)
        glLineWidth(self.ray_width)
        for point, _ in self.shining_stars:
            self._draw_rays(point, glow)
        glPointSize(self.core_size)
        glColor4f(*self.stars.color, glow)
        glBegin(GL_POINTS)
        for point, _ in self.shining_stars:
            glVertex3f(*point)
        glEnd()
        glPopMatrix()
        glPopAttrib()
