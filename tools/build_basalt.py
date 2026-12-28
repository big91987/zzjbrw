"""Jointed sea cliffs. Y up. Each outcrop faces local +Z.

The cooled flow is split into neighbouring convex columns by the bisectors
of its cooling centres. Every column follows the same curve through the
flow. The joints would open into wide gaps if the stones leaned at random.
"""

from math import cos, sin, sqrt, exp, tau
from random import Random

from mesh_parts import bmesh, palette, point, solid
from town_materials import save

palette(basalt="3b4043")


def cell(centre, sites, spacing):
    x, z = centre
    r = spacing * 0.855
    edge = [(-r, -r), (r, -r), (r, r), (-r, r)]
    for u, v in sites:
        dx, dz = u - x, v - z
        spread = dx * dx + dz * dz
        if not spread or spread > 5.0 * spacing**2:
            continue
        result = []
        a = edge[-1]
        for b in edge:
            p = dx * a[0] + dz * a[1] - 0.5 * spread
            q = dx * b[0] + dz * b[1] - 0.5 * spread
            if (p > 0) != (q > 0):
                t = p / (p - q)
                result.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
            if q <= 0:
                result.append(b)
            a = b
        edge = result
    clean = []
    for i, (dx, dz) in enumerate(edge):
        a, b = edge[i - 1]
        if (a - dx) ** 2 + (b - dz) ** 2 > 0.0036:
            clean.append((dx, dz))
    return clean


def rock_face(sites, rng, kind, step, base, ceiling):
    # A tilted seam runs the width of a flow. Fractures cross several
    # stones but never form a straight line the full width of the cliff.
    bm = bmesh.new()
    sign = [1, -1, 1, -1, 1][kind]

    def warped(x, y, z):
        q = max(0, y + 1.0)
        dx = sign * (q * 0.129 + 0.024 * q * q * cos(0.123 * x + 0.76 * kind))
        dz = (0.069 + 0.049 * sin(x * 0.314)) * q + 0.018 * q * q * (kind == 1)
        return point((x + dx, y, z + dz))

    for x, z in sites:
        rim = cell((x, z), sites, step)
        if len(rim) < 3:
            continue
        # A ragged tide shelf stands in front of the jointed faces.
        reach = (
            0.55 + 0.37 * sin(0.282 * x - 1.648 * kind) + 0.09 * cos(0.454 * x - 0.562)
        )
        layer = (-z + 0.76 - 0.297 * sin(0.875 * x)) / step
        rise = max(0.08, min(1.0, (layer - 0.15) * 0.42))
        high = ceiling * (0.273 + 0.781 * reach) * rise
        if kind == 1:
            high += ceiling * 0.267 * exp(-x * x * 0.025) * rise
        elif kind == 2:
            high += 2.218 * exp(-0.077 * (x - 2.4) ** 2 - 0.37 * (z + 2.061) ** 2)
        elif kind == 3:
            high += 3.826 * exp(-0.217 * (x + 2.0) ** 2) * rise
        elif kind == 4:
            high *= 0.682 + 0.337 * cos(x * 0.342 + z * 0.654)
        high += rng.uniform(-0.391, 0.384) * min(1.0, high) + 0.278 * sin(x * 2.913 + z)
        if rng.random() < 0.118:
            high *= rng.uniform(0.47, 0.867)
        high = max(0.204, high)
        cap_x = rng.uniform(-0.232, 0.227)
        cap_z = rng.uniform(-0.21, 0.33)
        cap = []
        for u, v in rim:
            cap.append(high + cap_x * u + cap_z * v + rng.uniform(-0.124, 0.108))
        seams = [(base, 0.948)]
        for fracture in range(1, 1 + int(high / 1.972)):
            y = (
                fracture * 1.972
                + 0.313 * sin(x * 0.731 - z * 0.373)
                + rng.uniform(-0.084, 0.058)
            )
            if min(cap) - y < 0.641:
                continue
            if rng.random() < 0.437 and y < 5.4:
                seams.extend([(y - 0.058, 0.967), (y, 0.876), (y + 0.044, 0.967)])
            elif y > seams[-1][0] + 2.72:
                seams.append((y, 0.974))
        rows = []
        margins = [rng.uniform(0.064, 0.187) for _ in rim]
        chip = [rng.uniform(0.72, 0.935) for _ in rim]
        for y, width in seams + [(None, 0.964), (None, 0.0)]:
            ring = []
            for j, (u, v) in enumerate(rim):
                if y is None:
                    level = cap[j] - (margins[j] if width else 0.0)
                    spread = width if width else chip[j]
                else:
                    level = y + rng.uniform(-0.013, 0.019)
                    spread = width + rng.uniform(-0.031, 0.011)
                ring.append(bm.verts.new(warped(x + spread * u, level, z + spread * v)))
            rows.append(ring)
        n = len(rim)
        bm.faces.new(rows[0])
        for first, second in zip(rows, rows[1:]):
            for j in range(n):
                bm.faces.new([first[j - 1], first[j], second[j], second[j - 1]])
        center = bm.verts.new(warped(x, high + rng.uniform(-0.059, 0.117), z))
        for j in range(n):
            bm.faces.new([rows[-1][j - 1], rows[-1][j], center])
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    solid(bm, "basalt", 0)


def flow(kind, columns, rows, step, base, ceiling):
    rng = Random(2573 + kind * 8447)
    sites = []
    for j in range(rows):
        for i in range(columns):
            x = (
                i - columns * 0.5 + 0.5 + 0.5 * (j % 2) + rng.uniform(-0.231, 0.226)
            ) * step
            z = (
                (-j * sqrt(0.75) + rng.uniform(-0.249, 0.253)) * step
                + 0.722 * sin(0.49 * x)
                + 0.207 * cos(0.921 * x)
            )
            if (i == 0 or i == columns - 1 or j == 0) and rng.random() < 0.279:
                continue
            sites.append((x, z))
    rock_face(sites, rng, kind, step, base, ceiling)


def fragment(index):
    """Frost-split column on its side. Its lower arris sits at Y = 0."""
    rng = Random(1377 + 147 * index)
    length = [2.183, 1.35, 2.937][index]
    corners = [6, 7, 5][index]
    radius = [0.526, 0.591, 0.478][index]
    sides = []
    for i in range(corners):
        angle = tau * (i + 0.5 + rng.uniform(-0.216, 0.216)) / corners
        width = rng.uniform(0.83, 1.138) * radius
        sides.append((width * cos(angle), width * sin(angle)))
    bm = bmesh.new()
    rings = []
    low = [rng.uniform(-0.217, 0.123) + y * 0.43 for y, z in sides]
    high = [rng.uniform(-0.091, 0.226) + z * 0.7 for y, z in sides]
    for level, k in [
        (0, 0.59),
        (0.109, 0.941),
        (0.189, 1.0),
        (0.372, 0.972),
        (0.701, 1.027),
        (0.884, 0.96),
        (1, 0.712),
    ]:
        rim = []
        for i, (y, z) in enumerate(sides):
            x = (level - 0.5) * length + low[i] * (1 - level) + high[i] * level
            scale = k + rng.uniform(-0.149, 0.081)
            if i == index and level == 0.372:
                scale *= 0.629
            v = (x, radius * 0.807 + y * scale, z * scale * 1.211)
            rim.append(bm.verts.new(point(v)))
        rings.append(rim)
    for a, b in zip(rings, rings[1:]):
        for j in range(corners):
            bm.faces.new([a[j - 1], b[j - 1], b[j], a[j]])
    for end, x in [(rings[0], -length * 0.501), (rings[-1], length * 0.513)]:
        at = bm.verts.new(point((x, radius * 0.92, 0.019)))
        for j in range(corners):
            bm.faces.new([end[j - 1], end[j], at])
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    solid(bm, "basalt", 0.014)
    save("talus_%d" % index)


if __name__ == "__main__":
    for index, parameters in enumerate(
        [
            ("prisms", 17, 5, 1.34, -4.187, 11.42),
            ("overhang", 14, 6, 1.51, -6.281, 13.38),
            ("ebb_steps", 17, 6, 1.08, -4.276, 3.868),
            ("breakers", 12, 5, 1.21, -6.311, 8.877),
            ("organ", 19, 6, 1.233, -5.231, 16.084),
        ]
    ):
        name, *dimensions = parameters
        flow(index, *dimensions)
        save(name)
    for index in range(3):
        fragment(index)
