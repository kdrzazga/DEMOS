import math
import os

import numpy

from demos.WinterDemo28.christmas_bomb import ChristmasBomb
from demos.WinterDemo28.surroundings_mirror import SurroundingsMirror
from demos.WinterDemo28.tree_bomb_models import TreeBombModels
from lib.winter_demo.tree2 import Tree2
from lib.winter_demo.view_cone import ViewCone


class HugeChristmasTree:
    def __init__(self, x, z, road_spot, road_heading, hills, tree_models, height, seed=0):
        self.x = x
        self.z = z
        self.height = height
        self.crown_radius = height * 0.31
        self.bomb_radius = 0.5
        self.bomb_rows = ((0.20, 7), (0.36, 6), (0.52, 5), (0.67, 4), (0.80, 3))
        self.bomb_colors = ((0.92, 0.05, 0.08), (0.95, 0.62, 0.10), (0.08, 0.26, 0.92), (0.80, 0.10, 0.62),
                            (0.78, 0.82, 0.90))
        self.close_up_color = (1.0, 0.80, 0.10)
        self.close_up_evenness = 0.65
        self.bomb_spacing = 1.25
        self.hidden_side = -0.45
        self.mirror_distance = 70.0
        self.close_distance = 14.0
        self.reflected_distance = 75.0
        self.ride_radius = 1.6
        self.frames_between_refreshes = 3
        self.frame_count = 0
        self.faces_with_rides = set()
        self.ground_height = hills.surface_height(x, z) - 0.25
        self.tree = self._grow(tree_models, seed)
        self.towards_road = math.atan2(road_spot[0] - x, road_spot[1] - z)
        self.approach = self._approach_direction(road_heading)
        self.close_up_heights = (1.8, 4.2)
        self.models = TreeBombModels()
        self.fine_models = self.models.fine_version()
        self.mirror = SurroundingsMirror((x, self.ground_height, z), self.bomb_radius * 0.5)
        self.bombs = self._hang_bombs(tree_models)
        self.close_up_bomb = self._choose_close_up_bomb()
        self.close_up_bomb.glass_color = self.close_up_color
        self.close_up_bomb.color_evenness = self.close_up_evenness
        self.mirror.center = self.close_up_bomb.center()

    def _grow(self, tree_models, seed):
        tree = Tree2(self.x, self.z, self.ground_height, tree_models, seed=seed)
        self.variant = tree_models.display_lists.index(tree.display_list)
        tree.crown_radius, tree.height = self.crown_radius, self.height
        tree.width_scale = self.crown_radius / tree_models.crown_radii[self.variant]
        tree.height_scale = self.height / tree_models.heights[self.variant]
        return tree

    def _approach_direction(self, road_heading):
        across = math.sin(self.towards_road) - math.sin(road_heading)
        along = math.cos(self.towards_road) - math.cos(road_heading)
        reach = math.hypot(across, along)
        return across / reach, along / reach

    def _choose_close_up_bomb(self):
        lowest, highest = self.close_up_heights
        reachable = [bomb for bomb in self.bombs if lowest < bomb.center()[1] - self.ground_height < highest]
        return max(reachable, key=lambda bomb: (bomb.hang_point[0] - self.x) * math.sin(self.towards_road)
                   + (bomb.hang_point[2] - self.z) * math.cos(self.towards_road))

    def show_close_up(self, shown):
        self.close_up_bomb.models = self.fine_models if shown else self.models

    def _branch_points(self, tree_models):
        with numpy.load(os.path.join(tree_models.folder, "tree2.npz")) as arrays:
            points = arrays["vertices_%d" % self.variant][:, :3].astype(float)
        points = points * (self.tree.width_scale, self.tree.height_scale, self.tree.width_scale)
        turn = math.radians(self.tree.facing)
        x = points[:, 0] * math.cos(turn) + points[:, 2] * math.sin(turn)
        z = points[:, 2] * math.cos(turn) - points[:, 0] * math.sin(turn)
        return numpy.stack((x, points[:, 1], z), axis=1)

    def _best_tip(self, points, height, angle, half_sector, hang_height, taken):
        around = numpy.arctan2(points[:, 0], points[:, 2])
        reach = numpy.hypot(points[:, 0], points[:, 2])
        off_angle = numpy.abs((around - angle + math.pi) % math.tau - math.pi)
        candidates = numpy.flatnonzero((off_angle < half_sector) & (numpy.abs(points[:, 1] - height) < self.height * 0.05))
        candidates = candidates[numpy.argsort(-reach[candidates])][:400:10]
        best_score, best_tip = -math.inf, None
        for candidate in candidates:
            center = points[candidate] - (0.0, hang_height, 0.0)
            inside = numpy.linalg.norm(points - center, axis=1) < self.bomb_radius
            outside = inside & (reach > reach[candidate])
            crowding = sum(max(0.0, self.bomb_spacing - math.dist(points[candidate], other)) for other in taken)
            score = reach[candidate] - 0.02 * outside.sum() - 10.0 * crowding
            if score > best_score:
                best_score, best_tip = score, points[candidate]
        return best_tip

    def _hang_bombs(self, tree_models):
        models = self.models
        points = self._branch_points(tree_models)
        hang_height = models.hang_height * self.bomb_radius
        bombs, tips = [], []
        for row, (height_share, count) in enumerate(self.bomb_rows):
            for place in range(count):
                angle = math.tau * (place + 0.5 * (row % 2)) / count
                tip = self._best_tip(points, height_share * self.height + hang_height, angle, 0.6 * math.pi / count,
                                     hang_height, tips)
                tips.append(tip)
                hang_point = (self.x + tip[0], self.ground_height + tip[1], self.z + tip[2])
                color = self.bomb_colors[(row * 2 + place) % len(self.bomb_colors)]
                bombs.append(ChristmasBomb(models, hang_point, self.bomb_radius, color, facing=math.degrees(angle),
                                           seed=len(bombs), mirror=self.mirror))
        return bombs

    def update(self, dt):
        for bomb in self.bombs:
            bomb.update(dt)

    def in_view(self, view_cone):
        half_height = self.height / 2.0
        return view_cone.touches((self.x, self.ground_height + half_height, self.z), half_height + 1.0)

    def _reflected_places(self, rides):
        places = [(ride.x, ride.y + 0.7, ride.z) for ride in rides]
        return [place for place in places if math.dist(place, self.mirror.center) < self.reflected_distance]

    def reflects(self, ride):
        return any(self.mirror.sees(self.mirror.next_face, place, self.ride_radius)
                   for place in self._reflected_places([ride]))

    def _refresh_is_due(self, view_cone):
        distance = math.dist(view_cone.eye, self.mirror.center)
        self.frame_count += 1
        if distance > self.mirror_distance or not self.in_view(view_cone):
            return False
        return distance < self.close_distance or self.frame_count % self.frames_between_refreshes == 0

    def refresh_mirror(self, view_cone, rides, draw_surroundings):
        if self.mirror.complete and not self._refresh_is_due(view_cone):
            return
        places = self._reflected_places(rides)
        occupied = {face for face in range(len(self.mirror.face_views))
                    if any(self.mirror.sees(face, place, self.ride_radius) for place in places)}
        faces = sorted(occupied | self.faces_with_rides)
        self.faces_with_rides = occupied
        if faces or not self.mirror.complete:
            self.mirror.refresh(lambda: draw_surroundings(self._mirror_cone()), faces)

    def _mirror_cone(self):
        eye = self.mirror.center
        forward, _ = self.mirror.face_views[self.mirror.next_face]
        return ViewCone(eye, tuple(place + step for place, step in zip(eye, forward)), 90.0, 1.0)

    def draw_branches(self):
        self.tree.draw()

    def _faces(self, bomb, eye):
        out_x, out_z = bomb.hang_point[0] - self.x, bomb.hang_point[2] - self.z
        eye_x, eye_z = eye[0] - self.x, eye[2] - self.z
        reaches = math.hypot(out_x, out_z) * math.hypot(eye_x, eye_z)
        return out_x * eye_x + out_z * eye_z > self.hidden_side * reaches

    def draw(self, view_cone):
        if not self.in_view(view_cone):
            return
        self.draw_branches()
        for bomb in self.bombs:
            if self._faces(bomb, view_cone.eye) and view_cone.touches(bomb.center(), bomb.radius * 2.2):
                bomb.draw()
