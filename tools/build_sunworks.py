"""Old salt receiver and mirror drive. All dimensions in metres, Y up.

The gate faces local +Z. The upper control floor can be reached from
the iron stair past the salt drain tank. The two mirror joints are independent
so a serviceable collector can continue following the sun.
"""

from math import cos, sin, pi, tau
from random import Random

from architecture import cable, facade, gooseneck, pipe, steps, transom
from coachwork import emboss
from fittings import bolts, books, pressure_gauge, wheel_valve
from letterpress import frame, page
from mesh_parts import assembly, box, palette, panel, patch, plate, tube
from ruins import broken_floor, concrete, fall, pane
from substation import bushing
from town_materials import save

palette(silverplate="778990", receiver_tube="494342", pilot="cbe1cd")
CONTROL = 4.326
rng = Random(1326)


def railing(length, count):
    for j in range(count + 1):
        x = length * j / count
        box("iron", (x, 0.516, 0), (0.087, 1.036, 0.086), 0.004)
        box("rust", (x, 0.064, 0), (0.154, 0.099, 0.176), 0.004)
    for y, h, w, mat in [
        (0.082, 0.139, 0.067, "rust"),
        (0.483, 0.056, 0.052, "frame"),
        (1.017, 0.085, 0.096, "hazard"),
    ]:
        box(mat, (length / 2, y, 0), (length + 0.022, h, w), 0.007)


def shaft():
    # The hollow core narrows below the receiver. A band of missing
    # shuttering exposes the feed and return pipes at the north corner.
    plate(
        "cement",
        [
            (7.913, 3.456, -4.821, 1.739, 0.59),
            (12.77, 2.79, -4.26, 1.567, 0.437),
            (27.96, 2.062, -3.535, 1.296, 0.415),
            (35.01, 1.961, -3.413, 1.241, 0.388),
        ],
        0.023,
    )
    for s in [-1, 1]:
        for t in [-1, 1]:
            a = (3.181 * s, 8.148, -1.57 + 3.069 * t)
            b = (2.076 * s, 29.36, -1.088 + 2.14 * t)
            c = (1.939 * s, 35.089, -1.106 + 2.033 * t)
            tube("chipped", a, b, 0.662, 0.337, n=8)
            tube("spall", b, c, 0.338, 0.299, n=8)
        for j in range(14):
            y = 10.713 + 1.719 * j
            t = (y - 8.148) / 27
            x = (3.292 - t * 1.541) * s
            z = -1.487 + 0.36 * t
            box("oxide", (x, y, z), (0.077, 0.264, 3.711 - t), 0.013)
        # Two staggered insulated risers, clamps and an expansion loop.
        z = -1.119
        x = s * 3.693
        top = 30.283 + 1.16 * s
        pipe(
            [
                (x, 7.751, z),
                (x, top - 4.0, z),
                (x + 0.816 * s, top - 3.147, z),
                (x + 0.817 * s, top - 1.0, z),
                (x, top, z),
                (x, 35.323, z),
                (s * 1.623, 36.01, z),
            ],
            0.247,
            "zinc" if s < 0 else "rust",
        )
        for i in range(9):
            y = 9.052 + i * 2.98
            if top - 4.376 < y < top + 0.281:
                continue
            tube("frame", (x, y, z), (x, y + 0.177, z), 0.316, n=16)
            box("iron", (s * 2.823, y + 0.081, z), (1.819, 0.142, 0.338))
            tube("iron", (s * 2.167, y - 1.261, z), (x, y, z), 0.067, n=8)
    # Dark ventilation slots interrupt the old vertical slip forms.
    for j in range(3):
        y = 13.321 + j * 7.464
        with assembly((0, y, 1.589 - 0.016 * (y - 12.77))):
            box("frame", (0, 0, 0), (1.764, 2.96, 0.271))
            box("ink", (0, 0, 0.171), (1.593, 2.826, 0.091))
            for k in range(14):
                box(
                    "zinc",
                    (0, -1.221 + k * 0.192, 0.237),
                    (1.559, 0.046, 0.167),
                    0.004,
                    tilt=0.612,
                )
    for h, r in [(11.527, 3.863), (28.484, 3.0), (34.513, 3.824)]:
        plate(
            "spall",
            [
                (h - 0.184, r, -1.283 - r, -1.283 + r, 0.68),
                (h, r, -1.283 - r, -1.283 + r, 0.68),
            ],
            0.014,
        )
        for s in [-1, 1]:
            for j in [-1, 0, 1]:
                tube(
                    "rust",
                    (s * r * 0.84, h - 0.069, j * 1.625 - 1.26),
                    (s * (r - 1.32), h - 1.221, j * 1.625 - 1.26),
                    0.132,
                    n=8,
                )
    with assembly((0, 0, -1.137)):
        receiver()


def receiver():
    # Folded shields below the absorber protect the concrete from spilled
    # sunlight. Keep a dark gap between individual tube banks.
    for material, a, b, r1, r2 in [
        ("ink", 34.32, 35.41, 2.67, 3.497),
        ("bone", 35.41, 36.491, 3.497, 2.441),
        ("iron", 36.491, 42.81, 2.401, 2.401),
        ("oxide", 42.781, 43.04, 2.619, 3.05),
        ("bone", 43.04, 43.829, 3.05, 2.691),
        ("frame", 43.82, 44.2, 2.817, 2.768),
        ("iron", 44.2, 44.344, 2.985, 2.985),
    ]:
        tube(material, (0, a, 0), (0, b, 0), r1, r2, n=36, bevel=0.03)
    for i in range(12):
        with assembly((0, 0, 0), yaw=i * tau / 12):
            for j in range(8):
                x = (j - 3.5) * 0.144
                if i == 5 and j in [0, 1, 2]:
                    pipe(
                        [
                            (x, 36.384, 2.424),
                            (x, 38.2, 2.423),
                            (x - 0.412, 38.913, 3.173),
                        ],
                        0.063,
                        "rebar",
                    )
                else:
                    tube(
                        "receiver_tube",
                        (x, 36.461, 2.394),
                        (x, 42.824, 2.394),
                        0.066,
                        n=9,
                    )
            for y in [36.578, 42.701]:
                tube("zinc", (-0.587, y, 2.413), (0.587, y, 2.413), 0.136, n=10)
            tube("zinc", (0.622, 36.453, 2.4), (0.622, 42.873, 2.4), 0.055, n=8)
            box("frame", (0, 44.818, 2.823), (0.071, 1.073, 0.083))
            for h in [44.823, 45.336]:
                tube("hazard", (0, h, 2.823), (1.4115, h, 2.445), 0.043, n=8)
    tube("zinc", (0, 44.267, 0), (0, 47.712, 0), 0.139, 0.061, n=12)
    tube("redlight", (0, 47.711, 0), (0, 47.996, 0), 0.117, n=12)
    for s in [-1, 1]:
        pipe(
            [
                (s * 1.112, 44.26, 0.0),
                (s * 1.112, 45.343, 0.0),
                (s * 1.614, 45.636, 0.0),
                (s * 1.614, 45.971, 0.0),
            ],
            0.198,
            "rust",
        )


def jamb():
    # Overhead motor and folded segments of the damaged roller shutter.
    for s in [-1, 1]:
        x = 2.637 * s
        box("spall", (x, 2.027, 5.683), (0.613, 4.054, 0.844), 0.027)
        box("iron", (2.277 * s, 2.065, 5.896), (0.109, 4.13, 0.176), 0.012)
        box("frame", (2.322 * s, 2.002, 6.017), (0.144, 4.057, 0.133), 0.007)
        for j in range(5):
            box(
                "hazard",
                (x, 0.273 + 0.314 * j, 6.113),
                (0.426, 0.193, 0.021),
                0.001,
                roll=0.319 * s,
            )
    tube("frame", (-2.371, 3.773, 5.803), (2.371, 3.773, 5.803), 0.326, n=18)
    with assembly((0, 3.563, 5.944), roll=-0.064):
        for j in range(7):
            box(
                "teal" if j != 4 else "bone",
                (0, -0.133 * j, 0),
                (4.417, 0.13, 0.088),
                0.011,
            )
        box("iron", (0, -0.922, 0.0), (4.411, 0.15, 0.109))
        for j in range(5):
            box("zinc", (j - 2, -0.921, 0.074), (0.193, 0.059, 0.032), 0.004)
    box("marine", (-3.434, 1.584, 6.124), (0.493, 0.739, 0.159))
    box("ink", (-3.434, 1.584, 6.221), (0.29, 0.411, 0.031))
    for j in range(2):
        tube(
            "stripe" if j else "zinc",
            (-3.432, 1.493 + j * 0.184, 6.222),
            (-3.432, 1.493 + j * 0.184, 6.267),
            0.057,
        )
    pipe(
        [(-3.43, 1.927, 6.125), (-3.43, 3.631, 6.125), (-2.811, 3.915, 6.125)],
        0.029,
        "iron",
    )


def tank_bay():
    # The salt drain vessel is strapped into saddles rather than balancing
    # on a flat floor. An insulated flange and an open bleed cock at its end.
    for s in [-1, 1]:
        x = 1.293 * s
        box("cement", (x, 0.303, 0), (0.741, 0.606, 2.338), 0.022)
        box("frame", (x, 0.707, 0), (0.537, 0.291, 1.969), 0.013)
        for i in range(12):
            a = i * pi / 12
            tube(
                "zinc",
                (x, 1.593 + 1.201 * sin(a), 1.201 * cos(a)),
                (x, 1.593 + 1.201 * sin(a + pi / 12), 1.201 * cos(a + pi / 12)),
                0.064,
                n=8,
            )
        for z in [-1.183, 1.183]:
            box("zinc", (x, 1.113, z), (0.124, 1.036, 0.083))
            box("rust", (x, 0.63, z), (0.289, 0.186, 0.206))
        tube(
            "frame",
            (s * 1.982, 1.593, 0),
            (s * 2.129, 1.593, 0),
            1.262,
            n=28,
            bevel=0.014,
        )
        tube(
            "oxide",
            (s * 2.112, 1.593, 0),
            (s * 2.484, 1.593, 0),
            1.164,
            0.771,
            n=28,
            bevel=0.062,
        )
        with assembly((s * 2.441, 1.593, 0), yaw=s * pi / 2):
            tube("ink", (0, 0, 0), (0, 0, 0.213), 0.394, n=20)
            tube("iron", (0, 0, 0.192), (0, 0, 0.262), 0.517, n=20, bevel=0.012)
            bolts(0, 0, 0.248, 0.447, 14, 0.039, 0.062)
    tube("bone", (-2.04, 1.593, 0), (2.04, 1.593, 0), 1.18, n=32)
    for i in range(3):
        x = 0.59 * (i - 1)
        tube("frame", (x, 1.672, 0.94), (x, 1.672, 1.347), 0.144, n=18)
        pressure_gauge(x, 1.672, 1.34, 0.221, -0.457 + 0.679 * i)
    for z in [-0.413, 0.417]:
        pipe(
            [
                (1.939, 2.536, z),
                (1.939, 3.26, z),
                (2.281, 3.473, z),
                (3.144, 3.473, z),
                (3.429, 3.173, z),
                (3.429, 0.093, z),
            ],
            0.143,
            "iron",
        )
        tube("rust", (3.429, 0.96, z), (3.429, 1.319, z), 0.237, n=14)
        with assembly((3.564, 1.131, z), yaw=pi / 2):
            wheel_valve(0, 0, 0.197, 0.181)
    pipe(
        [
            (-0.453, 1.097, 1.082),
            (-0.453, 0.362, 1.082),
            (-0.453, 0.219, 1.397),
            (-0.453, 0.227, 1.549),
        ],
        0.059,
        "brass",
    )
    wheel_valve(-0.453, 0.804, 1.464, 0.212)
    box("ink", (-0.412, 0.05, 1.773), (1.22, 0.081, 0.692))
    for i in range(13):
        box(
            "rust",
            (-0.412 + 0.093 * (i - 6), 0.104, 1.773),
            (0.058, 0.042, 0.682),
            0.002,
        )


def hall():
    box("cement", (0, -0.452, 0), (12.219, 1.002, 12.116), 0.031)
    box("slab", (0, 0.063, 0), (11.911, 0.054, 11.934), 0.014)
    # Break the lee corner and expose the reinforcement to the dunes.
    for s in [-1, 1]:
        with assembly((s * 5.981, 0.0, 0.0), yaw=pi / 2 * s):
            facade(
                11.96,
                4.223,
                "cement",
                [(-2.67, 4.076, 1.308, 3.59), (2.581, 4.238, 1.308, 3.59)],
                0.326,
            )
            for central, width in [(-2.67, 4.076), (2.581, 4.238)]:
                for j in range(3):
                    with assembly((central + (j - 1) * width / 3, 2.443, -0.068)):
                        pane(rng, width / 3, 2.282, "iron", 0.631 if s > 0 else 0.216)
            for x in [-5.613, 0.083, 5.619]:
                box("spall", (x, 2.022, 0.099), (0.597, 4.326, 0.411))
                box("oxide", (x, 1.108, 0.331), (0.618, 0.721, 0.071), 0.004)
        x = 4.37 * s
        box("slab", (x, 2.024, 5.683), (2.863, 4.169, 0.439))
        box("oxide", (x, 1.122, 5.935), (2.917, 0.769, 0.044), 0.003)
        box("frame", (x, 2.736, 5.949), (1.964, 0.862, 0.181), 0.007)
        for j in range(9):
            box(
                "teal",
                (x, 2.375 + j * 0.091, 6.087),
                (1.817, 0.041, 0.172),
                0.003,
                tilt=0.41,
            )
    jamb()
    box("chipped", (0, 2.058, -5.823), (11.774, 4.131, 0.33))
    for x in [-5.561, -2.893, 2.918, 5.529]:
        box("cement", (x, 2.036, -5.539), (0.463, 4.172, 0.43))
    with assembly((-0.038, 0.095, -2.573)):
        tank_bay()
    # Two suspended lines below the stair landing.
    for j in range(3):
        z = -4.328 + j * 0.328
        tube(
            "rust" if j == 0 else "iron",
            (-5.781, 3.678, z),
            (5.814, 3.678, z),
            0.113,
            n=12,
        )
    # The top landing spans the full width only beyond the last riser.
    with assembly((-4.251, 0.09, 4.472), yaw=pi / 2):
        steps(7.173, CONTROL - 0.09, 1.698, 25, "iron")
    box("slab", (-4.462, CONTROL - 0.144, -4.379), (3.019, 0.288, 3.357))
    box("chipped", (1.492, CONTROL - 0.163, 0), (8.986, 0.326, 11.978))
    with assembly((-2.93, CONTROL, -2.483), yaw=-pi / 2):
        railing(8.22, 5)
    with assembly((-5.836, CONTROL, -2.622)):
        railing(0.626, 1)
    # Outside stringer, cable tray, the two skids of the transformer.
    for z in [-4.142, -0.08, 3.536]:
        box("rust", (0, 3.907, z), (5.942, 0.232, 0.191), 0.007)
    for z in [1.673, 3.404]:
        box("frame", (4.188, 0.244, z), (2.342, 0.276, 0.36))
    box("teal", (4.179, 1.061, 2.545), (1.621, 1.549, 2.543), 0.093)
    box("iron", (4.179, 1.881, 2.545), (1.831, 0.136, 2.754))
    for i in range(16):
        box("marine", (3.289, 1.012, 1.423 + 0.149 * i), (0.372, 1.169, 0.06), 0.006)
    for j in range(3):
        z = 1.691 + j * 0.77
        bushing(4.131, 1.94, z)
        cable((4.131, 2.962, z), (5.544, 3.856, z - 0.334), 0.317, 0.029)
    box("frame", (4.132, 1.125, 3.871), (0.91, 0.759, 0.226))
    wheel_valve(4.122, 1.12, 4.169, 0.269)
    for z in [2.136, -0.811, -4.451]:
        box("iron", (-0.792, 3.745, z), (0.423, 0.159, 1.513))
        for x in [-0.891, -0.696]:
            tube("light", (x, 3.641, z - 0.651), (x, 3.641, z + 0.651), 0.046, n=10)
    fall(rng, 4.693, 0.077, -3.691, 0.661, 1.425, 0.282, 22)
    gallery()


def gallery():
    # Precast bridge, service corridor and projecting octagonal instrument
    # room. The slab on the west side has fallen away above the louvres.
    for s in [-1, 1]:
        x = 5.62 * s
        for z in [-5.533, -2.966]:
            box("chipped", (x, 6.208, z), (0.577, 3.846, 0.556))
    with assembly((0, CONTROL, -5.99), yaw=pi):
        facade(11.948, 3.853, "brick", [(0, 9.681, 0.987, 3.267)], 0.26)
        for j in range(7):
            with assembly(((j - 3) * 1.383, 2.127, -0.115)):
                pane(rng, 1.383, 2.28, "frame", 0.454)
    box("brick", (-5.759, 6.217, -4.262), (0.346, 3.782, 2.973))
    box("cement", (5.758, 6.227, -3.051), (0.441, 3.81, 5.793))
    with assembly((1.362, CONTROL, -0.254), yaw=pi):
        facade(8.717, 3.836, "plaster", [(2.818, 1.726, 0, 2.667)], 0.242)
        for s in [-1, 1]:
            box("timber", (2.818 + s * 0.862, 1.374, 0.083), (0.101, 2.74, 0.149))
        box("timber", (2.818, 2.709, 0.089), (1.814, 0.127, 0.21))
    # Long observation windows, open to the gallery through one actual door.
    for x in [-2.834, 5.676]:
        with assembly((x, CONTROL, 2.847), yaw=-pi * 0.5 if x < 0 else pi * 0.5):
            facade(6.172, 3.827, "oxide", [(0, 5.198, 1.076, 3.236)], 0.234)
            transom(0, 2.156, 0, 5.198, 2.16, 4, "frame", "pane")
    with assembly((1.428, CONTROL, 5.941)):
        facade(
            8.626,
            3.81,
            "bone",
            [(-1.024, 5.706, 0.919, 3.22), (2.986, 1.448, 0.0, 2.601)],
            0.236,
        )
        transom(-1.024, 2.0695, 0, 5.706, 2.301, 5, "marine", "pane")
        gooseneck(2.976, 2.938, 0.0)
    # An open corner on the observation deck gives a view straight down
    # the turbine road. The balustrade follows the torn edge of the slab.
    concrete(
        "cement",
        [
            (-3.147, 5.762),
            (6.075, 5.762),
            (6.075, 7.644),
            (5.282, 8.437),
            (-2.433, 8.437),
            (-3.147, 7.646),
        ],
        CONTROL,
        0.266,
    )
    with assembly((-2.411, CONTROL, 8.361)):
        railing(7.726, 5)
    for x in [-3.07, 6.001]:
        with assembly((x, CONTROL, 5.943), yaw=-pi / 2):
            railing(1.684, 1)
        s = 1 if x < 0 else -1
        tube(
            "hazard",
            (x, CONTROL + 1.02, 7.627),
            (x + s * 0.687, CONTROL + 1.02, 8.361),
            0.053,
            n=10,
        )
        tube(
            "frame",
            (x, CONTROL + 0.482, 7.627),
            (x + s * 0.687, CONTROL + 0.482, 8.361),
            0.042,
            n=8,
        )
    for x in [-2.772, 0.138, 2.889, 5.633]:
        tube("frame", (x, 2.519, 5.993), (x, 4.111, 7.641), 0.12, n=8)
    for x in [-2.669, 5.614]:
        box("oxide", (x, 7.945, 6.381), (0.155, 0.166, 1.592))
    box("oxide", (1.414, 7.932, 7.116), (9.26, 0.247, 0.155))
    for j in range(18):
        box(
            "frame",
            (-2.741 + 0.49 * j, 8.085, 6.376),
            (0.237, 0.061, 1.478),
            0.004,
            roll=0.236,
        )
    box("cement", (1.498, 8.267, -0.109), (9.347, 0.337, 12.692), 0.016)
    box("spall", (-4.591, 8.253, -3.589), (2.928, 0.404, 5.673), 0.028)
    with assembly((-3.199, 0, -0.772), yaw=-pi / 2):
        broken_floor(rng, -0.773, 3.463, 0.0, 2.881, 8.426, "spall", 0.303, 9)
    for x in [-2.383, 0.178, 2.781, 5.273]:
        box("teal", (x, 8.032, 2.771), (0.181, 0.181, 5.814), 0.011)
    for x in [-0.568, 3.481]:
        box("ink", (x, 7.851, 3.02), (0.397, 0.156, 2.237), 0.023)
        for d in [-1, 1]:
            tube(
                "light",
                (x + d * 0.093, 7.789, 2.037),
                (x + d * 0.093, 7.789, 4.003),
                0.036,
                n=10,
            )


def switchgear():
    # The high-current isolator is to the right of the meter. Deep bezels,
    # a ball-ended handle and numbered enamel sectors are built at hand scale.
    box("ink", (0, 0.099, 0), (2.934, 0.19, 0.787), 0.029)
    box("marine", (0, 0.541, -0.032), (2.853, 0.817, 0.707), 0.066)
    for s in [-1, 1]:
        for j in range(2):
            x = 1.027 * s
            y = 0.371 + 0.327 * j
            box("frame", (x, y, 0.331), (0.718, 0.287, 0.037))
            for i in range(5):
                box(
                    "ink",
                    (x, y - 0.099 + 0.049 * i, 0.363),
                    (0.632, 0.028, 0.029),
                    0.002,
                )
    box("timber", (0, 0.919, 0.071), (3.072, 0.131, 1.176), 0.022)
    box("teal", (0, 1.292, -0.088), (2.682, 0.682, 0.454), 0.044)
    box("ink", (0, 1.327, 0.149), (2.548, 0.594, 0.039), 0.016)
    for s in [-1, 1]:
        for j in range(2):
            pressure_gauge(
                0.517 * s, 1.171 + 0.291 * j, 0.197, 0.109, 0.517 * sin(j + s * 0.481)
            )
        for j in range(3):
            x = s * (0.753 + 0.194 * j)
            tube("zinc", (x, 1.536, 0.168), (x, 1.536, 0.212), 0.057, n=16)
            tube(
                "pilot", (x, 1.536, 0.213), (x, 1.536, 0.249), 0.041, n=14, bevel=0.007
            )
            if s < 0:
                tube("iron", (x, 1.241, 0.167), (x, 1.241, 0.222), 0.079, n=12)
                tube(
                    "oxide" if j == 0 else "zinc",
                    (x, 1.241, 0.225),
                    (x, 1.241, 0.264),
                    0.048,
                    n=16,
                    bevel=0.006,
                )
    y = 1.34
    tube("brass", (0, y, 0.147), (0, y, 0.232), 0.317, n=40, bevel=0.008)
    tube("milk", (0, y, 0.231), (0, y, 0.236), 0.293, n=40)
    for j in range(41):
        a = -2.143 + 4.286 * j / 40
        box(
            "ink" if j < 35 else "stripe",
            (0.253 * sin(a), y + 0.253 * cos(a), 0.238),
            (0.008, 0.047 if j % 5 == 0 else 0.021, 0.004),
            0,
            roll=-a,
        )
    for j in range(5):
        a = 1.0715 * (j - 2)
        emboss(
            "ink",
            (0.181 * sin(a), y + 0.181 * cos(a), 0.241),
            str(j * 25),
            0.033,
            0.088,
            0.002,
        )
    emboss("ink", (0, y - 0.103, 0.241), "%", 0.037, 0.06, 0.002)
    tube("frame", (0, y, 0.233), (0, y, 0.272), 0.039, n=18)
    box("hazard", (0.946, 1.259, 0.183), (0.493, 0.337, 0.047))
    for s in [-1, 1]:
        box("iron", (0.946 + s * 0.154, 1.263, 0.235), (0.052, 0.231, 0.118))
    for i in range(7):
        a = i * 0.145 - 0.494
        box(
            "oxide" if i in [0, 2] else "ink",
            (a, 0.989, 0.476),
            (0.098, 0.023, 0.171),
            0.006,
        )
        box("bone", (a, 1.006, 0.456 + (i % 2) * 0.044), (0.067, 0.031, 0.054))
    books(-1.013, 0.986, 0.42, ["wine", "marine"])
    # A crease in the service chart catches light from the west windows.
    with assembly((1.091, 0.994, 0.434), tilt=-pi / 2, yaw=0.123):
        page(12, 0.342, 0.271, 0.006)


def machine_room():
    with assembly((0.724, 0.0, 4.354), yaw=pi):
        switchgear()
    for j in range(4):
        x = 1.227 + j * 1.151
        box("marine", (x, 1.311, 0.404), (1.146, 2.591, 0.713), 0.043)
        box("teal", (x, 1.32, 0.786), (1.056, 2.433, 0.086))
        box("ink", (x, 1.899, 0.838), (0.887, 0.434, 0.059))
        for s in [-1, 1]:
            pressure_gauge(x + s * 0.206, 1.893, 0.892, 0.166, 0.994 * cos(j * 5 + s))
        for k in range(8):
            box(
                "frame",
                (x, 0.316 + 0.078 * k, 0.831),
                (0.814, 0.051, 0.059),
                0.003,
                tilt=0.26,
            )
        pipe(
            [
                (x + 0.277, 1.226, 0.835),
                (x + 0.277, 1.226, 0.949),
                (x + 0.277, 1.557, 0.949),
                (x + 0.277, 1.557, 0.832),
            ],
            0.031,
            "iron",
        )
        cable((x - 0.107, 2.617, 0.233), (x + 0.746, 3.676, 0.247), 0.569, 0.022, "ink")
    for p in [(1.281, 2.251, 0.866), (4.658, 2.251, 0.866)]:
        box("hazard", p, (0.421, 0.104, 0.026), 0.002)
    with assembly((5.418, 1.477, 1.942), yaw=-pi / 2):
        box("slab", (0, -0.58, -0.014), (1.832, 1.614, 0.096))
    with assembly((-2.553, 1.579, 0.342), yaw=pi / 2):
        frame(13, 0.492)
    # The empty operator's chair was dragged back from the service hatch.
    with assembly((2.983, 0, 2.336), yaw=-0.764):
        for i in range(5):
            with assembly((0, 0.0, 0), yaw=i * tau / 5):
                tube("ink", (0, 0.133, 0), (0.353, 0.071, 0), 0.031, n=8)
                tube(
                    "rubber", (0.338, 0.046, -0.016), (0.338, 0.046, 0.021), 0.041, n=11
                )
        tube("iron", (0, 0.113, 0), (0, 0.49, 0), 0.076, n=16)
        box("wine", (0, 0.514, 0), (0.623, 0.167, 0.543), 0.06)
        box("frame", (0, 0.694, 0.299), (0.156, 0.506, 0.065), 0.021, tilt=0.107)
        box("wine", (0, 0.916, 0.292), (0.612, 0.367, 0.103), 0.039, tilt=0.144)
    for j in range(8):
        with assembly(
            (rng.uniform(3.06, 5.18), 0.012, rng.uniform(1.346, 3.219)),
            yaw=rng.uniform(-0.716, 1.0),
            tilt=-pi / 2,
        ):
            page(13 if j % 3 else 14, 0.191, 0.272)


def isolator():
    for s in [-1, 1]:
        box("iron", (0.109 * s, 0.0, 0.109), (0.041, 0.047, 0.298))
    tube("zinc", (-0.176, 0, 0.0), (0.176, 0, 0.0), 0.044, n=12)
    tube("stripe", (-0.151, 0, 0.251), (0.151, 0, 0.251), 0.057, n=20, bevel=0.017)


def pointer():
    panel(
        "oxide",
        [(-0.018, -0.073), (0.017, -0.073), (0.005, 0.257), (-0.003, 0.257)],
        0,
        0.014,
    )
    tube("ink", (0, 0, 0), (0, 0, 0.037), 0.022, n=16)


def pedestal():
    # Centred on the azimuth bearing. The pile reaches through drifted sand
    # to bedrock, whereas the service box is mounted next to the pinion.
    tube("cement", (0, -10.214, 0), (0, -1.174, 0), 0.498, 0.36, n=12)
    tube("rust", (0, -2.736, 0), (0, -0.277, 0), 0.297, 0.237, n=12)
    tube("oxide", (0, -1.127, 0), (0, -0.321, 0), 0.302, 0.293, n=12)
    for y in [-2.173, -0.653]:
        tube("zinc", (0, y, 0), (0, y + 0.153, 0), 0.392, n=16, bevel=0.019)
    tube("frame", (0, -0.398, 0), (0, -0.236, 0), 0.471, n=18)
    for j in range(8):
        a = j * tau / 8
        tube(
            "iron",
            (0.373 * sin(a), -0.459, 0.373 * cos(a)),
            (0.373 * sin(a), -0.211, 0.373 * cos(a)),
            0.041,
            n=6,
        )
    box("teal", (0.439, -1.723, 0), (0.354, 0.861, 0.518), 0.043)
    for j in range(7):
        box(
            "frame", (0.638, -1.973 + 0.079 * j, 0), (0.07, 0.039, 0.351), 0, roll=-0.21
        )
    tube("ink", (0.213, -4.839, 0.193), (0.467, -2.08, 0.143), 0.027, n=8)
    pipe(
        [(0.398, -1.293, 0), (0.611, -1.051, 0), (0.482, -0.553, 0), (0.17, -0.51, 0)],
        0.029,
        "ink",
    )


def yoke():
    tube("frame", (0, -0.271, 0), (0, -0.074, 0), 0.497, n=22, bevel=0.022)
    for i in range(14):
        a = tau * i / 14
        box(
            "iron",
            (0.491 * cos(a), -0.169, 0.491 * sin(a)),
            (0.081, 0.141, 0.106),
            0.009,
            yaw=-a,
        )
    for s in [-1, 1]:
        tube("rust", (s * 0.069, -0.103, -0.207), (s * 0.679, 0, 0), 0.137, n=10)
        tube("iron", (0.487 * s, 0, 0), (0.766 * s, 0, 0), 0.178, n=18, bevel=0.019)
    box("oxide", (0.459, -0.041, -0.36), (0.387, 0.301, 0.46), 0.041)


def mirrors(missing=(), cracked=()):
    # Twelve individual cassettes. Missing panes leave a bright clip at
    # each corner and an opening all the way through the lattice.
    for x in [-2.658, -1.331, 0, 1.331, 2.658]:
        box("frame", (x, 0, 0.239), (0.061, 3.228, 0.098), 0.003)
    for y in [-1.552, -0.527, 0.527, 1.552]:
        box("zinc", (0, y, 0.277), (5.373, 0.061, 0.082), 0.002)
    box("iron", (0, 0, 0.048), (5.12, 0.176, 0.136))
    for s in [-1, 1]:
        for d in [-1, 1]:
            tube(
                "zinc",
                (s * 0.613, 0.0, -0.104),
                (s * 2.597, d * 1.508, 0.214),
                0.041,
                n=6,
            )
        tube("frame", (0.669 * s, 0, 0), (0.752 * s, 0, 0), 0.249, n=18)
    for j in range(3):
        for i in range(4):
            k = j * 4 + i
            x, y = (i - 1.5) * 1.324, (j - 1) * 1.037
            with assembly((x, y, 0.349)):
                if k in missing:
                    for s in [-1, 1]:
                        box("rust", (s * 0.575, 0.436, 0), (0.177, 0.061, 0.037), 0.002)
                    continue
                if k in cracked:
                    panel(
                        "ink",
                        [
                            (-0.64, -0.494),
                            (0.64, -0.494),
                            (0.64, 0.18),
                            (0.163, -0.063),
                            (-0.12, 0.195),
                            (-0.48, 0.456),
                            (-0.64, 0.39),
                        ],
                        -0.026,
                        0.041,
                    )
                    panel(
                        "silverplate",
                        [
                            (-0.613, -0.479),
                            (0.611, -0.479),
                            (0.619, 0.128),
                            (0.189, -0.142),
                            (-0.177, 0.141),
                            (-0.488, 0.418),
                            (-0.617, 0.37),
                        ],
                        0.004,
                        0.012,
                    )
                else:
                    box("iron", (0, 0, -0.023), (1.294, 1.018, 0.042), 0.004)
                    patch(
                        "silverplate",
                        1,
                        1,
                        lambda u, v: ((u - 0.5) * 1.259, (v - 0.5) * 0.985, 0.003),
                    )
                for s in [-1, 1]:
                    box("zinc", (s * 0.591, -0.479, 0.016), (0.057, 0.064, 0.037), 0)
    tube("iron", (0, -1.51, 0.124), (0, 1.52, 0.124), 0.092, n=8)


if __name__ == "__main__":
    hall()
    with assembly((0, CONTROL, 0)):
        machine_room()
    save("salt_house")
    shaft()
    save("collector")
    isolator()
    save("isolator")
    pointer()
    save("power_needle")
    pedestal()
    save("solar_pile")
    yoke()
    save("slew_ring")
    mirrors()
    save("heliostat")
    mirrors([2, 4, 8], [5, 7, 9])
    save("spalled")
    mirrors([0, 1, 3, 4, 6, 7, 10, 11], [2, 5, 9])
    save("scorched")
