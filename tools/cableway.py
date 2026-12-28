"""Bicable tram salvaged from the hillside concentrator. Car floor is y=0."""

from math import pi
from architecture import cable, pipe, transom
from fittings import bolts, ring
from mesh_parts import assembly, beam, box, plate, tube
from town_materials import save

HANGER = 4.612
GAUGE = 3.15
DECK = 4.392


def waist(width, paint, lights=1):
    box(paint, (0, 0.38, -0.054), (width, 0.797, 0.119), 0.016)
    box("milk", (0, 0.583, 0.009), (width, 0.137, 0.013), 0.002)
    for y, h in [(0.134, 0.031), (0.735, 0.066)]:
        box("zinc", (0, y, 0.027), (width, h, 0.059), 0.003)
    box("ink", (0, 0.799, 0.006), (width, 0.072, 0.134))
    # Wide flush glazing with a toplight hinged outwards. Keep the sightline
    # to the towers and to the other car clear at a standing passenger's eye.
    box("pane", (0, 1.522, -0.049), (width - 0.045, 1.421, 0.029), 0)
    for s in [-1, 1]:
        x = s * (width * 0.5 - 0.044)
        box("iron", (x, 1.524, -0.022), (0.085, 1.422, 0.113), 0.008)
        box("rubber", (x - s * 0.044, 1.522, -0.054), (0.038, 1.424, 0.078), 0.006)
    for j in range(1, lights):
        x = width * (j / lights - 0.5)
        box("iron", (x, 1.524, -0.042), (0.048, 1.424, 0.086), 0.006)
    for ht in [0.844, 2.037, 2.214]:
        box("ink", (0, ht, -0.039), (width, 0.043, 0.089), 0.005)
    for x in [-0.281 * width, 0.281 * width]:
        box("zinc", (x, 2.213, -0.052), (0.113, 0.058, 0.123), 0.006)
        tube("brass", (x, 2.019, -0.097), (x, 2.06, -0.147), 0.012, n=8)
    box("zinc", (0, 0.794, 0.014), (width, 0.033, 0.139), 0.005)
    box("milk", (0, 2.329, -0.05), (width, 0.203, 0.137))
    for x in [0.123 - width * 0.5, width * 0.5 - 0.123]:
        for y in [0.241, 0.412, 0.686]:
            tube("iron", (x, y, 0.0), (x, y, 0.022), 0.017, n=7)
    for y in [0.254, 0.331, 0.407]:
        box(paint, (0, y, 0.012), (width - 0.092, 0.029, 0.032), 0.009)


def slide(paint):
    box(paint, (0, 0.352, 0.0), (0.727, 0.678, 0.087))
    for s in [-1, 1]:
        box("iron", (s * 0.331, 1.245, 0), (0.061, 1.946, 0.1), 0.006)
        box("zinc", (s * 0.283, 0.351, 0.0), (0.014, 0.45, 0.092), 0)
    box(paint, (0, 2.151, 0), (0.731, 0.186, 0.091))
    box("milk", (0, 0.576, 0), (0.707, 0.091, 0.098), 0.003)
    transom(0, 1.376, 0.053, 0.623, 1.422, 1, "ink", "pane")
    pipe(
        [
            (0.242, 0.758, -0.056),
            (0.242, 0.758, -0.098),
            (0.242, 1.189, -0.098),
            (0.242, 1.189, -0.062),
        ],
        0.015,
        "brass",
    )


def hanger():
    # The trolley rocks with the grade while the suspended body stays upright.
    for s in [-1, 1]:
        for z in [-0.693, 0.693]:
            tube("iron", (s * 1.12, 2.659, z), (s * 0.243, 3.346, z * 0.9), 0.066)
            tube("frame", (s * 0.243, 3.346, z * 0.9), (0, 3.911, z * 0.366), 0.062)
            tube("zinc", (s * 1.211, 2.652, z), (s * 0.563, 2.652, z), 0.061)
        box("frame", (0.0, 3.361, s * 0.613), (0.667, 0.151, 0.137))
        beam("frame", (-0.184, 3.577), (0.0, 3.998), 0.118, 0.098, s * 0.211)
        beam("frame", (0.184, 3.577), (0.0, 3.998), 0.118, 0.098, s * 0.211)
    tube("iron", (0, 4.017, -0.314), (0, 4.017, 0.314), 0.138)
    bolts(0, 4.017, 0.314, 0.106, 8, 0.014, 0.016)
    cable((-0.037, 3.346, -0.717), (0.72, 2.61, -0.776), 0.127, 0.022)


def carriage(paint):
    plate(
        "iron",
        [(-0.276, 1.611, -1.092, 1.063, 0.248), (-0.143, 1.784, -1.254, 1.239, 0.289)],
        0.017,
    )
    plate(
        "zinc",
        [(-0.144, 1.779, -1.248, 1.238, 0.284), (-0.063, 1.768, -1.24, 1.226, 0.284)],
        0.011,
    )
    plate(
        "rubber",
        [(-0.067, 1.743, -1.229, 1.211, 0.283), (0, 1.741, -1.231, 1.209, 0.281)],
        0.003,
    )
    for x in [-1.16, -0.64, 0, 0.64, 1.16]:
        box("frame", (x, -0.283, 0.0), (0.138, 0.144, 1.982))
    for s in [-1, 1]:
        with assembly((1.697 * s, 0, 0), yaw=s * pi / 2):
            waist(1.902, paint)
            # A pair of bars inside each end window.
            for h in [0.564, 0.932]:
                tube("brass", (-0.937, h, -0.194), (0.937, h, -0.194), 0.025)
            for x in [-0.837, 0.837]:
                tube("zinc", (x, 0.569, -0.193), (x, 0.568, 0), 0.032)
                tube("iron", (x, 0.214, 0.0), (x, 0.214, 0.071), 0.084)
                tube("filament", (x, 0.214, 0.069), (x, 0.214, 0.085), 0.056)
        with assembly((s * 1.123, 0, 1.189)):
            waist(0.743, paint)
            box("ink", (-s * 0.379, 1.121, 0), (0.064, 2.369, 0.117))
            box("milk", (-s * 0.36, 2.309, 0.017), (0.777, 0.158, 0.127))
            tube("iron", (s * 0.175, 0.0, -0.218), (s * 0.175, 2.344, -0.218), 0.027)
        for t in [-1, 1]:
            with assembly((s * 1.557, 0, t * 1.059), yaw=pi * (0.5 - 0.254 * t) * s):
                box("iron", (0, 1.149, 0), (0.406, 2.469, 0.126))
                box(paint, (0, 0.381, 0.064), (0.397, 0.786, 0.026))
                box("milk", (0, 0.584, 0.083), (0.408, 0.137, 0.015), 0.001)
                box("milk", (0, 2.31, 0.068), (0.386, 0.268, 0.043))
                box("rubber", (0, 1.496, 0.068), (0.238, 1.329, 0.029))
                for y in [0.955, 1.249, 1.86, 2.051]:
                    tube("zinc", (0, y, 0.074), (0, y, 0.117), 0.023, n=8)
    with assembly((0, 0, -1.19), yaw=pi):
        waist(2.979, paint, 2)
        # Small embossed mine emblem, outlined in brass. No lettering.
        for x in [-0.843, 0.843]:
            with assembly((x, 0.356, 0.047)):
                tube("frame", (0, 0, -0.03), (0, 0, 0.006), 0.161, n=18)
                ring(0, 0, 0.016, 0.146, 0.01, "brass")
                for s in [-1, 1]:
                    beam(
                        "brass",
                        (-s * 0.064, -0.103),
                        (s * 0.053, 0.093),
                        0.019,
                        0.017,
                        0.021,
                    )
                    box(
                        "brass",
                        (s * 0.041, 0.058, 0.026),
                        (0.113, 0.031, 0.024),
                        0.004,
                        roll=-s * 0.52,
                    )
    box(paint, (0, 2.319, 1.229), (1.638, 0.186, 0.194))
    box("iron", (0, 2.219, 1.287), (3.044, 0.071, 0.093))
    box("zinc", (0, 0.019, 1.231), (1.52, 0.047, 0.112), 0.003)
    # Rounded rain capping and guide track above the glass.
    plate(
        "ink",
        [(2.342, 1.78, -1.237, 1.242, 0.28), (2.411, 1.834, -1.303, 1.334, 0.296)],
        0.009,
    )
    plate(
        "milk",
        [
            (2.411, 1.832, -1.296, 1.331, 0.289),
            (2.443, 1.837, -1.301, 1.338, 0.306),
            (2.576, 1.781, -1.223, 1.252, 0.314),
            (2.664, 1.568, -0.919, 0.912, 0.324),
        ],
        0.009,
    )
    for x in [-1.315, -0.69, 0.69, 1.315]:
        box("zinc", (x, 2.636, 0), (0.046, 0.092, 1.941))
    box("jade", (0, 2.336, 0), (0.378, 0.083, 1.92))
    box("light", (0, 2.269, 0), (0.19, 0.061, 0.874))
    for s in [-1, 1]:
        box("ink", (s * 0.487, 2.678, 0.18), (0.327, 0.083, 0.47))
        for j in range(4):
            box(
                "zinc",
                (s * 0.487, 2.739, 0.078 + 0.08 * j),
                (0.288, 0.037, 0.063),
                0.002,
                tilt=0.271,
            )
        tube("brass", (s * 1.17, 2.193, -0.72), (s * 1.173, 2.194, 0.832), 0.027)
    # Individual ash slats across the rear wall, painted under-seat tool locker.
    box("frame", (0.0, 0.196, -0.844), (2.661, 0.348, 0.38))
    for j in range(6):
        box("boards", (0.0, 0.427, -1.043 + j * 0.079), (2.702, 0.071, 0.069), 0.008)
    for j in range(3):
        box(
            "plank",
            (0.0, 0.501 + j * 0.083, -1.013 - j * 0.016),
            (2.705, 0.076, 0.052),
            0.006,
            tilt=-0.151,
        )
    for x in [-1.27, -0.571, 0.579, 1.266]:
        box("iron", (x, 0.398, -0.844), (0.074, 0.09, 0.478))
    for x in [-0.714, 0.714]:
        box("jade", (x, 0.212, -0.627), (1.056, 0.258, 0.064))
        box("zinc", (x, 0.269, -0.578), (0.182, 0.036, 0.051))
    with assembly((1.053, 0.184, 0.674)):
        tube("stripe", (0, 0, 0), (0, 0.428, 0), 0.109)
        tube("stripe", (0, 0.419, 0), (0, 0.503, 0), 0.109, 0.046)
        box("iron", (0, 0.56, 0), (0.184, 0.071, 0.054))
        for y in [0.027, 0.285]:
            tube("iron", (0, y, 0), (0, y + 0.036, 0), 0.12)
        pipe(
            [(0.073, 0.554, 0), (0.162, 0.453, 0), (0.151, 0.094, 0.0)], 0.014, "rubber"
        )
    with assembly((-1.082, 1.08, 0.954), yaw=pi):
        box("iron", (0, 0, -0.037), (0.297, 0.55, 0.177), 0.026)
        for i in range(4):
            box("ink", (0, 0.115 + 0.026 * i, 0.055), (0.153, 0.013, 0.011), 0.002)
        tube("brass", (0, -0.064, 0.024), (0, -0.064, 0.092), 0.083)
        tube("stripe", (0, -0.064, 0.084), (0, -0.064, 0.123), 0.063)
    hanger()
    save("red_tram" if paint == "stripe" else "green_tram")


def trolley():
    # Origin at the moving suspension pin. Groove centre touches the wire.
    for x in [-0.682, -0.316, 0.316, 0.682]:
        tube("ink", (x, 0.746, -0.079), (x, 0.746, 0.079), 0.166, n=18)
        for s in [-1, 1]:
            tube("zinc", (x, 0.746, s * 0.024), (x, 0.746, s * 0.066), 0.186, n=18)
            tube("iron", (x, 0.746, s * 0.077), (x, 0.746, s * 0.216), 0.052, n=8)
    for s in [-1, 1]:
        z = s * 0.136
        box("frame", (0, 0.768, z), (1.812, 0.203, 0.107))
        for d in [-1, 1]:
            beam("iron", (0, 0), (d * 0.574, 0.746), 0.088, 0.096, z)
            tube("zinc", (d * 0.647, 0.438, z), (d * 0.647, 0.756, z), 0.044)
    box("iron", (0, 0.483, 0), (0.491, 0.151, 0.456))
    save("trolley_grip")


def portal(tall):
    from architecture import ladder, veranda

    # All spans pass above the floor centre. The suspension point is the
    # fixed origin while the foundation legs sink into the two banks.
    segments = 10 if tall else 4
    depth = 32.46 if tall else 12.912
    top = 6.582
    colour = "rust" if tall else "jade"
    for s in [-1, 1]:
        for t in [-1, 1]:

            def corner(i):
                frac = i / segments
                width = (1 - frac) * (2.419 if tall else 1.646) + 0.763 * frac
                return (
                    width * t,
                    top - depth * (1 - frac),
                    s * (6.111 + width - 0.607),
                )

            a, b = corner(0), corner(segments)
            x, y, z = a
            box("cement", (x, y + 1.387, z), (1.031, 3.67, 1.149), 0.093)
            box("spall", (x, y + 2.796, z), (1.194, 0.278, 1.212))
            tube("frame", a, b, 0.169, 0.099, n=8)
            for j in range(segments):
                x1, y1, z1 = corner(j)
                x2, y2, z2 = corner(j + 1)
                tube(colour, (x1, y1, z1), (-x2, y2, z2), 0.089, 0.069, n=7)
                box("iron", (x2, y2, z2), (0.145, 0.167, 0.469))
                tube(
                    "zinc",
                    (x2, y2 - 0.203, z2 + 0.241),
                    (x2, y2 + 0.209, z2 + 0.241),
                    0.043,
                    n=7,
                )
                if t == 1:
                    box("frame", (0, y2, z2), (2 * x2, 0.137, 0.163))
                    if j % 2 == 0:
                        box("ink", (x2, y2, z2), (0.41, 0.402, 0.269), 0.024)
                    for u in [-1, 1]:
                        offset = 0.426 * u
                        tube(
                            "iron",
                            (x1, y1, z1 + offset),
                            (x2, y2, z2 + offset),
                            0.052,
                            n=8,
                        )
    for t in [-1, 1]:
        x = t * 0.752
        for h in [6.49, 7.312]:
            box("frame", (x, h, 0), (0.198, 0.196, 13.437))
        for i in range(14):
            tube(
                "rust",
                (x, 6.547, (i - 7) * 0.916),
                (x, 7.316, (i - 6) * 0.916),
                0.059,
                n=8,
            )
    box("iron", (0, 7.448, 0), (1.939, 0.114, 13.663))
    for s in [-1, 1]:
        with assembly((s * 0.899, 7.487, 0), yaw=pi / 2):
            veranda(-6.692, 6.692, 0.0, 0.0, "hazard")
        with assembly((0.0, 7.487, s * 6.642)):
            veranda(-0.881, 0.881, 0, 0, "frame")
        # Back-stays are outside the rolling envelope of the free hanger.
        z = s * 4.061
        tube("frame", (0, 4.316, z), (0, 6.481, z), 0.101)
        for sign in [-1, 1]:
            tube(colour, (0, 4.33, z), (sign * 1.433, 6.463, z), 0.08)
            box("iron", (sign * 1.313, 6.453, z), (0.653, 0.141, 0.453))
        box("frame", (0, 6.437, z), (2.974, 0.166, 0.231))
        for i in range(4):
            x = (i - 1.5) * 0.31
            y = 4.433 + x * 0.332
            tube("ink", (x, y, 3.061 * s), (x, y, 3.297 * s), 0.142, n=14)
            tube("frame", (x, y, 3.253 * s), (x, y, z), 0.047, n=8)
        beam("frame", (-0.636, 4.22), (0.647, 4.641), 0.217, 0.173, z)
    post = 6.26 if tall else -6.26
    with assembly((0.771, top - depth + 2.67, post), yaw=pi / 2):
        ladder(depth - 1.726, 0.583, "hazard")
    box("iron", (0, 8.349, post), (0.936, 0.293, 0.672))
    tube("redlight", (0, 8.473, post), (0, 8.784, post), 0.137)
    tube("zinc", (0, 8.773, post), (0, 8.819, post), 0.17)
    save("long_trestle" if tall else "short_trestle")
