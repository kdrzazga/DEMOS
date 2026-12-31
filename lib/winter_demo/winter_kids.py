from lib.people.cloth import HerringboneCloth, NordicCloth


def winter_kid_looks():
    return (dict(coat_color=(0.80, 0.16, 0.14), trouser_color=(0.16, 0.22, 0.45),
                 cap_color=(0.95, 0.80, 0.20), mitten_color=(0.20, 0.55, 0.25), build=0.8, seed=1,
                 cloth=NordicCloth((0.96, 0.95, 0.91)), egg_head=1.0),
            dict(coat_color=(0.46, 0.37, 0.28), trouser_color=(0.25, 0.25, 0.28),
                 cap_color=(0.85, 0.20, 0.45), mitten_color=(0.90, 0.85, 0.30), build=1.0, seed=2,
                 coat_style="duffle", cloth=HerringboneCloth()),
            dict(coat_color=(0.82, 0.16, 0.62), trouser_color=(0.45, 0.20, 0.18),
                 cap_color=(0.20, 0.30, 0.70), mitten_color=(0.85, 0.30, 0.15), build=1.35,
                 size=1.1, seed=3, hair_color=(0.74, 0.22, 0.07), freckles=True))
