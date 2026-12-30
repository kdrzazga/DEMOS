from lib.misc.sweets.sweet import Sweet


class ChocoBar(Sweet):
    def part_name(self):
        return "choco_bar"

    def resting_pitch(self):
        return -90.0

    def resting_lift(self):
        return 0.075 * self.size
