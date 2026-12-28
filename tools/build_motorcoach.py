"""North plant relief bus. Forward is +X. The curb is at +Z.

A self-supporting steel body, outboard springs and a raised aisle leave
enough room to walk from one stairwell to the other. Dimensions in metres.
"""

from math import cos, pi, sin
from random import Random

from architecture import cable, pipe
from convoy import heavy_wheel
from fittings import ring
from inn_yard import luggage
from letterpress import page
from mesh_parts import assembly, beam, box, fabric, loft, panel, tube
from motor_wrecks import headlight, steering
from town_materials import save

DECK = 0.997
AXLES = (-2.592, 2.557)
DOORS = (-4.036, 4.036)
random = Random(19784)


def chassis():
    # Continuous longitudinal members run inboard of the two stairwells.
    for side in [-1, 1]:
        for y in [0.538, 0.773]:
            box("frame", (0, y, 0.237 * side), (10.127, 0.033, 0.158), 0.004)
        box("iron", (0, 0.647, 0.237 * side), (10.131, 0.237, 0.029), 0.003)
    for x in AXLES:
        tube("iron", (x, 0.564, -1.119), (x, 0.564, 1.119), 0.114, n=16)
        tube("ink", (x, 0.564, -0.213), (x, 0.564, 0.213), 0.203, n=16)
        for s in [-1, 1]:
            for i in range(5):
                box(
                    "iron",
                    (x, 0.384 + i * 0.027, 0.641 * s),
                    (1.374 - 0.093 * i, 0.026, 0.09),
                    0.002,
                )
            heavy_wheel(x, 0.568, 1.027 * s, s)
            # Inner wall and rounded cover over the wheel.
            box("ink", (x, 0.829, 0.769 * s), (1.302, 0.64, 0.051))
            with assembly((x, 0.566, 0.958 * s)):
                for i in range(19):
                    a = pi * (i + 0.5) / 19
                    for mat, z, r, t, w in [
                        ("ink", 0.0, 0.65, 0.078, 0.467),
                        ("zinc", 0.264, 0.668, 0.063, 0.094),
                    ]:
                        box(
                            mat,
                            (r * cos(a), r * sin(a), s * z),
                            (t, 0.132, w),
                            0.004,
                            roll=a,
                        )
            box(
                "rubber",
                (x - 0.707, 0.509, s * 1.026),
                (0.048, 0.722, 0.438),
                0.009,
                roll=-0.068,
            )
    box("rubber", (0, 0.923, -0.424), (10.337, 0.148, 1.544), 0.012)
    box("rubber", (0, 0.923, 0.701), (6.732, 0.148, 0.989), 0.012)
    for x in [-4.974, 4.974]:
        box("rubber", (x, 0.923, 0.701), (0.522, 0.148, 0.989), 0.012)
    for i in range(9):
        x = i * 0.723 - 2.898
        box("iron", (x, 0.736, 0), (0.067, 0.111, 2.276), 0.013)
    tube(
        "frame",
        (-5.43, 0.416, -0.738),
        (-3.37, 0.416, -0.738),
        0.077,
        n=16,
        bevel=0.006,
    )
    tube("ink", (-5.435, 0.416, -0.738), (-5.43, 0.416, -0.738), 0.063, n=16)


def stairs(s):
    # Five nosed treads span the pavement to the common rubber landing.
    at = 4.036 * s
    for i in range(5):
        y = DECK - (4 - i) * 0.183
        z = 1.408 - i * 0.263
        box("iron", (at, y - 0.087, z), (1.356, 0.176, 0.269), 0.004)
        box("rubber", (at, y - 0.008, z), (1.38, 0.018, 0.276), 0.004)
        box("hazard", (at, y - 0.012, z + 0.115), (1.377, 0.025, 0.043), 0.003)
        for bias in [-0.063, -0.004, 0.057]:
            box("ink", (at, y + 0.002, z + bias), (1.27, 0.006, 0.021), 0.002)
    for side in [-1, 1]:
        x = at + 0.666 * side
        box("ink", (x, 0.724, 0.913), (0.047, 0.676, 1.192), 0.018)
        tube("zinc", (x, 0.841, 0.338), (x, 2.99, 0.338), 0.027, n=12)
        tube("zinc", (x, 2.288, 0.338), (x, 2.288, 1.189), 0.024, n=12)
        tube("zinc", (x, 0.651, 1.157), (x, 2.929, 1.157), 0.026, n=12)
        pipe(
            [
                (x, 1.207, 1.237),
                (x, 1.207, 1.069),
                (x, 1.232, 0.982),
                (x, 1.794, 0.443),
                (x, 1.82, 0.371),
                (x, 1.82, 0.296),
            ],
            0.029,
            "brass",
        )
        # Both halves of the bifold leaf are locked back against the jamb.
        for k in range(2):
            with assembly(
                (x - side * (0.079 + 0.078 * k), 0.0, 1.332),
                yaw=pi * 0.5 + side * (0.033 if k else -0.061),
            ):
                for y, h, mat in [
                    (0.631, 0.426, "stripe"),
                    (0.963, 0.254, "bone"),
                    (2.769, 0.356, "bone"),
                    (1.847, 1.514, "pane"),
                ]:
                    box(mat, (0, y, 0), (0.287, h, 0.032), 0.007)
                for end in [-0.161, 0.161]:
                    box("iron", (end, 1.682, 0), (0.034, 2.573, 0.054), 0.006)
                for y in [1.108, 2.227, 2.574]:
                    box("zinc", (0, y, 0), (0.343, 0.031, 0.051))
    box("bone", (at, 3.003, 1.211), (1.471, 0.103, 0.102), 0.009)
    box("rubber", (at, 2.954, 1.241), (1.436, 0.034, 0.087), 0.005)
    box("filament", (at, 2.989, 1.288), (0.331, 0.046, 0.048), 0.011)


def side_skin(s):
    spans = (
        [(-5.108, 5.128)]
        if s < 0
        else [(-5.108, -4.741), (-3.33, 3.33), (4.741, 5.128)]
    )
    for a, b in spans:
        x = (a + b) * 0.5
        length = b - a
        for y, h, z, d, m in [
            (1.24, 0.124, 1.162, 0.139, "stripe"),
            (1.424, 0.307, 1.178, 0.114, "stripe"),
            (1.686, 0.227, 1.168, 0.128, "bone"),
            (1.523, 0.038, 1.243, 0.019, "zinc"),
            (1.636, 0.056, 1.239, 0.014, "stripe"),
            (1.804, 0.053, 1.203, 0.103, "iron"),
        ]:
            box(m, (x, y, z * s), (length, h, d), 0.005)
        for c, d in [
            (a, min(b, AXLES[0] - 0.709)),
            (max(a, AXLES[0] + 0.709), min(b, AXLES[1] - 0.709)),
            (max(a, AXLES[1] + 0.709), b),
        ]:
            if d - c < 0.042:
                continue
            box(
                "stripe", ((c + d) * 0.5, 0.825, 1.178 * s), (d - c, 0.785, 0.11), 0.011
            )
            for height in [0.467, 0.573, 0.678]:
                box(
                    "zinc",
                    ((c + d) * 0.5, height, 1.242 * s),
                    (d - c, 0.029, 0.018),
                    0.004,
                )
        for center in AXLES:
            if not a < center < b:
                continue
            # The pressed arch above the tyre is open all the way to the pavement.
            profile = [(center - 0.71, 1.227), (center - 0.715, 0.442)]
            profile.extend(
                (
                    center + 0.709 * cos(pi - i * pi / 16),
                    0.544 + 0.703 * sin(pi - i * pi / 16),
                )
                for i in range(17)
            )
            profile.extend(
                [(center + 0.71, 0.442), (center + 0.71, 1.279), (center - 0.71, 1.28)]
            )
            panel("stripe", profile, 1.185 * s, 0.084)
        for i in range(int(length / 0.328)):
            xx = a + 0.13 + i * 0.328
            tube("frame", (xx, 1.272, 1.225 * s), (xx, 1.272, 1.245 * s), 0.008, n=7)
    for x in [-1.206, -0.036, 1.134]:
        box("frame", (x, 0.931, s * 1.242), (1.124, 0.584, 0.023), 0.007)
        box("stripe", (x, 0.94, s * 1.26), (1.087, 0.53, 0.021), 0.008)
        box("ink", (x, 1.097, s * 1.277), (0.281, 0.081, 0.017), 0.004)
        box("zinc", (x, 1.106, s * 1.296), (0.184, 0.027, 0.029), 0.004)
        for dx in [-0.371, 0.371]:
            box("iron", (x + dx, 0.673, s * 1.275), (0.119, 0.068, 0.027), 0.003)
    for x in AXLES:
        box("ink", (x, 1.128, 0.856 * s), (1.441, 0.246, 0.507), 0.064)


def light_window(x, w, s, number):
    # Channels slide inside the pressed rubber reveal. A few panes are open,
    # several have only triangular fragments left in the corners.
    with assembly((x, 1.823, 1.177 * s), yaw=0 if s > 0 else pi):
        for side in [-1, 1]:
            box(
                "bone",
                (side * (w * 0.5 - 0.036), 0.546, -0.004),
                (0.073, 1.204, 0.131),
                0.014,
            )
            box(
                "ink",
                (side * (w * 0.5 - 0.09), 0.549, 0.026),
                (0.039, 1.136, 0.077),
                0.009,
            )
            for h in [0.047, 1.037]:
                box(
                    "rubber",
                    (side * (w * 0.5 - 0.123), h, 0.029),
                    (0.039, 0.117, 0.063),
                    0.006,
                    roll=-side * (0.74 if h < 0.5 else -0.74),
                )
        for y in [0.013, 0.792, 1.074]:
            box("ink", (0, y, 0.02), (w - 0.16, 0.037, 0.072), 0.006)
        box("zinc", (0, 0.811, 0.046), (w - 0.194, 0.02, 0.037), 0.004)
        box("pane", (0, 0.927, 0), (w - 0.19, 0.211, 0.016), 0)
        if number in (3, 8):
            dx = w * 0.5 - 0.103
            panel(
                "pane",
                [
                    (-dx, 0.024),
                    (-dx, 0.462),
                    (-dx + 0.116, 0.267),
                    (-dx + 0.167, 0.291),
                    (-dx + 0.189, 0.124),
                    (0.068, 0.024),
                ],
                0,
                0.013,
            )
            panel(
                "pane",
                [
                    (dx, 0.775),
                    (dx - 0.182, 0.775),
                    (dx - 0.053, 0.587),
                    (dx - 0.022, 0.416),
                    (dx, 0.391),
                ],
                0,
                0.013,
            )
        elif number not in (1, 5):
            box("pane", (0, 0.403, 0), (w - 0.19, 0.763, 0.018), 0.004)
        for y in [0.056, 0.626, 0.982]:
            tube(
                "zinc",
                (w * 0.5 - 0.046, y, 0.049),
                (w * 0.5 - 0.046, y, 0.073),
                0.012,
                n=8,
            )
        tube("brass", (-w * 0.5, 0.22, -0.089), (w * 0.5, 0.22, -0.089), 0.021, n=10)


def greenhouse():
    for s in [-1, 1]:
        side_skin(s)
        for i in range(6):
            light_window((i - 2.5) * 1.113, 1.113, s, i + (4 if s < 0 else 0))
        if s < 0:
            for x in DOORS:
                light_window(x, 1.415, s, 4)
        for edge in [-1, 1]:
            box("bone", (edge * 4.932, 2.354, 1.188 * s), (0.389, 1.155, 0.114), 0.018)
        box("bone", (0, 2.978, s * 1.181), (10.191, 0.144, 0.113), 0.008)
        box("zinc", (0, 3.023, s * 1.249), (10.193, 0.046, 0.051))
    for s in [-1, 1]:
        stairs(s)
    # Rounded corner panels below a continuous riveted clerestory.
    for s in [-1, 1]:
        for end in [-1, 1]:
            with assembly((5.056 * end, 0, 1.004 * s)):
                for h0, h1, mat in [
                    (0.434, 1.489, "stripe"),
                    (1.489, 1.552, "zinc"),
                    (1.552, 1.634, "bone"),
                    (1.634, 1.674, "stripe"),
                    (1.674, 3.043, "bone"),
                ]:
                    curve = []
                    for i in range(12):
                        a = i * pi / 22
                        curve.append(
                            [
                                (r * end * cos(a), y, r * s * sin(a))
                                for r, y in [
                                    (0.24, h0),
                                    (0.24, h1),
                                    (0.117, h1),
                                    (0.117, h0),
                                ]
                            ]
                        )
                    loft(mat, curve, True)


def roof():
    contour = [
        (-1.225, 2.998),
        (-1.23, 3.071),
        (-1.204, 3.161),
        (-1.138, 3.244),
        (-1.017, 3.315),
        (-0.768, 3.366),
        (-0.476, 3.389),
        (0, 3.398),
    ]
    contour += [(-z, y) for z, y in contour[:-1][::-1]]
    contour += [
        (1.102, 2.999),
        (0.991, 3.138),
        (0.732, 3.229),
        (0.389, 3.258),
        (-0.389, 3.258),
        (-0.732, 3.229),
        (-0.991, 3.138),
        (-1.102, 2.999),
    ]
    loft(
        "bone",
        [
            [(x, 3 + (y - 3) * h, z * w) for z, y in contour]
            for x, h, w in [
                (-5.278, 0.46, 0.849),
                (-5.212, 0.778, 0.933),
                (-5.041, 0.974, 0.99),
                (-4.78, 1, 1),
                (4.89, 1, 1),
                (5.087, 0.954, 0.988),
                (5.226, 0.871, 0.921),
                (5.293, 0.56, 0.849),
            ]
        ],
        True,
    )
    for s in [-1, 1]:
        tube("zinc", (-5.081, 3.053, 1.251 * s), (5.081, 3.053, 1.251 * s), 0.026, n=10)
        for i in range(7):
            box("frame", ((i - 3) * 1.218, 3.045, s * 1.24), (0.053, 0.089, 0.072))
    for x in [-2.21, 1.866]:
        box("frame", (x, 3.39, 0), (0.768, 0.066, 0.746), 0.029)
        box("milk", (x, 3.465, 0), (0.714, 0.131, 0.691), 0.053, roll=0.157)


def ends():
    for s in [-1, 1]:
        with assembly((5.219 * s, 0, 0), yaw=s * pi * 0.5):
            for y, h, mat in [
                (0.962, 1.076, "stripe"),
                (1.522, 0.064, "zinc"),
                (1.594, 0.079, "bone"),
                (1.653, 0.049, "stripe"),
                (1.725, 0.117, "bone"),
            ]:
                box(mat, (0, y, 0), (2.091, h, 0.17), 0.014)
            box("iron", (0, 0.628, 0.169), (2.392, 0.224, 0.178), 0.057)
            box("zinc", (0, 0.691, 0.263), (2.29, 0.038, 0.031), 0.011)
            box("rubber", (0, 0.574, 0.25), (2.337, 0.076, 0.074), 0.023)
            for side in [-1, 1]:
                box("ink", (0.586 * side, 0.627, 0.262), (0.117, 0.278, 0.114), 0.031)
                box("bone", (side * 0.986, 2.391, 0.022), (0.124, 1.286, 0.139), 0.024)
                box(
                    "rubber", (0.493 * side, 1.793, 0.052), (0.994, 0.061, 0.064), 0.017
                )
                box(
                    "rubber",
                    (0.493 * side, 2.877, -0.019),
                    (0.994, 0.074, 0.059),
                    0.009,
                )
                box(
                    "ink",
                    (0.921 * side, 2.33, 0.019),
                    (0.056, 1.071, 0.068),
                    0.007,
                    tilt=-0.085,
                )
                if s > 0 and side < 0:
                    panel(
                        "pane",
                        [
                            (-0.912, 1.796),
                            (-0.912, 2.543),
                            (-0.742, 2.259),
                            (-0.672, 2.321),
                            (-0.588, 2.086),
                            (-0.247, 1.813),
                        ],
                        0.024,
                        0.021,
                    )
                else:
                    box(
                        "pane",
                        (0.463 * side, 2.329, 0.019),
                        (0.908, 1.075, 0.015),
                        0.003,
                        tilt=-0.085,
                    )
            box("iron", (0, 2.326, 0.023), (0.087, 1.098, 0.079), 0.016, tilt=-0.085)
            box("bone", (0, 2.987, -0.045), (2.166, 0.159, 0.206), 0.039)
            for x in [-0.613, 0, 0.613]:
                box("oxide", (x, 3.032, 0.053), (0.174, 0.074, 0.08), 0.033)
            if s > 0:
                nose()
            else:
                cooling()


def nose():
    # Two-piece screen, wiper sweep, polished fluting and knurled headlamps.
    box("frame", (0, 1.183, 0.099), (0.983, 0.669, 0.084), 0.036)
    box("ink", (0, 1.186, 0.148), (0.914, 0.547, 0.032), 0.012)
    for j in range(9):
        box(
            "zinc",
            (0, 0.923 + 0.062 * j, 0.169),
            (0.938, 0.029, 0.044),
            0.006,
            tilt=0.264,
        )
    for dx in [-0.39, -0.253, 0, 0.253, 0.39]:
        box("frame", (dx, 1.186, 0.184), (0.039, 0.556, 0.037), 0.006)
    for s in [-1, 1]:
        headlight(s * 0.828, 1.177, 0.116, s < 0)
        for r, y, mat in [(0.091, 1.488, "iron"), (0.074, 1.492, "oxide")]:
            tube(mat, (0.816 * s, y, 0.08), (0.816 * s, y, 0.154 - 0.09 * r), r, n=18)
        for y in [0.757, 0.896, 1.431]:
            box("zinc", (s * 0.747, y, 0.101), (0.485, 0.021, 0.029), 0.004)
        tube("zinc", (0.332 * s, 1.744, 0.118), (0.332 * s, 1.744, 0.197), 0.043, n=12)
        x = 0.54 * s
        y = 2.014 if s > 0 else 1.695
        tube("iron", (0.333 * s, 1.746, 0.179), (x, y, 0.158), 0.015, n=10)
        box(
            "rubber",
            (x, y, 0.148),
            (0.57, 0.023, 0.029),
            0.006,
            roll=0.566 if s > 0 else -0.128,
        )
        pipe(
            [
                (s * 0.997, 2.796, 0.066),
                (s * 1.179, 2.809, 0.303),
                (s * 1.382, 2.787, 0.337),
                (s * 1.448, 2.726, 0.337),
                (s * 1.448, 2.466, 0.336),
            ],
            0.022,
            "iron",
        )
        with assembly((s * 1.442, 2.45, 0.334), yaw=s * 0.242, roll=s * 0.113):
            box("frame", (0, 0, 0), (0.187, 0.344, 0.057), 0.028)
            box("glass", (0, 0, -0.037), (0.161, 0.323, 0.019), 0.016)
    tube("ink", (0, 1.367, 0.193), (0, 1.367, 0.264), 0.092, n=24)
    ring(0, 1.367, 0.265, 0.077, 0.015, "brass")
    for s in [-1, 1]:
        beam("brass", (s * 0.066, 1.391), (s * 0.222, 1.423), 0.024, 0.014, 0.271)


def cooling():
    box("ink", (0, 1.182, 0.124), (1.433, 0.621, 0.041))
    for row in range(7):
        box(
            "stripe",
            (0, 0.916 + 0.083 * row, 0.168),
            (1.436, 0.054, 0.129),
            0.005,
            tilt=0.31,
        )
    for s in [-1, 1]:
        for y in [0.927, 1.306]:
            tube("frame", (0.91 * s, y, 0.078), (0.91 * s, y, 0.127), 0.097, n=24)
            tube(
                "stripe" if y < 1 else "oxide",
                (0.91 * s, y, 0.131),
                (0.91 * s, y, 0.147),
                0.084,
                n=24,
            )
        pipe(
            [
                (s * 0.391, 0.815, 0.16),
                (s * 0.391, 0.826, 0.36),
                (s * 0.391, 3.427, 0.36),
                (s * 0.391, 3.572, 0.221),
                (s * 0.391, 3.572, -0.488),
                (s * 0.391, 3.384, -0.51),
            ],
            0.039,
            "frame",
        )
    for j in range(9):
        tube(
            "zinc",
            (-0.396, 0.87 + j * 0.302, 0.36),
            (0.396, 0.87 + j * 0.302, 0.36),
            0.028,
            n=10,
        )


def instrument(r, angle):
    # Offset bezels, calibrated dials and one needle behind the hub cap.
    tube("zinc", (0, 0, 0), (0, 0, 0.028), r, n=24, bevel=0.002)
    tube("ink", (0, 0, 0.026), (0, 0, 0.03), r * 0.894, n=24)
    for i in range(13):
        a = 0.72 * pi - 1.44 * pi * i / 12
        box(
            "paper",
            (sin(a) * r * 0.736, cos(a) * r * 0.736, 0.031),
            (0.003, 0.157 * r, 0.004),
            0,
            roll=-a,
        )
    tube(
        "oxide",
        (0, 0, 0.036),
        (0.728 * r * sin(angle), 0.728 * r * cos(angle), 0.036),
        0.004,
        0.001,
        n=7,
    )
    tube("brass", (0, 0, 0.032), (0, 0, 0.044), 0.009, n=10)


def cockpit():
    # LHD. The step at the right continues inward to the fare machine.
    box("marine", (4.894, 1.374, -0.612), (0.543, 0.733, 1.013), 0.057)
    box("bone", (4.851, 1.741, -0.547), (0.788, 0.116, 1.172), 0.047)
    with assembly((4.631, 1.751, -0.682), yaw=-pi / 2, tilt=-0.544):
        box("ink", (0, 0.0, -0.039), (0.691, 0.309, 0.221), 0.039)
        for x, y, r, d in [
            (-0.254, 0.009, 0.067, -0.31),
            (-0.071, 0.013, 0.107, -1.983),
            (0.117, 0.026, 0.069, 0.341),
            (0.256, 0.013, 0.048, 0.66),
        ]:
            with assembly((x, y, 0.071)):
                instrument(r, d)
        for j in range(6):
            x = 0.044 + 0.045 * j
            tube("brass", (x, -0.086, 0.073), (x, -0.086, 0.091), 0.014, n=10)
            tube(
                "stripe" if j == 3 else "ink",
                (x, -0.086, 0.087),
                (x, -0.086, 0.113),
                0.011,
                n=10,
            )
    tube("ink", (4.711, 1.013, -0.676), (4.411, 1.863, -0.676), 0.052, n=18)
    with assembly((4.413, 1.884, -0.676), yaw=-pi / 2, tilt=-1.181):
        steering()
    for z in [-0.794, -0.534]:
        box("rubber", (4.479, 1.129, z), (0.134, 0.043, 0.133), 0.009, roll=0.572)
    tube("ink", (3.984, 1.002, -0.214), (3.918, 1.651, -0.186), 0.018, n=12)
    tube(
        "timber",
        (3.918, 1.617, -0.186),
        (3.916, 1.702, -0.186),
        0.039,
        n=16,
        bevel=0.026,
    )
    for z in [-1.021, -0.289]:
        tube("iron", (3.63, 1.011, z), (3.63, 1.269, z), 0.028, n=12)
    box("ink", (3.721, 1.317, -0.657), (0.551, 0.171, 0.803), 0.04)
    box("wine", (3.727, 1.455, -0.657), (0.586, 0.154, 0.757), 0.065)
    box("wine", (3.462, 1.855, -0.657), (0.137, 0.926, 0.794), 0.051, roll=0.137)
    box("wine", (3.383, 2.372, -0.657), (0.156, 0.216, 0.413), 0.055)
    for y in [1.648, 1.731, 1.814]:
        box(
            "timber",
            (3.529 - (y - 1.861) * 0.135, y, -0.657),
            (0.018, 0.013, 0.695),
            0.003,
        )
    # The driver clipped a picture to the dash and left the last ticket in the punch.
    with assembly((4.875, 1.859, -0.231), yaw=-pi * 0.5, tilt=-0.242):
        box("paper", (0, 0, -0.011), (0.126, 0.164, 0.014), 0.002)
        page(9, 0.12, 0.157)
        box("zinc", (0, 0.075, 0), (0.048, 0.024, 0.023), 0.002)
    with assembly((4.691, 1.552, 0.154), yaw=-1.921):
        box("marine", (0, -0.192, -0.028), (0.211, 0.754, 0.206), 0.024)
        box("frame", (0, 0.115, 0.0), (0.292, 0.178, 0.342), 0.023)
        for s in [-1, 1]:
            box("brass", (s * 0.124, 0.263, -0.038), (0.024, 0.245, 0.241), 0.012)
        tube("ink", (-0.154, 0.344, -0.097), (0.144, 0.344, -0.097), 0.033, n=16)
        tube("paper", (-0.096, 0.334, -0.099), (0.096, 0.334, -0.099), 0.088, n=24)
        box("paper", (0, 0.304, 0.016), (0.163, 0.223, 0.009), 0.001, tilt=-0.29)
        box("brass", (0, 0.253, 0.098), (0.261, 0.063, 0.099), 0.006)
        for i in range(4):
            tube(
                "ink",
                ((i - 1.5) * 0.059, 0.225, 0.169),
                ((i - 1.5) * 0.059, 0.225, 0.213),
                0.022,
                n=14,
            )
        with assembly((0, 0.175, 0.267), tilt=-1.186):
            page(14, 0.153, 0.214)
        tube("brass", (-0.153, 0.227, 0.054), (-0.099, 0.227, 0.054), 0.026, n=16)


def lever():
    tube("zinc", (0, 0, 0), (-0.047, 0, 0.025), 0.014, n=12)
    tube("zinc", (-0.047, 0, 0.025), (-0.066, 0.153, -0.027), 0.012, n=12)
    tube(
        "ink",
        (-0.066, 0.123, -0.026),
        (-0.066, 0.212, -0.026),
        0.023,
        n=16,
        bevel=0.011,
    )


def seats():
    for side in [-1, 1]:
        for n in range(7):
            x = 2.876 - n * 0.916
            z = 0.824 * side
            tone = "wine" if (n, side) not in [(2, -1), (4, 1), (6, 1)] else "timber"
            with assembly((x, DECK, z)):
                box("iron", (0, 0.173, 0), (0.114, 0.327, 0.094), 0.014)
                tube(
                    "ink", (-0.162, 0.299, -0.351), (-0.164, 0.299, 0.353), 0.031, n=10
                )
                for a in [-1, 1]:
                    pipe(
                        [
                            (0.244, 0.283, 0.316 * a),
                            (-0.221, 0.283, 0.316 * a),
                            (-0.279, 0.349, 0.316 * a),
                            (-0.354, 0.925, 0.316 * a),
                            (-0.343, 1.051, 0.316 * a),
                        ],
                        0.019,
                        "zinc",
                    )
                if n == 4 and side == 1:
                    for j in range(7):
                        box(
                            "plank",
                            (-0.207 + j * 0.07, 0.328, 0.0),
                            (0.063, 0.051, 0.674),
                            0.007,
                        )
                else:
                    box(tone, (0, 0.389, 0), (0.531, 0.158, 0.679), 0.067)
                    box("timber", (0, 0.319, 0), (0.508, 0.036, 0.657), 0.016)
                with assembly((-0.24, 0.726, 0), roll=0.108):
                    box(tone, (0, 0, 0), (0.147, 0.601, 0.682), 0.053)
                    box("marine", (-0.074, 0.0, 0.0), (0.029, 0.53, 0.646), 0.048)
                    for offset in [-0.239, 0.239]:
                        tube(
                            "zinc",
                            (-0.094, 0.194, offset),
                            (-0.105, 0.194, offset),
                            0.011,
                            n=7,
                        )
                    pipe(
                        [
                            (-0.048, 0.293, -0.183),
                            (-0.048, 0.376, -0.183),
                            (-0.048, 0.404, -0.136),
                            (-0.048, 0.404, 0.142),
                            (-0.048, 0.379, 0.188),
                            (-0.048, 0.292, 0.188),
                        ],
                        0.015,
                        "zinc",
                    )
        tube(
            "brass",
            (-4.823, 2.902, 0.536 * side),
            (4.683, 2.902, 0.536 * side),
            0.025,
            n=14,
        )
        for n in range(12):
            x = 3.104 - 0.571 * n
            if n % 2:
                continue
            box("zinc", (x, 3.013, 0.536 * side), (0.059, 0.251, 0.065), 0.014)
            with assembly(
                (x - 0.26, 2.902, 0.536 * side), tilt=random.uniform(-0.193, 0.173)
            ):
                tube("timber", (0, 0.024, -0.024), (0, -0.179, -0.021), 0.016, n=10)
                tube("timber", (0, 0.024, 0.024), (0, -0.179, 0.021), 0.016, n=10)
                tube("brass", (0, -0.123, -0.037), (0, -0.123, 0.037), 0.017, n=12)
                ring(0, -0.239, 0, 0.079, 0.011, "bone")
    # Grab rails beside the two wheel boxes. Leave 94 cm to walk through.
    for x in [-1.427, 1.318]:
        for s in [-1, 1]:
            tube("brass", (x, DECK, s * 0.534), (x, 2.923, s * 0.534), 0.023, n=12)
            tube("marine", (x, 1.927, s * 0.534), (x, 2.336, s * 0.534), 0.029, n=12)
    for i in range(4):
        x = -3.728 + i * 2.461
        box("frame", (x, 3.196, 0.0), (0.831, 0.062, 0.219), 0.029)
        box("filament", (x, 3.151, 0), (0.786, 0.061, 0.163), 0.027)
    # Tambour bench across the back wall left clear of the descending steps.
    for i in range(4):
        box("marine", (-4.851, 1.239, -0.91 + i * 0.413), (0.422, 0.461, 0.398), 0.043)
        box("timber", (-5.061, 1.585, -0.91 + i * 0.413), (0.133, 0.619, 0.398), 0.041)
    with assembly((1.058, 1.465, 0.823), yaw=-pi * 0.475):
        luggage(0.581, 0.21, 0.383, "wine")
    with assembly((-1.714, 1.464, -0.829), yaw=1.348):
        luggage(0.527, 0.161, 0.368, "cloth")
    with assembly((-0.867, 1.01, 0.096), yaw=0.4, tilt=-pi / 2):
        page(14, 0.131, 0.189)


def roof_load():
    for s in [-1, 1]:
        for h in [3.435, 3.667]:
            tube("frame", (-4.981, h, 0.99 * s), (-0.841, h, 0.99 * s), 0.035, n=10)
            tube(
                "zinc",
                (-2.976 + 2.053 * s, h, -0.991),
                (-2.976 + 2.053 * s, h, 0.991),
                0.026,
                n=10,
            )
    for j in range(10):
        x = -4.917 + j * 0.454
        box("plank", (x, 3.451, 0), (0.391, 0.041, 1.891), 0.003)
        for s in [-1, 1]:
            tube("iron", (x, 3.278, s * 0.986), (x, 3.69, s * 0.986), 0.023, n=12)
    for x, z, a, w, d, mat in [
        (-4.49, 0.378, -0.119, 0.691, 0.416, "wine"),
        (-3.31, -0.521, 0.083, 0.922, 0.571, "timber"),
        (-1.715, 0.084, 0.243, 1.026, 0.711, "cloth"),
    ]:
        with assembly((x, 3.487, z), yaw=a):
            luggage(w, 0.414, d, mat)

    # Woven rope bights and a patched canvas tied over the long case.
    def tarp(u, v):
        x = -2.981 + 2.007 * u
        wave = 0.061 * sin(23 * u + v * 6.92) + 0.027 * cos(14 * v + 31 * u)
        h = 3.952 + wave - min(0.418, max(0.0, abs(v - 0.5) - 0.181) * 1.355)
        return x, h, 0.863 - v * 1.771 + 0.044 * sin(u * 42.19 + v * 6.77)

    fabric("curtain", 31, 20, tarp)
    for u in [0.162, 0.801]:
        x = -2.981 + 2.007 * u
        for s in [-1, 1]:
            cable((x, 3.681, s * 0.99), (x, 4.021, s * 0.341), 0.021, 0.018, "sand")
        cable((x, 4.021, -0.346), (x, 4.021, 0.346), 0.027, 0.016, "sand")
    # Open ventilation roof over the driver and the first row.
    for s in [-1, 1]:
        for j in range(3):
            box(
                "zinc",
                (3.326, 3.354, s * (0.466 + 0.137 * j)),
                (2.681, 0.053, 0.027),
                0.007,
            )


def interior():
    seats()
    cockpit()
    # Ticket cord and a bakelite bell mounted at the front.
    for i in range(6):
        cable(
            (-3.249 + i * 1.094, 2.756, -0.898),
            (-2.155 + i * 1.094, 2.756, -0.898),
            0.046,
            0.012,
            "timber",
        )
    for x in [-2.87, 1.466]:
        with assembly((x, 2.499, -1.021), yaw=0.037):
            box("timber", (0, 0, -0.011), (0.393, 0.517, 0.027), 0.013)
            page(7 if x > 0 else 4, 0.359, 0.486, 0.009)


if __name__ == "__main__":
    chassis()
    greenhouse()
    roof()
    ends()
    roof_load()
    save("relief_bus")
    interior()
    save("bus_fittings")
    lever()
    save("ticket_punch")
