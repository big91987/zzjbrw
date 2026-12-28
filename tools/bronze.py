"""A bronze lamp bearer for the guild, cast from the project's dressed miner.

Bake a pose from the same rest skeleton, clothes and skin weights used in
the pit. The result is static and costs no runtime skinning or animation.
"""

import json
from math import cos, sin, pi, tau

import numpy as np

import mesh_parts as parts
from architecture import pipe
from caravan import turned as bowl
from mesh_parts import assembly, box, tube, turned, plate, panel
from refuge import helmet
from resident_mesh import PEOPLE, align, rotation, unit
from town_materials import save


def miner():
    home = PEOPLE / "residents"
    data = json.loads((home / "collier.gltf").read_text())
    blob = (home / data["buffers"][0]["uri"]).read_bytes()

    def values(index):
        item = data["accessors"][index]
        view = data["bufferViews"][item["bufferView"]]
        start = view.get("byteOffset", 0) + item.get("byteOffset", 0)
        dtype = {5123: "<u2", 5126: "<f4"}[item["componentType"]]
        return np.frombuffer(
            blob[start : start + view["byteLength"]], dtype=dtype
        ).reshape(item["count"], -1)

    skin = data["skins"][0]
    bones = [data["nodes"][i] for i in skin["joints"]]
    inverse = values(skin["inverseBindMatrices"]).reshape(-1, 4, 4).transpose(0, 2, 1)
    return (
        bones,
        np.linalg.inv(inverse).astype(float),
        data["meshes"][0]["primitives"],
        values,
    )


def pose(bones, frame, clip, step):
    rotations = json.loads((PEOPLE / "anim_men.json").read_text())[clip]["bones"]

    def joint(i, parent):
        bone = bones[i]
        local = np.eye(4)
        track = rotations.get(bone["name"])
        local[:3, :3] = rotation(
            track[step % len(track)] if track else bone["rotation"]
        )
        local[:3, 3] = bone["translation"]
        frame[i] = parent @ local
        for child in bone.get("children", []):
            joint(child, frame[i])

    joint(0, np.eye(4))


def bend(frame, rest, first, goal, pole, grip):
    # Bend each joint in the prescribed plane, preserving both limb lengths.
    upper, lower = np.diff(rest[first : first + 3, :3, 3], axis=0)
    l1, l2 = np.linalg.norm(upper), np.linalg.norm(lower)
    root = frame[first, :3, 3]
    axis = unit(goal - root)
    distance = np.linalg.norm(goal - root)
    if not abs(l1 - l2) < distance < l1 + l2:
        raise ValueError((first, distance, l1 + l2))
    back = unit(pole - axis * (axis @ pole))
    along = (distance * distance + l1 * l1 - l2 * l2) / (2.0 * distance)
    middle = root + axis * along + back * (l1 * l1 - along * along) ** 0.5
    frame[first + 1, :3, 3] = middle
    frame[first + 2, :3, 3] = goal
    for k, src, dst in [
        (first, upper, middle - root),
        (first + 1, lower, goal - middle),
    ]:
        frame[k, :3, :3] = align(src, dst) @ rest[k, :3, :3]
    frame[first + 2, :3, :3] = grip @ rest[first + 2, :3, :3]


# In skeleton coordinates, the miner faces +Z. The upper boot is braced
# against the join between two sections of severed track.
HOLD = np.array([0.433, 1.539, 0.429])
PICK = np.array([-0.394, 0.924, 0.129])
BOOT = 0.257


def figure():
    bones, rest, primitives, read = miner()
    frame = rest.copy()
    pose(bones, frame, "Idle_Loop", 0)
    frame[1:, 1, 3] -= 0.078
    for k, side, goal in [(8, 1, HOLD), (15, -1, PICK)]:
        tool_hand = np.array([[0.0, side, 0.0], [0.0, 0.0, 1.0], [side, 0.0, 0.0]])
        bend(frame, rest, k, goal, np.array([side * 0.57, -0.746, -0.58]), tool_hand)
    for k, side, goal in [
        (11, 1, [0.204, 0.072 + BOOT, 0.281]),
        (18, -1, [-0.216, 0.072, -0.226]),
    ]:
        a = side * 0.19
        orientation = np.array(
            [[cos(a), 0.0, sin(a)], [0.0, 1.0, 0.0], [-sin(a), 0.0, cos(a)]]
        )
        bend(
            frame,
            rest,
            k,
            np.array(goal),
            np.array([side * 0.124, 0.0, 1.0]),
            orientation,
        )
    turn = align([0.0, 0.0, 1.0], [0.28, 0.183, 1.0])
    frame[6, :3, :3] = turn @ rest[6, :3, :3]
    # A single material, welded along the old clothing UV seams.
    skin = frame @ np.linalg.inv(rest)
    bm = parts.bmesh.new()
    for prim in primitives:
        attr = prim["attributes"]
        source = read(attr["POSITION"])
        weight = read(attr["WEIGHTS_0"])
        joints = read(attr["JOINTS_0"])
        transform = (skin[joints] * weight[..., None, None]).sum(1)
        points = (transform[:, :3, :3] @ source[..., None])[:, :, 0] + transform[
            :, :3, 3
        ]
        if prim["material"] == 0:
            for k, side, wrist in [(10, 1, HOLD), (17, -1, PICK)]:
                # Curl the four fingers around the shaft. The thumb crosses
                # over the opposite side, in front of the forefinger.
                hand = np.any((joints == k) & (weight > 0.874), axis=1)
                forward = points[hand, 2] - wrist[2]
                arc = np.clip((forward - 0.066) / 0.031, 0.0, 3.446)
                arc[points[hand, 1] > wrist[1] + 0.032] *= 0.66
                radius = 0.032 + (points[hand, 0] - wrist[0]) * side * 0.57
                points[hand, 0] += side * radius * (np.cos(arc) - 1.0)
                points[hand, 2] = (
                    wrist[2] + np.minimum(forward, 0.066) + radius * np.sin(arc)
                )
        verts = [bm.verts.new(parts.point(p)) for p in points]
        for a, b, c in read(prim["indices"]).reshape(-1, 3):
            if a != b and b != c and a != c:
                bm.faces.new([verts[a], verts[b], verts[c]])
    parts.bmesh.ops.remove_doubles(bm, verts=list(bm.verts), dist=0.000036)
    for f in bm.faces:
        f.smooth = True
    bm.normal_update()
    parts.solid(bm, "bronze", 0, False)


def lamp():
    # Salvaged colliery safety light, carried clear of the face. The vertical
    # handle passes between the bent fingers, above a wire gauze chimney.
    tube("bronze", (0, -0.112, 0), (0, 0.094, 0), 0.016, 0.017)
    tube("bronze", (0, 0.084, 0), (0, 0.122, 0), 0.024, 0.027)
    for side in [-1, 1]:
        pipe(
            [
                (0, -0.063, 0),
                (side * 0.081, -0.106, 0),
                (side * 0.101, -0.137, 0),
                (side * 0.103, -0.252, 0),
                (side * 0.082, -0.265, 0),
            ],
            0.008,
            "bronze",
        )
    bowl(
        "bronze",
        [
            (-0.469, 0.063),
            (-0.458, 0.087),
            (-0.441, 0.088),
            (-0.434, 0.084),
            (-0.419, 0.081),
            (-0.393, 0.076),
            (-0.382, 0.088),
            (-0.37, 0.083),
        ],
        32,
    )
    bowl(
        "light",
        [(-0.375, 0.056), (-0.364, 0.063), (-0.265, 0.063), (-0.235, 0.041)],
        26,
    )
    bowl(
        "bronze",
        [
            (-0.256, 0.081),
            (-0.238, 0.081),
            (-0.226, 0.064),
            (-0.177, 0.064),
            (-0.153, 0.059),
            (-0.147, 0.026),
            (-0.125, 0.021),
        ],
        28,
    )
    for i in range(12):
        x, z = 0.072 * cos(i * tau / 12), 0.072 * sin(i * tau / 12)
        if not i % 2:
            tube("bronze", (x, -0.389, z), (x, -0.232, z), 0.006, n=8)
        tube(
            "bronze",
            (x * 0.931, -0.232, z * 0.931),
            (x * 0.931, -0.171, z * 0.931),
            0.0035,
            n=6,
        )


def pickaxe():
    tube("bronze", (0, -0.879, 0), (0, 0.119, 0), 0.028, 0.021, n=16)
    for j in range(4):
        tube("bronze", (0, -0.629 - j * 0.026, 0), (0, -0.613 - j * 0.026, 0), 0.031)
    tube("bronze", (0, -0.912, 0), (0, -0.826, 0), 0.052, 0.05, n=16)
    panel(
        "bronze",
        [
            (-0.293, -0.973),
            (-0.161, -0.913),
            (-0.065, -0.904),
            (0.022, -0.9),
            (0.195, -0.931),
            (0.277, -0.936),
            (0.287, -0.894),
            (0.071, -0.835),
            (-0.069, -0.831),
            (-0.193, -0.876),
        ],
        0,
        0.052,
    )


SOLE = 0.962


def pedestal():
    # Interrupted railheads set in rough masonry. Fasteners and bronze
    # laurel branches have been polished unevenly by passing hands.
    plate(
        "slate",
        [(-0.213, 1.217, -1.019, 1.019, 0.338), (0.176, 1.217, -1.019, 1.019, 0.338)],
        0.034,
    )
    plate(
        "chipped",
        [(0.176, 1.018, -0.853, 0.853, 0.206), (0.306, 1.018, -0.853, 0.853, 0.206)],
        0.029,
    )
    plate(
        "slab",
        [(0.304, 0.894, -0.729, 0.729, 0.157), (0.822, 0.839, -0.707, 0.707, 0.117)],
        0.019,
    )
    plate(
        "bronze",
        [(0.811, 0.869, -0.735, 0.735, 0.117), (0.858, 0.91, -0.777, 0.777, 0.14)],
        0.012,
    )
    plate(
        "slate",
        [(0.857, 0.934, -0.789, 0.789, 0.132), (0.934, 0.934, -0.789, 0.789, 0.132)],
        0.016,
    )
    plate(
        "bronze",
        [(0.933, 0.779, -0.634, 0.64, 0.171), (SOLE, 0.769, -0.624, 0.63, 0.171)],
        0.011,
    )
    # Sleeper and old fishplates, under the raised foot.
    box("bronze", (0.179, SOLE + 0.047, 0.329), (0.767, 0.102, 0.391), 0.016)
    for z in (0.262, 0.419):
        for height, w, g in [
            (0.104, 0.119, 0.023),
            (0.174, 0.027, 0.129),
            (0.238, 0.072, 0.029),
        ]:
            box("bronze", (0.163, SOLE + height, z), (0.678, g, w), 0.006)
        for x in (-0.079, 0.438):
            tube(
                "bronze",
                (x, SOLE + 0.174, z - 0.061),
                (x, SOLE + 0.174, z + 0.064),
                0.018,
                n=6,
            )
    # A pierced wheel and sun device, matching the pennants over the arch.
    with assembly((0, 0.551, 0.73), tilt=-0.044):
        box("bronze", (0, 0, 0), (1.199, 0.369, 0.047), 0.017)
        turned(
            "brass",
            [
                (0.023, 0.126),
                (0.024, 0.162),
                (0.041, 0.161),
                (0.044, 0.142),
                (0.047, 0.127),
            ],
            36,
        )
        tube("brass", (0, 0, 0.026), (0, 0, 0.061), 0.064, 0.049, n=20)
        for i in range(8):
            a = tau * i / 8
            tube(
                "brass", (0, 0, 0.04), (0.136 * cos(a), 0.136 * sin(a), 0.04), 0.01, n=8
            )
        for side in (-1, 1):
            for i in range(4):
                z = 0.037 + i * 0.002
                tube(
                    "brass",
                    (0.139 * side, 0.082 - 0.048 * i, z),
                    (side * (0.442 - 0.036 * i), 0.124 - 0.047 * i, z),
                    0.018,
                    0.004,
                    n=8,
                )
            for y in (-0.134, 0.134):
                tube(
                    "brass",
                    (0.539 * side, y, 0.022),
                    (0.539 * side, y, 0.042),
                    0.016,
                    n=8,
                )
    for i, (x, paint, angle) in enumerate(
        [(-0.63, "hazard", 0.37), (-0.268, "teal", -0.27), (0.132, "milk", 0.12)]
    ):
        with assembly((x, 0.329, 0.739), yaw=angle, tilt=0.104):
            helmet(paint)
    for x in (0.43, 0.56, 0.699):
        y = 0.322 + 0.061 * sin(x * 26)
        tube("milk", (x, 0.292, 0.795), (x, y + 0.107, 0.795), 0.049, n=12)
        tube("light", (x, y + 0.107, 0.795), (x, y + 0.155, 0.795), 0.013, 0.002, n=7)


def memorial():
    pedestal()
    with assembly((0, SOLE, 0)):
        figure()
        with assembly(HOLD + [-0.033, 0, 0.077], yaw=0.214):
            lamp()
        with assembly(PICK + [0.032, 0.023, 0.076], yaw=-1.242, roll=-0.077):
            pickaxe()
    save("lamp_bearer")


if __name__ == "__main__":
    memorial()
