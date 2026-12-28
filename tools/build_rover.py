"""Build the original tracked scout asset. Python 3.11, bpy 4.3.0, numpy 1.26.
Coordinates in metres in Godot axes. Each moving assembly has its own local origin.
"""

from pathlib import Path

from coachwork import lamp_glass
from scout_fittings import cooling_deck, locker, reservoir, skirt_fasteners, stern, turret_seams
from math import pi
from tank_equipment import crew_steps, cut_roof, cupola, hatch, heavy_guns, smoke_bank, recovery_kit, secondary, turret_steps, turretrack
from mesh_parts import bake_rubbing, box, bpy, cos, finish, palette, plate, sin, tau, tube

palette(
    paint="99382b",
    oxide="692e27",
    steel="696860",
    iron="393b3a",
    rubber="222322",
    sand="96805a",
    olive="5b5b40",
    trim="d3bc91",
    lens="397481",
    tail="fc3918",
    lamp="fff2b9",
    bore="0e1111",
    wood="925e37",
    copper="a4613b",
    webbing="5d4937",
    coil="5bc3da",
)

# Suspension wheel, outside face at +X. Reused on both tracks.
for x, d, r, mat in [
    (0, 0.41, 0.389, "rubber"),
    (0.18, 0.08, 0.336, "steel"),
    (0.205, 0.05, 0.296, "oxide"),
    (0.23, 0.032, 0.235, "iron"),
    (0.26, 0.07, 0.166, "paint"),
    (0.306, 0.035, 0.092, "steel"),
]:
    tube(mat, (x - d / 2, 0, 0), (x + d / 2, 0, 0), r, n=32, bevel=0.007)
for i in range(8):
    a = tau * i / 8
    for r, s, x, mat in [
        (0.129, 0.019, 0.307, "steel"),
        (0.264, 0.026, 0.234, "rubber"),
    ]:
        tube(
            mat,
            (x - 0.014, r * sin(a), r * cos(a)),
            (x, r * sin(a), r * cos(a)),
            s,
            n=6,
        )
finish("Wheel")
box("steel", (0, 0, 0), (0.596, 0.074, 0.157), 0.008)
for s in [-1, 1]:
    box("rubber", (s * 0.131, -0.045, 0), (0.227, 0.048, 0.112), 0.008)
    tube("iron", (s * 0.18, 0, 0.079), (s * 0.327, 0, 0.079), 0.036, n=8)
    tube("steel", (s * 0.298, 0, 0.079), (s * 0.345, 0, 0.079), 0.021, n=8)
finish("Shoe")

plate(
    "iron",
    [
        (0.28, 1.02, -2.12, 2.19, 0.19),
        (0.91, 1.14, -2.78, 2.58, 0.15),
        (1.28, 1.14, -2.4, 2.6, 0.14),
    ],
    0.046,
)
plate(
    "paint",
    [
        (1.05, 1.61, -2.85, 2.62, 0.26),
        (1.19, 1.62, -2.83, 2.65, 0.24),
        (1.52, 1.36, -1.55, 2.44, 0.28),
    ],
    0.037,
)
plate("oxide", [(1.49, 1.28, -1.54, 2.41, 0.19), (1.56, 1.23, -1.52, 2.4, 0.15)], 0.018)
tube("iron", (0, 1.52, -0.31), (0, 1.69, -0.31), 1.065, n=48, bevel=0.021)
# Engine deck and recessed back panel, louvered radiator, exhaust ends and tow loops
box("iron", (0, 0.885, 2.572), (1.86, 0.69, 0.103), 0.023)
for s in [-1, 1]:
    x = s * 1.32
    box("oxide", (x, 1.129, 0), (0.75, 0.13, 5.46), 0.026)
    for i in range(6):
        z = -2.20 + 0.876 * i
        box("iron", (s * 1.636, 0.98, z), (0.108, 0.462, 0.863), 0.018)
        box(
            "paint" if i % 3 else "oxide",
            (s * 1.697, 0.994, z),
            (0.082, 0.424, 0.84),
            0.022,
        )
        box("steel", (s * 1.71, 1.224, z), (0.091, 0.046, 0.46), 0.009)
        skirt_fasteners(s,z)
    for z in [-2.37, 2.42]:
        box("rubber", (x, 0.913, z * 1.123), (0.653, 0.497, 0.048), 0.013)
        box("steel", (x, 1.12, z * 1.138), (0.66, 0.065, 0.053), 0.01)
        for k in range(5):
            xx = x + 0.12 * (k - 2)
            tube("steel", (xx, 1.12, z * 1.14), (xx, 1.12, z * 1.157), 0.022, n=6)
    # Rear brake lights and wire guards
    box("oxide", (x, 1.283, 2.535), (0.61, 0.204, 0.261), 0.03)
    box("iron", (x, 1.284, 2.674), (0.39, 0.14, 0.055), 0.012)
    for dx in [-0.09, 0.09]:
        tube("steel", (x + dx, 1.287, 2.698), (x + dx, 1.287, 2.71), .059, n=28, bevel=.003)
        lamp_glass("tail", (x + dx, 1.287, 2.71), .052, .013, segments=10)
    for dx in [-0.21, 0, 0.21]:
        tube("steel", (x + dx, 1.203, 2.735), (x + dx, 1.36, 2.735), 0.011, n=8)
    tube("iron", (x, 1.26, -2.47), (x, 1.26, -2.69), 0.108, n=36, bevel=.003)
    tube("steel", (x, 1.26, -2.669), (x, 1.26, -2.699), .113, n=36, bevel=.005)
    tube("rubber", (x, 1.26, -2.696), (x, 1.26, -2.701), .094, n=32)
    lamp_glass("lamp", (x, 1.26, -2.701), .088, .024, pi)
    for i in range(6):
        angle=pi/3*i
        a,b=x+.101*cos(angle),1.26+.101*sin(angle)
        tube("iron",(a,b,-2.698),(a,b,-2.704),.006,n=6)
    for dx in [-0.13, 0.13]:
        tube("steel", (x + dx, 1.13, -2.744), (x + dx, 1.42, -2.744), 0.015, n=8)
    tube("steel", (x - 0.13, 1.42, -2.744), (x + 0.13, 1.42, -2.744), 0.015, n=8)
    reservoir(s)
    cooling_deck(s)
    for k in range(7):
        box(
            "steel",
            (s * 0.313, 0.734 + k * 0.062, 2.642),
            (0.552, 0.028, 0.08),
            0.006,
            0.3,
        )
    x = s * 0.785
    for dx in [-0.067, 0.067]:
        box("steel", (x + dx, 0.579, 2.638), (0.043, 0.12, 0.263), 0.012)
    tube("iron", (x - 0.128, 0.579, 2.75), (x + 0.128, 0.579, 2.75), 0.038)
    for z in [-1.78, -0.93, 0.22, 0.92]:
        locker(s,z)
stern()
recovery_kit()
crew_steps()
finish("Chassis")

# Welded turret with sloping cheek plates, commander's cupola and stowage rack
plate("oxide", [(0, 1.01, -1.04, 0.98, 0.36), (0.195, 1.24, -1.42, 1.171, 0.52)], 0.032)
plate(
    "paint",
    [
        (0.187, 1.24, -1.42, 1.171, 0.52),
        (0.343, 1.23, -1.4, 1.174, 0.5),
        (0.837, 0.977, -0.895, 1.015, 0.358),
    ],
    0.038,
)
cut_roof()
turret_seams()
turret_steps()
for s in [-1, 1]:
    cupola(s)
    smoke_bank(s)
    tube("iron", (s * 0.846, 0.641, 0.81), (s * 0.846, 1.01, 0.81), 0.062)
    tube(
        "steel",
        (s * 0.846, 0.98, 0.81),
        (s * 0.905, 2.81 if s < 0 else 2.16, 0.97),
        0.012,
        0.006,
        n=8,
    )
    box("iron", (s * 0.987, 0.41, 1.232), (0.052, 0.093, 0.713))
    for x in [0.26, 0.58, 0.91]:
        tube("steel", (s * x, 0.258, 1.581), (s * x, 0.764, 1.581), 0.017, n=8)
    for y in [0.256, 0.51, 0.763]:
        tube("steel", (s * 0.986, y, 1.581), (s * 0.986, y, 0.835), 0.017, n=8)
box("iron", (0, 0.246, 1.325), (2.014, 0.052, 0.594))
for y in [0.256, 0.51, 0.763]:
    tube("steel", (-0.99, y, 1.581), (0.99, y, 1.581), 0.021, n=10)
for x in [-0.633, 0.015, 0.624]:
    box("olive", (x, 0.461, 1.339), (0.568, 0.375, 0.415), 0.04)
    box("sand", (x, 0.658, 1.339), (0.577, 0.069, 0.42), 0.013)
    for dx in [-0.18, 0.18]:
        box("iron", (x + dx, 0.49, 1.34), (0.043, 0.421, 0.435), 0.011)
turretrack()
finish("Turret")
hatch(-1)
hatch(1)

heavy_guns()
secondary()
bake_rubbing(.316, smooth_angle=.753)

out = Path(__file__).resolve().parents[1] / "godot/assets/scout.glb"
bpy.ops.export_scene.gltf(
    filepath=str(out),
    export_format="GLB",
    export_animations=False,
    export_yup=True,
    export_vertex_color="ACTIVE",
    export_cameras=False,
)
