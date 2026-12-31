from demos.WinterDemo27.typed_text import TypedText


class ClosingWords:
    def __init__(self, greeting):
        self.pause_before_wishes = 0.3
        self.pause_before_blinking = 0.2
        self.pause_before_year = 0.2
        self.wishes = TypedText("The whole K&A+ team wishes you", 17, 25)
        self.year = TypedText("2028", 867, 585)
        self.year.letter_time = 0.25
        blinking_start = self.pause_before_wishes + self.wishes.duration() + self.pause_before_blinking
        greeting.blink_again_after(blinking_start)
        self.year_start = blinking_start + greeting.closing_blink_duration() + self.pause_before_year

    def prepare(self):
        self.wishes.prepare()
        self.year.prepare()

    def update(self, since_blink):
        self.wishes.update(since_blink - self.pause_before_wishes)
        self.year.update(since_blink - self.year_start)

    def draw(self):
        self.wishes.draw()
        self.year.draw()
