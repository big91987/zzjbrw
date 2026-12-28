"""Roll-formed guardrails, box spacers and chevrons on the old highways.

Each bay is nominally 2.2 m long. The road builder fits it between consecutive
posts using the live terrain triangles. +Z is the face towards traffic.
"""

from math import cos, pi, sin

from town_materials import save
from mesh_parts import assembly, box, loft, palette, panel, tube

palette(cats_eye="f79822")

fold = [
    (-0.161, -0.047),
    (-0.158, -0.007),
    (-0.151, 0.008),
    (-0.109, 0.061),
    (-0.096, 0.069),
    (-0.071, 0.069),
    (-0.059, 0.063),
    (-0.017, 0.007),
    (-0.011, 0.001),
    (0.011, 0.001),
    (0.017, 0.007),
    (0.059, 0.063),
    (0.071, 0.069),
    (0.096, 0.069),
    (0.109, 0.061),
    (0.151, 0.008),
    (0.158, -0.007),
    (0.161, -0.047),
]
section = fold + [(h, z - 0.006) for h, z in reversed(fold)]


def fastener(x, y, z):
    tube("zinc", (x, y, z - 0.012), (x, y, z + 0.006), 0.021, n=14)
    tube("iron", (x, y, z + 0.006), (x, y, z + 0.017), 0.013, n=6, bevel=0.0015)


def bay():
    loft(
        "zinc",
        [
            [(s, h + 0.649, z - 0.011 * (s < 0.0)) for h, z in section]
            for s in [-0.116, -0.027, 0.045, 2.228]
        ],
    )
    for x in [0.051, 0.137]:
        for h in [-0.119, -0.042, 0.042, 0.119]:
            with assembly(
                (x, 0.649 + h, 0.045 if abs(h) > 0.081 else 0.036),
                tilt=(-1 if h < 0 else 1) * (-0.82 if abs(h) > 0.081 else 0.872),
            ):
                fastener(0, 0, 0)
    save("w_beam")


def terminal(side):
    # Curled return on both ends. A tall visible end avoids a spear point.
    sections = []
    for i in range(27):
        t = i * pi / 26
        sections.append(
            [
                (
                    side * (0.13 + (0.215 + z) * sin(t)),
                    0.649 + h,
                    cos(t) * (0.215 + z) - 0.215,
                )
                for h, z in section
            ]
        )
    sections.insert(0, [(0.015 * side, 0.649 + h, z - 0.013) for h, z in section])
    loft("zinc", sections)
    for h in [0.551, 0.717]:
        for i in range(13):
            t = pi / 2 + (i - 6) * 0.094
            box(
                "cats_eye",
                (side * (0.13 + 0.296 * sin(t)), h, 0.296 * cos(t) - 0.215),
                (0.03, 0.069, 0.029),
                0.002,
                yaw=side * (t - pi / 2),
            )
    save("rolled_start" if side < 0 else "rolled_end")


def post():
    # Galvanized C section, channel spacer and a small two-sided lens.
    box("frame", (0, 0.126, -0.173), (0.138, 1.294, 0.013), 0.002)
    for s in [-1, 1]:
        box("frame", (0.064 * s, 0.126, -0.211), (0.011, 1.294, 0.074), 0.0016)
        box("iron", (0.055 * s, 0.126, -0.247), (0.026, 1.294, 0.011), 0.0016)
        box("zinc", (0.043 * s, 0.649, -0.089), (0.011, 0.216, 0.158), 0.002)
    box("frame", (0, 0.649, -0.011), (0.123, 0.206, 0.013), 0.001)
    tube("iron", (0, 0.649, -0.207), (0, 0.649, 0.012), 0.011, n=9)
    fastener(0, 0.649, 0.004)
    box("zinc", (0, 0.824, -0.112), (0.012, 0.164, 0.089), 0.003)
    box("iron", (0, 0.857, -0.115), (0.021, 0.091, 0.104), 0.008)
    box("cats_eye", (0, 0.857, -0.115), (0.032, 0.067, 0.081), 0.008)
    save("steel_post")


def bend(side):
    box("cement", (0, -0.112, -0.099), (0.368, 0.462, 0.36), 0.023)
    tube("zinc", (0, 0.0, -0.099), (0, 2.318, -0.099), 0.048, n=16)
    for y in [0.183, 0.527, 0.871, 1.215]:
        tube("ink", (0, y, -0.099), (0, y + 0.146, -0.099), 0.049, n=16)
    box("zinc", (0, 1.974, -0.033), (0.674, 0.841, 0.027), 0.013)
    box("ink", (0, 1.974, -0.014), (0.655, 0.831, 0.016), 0.005)
    box("hazard", (0, 1.974, 0), (0.599, 0.782, 0.016), 0.005)
    panel(
        "ink",
        [
            (x * side, y + 1.974)
            for x, y in [
                (-0.242, -0.382),
                (-0.023, -0.382),
                (0.242, 0),
                (-0.023, 0.382),
                (-0.242, 0.382),
                (0.024, 0),
            ]
        ],
        0.016,
        0.012,
    )
    for y in [1.691, 2.253]:
        box("iron", (0, y, -0.083), (0.456, 0.049, 0.062))
        tube("frame", (0, y - 0.029, -0.099), (0, y + 0.029, -0.099), 0.064, n=14)
        fastener(0, y, 0.017)
    save("bend_right" if side > 0 else "bend_left")


if __name__ == "__main__":
    post()
    bay()
    for side in [-1, 1]:
        terminal(side)
        bend(side)
