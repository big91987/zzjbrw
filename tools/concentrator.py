"""Red Ridge ore concentrator. Front entrance is the ropeway bridge.

X follows the stream of ore from the cyclone to a screening cylinder and a
weigh bucket. The operator walks along it on the gallery at the return deck.
"""

from math import cos, pi, sin, tau
from random import Random

from architecture import cable, facade, gooseneck, ladder, pipe, transom, veranda
from cableway import DECK
from fittings import bolts, pressure_gauge, ring, wheel_valve
from headworks import girder
from letterpress import notice
from mesh_parts import assembly, beam, box, loft, panel, plate, tube, turned
from town_materials import save

# Fall of the drum is 1 in 14, high at the intake end.
FALL = 0.0713
AXLE = (2.211, 3.651, -5.467)


def masonry():
    box("cement", (0, -0.374, -4.026), (21.407, 0.812, 8.552))
    for x in [-10.182, -5.974, -1.998, 1.997, 6.031, 10.189]:
        for z in [-0.117, -7.974]:
            box("spall", (x, 0.064, z), (0.966, 1.236, 1.024), 0.047)
            box("chipped", (x, 4.376, z), (0.504, 8.743, 0.617), 0.024)
            for h in [1.32, 4.126, 7.935]:
                box("frame", (x, h, z), (0.561, 0.18, 0.706))
                for s in [-1, 1]:
                    tube(
                        "iron",
                        (x + 0.148 * s, h, z - 0.398),
                        (x + 0.148 * s, h, z + 0.399),
                        0.038,
                        n=6,
                    )
        with assembly((x, 8.344, -4.046), yaw=pi / 2):
            box("iron", (0, 0, 0), (8.684, 0.228, 0.32))
            for s in [-1, 1]:
                beam("jade", (s * 4.566, -0.04), (0, 2.041), 0.201, 0.259, 0)
                beam("frame", (s * 3.98, -1.741), (s * 2.519, 0.011), 0.186, 0.199, 0)
                beam("iron", (s * 1.189, 0.088), (s * 2.311, 0.923), 0.109, 0.117, 0)
            tube("iron", (0, -0.601, 0), (0, 2.088, 0), 0.071)
            tube("ink", (0, -0.689, 0), (0, -0.564, 0), 0.367, 0.106, n=20)
            tube("light", (0, -0.731, 0), (0, -0.686, 0), 0.265, 0.297, n=20)
    facade(
        20.476,
        4.385,
        "brick",
        [
            (-8.11, 3.091, 0.0, 3.47),
            (-3.972, 2.934, 1.427, 3.373),
            (0.0, 2.907, 1.427, 3.373),
            (4.036, 2.917, 1.427, 3.373),
            (8.124, 2.766, 1.427, 3.373),
        ],
    )
    for x in [-3.972, 0.0, 4.036, 8.124]:
        transom(x, 2.411, 0.063, 2.934, 1.978, 5, "frame", "pane")
        box("slate", (x, 3.541, 0.049), (3.25, 0.273, 0.438))
    # The tall entrance has its folded sliding iron door stowed on rollers.
    box("iron", (-8.12, 3.663, 0.269), (4.474, 0.134, 0.236))
    for j in range(2):
        x = -9.527 - j * 0.27
        with assembly((x, 1.787, 0.365 + j * 0.07), yaw=-1.351 + j * 0.197):
            box("jade", (0, 0, 0), (1.542, 3.357, 0.092))
            for i in range(9):
                box("teal", ((i - 4) * 0.166, 0, 0.054), (0.062, 3.326, 0.066))
            for h in [-1.554, 0.0, 1.552]:
                box("frame", (0, h, 0.091), (1.593, 0.128, 0.065))
            beam("iron", (-0.749, -1.417), (0.749, 1.457), 0.079, 0.056, 0.141)
    gooseneck(-7.753, 4.026, 0.118)
    with assembly((0.0, DECK, 0)):
        facade(
            20.48,
            3.882,
            "chipped",
            [(x, 3.218, 0.871 if x else 0, 3.247) for x in [-8.085, -4, 0, 4, 8.085]],
        )
        for x in [-8.085, -4, 4, 8.085]:
            transom(x, 2.069, 0.053, 3.306, 2.447, 5, "frame", "pane")
        for s in [-1, 1]:
            box("ink", (s * 1.536, 1.564, 0), (0.138, 3.471, 0.399))
            box("hazard", (s * 1.464, 0.497, 0), (0.109, 1.036, 0.396))
        box("hazard", (0, 3.191, 0.067), (3.179, 0.161, 0.25))
        gooseneck(0.0, 3.532, 0.0)
    with assembly((0, 0.0, -8.183), yaw=pi):
        facade(
            20.398, 8.316, "brick", [(x, 3.203, 2.016, 7.617) for x in [-4.0, 0.0, 4.0]]
        )
        for x in [-4.0, 0.0, 4.0]:
            for j in [0, 1]:
                transom(x, 3.411 + 2.799 * j, 0.053, 3.288, 2.81, 5, "iron", "pane")
            box("frame", (x, 4.778, 0.28), (3.33, 0.228, 0.491))
    for x in [-10.231, 10.231]:
        with assembly((x, 0, -4.103), yaw=pi * 0.5 if x > 0 else -pi * 0.5):
            facade(8.135, 8.362, "chipped", [(0, 6.61, 1.467, 7.482)])
            for j in range(2):
                transom(0.0, 2.967 + 3.008 * j, 0.08, 6.692, 3.039, 11, "jade", "pane")
            for u in [-3.69, 0.0, 3.69]:
                box("chipped", (u, 4.177, 0.251), (0.427, 8.499, 0.486))
                box("frame", (u, 0.479, 0.26), (0.642, 1.233, 0.673))
            panel("brick", [(-4.348, 8.376), (4.348, 8.376), (0, 10.244)], 0, 0.304)
            for j in range(6):
                box(
                    "ink",
                    (0, 8.68 + 0.146 * j, 0.217),
                    (3.558 - 0.359 * j, 0.081, 0.239),
                    tilt=0.431,
                )
            for y in [1.116, 4.44, 7.915]:
                box("cement", (0.0, y, 0.099), (8.73, 0.486, 0.598))
    for z in [-0.073, -8.082]:
        box("iron", (0, 8.398, z), (21.56, 0.311, 0.742))
        box("oxide", (0, 8.244, z), (21.612, 0.073, 0.827))
    # North lights over the drum. Broken panels are left open. The iron
    # T bars run past them to support a mismatched galvanized repair.
    for side in [-1, 1]:
        with assembly((0, 9.271, -4.087 + side * 2.342), tilt=side * 0.433):
            for i in range(16):
                x = (i - 7.5) * 1.347
                if side < 0 or i in (0, 1, 5, 9, 10, 13, 14, 15):
                    box(
                        "roof" if i != 10 else "zinc",
                        (x, 0.141, 0.0),
                        (1.339, 0.093, 5.289),
                    )
                elif i != 4:
                    box("pane", (x, 0.132, 0.0), (1.333, 0.067, 5.219), 0)
                for j in range(4):
                    if side > 0 and i in [2, 3, 4, 6, 7, 8, 11, 12]:
                        break
                    box(
                        "iron", (x + (j - 1.5) * 0.332, 0.201, 0), (0.051, 0.068, 5.229)
                    )
                box("frame", (x + 0.662, 0.063, 0.0), (0.117, 0.366, 5.32))
            for z in [-2.49, -1.247, 0.0, 1.256, 2.533]:
                box("frame", (0, 0.053, z), (21.546, 0.194, 0.132))
    box("jade", (0, 10.526, -4.062), (21.727, 0.247, 0.515))


def trommel():
    # Bolt-together screens with six light buckets around the feed throat.
    # Modelled along Z. The world rotates the complete drum about this axle.
    turned(
        "iron",
        [
            (-3.655, 0.873),
            (-3.636, 1.805),
            (-3.469, 1.916),
            (2.862, 1.916),
            (3.562, 0.933),
            (3.631, 0.679),
            (3.417, 0.679),
            (2.721, 1.691),
            (-3.301, 1.693),
            (-3.414, 0.87),
        ],
        56,
        0.009,
    )
    for z in [-3.46, -2.174, -0.477, 1.187, 2.679]:
        turned(
            "frame",
            [
                (z - 0.091, 1.889),
                (z - 0.091, 2.041),
                (z + 0.087, 2.041),
                (z + 0.087, 1.889),
            ],
            56,
            0.011,
        )
        turned(
            "zinc",
            [
                (z - 0.045, 2.023),
                (z - 0.045, 2.065),
                (z + 0.048, 2.065),
                (z + 0.048, 2.023),
            ],
            56,
        )
    for k in range(24):
        with assembly((0, 0, 0), roll=tau * k / 24):
            # Reinforcing ribs interrupted where the drum runs on its tyres.
            for lo, hi in [
                (-3.364, -2.301),
                (-2.047, -0.583),
                (-0.373, 1.076),
                (1.283, 2.569),
            ]:
                z = (lo + hi) * 0.5
                box(
                    "rust" if k % 4 else "jade",
                    (0, 1.921, z),
                    (0.484, 0.051, hi - lo),
                    0.009,
                )
                box("frame", (0.235, 1.951, z), (0.042, 0.082, hi - lo))
                for j in range(3):
                    box(
                        "ink",
                        ((j - 1) * 0.128, 1.948, z),
                        (0.073, 0.021, 0.728 * (hi - lo)),
                        0.007,
                    )
                for end in [lo + 0.068, hi - 0.068]:
                    tube("iron", (0, 1.937, end), (0, 1.98, end), 0.035, n=6)
            if k % 3 == 0:
                beam("oxide", (-0.0, 0.781), (0.0, 1.835), 0.132, 0.144, -3.632)
                box("frame", (0.0, 0.823, -3.211), (0.163, 0.111, 1.157))
                tube("iron", (0.0, 0.822, -3.773), (0.0, 0.822, -3.717), 0.066, n=6)
    turned(
        "hazard",
        [(-3.664, 0.896), (-3.661, 1.142), (-3.712, 1.142), (-3.712, 0.904)],
        44,
    )
    bolts(0, 0, -3.716, 0.998, 19, 0.033, -0.056)
    # Girth gear engaging the drive pinion at the low end.
    turned(
        "iron", [(-3.257, 1.935), (-3.257, 2.137), (-2.992, 2.137), (-2.992, 1.935)], 64
    )
    for i in range(72):
        with assembly((0, 0, 0), roll=tau * i / 72):
            box("zinc", (0, 2.166, -3.124), (0.107, 0.155, 0.243), 0.018)
    save("trommel")
    tube("jade", (0, 0, -0.331), (0, 0, 0.349), 0.501, n=24)
    turned(
        "iron", [(-0.148, 0.468), (-0.148, 0.568), (0.148, 0.568), (0.148, 0.468)], 32
    )
    for i in range(18):
        with assembly((0, 0, 0), roll=tau * i / 18):
            box("rust", (0, 0.577, 0), (0.094, 0.14, 0.276), 0.016)
    for s in [-1, 1]:
        bolts(0, 0, s * 0.349, 0.324, 7, 0.052, 0.047 * s)
    save("mill_pinion")


def bed():
    # The two steel tyres are carried on pairs of inclined bearings. The
    # foundation never turns. A coarse barrier protects the operator below.
    with assembly(AXLE, roll=FALL):
        with assembly((0, 0, 0), yaw=pi / 2):
            for side in [-1, 1]:
                for z in [-2.174, 1.187]:
                    u = side * 1.196
                    tube(
                        "iron",
                        (u, -2.188, z - 0.415),
                        (u, -2.188, z + 0.462),
                        0.433,
                        n=24,
                    )
                    tube(
                        "zinc",
                        (u, -2.188, z - 0.305),
                        (u, -2.188, z + 0.334),
                        0.446,
                        n=24,
                    )
                    for s in [-1, 1]:
                        box("jade", (u, -2.431, z + s * 0.544), (0.567, 0.937, 0.237))
                        tube(
                            "frame",
                            (u, -2.188, z + s * 0.376),
                            (u, -2.188, z + s * 0.757),
                            0.204,
                        )
                        bolts(u, -2.188, z + s * 0.747, 0.123, 6, 0.029, s * 0.041)
                tube(
                    "iron",
                    (side * 0.024, -2.763, -4.267),
                    (side * 0.024, -2.763, -2.461),
                    0.147,
                )
            # Feed slips inside the flange at the uphill end.
            turned(
                "iron",
                [(3.283, 0.511), (3.283, 0.601), (4.29, 0.601), (4.29, 0.511)],
                24,
            )
            turned(
                "frame",
                [(3.932, 0.59), (3.932, 0.763), (4.036, 0.763), (4.036, 0.597)],
                32,
            )
            bolts(0, 0, 4.036, 0.697, 16, 0.031, 0.05)
    for x in [0.021, 3.387]:
        h = 0.794 + (x - 2.211) * 0.071
        box("spall", (x, h * 0.5, -5.467), (2.142, h, 3.819), 0.056)
        box("iron", (x, h - 0.055, -5.467), (2.023, 0.162, 3.688))
    # Motor and duct to classifier. Cast cooling fins face the yard.
    with assembly((-1.952, 0.584, -5.451)):
        box("frame", (-0.474, -0.343, 0), (1.618, 0.505, 1.212))
        tube("teal", (-1.118, 0, 0), (0.072, 0, 0), 0.482, n=32)
        for i in range(14):
            x = -1.042 + 0.068 * i
            tube("jade", (x, 0, 0), (x + 0.037, 0, 0), 0.54, n=24)
        with assembly((-1.132, 0, 0), yaw=-pi / 2):
            tube("ink", (0, 0, -0.047), (0, 0, 0.072), 0.466, n=24)
            for j in range(11):
                w = 0.864 * cos(0.251 * (j - 5))
                box("zinc", (0, 0.083 * (j - 5), 0.086), (w, 0.035, 0.073))
            bolts(0, 0, 0.074, 0.429, 12, 0.022, 0.044)
    for x in [-3.577, 2.074, 6.859]:
        girder(x, 1.992, -2.871, 4.034, "frame")
        box("cement", (x, 0.29, -2.871), (0.639, 0.819, 0.61))
    veranda(-3.563, 6.83, 0.0, -2.879, "hazard", 1.389)
    with assembly((-3.59, 0, -2.845), yaw=pi / 2):
        veranda(0.0, 4.96, 0.0, 0, "hazard", 1.391)
    # Enclosed return belt and feed spout. Conveyor passes below the tail.
    with assembly((-3.076, 1.341, -4.131), roll=-0.131):
        box("iron", (0, 0, 0), (3.542, 0.308, 0.876))
        for s in [-1, 1]:
            box("jade", (0, 0.081, s * 0.438), (3.761, 0.4, 0.084))
        for j in range(11):
            box("ink", ((j - 5) * 0.317, 0.182, 0), (0.092, 0.103, 0.88))
        for j in [-1.576, 1.576]:
            tube("rust", (j, 0.04, -0.548), (j, 0.04, 0.549), 0.281, n=18)
    with assembly((-1.836, 2.713, -4.536), tilt=0.567):
        plate(
            "frame",
            [(-1.176, 0.547, -0.413, 0.326, 0.043), (0.263, 0.646, -0.97, 0.73, 0.065)],
            0.014,
        )
    for z in [-4.61, -3.553]:
        box("iron", (-3.763, 0.726, z), (0.162, 1.504, 0.164))


def cyclone():
    # Cyclone separator carried by the steep-sided feed bin, top visible
    # above the broken glazing. The ladders move out around the flange.
    with assembly((7.948, 0, -5.167)):
        for s in [-1, 1]:
            for t in [-1, 1]:
                girder(s * 1.456, 5.732, t * 1.492, 11.714, "jade")
                box(
                    "slate", (s * 1.456, 0.496, t * 1.492), (0.729, 1.254, 0.772), 0.049
                )
                for i in range(3):
                    beam(
                        "frame",
                        (s * 1.47, 1.166 + i * 3.483),
                        (-s * 1.47, 4.656 + i * 3.483),
                        0.117,
                        0.093,
                        t * 1.491,
                    )
        plate(
            "oxide",
            [
                (3.693, 0.661, -0.773, 0.622, 0.094),
                (5.698, 1.693, -1.737, 1.657, 0.169),
                (7.099, 1.693, -1.737, 1.657, 0.169),
            ],
            0.019,
        )
        plate(
            "iron",
            [
                (6.843, 1.754, -1.789, 1.721, 0.169),
                (7.118, 1.754, -1.789, 1.721, 0.169),
            ],
            0.011,
        )
        tube("frame", (-2.082, 3.933, -0.326), (0.0, 4.361, -0.202), 0.561, 0.687)
        for s in [-1, 1]:
            for i in range(5):
                box(
                    "rust",
                    (s * 1.728, 6.327, -1.327 + i * 0.661),
                    (0.107, 1.249, 0.089),
                )
        tube("jade", (0, 7.058, 0), (0, 11.25, 0), 0.516, 1.449, n=32)
        tube("oxide", (0, 11.246, 0), (0, 14.882, 0), 1.448, n=32)
        for h in [11.254, 11.826, 13.551, 14.293, 14.841]:
            tube("iron", (0, h - 0.054, 0), (0, h + 0.064, 0), 1.527, n=32)
        for k in range(18):
            with assembly((0, 0, 0), yaw=k * tau / 18):
                box("frame", (0, 12.991, 1.456), (0.073, 3.341, 0.086))
                for h in [11.563, 12.756, 14.632]:
                    tube("zinc", (0, h, 1.481), (0, h, 1.536), 0.041, n=7)
        tube("iron", (0, 14.874, 0), (0, 15.662, 0), 1.482, 0.639, n=32)
        pipe(
            [
                (0.0, 15.366, 0.0),
                (0.0, 16.67, 0.0),
                (-0.448, 17.169, 0.0),
                (-3.214, 17.169, 0.0),
                (-3.703, 16.61, 0.0),
                (-3.703, 9.157, 0.0),
            ],
            0.431,
            "zinc",
        )
        for j in range(3):
            x = -1.124 - j * 0.614
            tube("frame", (x, 17.169, 0), (x + 0.113, 17.169, 0.0), 0.487, n=24)
        # Maintenance ring and safety cage.
        with assembly((0, 11.106, 0), tilt=-pi / 2):
            turned(
                "iron",
                [(-0.142, 1.42), (-0.142, 2.391), (0.016, 2.391), (0.016, 1.42)],
                44,
            )
            for i in range(20):
                x, y = 2.302 * cos(i * tau / 20), 2.302 * sin(i * tau / 20)
                tube("hazard", (x, y, 0), (x, y, 1.173), 0.037, n=7)
                if i % 2 == 0:
                    tube(
                        "frame",
                        (x, y, -0.139),
                        (x * 0.59, y * 0.59, -1.392),
                        0.061,
                        n=8,
                    )
            for h in [0.117, 0.595, 1.159]:
                ring(0, 0, h, 2.309, 0.034, "hazard")
        with assembly((0, 10.648, 1.739)):
            ladder(4.318, 0.671, "frame")
        pipe(
            [
                (0.0, 13.247, 1.43),
                (0.0, 13.285, 3.277),
                (0, 12.413, 4.3),
                (0.0, 4.94, 4.3),
                (-1.329, 4.581, 4.269),
            ],
            0.316,
            "frame",
        )
    # Brick dust flue. A maintenance opening and broken cap interrupt the
    # taper. Leave the top open so the inner refractory lining reads.
    with assembly((-8.509, 0, -6.069)):
        box("slate", (0.0, 1.348, 0), (3.147, 3.336, 3.255), 0.067)
        box("chipped", (0.0, 2.813, 0), (3.278, 0.422, 3.378))
        with assembly((0.0, 0.0, 0.0), tilt=-pi / 2):
            turned(
                "brick",
                [(2.93, 1.463), (18.473, 0.83), (18.471, 0.596), (2.931, 0.719)],
                40,
            )
            for i in range(11):
                h = 3.535 + i * 1.423
                r = 1.475 - 0.04 * (h - 2.931)
                turned(
                    "iron",
                    [
                        (h, r - 0.054),
                        (h, r + 0.049),
                        (h + 0.133, r + 0.049),
                        (h + 0.133, r - 0.054),
                    ],
                    40,
                )
        for i in range(24):
            with assembly((0, 18.47, 0), yaw=tau * i / 24):
                for j in range(1 if i < 3 else 2 if i < 10 else 4):
                    box(
                        "hearth",
                        (0, 0.059 + 0.126 * j, 0.739),
                        (0.19, 0.121, 0.251),
                        0.006,
                    )
        with assembly((0.0, 0.0, 1.69)):
            box("ink", (0, 1.382, -0.055), (1.52, 2.066, 0.092))
            for i in range(12):
                box("iron", ((i - 5.5) * 0.116, 1.407, 0.031), (0.039, 2.016, 0.129))
            for h in [0.469, 1.329, 2.333]:
                box("rust", (0, h, 0.091), (1.716, 0.107, 0.11))
            wheel_valve(0.0, 1.327, 0.256, 0.312)
        pipe(
            [
                (1.0, 6.847, 0),
                (2.521, 6.847, 0),
                (3.277, 7.973, 0),
                (3.277, 12.376, 0),
                (6.674, 12.376, 0),
                (7.688, 11.557, 0),
                (7.688, 8.24, 0),
            ],
            0.461,
            "iron",
        )


def gallery():
    box("cement", (-0.022, DECK - 0.162, -1.462), (19.886, 0.313, 3.231))
    for n in range(12):
        x = -8.913 + 1.617 * n
        box("iron", (x, DECK - 0.37, -1.521), (0.136, 0.269, 3.181))
        box("jade", (x, DECK - 0.014, -1.591), (1.605, 0.031, 2.848), 0.005)
        box("iron", (x, DECK - 0.007, -1.553), (0.074, 0.058, 2.874))
    box("iron", (-0.112, DECK - 0.184, -3.087), (19.807, 0.378, 0.176))
    for a, b in [(-9.931, -5.671), (-4.141, 1.614), (3.681, 9.951)]:
        veranda(a, b, DECK, -2.975, "hazard", 1.116)
    for x in [-7.511, -1.25, 4.355]:
        cable((x, 7.889, -0.356), (x + 1.87, 7.417, -3.858), 0.564, 0.024)
        for side in [-1, 1]:
            cable(
                (x, 4.229, -1.51 + 0.109 * side),
                (x + 2.761, 4.211, -1.472 + 0.109 * side),
                0.399,
                0.017,
            )
    # Weigh bucket rails and upper chain motor. The hoist clears the belt.
    for s in [-1, 1]:
        x = -4.918 + s * 0.713
        girder(x, 3.681, -3.652, 7.716, "jade")
        box("frame", (x, 5.977, -3.392), (0.14, 0.165, 0.614))
        beam("frame", (x, 6.813), (x + s * 0.47, 7.339), 0.139, 0.144, -3.677)
        box("iron", (x, 0.255, -3.661), (0.377, 0.646, 0.378))
        ladder_x = x + s * 0.039
        for i in range(6):
            tube(
                "zinc",
                (ladder_x, 1.567 + i * 0.836, -3.547),
                (ladder_x, 1.567 + i * 0.836, -3.488),
                0.043,
                n=6,
            )
    with assembly((-4.919, 7.382, -3.693)):
        box("frame", (0, 0, 0), (2.933, 0.352, 0.447))
        box("jade", (0, -0.171, 0), (1.611, 0.526, 0.732))
        box("iron", (0, -0.316, 0.571), (1.151, 0.224, 0.487), tilt=-0.244)
        box("light", (0, -0.441, 0.568), (0.952, 0.058, 0.244), 0.006, tilt=-0.244)
        tube("iron", (-0.645, -0.468, 0.024), (0.639, -0.468, 0.024), 0.268, n=18)
        for j in range(13):
            x = -0.549 + j * 0.088
            tube("rust", (x, -0.471, 0), (x + 0.058, -0.471, 0), 0.291, n=16)
        for s in [-1, 1]:
            tube("frame", (0.594 * s, -0.465, 0), (0.635 * s, -0.465, 0), 0.358, n=24)
    box("iron", (-4.918, DECK + 0.329, -3.088), (1.508, 0.773, 0.132))
    box("hazard", (-4.918, DECK + 0.693, -3.029), (1.522, 0.104, 0.214))
    # Operator table and records. Lever and pointer can move independently.
    with assembly((2.641, DECK, -2.752)):
        box("iron", (0, 0.561, 0), (2.121, 1.187, 0.542))
        box("jade", (0, 0.904, 0.026), (2.198, 0.387, 0.612), 0.042)
        for x in [-0.851, 0.739]:
            box("frame", (x, 0.487, 0.277), (0.296, 0.688, 0.147), 0.018)
            for i in range(6):
                box(
                    "ink",
                    (x, 0.324 + i * 0.058, 0.356),
                    (0.194, 0.037, 0.04),
                    tilt=0.287,
                )
        box("jade", (0, 1.329, -0.061), (2.183, 0.646, 0.234), 0.026)
        for x in [-0.042, 0.443, 0.863]:
            pressure_gauge(x, 1.399, 0.172, 0.173, None if x == -0.042 else -1.273 * x)
            for k in range(4):
                tube(
                    ["stripe", "ink", "brass", "teal"][k],
                    (x - 0.159 + k * 0.096, 1.054, 0.069),
                    (x - 0.159 + k * 0.096, 1.149, 0.069),
                    0.038,
                    n=14,
                )
        box("ink", (-0.646, 1.401, 0.082), (0.346, 0.231, 0.076))
        tube("brass", (-0.646, 1.195, 0.014), (-0.646, 1.195, 0.195), 0.142)
        for s in [-1, 1]:
            tube(
                "iron",
                (-0.646 + 0.237 * s, 1.195, 0.04),
                (-0.646 + 0.237 * s, 1.195, 0.228),
                0.121,
            )
        for j in range(5):
            box(
                "hazard",
                (-0.216 + j * 0.111, 0.924, 0.339),
                (0.068, 0.124, 0.035),
                0.002,
                roll=-0.399,
            )
        pipe(
            [
                (0.77, 0.04, 0.134),
                (0.77, -0.549, 0.134),
                (-1.861, -0.549, 0.109),
                (-2.616, -0.606, 0.147),
            ],
            0.059,
            "ink",
        )
    with assembly((-8.124, DECK, -2.674)):
        box("boards", (0, 1.294, -0.117), (2.678, 1.191, 0.108))
        for s in [-1, 1]:
            box("timber", (s * 1.189, 0.931, -0.158), (0.094, 1.916, 0.124))
            box("timber", (0.0, 1.291 + 0.594 * s, -0.089), (2.811, 0.079, 0.161))
        for index, cell in enumerate([5, 13, 12, 8]):
            notice(
                cell,
                -0.954 + index * 0.629,
                1.329 - 0.126 * (index % 2),
                -0.037,
                0.572,
                0.084 - 0.078 * index,
            )
        cable((-1.0, 1.735, 0.105), (1.046, 1.848, 0.114), 0.308, 0.009)
        gooseneck(0.0, 1.966, -0.111)


def hoist():
    # The bucket's local floor is its origin. Three levels of uneven
    # aggregate sit inside the lip of a riveted tapered shell.
    plate(
        "iron",
        [(0.0, 0.399, -0.316, 0.294, 0.051), (0.076, 0.434, -0.347, 0.318, 0.077)],
        0.011,
    )
    for s in [-1, 1]:
        box("oxide", (s * 0.471, 0.319, 0), (0.057, 0.664, 0.753), roll=-s * 0.185)
        box("frame", (0, 0.318, s * 0.337), (0.984, 0.667, 0.047), tilt=s * 0.126)
        for j in range(5):
            tube(
                "zinc",
                ((j - 2) * 0.205, 0.549, s * 0.344),
                ((j - 2) * 0.205, 0.549, s * 0.428),
                0.023,
                n=6,
            )
        box("jade", (0, 0.62, s * 0.38), (1.149, 0.102, 0.093))
        box("iron", (s * 0.565, 0.647, -0.02), (0.091, 0.073, 0.881))
        box("jade", (s * 0.59, 0.428, 0.0), (0.072, 0.668, 0.208))
        tube("zinc", (s * 0.527, 0.614, 0.0), (s * 0.666, 0.614, 0.0), 0.084)
    save("weigh_bucket")
    rng = Random(91)
    for j in range(4):
        for i in range(6):
            x = (i - 2.5) * 0.147
            z = (j - 1.5) * 0.141
            y = 0.685 - 0.24 * abs(x) + rng.uniform(-0.046, 0.051)
            with assembly(
                (x, y, z), yaw=rng.random() * 2.0, roll=rng.uniform(-0.303, 0.303)
            ):
                radii = [rng.uniform(0.071, 0.162) for _ in range(7)]
                sizes = [
                    (-0.184, 0.843),
                    (-0.027, 1.0),
                    (0.037, 0.886),
                    (rng.uniform(0.068, 0.196), 0.367),
                ]
                sections = []
                for h, w in sizes:
                    sections.append(
                        [
                            (
                                r * w * cos(k * tau / 7) + h * 0.149,
                                h + rng.uniform(-0.031, 0.031),
                                r * w * sin(k * tau / 7),
                            )
                            for k, r in enumerate(radii)
                        ]
                    )
                loft(
                    rng.choice(["frame", "rust", "rebar", "iron", "spall"]),
                    sections,
                    bevel=0.003,
                )
    save("red_ore")
    for s in [-1, 1]:
        tube("iron", (s * 0.091, 0.0, 0), (s * 0.091, 0.0, 0.312), 0.039)
        box("stripe", (s * 0.086, 0, 0.352), (0.072, 0.087, 0.316), 0.015)
    tube("rubber", (-0.222, 0, 0.491), (0.219, 0, 0.491), 0.079, bevel=0.012)
    for x in [-0.234, 0.179]:
        tube("brass", (x, 0, 0.491), (x + 0.054, 0, 0.491), 0.085)
    save("dressing_lever")


def build():
    masonry()
    gallery()
    bed()
    cyclone()
    save("concentrator")
    trommel()
    hoist()
