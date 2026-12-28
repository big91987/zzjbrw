"""Pressure door, ports, bridge and optical train of the grounded survey boat.

The stern entrance is at X=-4.626, facing -X. The eye at the aft side
of the scope and the turning head on the mast share X=.688 and Z=.04.
"""

from math import atan2, sin, cos, pi, tau, sqrt

from architecture import aerial, cable, facade, pipe
from coachwork import emboss, lamp_glass
from fittings import bolts, books, pressure_gauge, ring, wheel_valve
from letterpress import notice, page
from mesh_parts import assembly, box, loft, tube
from town_materials import save


def portlight(radius=0.261):
    # Leave the entire disk clear. Four quadrants close the square
    # opening behind the ring, so the opposite shore is really visible.
    for k in range(4):
        with assembly((0, 0, 0), roll=pi * 0.5 * k):
            rings = []
            for j in range(11):
                a = -pi * 0.25 + j * pi / 20
                x, y = radius * sin(a), radius * cos(a)
                u = 0.461 * sin(a) / cos(a)
                rings.append(
                    [(x, y, -0.171), (x, y, 0), (u, 0.461, 0), (u, 0.461, -0.171)]
                )
            loft("coping", rings, True)
    for depth in (0.0, -0.171):
        ring(0, 0, depth, radius + 0.026, 0.038, "brass")
        ring(0, 0, depth, radius + 0.105, 0.023, "iron")
        bolts(0, 0, depth, radius + 0.063, 12, 0.016, 0.033 if depth == 0 else -0.033)
    tube("pane", (0, 0, -0.101), (0, 0, -0.08), radius + 0.008, n=40)
    for s in (-1, 1):
        box("iron", (0.348 * s, 0, -0.213), (0.118, 0.071, 0.059), 0.018)
        tube(
            "brass", (0.334 * s, -0.076, -0.251), (0.334 * s, 0.076, -0.251), 0.021, n=8
        )


def storm_hatch():
    with assembly((-4.626, 0, 0), yaw=-pi / 2):
        facade(3.216, 2.822, "coping", [(0, 1.434, 0.06, 2.318)], 0.199)
        for z in (0.023, -0.193):
            for s in (-1, 1):
                box("zinc", (s * 0.743, 1.187, z), (0.111, 2.024, 0.083), 0.021)
                pipe(
                    [
                        (s * 0.743, 2.145, z),
                        (s * 0.704, 2.283, z),
                        (s * 0.556, 2.353, z),
                        (0, 2.353, z),
                    ],
                    0.057,
                    "zinc",
                )
                pipe(
                    [
                        (s * 0.743, 0.224, z),
                        (s * 0.664, 0.111, z),
                        (s * 0.491, 0.088, z),
                        (0, 0.088, z),
                    ],
                    0.041,
                    "zinc",
                )
                for y in (0.432, 0.996, 1.371, 1.929):
                    tube(
                        "brass",
                        (s * 0.758, y, z - 0.065),
                        (s * 0.758, y, z + 0.065),
                        0.019,
                        n=7,
                    )
        for y in [0.501, 1.19, 1.91]:
            tube(
                "iron", (-0.86, y - 0.154, 0.13), (-0.86, y + 0.154, 0.13), 0.066, n=12
            )
            box("iron", (-0.866, y, 0.084), (0.23, 0.202, 0.123))
            box("zinc", (0.825, y, 0.046), (0.133, 0.183, 0.139))
        # Toggled open against the port bulwark. Both faces have handles.
        with assembly((-0.853, 0.0, 0.124), yaw=-1.871):
            box("coping", (0.781, 1.203, 0), (1.451, 2.221, 0.134), 0.072)
            for x in [0.214, 1.318]:
                box("iron", (x, 1.191, 0.086), (0.073, 2.036, 0.064), 0.017)
            for y in [0.498, 1.19, 1.917]:
                box("zinc", (0.706, y, 0.084), (1.421, 0.132, 0.083), 0.019)
                box("iron", (0.739, y, -0.078), (1.416, 0.084, 0.043))
            for z in [-0.129, 0.16]:
                wheel_valve(0.808, 1.208, z, 0.278)
            tube("brass", (0.781, 1.702, 0.06), (0.781, 1.702, 0.146), 0.173, n=26)
            tube("glass", (0.781, 1.702, 0.145), (0.781, 1.702, 0.164), 0.133, n=26)
            for y in [0.51, 0.904, 1.51, 1.921]:
                box("iron", (1.382, y, 0.152), (0.276, 0.067, 0.121))
                tube("zinc", (1.302, y, 0.182), (1.302, y, 0.237), 0.033, n=6)


def wheelhouse():
    # Round observation ports, ribs, rub rails and inspection strakes.
    for side in [1, -1]:
        with assembly((-1.326, 0, 1.638 * side), yaw=0 if side == 1 else pi):
            openings = [(i, 0.92, 1.168, 2.088) for i in [-2.078, 0, 2.078]]
            facade(6.588, 2.803, "coping", openings, 0.166)
            for x, *_ in openings:
                with assembly((x, 1.628, 0)):
                    portlight()
            for x in [-3.068, -1.034, 1.034, 3.068]:
                box("iron", (x, 1.429, -0.213), (0.097, 2.762, 0.114), 0.016)
                box("ink", (x, 1.424, 0.011), (0.041, 2.724, 0.026), 0.003)
                for k in range(14):
                    y = 0.153 + 0.194 * k
                    tube("zinc", (x, y, 0.021), (x, y, 0.047), 0.019, n=6)
                tube("iron", (x, 0.298, -0.238), (x, 0.675, -0.481), 0.042)
            for level in [0.124, 2.706]:
                box("pressure", (0, level, 0.039), (6.652, 0.181, 0.106), 0.013)
                box("zinc", (0, level + 0.087, 0.092), (6.639, 0.015, 0.021), 0.005)
            for x in [-2.566, -0.517, 1.529]:
                pipe(
                    [
                        (x, 1.086, 0.011),
                        (x, 1.023, 0.124),
                        (x + 1.104, 1.023, 0.124),
                        (x + 1.116, 1.06, 0.004),
                    ],
                    0.021,
                    "iron",
                )
            for j in range(9):
                x = 2.614 - 0.183 * j
                box("ink", (x, 0.596, 0.003), (0.099, 0.373, 0.036), 0.019)
                box(
                    "zinc",
                    (x + 0.043, 0.598, 0.037),
                    (0.041, 0.374, 0.081),
                    0.013,
                    yaw=-0.545,
                )
            for x in (-2.273, 0.211):
                box("iron", (x, 0.598, 0.026), (0.961, 0.438, 0.058), 0.026)
                box("marine", (x, 0.598, 0.063), (0.887, 0.359, 0.021))
                bolts(x, 0.6, 0.072, 0.123, 6, 0.016, 0.035)
    box("iron", (-1.345, 2.78, 0), (6.828, 0.196, 3.443), 0.061)
    box("coping", (-1.266, 0.007, 0), (6.341, 0.071, 3.11), 0.011)
    for k in range(13):
        x = -4.013 + 0.454 * k
        for s in (1, -1):
            box("rubber", (x, 0.047, s * 0.531), (0.437, 0.012, 1.018), 0.004)
            for row in range(4):
                box(
                    "iron",
                    (x - 0.166 + row * 0.111, 0.054, s * 0.531),
                    (0.023, 0.008, 0.982),
                    0.002,
                )
    # The sonar locker forms the rounded, armoured nose of the tower.
    for y0, y1, r, mat in [
        (0, 0.267, 1.702, "pressure"),
        (0.253, 2.63, 1.641, "coping"),
        (2.627, 2.866, 1.687, "pressure"),
    ]:
        loft(
            mat,
            [
                [
                    (1.864 + 3.064 * cos(t), y, r * sin(t))
                    for t in [-pi * 0.5 + pi * j / 24 for j in range(25)]
                ]
                for y in [y0, y1]
            ],
            True,
        )
    for j in range(8):
        x = 2.113 + j * 0.313
        y = 1.211 - 0.019 * (j % 2)
        w = 1.641 * sqrt(1 - ((x - 1.864) / 3.064) ** 2)
        for side in (1, -1):
            box(
                "iron",
                (x, y, w * side),
                (0.164, 1.713, 0.087),
                0.033,
                yaw=side * ((x - 1.864) * 0.251),
            )
    storm_hatch()
    save("petrel_tower")


def lookout():
    # The tower steps down into a cutaway after platform. The lacquer
    # band is interrupted at the missing windbreak, not painted over glass.
    for base, top, width, stop, mat in [
        (2.853, 3.156, 1.687, -3.921, "salvage"),
        (3.147, 3.261, 1.641, -3.921, "bone"),
        (3.242, 4.361, 1.612, -3.921, "pressure"),
        (4.352, 4.49, 1.626, -3.921, "zinc"),
        (4.472, 5.254, 1.405, -2.693, "coping"),
        (5.23, 5.372, 1.433, -2.752, "pressure"),
    ]:
        rings = []
        for y, k in [(base, 1.0), (top, 0.98)]:
            points = [(stop, y, -width * k)]
            for j in range(25):
                a = pi * j / 24
                points.append(
                    (
                        1.314 + (2.786 + 0.116 * (y - 3.0)) * sin(a),
                        y,
                        -width * k * cos(a),
                    )
                )
            points.append((stop, y, width * k))
            rings.append(points)
        loft(mat, rings, True, bevel=0.024)
    # A forward watch could see over the deck under the armour lip.
    for i in range(9):
        a = -1.17 + 0.291 * i
        z = 1.413 * sin(a)
        x = 1.314 + 3.018 * cos(a)
        yaw = pi * 0.5 - atan2(3.018 * sin(a), 1.413 * cos(a))
        with assembly((x, 4.825, z), yaw=yaw):
            w = 0.406 + 0.319 * abs(sin(a))
            box("ink", (0, 0, 0), (w, 0.489, 0.113), 0.019)
            box("glass", (0, 0.0, 0.074), (w - 0.076, 0.396, 0.054), 0.011)
            box("iron", (0, 0.287, 0.112), (w + 0.063, 0.051, 0.372), 0.012)
            for x1 in [-0.463 * w, 0.463 * w]:
                box("zinc", (x1, 0.0, 0.094), (0.038, 0.479, 0.063), 0.009)
    for s in (-1, 1):
        with assembly((-0.86, 3.783, 1.615 * s), yaw=0 if s == 1 else pi):
            emboss("bone", (0.0, 0, 0.012), "07", 0.837, 1.486, 0.012)
            for x in [-1.793, 1.773]:
                box("salvage", (x, 0, 0), (0.278, 1.087, 0.039))
                for y in (-0.476, 0, 0.475):
                    tube("iron", (x, y, 0), (x, y, 0.066), 0.045, n=7)
        for k in range(4):
            x = -2.279 + k * 0.926
            box("ink", (x, 4.826, s * 1.388), (0.647, 0.457, 0.086), 0.029)
            box("glass", (x, 4.819, s * 1.432), (0.573, 0.385, 0.038), 0.018)
            box("iron", (x, 5.066, s * 1.504), (0.768, 0.03, 0.387), 0.009)
        for k in range(9):
            x = -2.513 + k * 0.674
            tube("iron", (x, 5.317, s * 1.279), (x, 6.084, s * 1.279), 0.019, n=9)
        for y in (5.671, 6.084):
            tube("zinc", (-2.513, y, s * 1.279), (2.878, y, s * 1.279), 0.018, n=10)
        cable((17.131, 0.814, s * 1.496), (3.684, 5.34, s * 0.804), 0.438, 0.011, "ink")
        cable(
            (-13.401, 0.825, s * 1.181), (-3.837, 4.38, s * 1.442), 0.527, 0.009, "ink"
        )
    # Aerials and a folding surface-search radar at different heights.
    for x, y, z, r in [
        (-1.849, 8.38, 0.469, 0.188),
        (-1.16, 9.338, -0.702, 0.103),
        (1.814, 7.616, -0.541, 0.119),
        (0.688, 13.742, 0.04, 0.217),
    ]:
        tube("pressure", (x, 5.329, z), (x, 5.801, z), r * 1.741, r * 1.379, n=18)
        tube("iron", (x, 5.799, z), (x, y - 0.641, z), r * 1.171, r, n=24)
        tube("zinc", (x, y - 0.666, z), (x, y, z), r * 0.843, n=18)
        for h in [5.874, 6.451, y - 0.721]:
            tube("coping", (x, h, z), (x, h + 0.084, z), r * 1.319, n=18)
    with assembly((-1.849, 8.382, 0.469), yaw=0.847, tilt=0.19):
        tube("brass", (0, -0.053, 0), (0, 0.227, 0), 0.242, n=18)
        box("iron", (0, 0.281, 0), (2.264, 0.132, 0.163))
        for i in range(15):
            x = -1.126 + i * 0.161
            box("zinc", (x, 0.413, -0.011), (0.029, 0.437, 0.099), 0.009, tilt=0.344)
        box("coping", (0, 0.601, -0.072), (2.307, 0.044, 0.076))
    for s in [-1, 1]:
        tube(
            "zinc",
            (-1.16, 9.304, -0.702),
            (-1.16, 10.77, -0.702 + s * 0.451),
            0.016,
            0.008,
            n=7,
        )
    with assembly((1.814, 7.623, -0.541)):
        aerial(1.733)
    for k in range(11):
        y = 0.423 + k * 0.329
        pipe(
            [
                (-3.538, y, -1.604),
                (-3.538, y, -1.881),
                (-4.042, y, -1.881),
                (-4.042, y, -1.607),
            ],
            0.016,
            "zinc",
        )
    save("petrel_sail")


def objective():
    # The pivot is on the submarine's mast axis. Forward is -Z, as it
    # is for the camera. This part moves in azimuth with the instrument.
    tube("coping", (0, -0.234, 0), (0, 0.342, 0), 0.236, n=28, bevel=0.018)
    tube("iron", (0, 0.321, 0), (0, 0.39, 0), 0.259, 0.21, n=24)
    tube("ink", (0, 0, -0.351), (0, 0, 0.188), 0.164, n=28)
    tube("brass", (0, 0, -0.362), (0, 0, -0.311), 0.182, n=32)
    tube("glass", (0, 0, -0.369), (0, 0, -0.355), 0.145, n=32)
    box("coping", (0, 0.179, -0.213), (0.419, 0.049, 0.423), 0.013)
    save("petrel_prism")


def optical_train():
    # The azimuth dial has a fixed lubber line, a glazed counter, a
    # leather forehead pad and two grips, one with the magnification cam.
    for y, h, r, mat in [
        (0.048, 0.16, 0.332, "iron"),
        (0.151, 0.221, 0.253, "zinc"),
        (0.202, 0.836, 0.132, "brass"),
        (0.772, 1.334, 0.191, "coping"),
        (1.259, 1.404, 0.263, "iron"),
        (1.373, 1.861, 0.191, "marine"),
        (1.822, 1.931, 0.292, "brass"),
        (1.929, 2.012, 0.257, "ink"),
        (2.0, 2.181, 0.227, "brass"),
        (2.16, 2.473, 0.182, "zinc"),
        (2.463, 2.772, 0.307, "pressure"),
    ]:
        tube(mat, (0, y, 0), (0, h, 0), r, n=32, bevel=0.009)
    with assembly((0, 0.154, 0), tilt=-pi / 2):
        bolts(0, 0, 0, 0.294, 14, 0.016, 0.041)
    with assembly((0, 1.864, 0), tilt=-pi / 2):
        ring(0, 0, 0.059, 0.284, 0.017, "iron")
    for i in range(72):
        a = tau * i / 72
        with assembly((0.291 * sin(a), 1.877, 0.291 * cos(a)), yaw=a):
            box(
                "ink",
                (0, 0, 0),
                (0.013 if i % 6 == 0 else 0.006, 0.073 if i % 3 == 0 else 0.036, 0.009),
                0.001,
            )
            if i % 6 == 0:
                emboss("chalk", (0, 0.059, -0.03), str(i * 5), 0.043, 0.085, 0.006)
    box("ink", (0, 1.579, 0.109), (0.594, 0.322, 0.314), 0.052)
    for x in (-0.127, 0.127):
        for z, r, m in [
            (0.148, 0.114, "ink"),
            (0.252, 0.098, "brass"),
            (0.311, 0.084, "rubber"),
            (0.358, 0.113, "rubber"),
        ]:
            tube(m, (x, 1.611, z), (x, 1.611, z + 0.078), r, n=24, bevel=0.006)
        tube("glass", (x, 1.611, 0.432), (x, 1.611, 0.446), 0.072, n=26)
        ring(x, 1.611, 0.449, 0.095, 0.023, "ink")
    box("wine", (0, 1.781, 0.339), (0.516, 0.135, 0.183), 0.06)
    box("stripe", (0, 1.842, 0.312), (0.017, 0.109, 0.024), 0.007)
    for s in (-1, 1):
        tube("brass", (s * 0.169, 1.334, 0), (s * 0.476, 1.334, 0.053), 0.042, n=12)
        tube("zinc", (s * 0.464, 1.334, 0.027), (s * 0.464, 1.334, 0.384), 0.027, n=12)
        tube(
            "rubber",
            (s * 0.464, 1.209, 0.343),
            (s * 0.464, 1.409, 0.369),
            0.044,
            0.051,
            n=18,
        )
        tube("oxide", (s * 0.464, 1.409, 0.369), (s * 0.464, 1.441, 0.374), 0.026, n=12)
        for j in range(9):
            tube(
                "ink",
                (s * 0.464, 1.219 + 0.02 * j, 0.344 + 0.0026 * j),
                (s * 0.464, 1.227 + 0.02 * j, 0.345 + 0.0026 * j),
                0.048,
                n=14,
            )
        tube("iron", (s * 0.257, 1.031, 0), (s * 0.257, 2.052, 0), 0.023, n=8)


def depth_panel():
    box("coping", (0, 1.274, 0.083), (2.669, 2.526, 0.277), 0.049)
    box("timber", (0, 0.842, 0.34), (2.481, 0.082, 0.595), 0.021)
    for x in [-1.106, -0.686, -0.266, 0.266, 0.686, 1.106]:
        for y in [0.19, 0.436, 0.671]:
            box("ink", (x, y, 0.247), (0.376, 0.198, 0.071), 0.011)
            box("zinc", (x, y, 0.314), (0.126, 0.016, 0.091))
        pressure_gauge(x, 1.797, 0.294, 0.169, 2 * sin(x * 5.68))
        pressure_gauge(x, 2.161, 0.284, 0.121, 0.817 + sin(4.21 * x))
        tube("ink", (x, 1.303, 0.211), (x, 1.303, 0.259), 0.058, n=14)
        tube("zinc", (x, 1.303, 0.261), (x + 0.023, 1.342, 0.388), 0.016, n=9)
        tube(
            "oxide" if x > 0.4 else "ink",
            (x + 0.023, 1.342, 0.357),
            (x + 0.037, 1.361, 0.418),
            0.026,
            n=14,
        )
        tube("iron", (x, 1.52, 0.17), (x, 1.52, 0.28), 0.046, n=16)
        lamp_glass(
            "redlight" if x < -0.57 else "bottle",
            (x, 1.52, 0.281),
            0.039,
            0.02,
            segments=6,
        )
        for j in range(5):
            u = x + (j - 2) * 0.065
            box("zinc", (u, 1.064, 0.273), (0.044, 0.164, 0.107), 0.008, tilt=-0.213)
            box("rubber", (u, 1.071, 0.326), (0.024, 0.078, 0.024), 0.004, tilt=-0.213)
    emboss("brass", (0, 2.419, 0.228), "P  /  07", 0.066, 0.536, 0.009)


def telegraph():
    tube("iron", (0, 0, 0), (0, 0.197, 0), 0.227, n=19)
    tube("brass", (0, 0.172, 0), (0, 1.279, 0), 0.136, 0.069, n=16)
    tube("bronze", (0, 1.258, -0.223), (0, 1.258, 0.109), 0.289, n=32, bevel=0.012)
    tube("paper", (0, 1.258, 0.105), (0, 1.258, 0.118), 0.264, n=36)
    for i in range(17):
        a = (i - 8) * 0.296
        v = sin(a)
        w = cos(a)
        tube(
            "ink",
            (v * 0.092, 1.258 + w * 0.092, 0.119),
            (v * 0.228, 1.258 + w * 0.228, 0.119),
            0.004,
            n=6,
        )
        if i % 2:
            box(
                "stripe" if i > 8 else "blue",
                (0.165 * v, 1.258 + 0.165 * w, 0.127),
                (0.031, 0.114, 0.008),
                0,
                roll=-a,
            )
    ring(0, 1.258, 0.129, 0.261, 0.021, "brass")
    for side in (-1, 1):
        x = -0.195 * side
        z = 0.177 if side > 0 else -0.262
        tube("brass", (0, 1.258, z), (x, 1.717, z), 0.024, n=10)
        tube("iron", (x, 1.717, z), (x * 1.216, 1.818, z), 0.053, 0.037, n=16)
        tube("brass", (0, 1.258, z), (0, 1.258, 0), 0.069, n=18)


def controls():
    with assembly((0.688, 0, 0.04), yaw=-pi / 2):
        optical_train()
    with assembly((1.823, 0, 0), yaw=-pi / 2):
        depth_panel()
    with assembly((-0.571, 0.06, -1.092), yaw=-pi / 3):
        telegraph()
    # Overhead blow lines and the paired air manifold.
    for k in range(6):
        s = -1 if k < 4 else 1
        z = (0.69 + 0.176 * (k % 4)) * s
        p = [
            (-4.07, 1.961, z),
            (-4.07, 2.271, z),
            (-3.797, 2.476, z),
            (1.263, 2.476, z),
            (1.426, 2.263, z),
        ]
        pipe(
            p,
            0.049 if k != 0 else 0.034,
            ["brass", "iron", "marine", "frame", "zinc", "brass"][k],
        )
        for x in [-3.489, -2.516, -1.517, -0.341, 1.046]:
            tube("iron", (x - 0.017, 2.476, z), (x + 0.029, 2.476, z), 0.069, n=12)
    for x in [-3.394, -1.073, 0.212]:
        box("iron", (x, 2.602, 0), (0.362, 0.133, 0.603), 0.032)
        box("light", (x, 2.519, 0), (0.261, 0.088, 0.462), 0.039)
        for z in [-0.185, -0.086, 0.012, 0.11, 0.21]:
            box("brass", (x, 2.474, z), (0.321, 0.021, 0.017), 0.005)
    for x in [-3.711, -3.096, -2.53]:
        tube("teal", (x, 0.05, -1.227), (x, 1.3, -1.227), 0.061, n=12)
        tube("zinc", (x, 1.271, -1.227), (x, 1.271, -0.979), 0.053, n=14)
        wheel_valve(x, 1.271, -0.987, 0.188)
        for y in [0.165, 0.556, 1.089]:
            tube("brass", (x, y, -1.227), (x, y + 0.061, -1.227), 0.089, n=12)
        box("iron", (x, 1.873, -1.27), (0.158, 0.193, 0.141), 0.019)
        pipe(
            [
                (x, 1.282, -1.224),
                (x, 1.282, -1.137),
                (x, 1.793, -1.137),
                (x, 1.798, -1.241),
            ],
            0.024,
            "brass",
        )
        pressure_gauge(x, 1.873, -1.192, 0.144, 1.114 * sin(3 * x))
        pipe(
            [
                (x, 1.441, -1.227),
                (x, 2.09, -1.227),
                (x, 2.237, -0.887),
                (x, 2.506, -0.887),
            ],
            0.022,
            "zinc",
        )
    tube("coping", (-3.942, 0.588, -1.226), (-1.921, 0.588, -1.226), 0.073, n=12)
    # The last shift left a family picture tucked beside the hydrophone log.
    with assembly((-2.774, 0, 1.446), yaw=pi):
        box("boards", (0, 0.867, 0.314), (2.79, 0.094, 0.69), 0.026)
        for s in (-1, 1):
            box("coping", (s * 1.082, 0.428, 0.272), (0.489, 0.814, 0.537))
            for j in range(4):
                y = 0.209 + j * 0.174
                box("ink", (s * 1.082, y, 0.558), (0.416, 0.154, 0.051))
                box("brass", (s * 1.082, y, 0.589), (0.133, 0.04, 0.064))
        with assembly((-0.119, 0.931, 0.341), tilt=-pi / 2):
            with assembly((0, 0, 0), roll=-0.281):
                box("paper", (0, 0, 0), (0.347, 0.461, 0.019), 0.002)
                with assembly((0, 0, 0.011)):
                    page(13, 0.324, 0.449)
        books(0.648, 0.917, 0.261, ["teal", "rubber", "book"])
        notice(9, -0.891, 1.386, 0.087, 0.312, 0.107)
        box("iron", (-0.598, 1.225, 0.136), (0.36, 0.561, 0.201), 0.029)
        for j in range(8):
            box("ink", (-0.598, 1.182 + 0.029 * j, 0.244), (0.267, 0.012, 0.014), 0.004)
        cable((-0.596, 1.033, 0.246), (-0.405, 1.078, 0.452), 0.109, 0.009, "rubber")
    save("petrel_instruments")
