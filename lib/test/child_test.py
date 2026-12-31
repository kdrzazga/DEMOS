import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))

from lib.model_viewer import ModelViewer
from lib.people.child import Child
from lib.people.child_pose import release_pose, scooping_snow_pose, standing_pose, wind_up_pose


class ChildTest(ModelViewer):
    def __init__(self):
        super().__init__("Child Test")
        self.ground_color = (0.82, 0.86, 0.92)
        self.ground_size = 12.0
        self.orbit_speed = 0.25
        self.orbit_radius = 4.0
        self.orbit_height = 1.4
        self.look_at = (0.0, 0.6, 0.0)
        self.pose_hold = 1.2
        self.pose_blend = 0.6
        self.pose_cycle = (standing_pose(), scooping_snow_pose(), standing_pose(),
                           wind_up_pose("right"), release_pose("right"))

    def build(self):
        self.children = (Child(-1.1, 0.0, 0.0, coat_color=(0.80, 0.16, 0.14), trouser_color=(0.16, 0.22, 0.45),
                               cap_color=(0.95, 0.80, 0.20), mitten_color=(0.20, 0.55, 0.25), build=0.8, seed=1),
                         Child(0.0, 0.0, 0.0, coat_color=(0.18, 0.42, 0.78), trouser_color=(0.25, 0.25, 0.28),
                               cap_color=(0.85, 0.20, 0.45), mitten_color=(0.90, 0.85, 0.30), build=1.0, seed=2),
                         Child(1.1, 0.0, 0.0, coat_color=(0.25, 0.60, 0.30), trouser_color=(0.45, 0.20, 0.18),
                               cap_color=(0.20, 0.30, 0.70), mitten_color=(0.85, 0.30, 0.15), build=1.35,
                               size=1.1, seed=3))

    def _current_pose(self):
        step_length = self.pose_hold + self.pose_blend
        step_index = int(self.elapsed / step_length)
        within_step = self.elapsed - step_index * step_length
        current = self.pose_cycle[step_index % len(self.pose_cycle)]
        following = self.pose_cycle[(step_index + 1) % len(self.pose_cycle)]
        progress = max(0.0, (within_step - self.pose_hold) / self.pose_blend)
        return current.blend(following, progress * progress * (3.0 - 2.0 * progress))

    def update(self, delta_seconds):
        pose = self._current_pose()
        for child in self.children:
            child.pose = pose
            child.update(delta_seconds)

    def draw(self):
        for child in self.children:
            child.draw()


if __name__ == "__main__":
    ChildTest().run()
