from lib.misc.sweets.sweet import Sweet


class CandyCane(Sweet):
    def __init__(self, size, dominating_color, support_color1, support_color2=None):
        super().__init__(size, dominating_color, support_color1, support_color2)
        self.has_light_model = False

    def part_name(self):
        return "candy_cane"

    def resting_pitch(self):
        return -90.0

    def resting_lift(self):
        return 0.05 * self.size
