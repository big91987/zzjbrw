"""Western escape route and projection-house service yard. Dimensions in metres."""

from math import cos, pi, sin, tau

from architecture import cable, drain, facade, gooseneck, ladder, pipe
from fittings import bolts, ring
from letterpress import sheet
from mesh_parts import assembly, beam, box, palette, panel, tube, turned

palette(mural="ebcb94")


def push_bar():
    # Steel door leaf with a small wire-glass opening, facing the street.
    box("marine", (0, 0.621, 0), (0.813, 1.219, 0.089), 0.012)
    box("oxide", (0, 0.213, 0.052), (0.768, 0.347, 0.021), 0.006)
    box("marine", (0, 2.216, 0), (0.815, 0.433, 0.09))
    for s in [-1, 1]:
        box("marine", (0.318 * s, 1.622, 0), (0.181, 0.842, 0.089))
        box("zinc", (0.236 * s, 1.61, 0.051), (0.031, 0.81, 0.046))
        box("zinc", (0, 1.615 + 0.39 * s, 0.058), (0.489, 0.026, 0.039))
        for i in range(7):
            z = 0.233
            x = (i - 3) * 0.086
            a = max(-z, x - 0.386)
            b = min(z, x + 0.386)
            tube(
                "iron",
                (a, 1.612 + s * (x - a), 0.024),
                (b, 1.612 + s * (x - b), 0.024),
                0.003,
                n=5,
            )
    box("pane", (0, 1.612, 0.0), (0.473, 0.818, 0.021), 0)
    for x in [-0.286, 0.286]:
        box("frame", (x, 0.933, -0.084), (0.088, 0.314, 0.127), 0.027)
    pipe(
        [
            (-0.292, 0.93, -0.063),
            (-0.294, 1.01, -0.147),
            (-0.246, 1.021, -0.184),
            (0.251, 1.021, -0.184),
            (0.292, 1.009, -0.146),
            (0.293, 0.936, -0.065),
        ],
        0.026,
        "zinc",
    )
    box("hazard", (0, 1.023, -0.192), (0.383, 0.061, 0.04))


def escape():
    # Facing +X. The shoulders of the two propped leaves flare outward.
    with assembly((6.371, 0, 1.635), yaw=pi / 2):
        for s in [-1, 1]:
            box("frame", (0.877 * s, 1.26, -0.179), (0.084, 2.522, 0.538))
            for y in [0.372, 1.124, 2.196]:
                tube(
                    "brass", (0.839 * s, y, 0.087), (0.839 * s, y + 0.182, 0.087), 0.034
                )
            with assembly((s * 0.839, 0.054, 0.088), yaw=1.914 * s):
                with assembly((-0.405 * s, 0, 0)):
                    push_bar()
                box(
                    "rubber",
                    (-s * 0.609, 0.021, -0.142),
                    (0.132, 0.169, 0.194),
                    0.018,
                    tilt=0.341,
                )
            tube("frame", (0.991 * s, 2.379, 0), (0.991 * s, 2.914, 1.198), 0.032, n=9)
            tube("iron", (s * 0.924, 3.57, 0), (s * 0.928, 2.923, 1.421), 0.021, n=10)
        box("iron", (0, 2.513, -0.163), (1.867, 0.168, 0.535))
        box("stripe", (0, 2.69, 0.046), (0.739, 0.183, 0.182))
        box("light", (0, 2.69, 0.153), (0.611, 0.101, 0.046))
        box("iron", (0, 2.815, -0.182), (0.231, 0.118, 0.247))
        for z in [0.147, 1.437]:
            box("frame", (0, 2.98 - 0.062 * z, z), (2.834, 0.113, 0.074))
        for i in range(20):
            x = (i - 9.5) * 0.136
            box(
                "zinc",
                (x, 3.036, 0.774),
                (0.149, 0.046, 1.583),
                tilt=0.083,
                roll=0.146 * (-1 if i % 2 else 1),
            )
        pipe(
            [
                (-1.16, 0.164, 0.061),
                (-1.16, 2.822, 0.069),
                (-0.588, 2.822, 0.069),
                (-0.564, 2.664, 0.061),
            ],
            0.016,
            "iron",
        )
        box("slab", (0, -0.051, 0.914), (2.722, 0.204, 1.964), 0.008)
        box("iron", (0, 0.061, 0.004), (1.693, 0.019, 0.703), 0.003)
        for i in range(11):
            box("zinc", (0, 0.07, 0.259 - 0.055 * i), (1.683, 0.011, 0.018), 0.001)


def auditorium_wall(side):
    if side < 0:
        box("brick", (side * 6.185, 3.155, 0), (0.371, 7.612, 15.911))
        box("cement", (side * 6.23, 0.267, 0), (0.527, 0.914, 16.196))
        return
    with assembly((6.371, -0.651, 0), yaw=pi / 2):
        facade(15.911, 7.612, "brick", [(-1.635, 1.757, 0, 3.209)], 0.371)
    with assembly((6.494, -0.19, 0), yaw=pi / 2):
        facade(16.196, 0.914, "cement", [(-1.635, 1.788, 0, 0.914)], 0.527)
    escape()


def blower():
    box("marine", (0, 0.0, 0), (2.126, 1.73, 0.676), 0.062)
    box("iron", (-0.14, 0.013, 0.316), (1.591, 1.625, 0.135), 0.017)
    tube("ink", (-0.14, 0, 0.309), (-0.14, 0, 0.417), 0.774, n=32)
    with assembly((-0.14, 0, 0)):
        turned(
            "zinc",
            [
                (0.338, 0.66),
                (0.411, 0.661),
                (0.488, 0.68),
                (0.487, 0.739),
                (0.328, 0.732),
            ],
            36,
        )
    for i in range(7):
        with assembly((-0.14, 0, 0.449), roll=i * tau / 7):
            panel(
                "frame",
                [
                    (0.034, -0.064),
                    (0.369, -0.06),
                    (0.641, 0.119),
                    (0.544, 0.318),
                    (0.274, 0.174),
                    (0.042, 0.156),
                ],
                0,
                0.047,
            )
    for i in range(4):
        a = i * pi / 4.0
        beam(
            "iron",
            (-0.14 - 0.778 * cos(a), -0.778 * sin(a)),
            (-0.14 + 0.778 * cos(a), 0.778 * sin(a)),
            0.022,
            0.037,
            0.561,
        )
    for i in range(7):
        ring(-0.14, 0, 0.529, 0.172 + 0.098 * i, 0.008, "zinc")
    tube("iron", (-0.14, 0, 0.409), (-0.14, 0, 0.591), 0.152, n=18, bevel=0.014)
    bolts(-0.14, 0, 0.584, 0.109, 7, 0.012)
    for i in range(17):
        box(
            "frame",
            (0.874, 0.726 - i * 0.087, 0.341),
            (0.194, 0.05, 0.044),
            0.003,
            tilt=0.311,
        )
    for x in [-0.816, 0.721]:
        box("rebar", (x, -0.904, 0.0), (0.093, 0.092, 1.189))
        tube("iron", (x, -1.674, -0.343), (x, -0.942, 0.48), 0.052, n=9)


def canopy_vent():
    # Flashed-in exhaust on the roof slope and a wind cowl with split vanes.
    for x in [-0.47, 0.47]:
        box("iron", (x, 0, 0), (0.145, 0.337, 1.151), roll=-0.168)
    tube("iron", (0, 0, 0), (0, 0.207, 0), 0.604, n=24)
    tube("zinc", (0, 0.121, 0), (0, 0.637, 0), 0.498, n=24)
    for y in [0.263, 0.357, 0.476]:
        tube("frame", (0, y, 0), (0, y + 0.032, 0), 0.522, n=24)
    for i in range(18):
        with assembly((0, 0.547, 0), yaw=i * tau / 18):
            panel(
                "zinc",
                [
                    (0.374, 0),
                    (0.554, 0.0),
                    (0.657, 0.277),
                    (0.517, 0.557),
                    (0.369, 0.557),
                ],
                0,
                0.053,
            )
    tube("frame", (0, 0.559, 0), (0, 1.081, 0), 0.484, n=24)
    tube("zinc", (0, 1.073, 0), (0, 1.186, 0), 0.578, 0.142, n=24)
    tube("ink", (0, 1.177, 0), (0, 1.286, 0), 0.097, 0.071, n=12)


def rear():
    # The old railway campaign was painted directly on the brickwork.
    with assembly((0, 0, -8.156), yaw=pi):
        for i, cell in enumerate([6, 4, 5]):
            with assembly(((i - 1) * 2.337, 4.025, 0.012)):
                sheet(
                    "mural",
                    cell,
                    2,
                    3,
                    lambda u, v: ((u - 0.5) * 2.276, (v - 0.5) * 3.424, 0.0),
                    0.024,
                )
        for x in [-6.017, -3.891, 3.89, 6.012]:
            box("brick", (x, 3.446, 0.144), (0.556, 7.254, 0.379))
            for y in [0.681, 6.697]:
                box("chipped", (x, y, 0.17), (0.623, 0.174, 0.433))
        for s in [-1, 1]:
            x = s * 4.962
            box("ink", (x, 4.926, 0.147), (1.399, 1.957, 0.216))
            for n in range(13):
                box(
                    "frame",
                    (x, 4.112 + n * 0.138, 0.292),
                    (1.374, 0.079, 0.217),
                    0.005,
                    tilt=0.355,
                )
            drain(s * 5.457, 6.35, 0.319)
            box("zinc", (x, 6.104, 0.189), (1.56, 0.141, 0.427), 0.009, tilt=0.163)
            box("slab", (x, 3.944, 0.189), (1.518, 0.143, 0.426), 0.014)
            gooseneck(s * 2.254, 6.093, 0.0)
        for x, w in [(-4.964, 1.81), (0.0, 7.391), (4.924, 1.87)]:
            box("cement", (x, 0.393, 0.169), (w, 0.869, 0.407), 0.022)
        box("slab", (0, 6.724, 0.103), (12.099, 0.189, 0.483), 0.013)
        pipe(
            [
                (-5.83, 1.19, 0.465),
                (-0.833, 1.19, 0.465),
                (-0.55, 1.412, 0.465),
                (3.691, 1.416, 0.465),
                (3.701, 6.311, 0.461),
                (5.684, 6.311, 0.452),
            ],
            0.054,
            "frame",
        )
        cable((-5.6, 6.581, 0.442), (5.671, 6.282, 0.442), 0.707, 0.018, "rubber")
        for j in range(5):
            box("iron", (-2.312 + j * 1.491, 1.187, 0.264), (0.113, 0.132, 0.534))


def flight():
    # The upper landing meets the grade beside the intercity road.
    rise = 4.39
    run = 6.621
    with assembly((-5.171, 0.0, -10.061), yaw=pi / 2):
        for i in range(24):
            x = (i + 0.5) * run / 24
            y = (i + 1) * rise / 24
            box(
                "chipped",
                (x, 0.5 * y - 0.143, 0),
                (run / 24 + 0.002, y + 0.282, 2.115),
                0.006,
            )
            box(
                "slab",
                (x - 0.019, y - 0.032, 0),
                (run / 24 + 0.036, 0.066, 2.16),
                0.007,
            )
            box("iron", (x - 0.154, y - 0.013, 0), (0.021, 0.028, 1.889), 0.002)
        box("slab", (run + 1.15, rise - 0.426, 0), (2.327, 0.852, 2.174), 0.006)
        for s in [-1, 1]:
            z = s * 1.018
            beam("frame", (-0.112, 0.891), (run + 0.017, rise + 0.986), 0.081, 0.082, z)
            beam("iron", (0, 0.443), (run, rise + 0.451), 0.032, 0.046, z)
            for i in range(13):
                x = run * i / 12
                y = rise * i / 12
                box("iron", (x, y + 0.45, z), (0.052, 1.111, 0.051))
                tube("brass", (x, y + 0.055, z), (x, y + 0.178, z), 0.046, n=10)
            for i in range(8):
                x = (i + 0.5) * run / 8.0
                y = (i + 1) * rise / 8.0
                box(
                    "brick", (x, 0.5 * y - 0.17, s * 1.146), (run / 8, y + 0.971, 0.352)
                )
                box(
                    "slab",
                    (x, y + 0.339, s * 1.146),
                    (run / 8 + 0.017, 0.114, 0.39),
                    0.009,
                )
            for x in [run + 0.04, run + 2.183]:
                box("iron", (x, rise + 0.442, z), (0.077, 1.098, 0.077))
            for dy in [0.459, 0.981]:
                box("iron", (run + 1.082, rise + dy, z), (2.267, 0.063, 0.073))
        box("slab", (run + 0.477, rise - 0.203, 1.42), (0.619, 1.09, 0.63))
        tube(
            "iron",
            (run + 0.477, rise + 0.187, 1.42),
            (run + 0.477, rise + 4.027, 1.42),
            0.09,
            0.055,
        )
        pipe(
            [
                (run + 0.477, rise + 3.651, 1.42),
                (run + 0.477, rise + 4.236, 1.42),
                (run + 0.477, rise + 4.636, 0.882),
                (run + 0.477, rise + 4.617, 0.22),
            ],
            0.051,
            "frame",
        )
        tube(
            "frame",
            (run + 0.477, rise + 4.469, 0.207),
            (run + 0.477, rise + 4.646, 0.207),
            0.364,
            0.083,
            n=24,
        )
        tube(
            "light",
            (run + 0.477, rise + 4.398, 0.207),
            (run + 0.477, rise + 4.471, 0.207),
            0.216,
            0.306,
            n=24,
        )


def service_lane():
    rear()
    flight()
    for z in [-4.179, 0.063, 4.031]:
        with assembly((3.688, 7.114, z)):
            canopy_vent()
    with assembly((6.623, 0, 0), yaw=pi / 2):
        with assembly((5.697, 2.584, 0.295)):
            blower()
        with assembly((3.092, 0.087, 0.004)):
            ladder(6.913, 0.519)
        pipe(
            [
                (4.939, 1.567, 0.176),
                (4.939, 4.257, 0.171),
                (4.783, 4.544, 0.169),
                (4.647, 4.781, 0.182),
                (4.647, 6.844, 0.185),
                (4.593, 7.215, -0.227),
                (4.587, 7.337, -2.919),
            ],
            0.119,
            "zinc",
        )
        for y in [0.473, 0.657]:
            pipe(
                [
                    (5.219, 2.334, 0.26),
                    (5.219, y, 0.31),
                    (1.815, y, 0.271),
                    (1.517, y + 0.147, 0.182),
                    (1.517, y + 0.243, -0.409),
                ],
                0.054,
                "iron",
            )
        # Salvaged timber cases, sunk bolts and the perforated film cans.
        for i in range(3):
            with assembly((0.598 + 1.204 * i, 0.0, 0.792), yaw=0.113 * sin(i * 4.7)):
                box("timber", (0, 0.317, 0), (1.041, 0.619, 0.665), 0.018)
                for y in [0.109, 0.291, 0.477]:
                    box("plank", (0, y, 0.342), (0.988, 0.174, 0.029), 0.004)
                for s in [-0.396, 0.396]:
                    box("frame", (s, 0.31, 0), (0.064, 0.693, 0.723), 0.004)
                for j in range(2 + i % 2):
                    h = 0.641 + j * 0.083
                    x = 0.093 * cos(i * j)
                    tube(
                        "zinc" if j % 2 else "iron",
                        (x, h, 0),
                        (x, h + 0.081, 0),
                        0.274,
                        n=24,
                        bevel=0.009,
                    )
                    tube("ink", (x, h + 0.072, 0), (x, h + 0.085, 0), 0.215, n=24)
                    tube("brass", (x, h + 0.078, 0), (x, h + 0.087, 0), 0.091, n=17)
        gooseneck(0.19, 3.161, 0.08)
