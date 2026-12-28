"""Weathered civil engineering, transport and coastal relics. Y up, metres."""

from itertools import pairwise
from math import cos, pi, sin, sqrt, tau
from pathlib import Path
from random import Random

from convoy import tanker, torn_trailer
from harbour import coaster, impeller, quay
from mesh_parts import (
    architectural_collision,
    assembly,
    beam,
    bmesh,
    box,
    palette,
    panel,
    point,
    save_static,
    solid,
    tube,
)

out = Path(__file__).resolve().parents[1] / "godot/assets/lado"
out.mkdir(exist_ok=True)
rng = Random(30419)
architectural_collision()
palette(
    chipped="e7ded0",
    cement="bfb5a6",
    asphalt="dad5bb",
    spall="847c72",
    rebar="8f573c",
    frame="704639",
    rust="c97037",
    oxide="d17655",
    oxidized="754933",
    milk="e4dad1",
    marine="397c78",
    hazard="f1a837",
    rubber="302928",
    iron="565355",
    zinc="a9b1ae",
    roof="beaa99",
    teal="4b9690",
    glass="283942",
    gold="cea864",
    stripe="c23020",
    ink="252728",
    timber="94765b",
    light="fff1ce",
    redlight="ff3218",
    moss="737650",
    boards="bea171",
    slab="b9b3a2",
)


def save(name):
    save_static(name, out)


def wire(points, r=0.027, mat="ink"):
    for a, b in pairwise(points):
        tube(mat, a, b, r, n=7)


def sag(a, b, s, mat="ink", r=0.032):
    points = []
    for i in range(13):
        t = i / 12
        points.append(
            (
                a[0] * (1 - t) + b[0] * t,
                a[1] * (1 - t) + b[1] * t - 4 * s * t * (1 - t),
                a[2] * (1 - t) + b[2] * t,
            )
        )
    wire(points, r, mat)


def rail(x0, x1, y, z, mat="iron", count=5, high=1.16):
    for i in range(count + 1):
        x = x0 + (x1 - x0) * i / count
        tube(mat, (x, y, z), (x, y + high, z), 0.038, n=8)
    for h in [0.48, high]:
        tube(mat, (x0, y + h, z), (x1, y + h, z), 0.033, n=8)


def tyre(x, y, z, r, width, mat="rubber"):
    tube(mat, (x, y, z - width * 0.5), (x, y, z + width * 0.5), r, n=24, bevel=0.035)
    for side in [-1, 1]:
        outer = z + side * width * 0.5
        tube("frame", (x, y, outer), (x, y, outer + side * 0.038), r * 0.66, n=24)
        tube("iron", (x, y, outer), (x, y, outer + side * 0.055), r * 0.52, n=16)
        tube("zinc", (x, y, outer), (x, y, outer + side * 0.086), r * 0.188, n=8)


def coach():
    box("frame", (0, 0.51, 0), (9.65, 0.211, 2.138), 0.08)
    for x in [-3.05, 3.17]:
        for s in [-1, 1]:
            tyre(x, 0.504, s * 1.034, 0.509, 0.354)
    box("marine", (0, 1.307, 0), (9.811, 1.077, 2.433), 0.118)
    box("milk", (0, 1.743, 0), (9.854, 0.337, 2.46), 0.059)
    box("teal", (0, 3.084, 0), (9.917, 0.278, 2.548), 0.109)
    box("rust", (-1.924, 3.251, 0), (2.47, 0.242, 1.811), 0.074)
    for i in range(10):
        box("ink", (-2.885 + i * 0.221, 3.361, 0), (0.133, 0.026, 1.437), 0)
    for s in [-1, 1]:
        for k in range(10):
            x = -4.76 + 1.056 * k
            box("milk", (x, 2.407, 1.156 * s), (0.141, 1.175, 0.111))
            if k < 9 and k not in [1, 5, 6]:
                box("glass", (x + 0.525, 2.427, s * 1.155), (0.966, 1.092, 0.048))
                box("iron", (x + 0.525, 2.753, s * 1.19), (0.966, 0.047, 0.039))
        for k in range(5):
            box("frame", (-4.59, 1.021 + k * 0.087, s * 1.222), (0.562, 0.036, 0.033))
        box("hazard", (0, 1.404, s * 1.219), (9.65, 0.108, 0.035))
        box("oxide", (1.785, 1.05, s * 1.233), (1.482, 0.454, 0.05), roll=0.04)
        box("zinc", (s * 4.912, 0.784, 0), (0.174, 0.251, 2.505))
        for i in [-1, 1]:
            box("ink", (s * 4.891, 1.196, i * 0.877), (0.098, 0.253, 0.493))
            tube(
                "gold", (s * 4.91, 1.21, i * 0.874), (s * 4.952, 1.21, i * 0.874), 0.102
            )
    for i in range(6):
        for side in [-1, 1]:
            box(
                "timber",
                (-3.951 + i * 1.228, 2.114, side * 0.715),
                (0.201, 0.749, 0.721),
                tilt=0.07,
            )
    box("glass", (4.782, 2.358, 0), (0.073, 1.244, 2.252), roll=0.115)
    box("milk", (4.826, 2.358, 0), (0.093, 1.244, 0.071), roll=0.115)


def pier(x, h, broken=False):
    box("spall", (x, -1.57, 0), (5.1, 5.15, 10.43), 0.21)
    for side in [-1, 1]:
        z = side * 2.794
        end = h - 0.59 - (2.14 if broken and side > 0 else 0)
        box("cement", (x, (end + 0.51) / 2, z), (1.916, end - 0.51, 2.11), 0.092)
        for y in [1.735, 2.219]:
            box("spall", (x, y, z), (1.96, 0.21, 2.165))
        if broken:
            for _ in range(9):
                px, pz = x + rng.uniform(-0.82, 0.82), z + rng.uniform(-0.83, 0.83)
                tube(
                    "rebar",
                    (px, end - 0.41, pz),
                    (
                        px + rng.uniform(-0.47, 0.47),
                        end + rng.uniform(0.56, 2.01),
                        pz + 0.16,
                    ),
                    0.049,
                    n=6,
                )
        else:
            beam("cement", (x, h - 3.63), (x + side * 2.302, h - 1.139), 0.93, 1.454, z)
            beam("cement", (x, h - 3.63), (x - side * 2.302, h - 1.139), 0.93, 1.454, z)
    if not broken:
        box("chipped", (x, h - 1.224, 0), (6.06, 0.892, 10.555), 0.036)
        for zz in [-3.701, -1.245, 1.245, 3.701]:
            box("iron", (x, h - 0.589, zz), (1.104, 0.521, 0.942))


def viaduct():
    for x in [-86, -65, -44, -23]:
        pier(x, 12.35)
    pier(-0.77, 8.65, True)
    pier(20.8, 6.38, True)
    # Part of the old span still carries a battered coach.
    box("chipped", (-54.937, 12.976, 0), (89.852, 0.847, 10.22), 0.076)
    box("asphalt", (-55.065, 13.466, 0), (89.845, 0.181, 9.81))
    for idx in range(17):
        box("milk", (-97.125 + idx * 5.082, 13.562, 0), (2.421, 0.013, 0.192), 0)
    for z in [-3.701, -1.245, 1.245, 3.701]:
        for y in [11.969, 12.614]:
            box("frame", (-54.927, y, z), (89.962, 0.124, 0.716))
        box("oxide", (-54.927, 12.246, z), (89.812, 0.723, 0.255))
    for s in [-1, 1]:
        z = 4.815 * s
        for i in range(26):
            x = -98.207 + 3.435 * i
            if i in [6, 7, 21, 24] and s > 0:
                continue
            box("cement", (x, 13.873, z), (3.382, 0.76, 0.421), 0.043)
            for h in [14.35, 14.711]:
                tube("rust", (x - 1.718, h, z), (x + 1.718, h, z), 0.067, n=9)
            tube("frame", (x - 1.24, 14.19, z), (x - 1.24, 14.77, z), 0.058, n=8)
        # Riveted through truss with an interrupted top chord.
        for a, b in [(-86, -44), (-44, -23)]:
            pieces = 8 if a == -86 else 4
            for i in range(pieces):
                u = i / pieces
                v = (i + 1) / pieces
                x0, x1 = a + (b - a) * u, a + (b - a) * v
                y0 = 14.431 + sin(pi * u) ** 0.685 * 8.151
                y1 = 14.431 + sin(pi * v) ** 0.685 * 8.151
                beam("oxide", (x0, y0), (x1, y1), 0.648, 0.482, z)
                beam("frame", (x0, 13.293), (x0, y0), 0.348, 0.544, z)
                beam(
                    "rust",
                    (x0, 13.332 if i % 2 == 0 else y0),
                    (x1, y1 if i % 2 == 0 else 13.332),
                    0.271,
                    0.308,
                    z,
                )
                if i > 0:
                    box("oxide", (x0, y0, z), (1.006, 0.843, 0.572))
                    for dx in [-0.356, 0.356]:
                        for dy in [-0.277, 0.277]:
                            tube(
                                "iron",
                                (x0 + dx, y0 + dy, z + 0.26),
                                (x0 + dx, y0 + dy, z + 0.319),
                                0.057,
                                n=8,
                            )
        for x in [-92.722, -62.46, -28.582, -14.88]:
            lean = 0.393 if x > -20 else 0.045
            wire(
                [
                    (x, 13.41, z),
                    (x + lean * 1.2, 18.695, z),
                    (x + lean * 1.61, 19.51, z - s * 0.489),
                    (x + lean * 2.406, 19.93, z - s * 1.398),
                ],
                0.094,
                "iron",
            )
            box(
                "iron",
                (x + lean * 2.406, 19.958, z - s * 1.879),
                (0.446, 0.236, 1.452),
                0.034,
                tilt=s * 0.106,
            )
    # Crumbling deck and exposed dowels.
    panel(
        "chipped",
        [
            (-11.036, 12.574),
            (-8.36, 12.322),
            (-7.06, 13.486),
            (-8.72, 13.155),
            (-7.96, 13.397),
            (-11.036, 13.396),
        ],
        0,
        10.067,
    )
    for k in range(25):
        z = (k - 12) * 0.392
        wire(
            [
                (-9.25, 12.916, z),
                (-6.51, 12.911, z),
                (
                    -5.4 + rng.uniform(-0.3, 1.621),
                    rng.uniform(11.37, 13.916),
                    z - 0.257,
                ),
            ],
            0.04,
            "rebar",
        )
    with assembly((-11.38, 12.631, 0), tilt=0.063, roll=-0.898):
        box("spall", (9.93, -0.302, 0), (19.86, 0.764, 9.684), 0.053)
        box("asphalt", (9.93, 0.107, 0), (19.86, 0.087, 9.52))
        for s in [-1, 1]:
            box("frame", (9.93, -0.82, s * 3.762), (19.86, 0.415, 0.557))
            rail(0, 19.76, 0.126, s * 4.443, "oxide", 10)
    sag((-14.48, 14.457, 4.942), (-0.22, 6.44, 2.98), 3.24, "rubber", 0.063)
    with assembly((-20.46, 13.565, 1.61), yaw=-0.327, roll=-0.009):
        coach()
    save("causeway")


viaduct()


def cooling_cell(x, z, h, r, damage):
    # A double skinned hyperboloid with a sheared segment and exposed cages.
    bm = bmesh.new()
    rings = []
    rows = 26
    segments = 88
    caps = []
    for j in range(segments):
        a = j * tau / segments
        gap = max(0, 1 - abs(a - 1.81) / 0.899)
        top = rows
        if gap > 0 and damage:
            top -= int((gap**0.66) * rows * damage * rng.uniform(0.71, 1.06))
        caps.append(top)
        col = []
        for i in range(rows + 1):
            t = i / rows
            radius = r * sqrt(0.344 + 1.22 * (t - 0.735) ** 2)
            y = h * (0.092 + 0.908 * t)
            col.append(
                [
                    bm.verts.new(
                        point((x + (radius - d) * cos(a), y, z + (radius - d) * sin(a)))
                    )
                    for d in [0, 0.41]
                ]
            )
        rings.append(col)
        if damage and top != rows:
            y = h * (0.092 + 0.908 * top / rows)
            rr = r * sqrt(0.344 + 1.22 * (top / rows - 0.735) ** 2)
            xx, zz = x + rr * cos(a), z + rr * sin(a)
            tube(
                "frame",
                (xx, y - 0.31, zz),
                (
                    xx + rng.uniform(-0.65, 0.93),
                    y + rng.uniform(1.22, 3.05),
                    zz + 0.495,
                ),
                0.075,
                n=5,
            )
    for i in range(segments):
        j = (i + 1) % segments
        lim = min(caps[i], caps[j])
        old = min(caps[i - 1], caps[i])
        a, b = rings[i], rings[j]
        for k in range(lim):
            for s in [0, 1]:
                bm.faces.new((a[k][s], b[k][s], b[k + 1][s], a[k + 1][s]))
        for k in range(min(old, lim), max(old, lim)):
            bm.faces.new((a[k][0], a[k + 1][0], a[k + 1][1], a[k][1]))
        for k in [0, lim]:
            bm.faces.new((a[k][0], b[k][0], b[k][1], a[k][1]))
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    solid(bm, "cement", 0)
    for i in range(44):
        a = tau * i / 44
        x0, z0 = x + r * 1.033 * cos(a), z + r * 1.033 * sin(a)
        for s in [-1, 1]:
            b = a + s * 0.136
            tube(
                "spall",
                (x0, -0.36, z0),
                (x + r * 0.986 * cos(b), h * 0.096, z + r * 0.986 * sin(b)),
                0.402,
                0.344,
                n=7,
            )
    for frac in [0.092, 0.105, 0.958, 0.971, 0.991, 1.0]:
        rr = r * sqrt(0.344 + 1.22 * ((frac - 0.092) / 0.908 - 0.735) ** 2) + 0.033
        for i in range(segments):
            j = (i + 1) % segments
            if min(caps[i], caps[j]) / rows * 0.908 + 0.092 < frac:
                continue
            a, b = i * tau / segments, (i + 1) * tau / segments
            tube(
                "oxide" if frac > 0.95 else "spall",
                (x + cos(a) * rr, h * frac, z + sin(a) * rr),
                (x + cos(b) * rr, h * frac, z + sin(b) * rr),
                0.394 if frac in [0.092, 1.0] else 0.248,
                n=7,
            )


def turbine_works():
    cooling_cell(-21, -12, 55, 19.5, 0.58)
    cooling_cell(23, -33, 46, 16.4, 0)
    # Furnace stack, safety paint, service hoops and suspended flue pipes.
    for x, z, h in [(9, 4, 56.23), (17, 4, 64.7)]:
        tube("spall", (x, -4, z), (x, 1.5, z), 3.66, n=24)
        for j in range(11):
            y = h / 11
            tube(
                "milk" if j % 2 else "oxide",
                (x, y * j, z),
                (x, y * (j + 1), z),
                2.24 - j * 0.126,
                2.24 - (j + 1) * 0.126,
                n=28,
            )
        for k in [3, 7, 10]:
            y = h * k / 11
            r = 2.24 - k * 0.126 + 0.637
            tube("frame", (x, y, z), (x, y + 0.21, z), r, n=24)
            for i in range(12):
                a, b = i * tau / 12, (i + 1) * tau / 12
                wire(
                    [
                        (x + r * cos(a), y, z + r * sin(a)),
                        (x + r * cos(a), y + 1.18, z + r * sin(a)),
                        (x + r * cos(b), y + 1.18, z + r * sin(b)),
                    ],
                    0.042,
                    "rust",
                )
        tube("redlight", (x, h, z), (x, h + 0.416, z), 0.273)
    for j in range(9):
        x = -45 + j * 9.521
        for z in [14, 22]:
            box("cement", (x, 4.062, z), (0.68, 15.591, 0.83))
        box("frame", (x, 11.494, 18), (0.63, 0.593, 8.544))
        for z in [15.5,18.57,20.89]:
            box("iron",(x,11.859,z),(.825,.317,1.564))
        for sign in [-1,1]:
            tube("rust",(x,8.014,18+4*sign),(x,11.417,18+.417*sign),.132,n=8)
        if j in [2, 6]:
            continue
        for z in [15.5, 18.57, 20.89]:
            tube("oxide", (x, 12.81, z), (x + 9.549, 12.81, z), 0.932, n=12)
            for dx in [1.2, 4.22, 8.69]:
                tube("iron", (x + dx, 12.81, z), (x + dx + 0.16, 12.81, z), 1.038, n=12)
    # The southern ends turn down into the old return mains. Complete the
    # empty supports at every break with dark open flange faces.
    for z in [15.5,18.57,20.89]:
        for j in [2,3,6,7]:
            x=-45+j*9.521
            d=1 if j in [2,6] else -1
            tube("iron",(x-.141*d,12.81,z),(x+.101*d,12.81,z),1.092,n=20)
            tube("ink",(x+.101*d,12.81,z),(x+.113*d,12.81,z),.824,n=20)
        x=-45+9*9.521
        points=[(x+1.837*sin(i*pi/16),10.973+1.837*cos(i*pi/16),z) for i in range(9)]
        for a,b in pairwise(points):tube("oxide",a,b,.947,n=14)
        x+=1.837
        tube("oxide",(x,-1.,z),(x,11.034,z),.941,n=12)
        for y in [.836,3.321,6.431,9.821]:
            tube("iron",(x,y,z),(x,y+.267,z),1.053,n=14)
        tube("cement",(x,-1.,z),(x,.756,z),1.313,n=16)
    # A dry debris basin is visible between the splayed legs.
    for x,z,r in [(-21,-12,19.5),(23,-33,16.4)]:
        tube("spall",(x,-.781,z),(x,.148,z),r*.969,n=46)
        for i in range(44):
            if i in [5,18,24,40]:continue
            u=cos((i+.5)*tau/44)*r*.927
            v=sin((i+.5)*tau/44)*r*.927
            box("chipped",(x+u,.413,z+v),(r*.136,.664,.421),yaw=pi/2-(i+.5)*tau/44)
        for k in range(3):
            a=tau*k/3
            u,v=cos(a)*r*.49,sin(a)*r*.49
            tube("oxide",(x+u,.04,z+v),(x+u,2.673,z+v),.513,n=16)
            tube("ink",(x+u,2.641,z+v),(x+u,2.78,z+v),.594,n=16)
            tube("rust",(x+u,2.465,z+v),(x,2.465,z),.33,n=14)
        tube("rust",(x,.137,z),(x,5.12,z),.879,n=18)
    save("works")


turbine_works()

coaster()
save("coaster")

quay()
save("quay")
impeller()
save("impeller")


tanker()
save("dry_tanker")
torn_trailer()
save("gun_trailer")
