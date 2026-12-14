from lib.urban.road import Road


class RoadJoiner:
    def __init__(self, city, extra_obstacles=()):
        self.city = city
        self.line_step = 0.1
        self.touch_tolerance = 0.01
        self.house_gap = 0.4
        self.joined_roads = []
        self.obstacles = self._building_outlines() + list(extra_obstacles)

    def _building_outlines(self):
        outlines = []
        for town in self.city.towns:
            for quarter in town.quarters:
                for index, house in enumerate(quarter.houses):
                    if index in quarter.hidden:
                        continue
                    center_x = town.x + quarter.x + house.x
                    center_z = town.z + quarter.z + house.z
                    outlines.append((center_x - house.width / 2.0, center_x + house.width / 2.0,
                                     center_z - house.depth / 2.0, center_z + house.depth / 2.0))
        return outlines

    def join(self):
        for column in range(self.city.columns):
            self._join_line([self.city.town_at(row, column) for row in range(self.city.rows)], True)
        for row in range(self.city.rows):
            self._join_line([self.city.town_at(row, column) for column in range(self.city.columns)], False)
        self._remove_stubs()
        for patch in list(self.joined_roads):
            self._extend(patch)

    def _remove_stubs(self):
        kept = [road for _, road in self.joined_roads]
        for town in self.city.towns:
            town.roads = tuple(road for road in town.roads if road in kept)

    def _parallel_outlines(self, patch, northward):
        outlines = []
        for other in self.joined_roads:
            if other is patch or other[1].facing != patch[1].facing:
                continue
            line, start, end = self._placement(other, northward)
            half_width = other[1].width / 2.0
            outlines.append((line - half_width, line + half_width, start, end) if northward
                            else (start, end, line - half_width, line + half_width))
        return outlines

    def _extend(self, patch):
        town, road = patch
        northward = road.facing == 0.0
        line, start, end = self._placement(patch, northward)
        middle = (start + end) / 2.0
        edge = (self.city.depth if northward else self.city.width) / 2.0
        obstacles = self.obstacles + self._parallel_outlines(patch, northward)
        for free_start, free_end in self._free_stretches(line, road.width, northward, obstacles):
            if free_start <= middle <= free_end:
                start = min(start, free_start if free_start <= -edge else free_start + self.house_gap)
                end = max(end, free_end if free_end >= edge else free_end - self.house_gap)
        self.joined_roads.remove(patch)
        town.roads = tuple(other for other in town.roads if other is not road)
        self._lay_road(patch, line, start, end, northward)

    def _join_line(self, towns, northward):
        facing = 0.0 if northward else 90.0
        patches = [(town, road) for town in towns if town is not None
                   for road in town.roads if road.facing == facing]
        while True:
            line, joined = self._longest_straight(patches, northward)
            if len(joined) < 2:
                return
            patches = [patch for patch in patches if patch not in joined]
            self._replace(joined, line, northward)

    def _placement(self, patch, northward):
        town, road = patch
        center_x = town.x + road.x
        center_z = town.z + road.z
        line, middle = (center_x, center_z) if northward else (center_z, center_x)
        return line, middle - road.length / 2.0, middle + road.length / 2.0

    def _longest_straight(self, patches, northward):
        best_rank = (0, 0.0)
        best_line = 0.0
        best_joined = []
        if len(patches) < 2:
            return best_line, best_joined
        lines = [self._placement(patch, northward)[0] for patch in patches]
        steps = round((max(lines) - min(lines)) / self.line_step)
        for line in sorted(set(lines + [min(lines) + step * self.line_step for step in range(steps + 1)])):
            for start, end in self._free_stretches(line, patches[0][1].width, northward, self.obstacles):
                joined = [patch for patch in patches
                          if self._placement(patch, northward)[1] >= start - self.touch_tolerance
                          and self._placement(patch, northward)[2] <= end + self.touch_tolerance]
                shifts = sum(abs(self._placement(patch, northward)[0] - line) for patch in joined)
                if (len(joined), -shifts) > best_rank:
                    best_rank = (len(joined), -shifts)
                    best_line = line
                    best_joined = joined
        return best_line, best_joined

    def _free_stretches(self, line, width, northward, obstacles):
        blocked = []
        for left, right, near, far in obstacles:
            side_start, side_end, start, end = ((left, right, near, far) if northward
                                                else (near, far, left, right))
            if (side_start < line + width / 2.0 - self.touch_tolerance
                    and side_end > line - width / 2.0 + self.touch_tolerance):
                blocked.append((start, end))
        reach = (self.city.depth if northward else self.city.width) / 2.0
        stretches = []
        cursor = -reach
        for start, end in sorted(blocked):
            if start > cursor:
                stretches.append((cursor, start))
            cursor = max(cursor, end)
        if cursor < reach:
            stretches.append((cursor, reach))
        return stretches

    def _replace(self, joined, line, northward):
        placements = [self._placement(patch, northward) for patch in joined]
        start = min(placement[1] for placement in placements)
        end = max(placement[2] for placement in placements)
        for town, road in joined:
            town.roads = tuple(other for other in town.roads if other is not road)
        self._lay_road(joined[0], line, start, end, northward)

    def _lay_road(self, patch, line, start, end, northward):
        host, pattern = patch
        middle = (start + end) / 2.0
        center_x, center_z = (line, middle) if northward else (middle, line)
        straight_road = Road(center_x - host.x, pattern.y, center_z - host.z, end - start, pattern.width,
                             facing=pattern.facing, marking=pattern.marking)
        host.roads += (straight_road,)
        self.joined_roads.append((host, straight_road))
