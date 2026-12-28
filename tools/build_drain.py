"""Municipal drainage works built into the old city's broken tram cut.

The dry deck is the origin, z points inland. Rungs are spaced by 306 mm
from the top down. The play test checks each palm against these stations.
"""

from math import cos, pi, sin, tau
from random import Random

from architecture import cable, gooseneck, pipe
from fittings import bolts, pressure_gauge, ring, wheel_valve
from mesh_parts import assembly, beam, box, loft, tube
from ruins import concrete
from town_materials import save


def descent(count):
    for side in [-1, 1]:
        x = 0.468 * side
        foot = -count * 0.306 - 0.158
        # Riveted channels, bent extensions above the landing, worn tread ends.
        box("hazard", (x, foot / 2, 0.017), (0.099, -foot, 0.109), 0.011)
        box("iron", (x, foot / 2, 0.076), (0.032, -foot, 0.043), 0.004)
        pipe(
            [
                (x, -0.09, 0),
                (x, 0.853, 0),
                (x, 1.014, 0.05),
                (x, 1.114, 0.19),
                (x, 1.114, 0.432),
                (x, 1.051, 0.54),
                (x, 0.924, 0.581),
                (x, 0, 0.581),
            ],
            0.022,
            "hazard",
        )
        tube("ink", (x, 0.245, 0.003), (x, 0.711, 0.003), 0.0235, n=14)
        for k in range(0, count + 1, 4):
            y = -k * 0.306 - 0.08
            box("frame", (x, y, 0.231), (0.073, 0.103, 0.47))
            box("zinc", (x, y, 0.431), (0.213, 0.216, 0.047), 0.007)
            for h in [-0.044, 0.044]:
                tube("zinc", (x, y + h, -0.052), (x, y + h, -0.027), 0.016, n=6)
            if k % 8 == 0:
                box("milk", (x, y - 0.097, -0.041), (0.094, 0.128, 0.009), 0)
    for k in range(count + 1):
        y = -0.306 * k - 0.039
        tube("frame", (-0.506, y, 0), (0.506, y, 0), 0.017, n=16, bevel=0.002)
        for d in [-1, 1]:
            tube("zinc", (0.067 * d, y, 0), (0.345 * d, y, 0), 0.018, n=18, bevel=0.001)
            tube("frame", (0.4 * d, y, 0), (0.436 * d, y, 0), 0.046, n=12)
        if k % 2 == 0:
            tube("hazard", (-0.067, y, 0), (0.067, y, 0), 0.018, n=14)


def jetty():
    rng = Random(239)
    for side in [-1, 1]:
        x = side * 1.091
        # Bolted I sections and cross-braced supports, set in the bank.
        for h in [-0.361, -0.104]:
            box("iron", (x, h, 3.048), (0.24, 0.041, 5.676), 0.005)
        box("rust", (x, -0.229, 3.048), (0.041, 0.246, 5.64))
        for z in [0.663, 2.585, 5.072]:
            depth = {0.663: 11.9, 2.585: 9.336, 5.072: 3.486}[z]
            tube("frame", (x, -depth, z), (x, -0.258, z), 0.108, n=14)
            box("iron", (x, -0.396, z), (0.394, 0.068, 0.416))
            for t in range(4):
                y = -0.521 - t * 2.46
                if -y < depth:
                    tube("zinc", (x, y, z), (x, y + 0.086, z), 0.134, n=12)
        for k in range(4):
            y = -0.391 - k * 2.451
            z0, z1 = (0.706, 2.565) if k % 2 else (2.565, 0.706)
            tube("rust", (x, y, z0), (x, y - 2.405, z1), 0.055, n=8)
        for z in [0.33, 1.61, 3.051, 4.369, 5.625]:
            box("iron", (x, -0.016, z), (0.243, 0.091, 0.246), 0.01)
            tube("frame", (x, -0.035, z), (x, 1.051, z), 0.039, n=12)
            tube("hazard", (x, 0.537, z), (x, 0.716, z), 0.044, n=12)
        for y, mat in [(0.454, "iron"), (1.061, "hazard")]:
            pipe(
                [
                    (x, y, 5.639),
                    (x, y, 0.394),
                    (side * 0.933, y, 0.245),
                    (side * 0.489, y, 0.245),
                ],
                0.035,
                mat,
            )
        box("oxide", (x, 0.079, 3.016), (0.043, 0.157, 5.582))
    for k in range(10):
        z = 0.337 + k * 0.603
        box("frame", (0, -0.183, z), (2.37, 0.166, 0.132))
    for k in range(29):
        z = 0.325 + 0.188 * k
        mat = rng.choice(["boards", "timber", "plank", "plank", "boards"])
        box(mat, (0.0, -0.048, z), (2.243, 0.096, 0.18), 0.006)
        for d in [-1, 1]:
            tube("iron", (d * 0.923, -0.003, z), (d * 0.923, 0.003, z), 0.018, n=6)
    for z, y in [(5.871, -0.01), (6.218, -0.185), (6.56, -0.343)]:
        box("iron", (0, y - 0.06, z), (2.016, 0.12, 0.351), 0.007)
        box("hazard", (0, y, z + 0.139), (2.007, 0.009, 0.059), 0.0)
        for j in range(21):
            box(
                "zinc",
                (-0.954 + 0.094 * j, y + 0.003, z - 0.03),
                (0.041, 0.009, 0.167),
                0.002,
                yaw=0.238,
            )
    for k in range(5):
        y = -0.551 - 2.281 * k
        box("frame", (0, y, 0.491), (2.287, 0.125, 0.129), 0.008)
        beam("rust", (-1.082, y), (1.087, y - 2.236), 0.083, 0.064, 0.762)
        beam("iron", (1.082, y), (-1.087, y - 2.236), 0.073, 0.062, 0.653)
    for d in [-1, 1]:
        x = 0.469 * d
        box("frame", (x, -5.189, 0.479), (0.113, 10.309, 0.091))
    descent(34)


def throw_ring():
    # A canvas life ring with a slack grab line. Four bindings are stitched
    # through the cork and surround the line, instead of intersecting it.
    def at(t, r, z=0):
        return (r * sin(t), r * cos(t), z)

    for i in range(56):
        a = i * tau / 56
        b = (i + 1) * tau / 56
        m = "milk" if (i + 2) % 14 < 4 else "stripe"
        tube(m, at(a, 0.348), at(b, 0.348), 0.084, n=12)
        tube(
            "burlap",
            at(a, 0.464 - 0.023 * cos(4 * a), 0.021),
            at(b, 0.464 - 0.023 * cos(4 * b), 0.021),
            0.013,
            n=6,
        )
    for i in range(4):
        a = i * pi / 2
        for sign in [1, -1]:
            tube("cloth", at(a, 0.414, 0.053 * sign), at(a, 0.457, 0.019), 0.017, n=7)
    box("zinc", (0, 0.316, -0.012), (0.049, 0.231, 0.26))
    box("iron", (0, 0.421, -0.149), (0.055, 0.173, 0.041))


def centrifugal_pump():
    # Bedplate, volute, cooling fins, motor and coupling in a perforated guard.
    box("iron", (0.0, 0.062, 0), (0.824, 0.124, 1.828), 0.015)
    for d in [-1, 1]:
        box("frame", (0, 0.154, d * 0.476), (0.684, 0.161, 0.239), 0.011)
        for x in [-0.294, 0.294]:
            tube("zinc", (x, 0.208, d * 0.476), (x, 0.259, d * 0.476), 0.039, n=6)
    y = 0.492
    for mat, front, back, r, r2 in [
        ("frame", 0.036, 0.217, 0.159, 0.172),
        ("jade", 0.188, 0.28, 0.172, 0.277),
        ("teal", 0.246, 0.769, 0.253, 0.253),
        ("jade", 0.72, 0.782, 0.288, 0.291),
        ("marine", 0.78, 0.927, 0.291, 0.211),
        ("ink", 0.903, 0.937, 0.188, 0.188),
        ("iron", -0.337, 0.021, 0.086, 0.076),
        ("oxide", -0.717, -0.311, 0.246, 0.299),
        ("rust", -0.721, -0.649, 0.323, 0.323),
    ]:
        tube(mat, (0, y, front), (0, y, back), r, r2, n=22, bevel=0.012)
    for i in range(21):
        a = i * tau / 21
        box(
            "jade",
            (0.263 * cos(a), y + 0.263 * sin(a), 0.487),
            (0.054, 0.027, 0.426),
            0.003,
            roll=a,
        )
    for i in range(-4, 5):
        w = (0.171**2 - (i * 0.037) ** 2) ** 0.5
        box("zinc", (i * 0.037, y, 0.939), (0.011, 2 * w, 0.007), 0.002)
    bolts(0, y, -0.738, 0.28, 12, 0.022, 0.034)
    for i in range(19):
        a = (i - 9) * 0.158
        tube(
            "hazard",
            (0.154 * sin(a), y + 0.154 * cos(a), -0.303),
            (0.154 * sin(a), y + 0.154 * cos(a), 0.027),
            0.011,
            n=7,
        )
    box("jade", (0, 0.782, 0.474), (0.294, 0.124, 0.247), 0.014)
    tube("brass", (0, 0.66, -0.439), (0, 0.964, -0.439), 0.038, n=10)
    pressure_gauge(0, 1.071, -0.437, 0.156, -0.81)
    pipe(
        [
            (-0.14, 0.589, -0.614),
            (-0.433, 0.589, -0.614),
            (-0.666, 0.796, -0.614),
            (-0.666, 0.796, 3.173),
            (-0.666, -0.91, 3.799),
        ],
        0.111,
        "frame",
    )
    pipe(
        [(0, y, -0.688), (0, y, -1.261), (0, 0.347, -1.419), (0, -9.963, -1.419)],
        0.136,
        "marine",
    )
    for k in range(7):
        h = -1.428 * k - 0.391
        for s in [-1, 1]:
            tube(
                "rust",
                (0, h + 0.008 * s, -1.419),
                (0, h + 0.073 * s, -1.419),
                0.201,
                n=18,
            )
        for j in range(8):
            a = j * pi * 0.25
            x, z = 0.17 * cos(a), -1.419 + 0.17 * sin(a)
            tube("zinc", (x, h - 0.096, z), (x, h + 0.096, z), 0.016, n=6)
        if k % 2 == 0:
            tube("iron", (0, h, -1.36), (0, h, 0.63), 0.043, n=8)
    tube("iron", (0, -9.763, -1.419), (0, -10.042, -1.419), 0.14, 0.281, n=16)
    for j in range(16):
        a = j * pi / 8
        x, z = 0.245 * sin(a), -1.419 + 0.245 * cos(a)
        tube("zinc", (x, -10.033, z), (x, -10.475, z), 0.019, n=7)
    tube("frame", (0, -10.475, -1.419), (0, -10.43, -1.419), 0.277, n=16)


def flood_ruler():
    # Inlaid 10 cm marks, with a long black index at each full metre.
    box("iron", (0, -5.03, 0.0), (0.332, 9.974, 0.175))
    for metre in range(10):
        h = -0.515 - metre
        box(
            "milk" if metre % 2 else "hazard",
            (0, h, -0.097),
            (0.289, 0.989, 0.023),
            0.005,
        )
        for i in range(10):
            length = 0.093 if i % 5 else (0.184 if i else 0.27)
            box(
                "ink",
                ((length - 0.283) * 0.5, h + 0.462 - 0.1 * i, -0.111),
                (length, 0.035, 0.008),
                0.002,
            )
        for j in range(2):
            tube(
                "frame",
                (0.101, h + 0.356 - 0.712 * j, -0.118),
                (0.101, h + 0.356 - 0.712 * j, -0.098),
                0.014,
                n=6,
            )


def pump_station():
    jetty()
    with assembly((-1.615, 0.031, 1.887)):
        box("iron", (0, -0.092, -0.086), (1.106, 0.16, 2.217))
        for z in [-0.861, 0.806]:
            box("frame", (0.415, -0.186, z), (1.723, 0.141, 0.139))
            tube("rust", (0.549, -1.473, -0.99), (-0.427, -0.208, z), 0.052, n=8)
        centrifugal_pump()
    with assembly((1.483, 0.0, 0.49)):
        flood_ruler()
    for i in range(4):
        y = -0.766 - i * 2.461
        box("frame", (1.24, y, 0.527), (0.791, 0.139, 0.113))
    with assembly((1.207, 0.571, 1.073), yaw=pi * 0.5):
        throw_ring()
    # Emergency beacon and armoured power cable down to the foot of the ladder.
    for mat, r, y, y2 in [
        ("iron", 0.094, -0.21, 2.419),
        ("frame", 0.144, 2.22, 2.32),
        ("zinc", 0.151, 2.391, 2.492),
        ("redlight", 0.114, 2.457, 2.746),
        ("frame", 0.135, 2.734, 2.789),
    ]:
        tube(mat, (-1.069, y, 0.39), (-1.069, y2, 0.39), r, n=14)
    for y in [-7.827, -4.274, 1.959]:
        with assembly((-0.965, y, 0.387), yaw=pi):
            gooseneck(0, 0, 0)
    cable((-1.051, 2.318, 0.399), (-1.05, 0.671, 4.499), 0.647, 0.022)
    cable((-1.079, 2.313, 0.4), (-3.617, 0.189, 6.383), 1.827, 0.019)
    for x in [-0.944, -0.861]:
        pipe(
            [(x, -8.896, 0.391), (x, 1.662, 0.391), (-1.032, 1.827, 0.391)],
            0.023,
            "ink",
        )


def shoring():
    # Retaining wall exposed behind the old outfall, the wall leads down to
    # a silted intake with an arched iron trash rack and a blown-out keystone.
    rng = Random(4026)
    for sign, count in [(-1, 6), (1, 4)]:
        for i in range(count):
            x = sign * (1.056 + 0.614 * i)
            top = -0.515 - rng.uniform(0.047, 1.894)
            with assembly(
                (x, top, sign * x * 0.179 - 1.82), roll=rng.uniform(-0.047, 0.052)
            ):
                box(
                    "chipped" if i % 3 else "spall",
                    (0, -3.479, 0.0),
                    (0.635, 6.988, 0.651),
                    0.023,
                )
                for j in range(3):
                    at = -0.166 + 0.166 * j
                    tube(
                        "rebar",
                        (at, -0.003, 0.021),
                        (
                            at + rng.uniform(-0.428, 0.38),
                            rng.uniform(0.31, 1.653),
                            -0.102,
                        ),
                        0.023,
                        n=7,
                    )
            if i % 2 == 1:
                tube("iron", (x, -7.839, -0.48), (x, top - 0.764, -1.204), 0.096, n=10)
    for i in range(18):
        angle = i * tau / 18
        with assembly(
            (1.281 * sin(angle), -2.179 + 1.281 * cos(angle), -0.834), roll=-angle
        ):
            box("brick", (0, 0, 0), (0.446, 0.464, 1.793), 0.012)
            box("sand", (0, -0.029, 0.779), (0.409, 0.354, 0.553), 0.022)
    # The bed curves up to old concrete header beams and pairs of anchor plates.
    for k in range(3):
        h = -3.788 - 1.441 * k
        box("slab", (-0.51, h, -1.121), (6.394, 1.451, 2.298), 0.015)
        box("frame", (-0.585, h - 0.623, 0.066), (6.517, 0.13, 0.192), 0.003)
        for x in [-3.027, -1.991, -1.178, 0.799, 1.884]:
            box("iron", (x, h + 0.154, 0.054), (0.253, 0.247, 0.181), 0.007)
            tube("rust", (x, h + 0.154, 0.122), (x, h + 0.154, 0.237), 0.067, n=6)
    box("ink", (-0.816, -6.758, 0.14), (2.463, 2.565, 0.073))
    for s in [-1, 1]:
        box("brick", (-0.816 + 1.3 * s, -7.115, 0.147), (0.232, 3.189, 0.431), 0.019)
    for j in range(15):
        a = (j - 7) * 0.203
        box(
            "sand",
            (-0.816 + 1.261 * sin(a), -6.777 + 1.261 * cos(a), 0.277),
            (0.267, 0.311, 0.533),
            0.008,
            roll=-a,
        )
    for j in range(-6, 7):
        x = j * 0.172
        y = (1.171**2 - x * x) ** 0.5 - 6.764
        tube("iron", (x - 0.816, -8.915, 0.253), (x - 0.816, y, 0.253), 0.036, n=9)
    box("rust", (-0.816, -6.748, 0.266), (2.47, 0.116, 0.161), 0.008)
    with assembly((-3.472, -5.441, 0.0)):
        pipe(
            [
                (0, -3.387, 0.486),
                (0, 0.366, 0.486),
                (-0.281, 0.594, 0.486),
                (-2.047, 0.594, 0.486),
                (-2.686, 2.684, -2.184),
            ],
            0.153,
            "marine",
        )
        wheel_valve(0.0, 0.017, 0.788, 0.314)
    # A replacement work light over the isolation wheel.
    gooseneck(-2.693, -4.053, 0.145)
    pipe(
        [
            (-2.693, -4.047, 0.164),
            (-2.693, -3.104, 0.174),
            (-3.485, -3.104, 0.174),
            (-3.758, -2.843, -1.723),
        ],
        0.023,
        "ink",
    )
    for i in range(9):
        length = rng.uniform(1.23, 3.17)
        x = -0.54 * rng.random() - 2.81
        cable(
            (x, -0.861, -2.0),
            (x - length, -2.0 - length, 1.494),
            rng.uniform(0.437, 1.369),
            0.014,
            "ink",
        )


def split_main(rng):
    # A torn cast-iron trunk pipe. Both walls are visible at the fracture,
    # the rusted lower quadrant has broken away in several different planes.
    n = 32
    ends = [rng.uniform(-0.068, 0.071) + 0.238 * cos(i * tau / n) for i in range(n)]
    ends[12:17] = [-0.211, -0.379, -0.551, -0.462, -0.31]
    for i in range(n):

        def profile(j):
            c, s = cos(j * tau / n), sin(j * tau / n)
            tip = ends[j % n]
            return [
                (0.598 * s, 0.598 * c, -4.307),
                (0.598 * s, 0.598 * c, tip - 0.026),
                (0.572 * s, 0.572 * c, tip),
                (0.523 * s, 0.523 * c, tip - 0.008),
                (0.523 * s, 0.523 * c, -4.307),
            ]

        loft("frame", [profile(i), profile(i + 1)])
    tube("ink", (0, 0, -3.367), (0, 0, -3.321), 0.535, n=32)
    for z in [-2.491, -1.488, -0.772]:
        ring(0.0, 0.0, z, 0.504, 0.027, "iron")
        ring(0.0, 0.0, z, 0.645, 0.08, "iron")
        ring(0.0, 0.0, z - 0.126, 0.645, 0.08, "oxide")
        bolts(0.0, 0.0, z, 0.666, 18, 0.045, 0.119)
    for sign in [-1, 1]:
        box("iron", (sign * 0.656, -0.224, -1.106), (0.113, 1.224, 0.347))
        box("rust", (sign * 0.656, 0.349, -1.128), (0.172, 0.246, 0.413))
        for x in [-0.04, 0.04]:
            tube(
                "zinc",
                (sign * 0.672 + x, 0.294, -1.024),
                (sign * 0.672 + x, 0.294, -0.897),
                0.035,
                n=6,
            )
    box("frame", (0, -0.864, -1.106), (2.192, 0.167, 0.372))
    for y in [0.73, 1.079]:
        pipe(
            [
                (-0.113, y, -4.603),
                (-0.113, y, -1.813),
                (-0.159, y, -0.894),
                (0.372, y - 0.162, -0.37),
                (0.921, y - 0.753, -0.383),
            ],
            0.081,
            "rust",
        )
    # The cable conduits run past the pipe and down towards the broken joint.
    for j in range(4):
        y = -0.16 + 0.204 * j
        tube("ink", (-1.224, y, -4.631), (-1.224, y, -0.941), 0.081, n=10)
        tube("rebar", (-1.224, y, -0.992), (-1.224, y, -0.87), 0.118, n=14)
        cable(
            (-1.224, y, -0.883),
            (-1.24 - j * 0.177, -3.726 + j * 0.512, 0.341 + j * 0.136),
            rng.uniform(0.218, 0.721),
            0.041,
            "ink",
        )
    for z in [-2.641, -1.218]:
        box("iron", (-1.243, 0.184, z), (0.103, 1.33, 0.128))
        box("rust", (-0.967, 0.843, z), (0.733, 0.116, 0.128))


def basement(rng):
    # West side of the cut: a buried brick cable gallery sheared open along
    # the spring line. The remaining courses sit behind a fractured header.
    for s in [-1, 1]:
        for j in range(11):
            y = -2.11 + j * 0.279
            w = rng.uniform(0.661, 1.376)
            x = s * (0.931 + w * 0.5)
            box("brick", (x, y, -1.395), (w, 0.274, 2.749), 0.016)
            for k in range(2):
                box(
                    "clay" if (j + k) % 3 else "oxide",
                    (x + s * w * (k - 0.5) * 0.5, y, 0.0),
                    (0.5 * w - 0.016, 0.253, rng.uniform(0.081, 0.237)),
                    0.011,
                )
    for j in range(13):
        a = (j - 6) * pi / 13
        with assembly((1.145 * sin(a), 0.707 + 1.145 * cos(a), -0.957), roll=-a):
            box("brick", (0, 0, -0.837), (0.281, 0.443, 3.353))
            box(
                "sand" if j % 4 else "chipped",
                (0, 0, 0.843),
                (0.25, 0.408, 0.537),
                0.017,
            )
    box("ink", (0, -0.357, -0.774), (2.164, 4.68, 0.083))
    for sign in [-1, 1]:
        x = sign * 0.61
        for y in [-0.931, 0.262]:
            tube("iron", (x, y, -1.477), (x, y, 0.354), 0.212, n=18)
            tube("oxide", (x, y, 0.261), (x, y, 0.322), 0.284, n=18)
            tube("ink", (x, y, 0.349), (x, y, 0.363), 0.174, n=18)
            bolts(x, y, 0.313, 0.245, 9, 0.021, 0.037)
            for i in range(4):
                start = (
                    x + 0.072 * cos(i * pi * 0.5),
                    y + 0.072 * sin(i * pi * 0.5),
                    0.358,
                )
                tip = (
                    x + rng.uniform(-0.562, 0.216),
                    y - rng.uniform(1.578, 2.756),
                    rng.uniform(0.261, 0.852),
                )
                cable(start, tip, rng.uniform(-0.162, 0.489), 0.024, "ink")
                tube("brass", tip, (tip[0], tip[1] - 0.116, tip[2] + 0.027), 0.016, n=9)
    concrete(
        "spall",
        [
            (-2.811, -2.681),
            (2.783, -2.681),
            (2.417, 0.448),
            (1.279, 0.93),
            (-1.174, 0.73),
            (-1.912, 0.427),
            (-2.531, 0.436),
        ],
        -2.073,
        0.472,
    )
    for x in [-2.14, -1.815, -0.91, 0.047, 0.277, 1.152, 1.693]:
        step = rng.uniform(0.483, 1.214)
        pipe(
            [
                (x, -2.248, -0.034),
                (x, -2.248, 0.847),
                (x + 0.113, -2.248 - step, 1.213),
            ],
            0.025,
            "rebar",
        )
    for x in [-1.71, 1.54]:
        box("iron", (x, -1.421, 0.181), (0.161, 1.346, 0.083))
        box("frame", (x, -1.04, 0.263), (0.371, 0.139, 0.146))
        tube("zinc", (x, -1.037, 0.32), (x, -1.037, 0.427), 0.053, n=6)
        tube("rust", (x, -1.034, 0.322), (x * 0.811, -4.927, 1.483), 0.082, n=10)


def flood_braces(rng):
    # A staggered line of timber lagging props the inland bank. One cap
    # has slipped below its neighbours. Irregular roots follow the old drain.
    for i in range(5):
        x = i * 0.713
        lean = rng.uniform(-0.073, 0.045)
        y = rng.uniform(-0.748, -0.012)
        with assembly((x, y, 0.063 * sin(i)), tilt=-0.323, roll=lean):
            box("timber", (0, -3.563, 0), (0.212, 7.611, 0.239), 0.02)
            for h in [-0.223, -2.92, -5.764]:
                box("frame", (0, h, 0.031), (0.281, 0.25, 0.291))
                for s in [-1, 1]:
                    tube(
                        "iron", (s * 0.065, h, 0.131), (s * 0.065, h, 0.239), 0.039, n=6
                    )
            if i == 4:
                continue
            for j in range(22):
                h = -0.291 - j * 0.297
                if i == 2 and j in [5, 6, 9, 13, 14]:
                    continue
                box(
                    rng.choice(["timber", "plank", "timber", "boards"]),
                    (0.357, h, -0.182),
                    (0.801, 0.283, 0.103),
                    0.008,
                    roll=rng.uniform(-0.098, 0.086),
                )
            for j in range(3):
                tip = (rng.uniform(-0.071, 0.652), 0.171, rng.uniform(-1.418, -0.676))
                tail = (
                    rng.uniform(-0.132, 0.897),
                    -rng.uniform(0.992, 2.541),
                    rng.uniform(0.15, 0.314),
                )
                cable(tip, tail, rng.uniform(-0.621, 0.031), 0.023, "timber")
        tube("rebar", (x, y + 0.076, 0.143), (x, y + 0.831, -2.553), 0.087, n=12)
    for y in [-1.864, -3.698]:
        box(
            "rust",
            (1.473, y, -y * 0.334 + 0.147),
            (3.592, 0.153, 0.172),
            0.011,
            roll=0.086,
        )
        for x in [0.733, 1.471, 2.113]:
            box("iron", (x, y, -y * 0.334 + 0.191), (0.294, 0.358, 0.159))


def exposed_services():
    rng = Random(1103)
    # Local origin at the centre of the collapsed crossing.
    with assembly((9.197, -3.612, 3.039), yaw=-1.87, tilt=0.137):
        split_main(rng)
    with assembly((-7.829, -3.952, -4.727), yaw=1.043):
        basement(rng)
    with assembly((-2.469, -1.761, 7.366), yaw=pi - 0.318):
        flood_braces(rng)


if __name__ == "__main__":
    pump_station()
    save("scavenger_pump")
    shoring()
    with assembly((-2.83, 0.0, 5.681)):
        exposed_services()
    save("interceptor")
