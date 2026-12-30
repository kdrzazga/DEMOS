from lib.misc.sweets.sweet import Sweet


class Lollipop(Sweet):
    def part_name(self):
        return "lollipop"

    def resting_pitch(self):
        return -90.0

    def resting_lift(self):
        return 0.085 * self.size
