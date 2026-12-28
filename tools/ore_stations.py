"""Valley and summit stations of the ironstone aerial line.

The island platforms face uphill in their local coordinates. Each station has
a different means of supporting the track ropes and of reaching the platform.
"""

from math import pi

from architecture import (
    arch,
    cable,
    gooseneck,
    ladder,
    pipe,
    steps,
    transom,
    veranda,
)
from cableway import DECK, GAUGE, HANGER
from fittings import bolts, ring
from headworks import girder, skip
from mesh_parts import assembly, beam, box, panel, tube, turned
from town_materials import save


def platform(high):
    # The two carriages both open inwards through the same pair of portals.
    box("cement" if high else "timber", (0, DECK - 0.221, 0), (9.183, 0.284, 3.719))
    for i in range(35):
        x = 0.262 * (i - 17)
        box(
            "iron" if high else ("boards" if i % 4 else "plank"),
            (x, DECK - 0.041, 0),
            (0.257, 0.084, 3.681),
            0.004,
        )
    for s in [-1, 1]:
        z = 1.805 * s
        for i in range(44):
            box(
                "hazard" if i % 2 else "ink",
                ((i - 21.5) * 0.208, DECK + 0.004, 1.669 * s),
                (0.208, 0.017, 0.146),
                0.002,
            )
        box("frame", (0, DECK - 0.331, z), (9.298, 0.45, 0.171))
        for x in [-3.659, -1.397, 1.185, 3.693]:
            box("chipped", (x, 0.141, s * 1.487), (0.821, 1.218, 0.741), 0.052)
            box("iron", (x, 2.187, s * 1.489), (0.346, 3.899, 0.381))
            for t in [-1, 1]:
                beam(
                    "jade", (x, 2.777), (x + t * 0.875, 3.987), 0.184, 0.212, s * 1.519
                )
        for a, b in [(-4.482, -0.941), (0.941, 4.529)]:
            veranda(a, b, DECK, z, "frame", 1.257)
        for x in [-0.935, 0.935]:
            box("frame", (x, DECK + 1.763, z), (0.151, 3.706, 0.114))
            box("zinc", (x, DECK + 1.737, z - s * 0.055), (0.084, 3.614, 0.067))
            tube(
                "iron", (x, DECK + 3.594, z - 0.121), (x, DECK + 3.594, z + 0.121), 0.13
            )
        box("jade", (0, DECK + 3.521, z), (2.13, 0.263, 0.14))
        box("light", (0, DECK + 3.244, z - s * 0.058), (1.143, 0.072, 0.106))
        # Hand signal at the platform. The gate is driven at runtime.
        with assembly(
            (-1.176 * s, DECK + 1.387, z - s * 0.007), yaw=pi if s == 1 else 0
        ):
            box("iron", (0, 0, 0), (0.297, 0.552, 0.162))
            for i, tone in enumerate(["stripe", "bottle"]):
                tube(
                    "ink",
                    (0, 0.117 - i * 0.239, 0.046),
                    (0, 0.117 - i * 0.239, 0.169),
                    0.127,
                )
                tube(
                    tone,
                    (0, 0.117 - i * 0.239, 0.153),
                    (0, 0.117 - i * 0.239, 0.199),
                    0.086,
                )
        girder(4.311, DECK + 2.136, z * 0.774, 4.781, "frame")
        girder(-4.238, DECK + 2.136, z * 0.774, 4.781, "frame")
    with assembly((4.461, DECK, 0), yaw=pi / 2):
        veranda(-1.737, 1.737, 0, 0, "jade", 1.391)
    for x in [-4.117, 4.216]:
        box("iron", (x, DECK + 4.324, 0), (0.257, 0.278, 3.583))
        for s in [-1, 1]:
            with assembly((x, DECK + 4.059, s * 0.818)):
                tube("iron", (0, 0, 0), (0, -0.149, 0), 0.239, 0.337)
                tube("light", (0, -0.15, 0), (0, -0.19, 0), 0.273, 0.214)


def lifting_gate():
    for h in [0.103, 0.329, 1.247]:
        box("hazard", (0, h, 0), (1.762, 0.092, 0.069))
    for x in [-0.827, 0, 0.827]:
        box("frame", (x, 0.666, 0), (0.092, 1.198, 0.063))
    for i in range(12):
        x = (i - 5.5) * 0.137
        box("iron", (x, 0.769, 0), (0.022, 0.929, 0.033))
        if i % 2 == 1:
            box("stripe", (x, 0.317, 0.0), (0.137, 0.118, 0.08))
    for s in [-1, 1]:
        beam("jade", (0.0, 0.331), (0.791 * s, 1.266), 0.079, 0.068, 0.016)
    save("platform_gate")


def return_sheave():
    # The outer groove carries a continuous haul line. Two stationary track
    # ropes are anchored at independent tension blocks above the buffers.
    with assembly((0, 0, 0), tilt=pi / 2):
        turned(
            "iron",
            [
                (-0.238, 2.811),
                (-0.238, 3.21),
                (-0.115, 3.21),
                (-0.058, 3.11),
                (0.058, 3.11),
                (0.115, 3.21),
                (0.238, 3.21),
                (0.238, 2.811),
            ],
            64,
            0.007,
        )
        turned(
            "stripe",
            [(-0.236, 2.741), (-0.236, 2.851), (0.236, 2.851), (0.236, 2.741)],
            64,
        )
        for k in range(12):
            a = k * pi / 6
            with assembly((0, 0, 0), roll=a):
                box("jade", (1.536, 0, 0), (2.56, 0.266, 0.387), 0.031)
                box("frame", (1.483, 0, -0.211), (2.364, 0.133, 0.062))
                for x in [0.786, 2.349]:
                    tube("zinc", (x, 0, -0.193), (x, 0, -0.285), 0.047, n=7)
        tube("iron", (0, 0, -0.514), (0, 0, 0.561), 0.624, n=30)
        bolts(0, 0, 0.556, 0.511, 18, 0.054, 0.067)
        tube("zinc", (0, 0, 0.549), (0, 0, 0.742), 0.306)
    save("turn_sheave")


def buffers(high):
    for s in [-1, 1]:
        with assembly((-3.082, 0.0, GAUGE * s)):
            box(
                "slate" if high else "brick",
                (-0.626, DECK * 0.5, 0),
                (1.291, DECK + 0.72, 1.992),
            )
            box("cement", (-0.653, DECK + 0.341, 0), (1.417, 0.354, 2.122))
            for side in [-1, 1]:
                box("jade", (-0.46, DECK + 2.531, 0.708 * side), (0.338, 4.982, 0.289))
                tube(
                    "ink",
                    (-0.199, DECK + 0.536, side * 0.576),
                    (0.785, DECK + 0.536, side * 0.576),
                    0.24,
                    n=12,
                )
                for i in range(7):
                    x = i * 0.089
                    tube(
                        "frame",
                        (x, DECK + 0.537, side * 0.576),
                        (x + 0.051, DECK + 0.537, side * 0.576),
                        0.279,
                        n=12,
                    )
                box(
                    "rubber",
                    (0.75, DECK + 0.536, side * 0.576),
                    (0.163, 0.628, 0.612),
                    0.047,
                )
            box("iron", (-0.467, DECK + 4.738, 0), (0.449, 0.514, 1.683))
            tower = DECK + HANGER + (0.971 if high else -0.976)
            tube("iron", (-0.816, tower, 0), (0.491, tower, 0), 0.181)
            for i in range(4):
                tube(
                    "zinc",
                    (-0.518 + 0.193 * i, tower, 0),
                    (-0.471 + 0.193 * i, tower, 0),
                    0.213,
                    n=12,
                )
            ring(0.023, DECK + 2.36, 0.835, 0.619, 0.031, "rebar", 4, 0.067)
        box("frame", (-4.148, DECK + 4.133, s * 3.795), (4.263, 0.533, 0.334))
    box("iron", (-4.163, DECK + 4.026, 0), (0.246, 0.297, 7.589))
    tube("iron", (-4.135, DECK + 4.037, 0), (-4.135, DECK + 5.741, 0), 0.251)
    box("frame", (-4.139, DECK + 5.682, 0), (0.647, 0.338, 10.799))


def valley():
    platform(False)
    buffers(False)
    with assembly((-12.117, 0, 0)):
        steps(7.529, DECK, 2.845, 24, "boards")
        for x in [1.262, 3.728, 6.423]:
            h = DECK * x / 7.529
            for s in [-1, 1]:
                box("timber", (x, h * 0.5 - 0.133, 1.18 * s), (0.273, h, 0.317))
                box("slate", (x, 0.146, 1.18 * s), (0.586, 0.948, 0.591), 0.026)
            box("frame", (x, h - 0.284, 0), (0.371, 0.178, 2.782))
        for i in range(24):
            box(
                "zinc",
                ((i + 0.13) * 7.529 / 24, (i + 1) * DECK / 24 - 0.017, 0),
                (0.078, 0.048, 2.751),
                0.003,
            )
        for s in [-1, 1]:
            beam("timber", (0.118, -0.241), (7.526, 4.109), 0.259, 0.144, s * 0.573)
    # Battered masonry plinths on both sides of the drum; the centre
    # opening is kept wide enough for loaded ore skips on the lower spur.
    for side in [-1, 1]:
        with assembly(
            (-0.0 if side == 1 else -1.861, 0, side * 5.271),
            yaw=(0 if side == 1 else pi),
        ):
            for x in [-6.172, -3.61, 1.132, 4.311]:
                box("slate", (x, 1.738, 0), (0.981, 4.511, 1.031), 0.047)
                for h in [0.634, 3.442, 4.092]:
                    box("spall", (x, h, 0), (1.288, 0.214, 1.177))
                box("timber", (x, 7.623, 0), (0.347, 6.924, 0.418))
                box("jade", (x, 4.572, 0), (0.466, 0.751, 0.528))
                for h in [4.352, 4.814]:
                    tube("zinc", (x, h, 0.033), (x, h, 0.363), 0.073, n=6)
            for a, b in [(-6.175, -3.61), (-3.61, 1.132), (1.132, 4.311)]:
                arch(a, b, 2.041, 1.599, 4.117, 0, 0.66, "brick", "chipped", 13)
                centre = (a + b) / 2
                width = b - a
                box("plank", (centre, DECK + 0.41, 0), (width, 1.149, 0.161))
                box("timber", (centre, DECK + 0.973, 0.0), (width, 0.139, 0.271))
                box("timber", (centre, DECK + 3.327, 0.0), (width, 0.171, 0.277))
                transom(
                    centre,
                    DECK + 2.181,
                    0.022,
                    width - 0.336,
                    2.393,
                    max(2, round(width)),
                    "frame",
                    "pane",
                )
                for k in range(round(width / 0.189)):
                    x1 = a + 0.102 + 0.189 * k
                    box("boards", (x1, DECK + 4.831, 0.0), (0.178, 2.871, 0.117))
                for x, t in [(a, 1), (b, -1)]:
                    beam("timber", (x, 8.041), (centre, 10.349), 0.223, 0.224, 0.183)
                    beam(
                        "frame", (x, 4.179), (x + t * 1.147, 3.312), 0.177, 0.189, 0.447
                    )
                box("frame", (centre, DECK + 4.577, -0.176), (width, 0.193, 0.093))
    for x in [-6.827, -4.372, 0.42, 4.657]:
        with assembly((x, 0, 0), yaw=pi / 2):
            box("timber", (0, 10.974, 0), (11.746, 0.312, 0.326))
            for s in [-1, 1]:
                beam("timber", (0.0, 13.006), (s * 6.464, 10.446), 0.26, 0.209, 0)
                beam("frame", (s * 3.433, 10.952), (s * 2.117, 12.117), 0.132, 0.168, 0)
                tube("ink", (s * 5.087, 11.0, 0), (s * 5.087, 8.431, 0), 0.042)
            tube("iron", (0, 13.163, 0), (0, 10.79, 0), 0.066)
            if x < -5.0 or x > 4.0:
                panel(
                    "teal", [(-5.424, 11.106), (5.424, 11.106), (0.0, 13.165)], 0, 0.147
                )
                for s in [-1, 1]:
                    for j in range(5):
                        box(
                            "ink",
                            (s * 1.442, 11.457 + j * 0.148, 0.091),
                            (1.439 - 0.161 * j, 0.071, 0.179),
                        )
                    box("timber", (s * 2.993, 11.461, 0.113), (0.139, 0.96, 0.136))
    for s in [-1, 1]:
        box(
            "roof",
            (-1.17, 11.946, s * 3.234),
            (13.638, 0.179, 7.103),
            0.024,
            tilt=s * 0.375,
        )
        box("jade", (-1.17, 10.621, s * 6.543), (13.767, 0.411, 0.151))
        for k in range(14):
            box(
                "iron",
                (-7.747 + k, 12.042, s * 3.203),
                (0.065, 0.078, 7.068),
                tilt=s * 0.375,
            )
        pipe(
            [
                (-7.238, 10.266, s * 6.404),
                (-7.238, 9.993, s * 6.306),
                (-6.279, 9.797, s * 5.589),
                (-6.279, 0.53, s * 5.987),
                (-6.513, 0.299, s * 6.357),
            ],
            0.095,
            "zinc",
        )
    box("iron", (-1.192, 13.264, 0), (13.752, 0.174, 0.403))
    # Tracks disappear below the emptied ore hopper. A second line holds
    # the timber maintenance platform and return rollers.
    for side in [-1, 1]:
        z = side * 3.207
        for j in range(15):
            box("timber", (-9.7 + j * 0.88, 0.017, z), (0.217, 0.076, 1.824), 0.008)
        for s in [-1, 1]:
            box("iron", (-3.436, 0.108, z + s * 0.489), (13.596, 0.106, 0.084))
        with assembly((-7.5 if side < 0 else -4.679, 0.092, z), yaw=pi / 2):
            skip(side == 1)
    for t in [-1, 1]:
        with assembly((-6.462, 0.0, t * 2.116), yaw=-pi / 2):
            box("timber", (0, 6.394, 0.0), (0.313, 8.511, 0.294))
            box("jade", (0, 5.931, 0.124), (0.426, 0.654, 0.094))
            gooseneck(0.0, 7.519, 0.157)
            tube("zinc", (0, 4.156, 0.043), (0, 6.426, 0.174), 0.039)
            for y in [6.621, 7.313]:
                cable((-0.01, y, 0.076), (0.169 * t, y + 0.017, 1.834), 0.261, 0.023)
    save("valley_house")


def headwall():
    # The far landing occupies one of the old processing sheds. A dog-leg
    # stair descends to the west yard. The gallery leads to the testing bench.
    platform(True)
    buffers(True)
    with assembly((-4.546, DECK, 0)):
        box("cement", (-2.49, -0.166, 0), (5.172, 0.321, 3.868))
        for z in [-1.653, 1.656]:
            girder(-4.625, -2.361, z, 4.428, "marine")
            girder(-0.361, -2.361, z, 4.428, "marine")
            box("jade", (-2.568, -0.38, z), (5.075, 0.173, 0.237))
        veranda(-5.052, -4.83, 0, 1.855, "frame")
        veranda(-2.261, 0.0, 0.0, 1.855, "frame")
        veranda(-5.052, -4.661, 0, -1.834, "frame")
        veranda(-1.385, 0.0, 0, -1.834, "frame")
        with assembly((-5.039, 0, 0), yaw=pi / 2):
            veranda(-1.782, 1.834, 0, 0, "frame")
        # Steel bridge to the concentrator floor.
        box("iron", (-3.003, -0.128, -4.493), (3.451, 0.258, 5.346))
        for d in [-1, 1]:
            with assembly((-3.022 + d * 1.608, 0, -7.128), yaw=-pi / 2):
                veranda(0, 5.227, 0.0, 0, "hazard")
                box("frame", (2.721, -0.331, 0), (5.49, 0.251, 0.174))
                girder(2.701, -2.35, 0, 4.289, "jade")
                box("cement", (2.701, -4.339, 0.0), (0.611, 0.738, 0.617), 0.036)
                for side in [-1, 1]:
                    beam(
                        "jade",
                        (2.701 + side * 2.61, -0.412),
                        (2.701, -2.36),
                        0.123,
                        0.117,
                        0.0,
                    )
                    box("iron", (2.701 + side * 0.107, -2.301, 0), (0.22, 0.467, 0.184))
    # The two flights face opposite directions and meet below the balcony.
    with assembly((-8.106, DECK * 0.5, 5.917), yaw=pi / 2):
        steps(4.009, DECK * 0.5, 2.535, 12, "iron")
    with assembly((-11.291, 0, 1.878), yaw=-pi / 2):
        steps(4.061, DECK * 0.5, 2.54, 12, "iron")
    box("cement", (-9.661, DECK * 0.5 - 0.132, 6.936), (5.891, 0.264, 2.137))
    for x in [-12.478, -9.612, -6.947]:
        girder(x, 1.094, 7.731, 2.572, "marine")
    veranda(-12.498, -6.837, DECK * 0.5, 7.899, "hazard")
    for x in [-12.521, -6.846]:
        with assembly((x, DECK * 0.5, 7.912), yaw=pi / 2):
            veranda(0, 1.957, 0, 0, "frame")
    for s in [-1, 1]:
        z = s * 5.161
        for x in [-5.311, -2.412, 3.891]:
            box("chipped", (x, 1.231, z), (0.89, 3.517, 0.941), 0.073)
            box("cement", (x, 6.976, z), (0.741, 8.824, 0.74))
            box("frame", (x, 10.404, z), (0.861, 1.664, 0.892))
            for h in [4.273, 5.337, 7.42]:
                box("frame", (x, h, z), (0.784, 0.11, 0.871))
        with assembly((-0.72, 0, z), yaw=0 if s > 0 else pi):
            for i in range(2):
                h = 3.388 + i * 4.363
                box("chipped", (0, h, 0.0), (8.926, 1.611, 0.452))
                box("ink", (0, h - 0.777, 0.0), (9.378, 0.118, 0.683))
                if i == 0:
                    transom(0, 5.61, 0.092, 8.749, 2.868, 12, "iron", "pane")
                else:
                    transom(0, 9.733, 0.119, 8.855, 2.187, 12, "iron", "pane")
            for j in range(7):
                box("frame", ((j - 3) * 1.134, 11.116, 0.194), (0.101, 0.759, 0.78))
            if s > 0:
                with assembly((-0.887, 4.118, 0.478)):
                    ladder(7.459, 0.65, "hazard")
                    box("iron", (0, -0.119, 0.586), (1.126, 0.123, 1.28))
    # Unsymmetrical concrete fly roof and porcelain bussing. The north edge
    # was torn away; rib ends and a hot repair are exposed to the valley.
    box("cement", (-1.182, 11.632, -1.53), (11.147, 0.293, 9.101))
    for x in [-5.331, -2.396, 0.721, 3.897]:
        beam("iron", (x - 0.913, 11.263), (x + 1.345, 11.26), 0.196, 11.021, 0)
        box("cement", (x, 11.329, 5.349), (0.681, 0.451, 3.019))
        box("oxide", (x, 11.105, 5.341), (0.731, 0.159, 3.116))
        for i in range(4):
            tube(
                "rebar",
                (x - 0.191 + 0.116 * i, 11.519, 6.648),
                (x - 0.291 + 0.118 * i, 11.397 + 0.127 * (i % 2), 7.428 - 0.137 * i),
                0.029,
                n=8,
            )
    for i in range(6):
        box(
            "rust",
            (-4.977 + 1.414 * i, 11.717, 4.694),
            (1.41, 0.081, 3.643),
            tilt=0.058,
            roll=0.032 * ((i % 3) - 1),
        )
    for i in range(3):
        z = -3.719 + i * 0.891
        box("iron", (0.916, 11.874, z), (6.844, 0.229, 0.208))
        for x in [-2.236, 0.0, 3.92]:
            tube("ink", (x, 11.847, z), (x, 12.898, z), 0.079)
            for j in range(5):
                tube(
                    "jade",
                    (x, 12.031 + 0.139 * j, z),
                    (x, 12.128 + 0.139 * j, z),
                    0.196,
                    0.104,
                )
            cable((x, 12.946, z), (x + 3.8, 12.451, z - 0.21), 0.407)
    for s in [-1, 1]:
        with assembly((-4.314, 0, 3.033 * s)):
            box("frame", (0, 2.448, 0.0), (1.182, 4.948, 1.638))
            box("iron", (0.0, 2.469, 0), (1.229, 0.223, 1.758))
        with assembly((-3.182, DECK, 3.347 * s)):
            cable((0, 3.371, 0.0), (4.051, 3.217, 1.42 * s), 0.58)
    save("high_landing")
