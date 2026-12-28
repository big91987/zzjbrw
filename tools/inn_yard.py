"""The porter's handcart, glazed porch lights and innkeeper's kitchen garden.

The porch and the yard use the lodging's frame. Guests arrive from +Z.
An old cistern at the foot of the rain pipe feeds beds made of rail ties.
"""

from math import cos, pi, sin, tau
from random import Random

from architecture import pipe
from caravan import turned as vessel
from fittings import wheel_valve
from letterpress import page
from mesh_parts import assembly, beam, box, loft, patch, tube, turned
from town_materials import save


def luggage(w, h, d, hide):
    # Two unequal halves, a steel edge band, pressed corners and belt buckles.
    rim = h * 0.638
    for low, high in [(0, rim), (rim + 0.005, h)]:
        box(hide, (0, (high + low) * 0.5, 0), (w, high - low, d), 0.022)
    box("timber", (0, rim, 0), (w + 0.004, 0.016, d + 0.002), 0.007)
    for side in (-1, 1):
        for end in (-1, 1):
            for y in (0.026, h - 0.028):
                box(
                    "brass",
                    (side * (w * 0.5 - 0.031), y, end * (d * 0.5 - 0.023)),
                    (0.071, 0.058, 0.056),
                    0.017,
                )
            box(
                "frame",
                (side * w * 0.303, rim, end * (d * 0.5 + 0.005)),
                (0.059, h * 0.698, 0.012),
                0.005,
            )
        x = w * side * 0.304
        box("frame", (x, h + 0.001, 0), (0.058, 0.014, d - 0.009), 0.006)
        box("brass", (x, rim, d * 0.5 + 0.016), (0.069, 0.062, 0.014), 0.004)
        box(hide, (x, rim, d * 0.5 + 0.024), (0.046, 0.042, 0.007), 0.002)
        box("brass", (x, rim - 0.001, d * 0.5 + 0.029), (0.009, 0.043, 0.008), 0.002)
        box(
            "brass",
            (side * w * 0.116, rim - 0.042, d * 0.5 + 0.012),
            (0.04, 0.061, 0.037),
            0.008,
        )
        tube(
            "brass",
            (side * w * 0.116, rim - 0.043, d * 0.5 + 0.02),
            (side * w * 0.083, rim - 0.062, d * 0.5 + 0.058),
            0.009,
            n=9,
        )
    tube(
        "timber",
        (-w * 0.085, rim - 0.062, d * 0.5 + 0.059),
        (w * 0.085, rim - 0.062, d * 0.5 + 0.059),
        0.018,
        n=14,
    )
    with assembly((-w * 0.103, rim - 0.122, d * 0.5 + 0.035), roll=-0.23):
        box("paper", (0, 0, 0), (0.064, 0.099, 0.006), 0.002)
        page(14, 0.059, 0.094, 0.0006)


def porters_cart():
    for z in (-0.335, 0.335):
        box("frame", (0, 0.276, z), (1.535, 0.076, 0.069))
        for x in (-0.498, 0.519):
            with assembly((x, 0.138, z), yaw=pi / 2):
                turned(
                    "rubber",
                    [
                        (-0.051, 0.087),
                        (-0.046, 0.119),
                        (-0.027, 0.138),
                        (0.032, 0.138),
                        (0.047, 0.119),
                        (0.05, 0.087),
                    ],
                    24,
                )
                turned(
                    "jade",
                    [(-0.038, 0.087), (-0.039, 0.108), (0.039, 0.108), (0.038, 0.087)],
                    24,
                )
                for i in range(6):
                    a = tau * i / 6
                    tube(
                        "iron",
                        (0, 0, 0),
                        (0.096 * cos(a), 0.096 * sin(a), 0),
                        0.014,
                        n=7,
                    )
                tube("brass", (0, 0, -0.076), (0, 0, 0.077), 0.035, n=12)
                for s in (-1, 1):
                    box("zinc", (0, 0.057, s * 0.058), (0.066, 0.168, 0.015), 0.006)
        pipe(
            [
                (-0.711, 0.268, z),
                (-0.711, 1.092, z),
                (-0.786, 1.163, z),
                (-0.913, 1.163, z),
            ],
            0.026,
            "brass",
        )
        pipe([(0.696, 0.268, z), (0.696, 0.542, z), (0.639, 0.614, z)], 0.019, "jade")
        tube("iron", (-0.711, 0.611, z), (-0.431, 0.285, z), 0.021)
    for x in (-0.713, -0.259, 0.189, 0.692):
        box("iron", (x, 0.27, 0), (0.082, 0.071, 0.667))
    for i in range(6):
        box("boards", (0.0, 0.335, (i - 2.5) * 0.126), (1.457, 0.056, 0.118), 0.007)
    tube("brass", (-0.914, 1.163, -0.367), (-0.914, 1.163, 0.367), 0.027)
    tube("wine", (-0.914, 1.163, -0.263), (-0.914, 1.163, 0.263), 0.037)
    tube("jade", (0.64, 0.614, -0.352), (0.64, 0.614, 0.352), 0.021)
    for x in (-0.708, 0.678):
        for y in (0.457, 0.561):
            tube("jade", (x, y, -0.33), (x, y, 0.33), 0.013, n=10)
    with assembly((-0.195, 0.364, 0.004), yaw=0.043):
        luggage(0.878, 0.412, 0.536, "wine")
    with assembly((-0.248, 0.782, 0.041), yaw=-0.122):
        luggage(0.734, 0.243, 0.429, "book")
    with assembly((0.444, 0.368, -0.048), yaw=-pi * 0.47):
        luggage(0.529, 0.557, 0.283, "timber")
    # A bedroll tied across the top. The spiral is visible from the street.
    with assembly((-0.243, 1.151, 0.042), yaw=-1.458):
        tube("curtain", (0, 0, -0.312), (0, 0, 0.312), 0.133, n=25, bevel=0.013)
        for end in (-1, 1):
            for r in [0.029, 0.061, 0.092]:
                turned(
                    "canvas",
                    [
                        (end * 0.309, r),
                        (end * 0.321, r + 0.003),
                        (end * 0.322, r + 0.012),
                        (end * 0.308, r + 0.018),
                    ],
                    20,
                )
            tube("timber", (0, 0, 0.154 * end), (0, 0, 0.197 * end), 0.139, n=23)
            box("brass", (0, 0.143, 0.178 * end), (0.069, 0.016, 0.048), 0.004)


def porch_light():
    # The case hangs from the timber corbel at the height of an actual light.
    tube("iron", (0, 3.571, 0), (0, 3.25, 0), 0.02)
    for i in range(4):
        with assembly((0, 3.466 - i * 0.088, 0), yaw=i * pi / 2):
            turned(
                "brass",
                [(-0.008, 0.05), (-0.008, 0.061), (0.008, 0.061), (0.008, 0.05)],
                14,
            )
    with assembly((0, 2.511, 0)):
        vessel(
            "jade", [(0.028, 0.103), (0.119, 0.198), (0.158, 0.18), (0.165, 0.093)], 8
        )
        vessel("light", [(0.151, 0.139), (0.435, 0.154), (0.551, 0.142)], 8)
        for i in range(8):
            a = tau * i / 8
            tube(
                "brass",
                (0.154 * cos(a), 0.132, 0.154 * sin(a)),
                (0.173 * cos(a), 0.571, 0.173 * sin(a)),
                0.013,
                n=8,
            )
        vessel("brass", [(0.322, 0.155), (0.344, 0.162), (0.355, 0.154)], 8)
        vessel(
            "jade",
            [
                (0.542, 0.195),
                (0.57, 0.224),
                (0.592, 0.219),
                (0.64, 0.126),
                (0.705, 0.067),
            ],
            8,
        )
        tube("iron", (0, 0.686, 0), (0, 0.749, 0), 0.034)
        tube("brass", (0, -0.048, 0), (0, 0.066, 0), 0.032, 0.059)


def flower_box(width):
    for s in (-1, 1):
        box("zinc", (s * width * 0.5, 0.126, 0), (0.04, 0.258, 0.323))
        for j in (0, 1, 2):
            box(
                "plank",
                (0, 0.051 + j * 0.082, s * 0.162),
                (width - 0.01, 0.075, 0.033),
                0.005,
            )
        box("jade", (0, 0.26, s * 0.161), (width + 0.057, 0.033, 0.042))
        box("iron", (s * width * 0.327, 0.131, 0.187), (0.037, 0.299, 0.019), 0.003)
    box("potting", (0, 0.107, 0), (width - 0.016, 0.211, 0.301))
    for side in (-1, 1):
        box("timber", (side * width * 0.371, 0.004, 0), (0.127, 0.063, 0.382))


def arrival():
    with assembly((-4.614, 0.031, 7.635), yaw=0.104):
        porters_cart()
    for x in (-2.615, 2.615):
        with assembly((x, 0, 6.661)):
            porch_light()
        with assembly((x, 0.056, 6.676)):
            flower_box(1.503)
    # Two slender unglazed pots flank the household bench.
    for x, r in [(5.228, 0.566), (4.723, 0.342)]:
        with assembly((x, 0.052, 6.589), yaw=x):
            vessel(
                "oxide" if x > 5 else "jade",
                [
                    (0, r * 0.327),
                    (0.067, r * 0.392),
                    (r * 0.801, r * 0.525),
                    (r * 0.897, r * 0.562),
                    (r * 0.973, r * 0.562),
                    (r, r * 0.444),
                    (r * 0.708, r * 0.403),
                ],
                21,
            )
            tube("potting", (0, r * 0.713, 0), (0, r * 0.876, 0), r * 0.475)
            tube("sand", (0, r * 0.674, 0), (0, r * 0.745, 0), r * 0.532, n=21)
    save("portage")


def brassica(rng, height, heading):
    # The inner whorl curls over the head. The unpicked outer leaves sag
    # into the soil, with wide corrugated edges on the oldest leaves.
    for i in range(13):
        age = i / 12
        with assembly((0, -0.027, 0), yaw=heading + i * 2.4 + sin(i * 8.24) * 0.14):
            span = height * (0.621 - 0.197 * age) * rng.uniform(0.83, 1.0)
            pad = height * (0.968 - 0.811 * age)
            reach = height * (1.082 + 0.274 * age) * rng.uniform(0.871, 1.078)

            def leaf(u, v):
                edge = 2 * u - 1
                half = span * (0.018 + sin(pi * v) ** 0.714) * (0.482 + v * 0.911)
                x = edge * half * (1.0 + 0.078 * sin(25 * v + 1.2 * edge + i))
                curl = age * age * (v**1.7) * height
                y = (
                    reach * v
                    - v * v * height * (0.947 - 0.61 * age)
                    + x * edge * (0.326 + 0.175 * sin(v * 26 + i))
                )
                z = (
                    pad * v
                    + 0.246 * height * sin(pi * v)
                    - 0.304 * curl
                    + 0.017 * cos(22 * v + i) * x
                )
                return x, y, z

            patch("savoy" if i > 6 else "chard", 8, 11, leaf)


def tomato(r, ripe):
    # Lobed skin with a flattened blossom end, inset stem and star-shaped calyx.
    rings = []
    for j in range(13):
        a = -1.531 + j * 0.256
        width = cos(a) * (1.047 + 0.094 * sin(a))
        height = 0.916 * sin(a) - 0.192 * max(0.0, sin(a)) ** 8
        row = []
        for i in range(18):
            t = i * tau / 18
            radius = r * width * (1.0 + 0.047 * cos(5 * t + 0.5 * a))
            row.append((radius * cos(t), height * r, radius * sin(t)))
        rings.append(row)
    loft("berry" if ripe else "citron", rings, True)
    for i in range(5):
        with assembly((0, 0.738 * r, 0), yaw=i * tau / 5):
            patch(
                "vine",
                2,
                3,
                lambda u, v: (
                    r * (u - 0.5) * (0.23 - 0.211 * v),
                    r * (0.105 * v + 0.181 * sin(pi * v)),
                    v * r * 0.664,
                ),
            )


def climber(rng, height, phase):
    """A pair of runners spirals up each trellis cord."""

    def pt(t):
        a = phase + 18.2 * t
        return 0.053 * cos(a), t * height, 0.052 * sin(a)

    for i in range(13):
        a = phase + i * 2.237
        point = pt(i / 13)
        tube("stalk", point, pt((i + 1) / 13), 0.012 - (i * 0.00042), n=6)
        with assembly(point, yaw=a):
            tube("stalk", (0, 0.0, 0), (0, 0.072, 0.127), 0.006, n=6)
            for k in (-1, 0, 1):
                with assembly(
                    (0, 0.061, 0.106), yaw=k * 1.124, tilt=rng.uniform(-0.451, 0.404)
                ):
                    w = rng.uniform(0.057, 0.111)
                    length = w * rng.uniform(1.644, 2.685)

                    def leaf(u, v):
                        edge = 2.0 * u - 1.0
                        x = (
                            edge
                            * w
                            * (sin(v * pi) ** 0.695 * (1.693 - v * 1.56) + 0.041)
                        )
                        return (
                            x,
                            length * v * (0.89 - v * 1.141) + edge * x * 0.246,
                            v * length,
                        )

                    patch("vine", 4, 7, leaf)
            if i not in (3, 6, 8) or rng.random() < 0.23:
                continue
            # A truss of fruit ripens from the stalk outwards.
            for k in range(rng.randint(2, 4)):
                x = 0.053 * (-1 if k % 2 else 1)
                z = 0.083 + k * 0.065
                y = 0.059 - 0.036 * k
                r = rng.uniform(0.044, 0.065)
                tube("stalk", (0, 0.056, 0.077), (x, y, z), 0.006, n=6)
                with assembly(
                    (x, y - 0.763 * r, z), yaw=a + k, tilt=0.119 * sin(a + k)
                ):
                    tomato(r, k == 0 or i == 3 or (k < 3 and i < 8))


def planting_box(length):
    for s in (-1, 1):
        for j in (0, 1):
            box(
                "timber" if j else "plank",
                (0.671 * s, 0.114 + j * 0.203, 0),
                (0.117, 0.197, length),
                0.017,
            )
            box(
                "plank",
                (0, 0.114 + j * 0.203, s * (length - 0.121) * 0.5),
                (1.248, 0.196, 0.113),
                0.012,
            )
        for z in (-length * 0.475, 0.0, length * 0.475):
            box("frame", (0.74 * s, 0.184, z), (0.042, 0.586, 0.087))
            for y in (0.105, 0.306):
                tube("iron", (0.762 * s, y, z), (0.786 * s, y, z), 0.023, n=6)
    box("potting", (0, 0.112, 0), (1.276, 0.479, length - 0.189), 0.038)
    for x in (-0.579, 0.579):
        tube("rubber", (x, 0.355, -length * 0.5), (x, 0.355, length * 0.5), 0.019, n=8)
        for i in range(7):
            z = (i - 3) * length * 0.133
            tube("jade", (x, 0.355, z - 0.024), (x, 0.355, z + 0.019), 0.024, n=9)


def tomatoes(rng, length):
    for z in (-length * 0.487, 0, length * 0.487):
        box(
            "timber", (0.0, 1.349, z), (0.109, 2.793, 0.121), 0.013, roll=0.023 * sin(z)
        )
        beam("timber", (-0.423, 2.53), (0.412, 2.54), 0.093, 0.109, z)
    for x in (-0.237, 0.237):
        tube("brass", (x, 2.592, -length * 0.5), (x, 2.592, length * 0.5), 0.013, n=8)
        for i in range(6):
            z = length * (i - 2.5) * 0.158 + 0.103 * x
            tube("curtain", (x, 0.375, z), (x, 2.612, z), 0.006, n=5)
            with assembly((x, 0.347, z)):
                climber(rng, rng.uniform(1.526, 2.212), i + 12.42 * x)


def catchment():
    # A railway water keg has been plumbed into the gutter.
    box("slate", (0, 0.171, 0), (1.972, 0.484, 1.805), 0.039)
    for x in (-0.545, 0.545):
        box("boards", (x, 0.462, 0), (0.214, 0.136, 1.639), 0.014)
    vessel(
        "marine",
        [
            (0.527, 0.799),
            (0.701, 0.816),
            (2.089, 0.836),
            (2.415, 0.771),
            (2.474, 0.804),
            (2.525, 0.781),
            (2.53, 0.639),
            (2.29, 0.694),
        ],
        38,
    )
    tube("glass", (0, 2.376, 0), (0, 2.397, 0), 0.718, n=38)
    for y in [0.559, 1.113, 2.154, 2.399]:
        tube("iron", (0, y, 0), (0, y + 0.054, 0), 0.838 if y < 2.1 else 0.832, n=36)
    pipe(
        [
            (-1.107, 2.467, 1.219),
            (-0.842, 2.822, 1.191),
            (-0.713, 2.973, 0.689),
            (-0.319, 2.979, 0.291),
            (-0.279, 2.942, 0.152),
            (-0.263, 2.419, 0.101),
        ],
        0.094,
        "zinc",
    )
    pipe(
        [
            (-0.809, 0.871, 0.064),
            (-1.012, 0.871, 0.089),
            (-1.134, 0.747, 0.074),
            (-1.154, 0.544, 0.07),
            (-1.154, 0.131, 0.07),
            (-1.096, 0.108, -1.611),
        ],
        0.044,
        "jade",
    )
    wheel_valve(-1.111, 0.771, 0.24, 0.129)
    pipe(
        [(-1.096, 0.107, -1.61), (-1.096, 0.078, -2.274), (9.278, 0.072, -2.274)],
        0.037,
        "jade",
    )
    for x in (0.741, 3.397, 6.112, 8.445):
        pipe(
            [
                (x, 0.066, -2.278),
                (x, 0.134, -2.63),
                (x, 0.414, -2.874),
                (x, 0.35, -3.175),
            ],
            0.023,
            "ink",
        )


def watering_can():
    vessel(
        "jade",
        [
            (0, 0.146),
            (0.029, 0.159),
            (0.26, 0.154),
            (0.28, 0.17),
            (0.296, 0.134),
            (0.32, 0.115),
            (0.319, 0.092),
            (0.282, 0.074),
        ],
    )
    for y in (0.033, 0.252):
        tube("brass", (0, y, 0), (0, y + 0.012, 0), 0.16, n=24)
    tube("jade", (0.127, 0.055, 0), (0.426, 0.356, 0), 0.051, 0.022)
    tube("iron", (0.411, 0.346, 0), (0.493, 0.427, 0), 0.026, 0.065)
    tube("brass", (0.49, 0.424, 0), (0.508, 0.442, 0), 0.061, 0.06, n=18)
    tube("jade", (0.117, 0.252, 0), (0.312, 0.238, 0), 0.009, n=9)
    pipe(
        [
            (-0.133, 0.258, 0),
            (-0.228, 0.297, 0),
            (-0.28, 0.286, 0),
            (-0.307, 0.24, 0),
            (-0.271, 0.091, 0),
            (-0.216, 0.053, 0),
            (-0.131, 0.064, 0),
        ],
        0.016,
        "jade",
    )
    pipe(
        [
            (0, 0.227, -0.139),
            (0, 0.378, -0.164),
            (0, 0.443, -0.109),
            (0, 0.453, 0.091),
            (0, 0.416, 0.142),
            (0, 0.264, 0.142),
        ],
        0.016,
        "jade",
    )
    tube("boards", (0, 0.45, -0.08), (0, 0.456, 0.085), 0.024)


def wash_up():
    # A tin sink screwed to the brickwork and a slatted draining board.
    with assembly((1.176, 0.0, -5.258), yaw=pi):
        for x in [-1.671, -0.283, 1.671]:
            for z in [-0.302, 0.306]:
                box("frame", (x, 0.431, z), (0.095, 0.961, 0.102))
            box("frame", (x, 0.824, 0.0), (0.099, 0.078, 0.819))
        for z in (-0.343, 0.343):
            box("timber", (0, 0.768, z), (3.542, 0.138, 0.092))
            box("frame", (0, 0.271, z), (3.439, 0.079, 0.057))
        for i in range(13):
            box("boards", (0.741, 0.902, (i - 6) * 0.067), (1.997, 0.077, 0.061))
        box("zinc", (-0.989, 0.69, 0.0), (1.433, 0.122, 0.841))
        for x in (-1.686, -0.281):
            box("zinc", (x, 0.816, 0.0), (0.038, 0.249, 0.846))
            box("milk", (x, 0.94, 0.0), (0.051, 0.036, 0.863))
        for s in (-1, 1):
            box("zinc", (-0.985, 0.824, 0.399 * s), (1.436, 0.221, 0.037))
            box("milk", (-0.985, 0.942, 0.399 * s), (1.513, 0.032, 0.059))
        tube("iron", (-0.954, 0.745, 0.144), (-0.954, 0.753, 0.144), 0.074)
        pipe(
            [
                (-0.954, 0.69, 0.144),
                (-0.954, 0.387, 0.144),
                (-0.954, 0.265, -0.178),
                (-0.954, -0.07, -0.19),
            ],
            0.059,
            "frame",
        )
        pipe(
            [
                (-1.234, -0.141, -0.522),
                (-1.234, 1.241, -0.522),
                (-1.234, 1.356, -0.433),
                (-1.234, 1.351, -0.197),
                (-1.234, 1.269, -0.153),
            ],
            0.034,
            "brass",
        )
        wheel_valve(-1.234, 1.061, -0.35, 0.078)
        with assembly((1.282, 0.954, -0.04), yaw=-0.415):
            watering_can()
        for j in range(3):
            x = 0.029 + j * 0.278
            for i in range(3 - j):
                with assembly((x, 0.942 + i * 0.094, 0.131), tilt=0.029 * i):
                    vessel(
                        "oxide",
                        [
                            (0, 0.065),
                            (0.154, 0.108),
                            (0.165, 0.116),
                            (0.195, 0.116),
                            (0.197, 0.098),
                            (0.034, 0.05),
                        ],
                        18,
                    )
        # Hoe, transplanting spade and hooked pruning knife.
        for i in range(3):
            x = (-1.479, -0.142, 0.922)[i]
            tube("frame", (x, 1.991, -0.749), (x, 1.991, -0.525), 0.024)
            tube("frame", (x, 1.971, -0.519), (x, 2.048, -0.514), 0.021)
        box("timber", (-0.191, 2.0, -0.68), (3.033, 0.182, 0.091))
        for i in range(2):
            x = (-0.142, 0.922)[i]
            tube("plank", (x, 1.375, -0.498), (x, 2.039, -0.498), 0.022, n=10)
            tube("iron", (x, 1.283, -0.498), (x, 1.508, -0.498), 0.028, 0.024)
            if i == 0:
                for j in range(5):
                    tube(
                        "frame",
                        (x + 0.051 * (j - 2), 1.379, -0.491),
                        (x + 0.051 * (j - 2), 1.196, -0.406),
                        0.01,
                        n=7,
                    )
                box("frame", (x, 1.375, -0.496), (0.254, 0.037, 0.029))
            else:
                box("zinc", (x, 1.25, -0.499), (0.132, 0.152, 0.012))
                tube("zinc", (x, 1.238, -0.506), (x, 1.238, -0.492), 0.066, n=14)
        with assembly((-2.386, 0, 0.038), roll=0.204):
            tube("plank", (0, 0.181, 0), (0, 1.419, 0), 0.027, n=10)
            tube("jade", (0, 1.381, 0), (0, 1.629, 0), 0.031)
            tube("frame", (0, 0.142, 0), (0, 0.493, 0), 0.037, 0.031)
            box("iron", (0, 0.126, 0), (0.259, 0.213, 0.026))
            tube("iron", (0, 0.094, -0.013), (0, 0.094, 0.013), 0.128, n=16)
    # Staggered stone path from the porch stair to the cistern and sink.
    for i in range(12):
        if i < 5:
            x, z = -7.021 + 0.082 * sin(i), -3.939 - 0.744 * i
        else:
            x, z = -6.245 + (i - 5) * 0.865, -7.309 + 0.04 * sin(3.821 * i)
        box(
            "slate",
            (x, 0.006, -abs(z)),
            (0.816, 0.124, 0.688),
            0.028,
            yaw=0.051 * cos(i * 2.893),
            roll=0.012 * sin(4 * i),
        )


def allotment():
    rng = Random(6734)
    with assembly((-5.064, 0, -6.026)):
        catchment()
    for x, kind in [(-4.323, 0), (-1.667, 1), (1.048, 0), (3.381, 1)]:
        with assembly((x, 0, -11.381)):
            planting_box(4.766)
            if kind:
                tomatoes(rng, 4.766)
            else:
                for i in range(6):
                    for side in (-1, 1):
                        h = rng.uniform(0.275, 0.448)
                        with assembly(
                            (side * 0.318, 0.353, (i - 2.5) * 0.741 + 0.054 * side)
                        ):
                            brassica(rng, h, rng.uniform(-pi, pi))
    wash_up()
    save("allotment")


if __name__ == "__main__":
    arrival()
    allotment()
