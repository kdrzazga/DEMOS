import random

from lib.winter_demo.snowman2 import Snowman2, Snowman2Models


class SnowmanArray:
    def __init__(self, seed=10):
        self.group_size = 10
        self.scale = 0.5
        self.sink = 0.6
        self.height_spread = 0.2
        self.two_ball_snowmen = (2, 7)
        self.hatless_snowmen = (0, 4, 8)
        self.hat_band_colors = {6: (0.78, 0.12, 0.14)}
        self.noseless_tallest_count = 2
        self.random_generator = random.Random(seed)
        self.models = Snowman2Models()

    def _build(self, index, x, z, facing, surface_height):
        place = index % self.group_size
        scale = self.scale * self.random_generator.uniform(1.0 - self.height_spread, 1.0 + self.height_spread)
        return Snowman2(x, z, surface_height(x, z) - self.sink * scale, self.models, scale=scale, facing=facing,
                        ball_count=2 if place in self.two_ball_snowmen else 3,
                        with_hat=place not in self.hatless_snowmen, seed=index,
                        band_color=self.hat_band_colors.get(place))

    def create(self, spots, surface_height):
        snowmen = [self._build(index, x, z, facing, surface_height) for index, (x, z, facing) in enumerate(spots)]
        for start in range(0, len(snowmen), self.group_size):
            group = snowmen[start:start + self.group_size]
            for snowman in sorted(group, key=Snowman2.height, reverse=True)[:self.noseless_tallest_count]:
                snowman.with_nose = False
        return snowmen
