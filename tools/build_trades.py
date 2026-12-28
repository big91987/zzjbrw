"""Street trades. Handle centred on the palm, shaft along local Z, metres."""

from pathlib import Path

from build_field_kit import oval
from mesh_parts import (
    Vector,
    assembly,
    bake_rubbing,
    box,
    bpy,
    cos,
    finish,
    loft,
    palette,
    pi,
    sin,
    tau,
    tube,
    turned,
)
from workwear import WORK_HAND

palette(
    patina="3f746d",
    cream="d6ca9a",
    wheat="b97438",
    reed="9e6331",
    willow="c38b4c",
    indigo="334b76",
    cotton="b75432",
    oxblood="682d21",
    wick="ffcd71",
    lampglass="f28d36",
    skyglass="254751",
)


def cord(mat, path, radius, n=7):
    """Continuous curved leather, piping or wire with no caps at the bends."""
    points = [Vector(v) for v in path]
    rings = []
    axis = None
    for i, p in enumerate(points):
        run = (points[min(i + 1, len(points) - 1)] - points[max(0, i - 1)]).normalized()
        if axis is None:
            axis = run.orthogonal().normalized()
        axis = (axis - run * axis.dot(run)).normalized()
        across = run.cross(axis)
        rings.append(
            [
                p + (axis * cos(k * tau / n) + across * sin(k * tau / n)) * radius
                for k in range(n)
            ]
        )
    loft(mat, rings, True)


def grip(wood="wood", cap="brass", width=0.069, radius=0.015):
    tube(wood, (0, 0, -width), (0, 0, width), radius, n=20, bevel=0.002)
    for s in [-1, 1]:
        tube(
            cap,
            (0, 0, s * (width - 0.007)),
            (0, 0, s * (width + 0.001)),
            radius + 0.002,
            n=20,
            bevel=0.001,
        )


def bail(width, drop, top=0.069, mat="nickel", r=0.004):
    grip(width=top)
    for s in [-1, 1]:
        cord(
            mat,
            [
                (0, 0, top * s),
                (0, -0.002, (top + 0.017) * s),
                (0, -0.017, (width - 0.012) * s),
                (0, -0.043, width * s),
                (0, -drop, width * s),
            ],
            r,
        )
        tube(
            mat,
            (0, -drop, (width - 0.016) * s),
            (0, -drop, (width + 0.008) * s),
            0.009,
            n=12,
            bevel=0.001,
        )


def mary():
    # A soldered enamel milk churn reused to collect drinking water.
    bail(0.097, 0.143, 0.064)
    with assembly((0, 0, 0), tilt=-pi * 0.5):
        turned(
            "patina",
            [
                (-0.329, 0.001),
                (-0.329, 0.082),
                (-0.322, 0.091),
                (-0.17, 0.091),
                (-0.154, 0.089),
                (-0.117, 0.052),
                (-0.099, 0.052),
                (-0.099, 0.045),
                (-0.11, 0.001),
            ],
            42,
            0.001,
        )
        for y, r in [(-0.322, 0.094), (-0.189, 0.093), (-0.101, 0.056)]:
            turned(
                "nickel",
                [
                    (y - 0.007, r - 0.006),
                    (y - 0.007, r),
                    (y + 0.004, r),
                    (y + 0.004, r - 0.006),
                ],
                40,
                0.001,
            )
        turned(
            "cream",
            [(-0.232, 0.09), (-0.232, 0.092), (-0.213, 0.092), (-0.213, 0.09)],
            40,
        )
    tube("patina", (0, -0.099, 0), (0, -0.092, 0), 0.055, n=36, bevel=0.002)
    cord(
        "brass",
        [
            (-0.022, -0.093, 0),
            (-0.019, -0.081, 0),
            (0.019, -0.081, 0),
            (0.022, -0.093, 0),
        ],
        0.004,
    )
    for s in [-1, 1]:
        box(
            "nickel",
            (0, -0.151, s * 0.087),
            (0.026, 0.044, 0.007),
            0.003,
            tilt=-s * 0.13,
        )
        tube("brass", (0, -0.166, s * 0.089), (0, -0.166, s * 0.094), 0.0047, n=10)


def machinist():
    # Cast pipe wrench, exposed worm gear, three rows of serrations.
    grip("oxblood", "gunmetal", 0.083, 0.016)
    box("red", (0, 0, 0.135), (0.021, 0.029, 0.129), 0.005)
    for x in [-0.0105, 0.0105]:
        box("gunmetal", (x, 0, 0.138), (0.0014, 0.013, 0.091), 0.0005)
    with assembly((0, 0, -0.103), yaw=pi * 0.5):
        turned(
            "gunmetal",
            [(-0.006, 0.008), (-0.006, 0.017), (0.006, 0.017), (0.006, 0.008)],
            24,
            0.001,
        )
    box("red", (0, 0, -0.088), (0.014, 0.023, 0.027), 0.003)
    box("red", (0, 0.004, 0.217), (0.033, 0.062, 0.048), 0.005)
    box("gunmetal", (0, 0.024, 0.252), (0.027, 0.021, 0.079), 0.003)
    box("nickel", (0, 0.002, 0.286), (0.032, 0.064, 0.021), 0.002)
    box("gunmetal", (0, -0.013, 0.244), (0.03, 0.037, 0.013), 0.001)
    for i in range(7):
        y = -0.028 + i * 0.0047
        for z in [0.251, 0.274]:
            box("nickel", (0, y, z), (0.029, 0.0038, 0.0037), 0, tilt=0.72)
    tube("black", (0, 0.024, 0.195), (0, 0.024, 0.234), 0.018, n=22)
    for i in range(7):
        z = 0.196 + i * 0.0054
        tube("nickel", (0, 0.024, z), (0, 0.024, z + 0.0029), 0.019, n=28, bevel=0.0005)
    for s in [-1, 1]:
        tube(
            "brass",
            (0.015 * s, -0.012, 0.217),
            (0.018 * s, -0.012, 0.217),
            0.006,
            n=12,
            bevel=0.001,
        )


def hunter():
    # Field binoculars held by their folding bridge.
    grip("leather", "brass", 0.064, 0.016)
    for s in [-1, 1]:
        # Both barrels sit beyond the fingers, clear of the thumb.
        tube("gunmetal", (0, 0, 0.062 * s), (0, 0, 0.081 * s), 0.011)
        box("gunmetal", (0, -0.034, 0.077 * s), (0.028, 0.081, 0.019), 0.004)
    with assembly((0, -0.086, 0), yaw=pi * 0.5):
        for s in [-1, 1]:
            with assembly((0.041 * s, 0, 0), yaw=-s * 0.043):
                tube("gunmetal", (0, 0, -0.077), (0, 0, 0.041), 0.03, n=32, bevel=0.007)
                tube("leather", (0, 0, -0.041), (0, 0, 0.029), 0.032, n=32, bevel=0.004)
                tube("black", (0, 0, 0.041), (0, 0, 0.08), 0.023, n=28, bevel=0.003)
                tube("brass", (0, 0, 0.057), (0, 0, 0.063), 0.024, n=26, bevel=0.0008)
                for z, r in [(-0.084, 0.035), (0.079, 0.026)]:
                    turned(
                        "black",
                        [
                            (z - 0.014, r - 0.008),
                            (z - 0.014, r),
                            (z + 0.014, r),
                            (z + 0.014, r - 0.008),
                        ],
                        32,
                        0.001,
                    )
                    tube("skyglass", (0, 0, z), (0, 0, z + 0.002), r - 0.005, n=32)
                for z in [-0.074, -0.069, -0.064]:
                    tube("brass", (0, 0, z), (0, 0, z + 0.0023), 0.033, n=32)
        tube("black", (0, 0, -0.032), (0, 0, 0.032), 0.019, n=24)
        box("gunmetal", (0, 0, 0), (0.133, 0.021, 0.042), 0.006)
        cord(
            "leather",
            [
                (-0.072, 0, -0.02),
                (-0.081, -0.08, -0.04),
                (-0.054, -0.26, -0.017),
                (-0.021, -0.292, 0.0),
                (0.028, -0.287, 0.014),
                (0.059, -0.248, 0.028),
                (0.083, -0.072, 0.003),
                (0.072, 0, -0.02),
            ],
            0.005,
        )


def collier():
    # Oil safety lamp with perforated chimney and crossed guard wire.
    bail(0.06, 0.107, 0.055, "brass")
    with assembly((0, 0, 0), tilt=-pi * 0.5):
        turned(
            "brass",
            [
                (-0.347, 0.001),
                (-0.347, 0.068),
                (-0.339, 0.074),
                (-0.312, 0.074),
                (-0.302, 0.069),
                (-0.294, 0.047),
                (-0.294, 0.001),
            ],
            34,
            0.002,
        )
        turned(
            "gunmetal",
            [
                (-0.176, 0.001),
                (-0.176, 0.076),
                (-0.166, 0.076),
                (-0.154, 0.045),
                (-0.115, 0.045),
                (-0.105, 0.03),
                (-0.104, 0.002),
            ],
            36,
            0.002,
        )
        for y, r in [
            (-0.339, 0.076),
            (-0.316, 0.077),
            (-0.297, 0.061),
            (-0.174, 0.077),
            (-0.125, 0.048),
            (-0.11, 0.046),
        ]:
            turned(
                "brass",
                [
                    (y - 0.003, r - 0.008),
                    (y - 0.003, r),
                    (y + 0.003, r),
                    (y + 0.003, r - 0.008),
                ],
                36,
                0.001,
            )
    for i in range(12):
        with assembly((0, 0, 0), yaw=tau * i / 12):
            box("brass", (0, -0.14, 0.046), (0.009, 0.026, 0.004), 0.001)
            if i % 2 == 0:
                tube("gunmetal", (0, -0.311, 0.065), (0, -0.174, 0.065), 0.004, n=8)
            tube("brass", (-0.031, -0.302, 0.053), (0.031, -0.174, 0.053), 0.0015, n=6)
    tube("lampglass", (0, -0.296, 0), (0, -0.176, 0), 0.044, 0.037, n=32, bevel=0.008)
    for s in [-1, 1]:
        box("brass", (0, -0.117, s * 0.049), (0.021, 0.037, 0.009), 0.002)
        tube("wick", (0, -0.278, 0.041 * s), (0, -0.199, 0.037 * s), 0.009, 0.004, n=10)
    tube("red", (0, -0.319, 0.066), (0, -0.319, 0.081), 0.012, n=14)


def baker():
    # The uprights pass alternately inside and outside each woven course.
    grip("hide", "reed", 0.069, 0.016)
    for s in [-1, 1]:
        for dx in [-0.006, 0.006]:
            cord(
                "reed",
                [
                    (dx, 0, s * 0.059),
                    (dx, -0.013, s * 0.109),
                    (dx, -0.04, s * 0.138),
                    (dx, -0.11, s * 0.167),
                    (dx, -0.214, s * 0.152),
                ],
                0.006,
            )

    def weave(a, t, depth=0):
        return (
            (0.109 + 0.025 * t + depth) * cos(a),
            -0.271 + t * 0.127,
            (0.136 + 0.03 * t + depth) * sin(a),
        )

    loft(
        "reed",
        [[weave(i * tau / 40, t, -0.005) for i in range(40)] for t in [0, 0.89, 1]],
        True,
    )
    for i in range(28):
        a = i * tau / 28
        cord("willow", [weave(a, 0), weave(a, 1)], 0.0057)
    for i in range(13):
        t = i / 12
        course = [
            weave(tau * k / 84, t, 0.0042 * cos(k * tau / 6 + pi * i))
            for k in range(85)
        ]
        cord(
            "reed" if i % 4 else "willow",
            course,
            0.0051 if i not in (0, 12) else 0.008,
            5,
        )
    for i, (x, z, tilt, roll) in enumerate(
        [
            (-0.065, -0.017, -0.18, 0.233),
            (0.057, 0.031, 0.39, -0.179),
            (0.012, -0.091, -0.58, 0.066),
        ]
    ):
        with assembly((x, -0.162, z), tilt=tilt, roll=roll):
            rings = []
            for j in range(15):
                t = j / 14
                factor = 0.113 + 0.887 * sin(pi * t) ** 0.361
                rings.append(
                    [
                        (
                            0.045 * factor * cos(k * tau / 21),
                            -0.087 + t * (0.216 - i * 0.009),
                            0.041 * factor * sin(k * tau / 21),
                        )
                        for k in range(21)
                    ]
                )
            loft("wheat", rings, True)
            for j in range(3):
                y = -0.014 + 0.044 * j
                r = 0.045 - 0.0034 * abs(j - 1)
                cord(
                    "cream",
                    [
                        (r * 0.81, y - 0.012, -0.021),
                        (r, y, 0.0),
                        (r * 0.836, y + 0.014, 0.021),
                    ],
                    0.0049,
                )
    # Replace the flat earthen-coloured cap with a folded tea towel.
    for s in [-1, 1]:
        with assembly((s * 0.117, -0.161, 0.036), roll=0.231 * s):
            box("cream", (0, 0, 0), (0.045, 0.111, 0.154), 0.013)
            for dy in [-0.033, -0.026]:
                box("cotton", (0.023 * s, dy, 0), (0.002, 0.004, 0.139), 0.001)


def weaver():
    # Portable creel with three spindles, carrying the colours in the dye shop.
    grip("wood", "brass", 0.068)
    for s in [-1, 1]:
        cord(
            "hide",
            [
                (0, 0, s * 0.065),
                (0, -0.006, s * 0.082),
                (0, -0.052, s * 0.14),
                (0, -0.173, s * 0.17),
            ],
            0.009,
            10,
        )
        box("wood", (0, -0.197, 0.161 * s), (0.143, 0.091, 0.022), 0.008)
        tube(
            "brass",
            (0, -0.174, 0.168 * s),
            (0, -0.174, 0.182 * s),
            0.012,
            n=18,
            bevel=0.003,
        )
    for x in [-0.061, 0.061]:
        box("wood", (x, -0.199, 0), (0.018, 0.025, 0.327), 0.004)
    box("wood", (0, -0.24, 0), (0.147, 0.017, 0.344), 0.004)
    for i, mat in enumerate(["indigo", "cream", "cotton"]):
        with assembly((0, -0.23, (i - 1) * 0.099), roll=(i - 1) * 0.096):
            tube("wood", (0, 0, 0), (0, 0.151, 0), 0.011, n=18, bevel=0.001)
            for y in [0, 0.119]:
                tube("wood", (0, y, 0), (0, y + 0.011, 0), 0.046, n=29, bevel=0.003)
            tube(mat, (0, 0.011, 0), (0, 0.119, 0), 0.04, 0.036, n=28, bevel=0.003)
            for j in range(10):
                y = 0.017 + j * 0.0104
                tube(
                    mat,
                    (0, y, 0),
                    (0, y + 0.004, 0),
                    0.041 - 0.0004 * j,
                    n=24,
                    bevel=0.001,
                )
    for i in range(3):
        cord(
            "indigo",
            [
                (0.03, -0.097, -0.091),
                (0.071, -0.126, -0.039),
                (0.091, -0.182, 0.017),
                (0.082, -0.27 - i * 0.009, 0.012),
                (0.078, -0.187, 0.051),
            ],
            0.0024,
        )


def irrigator():
    # A dented, open tin pail. Riveted ears are fastened to the rolled rim.
    bail(0.128, 0.167, 0.071, "gunmetal", 0.0047)
    with assembly((0, 0, 0), tilt=-pi * 0.5):
        turned(
            "patina",
            [
                (-0.353, 0.012),
                (-0.353, 0.093),
                (-0.347, 0.095),
                (-0.142, 0.126),
                (-0.142, 0.121),
                (-0.34, 0.09),
                (-0.348, 0.011),
            ],
            48,
            0.001,
        )
        turned(
            "nickel",
            [
                (-0.147, 0.121),
                (-0.147, 0.128),
                (-0.144, 0.131),
                (-0.137, 0.128),
                (-0.137, 0.12),
            ],
            48,
            0.001,
        )
        for y, r in [
            (-0.343, 0.098),
            (-0.288, 0.106),
            (-0.279, 0.107),
            (-0.205, 0.118),
        ]:
            turned(
                "nickel",
                [
                    (y - 0.004, r - 0.006),
                    (y - 0.004, r),
                    (y + 0.003, r),
                    (y + 0.003, r - 0.006),
                ],
                42,
                0.001,
            )
    tube("gunmetal", (0, -0.352, 0), (0, -0.347, 0), 0.092, n=42)
    for s in [-1, 1]:
        box(
            "nickel",
            (0, -0.166, 0.122 * s),
            (0.039, 0.059, 0.006),
            0.001,
            tilt=0.147 * s,
        )
        for x in [-0.012, 0.012]:
            tube("brass", (x, -0.185, 0.117 * s), (x, -0.185, 0.124 * s), 0.004, n=10)
    # Two brass mending plates cross a split, on the outside of the bucket.
    for y in [-0.315, -0.259]:
        x = 0.097 + 0.15 * (y + 0.35)
        box("brass", (-x, y, 0), (0.005, 0.018, 0.048), 0.002, roll=0.15)
        for z in [-0.017, 0.017]:
            tube("gunmetal", (-x, y, z), (-x - 0.005, y, z), 0.0035, n=9)


def drover():
    # Loose hawser coiled in the YZ plane and tied up under a saddle strap.
    grip("hide", "brass", 0.064, 0.016)
    for s in [-1, 1]:
        cord(
            "leather",
            [
                (0, 0, s * 0.056),
                (0, -0.008, s * 0.075),
                (0, -0.056, s * 0.08),
                (0, -0.137, s * 0.062),
            ],
            0.009,
        )
    for i in range(9):
        u = i % 3
        phase = i * 0.58
        x = (i // 3 - 1) * 0.019

        def row(a):
            return (
                x + 0.004 * cos(a * 3 + phase),
                -0.238 + (0.139 + u * 0.019) * cos(a),
                (0.094 + 0.018 * u) * sin(a) + 0.008 * sin(2 * a + phase),
            )

        cord(
            "willow" if i % 3 == 0 else "reed",
            [row(j * tau / 40) for j in range(41)],
            0.0102,
            8,
        )
        if abs(x) > 0.01:
            cord(
                "willow",
                [
                    (
                        p[0] + 0.008 * cos(k * 2.13),
                        p[1] + 0.008 * sin(k * 2.13) * cos(k * tau / 126),
                        p[2] + 0.008 * sin(k * 2.13) * sin(k * tau / 126),
                    )
                    for k, p in enumerate(row(j * tau / 126) for j in range(127))
                ],
                0.002,
                4,
            )
    for s in [-1, 1]:
        box(
            "leather",
            (0, -0.119, s * 0.069),
            (0.074, 0.089, 0.029),
            0.007,
            tilt=-s * 0.67,
        )
        box(
            "brass",
            (0.037, -0.12, s * 0.065),
            (0.005, 0.024, 0.035),
            0.002,
            tilt=-s * 0.67,
        )
    cord(
        "willow",
        [
            (0, -0.119, -0.071),
            (0.049, -0.189, -0.087),
            (0.041, -0.284, -0.048),
            (0.083, -0.329, -0.022),
            (0.079, -0.387, 0.019),
        ],
        0.009,
    )


def salvor():
    # A salvaged bronze diving helmet. The grilles sit clear of the glazing.
    grip("leather", "brass", 0.068, 0.016)
    for s in [-1, 1]:
        tube("brass", (0, 0, 0.068 * s), (0, -0.09, 0.073 * s), 0.008)
    with assembly((0, -0.196, 0)):
        oval("copper", (0, 0, 0), (0.138, 0.144, 0.145))
        tube("patina", (0, -0.149, 0), (0, -0.076, 0), 0.153, 0.113, n=40, bevel=0.004)
        tube("brass", (0, -0.158, 0), (0, -0.143, 0), 0.158, n=48, bevel=0.003)
        for i in range(16):
            a = tau * i / 16
            x, z = 0.149 * cos(a), 0.149 * sin(a)
            tube("gunmetal", (x, -0.144, z), (x, -0.131, z), 0.007, n=6)
        for i in [-1, 0, 1]:
            with assembly((0, 0, 0), yaw=i * 1.382):
                r = 0.073 if i == 0 else 0.056
                turned(
                    "brass",
                    [
                        (0.104, r + 0.009),
                        (0.138, r + 0.015),
                        (0.155, r + 0.012),
                        (0.152, r),
                        (0.129, r - 0.002),
                    ],
                    36,
                    0.001,
                )
                tube("skyglass", (0, 0, 0.141), (0, 0, 0.147), r, n=36)
                for j in range(10):
                    with assembly((0, 0, 0), roll=tau * j / 10):
                        tube(
                            "gunmetal",
                            (r + 0.006, 0, 0.151),
                            (r + 0.006, 0, 0.158),
                            0.004,
                            n=8,
                        )
                for a in [0, pi * 0.5]:
                    with assembly((0, 0, 0), roll=a):
                        for dy in [-0.4 * r, 0.4 * r]:
                            tube(
                                "patina",
                                (-0.95 * r, dy, 0.156),
                                (0.95 * r, dy, 0.156),
                                0.0043,
                                n=10,
                            )
        tube("gunmetal", (0, 0.019, -0.118), (0, 0.019, -0.181), 0.03, n=20)
        for j in range(4):
            z = -0.175 + j * 0.009
            tube("brass", (0, 0.019, z), (0, 0.019, z + 0.005), 0.034, n=20)


if __name__ == "__main__":
    for make in [
        mary,
        machinist,
        hunter,
        collier,
        baker,
        weaver,
        irrigator,
        drover,
        salvor,
    ]:
        make()
        finish(make.__name__ + "_" + WORK_HAND[make.__name__])
    bake_rubbing(0.063)
    out = Path(__file__).resolve().parents[1] / "godot/assets/trades.glb"
    bpy.ops.export_scene.gltf(
        filepath=str(out),
        export_format="GLB",
        export_animations=False,
        export_vertex_color="ACTIVE",
    )
