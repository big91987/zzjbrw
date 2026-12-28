"""Rebuild the west sea weather platform and its navigation buoys.

Coordinates are metres above the main deck. Negative Z faces the beach.
The azimuth drive, masthead cups, switch and floats have independent
origins. The stationary structure carries the collision and the rain mask.
"""

from math import cos, sin, pi, tau
from architecture import cable, facade, gooseneck, pipe, steps, transom
from build_drain import descent
from fittings import anglepoise, bolts, books, pressure_gauge, ring, wheel_valve
from harbour import davit
from landing import bollard, life_ring, pulley
from letterpress import frame, notice, page
from mesh_parts import assembly, box, fabric, palette, tube
from roadhouse import porcelain
from town_materials import save
from coachwork import emboss, lamp_glass

palette(echo="5eb998", code_lamp="ff2116")

LADDER = -4.68
DECK = 3.462
FRONT = -5.6


def rail(a, b, n, height=1.034):
    # Flat kick boards and deep channel stanchions stop feet below the two
    # pipe rails. The top tube returns neatly into the end uprights.
    x, y, z = a
    u, v, w = b
    assert abs(y - v) < 0.001 and (x == u or z == w)
    for i in range(n + 1):
        f = i / n
        p = x + (u - x) * f
        q = z + (w - z) * f
        box("frame", (p, y + 0.029, q), (0.17, 0.064, 0.168), 0.003)
        tube("iron", (p, y, q), (p, y + height, q), 0.044, n=10)
        tube(
            "hazard",
            (p, y + height - 0.094, q),
            (p, y + height + 0.026, q),
            0.052,
            n=10,
        )
    for dy, r in [(0.492, 0.034), (height, 0.045)]:
        tube("zinc" if dy < 0.5 else "hazard", (x, y + dy, z), (u, y + dy, w), r, n=10)
    box(
        "iron",
        ((x + u) * 0.5, y + height - 0.069, (z + w) * 0.5),
        (abs(u - x) + 0.085, 0.082, abs(z - w) + 0.085),
        0.011,
    )
    box(
        "oxide",
        ((x + u) * 0.5, y + 0.071, (z + w) * 0.5),
        (abs(x - u) + 0.052, 0.141, abs(z - w) + 0.052),
        0.002,
    )


def piling():
    # Cast pile shoe, old water line, draft bands and a sacrificial anode.
    tube("cement", (0, -13.4, 0), (0, -3.924, 0), 0.773, 0.713, n=20)
    tube("frame", (0, -4.175, 0), (0, -0.591, 0), 0.575, n=24)
    for y, r, h, mat in [
        (-4.34, 0.786, 0.379, "rebar"),
        (-3.954, 0.61, 0.643, "ink"),
        (-3.317, 0.614, 1.111, "rust"),
        (-2.187, 0.617, 0.781, "oxide"),
        (-1.405, 0.615, 0.381, "bone"),
        (-1.025, 0.638, 0.473, "stripe"),
    ]:
        tube(mat, (0, y, 0), (0, y + h, 0), r, n=24, bevel=0.012)
    for y in [-4.18, -3.0, -1.19, -0.733]:
        tube("iron", (0, y, 0), (0, y + 0.121, 0), 0.689, n=24, bevel=0.009)
    for i in range(10):
        with assembly((0, 0, 0), yaw=i * tau / 10):
            box("rust", (0, -1.086, 0.728), (0.078, 0.744, 0.351), 0.014)
            tube("zinc", (0, -0.841, 0.796), (0, -0.58, 0.796), 0.067, n=6)
    box("frame", (0, -0.59, 0), (1.831, 0.286, 1.783), 0.041)


def foundation():
    # Six piles, cross bracing, two longitudinal girders and a tide ladder.
    for x in [-7.83, 0, 7.83]:
        for z in [-4.02, 4.02]:
            with assembly((x, 0, z)):
                piling()
        for d in [-1, 1]:
            tube(
                "frame",
                (x - 0.154 * d, -3.81, -3.94 * d),
                (x - 0.154 * d, -0.881, 3.94 * d),
                0.141,
                n=10,
            )
    for s in [-1, 1]:
        z = s * 4.02
        for x in [-7.83, 0]:
            for d in [-1, 1]:
                a = (x + 3.915 - 3.769 * d, -3.719, z - 0.142 * d)
                b = (x + 3.915 + 3.769 * d, -0.811, z - 0.142 * d)
                tube("rebar", a, b, 0.127, n=10)
                tube(
                    "frame",
                    a,
                    tuple(0.867 * u + 0.133 * v for u, v in zip(a, b)),
                    0.172,
                    n=10,
                )
        for h in [-0.65, -0.381]:
            box("iron", (0, h, z), (19.96, 0.053, 0.47), 0)
        box("rust", (0, -0.514, z), (19.94, 0.307, 0.123), 0.002)
    for x in range(-10, 11):
        box("frame", (x, -0.264, 0), (0.132, 0.267, 11.2))
    for z in [FRONT + 0.054, 5.546]:
        box("rust", (0, -0.268, z), (20.127, 0.462, 0.135), 0.014)
        for i in range(42):
            x = (i - 20.5) * 0.476
            tube("zinc", (x, -0.212, z - 0.093), (x, -0.212, z + 0.093), 0.031, n=6)
    for i in range(5):
        x = (i - 2) * 4
        for s in [-1, 1]:
            box(
                "iron" if i != 1 else "frame",
                (x, -0.087, 2.8 * s),
                (4, 0.17, 5.6),
                0.006,
            )
            box("zinc", (x - 1.971, -0.003, s * 2.8), (0.041, 0.011, 5.6), 0.003)
    with assembly((LADDER, 0, FRONT - 0.174)):
        descent(19)
        for s in [-1, 1]:
            box("hazard", (0.623 * s, 0.003, 0.883), (0.113, 0.011, 1.415), 0)
            tube(
                "iron",
                (0.468 * s, -4.634, 0.349),
                (0.468 * s, -0.27, 0.349),
                0.083,
                n=8,
            )
            tube(
                "frame",
                (0.468 * s, -3.262, 0.39),
                (0.468 * s, -0.27, 1.592),
                0.078,
                n=10,
            )
    for s in [-1, 1]:
        rail((s * 9.923, 0, FRONT + 0.08), (s * 9.923, 0, 5.52), 7)
        for z in [4.64, -4.68]:
            with assembly((s * 9.33, 0, z), yaw=pi * 0.5 * s):
                bollard()
    rail((-9.923, 0, 5.52), (9.923, 0, 5.52), 12)
    for a, b, n in [(-9.923, LADDER - 0.611, 3), (LADDER + 0.611, 9.923, 8)]:
        rail((a, 0, FRONT + 0.08), (b, 0, FRONT + 0.08), n)
    with assembly((LADDER - 1.36, 1.014, FRONT - 0.026), yaw=pi):
        life_ring()
    for x in [-8.44, 0.205, 5.842, 8.12]:
        for s in [-1, 1]:
            tube(
                "iron",
                (x + s * 0.473, -0.167, -5.721),
                (x + s * 0.306, -1.326, -5.767),
                0.021,
                n=8,
            )
        with assembly((x, -1.433, -5.791), tilt=0.093, roll=x * 0.12):
            ring(0, 0, 0, 0.449, 0.137, "rubber")


def upper():
    # Observation roof. The landing bridges the gap to the enclosed cabin.
    box("frame", (-1.67, DECK - 0.133, 2.462), (9.55, 0.266, 5.627), 0.037)
    box("ink", (-1.67, DECK - 0.019, 2.462), (9.596, 0.041, 5.661), 0.006)
    box("frame", (1.85, DECK - 0.108, -1.429), (2.11, 0.216, 2.405))
    for x in [1.0, 2.736]:
        tube("iron", (x, 0, -2.431), (x, DECK, -2.431), 0.092, n=10)
        tube("rust", (x, DECK - 0.932, -2.431), (x, DECK - 0.17, -1.14), 0.059, n=8)
    with assembly((8.45, 0, -1.693), yaw=pi):
        steps(5.546, DECK, 1.674, 20, "zinc")
    for s in [-1, 1]:
        x = -1.67 + s * 4.688
        rail((x, DECK, -0.252), (x, DECK, 5.203), 4)
    rail((-6.358, DECK, 5.203), (3.018, DECK, 5.203), 6)
    rail((-6.358, DECK, -0.252), (0.863, DECK, -0.252), 5)
    rail((0.863, DECK, -0.252), (0.863, DECK, -2.552), 2)
    rail((0.863, DECK, -2.552), (2.961, DECK, -2.552), 2)
    for x in [-6.05, -4, -1.83, 0.58, 2.67]:
        tube("frame", (x, 3.111, -0.117), (x, 3.271, -0.981), 0.053, n=9)
    # Short sun visor over the watch windows.
    box("marine", (-1.685, 3.235, -0.498), (9.614, 0.071, 1.09), 0.014, tilt=-0.104)
    box("bone", (-1.685, 3.153, -1.057), (9.618, 0.157, 0.066), 0.007)


def winch():
    # Cable drum, grooved fairlead and the chain fall carried by the davit.
    davit(0.511, 0, 0.113, 0.093)
    box("frame", (0, 0.089, 0), (2.457, 0.165, 1.674), 0.024)
    for s in [-1, 1]:
        z = 0.641 * s
        box("hazard", (-0.363, 0.592, z), (0.582, 0.871, 0.182), 0.062)
        tube(
            "rust", (-0.363, 0.947, z - 0.076), (-0.363, 0.947, z + 0.076), 0.303, n=24
        )
        tube(
            "frame",
            (-0.363, 0.947, z - 0.152),
            (-0.363, 0.947, z + 0.152),
            0.17,
            n=16,
            bevel=0.019,
        )
        tube(
            "hazard",
            (-0.363, 0.947, z * 0.744),
            (-0.363, 0.947, z * 0.824),
            0.655,
            n=28,
            bevel=0.012,
        )
    tube("rubber", (-0.363, 0.947, -0.464), (-0.363, 0.947, 0.464), 0.421, n=24)
    ring(-0.363, 0.947, -0.441, 0.445, 0.032, "iron", 14, 0.064)
    bolts(-0.363, 0.947, 0.721, 0.231, 8, 0.031, 0.027)
    wheel_valve(-0.363, 0.947, 0.944, 0.271)
    pulley(2.952, 3.492, -0.103, 0.188)
    tube("ink", (-0.688, 1.228, -0.194), (2.891, 3.624, -0.194), 0.031, n=7)
    cable((1.336, 3.444, 0.007), (2.914, 2.071, -0.157), 0.137, 0.018, "rust")


def dynamos():
    # Hand-start auxiliary set with an exhaust manifold and day tank.
    box("frame", (0, 0.174, 0), (1.752, 0.274, 3.318))
    box("marine", (0, 0.812, 0), (1.413, 1.193, 3.09), 0.103)
    box("bone", (0, 1.45, 0), (1.481, 0.116, 3.18), 0.037)
    for s in [-1, 1]:
        x = 0.724 * s
        box("ink", (x, 0.838, 0.586), (0.037, 0.757, 1.013))
        for j in range(11):
            box(
                "teal",
                (x * 1.026, 0.513 + j * 0.064, 0.59),
                (0.095, 0.033, 0.948),
                0.003,
                roll=-0.246 * s,
            )
        for z in [-1.365, -0.281, 1.396]:
            box("frame", (x, 0.819, z), (0.082, 1.141, 0.053))
    pipe(
        [
            (0.364, 1.382, 0.986),
            (0.364, 1.974, 0.986),
            (0.277, 2.139, 1.281),
            (0.277, 3.842, 1.281),
        ],
        0.103,
        "rebar",
    )
    tube("iron", (0.277, 2.391, 1.281), (0.277, 3.403, 1.281), 0.174, n=20)
    box("zinc", (0.289, 3.879, 1.282), (0.364, 0.026, 0.43), 0.002, tilt=0.161)
    with assembly((0, 0.981, -1.575), yaw=pi):
        box("frame", (0, 0, 0), (1.067, 0.491, 0.067))
        for j in range(3):
            pressure_gauge(-0.34 + 0.34 * j, 0, 0.047, 0.125, -0.51 + j * 0.797)
    for j in range(2):
        cable(
            (0.37, 1.025, 1.32),
            (2.197, 2.617, 1.3 + j * 0.187),
            0.537,
            0.03 + j * 0.003,
        )


def deck():
    foundation()
    upper()
    with assembly((7.131, 0, 3.714), yaw=-0.43):
        winch()
    with assembly((-8.012, 0.012, 2.37)):
        dynamos()
    # Caged sodium work lamps. Power is supplied from the circuit beside
    # the receiver, independently of the small battery at the doorway.
    for x in [-8.971, 9.501]:
        tube("frame", (x, 0, -5.336), (x, 3.171, -5.336), 0.067, n=12)
        for high in [0.212, 1.031, 2.894]:
            tube("zinc", (x, high, -5.336), (x, high + 0.084, -5.336), 0.091, n=10)
        tube("frame", (x, 3.169, -5.339), (x, 3.157, -4.838), 0.042, n=10)
        tube("ink", (x, 2.97, -4.84), (x, 3.169, -4.84), 0.328, 0.091, n=16)
        tube("code_lamp", (x, 2.651, -4.84), (x, 2.971, -4.84), 0.139, 0.177, n=18)
        for j in range(6):
            phi = tau * j / 6
            tube(
                "iron",
                (x + 0.187 * cos(phi), 2.958, -4.84 + 0.187 * sin(phi)),
                (x + 0.108 * cos(phi), 2.612, -4.84 + 0.108 * sin(phi)),
                0.012,
                n=6,
            )
        tube("iron", (x, 2.607, -4.84), (x, 2.644, -4.84), 0.124, n=10)
    for x in [-7.63, 6.26]:
        for j in range(3):
            u = x + (j - 1) * 0.341
            tube("ink", (u, 0.414, -3.539), (u, 0.414, -1.617), 0.153, n=16)
            tube("rust", (u, 0.414, -3.539), (u, 0.414, -3.476), 0.173, n=16)
        for z in [-3.273, -1.81]:
            box("rust", (x, 0.156, z), (0.997, 0.306, 0.163))


def watch_room():
    # A riveted steel pilot house with a heavy swing door and an exposed
    # interior frame. Front glazing wraps around the chart desk to starboard.
    with assembly((-1.7, 0, 0), yaw=pi):
        facade(
            9,
            3.219,
            "bone",
            [(-1.123, 5.932, 0.938, 2.648), (2.98, 1.647, 0.0, 2.423)],
            0.163,
        )
        transom(-1.123, 1.793, 0, 5.932, 1.71, 5, "marine", "pane")
        for s in [-1, 1]:
            box("oxide", (2.98 + s * 0.827, 1.232, 0.027), (0.117, 2.475, 0.211), 0.013)
        box("oxide", (2.98, 2.462, 0.027), (1.753, 0.114, 0.207))
        # Centre hinge just behind a storm coaming. A porthole and ten dogs
        # run around a pressure door folded back against the outside wall.
        with assembly((3.771, 0.031, 0.146), yaw=2.364):
            box("marine", (-0.781, 1.149, 0), (1.589, 2.279, 0.126), 0.071)
            for s in [-1, 1]:
                box("teal", (-0.781 + s * 0.664, 1.149, 0.093), (0.078, 2.119, 0.066))
                box("teal", (-0.781, 1.149 + s * 1.011, 0.091), (1.405, 0.096, 0.073))
                tube(
                    "zinc",
                    (-0.781, 1.674, s * 0.056),
                    (-0.781, 1.674, s * 0.113),
                    0.302,
                    n=28,
                )
                tube(
                    "glass",
                    (-0.781, 1.674, s * 0.115),
                    (-0.781, 1.674, s * 0.122),
                    0.228,
                    n=32,
                )
                with assembly((-0.781, 0.836, s * 0.072), yaw=pi if s < 0 else 0):
                    wheel_valve(0, 0, 0.093, 0.233)
                for j in range(5):
                    box(
                        "iron",
                        (-0.781 + 0.677 * s, 0.334 + 0.409 * j, -0.091),
                        (0.219, 0.041, 0.047),
                        0.005,
                        roll=-s * 0.317,
                    )
        gooseneck(2.97, 2.806, 0.021)
        with assembly((0.926, 0.456, 0.019)):
            box("teal", (0, 0, 0), (0.983, 0.397, 0.037))
            emboss("bone", (0, 0, 0.026), "07 - N", 0.291, 0.82, 0.012)
    with assembly((-1.7, 0, 4.95)):
        facade(9, 3.219, "marine", [(2.01, 3.616, 1.383, 2.689)], 0.172)
        transom(2.01, 2.036, 0, 3.616, 1.306, 3, "frame", "pane")
        for i in range(9):
            x = i - 4
            box("iron", (x, 0.657, 0.018), (0.088, 1.292, 0.079), 0.004)
            box("oxide", (x, 2.948, 0.018), (0.088, 0.484, 0.079), 0.004)
    for s in [-1, 1]:
        with assembly((-1.7 + 4.5 * s, 0.0, 2.475), yaw=s * pi * 0.5):
            facade(
                4.949,
                3.219,
                "bone",
                [(0, 3.64, 0.946 if s > 0 else 1.719, 2.648)],
                0.159,
            )
            h = 1.702 if s > 0 else 0.929
            transom(0, 2.648 - 0.5 * h, 0.0, 3.64, h, 3, "frame", "pane")
            box("oxide", (0, 0.527, 0.015), (4.97, 0.501, 0.051), 0.003)
        x = -1.7 + 4.496 * s
        for z in [0.032, 4.935]:
            box("rust", (x, 1.596, z), (0.243, 3.23, 0.265), 0.019)
            for j in range(13):
                tube(
                    "zinc",
                    (x - 0.134, 0.187 + 0.236 * j, z),
                    (x + 0.134, 0.187 + 0.236 * j, z),
                    0.029,
                    n=8,
                )
    for j in range(28):
        box("boards", (-1.7, 0.011, 0.241 + 0.1661 * j), (8.664, 0.029, 0.166), 0.003)
    for x in [-5.872, -3.978, -2.191, -0.413, 1.387, 2.491]:
        box("frame", (x, 3.109, 2.481), (0.111, 0.228, 4.819))
        box("zinc", (x, 3.011, 2.481), (0.228, 0.046, 4.812))
    for x in [-4.562, -1.287, 1.942]:
        for z in [1.177, 3.74]:
            tube("ink", (x, 2.93, z), (x, 3.241, z), 0.022, n=8)
        box("teal", (x, 2.918, 2.462), (0.382, 0.126, 2.742), 0.041)
        for d in [-1, 1]:
            tube(
                "light",
                (x + d * 0.081, 2.841, 1.239),
                (x + d * 0.081, 2.841, 3.637),
                0.039,
                n=10,
            )
        for j in range(9):
            box("zinc", (x, 2.791, 1.198 + 0.317 * j), (0.331, 0.022, 0.017), 0)
    # Starboard wall stows two canvas emergency rolls in steel saddles.
    for j in range(2):
        y = 0.476 + 0.421 * j
        tube("hessian", (-5.77, y, 2.686), (-5.77, y, 4.371), 0.2, n=24, bevel=0.033)
        for z in [2.961, 4.116]:
            tube("wine", (-5.77, y, z), (-5.77, y, z + 0.077), 0.205, n=22)
            box("iron", (-5.774, y - 0.21, z), (0.573, 0.061, 0.102))
            box("brass", (-5.559, y, z + 0.033), (0.034, 0.094, 0.102))
    with assembly((-5.931, 1.318, 0.744), yaw=pi / 2):
        frame(7, 0.437)
    with assembly((-4.633, 1.884, 4.77), yaw=pi):
        box("timber", (0, 0, -0.028), (2.167, 1.363, 0.055), 0.012)
        for j, cell in enumerate([5, 6, 12, 13]):
            notice(
                cell,
                -0.746 + j * 0.483,
                0.245 - 0.259 * (j % 2),
                0.013,
                0.412,
                0.137 * sin(26 * j),
            )


def chart_table():
    box("timber", (0, 0.782, 0), (2.784, 0.137, 1.131), 0.021)
    box("boards", (0, 0.856, 0), (2.792, 0.029, 1.14), 0.007)
    for s in [-1, 1]:
        x = s * 1.026
        box("teal", (x, 0.39, -0.029), (0.677, 0.758, 0.977))
        for j in range(3):
            y = 0.174 + j * 0.213
            box("marine", (x, y, 0.464), (0.61, 0.2, 0.051), 0.008)
            box("brass", (x, y, 0.513), (0.253, 0.036, 0.073), 0.005)
    # An old coastal chart with dividers, a pencil, a transparent ruler
    # and one corner held down by the operator's enamel mug.
    with assembly((0.16, 0.878, 0.041), yaw=-0.149, tilt=-pi / 2):
        with assembly((0, 0, 0), roll=pi / 2):
            page(13, 0.763, 1.081, 0.001)
        box("zinc", (-0.109, 0.084, 0.017), (0.058, 0.717, 0.018), 0.002, roll=0.744)
        for s in [-1, 1]:
            tube(
                "brass",
                (0.07, -0.296, 0.016),
                (0.069 + s * 0.113, 0.092, 0.023),
                0.009,
                n=8,
            )
        tube("hazard", (0.421, 0.281, 0.024), (0.379, -0.163, 0.019), 0.011, n=6)
    books(0.932, 0.876, -0.053, ["book", "marine", "wine"])
    anglepoise(0.77, 0.876, -0.37)
    porcelain(-0.388, 0.873, -0.18)
    for j in range(5):
        x = -1.207 + j * 0.085
        tube("paper", (x, 0.929, -0.329), (x, 0.929, 0.354 + 0.008 * j), 0.04, n=12)
        tube("wine", (x, 0.929, -0.069), (x, 0.929, -0.018), 0.044, n=10)
    with assembly((0.168, 0.015, 1.247), yaw=0.451):
        for s in [-1, 1]:
            pipe(
                [
                    (0.24 * s, 0.029, -0.223),
                    (0.24 * s, 0.508, -0.2),
                    (0.24 * s, 0.5, 0.221),
                    (0.24 * s, 0.027, 0.252),
                ],
                0.023,
                "iron",
            )
            tube("iron", (0.24 * s, 0.383, 0.21), (0.24 * s, 0.921, 0.296), 0.021, n=8)
        box("wine", (0, 0.501, 0), (0.601, 0.13, 0.612), 0.061)
        box("wine", (0, 0.856, 0.306), (0.591, 0.346, 0.117), 0.053, tilt=0.134)


def radar():
    # Deep-plan tube set. Its dished phosphor and calibrated dial are
    # separate from the cast housing, with the focus and gain knobs below.
    box("teal", (0, 0.472, 0), (1.474, 0.933, 0.781), 0.036)
    box("frame", (0, 0.157, 0), (1.511, 0.147, 0.819), 0.018)
    box("ink", (0, 0.876, 0.006), (1.889, 0.13, 1.117), 0.032)
    box("marine", (0, 1.441, -0.03), (1.626, 1.057, 0.828), 0.092)
    box("ink", (0, 1.433, 0.393), (1.532, 0.963, 0.092), 0.042)
    for r, z, mat in [
        (0.46, 0.438, "teal"),
        (0.424, 0.459, "zinc"),
        (0.402, 0.478, "ink"),
    ]:
        tube(mat, (0, 1.435, z), (0, 1.435, z + 0.039), r, n=64, bevel=0.009)
    bolts(0, 1.435, 0.476, 0.442, 20, 0.009, 0.012)
    lamp_glass("echo", (0, 1.435, 0.522), 0.389, 0.022, segments=30)
    for s in [-1, 1]:
        for j in range(8):
            box(
                "ink",
                (0.82 * s, 1.064 + j * 0.078, -0.081),
                (0.022, 0.032, 0.417),
                0.002,
            )
        for j in range(3):
            x = 0.594 * s
            y = 1.151 + j * 0.272
            if s < 0:
                pressure_gauge(x, y, 0.442, 0.098, 0.691 * sin(j + 1))
            else:
                tube("brass", (x, y, 0.43), (x, y, 0.479), 0.103, n=22)
                tube("ink", (x, y, 0.478), (x, y, 0.54), 0.068, n=18, bevel=0.007)
                box("bone", (x, y + 0.033, 0.546), (0.013, 0.047, 0.011), 0)
                for k in range(13):
                    a = k * 0.377 - 0.683
                    box(
                        "bone",
                        (x - 0.121 * cos(a), y + 0.121 * sin(a), 0.448),
                        (0.022, 0.004, 0.007),
                        0,
                        roll=-a,
                    )
        for j in range(6):
            box(
                "iron",
                (0.436 * s, 0.35 + j * 0.059, 0.399),
                (0.443, 0.021, 0.027),
                0.002,
            )
        box("brass", (0.578 * s, 1.869, 0.447), (0.292, 0.076, 0.012), 0.002)
        emboss(
            "ink",
            (0.578 * s, 1.869, 0.456),
            "TX" if s < 0 else "GAIN",
            0.032,
            0.176,
            0.003,
        )
    for j in range(12):
        x = -0.756 + j * 0.137
        tube("zinc", (x, 0.851, 0.557), (x, 0.851, 0.627), 0.039, n=11)
        tube(
            "oxide" if j in [3, 4, 7] else "ink",
            (x, 0.851, 0.623),
            (x, 0.851, 0.652),
            0.033,
            n=14,
        )
    for j in range(3):
        x = 0.988 + j * 0.137
        pipe(
            [
                (x * 0.397, 0.281, -0.319),
                (x, 0.237, -0.284),
                (x, 0.416, -0.294),
                (x, 2.611, -0.294),
                (x, 2.971, -0.542),
            ],
            0.031,
            "rebar",
        )
    box("hazard", (-0.927, 1.342, 0.344), (0.224, 0.583, 0.207))
    box("frame", (-0.927, 1.353, 0.462), (0.138, 0.41, 0.052))


def relay():
    # Pivot behind the cover escutcheon.
    tube("iron", (-0.083, 0, 0), (0.083, 0, 0), 0.067, n=16)
    tube("zinc", (0, 0, 0.049), (0, 0, 0.28), 0.031, n=12)
    tube("stripe", (-0.109, 0, 0.281), (0.109, 0, 0.281), 0.058, n=18, bevel=0.011)


def cabin():
    watch_room()
    with assembly((0.761, 0.027, 4.102), yaw=pi):
        chart_table()
    with assembly((-2.258, 0.026, 4.209), yaw=pi):
        radar()


def tower():
    # Four battered lattice faces surround a wound cable conduit.
    tube("frame", (0, 0.0, 0), (0, 0.199, 0), 1.492, n=24)
    tube("marine", (0, 0.193, 0), (0, 0.619, 0), 1.337, 1.253, n=24)
    tube("iron", (0, 0.591, 0), (0, 5.981, 0), 0.196, n=12)
    for j in range(4):
        with assembly((0, 0, 0), yaw=j * pi / 2):
            tube("oxide", (0.866, 0.364, 0.866), (0.429, 5.752, 0.429), 0.099, n=8)
            box("rust", (0.859, 0.635, 0.859), (0.33, 0.295, 0.317))
            for k in range(5):
                a = 0.849 - 0.084 * k
                b = a - 0.084
                y = 0.618 + k * 1.015
                tube("zinc", (-a, y, a), (a, y, a), 0.055, n=8)
                for d in [-1, 1]:
                    tube(
                        "bone",
                        (d * a, y, a - 0.048 * d),
                        (-d * b, y + 1.014, b - 0.048 * d),
                        0.052,
                        n=8,
                    )
            tube("ink", (0.533, 0.689, 0.623), (0.266, 5.761, 0.337), 0.028, n=7)
    for mat, h, t, r in [
        ("iron", 5.592, 0.151, 0.961),
        ("rust", 5.728, 0.41, 0.713),
        ("bone", 6.13, 0.158, 0.688),
        ("zinc", 6.272, 0.092, 0.596),
    ]:
        tube(mat, (0, h, 0), (0, h + t, 0), r, n=28, bevel=0.016)
    for j in range(15):
        angle = j * tau / 15
        box(
            "ink",
            (0.619 * cos(angle), 5.926, 0.619 * sin(angle)),
            (0.161, 0.392, 0.417),
            0.019,
            yaw=-angle,
        )


def reflector():
    # A true paraboloid assembled from pressed aluminium petals. Raised ribs,
    # lightning mesh, weather-worn seams and the feed horn reveal its depth.
    tube("marine", (0, 0, 0), (0, 0.347, 0), 0.619, n=32)
    for s in [-1, 1]:
        with assembly((s * 0.581, 0, 0)):
            box("frame", (0, 0.679, 0), (0.186, 1.146, 0.647), 0.091, tilt=0.161)
            tube("zinc", (-0.113, 1.208, 0.081), (0.098, 1.208, 0.081), 0.283, n=24)
            tube("iron", (-0.136, 1.208, 0.081), (0.147, 1.208, 0.081), 0.167, n=10)
    with assembly((0, 1.214, 0.535), tilt=-0.26):
        tube("oxide", (0, 0, -1.176), (0, 0, -0.083), 0.488, 0.682, n=20)
        tube("frame", (0, 0, -0.143), (0, 0, 0.108), 0.896, 0.471, n=28)
        for j in range(18):
            a = j * tau / 18

            def pos(t, angle=a):
                r = 0.471 + t * 3.136
                return r * cos(angle), r * sin(angle), r * r * 0.1157

            # The upper lip has two torn petals. Leave the ribs and the
            # ragged inner panel in place to expose the old feed structure.
            def panel(u, v):
                length = 1.0
                if j in (3, 4):
                    length = 0.696 + 0.049 * sin(14 * u + 2 * j) + u * 0.115
                return pos(v * length, a + (0.005 + 0.99 * u) * tau / 18)

            fabric(
                ["bone", "zinc", "bone", "milk", "bone", "bone"][j % 6],
                5,
                9,
                panel,
                0.021,
            )
            for k in range(6):
                tube("frame", pos(k / 6), pos((k + 1) / 6), 0.039, n=6)
            tube("oxide", pos(1), pos(1, a + tau / 18), 0.053, n=8)
            tube(
                "iron", (0.369 * cos(a), 0.369 * sin(a), -0.804), pos(0.726), 0.046, n=7
            )
            if j % 3 == 0:
                tube("zinc", pos(0.915), (0, 0, 2.417), 0.027, n=7)
        for r in [0.986, 2.121, 2.966]:
            ring(0, 0, r * r * 0.1157 - 0.047, r, 0.044, "rust")
        for mat, z, t, r, r2 in [
            ("oxide", 2.076, 0.267, 0.181, 0.083),
            ("ink", 2.34, 0.463, 0.124, 0.124),
            ("bone", 2.799, 0.064, 0.134, 0.134),
        ]:
            tube(mat, (0, 0, z), (0, 0, z + t), r, r2, n=18)


def vane():
    # The three hemispherical cups are open to tangential wind. Their hub
    # origin coincides with the end of the instrument mast.
    tube("zinc", (0, -0.087, 0), (0, 0.124, 0), 0.072, n=16, bevel=0.014)
    for j in range(3):
        with assembly((0, 0, 0), yaw=j * tau / 3):
            tube("frame", (0, 0, 0), (0.611, 0, 0), 0.021, n=8)

            def bowl(u, v):
                phi = u * tau
                theta = 0.024 + v * 1.553
                radius = 0.178 * sin(theta)
                return 0.622 + radius * cos(phi), radius * sin(phi), 0.178 * cos(theta)

            fabric("hazard", 18, 6, bowl, 0.009)
            ring(0.622, 0, 0, 0.178, 0.012, "ink")


def tripod():
    tube("iron", (0, 0, 0), (0, 0.634, 0), 0.276, 0.142, n=14)
    tube("oxide", (0, 0.549, 0), (0, 5.628, 0), 0.118, 0.069, n=12)
    tube("zinc", (0, 5.613, 0), (0, 6.591, 0), 0.046, n=14)
    for i in range(3):
        u = cos(tau * i / 3)
        v = sin(tau * i / 3)
        tube("iron", (u * 0.732, 0, v * 0.732), (0, 1.881, 0), 0.046, n=9)
    tube("iron", (-1.22, 4.026, 0), (1.22, 4.026, 0), 0.054, n=9)
    for x in [-0.962, 0.962]:
        tube("bone", (x, 4.026, 0), (x, 5.251, 0), 0.036, n=8)
        tube("rust", (x, 4.026, 0.018), (0, 3.521, 0), 0.027, n=8)
        cable((x, 4.261, 0), (0, 3.09, 0), 0.306, 0.014)
        tube("frame", (x, 5.213, 0), (x, 5.294, 0), 0.153, n=12)
        tube("redlight", (x, 5.292, 0), (x, 5.515, 0), 0.112, n=14)


def buoy():
    # A channel spar with a weighted keel. Flashing glass is its own
    # material, shared by the three repeating sectors of the channel.
    for m, h, t, a, b in [
        ("iron", -1.23, 0.321, 0.289, 0.289),
        ("frame", -0.923, 0.548, 0.139, 0.171),
        ("ink", -0.429, 0.371, 0.342, 0.854),
        ("rust", -0.077, 0.458, 0.87, 0.83),
        ("oxide", 0.379, 0.156, 0.84, 0.724),
        ("bone", 0.517, 0.054, 0.727, 0.712),
        ("iron", 0.562, 0.109, 0.379, 0.361),
        ("oxide", 0.656, 0.567, 0.121, 0.091),
        ("frame", 1.272, 0.066, 0.242, 0.242),
        ("code_lamp", 1.338, 0.289, 0.161, 0.151),
        ("zinc", 1.626, 0.085, 0.207, 0.192),
        ("oxide", 1.704, 0.094, 0.166, 0.047),
    ]:
        tube(m, (0, h, 0), (0, h + t, 0), a, b, n=24, bevel=0.009)
    for i in range(4):
        a = i * pi / 2
        tube(
            "bone",
            (0.456 * cos(a), 0.512, 0.456 * sin(a)),
            (0.147 * cos(a), 1.303, 0.147 * sin(a)),
            0.037,
            n=8,
        )
        tube(
            "frame",
            (0.163 * cos(a), 1.303, 0.163 * sin(a)),
            (0.163 * cos(a), 1.666, 0.163 * sin(a)),
            0.012,
            n=7,
        )
        tube(
            "ink",
            (0.684 * cos(a), 0.53, 0.684 * sin(a)),
            (0.684 * cos(a), 0.617, 0.684 * sin(a)),
            0.036,
            n=6,
        )
    with assembly((0, 0.219, 0), tilt=pi / 2):
        ring(0, 0, 0, 0.859, 0.061, "rubber")
    with assembly((0, 0, 0), tilt=pi / 2):
        ring(0, -0.012, -0.574, 0.578, 0.017, "zinc")


if __name__ == "__main__":
    deck()
    with assembly((-1.632, DECK, 2.512)):
        tower()
    with assembly((-5.432, DECK, 4.326)):
        tripod()
    save("listening_post")
    cabin()
    save("sea_room")
    relay()
    save("sounder_switch")
    reflector()
    save("receiver")
    vane()
    save("anemometer")
    buoy()
    save("marker_buoy")
