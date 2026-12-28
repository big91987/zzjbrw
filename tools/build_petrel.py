"""Petrel. A grounded rescue sub refitted for shallow-water surveys.

Metres in the ship frame. X is forward, +Z is the boarding side. The
grating at the top of the yellow ladder is Y = 0. Sea level is -2.142.
The deck and tower share a datum, including the open aft storm hatch.
"""

from math import sin, cos, pi, tau, sqrt, atan2

from architecture import cable, pipe
from build_drain import descent
from fittings import bolts, ring, wheel_valve
from landing import life_ring
from mesh_parts import assembly, box, loft, palette, tube
from town_materials import save
from conning_tower import controls, lookout, objective, wheelhouse

palette(
    pressure="395465",
    coping="53696a",
    salvage="965038",
)
# station, beam radius, deck half width, height of joint with casing
SECTIONS = [
    (-21.03, 0.069, 0.014, -3.32),
    (-20.88, 0.342, 0.138, -3.06),
    (-20.03, 0.608, 0.258, -2.819),
    (-18.622, 0.9, 0.394, -2.583),
    (-17.26, 1.264, 0.648, -2.218),
    (-16.027, 1.682, 0.723, -1.321),
    (-14.77, 2.047, 1.131, -0.712),
    (-13.321, 2.454, 1.561, -0.451),
    (-11.34, 2.967, 2.127, -0.371),
    (-9.734, 3.283, 2.421, -0.355),
    (-7.262, 3.541, 2.633, -0.351),
    (-4.897, 3.644, 2.761, -0.35),
    (-2.241, 3.681, 2.797, -0.35),
    (1.134, 3.686, 2.792, -0.35),
    (4.154, 3.639, 2.747, -0.35),
    (7.43, 3.551, 2.654, -0.35),
    (9.761, 3.477, 2.496, -0.356),
    (12.039, 3.397, 2.344, -0.378),
    (14.179, 3.29, 2.168, -0.404),
    (15.933, 3.107, 1.966, -0.448),
    (17.494, 2.869, 1.656, -0.519),
    (18.841, 2.549, 1.255, -0.638),
    (19.923, 2.09, 0.868, -0.796),
    (20.63, 1.543, 0.631, -1.109),
    (21.177, 1.016, 0.427, -1.442),
    (21.492, 0.571, 0.205, -1.764),
    (21.682, 0.249, 0.127, -2.216),
    (21.742, 0.074, 0.041, -2.581),
]


def section(x):
    for a, b in zip(SECTIONS, SECTIONS[1:]):
        if a[0] <= x <= b[0]:
            t = (x - a[0]) / (b[0] - a[0])
            return tuple(u + t * (v - u) for u, v in zip(a[1:], b[1:]))
    raise ValueError(x)


def shell(x, side, t, lip=0):
    """From the shoulder underneath the casing to the bottom of the keel."""
    b, width, joint = section(x)
    depth = (6.558 + joint) * min(1.0, b * 0.75) if x > 15.0 else b * 1.723
    a = t * pi
    shoulder = sqrt(max(0.0, 1.0 - (width / b + 0.076) ** 2))
    rise = (1.0 - shoulder) / (1.0 + shoulder)
    z = b * sqrt(max(0.0, 1.0 - ((cos(a) - rise) / (1.0 + rise)) ** 2))
    y = joint - depth * (0.5 - 0.5 * cos(a))
    return x, y + lip * cos(a), side * (z + lip * sin(a))


def casing(x, t, side):
    _, w, y = section(x)
    level = min(-0.026, (x + 14.08) * 0.634 - 0.026)
    if x > 19.3:
        level -= (x - 19.3) ** 2 * 0.282
    return x, level + t * (y - level), side * (w + (0.121 + 0.026 * w) * t)


def pressure_hull():
    frames = []
    for x, *_ in SECTIONS:
        starboard = [shell(x, 1, i / 28) for i in range(29)]
        port = [(u, y, -z) for u, y, z in reversed(starboard[:-1])]
        frames.append(starboard + port)
    loft("pressure", frames, True)
    top = []
    for x in [-16.273, -15.674, -15.092, -14.56, -14.081] + [
        x for x, *_ in SECTIONS if -14 < x < 21.4
    ]:
        top.append(
            [
                casing(x, t, side)
                for t, side in [
                    (0.0, 1),
                    (0.31, 1),
                    (1.04, 1),
                    (1.04, -1),
                    (0.31, -1),
                    (0.0, -1),
                ]
            ]
        )
    loft("coping", top, bevel=0.014)
    box("iron", (-0.68, -6.416, 0), (20.84, 0.497, 0.739), 0.091)
    # Flush deck plates; the narrow dark reveals are cast into the metal,
    # not ridges for the character collider to catch on.
    deck = [
        -14.012,
        -13.324,
        -12.184,
        -11.34,
        -9.737,
        -8.461,
        -7.262,
        -5.956,
        -4.897,
        -3.563,
        -2.241,
        -0.568,
        1.134,
        2.648,
        4.154,
        5.733,
        7.43,
        8.54,
        9.761,
        10.836,
        12.039,
        13.138,
        14.179,
        15.115,
        15.933,
        16.77,
        17.494,
        18.841,
        19.293,
    ]
    for i, (a, b) in enumerate(zip(deck, deck[1:])):
        for s in (1, -1):
            plate = []
            for x in [a + 0.008, b - 0.008]:
                w = section(x)[1]
                plate.append(
                    [
                        (x, y, s * z)
                        for y, z in [
                            (-0.036, 0.007),
                            (-0.036, w - 0.032),
                            (0.0, w - 0.032),
                            (0.0, 0.007),
                        ]
                    ]
                )
            loft("iron" if i in (1, 3, 5, 17, 19, 22) else "coping", plate, bevel=0.003)
            tube("zinc", casing(a, 0, s), casing(b, 0, s), 0.049, n=10)
    # The casing is pierced by paired banks of scuppers. Use separate
    # rolled lips on either side of each dark recess.
    for side in [1, -1]:
        for i in range(65):
            x = -13.302 + i * 0.511
            if i % 7 == 0 or i in (13, 14, 15, 41):
                continue
            a, y, z = casing(x, 0.532, side)
            _, _, z0 = casing(x - 0.119, 0.532, side)
            _, _, z1 = casing(x + 0.119, 0.532, side)
            with assembly(
                (a, y, z + side * 0.013),
                yaw=atan2(z0 - z1, 0.238) + (pi if side < 0 else 0),
            ):
                box("ink", (0, 0, 0), (0.327, 0.134, 0.066), 0.024, tilt=-0.431)
                tube("zinc", (-0.169, 0.073, 0.007), (0.169, 0.073, 0.007), 0.014, n=8)
                tube("ink", (-0.156, 0, 0.028), (0.156, 0, 0.028), 0.039, n=10)
    # Circumferential welded seams follow the actual stations.
    for x, *_ in SECTIONS[4:-2]:
        for side in (-1, 1):
            seam = [shell(x, side, i / 28, 0.01) for i in range(29)]
            for start, stop in zip(seam, seam[1:]):
                tube("iron", start, stop, 0.019, n=6)
    for side in (1, -1):
        for t in (0.211, 0.449):
            pipe([shell(x, side, t, 0.004) for x, *_ in SECTIONS[3:-2]], 0.016, "ink")
    save("petrel_hull")


def diving_plane(span, chord, sweep, folded=False):
    for s in (1, -1):
        ribs = []
        with assembly((0, 0, 0), tilt=-s * (0.995 if folded else 0.042)):
            for r in [0, 0.18, 0.61, 0.9, 0.965, 0.997]:
                c = chord * (1 - 0.407 * r - 0.161 * r**3)
                foil = []
                for j in range(18):
                    a = tau * j / 18
                    u = cos(a)
                    v = sin(a) * (0.862 + 0.319 * u)
                    foil.append(
                        (
                            sweep * r + 0.5 * c * u,
                            v * c * (0.062 if r < 0.95 else 0.033),
                            r * span * s,
                        )
                    )
                ribs.append(foil)
            loft("coping", ribs, True)
            tube(
                "iron",
                (0.031, 0, 0),
                (sweep * 0.942, 0, span * 0.951 * s),
                0.145,
                0.082,
                n=12,
            )


def stern():
    # A cruciform tail and a stationary skew-bladed screw. Its bottom
    # blade has broken off against the gravel.
    with assembly((-18.866, -3.7, 0)):
        diving_plane(4.25, 2.278, -0.655)
        with assembly((0.513, 0, 0), tilt=pi / 2):
            diving_plane(3.36, 2.133, 0.375)
    tube("brass", (-20.168, -3.716, 0), (-22.49, -3.716, 0), 0.301, 0.194, n=28)
    tube("bronze", (-21.308, -3.716, 0), (-22.511, -3.716, 0), 0.411, 0.163, n=28)
    for j in range(7):
        with assembly((-21.71, -3.716, 0), tilt=tau * j / 7 + 0.158):
            blade = []
            for p in [0, 0.196, 0.34, 0.65, 0.872, 0.942, 1.0]:
                r = p if j != 3 else p * 0.36
                chord = 0.531 * (0.421 + sin(r * 2.474)) * (1.0 - 0.626 * p**8)
                blade.append(
                    [
                        (x, y + 0.3 + r * 1.461, z + 0.543 * r * r)
                        for x, z, y in [
                            (-chord * 0.338, -chord * 0.412, 0),
                            (-chord * 0.251, -chord * 0.487, 0.011),
                            (chord * 0.329, chord * 0.491, 0),
                            (chord * 0.197, chord * 0.457, -0.027),
                        ]
                    ]
                )
            loft("bronze", blade, True)
    for s in (1, -1):
        tube(
            "iron",
            (-14.67, -1.761, s * 1.468),
            (-16.444, -1.884, s * 1.138),
            0.131,
            0.182,
        )
        box(
            "pressure",
            (-15.57, -1.94, s * 1.263),
            (2.634, 0.107, 0.433),
            0.033,
            yaw=-s * 0.182,
        )
    with assembly((15.149, -2.073, 0)):
        diving_plane(5.667, 2.172, -0.424)
    # The nose fairing is stitched back together after a collision.
    for s in (1, -1):
        for i in range(15):
            x = 16.2 + i * 0.281
            a = shell(x, s, 0.254)
            b = shell(x + 0.163, s, 0.254)
            tube("salvage", a, b, 0.068, 0.033, n=9)
    save("petrel_fins")


def deck_hatch(x, z, r):
    with assembly((x, 0, z), tilt=-pi / 2):
        tube("ink", (0, 0, -0.09), (0, 0, 0.043), r + 0.054, n=36)
        tube("iron", (0, 0, 0.038), (0, 0, 0.102), r, n=36, bevel=0.011)
        ring(0, 0, 0.108, r * 0.96, 0.016, "zinc")
        bolts(0, 0, 0.093, r * 0.86, 12)
        box("zinc", (0, -r, 0.106), (r * 0.761, 0.095, 0.058))
        wheel_valve(0, 0, 0.191, r * 0.557)


def capstan():
    for y, r, h, mat in [
        (0.0, 0.416, 0.18, "frame"),
        (0.174, 0.34, 0.061, "iron"),
        (0.218, 0.216, 0.271, "zinc"),
        (0.475, 0.368, 0.086, "iron"),
        (0.553, 0.296, 0.058, "rust"),
        (0.604, 0.176, 0.116, "ink"),
    ]:
        tube(mat, (0, y, 0), (0, y + h, 0), r, n=24, bevel=0.009)
    with assembly((0, 0.241, 0), tilt=-pi / 2):
        ring(0, 0, 0, 0.238, 0.024, "hessian", turns=4, pitch=0.052)
    for j in range(8):
        t = j * pi / 4
        x, z = 0.371 * cos(t), 0.371 * sin(t)
        tube("zinc", (x, 0.178, z), (x, 0.208, z), 0.022, n=6)


def gangway():
    # The lower brackets reach the curved pressure hull. Keep the upper
    # .83 m and the gap between the uprights clear for the step over.
    with assembly((-6.862, 0, 4.221), yaw=pi):
        descent(13)
        box("coping", (0, -0.067, 0.917), (1.812, 0.134, 1.773), 0.023)
        for k in range(11):
            box("ink", (0, 0.003, 0.172 + k * 0.127), (1.526, 0.008, 0.029), 0.003)
        for s in (1, -1):
            x = s * 0.839
            box("hazard", (x, 0.012, 0.974), (0.089, 0.026, 1.483))
            for z in (0.192, 0.868, 1.598):
                tube("zinc", (x, -0.097, z), (x, 0.928, z), 0.024)
            for y in (0.46, 0.904):
                tube("iron", (x, y, 0.192), (x, y, 1.596), 0.025)
            for y in (-1.229, -2.453, -3.671):
                tube("iron", (s * 0.468, y, 0.262), (s * 0.468, y, 1.658), 0.049, n=10)
            tube("rust", (x, -0.123, 0.206), (x, -1.666, 1.273), 0.056)
        tube("iron", (-0.412, -0.096, 0.084), (0.416, -0.096, 0.084), 0.037)
        for i in range(8):
            a = -0.414 + i * 0.104
            tube("hazard", (a, -0.096, 0.084), (a + 0.053, -0.096, 0.084), 0.038)
    # Stanchions and paired lifelines, knocked down along the foredeck.
    for s in (-1, 1):
        for line in [
            [-13.73, -12.497, -11.046, -9.324, -7.856],
            [-5.87, -4.053, -2.29, -0.43, 1.47, 3.56, 5.14, 7.054, 8.877],
            [12.341, 14.018, 15.783, 17.606, 18.992],
        ]:
            last = None
            for x in line:
                w = section(x)[1] - 0.122
                down = s == 1 and x > 8.4
                bend = (
                    0.037 * sin(x * 3.129)
                    if not down
                    else 0.713 + 0.16 * sin(x * 2.582)
                )
                length = 0.964 if not down else 0.462
                p = (x, length, (w + bend) * s)
                box("iron", (x, 0.027, w * s), (0.196, 0.059, 0.18))
                tube("zinc", (x, 0.021, s * w), p, 0.021, 0.016, n=10)
                tube(
                    "iron",
                    (x, 0.0, s * w),
                    (x, 0.144, s * (w + bend * 0.144 / length)),
                    0.038,
                    n=10,
                )
                if last:
                    cable(last, p, 0.087 if not down else 0.139, 0.012, "iron")
                    a, b = last, p
                    cable(
                        (a[0], a[1] * 0.5, a[2]),
                        (b[0], b[1] * 0.5, b[2]),
                        0.112,
                        0.009,
                        "iron",
                    )
                last = p
    for s in (-1, 1):
        with assembly((16.3, 0.01, s * 0.748)):
            capstan()
    with assembly((-9.32, 0.683, 2.31), yaw=0.301):
        life_ring()
    for x in [-11.857, 7.167, 13.289]:
        deck_hatch(x, 0, 0.513)
    # Raised fairlead, cable drum and a torn end of its lower guard.
    for x in (-9.54, 10.45):
        box("frame", (x, 0.092, -0.761), (1.351, 0.174, 1.463))
        for s in (1, -1):
            box("iron", (x, 0.532, -0.761 + s * 0.578), (0.71, 0.857, 0.117), 0.054)
            tube(
                "coping",
                (x, 0.714, -0.761 + s * 0.611),
                (x, 0.714, -0.761 + s * 0.471),
                0.535,
                n=24,
                bevel=0.018,
            )
        tube("iron", (x, 0.714, -1.56), (x, 0.714, 0.043), 0.166, n=22)
        tube("rubber", (x, 0.714, -1.259), (x, 0.714, -0.262), 0.39, n=28)
        for i in range(21):
            z = -1.248 + i * 0.047
            tube(
                "frame",
                (x, 0.714, z),
                (x, 0.714, z + 0.036),
                0.411 + 0.012 * cos(i),
                n=24,
            )
        wheel_valve(x, 0.714, 0.119, 0.331)
    save("petrel_deck")


if __name__ == "__main__":
    pressure_hull()
    stern()
    gangway()
    wheelhouse()
    lookout()
    objective()
    controls()
