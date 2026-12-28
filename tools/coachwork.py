"""Vehicle details. All dimensions in metres, fronts face positive Z."""

from math import pi, sqrt
from pathlib import Path

from mesh_parts import Matrix, Vector, assembly, bmesh, bpy, patch, solid


def lamp_glass(mat, at, radius, depth, yaw=0.0, segments=14, aspect=1.0):
    """Press a dome with a unit disk UV for the ridges in the glass."""

    def disk(u, v):
        x, y = 2 * u - 1, 2 * v - 1
        return x * sqrt(1 - 0.5 * y * y), y * sqrt(1 - 0.5 * x * x)

    def lens(u, v):
        x, y = disk(u, v)
        return radius * x, radius * y * aspect, depth * (1.0 - x*x - y*y)

    with assembly(at, yaw=yaw):
        patch(mat, segments, segments, lens, lambda u, v: tuple(.5 * t + .5 for t in disk(u, v)))


def emboss(mat, at, text, height, width, relief=.001):
    """Fit raised serials to a stamped plate, retaining the font's aspect."""
    path = Path(__file__).resolve().parents[1] / "godot/assets/fonts/BarlowSemiCondensed-SemiBold.ttf"
    curve = bpy.data.curves.new("Type", "FONT")
    curve.font = bpy.data.fonts.load(str(path), check_existing=True)
    curve.body = text
    curve.align_x = "CENTER"
    curve.align_y = "CENTER"
    curve.resolution_u = 4
    curve.extrude = .5
    obj = bpy.data.objects.new("Press", curve)
    bpy.context.collection.objects.link(obj)
    measured = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    bm = bmesh.new()
    bm.from_mesh(measured.to_mesh())
    # The relief is solid metal. Do not add the font's unused UV set to
    # every piece of bodywork sharing this mesh.
    for layer in list(bm.loops.layers.uv.values()):
        bm.loops.layers.uv.remove(layer)
    measured.to_mesh_clear()
    bpy.data.objects.remove(obj, do_unlink=True)
    bpy.data.curves.remove(curve)
    bmesh.ops.remove_doubles(bm, verts=list(bm.verts), dist=.00001)
    low = Vector([min(v.co[i] for v in bm.verts) for i in range(3)])
    high = Vector([max(v.co[i] for v in bm.verts) for i in range(3)])
    dims = high - low
    scale = min(width / dims.x, height / dims.y)
    bm.transform(Matrix.Translation(-(low + high) * .5))
    bm.transform(Matrix.Diagonal(Vector((scale, scale, relief / dims.z, 1))))
    bm.transform(Matrix.Rotation(pi / 2, 4, "X"))
    with assembly(at):
        solid(bm, mat, 0, False, False)
