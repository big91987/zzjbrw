"""Field wiring, evacuation lanterns and the breached gate in the salt pan."""

from math import cos, sin, pi, tau
from random import Random
from architecture import pipe, cable
from fittings import ring, bolts
from mesh_parts import assembly, box, tube, panel, palette
from town_materials import save

palette(signal_lens="ef8a28")


def lantern():
    # The junction box and the downward reflector share a steel channel.
    tube("cement", (0, -2.38, 0), (0, 0.462, 0), 0.376, 0.228, n=8)
    box("iron", (0, 1.355, 0), (0.208, 2.264, 0.193), 0.006)
    box("rust", (0, 0.936, -0.176), (0.434, 0.523, 0.317), 0.027)
    box("teal", (0, 0.964, -0.348), (0.392, 0.456, 0.034), 0.007)
    pipe(
        [
            (-0.091, 0.82, -0.236),
            (-0.119, 0.57, -0.251),
            (-0.117, 0.393, -0.163),
            (-0.175, 0.145, -0.183),
        ],
        0.022,
        "ink",
    )
    for i in range(4):
        box(
            "stripe" if i % 2 == 0 else "bone",
            (0, 0.71 + 0.276 * i, 0.008),
            (0.221, 0.275, 0.204),
            0.005,
        )
    for y in [1.821, 1.97]:
        tube("zinc", (0, y, 0), (0, y + 0.046, 0), 0.157, n=8)
    box("frame", (0, 2.061, 0.134), (0.374, 0.122, 0.574), 0.011)
    tube("rust", (0, 2.114, 0.167), (0, 2.201, 0.167), 0.303, 0.264, n=16, bevel=0.008)
    tube(
        "signal_lens",
        (0, 2.194, 0.167),
        (0, 2.61, 0.167),
        0.206,
        0.173,
        n=16,
        bevel=0.032,
    )
    for i in range(4):
        r = 0.206 - i * 0.006
        tube(
            "signal_lens",
            (0, 2.229 + i * 0.073, 0.167),
            (0, 2.26 + i * 0.073, 0.167),
            r + 0.031,
            r,
            n=16,
        )
    tube("iron", (0, 2.581, 0.167), (0, 2.681, 0.167), 0.356, 0.194, n=20, bevel=0.006)
    for j in range(6):
        a = j * tau / 6
        tube(
            "iron",
            (0.262 * cos(a), 2.161, 0.167 + 0.262 * sin(a)),
            (0.229 * cos(a), 2.61, 0.167 + 0.229 * sin(a)),
            0.013,
            n=6,
        )
    # A hooded, forward-throwing road light under the caged warning lamp.
    box("frame", (0, 2.031, 0.432), (0.542, 0.21, 0.313), 0.013, tilt=0.31)
    box("signal_lens", (0, 1.951, 0.534), (0.456, 0.092, 0.23), 0.007, tilt=0.31)


def windbreak():
    # Strips sheared out of a steel culvert. The mesh on the weather side
    # has pulled the last T-post over and rolled up with the orange cloth.
    rng = Random(3117)
    for j in range(5):
        x = j * 1.48
        tip = [0.012, -0.083, 0.134, 0.53, 1.107][j]
        with assembly((x, -0.274, 0), roll=tip):
            box("iron", (0, 0.671, 0), (0.118, 3.384, 0.141), 0.006)
            box("rust", (0, 0.67, 0.082), (0.186, 3.402, 0.043), 0.004)
            tube("zinc", (0, 2.201, -0.044), (0, 2.567, -0.174), 0.055, n=9)
            if j == 0:
                box("cement", (0, 0.02, 0), (0.648, 1.431, 0.582), 0.028)
                tube(
                    "zinc", (-0.171, 0.486, -0.033), (0.459, 2.152, -0.053), 0.054, n=8
                )
            if j < 4:
                for i in range(12):
                    h = rng.uniform(0.872, 1.291) - 0.16 * j
                    off = (i + 0.62) * 0.118
                    box(
                        "rust" if i % 2 else "zinc",
                        (off, h * 0.5 - 0.028, -0.063),
                        (0.122, h + 0.482, 0.041),
                        0.004,
                        yaw=0.446 if i % 2 else -0.446,
                    )
    for k in [0, 1, 2]:
        a = (0.046, 1.613 + 0.322 * k, -0.006)
        b = (1.594, 1.712 + 0.302 * k, 0.014)
        c = (2.684, 1.721 + 0.298 * k, -0.073)
        d = (3.547, 1.352 + 0.245 * k, -0.132)
        e = (3.978, 0.644 + 0.138 * k, -0.279)
        for start, end in zip([a, b, c, d], [b, c, d, e]):
            cable(start, end, 0.107, 0.014, "rust")
    for j in range(2):
        for i in range(15):
            x = 0.081 + i * 0.163
            tube(
                "frame",
                (x, 1.271 + j * 0.386, -0.07),
                (x + 0.177, 1.641 + j * 0.386, -0.07),
                0.009,
                n=5,
            )
            tube(
                "rust",
                (x, 1.637 + j * 0.386, -0.077),
                (x + 0.177, 1.268 + j * 0.386, -0.077),
                0.009,
                n=5,
            )
    for i in range(6):
        x = 1.47 + i * 0.326
        with assembly((x, 1.86 - i * 0.035, 0.042), roll=0.136 * i):
            cable((0, 0.091, 0), (0.064, -0.301, 0.14), 0.123, 0.021, "wine")
            panel(
                "oxide",
                [
                    (0, 0.0),
                    (0.146, -0.047),
                    (0.112, -0.343),
                    (0.013, -0.147),
                    (-0.049, -0.416),
                ],
                0.013,
                0.017,
            )
    # Machine-cut triangles with drilled corner fixings, no floating text.
    with assembly((0.633, 1.504, 0.157), roll=-0.164):
        panel("ink", [(-0.533, -0.31), (0.533, -0.31), (0, 0.59)], 0, 0.057)
        panel("hazard", [(-0.46, -0.265), (0.46, -0.265), (0, 0.514)], 0.043, 0.03)
        panel(
            "ink",
            [
                (0.042, 0.336),
                (-0.181, -0.034),
                (-0.023, -0.017),
                (-0.087, -0.214),
                (0.168, 0.092),
                (0.028, 0.069),
            ],
            0.07,
            0.019,
        )
        for x in [-0.396, 0.396]:
            tube("zinc", (x, -0.239, 0.057), (x, -0.239, 0.091), 0.019, n=8)
    for i in range(8):
        box(
            "iron" if i % 3 else "zinc",
            (
                4.47 + rng.random() * 0.82,
                0.018 + 0.051 * i,
                0.286 + rng.random() * 0.651,
            ),
            (2.36, 0.066, 0.146),
            yaw=0.297 * i,
            roll=-0.087 * i,
        )


def drum():
    tube("timber", (0, 0, -0.572), (0, 0, 0.572), 0.506, n=20)
    for s in [-1, 1]:
        with assembly((0, 0, s * 0.532), yaw=pi if s < 0 else 0):
            tube("plank", (0, 0, -0.046), (0, 0, 0.053), 0.951, n=32, bevel=0.009)
            ring(0, 0, 0.051, 0.908, 0.021, "iron")
            bolts(0, 0, 0.047, 0.594, 8, 0.041, 0.046)
            tube("iron", (0, 0, 0.053), (0, 0, 0.104), 0.252, n=16, bevel=0.009)
            tube("ink", (0, 0, 0.103), (0, 0, 0.109), 0.143, n=16)
            for j in range(-5, 6):
                x = j * 0.163
                box(
                    "timber",
                    (x, 0, 0.054),
                    (0.01, 2 * (0.9**2 - x * x) ** 0.5, 0.012),
                    0,
                )
    ring(0, 0, -0.432, 0.651, 0.047, "ink", 10, 0.088)
    ring(0, 0, -0.286, 0.732, 0.045, "rubber", 6, 0.089)
    cable((-0.702, 0.072, 0.261), (-1.361, -0.84, 0.668), 0.241, 0.044, "ink")


def winding():
    with assembly((0, 0.631, 0.212), yaw=-0.272, roll=0.119, tilt=0.217):
        drum()
    with assembly((-1.713, -0.073, -0.416), tilt=-pi / 2 + 0.074, roll=0.098):
        tube("timber", (0, 0, -0.007), (0, 0, 0.137), 0.416, n=22)
        tube("zinc", (0, 0, 0.106), (0, 0, 0.19), 0.166, n=12)
        bolts(0, 0, 0.134, 0.341, 8, 0.024, 0.044)
        ring(0, 0, 0.099, 0.415, 0.018, "iron")
    pipe(
        [
            (-1.482, 0.041, 0.64),
            (-1.862, 0.037, 0.78),
            (-2.19, 0.041, 0.311),
            (-2.252, 0.032, -0.27),
            (-1.683, 0.042, -0.781),
        ],
        0.042,
        "ink",
    )
    for j in range(5):
        box(
            "iron" if j % 3 else "plank",
            (1.34, 0.011 + j * 0.057, 0.273 + j * 0.163),
            (0.195, 0.1, 1.879),
            yaw=0.412 * j,
            tilt=0.063 * j,
        )


def lane_parts():
    for name, part in [
        ("way_light", lantern),
        ("windbreak", windbreak),
        ("cable_drum", winding),
    ]:
        part()
        save(name)


if __name__ == "__main__":
    lane_parts()
