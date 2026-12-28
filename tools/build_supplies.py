"""Grocer's stock, machine spares and emergency provisions.

Shelf levels are the upper surfaces of the shipped Poly Haven steel rack,
expressed as fractions of its full height. The game scales the complete
stock mesh by the same factor as the rack.
"""

from math import cos, pi, sin, tau
from random import Random

from caravan import turned as vessel
from fittings import bolts
from letterpress import box_label, label
from mesh_parts import assembly, box, loft, tube, turned
from preserves import bottle
from town_materials import save


# The stock is built at the original grocery shelving's height.
LEVELS = [y * 0.1 for y in (1.396, 6.664, 11.94, 17.214, 22.20)]


def packet(cell, w, h, depth, card="paper"):
    box(card, (0, h * 0.5, 0), (w, h, depth), 0.006)
    for y in (0.014, h - 0.014):
        box(
            "ochre" if cell == 5 else "timber",
            (0, y, 0),
            (w + 0.003, 0.009, depth + 0.004),
            0.002,
        )
    box_label(
        cell, 0, h * 0.577, depth * 0.5 + 0.002, w * 0.896, min(h * 0.66, w * 0.927)
    )
    box("curtain", (0, h + 0.002, 0), (w * 0.944, 0.005, depth * 0.837), 0.002)


def tin(cell, r=0.071, h=0.153):
    tube("zinc", (0, 0.0, 0), (0, h, 0), r, n=18)
    for y in (0.0, h - 0.013):
        tube("iron", (0, y, 0), (0, y + 0.013, 0), r + 0.002, n=18)
    if cell == 15:
        tube("marine",(0,.018,0),(0,h-.015,0),r+.002,n=18)
        label(cell,0,h*.311,0,r+.004,h*.448,.0,1.12)
    else:
        label(cell, 0, 0.018, 0, r + 0.001, h - 0.034)
    box("zinc", (0, h + 0.001, r * 0.38), (r * 0.323, 0.008, r * 0.582), 0.003)


def sack(rng, cell):
    h = rng.uniform(0.313, 0.429)
    rings = []
    for i, (y, r) in enumerate(
        [
            (0, 0.121),
            (0.14, 0.156),
            (0.56, 0.15),
            (0.741, 0.117),
            (0.81, 0.049),
            (0.894, 0.024),
            (1.0, 0.078),
        ]
    ):
        ring = []
        for j in range(20):
            a = j * tau / 20
            w = r * (1.0 + 0.09 * sin(a * 7 + i * 0.394))
            ring.append((w * cos(a), y * h + 0.011 * cos(a * 3 + 0.1 * i), w * sin(a)))
        rings.append(ring)
    loft("cloth", rings, True)
    tube("frame", (0, h * 0.819, 0), (0, h * 0.862, 0), 0.052, n=16)
    label(cell, 0, h * 0.184, 0, 0.157, h * 0.347, 0, 1.124)


def market():
    rng = Random(1317)
    for i in range(3):
        with assembly(
            ((i - 1) * 0.345, LEVELS[0], 0.015 * cos(i)), yaw=0.113 * sin(i * 7.149)
        ):
            sack(rng, [3, 2, 11][i])
    for i in range(6):
        cell = [0, 0, 1, 1, 4, 4][i]
        for j in range([3, 3, 2, 1, 3, 2][i]):
            with assembly(
                (
                    (i - 2.5) * 0.152 + 0.009 * sin(j),
                    LEVELS[1] + 0.152 * j,
                    0.108 + 0.018 * sin(i * 1.43),
                ),
                yaw=0.186 * sin(i + j * 6.92),
            ):
                tin(cell)
    for i in range(4):
        with assembly((-0.381 + 0.247 * i, LEVELS[1], -0.112), yaw=0.094):
            packet(8 if i < 2 else 9, 0.219, 0.365, 0.172)
    for i in range(5):
        with assembly(
            (-0.43 + 0.127 * i, LEVELS[2], 0.104 + 0.015 * sin(i * 2.765)),
            yaw=0.276 * cos(i),
        ):
            bottle(["jade", "wine", "jade", "bottle", "wine"][i], 7 if i < 3 else 2)
    for i in range(2):
        with assembly((0.234 + 0.178 * i, LEVELS[2], 0.019), yaw=0.072 - 0.026 * i):
            packet(5, 0.169, 0.324, 0.251, "boards")
    for i in range(3):
        with assembly(
            (-0.347 + i * 0.243, LEVELS[3], -0.044 + i * 0.044), yaw=0.084 * cos(i + 1)
        ):
            packet([3, 11, 11][i], 0.229, 0.327, 0.283)
    with assembly((0.402, LEVELS[3], 0.039), yaw=0.111):
        for j in range(3):
            with assembly((0.0, 0.126 * j, 0.0), yaw=0.111 * j):
                tin(5, 0.081, 0.126)
    for i in range(2):
        with assembly((-0.228 + i * 0.416, LEVELS[4], 0.013), yaw=0.064 * sin(i)):
            towel("cloth" if i else "quilt", 0.316, 0.18, 0.38)
    save("dry_goods")


def towel(color, width, h, d):
    box(color, (0, h * 0.5, 0), (width, h, d), min(0.034, h * 0.335))
    for x in (-0.387, 0.387):
        box("curtain", (x * width, h * 0.51, 0), (0.029, h + 0.008, d + 0.009), 0.013)
    box("canvas", (0, h * 0.549, d * 0.5), (0.163, 0.055, 0.009), 0.004)


def relief():
    for i in range(2):
        for j in range(4 - i):
            with assembly(
                (-0.243 + i * 0.475, LEVELS[0] + j * 0.116, -0.012),
                yaw=0.173 * cos(6.42 * i + 8.833 * j),
            ):
                towel(
                    ["quilt", "cloth", "wine", "curtain"][(i + j) % 4],
                    0.421,
                    0.117,
                    0.307,
                )
    for i in range(3):
        with assembly((-0.368 + 0.336 * i, LEVELS[1], 0.004), yaw=0.027 * sin(i)):
            packet(14, 0.311, 0.287, 0.369, "canvas")
    for j in range(3):
        with assembly((-0.288 + 0.254 * j, LEVELS[2], 0.063), yaw=0.145 * j):
            packet(13, 0.212, 0.237, 0.232)
    for i in range(2):
        h = LEVELS[3]
        for j in range(3):
            with assembly(
                (-0.317 + i * 0.183, h + j * 0.138, 0.117),
                yaw=0.312 * sin(j + i * 2.411),
            ):
                tin(1, 0.083, 0.138)
    for i in range(3):
        with assembly(
            (0.136 + i * 0.132, LEVELS[3], 0.094 * sin(i * 2.19)), yaw=0.117 * sin(i)
        ):
            bottle("bottle", 13, i == 1)
    with assembly((-0.301, LEVELS[4], 0.017), yaw=-0.321):
        box("jade", (0.0, 0.082, 0.0), (0.381, 0.176, 0.197), 0.023)
        box("milk", (0.0, 0.089, 0.101), (0.121, 0.042, 0.008), 0.001)
        box("milk", (0.0, 0.089, 0.102), (0.042, 0.122, 0.008), 0.001)
        for x in [-0.069, 0.069]:
            tube("ink", (x, 0.153, 0), (x, 0.226, 0), 0.01, n=8)
        tube("ink", (-0.077, 0.226, 0), (0.077, 0.226, 0), 0.012, n=8)
    save("linen")


def gearbox():
    # Machined spares are the right side up, with actual bores through
    # the pulleys. The broken teeth and missing bearings face the aisle.
    for x in (-0.27, 0.232):
        with assembly((x, LEVELS[0] + 0.18, 0.0), yaw=x * 0.439):
            turned(
                "rubber",
                [
                    (-0.106, 0.104),
                    (-0.12, 0.133),
                    (-0.103, 0.172),
                    (-0.08, 0.18),
                    (0.108, 0.18),
                    (0.123, 0.152),
                    (0.115, 0.104),
                ],
                24,
            )
            turned(
                "iron",
                [(-0.1, 0.086), (-0.099, 0.118), (0.105, 0.118), (0.11, 0.084)],
                20,
            )
            for i in range(8):
                with assembly((0, 0, 0), roll=i * tau / 8):
                    box("marine", (0, 0.064, 0.036), (0.032, 0.074, 0.059), 0.006)
            tube("zinc", (0, 0, -0.153), (0, 0, 0.141), 0.047)
            bolts(0, 0, 0.131, 0.029, 5, 0.008, 0.019)
    for i in range(3):
        with assembly((-0.334 + 0.314 * i, LEVELS[1], 0.022), yaw=0.147 * i):
            for j in range(2 + i):
                with assembly((0, 0.092 * j, 0), yaw=0.214 * j, tilt=-pi * 0.5):
                    turned(
                        "frame",
                        [
                            (-0.001, 0.062),
                            (0.015, 0.126),
                            (0.077, 0.132),
                            (0.088, 0.062),
                        ],
                        27,
                    )
                    for k in range(17):
                        if j == i and k in (2, 3):
                            continue
                        with assembly((0, 0.0, 0), roll=tau * k / 17):
                            box("iron", (0, 0.138, 0.044), (0.021, 0.036, 0.057), 0.004)
                    turned(
                        "brass",
                        [(0.0, 0.051), (0.0, 0.064), (0.091, 0.064), (0.091, 0.049)],
                        18,
                    )
    for i in range(3):
        with assembly(
            (-0.343 + 0.224 * i, LEVELS[2], 0.023), yaw=0.163 * sin(i * 2.001)
        ):
            for j in range(2 if i else 1):
                with assembly((0, j * 0.211, 0), yaw=0.053 * j):
                    tin(15, 0.093, 0.21)
    for i in range(2):
        x = 0.293 + 0.131 * i
        for j in (-1, 1):
            with assembly((x, LEVELS[2], j * 0.081)):
                vessel(
                    "zinc",
                    [
                        (0, 0.043),
                        (0.078, 0.039),
                        (0.092, 0.058),
                        (0.25, 0.051),
                        (0.265, 0.041),
                        (0.41, 0.021),
                    ],
                    16,
                )
                for y in (0.12, 0.214, 0.23, 0.292):
                    tube(
                        "ink",
                        (0, y, 0),
                        (0, y + 0.012, 0),
                        0.057 if y < 0.254 else 0.038,
                        n=12,
                    )
    for i in range(3):
        with assembly((-0.334 + i * 0.321, LEVELS[3], 0.0), yaw=0.117 * sin(i)):
            box(
                "jade" if i != 1 else "stripe",
                (0, 0.157, 0.0),
                (0.274, 0.311, 0.294),
                0.026,
            )
            box("brass", (-0.094, 0.31, 0.063), (0.071, 0.058, 0.082), 0.009)
            box_label(15 if i!=1 else 14,-.038,.203,.148,.108,.107)
            for y in (.042,.068):
                box("brass",(0,y,.146),(.19,.009,.012),.002)
            for dx in (-0.086, 0.086):
                tube("iron", (dx, 0.303, -0.061), (dx, 0.37, -0.061), 0.016, n=9)
            tube("ink", (-0.101, 0.37, -0.061), (0.101, 0.37, -0.061), 0.017, n=9)
    with assembly((-0.218, LEVELS[4], 0.027), yaw=0.061):
        towel("curtain", 0.488, 0.255, 0.369)
    with assembly((0.259, LEVELS[4], -0.018), yaw=-0.081):
        packet(10, 0.352, 0.34, 0.33, "plank")
    save("spare_parts")


if __name__ == "__main__":
    market()
    gearbox()
    relief()
