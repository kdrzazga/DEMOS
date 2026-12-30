import numpy

from lib.modelling.mesh_list import merge_pieces


class PieceModel:
    def __init__(self, path):
        with numpy.load(path) as arrays:
            self.arrays = {name: arrays[name] for name in arrays.files}

    def part(self, part_name, colors):
        return merge_pieces([self._colored_piece(index, colors) for index, name in enumerate(self.arrays["parts"])
                             if name == part_name])

    def _colored_piece(self, index, colors):
        def slot_color(slots):
            return numpy.array(colors[str(self.arrays[slots][index])], dtype=numpy.float32)

        positions, normals, shades, weights, second_weights = numpy.split(self.arrays["vertices_%d" % index],
                                                                          (3, 6, 7, 8), axis=1)
        blended = slot_color("slots")
        for slots, amount in (("mix_slots", weights), ("second_mix_slots", second_weights)):
            blended = blended + (slot_color(slots) - blended) * amount
        return positions, normals, numpy.clip(blended * shades, 0.0, 1.0), self.arrays["indices_%d" % index]
