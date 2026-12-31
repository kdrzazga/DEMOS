from lib.animals.penguin import Penguin


def hatless_penguin_pair(x=0.0, z=0.0):
    tall_thin = Penguin(x, 0.0, z, height=0.95, beak_size=0.6, obesity=0.75)
    short_fat = Penguin(x, 0.0, z, height=0.6, beak_size=0.6, obesity=1.5)
    return tall_thin, short_fat
