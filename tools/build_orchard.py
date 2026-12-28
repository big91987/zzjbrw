"""Lado's west hillside. A disused rail tanker feeds three orchard terraces.

Each tread meets the cut in the playable terrain. Local +X points north
along a contour and -Z goes up the stepped hillside, towards the sea.
"""

from math import cos, pi, sin, tau
from random import Random

from architecture import pipe
from caravan import turned as vessel
from fittings import bolts, pressure_gauge, ring, wheel_valve
from inn_yard import watering_can
from letterpress import box_label
from mesh_parts import assembly, beam, box, loft, palette, panel, tube, turned
from town_materials import save

palette(seedbed="ab996e", fieldstone="cbab8a", pale_stone="edd1a5", dark_stone="9f907c")
RISE = 2.538
FLIGHT = (5.495, -3.716, -10.269)
BAY = 7.5
RAND = Random(83451)


def rock(x0, x1, low, high, depth):
    """Taper a facing stone and break its four exposed corners."""
    shoulder = RAND.uniform(0.027, 0.096)
    a = RAND.uniform(-0.024, 0.028)
    z = RAND.uniform(-0.04, 0.043)
    outline = [
        (x0, low + shoulder),
        (x0 + shoulder, low),
        (x1 - shoulder, low + a),
        (x1, low + a + shoulder),
        (x1, high - shoulder),
        (x1 - shoulder, high),
        (x0 + shoulder, high - a),
        (x0, high - a - shoulder),
    ]
    rings = []
    for offset, falloff in ((-0.47, 0), (z + depth - 0.048, 0.011), (z + depth, 0.039)):
        ring = []
        for x, y in outline:
            inset = falloff * RAND.uniform(0.42, 1.48)
            ring.append(
                (
                    x + inset * (1 if x < (x0 + x1) * 0.5 else -1),
                    y + inset * (1 if y < (low + high) * 0.5 else -1),
                    offset - 0.084 * y + RAND.uniform(-0.019, 0.019),
                )
            )
        rings.append(ring)
    loft(
        RAND.choice(
            ["fieldstone", "fieldstone", "pale_stone", "fieldstone", "dark_stone"]
        ),
        rings,
    )


def retaining_wall(left, right):
    length = right - left
    center = (right + left) * 0.5
    # Soil fills the wedge above the sloping heightfield. A short flat
    # crest lets a real capsule walk out of the stair onto the planted row.
    box(
        "seedbed", (center, RISE * 0.5 - 0.074, -1.365), (length, RISE + 0.12, 2.409), 0
    )
    box(
        "dark_stone",
        (center, RISE * 0.5 - 0.148, -0.138),
        (length, RISE + 0.083, 0.517),
        0,
    )
    beds = (-0.18, 0.291, 0.569, 0.975, 1.219, 1.629, 1.917, 2.317)
    for row, (low, high) in enumerate(zip(beds, beds[1:])):
        x = left
        while x < right:
            run = RAND.uniform(0.434, 0.971) * (1.24 if row == 0 else 1)
            if x + run + 0.357 > right:
                run = right - x
            rock(
                x + 0.006,
                x + run - 0.005,
                low + 0.005,
                high - 0.003,
                RAND.uniform(0.163, 0.359),
            )
            x += run
    span = length / round(length / 0.982)
    for i in range(round(length / 0.982)):
        box(
            RAND.choice(["pale_stone", "fieldstone"]),
            (left + (i + 0.5) * span, RISE - 0.115, -0.221),
            (span - 0.012, 0.219, 0.812),
            0.028,
            yaw=RAND.uniform(-0.021, 0.019),
            roll=RAND.uniform(-0.017, 0.017),
        )


def climbing_path():
    # From z=1.625 to z=-2.5. The lip of the last tread reaches the
    # level platform just before the last terrain triangle.
    run = 4.125
    count = 15
    depth = run / count
    for i in range(count):
        y = (i + 1) * RISE / count
        x = (i + 0.5) * depth
        box(
            "pale_stone" if i % 4 else "fieldstone",
            (x, (y - 0.077) * 0.5, 0),
            (depth + 0.012, y + 0.077, 1.958),
            0.007,
        )
        box("slab", (x - 0.029, y - 0.034, 0), (depth + 0.043, 0.068, 1.984), 0.011)
        for s in (-1, 1):
            box(
                "fieldstone",
                (x, y - 0.033, 0.914 * s),
                (depth + 0.017, 0.203, 0.173),
                0.014,
            )
    for side in [-0.91, 0.91]:
        beam("iron", (-0.138, 0.878), (run + 0.147, RISE + 1.041), 0.06, 0.057, side)
        for i in [0, 5, 10, 15]:
            h = (i + 0.29) * RISE / count
            x = (i + 0.14) * depth
            tube("frame", (x, h, side), (x, h + 0.913, side), 0.031, n=9)
            tube("zinc", (x, h + 0.076, side), (x, h + 0.171, side), 0.063, 0.041, n=9)


def orchard_rails(left, right, y, z):
    count = round((right - left) / 2.392)
    step = (right - left) / count
    for i in range(count + 1):
        x = left + i * step
        height = RAND.uniform(0.966, 1.28)
        lean = RAND.uniform(-0.132, 0.115)
        tube("timber", (x, y - 0.175, z), (x + lean, y + height, z), 0.092, 0.057, n=8)
        if i:
            for j in [0, 1]:
                if j == 1 and RAND.random() < 0.137:
                    continue
                h = 0.39 + 0.487 * j
                beam(
                    RAND.choice(["plank", "timber", "boards"]),
                    (x - step - 0.087, y + h + 0.037),
                    (x + 0.064, y + h + RAND.uniform(-0.122, 0.082)),
                    0.127,
                    0.046,
                    z + 0.071 + (i % 2) * 0.043,
                )
                for u in [x - step + 0.031, x - 0.039]:
                    tube(
                        "rebar",
                        (u, y + h, z + 0.077),
                        (u, y + h, z + 0.149),
                        0.012,
                        n=6,
                    )
        if i % 4 == 0:
            tube(
                "timber",
                (x, y + 0.819, z),
                (x + 0.082, y - 0.143, z - 1.066),
                0.044,
                0.063,
                7,
            )


def cuts():
    for level, stair in enumerate(FLIGHT):
        with assembly((0, level * RISE, -level * BAY)):
            retaining_wall(-15.616, stair - 0.981)
            retaining_wall(stair + 0.981, 15.616)
            with assembly((stair, 0, 1.625), yaw=pi / 2):
                climbing_path()
            if level == 0:
                orchard_rails(-15.14, -7.291, RISE, -0.724)
                orchard_rails(7.179, 15.12, RISE, -0.724)
            if level == 2:
                orchard_rails(-8.394, 2.924, RISE, -0.883)
                orchard_rails(6.5, 15.361, RISE, -0.716)
            for edge in [-15.003, 15.117]:
                with assembly((edge, RISE, -0.732), yaw=pi / 2):
                    orchard_rails(0, 6.12, 0, 0)
    save("orchard_steps")


def water_bowser():
    """An axle-less water bowser has been chocked onto railway sleepers."""
    for z in (-1.246, 1.246):
        for x in (-0.587, 0.587):
            box("spall", (x, 0.178, z), (0.777, 0.399, 0.841), 0.03)
            box("timber", (x, 0.401, z), (0.873, 0.119, 0.969), 0.015)
            box("iron", (x, 0.529, z), (0.267, 0.157, 1.041))
        box("frame", (0, 0.751, z), (2.496, 0.36, 0.219), 0.029)
        for side in (-1, 1):
            box(
                "iron",
                (0.929 * side, 1.074, z),
                (0.214, 0.679, 0.218),
                roll=-side * 0.432,
            )
            tube(
                "frame",
                (side * 0.881, 0.834, z - 0.124),
                (side * 0.881, 0.834, z + 0.124),
                0.089,
                n=12,
            )
    # Bowed heads, a welded belly seam, saddles, a repaired split, manway.
    with assembly((0, 1.885, 0)):
        profile = [
            (-2.05, 0.107),
            (-2.0, 0.542),
            (-1.882, 0.881),
            (-1.768, 1.044),
            (-1.545, 1.094),
            (1.601, 1.094),
            (1.766, 1.056),
            (1.968, 0.745),
            (2.047, 0.319),
            (2.053, 0.146),
        ]
        loft(
            "teal",
            [
                [(r * cos(i * tau / 44), r * sin(i * tau / 44), z) for i in range(44)]
                for z, r in profile
            ],
            True,
        )
        for at, metal in [
            (-1.431, "iron"),
            (-0.699, "rust"),
            (0.116, "milk"),
            (0.997, "rust"),
            (1.532, "iron"),
        ]:
            turned(
                metal,
                [
                    (at - 0.045, 1.083),
                    (at - 0.038, 1.114),
                    (at + 0.038, 1.114),
                    (at + 0.045, 1.083),
                ],
                44,
            )
        for s in (-1, 1):
            box(
                "frame",
                (s * 1.077, -0.281, 0),
                (0.094, 0.138, 3.477),
                0.016,
                tilt=0.013 * s,
            )
            pipe(
                [
                    (s * 1.08, -0.462, 1.597),
                    (s * 1.17, -0.457, 1.393),
                    (s * 1.17, -0.457, -1.426),
                    (s * 0.988, -0.611, -1.617),
                ],
                0.054,
                "zinc",
            )
            for i in range(12):
                z = -1.58 + 0.28 * i
                tube("iron", (s * 1.099, -0.29, z), (s * 1.147, -0.29, z), 0.032, n=6)
        with assembly((0, 1.008, -0.33)):
            vessel(
                "iron",
                [
                    (0, 0.452),
                    (0.211, 0.437),
                    (0.232, 0.48),
                    (0.267, 0.475),
                    (0.288, 0.498),
                    (0.347, 0.477),
                ],
                32,
            )
            with assembly((0, 0.336, 0), tilt=-pi / 2):
                bolts(0, 0, 0, 0.41, 14, 0.026, 0.06)
            pipe(
                [
                    (-0.201, 0.341, 0.0),
                    (-0.161, 0.472, 0.0),
                    (0.161, 0.472, 0),
                    (0.183, 0.341, 0),
                ],
                0.028,
                "rust",
            )
        for x in (0.644, 1.082):
            pipe(
                [
                    (x, -1.675, 1.811),
                    (x, 1.214, 1.808),
                    (x, 1.327, 1.641),
                    (x, 1.329, 1.39),
                    (x * 0.57, 0.774, 1.366),
                ],
                0.026,
                "frame",
            )
        for j in range(10):
            tube(
                "zinc",
                (0.65, -1.41 + 0.285 * j, 1.818),
                (1.096, -1.41 + 0.285 * j, 1.818),
                0.021,
                n=11,
            )
        # Salvaged inspection hatch, rivets and a tank-level tube.
        for z, r, mat in [
            (1.866, 0.388, "rust"),
            (1.981, 0.329, "iron"),
            (2.065, 0.371, "milk"),
        ]:
            tube(mat, (0, 0, z), (0, 0, z + 0.126), r, n=28, bevel=0.014)
        bolts(0, 0, 2.177, 0.318, 12, 0.029, 0.051)
        tube("marine", (0, 0.0, 2.164), (0, 0.0, 2.223), 0.232, n=28)
        # Rain drop in a circle, cut from enamelled sheet.
        panel(
            "bone",
            [
                (0.0, 0.181),
                (0.1, 0.017),
                (0.107, -0.043),
                (0.073, -0.116),
                (0.014, -0.148),
                (-0.069, -0.123),
                (-0.111, -0.066),
                (-0.108, -0.009),
            ],
            2.225,
            0.012,
        )
        for y in (-0.711, 0.51):
            tube("iron", (-0.622, y, 1.664), (-0.622, y, 2.049), 0.087, n=12)
        tube("zinc", (-0.622, -0.733, 2.051), (-0.622, 0.556, 2.05), 0.042)
        tube("marine", (-0.622, -0.728, 2.05), (-0.622, 0.192, 2.05), 0.045)
        for k in range(15):
            y = -0.647 + 0.069 * k
            tube(
                "bone",
                (-0.622, y, 2.046),
                (-0.622, y + 0.009, 2.046),
                0.057 if k % 5 else 0.065,
                n=10,
            )
        pipe(
            [
                (0, -0.782, 1.712),
                (0, -0.782, 2.203),
                (0.302, -0.782, 2.203),
                (0.423, -0.956, 2.201),
                (0.421, -1.855, 2.201),
            ],
            0.094,
            "rust",
        )
        for x in (-0.009, 0.203):
            tube("brass", (x, -0.782, 2.202), (x + 0.054, -0.782, 2.202), 0.127, n=10)
        tube("iron", (0.105, -0.782, 2.211), (0.105, -0.782, 2.411), 0.089, n=12)
        pipe(
            [
                (-0.003, -0.782, 2.091),
                (-0.269, -0.766, 2.097),
                (-0.312, -0.667, 2.098),
                (-0.312, -0.512, 2.097),
            ],
            0.031,
            "brass",
        )
        pressure_gauge(-0.312, -0.511, 2.205, 0.132, None)
        pipe(
            [
                (-0.698, 0.669, 1.349),
                (-0.826, 0.673, 1.734),
                (-0.993, 0.591, 1.718),
                (-1.128, 0.46, 1.515),
                (-1.274, 0.097, 1.054),
                (-1.264, -1.354, 1.038),
                (-1.189, -1.696, 1.551),
                (-0.667, -1.811, 1.851),
                (-0.378, -1.861, 2.461),
            ],
            0.046,
            "rubber",
        )
    with assembly((1.798, 0, 0.926), yaw=0.537):
        watering_can()


def outlet():
    tube("brass", (0, -0.067, 0), (0, 0.623, 0.0), 0.024, n=10)
    tube("zinc", (0, 0.061, 0), (0, 0.391, 0), 0.042, n=10)
    for y in [0.064, 0.362, 0.526]:
        tube("frame", (0, y, 0), (0, y + 0.041, 0), 0.049, 0.047, n=6)
    tube("iron", (0, 0.597, 0), (0, 0.636, 0), 0.063, 0.047, n=11)


def feed():
    with assembly((7.648, 3 * RISE, -20.415)):
        water_bowser()
    pipe(
        [
            (8.069, 3 * RISE + 0.192, -18.214),
            (8.066, 3 * RISE + 0.088, -17.706),
            (14.2, 3 * RISE + 0.088, -17.706),
            (14.2, 3 * RISE + 0.088, -20.73),
        ],
        0.065,
        "iron",
    )
    for k in range(3):
        with assembly((0, RISE * (k + 1), -k * BAY)):
            for x in [-10.718, -5.607, 0.012, 5.61, 10.723]:
                if k == 2 and x == 5.61:
                    continue
                with assembly((x, 0, -4.913)):
                    outlet()
                pipe(
                    [
                        (x, 0.071, -4.913),
                        (x, 0.041, -5.816),
                        (x + 0.108, 0.039, -6.53),
                        (x + 0.108, 0.041, -6.743),
                    ],
                    0.028,
                    "rubber",
                )
            pipe(
                [(-14.49, 0.046, -6.749), (14.2, 0.046, -6.749), (14.2, 0.074, -5.23)],
                0.044,
                "iron",
            )
            for i in range(5):
                x = -14.123 + i * 5.964
                tube(
                    "frame", (x, 0.046, -6.749), (x + 0.144, 0.046, -6.749), 0.066, n=10
                )
            last = -6.749
            pipe(
                [
                    (14.2, 0.074, last),
                    (14.199, 0.083, -0.532),
                    (14.2, 0.294, -0.169),
                    (14.2, 0.258, 0.33),
                    (14.2, 0.131, 0.516),
                    (14.2, -RISE + 0.287, 0.516),
                    (14.2, -RISE + 0.154, 0.692),
                    (14.2, -RISE + 0.095, 1.219),
                ],
                0.071,
                "iron",
            )
            for z in [-6.377, -3.442, -0.68]:
                tube("rust", (14.2, 0.091, z), (14.2, 0.091, z + 0.131), 0.094, n=11)
            for y in [-0.61, -1.752]:
                tube("rebar", (14.2, y, 0.526), (14.2, y + 0.139, 0.526), 0.092, n=12)
                box("iron", (14.2, y + 0.051, 0.194), (0.631, 0.076, 0.719))
            if k == 0:
                pipe(
                    [
                        (14.2, -RISE + 0.071, 1.221),
                        (14.2, -RISE + 0.071, 1.896),
                        (14.2, -RISE - 0.166, 2.184),
                    ],
                    0.084,
                    "frame",
                )
    save("orchard_feed")
    wheel_valve(0, 0, 0, 0.184)
    tube("brass", (0.161, 0.0, -0.021), (0.161, 0.0, 0.101), 0.032)
    save("orchard_tap")
    for sign in (-1, 1):
        tube("brass", (0, 0, 0), (0.124 * sign, 0.0, 0), 0.021, n=10)
        tube(
            "zinc", (0.116 * sign, 0.0, 0), (0.181 * sign, 0.029, 0.0), 0.023, 0.014, 10
        )
    tube("frame", (0, -0.028, 0), (0, 0.024, 0), 0.032, n=8)
    save("sprinkler")
    box("stripe", (0, 0.028, 0.0), (0.009, 0.111, 0.008), 0.001)
    save("header_pointer")


def salvaged_wheel():
    # A narrow road tyre on the spoke rim from an old delivery trike.
    turned(
        "rubber",
        [
            (-0.061, 0.399),
            (-0.064, 0.437),
            (-0.044, 0.473),
            (-0.017, 0.484),
            (0.022, 0.484),
            (0.047, 0.476),
            (0.067, 0.439),
            (0.064, 0.399),
        ],
        44,
    )
    for i in range(54):
        for s in [-1, 1]:
            a = (i + 0.32 * s) * tau / 54
            with assembly((0.48 * cos(a), 0.48 * sin(a), s * 0.021), roll=a):
                box("ink", (0, 0, 0), (0.018, 0.021, 0.052), 0.002, tilt=0.41 * s)
    turned(
        "zinc",
        [
            (-0.054, 0.398),
            (-0.055, 0.428),
            (-0.032, 0.423),
            (-0.021, 0.406),
            (0.036, 0.404),
            (0.049, 0.423),
            (0.055, 0.42),
            (0.055, 0.394),
            (0.032, 0.379),
            (-0.033, 0.381),
        ],
        42,
    )
    for i in range(32):
        side = 1 if i % 2 else -1
        a = tau * i / 32
        b = a + side * 0.614
        tube(
            "iron",
            (0.39 * cos(a), 0.39 * sin(a), side * 0.024),
            (0.115 * cos(b), 0.115 * sin(b), 0.074 * side),
            0.006,
            n=6,
        )
    tube("iron", (0, 0, -0.068), (0, 0, 0.093), 0.133, n=26)
    tube("oxide", (0, 0, 0.084), (0, 0, 0.109), 0.122, 0.113, n=24, bevel=0.007)
    bolts(0, 0, 0.106, 0.086, 6, 0.015, 0.028, 0.271)
    tube("frame", (0, 0, 0.097), (0, 0, 0.151), 0.057, 0.046, n=12)


def picking_tray():
    # Sloped bottom, boards fitted to the angle of the fruit.
    box("plank", (0, 0.091, 0), (0.812, 0.038, 0.805), 0.006, tilt=0.168)
    for s in [-1, 1]:
        z = 0.409 * s
        for i in range(2):
            box(
                "timber" if i == 0 else "plank",
                (0, 0.079 - 0.17 * z + 0.088 * i, z),
                (0.801, 0.073, 0.032),
                0.006,
            )
            box(
                "plank",
                (0.398 * s, 0.079 + 0.088 * i, 0),
                (0.036, 0.073, 0.814),
                0.005,
                tilt=0.168,
            )
        for x in [-0.373, 0.373]:
            box("boards", (x, 0.115 - 0.17 * z, z), (0.05, 0.214, 0.067), 0.006)
            for y in [0.075, 0.163]:
                tube(
                    "iron",
                    (x, y - 0.17 * z, z),
                    (x, y - 0.17 * z, z + 0.043 * s),
                    0.008,
                    n=6,
                )
    box_label(6, 0.057, 0.085, 0.428, 0.194, 0.128)


def market_cart():
    tube("frame", (-0.224, 0.481, -0.86), (-0.224, 0.481, 0.86), 0.066, n=12)
    for s in [-1, 1]:
        with assembly((-0.224, 0.481, s * 0.764), yaw=pi if s < 0 else 0):
            salvaged_wheel()
        box(
            "timber",
            (0.516, 0.612, s * 0.383),
            (4.122, 0.102, 0.082),
            0.013,
            roll=0.033,
        )
        box("jade", (0.191, 0.702, 0.586 * s), (2.746, 0.191, 0.071), 0.014)
        box("iron", (-0.224, 0.532, 0.566 * s), (0.286, 0.171, 0.133), 0.015)
        for split in [-0.331, 0.331]:
            beam(
                "frame", (0.948 + split, 0.617), (0.936, 0.042), 0.05, 0.061, 0.391 * s
            )
        tube(
            "rubber", (2.253, 0.668, 0.383 * s), (2.594, 0.681, 0.383 * s), 0.063, n=12
        )
        for j in range(7):
            tube(
                "ink",
                (2.339 + 0.032 * j, 0.672, 0.383 * s),
                (2.343 + 0.032 * j, 0.672, 0.383 * s),
                0.064,
                n=12,
            )
        # Cannibalised front fenders and remains of old white enamel trim.
        for j in range(16):
            a = (j + 1) * pi / 18
            x, y = 0.562 * cos(a) - 0.224, 0.481 + 0.562 * sin(a)
            box("jade", (x, y, s * 0.748), (0.055, 0.102, 0.334), 0.008, roll=a)
            if j not in [1, 7, 11]:
                box("milk", (x, y, s * 0.917), (0.026, 0.1, 0.011), 0.002, roll=a)
    for i in range(9):
        box(
            "plank" if i % 3 else "boards",
            (0.191, 0.711, (i - 4) * 0.126),
            (2.731, 0.076, 0.12),
            0.008,
        )
    for x in [-1.186, 1.567]:
        box("oxide", (x, 0.759, 0), (0.081, 0.19, 1.26), 0.011)
    for x in [-0.629, 0.211]:
        with assembly((x, 0.75, 0.039)):
            picking_tray()
    # Mechanical grocer's scale suspended on a bent pipe upright.
    pipe(
        [
            (1.335, 0.549, -0.41),
            (1.335, 1.968, -0.41),
            (1.201, 2.109, -0.41),
            (0.972, 2.109, -0.41),
            (0.972, 2.109, 0.156),
        ],
        0.028,
        "frame",
    )
    ring(0.972, 2.048, 0.109, 0.065, 0.009, "iron")
    pressure_gauge(0.972, 1.844, 0.173, 0.169, 1.01)
    pipe(
        [
            (0.972, 1.749, 0.129),
            (0.972, 1.516, 0.129),
            (0.926, 1.493, 0.129),
            (0.901, 1.556, 0.129),
        ],
        0.01,
        "iron",
    )
    with assembly((0.938, 0.917, 0.131)):
        vessel(
            "zinc",
            [
                (0, 0.139),
                (0.024, 0.189),
                (0.094, 0.253),
                (0.12, 0.29),
                (0.125, 0.291),
                (0.143, 0.287),
                (0.123, 0.279),
                (0.111, 0.264),
                (0.014, 0.137),
            ],
            26,
        )
        for j in range(3):
            a = j * tau / 3
            tube(
                "iron",
                (0.274 * cos(a), 0.118, 0.276 * sin(a)),
                (0, 0.596, 0),
                0.005,
                n=6,
            )
    with assembly((1.873, 0, -0.062), yaw=-0.624):
        watering_can()
    save("harvest_cart")


def hive(paint):
    for s in (-1, 1):
        for z in [-0.184, 0.173]:
            box(
                "timber",
                (s * 0.239, 0.178, z),
                (0.061, 0.403, 0.067),
                0.008,
                roll=s * 0.062,
            )
        box("iron", (s * 0.231, 0.288, 0), (0.046, 0.079, 0.527))
    box("plank", (0, 0.337, 0.016), (0.626, 0.077, 0.582), 0.015)
    for i in range(3):
        y = 0.486 + i * 0.214
        box(paint if i != 0 else "plank", (0, y, 0), (0.608, 0.211, 0.49), 0.017)
        box("timber", (0, y, 0.253), (0.221, 0.038, 0.019), 0.004)
        box("ink", (0, y - 0.014, 0.262), (0.203, 0.032, 0.011), 0.005)
        box("boards", (0, y - 0.036, 0.291), (0.316, 0.016, 0.116), 0.004)
        for x in [-0.249, 0.249]:
            tube("iron", (x, y + 0.061, 0.218), (x, y + 0.061, 0.25), 0.013, n=7)
    box("timber", (0, 1.033, 0), (0.681, 0.067, 0.557))
    for s in (-1, 1):
        box(
            "zinc", (0.182 * s, 1.131, 0), (0.414, 0.034, 0.646), 0.005, roll=-0.364 * s
        )
    panel("timber", [(-0.332, 1.041), (0.332, 1.041), (0, 1.181)], 0, 0.531)


def harvesting():
    for i in range(5):
        with assembly(
            (-13.962 + i * 1.021, 0, 0.977 + 0.231 * sin(1.875 * i)),
            yaw=0.235 * sin(0.95 * i + 0.744),
        ):
            hive(["milk", "marine", "oxide", "jade", "milk"][i])
    orchard_rails(-15.37, -9.142, 0, 2.283)
    for i in range(3):
        with assembly((9.162 + i * 1.186, 0, 1.118), yaw=RAND.uniform(-0.634, 0.397)):
            box("frame", (0, 0.118, 0), (1.051, 0.257, 0.872), 0.038)
            for x in [-0.368, 0.368]:
                for z in [-0.346, 0.346]:
                    box("timber", (x, 0.141, z), (0.124, 0.323, 0.124))
            # Hazel basket, split reed banding and woven handles.
            with assembly((0, 0.255, 0)):
                vessel(
                    "boards",
                    [
                        (0, 0.193),
                        (0.036, 0.24),
                        (0.42, 0.35),
                        (0.442, 0.366),
                        (0.46, 0.35),
                        (0.441, 0.32),
                        (0.103, 0.232),
                    ],
                )
                for j in range(19):
                    y = 0.047 + j * 0.0211
                    tube(
                        "plank" if j % 3 else "timber",
                        (0, y, 0),
                        (0, y + 0.006, 0),
                        0.233 + y * 0.276,
                        n=18,
                    )
                for a in range(11):
                    t = a * tau / 11
                    tube(
                        "boards",
                        (0.226 * cos(t), 0.02, 0.226 * sin(t)),
                        (0.357 * cos(t), 0.46, 0.357 * sin(t)),
                        0.012,
                        n=7,
                    )
                for s in [-1, 1]:
                    pipe(
                        [
                            (0.337 * s, 0.35, -0.087),
                            (0.378 * s, 0.51, -0.107),
                            (0.396 * s, 0.577, 0),
                            (0.371 * s, 0.542, 0.119),
                            (0.339 * s, 0.398, 0.128),
                        ],
                        0.018,
                        "timber",
                    )
                if i == 1:
                    pipe([(0, 0.13, -0.034), (0.393, 1.61, -0.338)], 0.021, "timber")
    save("hives")


if __name__ == "__main__":
    cuts()
    feed()
    market_cart()
    harvesting()
