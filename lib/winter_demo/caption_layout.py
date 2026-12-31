class StompFont:
    def __init__(self):
        self.strokes = {
            "W": (((0.0, 1.0), (0.25, 0.0), (0.5, 0.6), (0.75, 0.0), (1.0, 1.0)),),
            "I": (((0.5, 1.0), (0.5, 0.0)),),
            "N": (((0.0, 0.0), (0.0, 1.0), (1.0, 0.0), (1.0, 1.0)),),
            "T": (((0.0, 1.0), (1.0, 1.0)), ((0.5, 1.0), (0.5, 0.0))),
            "E": (((1.0, 1.0), (0.0, 1.0), (0.0, 0.0), (1.0, 0.0)), ((0.0, 0.5), (0.75, 0.5))),
            "R": (((0.0, 0.0), (0.0, 1.0), (0.75, 1.0), (1.0, 0.85), (1.0, 0.65), (0.75, 0.5), (0.0, 0.5)),
                  ((0.4, 0.5), (1.0, 0.0))),
            "D": (((0.0, 0.0), (0.0, 1.0), (0.6, 1.0), (1.0, 0.75), (1.0, 0.25), (0.6, 0.0), (0.0, 0.0)),),
            "M": (((0.0, 0.0), (0.0, 1.0), (0.5, 0.4), (1.0, 1.0), (1.0, 0.0)),),
            "O": (((0.3, 0.0), (0.7, 0.0), (1.0, 0.3), (1.0, 0.7), (0.7, 1.0), (0.3, 1.0), (0.0, 0.7), (0.0, 0.3),
                   (0.3, 0.0)),),
        }


class StompedCaption:
    def __init__(self, center_x, center_z, rows=("WINTER", "DEMO")):
        self.center_x = center_x
        self.center_z = center_z
        self.rows = rows
        self.font = StompFont()
        self.letter_width = 1.4
        self.letter_height = 2.1
        self.letter_gap = 0.55
        self.row_gap = 1.1
        caption_height = len(rows) * self.letter_height + (len(rows) - 1) * self.row_gap
        self.top_z = center_z - caption_height * 0.5
        self.bottom_z = center_z + caption_height * 0.5

    def row_left(self, row_index):
        letters = len(self.rows[row_index])
        row_width = letters * self.letter_width + (letters - 1) * self.letter_gap
        return self.center_x - row_width * 0.5

    def row_right(self, row_index):
        letters = len(self.rows[row_index])
        return self.row_left(row_index) + letters * self.letter_width + (letters - 1) * self.letter_gap

    def row_baseline(self, row_index):
        return self.top_z + row_index * (self.letter_height + self.row_gap) + self.letter_height

    def polylines(self, row_index, first_letter, end_letter):
        baseline = self.row_baseline(row_index)
        result = []
        for letter_index in range(first_letter, end_letter):
            letter = self.rows[row_index][letter_index]
            left = self.row_left(row_index) + letter_index * (self.letter_width + self.letter_gap)
            for stroke in self.font.strokes[letter]:
                result.append([(left + across * self.letter_width, baseline - up * self.letter_height)
                               for across, up in stroke])
        return result
