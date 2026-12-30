from demos.WinterDemo27.typed_text import TypedText


class ClosingWords:
    def __init__(self):
        self.pause_before_wishes = 0.3
        self.pause_before_year = 0.5
        self.wishes = TypedText("The whole K&A+ team wishes you", 17, 25)
        self.year = TypedText("2028", 867, 585)
        self.year.letter_time = 0.25

    def prepare(self):
        self.wishes.prepare()
        self.year.prepare()

    def update(self, since_blink):
        typing_for = since_blink - self.pause_before_wishes
        self.wishes.update(typing_for)
        self.year.update(typing_for - self.wishes.duration() - self.pause_before_year)

    def draw(self):
        self.wishes.draw()
        self.year.draw()
