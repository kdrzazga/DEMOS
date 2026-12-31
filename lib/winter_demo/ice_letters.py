import math
import random

from OpenGL.GL import *

from lib.winter_demo.vector_math import cross, dot, lerp, unit
from lib.display_list import compile_display_list, new_display_list


class BarRing:
    def __init__(self, point, offset):
        self.point = point
        self.offset = offset

    def at(self, across, height):
        return (self.point[0] + self.offset[0] * across, height, self.point[1] + self.offset[1] * across)


class IceBar:
    def __init__(self, points, closed, profile, miter_limit):
        self.points = points
        self.closed = closed
        self.profile = profile
        self.rings = [BarRing(point, self._miter_offset(index, miter_limit)) for index, point in enumerate(points)]

    def segment_indices(self):
        count = len(self.points)
        return [(index, (index + 1) % count) for index in range(count if self.closed else count - 1)]

    def segment_direction(self, start_index, end_index):
        start, end = self.points[start_index], self.points[end_index]
        length = math.dist(start, end)
        return (end[0] - start[0]) / length, (end[1] - start[1]) / length

    def segment_length(self, start_index, end_index):
        return math.dist(self.points[start_index], self.points[end_index])

    def _neighbour_directions(self, index):
        count = len(self.points)
        incoming = None
        outgoing = None
        if index > 0 or self.closed:
            incoming = self.segment_direction((index - 1) % count, index)
        if index < count - 1 or self.closed:
            outgoing = self.segment_direction(index, (index + 1) % count)
        return incoming or outgoing, outgoing or incoming

    def _miter_offset(self, index, miter_limit):
        incoming, outgoing = self._neighbour_directions(index)
        incoming_side = side_of(incoming)
        outgoing_side = side_of(outgoing)
        miter_x = incoming_side[0] + outgoing_side[0]
        miter_z = incoming_side[1] + outgoing_side[1]
        miter_length = math.hypot(miter_x, miter_z)
        if miter_length < 1e-6:
            return outgoing_side
        miter = (miter_x / miter_length, miter_z / miter_length)
        stretch = min(miter_limit, 1.0 / max(1e-6, miter[0] * outgoing_side[0] + miter[1] * outgoing_side[1]))
        return miter[0] * stretch, miter[1] * stretch


def side_of(direction):
    return -direction[1], direction[0]


def face_normal(profile_start, profile_end, side):
    across_step = profile_end[0] - profile_start[0]
    height_step = profile_end[1] - profile_start[1]
    length = math.hypot(across_step, height_step)
    normal_across = -height_step / length
    normal_up = across_step / length
    return side[0] * normal_across, normal_up, side[1] * normal_across


def emit_facing_triangle(corners, normal):
    winding = cross(tuple(b - a for a, b in zip(corners[0], corners[1])),
                    tuple(b - a for a, b in zip(corners[0], corners[2])))
    ordered = corners if dot(winding, normal) >= 0.0 else corners[::-1]
    glNormal3f(*normal)
    for corner in ordered:
        glVertex3f(*corner)


def emit_facing_polygon(corners, normal):
    for fan_index in range(1, len(corners) - 1):
        emit_facing_triangle([corners[0], corners[fan_index], corners[fan_index + 1]], normal)


class IceLetter:
    def __init__(self, character, font, letter_width, letter_height, seed=0):
        self.character = character
        self.letter_width = letter_width
        self.letter_height = letter_height
        self.bar_width = 0.34
        self.bar_height = 0.32
        self.chamfer = 0.045
        self.end_extension = 0.14
        self.miter_limit = 2.0
        self.core_inset = 0.5
        self.core_top = 0.6
        self.piece_length = 0.1
        self.shell_color = (0.30, 0.60, 0.95, 0.55)
        self.core_color = (0.50, 0.74, 1.0)
        self.shell_specular = (0.95, 0.98, 1.0, 1.0)
        self.shell_shininess = 80.0
        self.rim_color = (0.75, 0.90, 1.0, 0.75)
        self.crack_color = (0.90, 0.97, 1.0, 0.92)
        self.crack_glow_color = (0.60, 0.85, 1.0, 0.30)
        self.fracture_color = (0.80, 0.92, 1.0, 0.24)
        self.rim_width = 1.3
        self.crack_width = 1.5
        self.crack_glow_width = 4.0
        self.cracks_per_meter = 2.4
        self.crack_steps = 7
        self.crack_drift = 0.03
        self.crack_side_reach = (0.35, 1.0)
        self.crack_fracture_depth = (0.25, 0.45)
        self.partial_crack_chance = 0.3
        self.branch_chance = 0.55
        self.branch_length = (0.08, 0.22)
        self.crack_lift = 0.004
        self.joint_margin = 0.08
        self.random_generator = random.Random(seed)
        half_width = self.bar_width * 0.5
        top = self.bar_height
        self.shell_profile = ((-half_width, 0.0), (-half_width, top - self.chamfer),
                              (-half_width + self.chamfer, top), (half_width - self.chamfer, top),
                              (half_width, top - self.chamfer), (half_width, 0.0))
        core_half_width = half_width * self.core_inset
        core_top = top * self.core_top
        self.core_profile = ((-core_half_width, 0.0), (-core_half_width, core_top),
                             (core_half_width, core_top), (core_half_width, 0.0))
        self.shell_bars = []
        self.core_bars = []
        for stroke in font.strokes[character]:
            points, closed = self._local_points(stroke)
            self.core_bars.append(IceBar(points, closed, self.core_profile, self.miter_limit))
            if not closed:
                points = self._extended(points)
            self.shell_bars.append(IceBar(points, closed, self.shell_profile, self.miter_limit))
        self.cracks = []
        self.fractures = []
        for bar in self.shell_bars:
            self._crack_bar(bar)
        self.display_list = None

    def _local_points(self, stroke):
        points = [((across - 0.5) * self.letter_width, (0.5 - up) * self.letter_height) for across, up in stroke]
        closed = len(points) > 2 and math.dist(points[0], points[-1]) < 1e-6
        if closed:
            points = points[:-1]
        return points, closed

    def _extended(self, points):
        def pushed(end, inner):
            length = math.dist(end, inner)
            return (end[0] + (end[0] - inner[0]) / length * self.end_extension,
                    end[1] + (end[1] - inner[1]) / length * self.end_extension)
        return [pushed(points[0], points[1])] + points[1:-1] + [pushed(points[-1], points[-2])]

    def _surface_point(self, bar, start_index, end_index, along, across, height):
        return lerp(bar.rings[start_index].at(across, height), bar.rings[end_index].at(across, height), along)

    def _top_point(self, bar, segment, along, across_fraction):
        flat_half_width = self.bar_width * 0.5 - self.chamfer
        position = self._surface_point(bar, *segment, along, across_fraction * flat_half_width, self.bar_height)
        return position, (0.0, 1.0, 0.0)

    def _edge_point(self, bar, segment, along, side_sign):
        side = side_of(bar.segment_direction(*segment))
        across = side_sign * (self.bar_width * 0.5 - self.chamfer * 0.5)
        position = self._surface_point(bar, *segment, along, across, self.bar_height - self.chamfer * 0.5)
        return position, unit((side[0] * side_sign, 1.0, side[1] * side_sign))

    def _side_point(self, bar, segment, along, side_sign, depth_fraction):
        side = side_of(bar.segment_direction(*segment))
        height = (self.bar_height - self.chamfer) * (1.0 - depth_fraction)
        position = self._surface_point(bar, *segment, along, side_sign * self.bar_width * 0.5, height)
        return position, (side[0] * side_sign, 0.0, side[1] * side_sign)

    def _drifted(self, along, segment_length):
        drifted = along + self.random_generator.gauss(0.0, self.crack_drift) / segment_length
        return min(0.98, max(0.02, drifted))

    def _crack_bar(self, bar):
        for segment in bar.segment_indices():
            length = bar.segment_length(*segment)
            margin = min(0.45, self.joint_margin / length)
            expected = length * self.cracks_per_meter * self.random_generator.uniform(0.6, 1.4)
            count = max(1 if length > 0.3 else 0, round(expected))
            for _ in range(count):
                self._crack_across(bar, segment, length, self.random_generator.uniform(margin, 1.0 - margin))

    def _crack_across(self, bar, segment, length, along):
        rng = self.random_generator
        start_sign = rng.choice((-1.0, 1.0))
        end_fraction = 1.0
        if rng.random() < self.partial_crack_chance:
            end_fraction = rng.uniform(-0.2, 0.5)
        top_path = []
        for step in range(self.crack_steps + 1):
            progress = step / self.crack_steps
            across_fraction = start_sign * (-1.0 + (1.0 + end_fraction) * progress)
            if 0 < step < self.crack_steps:
                along = self._drifted(along, length)
                across_fraction += rng.uniform(-0.08, 0.08)
            top_path.append((along, across_fraction))
        crack = [self._edge_point(bar, segment, top_path[0][0], -start_sign)]
        crack += [self._top_point(bar, segment, along_here, across_here) for along_here, across_here in top_path]
        if end_fraction >= 1.0:
            crack.append(self._edge_point(bar, segment, top_path[-1][0], start_sign))
            self.cracks.append(self._down_side(bar, segment, length, top_path[-1][0], start_sign, crack[-1]))
        self.cracks.append(self._down_side(bar, segment, length, top_path[0][0], -start_sign, crack[0]))
        self.cracks.append(crack)
        self.fractures.append([position for position, _ in crack])
        if rng.random() < self.branch_chance:
            self.cracks.append(self._branch(bar, segment, length, top_path[rng.randrange(2, self.crack_steps - 1)]))

    def _down_side(self, bar, segment, length, along, side_sign, edge):
        reach = self.random_generator.uniform(*self.crack_side_reach)
        steps = 4
        path = [edge]
        for step in range(1, steps + 1):
            along = self._drifted(along, length)
            path.append(self._side_point(bar, segment, along, side_sign, reach * step / steps))
        return path

    def _branch(self, bar, segment, length, start):
        rng = self.random_generator
        along, across_fraction = start
        reach = rng.uniform(*self.branch_length) / length
        heading = rng.choice((-1.0, 1.0))
        steps = 3
        path = [self._top_point(bar, segment, along, across_fraction)]
        for _ in range(steps):
            along = min(0.98, max(0.02, along + heading * reach / steps))
            across_fraction = max(-0.95, min(0.95, across_fraction + rng.uniform(-0.25, 0.25)))
            path.append(self._top_point(bar, segment, along, across_fraction))
        return path

    def _emit_bar_faces(self, bar):
        for start_index, end_index in bar.segment_indices():
            side = side_of(bar.segment_direction(start_index, end_index))
            pieces = max(1, math.ceil(bar.segment_length(start_index, end_index) / self.piece_length))
            start_ring, end_ring = bar.rings[start_index], bar.rings[end_index]
            for profile_start, profile_end in zip(bar.profile, bar.profile[1:]):
                normal = face_normal(profile_start, profile_end, side)
                for piece in range(pieces):
                    near, far = piece / pieces, (piece + 1) / pieces
                    corners = [lerp(start_ring.at(*profile_start), end_ring.at(*profile_start), near),
                               lerp(start_ring.at(*profile_end), end_ring.at(*profile_end), near),
                               lerp(start_ring.at(*profile_end), end_ring.at(*profile_end), far),
                               lerp(start_ring.at(*profile_start), end_ring.at(*profile_start), far)]
                    emit_facing_polygon(corners, normal)
        if not bar.closed:
            self._emit_cap(bar, 0, bar.segment_direction(1, 0))
            self._emit_cap(bar, len(bar.points) - 1, bar.segment_direction(len(bar.points) - 2, len(bar.points) - 1))

    def _emit_cap(self, bar, index, outward):
        corners = [bar.rings[index].at(*corner) for corner in bar.profile]
        emit_facing_polygon(corners, (outward[0], 0.0, outward[1]))

    def _emit_lines(self, paths):
        for path in paths:
            glBegin(GL_LINE_STRIP)
            for position, normal in path:
                glVertex3f(*(position[axis] + normal[axis] * self.crack_lift for axis in range(3)))
            glEnd()

    def _emit_fractures(self):
        rng = random.Random(len(self.fractures))
        for fracture in self.fractures:
            depth = self.bar_height * rng.uniform(*self.crack_fracture_depth)
            glBegin(GL_QUAD_STRIP)
            for position in fracture:
                glVertex3f(*position)
                glVertex3f(position[0], position[1] - depth, position[2])
            glEnd()

    def _rims(self):
        rims = []
        for bar in self.shell_bars:
            for start_index, end_index in bar.segment_indices():
                side = side_of(bar.segment_direction(start_index, end_index))
                for corner_index in range(1, len(bar.profile) - 1):
                    across, height = bar.profile[corner_index]
                    side_sign = 1.0 if across > 0.0 else -1.0
                    normal = unit((side[0] * side_sign, 1.0, side[1] * side_sign))
                    rims.append([(bar.rings[start_index].at(across, height), normal),
                                 (bar.rings[end_index].at(across, height), normal)])
        return rims

    def _compile(self):
        shell_list = compile_display_list(self._emit_solid, self.shell_bars)
        with new_display_list() as self.display_list:
            glPushAttrib(GL_ENABLE_BIT | GL_DEPTH_BUFFER_BIT | GL_COLOR_BUFFER_BIT | GL_LINE_BIT | GL_POLYGON_BIT
                         | GL_LIGHTING_BIT | GL_CURRENT_BIT)
            glEnable(GL_LIGHTING)
            glEnable(GL_COLOR_MATERIAL)
            glColorMaterial(GL_FRONT_AND_BACK, GL_AMBIENT_AND_DIFFUSE)
            glDisable(GL_BLEND)
            glEnable(GL_CULL_FACE)
            glCullFace(GL_BACK)
            glColor3f(*self.core_color)
            self._emit_solid(self.core_bars)
            glDisable(GL_LIGHTING)
            glDisable(GL_CULL_FACE)
            glEnable(GL_BLEND)
            glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
            glDepthMask(GL_FALSE)
            glColor4f(*self.fracture_color)
            self._emit_fractures()
            glEnable(GL_LIGHTING)
            glEnable(GL_CULL_FACE)
            glMaterialfv(GL_FRONT_AND_BACK, GL_SPECULAR, self.shell_specular)
            glMaterialf(GL_FRONT_AND_BACK, GL_SHININESS, self.shell_shininess)
            glLightModeli(GL_LIGHT_MODEL_COLOR_CONTROL, GL_SEPARATE_SPECULAR_COLOR)
            glColor4f(*self.shell_color)
            glCallList(shell_list)
            glColorMask(GL_FALSE, GL_FALSE, GL_FALSE, GL_FALSE)
            glDepthMask(GL_TRUE)
            glCallList(shell_list)
            glColorMask(GL_TRUE, GL_TRUE, GL_TRUE, GL_TRUE)
            glDepthMask(GL_FALSE)
            glDisable(GL_LIGHTING)
            glDisable(GL_CULL_FACE)
            glLineWidth(self.rim_width)
            glColor4f(*self.rim_color)
            self._emit_lines(self._rims())
            glLineWidth(self.crack_glow_width)
            glColor4f(*self.crack_glow_color)
            self._emit_lines(self.cracks)
            glLineWidth(self.crack_width)
            glColor4f(*self.crack_color)
            self._emit_lines(self.cracks)
            glPopAttrib()

    def _emit_solid(self, bars):
        glBegin(GL_TRIANGLES)
        for bar in bars:
            self._emit_bar_faces(bar)
        glEnd()

    def draw(self):
        if self.display_list is None:
            self._compile()
        glCallList(self.display_list)
