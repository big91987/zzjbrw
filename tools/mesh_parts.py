"""Shared offline mesh operations. All dimensions in metres, Y up, -Z forward."""

import math
from contextlib import contextmanager

import bpy  # Initializes Blender’s embedded modules before bmesh can load.

import bmesh  # isort: skip
from mathutils import Matrix, Vector, noise

bpy.ops.wm.read_factory_settings(use_empty=True)
pi, tau, sin, cos = math.pi, math.tau, math.sin, math.cos
mats = {}


def palette(**colors):
    for name, code in colors.items():
        m = bpy.data.materials.new(name)
        m.diffuse_color = [pow(v / 255, 2.2) for v in bytes.fromhex(code)] + [1]
        mats[name] = m


mesh = bmesh.new()
collision = None
shadow = None


def architectural_collision():
    """Split contact meshes by sound and impact response, before edge bevels."""
    global collision, shadow
    collision = {name:bmesh.new() for name in ("solid","boards","steel")}
    shadow = bmesh.new()


def contact(mat):
    if mat in ("plank","timber","boards","palm"):
        return "boards"
    if mat in ("roof","iron","zinc","brass","rust","rebar","frame","oxidized",
               "hazard","jade","teal","marine","ink","blue","stripe","gold"):
        return "steel"
    return "solid"


def finish(name,pivot=None):
    global mesh
    data = bpy.data.meshes.new(name)
    for m in mats.values():
        data.materials.append(m)
    mesh.to_mesh(data)
    mesh.free()
    mesh = bmesh.new()
    obj = bpy.data.objects.new(name, data)
    if pivot is not None:
        data.transform(Matrix.Translation(-point(pivot)))
        obj.location=point(pivot)
    bpy.context.collection.objects.link(obj)


def point(p):
    return Vector((p[0], -p[2], p[1]))


placement = Matrix.Identity(4)


@contextmanager
def assembly(pos, yaw=0, tilt=0, roll=0):
    """Build an entire component in its own frame, then bake it into one mesh."""
    global placement
    parent = placement
    placement = (
        parent
        @ Matrix.Translation(point(pos))
        @ Matrix.Rotation(yaw, 4, "Z")
        @ Matrix.Rotation(tilt, 4, "X")
        @ Matrix.Rotation(-roll, 4, "Y")
    )
    try:
        yield
    finally:
        placement = parent


def solid(part, mat, bevel, collide=True, cast=True):
    if collision is not None and mat not in ("light", "pinna", "weave", "print", "wrapper", "edition", "warrant"):
        # The depth pass needs all the silhouettes, including bars, louvres
        # and window frames that are intentionally absent from collisions.
        # Both use the same assembly transforms, before bevels and AO insets.
        if cast or collide:
            shell = part.copy()
            shell.transform(placement)
            shell.to_mesh(buffer)
            if cast:
                shadow.from_mesh(buffer)
            if collide:
                collision[contact(mat)].from_mesh(buffer)
            shell.free()
    if bevel:
        edges = [e for e in part.edges if e.calc_face_angle(0) > 0.42]
        bmesh.ops.bevel(
            part,
            geom=edges,
            offset=bevel,
            segments=2,
            affect="EDGES",
            clamp_overlap=True,
        )
    for f in part.faces:
        f.material_index = list(mats).index(mat)
    part.transform(placement)
    part.to_mesh(buffer)
    mesh.from_mesh(buffer)
    part.free()


buffer = bpy.data.meshes.new("buffer")


def box(mat, p, size, b=0.009, tilt=0, yaw=0, roll=0):
    bm = bmesh.new()
    rot = (
        Matrix.Rotation(yaw, 4, "Z")
        @ Matrix.Rotation(tilt, 4, "X")
        @ Matrix.Rotation(-roll, 4, "Y")
    )
    scale = Matrix.Diagonal(Vector((size[0], size[2], size[1], 1)))
    bmesh.ops.create_cube(bm, size=1, matrix=Matrix.Translation(point(p)) @ rot @ scale)
    _, width, length = sorted(size)
    structural = (width > .079 and length > .319) or (width > .055 and length > .72)
    solid(bm, mat, min(b, min(size) * 0.3), structural, width * length > .0014)


def tube(mat, a, b, r, r2=None, n=16, bevel=0, *, collide=None):
    a, b = point(a), point(b)
    axis = b - a
    rot = axis.to_track_quat("Z", "Y").to_matrix().to_4x4()
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm,
        cap_ends=True,
        cap_tris=False,
        segments=n,
        radius1=r,
        radius2=r if r2 is None else r2,
        depth=axis.length,
        matrix=Matrix.Translation((a + b) / 2) @ rot,
    )
    radius = max(r, r2 or 0)
    if collide is None:
        collide = radius > .211 or (radius > .063 and axis.length > .277)
    solid(bm, mat, bevel, collide, radius * max(radius,axis.length) > .0016)


def plate(mat, rings, b):
    """Chamfered cross sections, specified from the belly up."""
    bm = bmesh.new()
    prev = None
    for y, w, front, back, cut in rings:
        row = [
            bm.verts.new(point((x, y, z)))
            for x, z in [
                (-w + cut, front),
                (w - cut, front),
                (w, front + cut),
                (w, back - cut),
                (w - cut, back),
                (-w + cut, back),
                (-w, back - cut),
                (-w, front + cut),
            ]
        ]
        if prev:
            for i in range(8):
                bm.faces.new((prev[i - 1], prev[i], row[i], row[i - 1]))
        else:
            bm.faces.new(row)
        prev = row
    bm.faces.new(prev)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    solid(bm, mat, b)


def save_static(name, out, shade=False, pivot=None):
    # Godot turns named visual nodes into vehicle and physics nodes at import.
    # The helper meshes below intentionally opt in. The shell never does.
    for tag in ("wheel", "vehicle", "colonly", "convcolonly", "rigid", "navmesh", "noimp"):
        if name.lower().endswith(("-"+tag, "_"+tag, "$"+tag)):
            raise ValueError(f"'{name}' ends with a reserved Godot import hint")
    finish(name, pivot)
    if shade:
        bake_rubbing(.388, architecture=True)
    if shadow is not None:
        if shadow.faces and len(bpy.data.objects[name].data.vertices) >= 900:
            # A single position stream for the entire building. Smooth
            # normals let glTF weld shared edges and are stripped on import.
            depth = bpy.data.meshes.new("caster")
            shadow.to_mesh(depth)
            depth.polygons.foreach_set("use_smooth", [True] * len(depth.polygons))
            caster = bpy.data.objects.new("zz_shadow", depth)
            if pivot is not None:
                depth.transform(Matrix.Translation(-point(pivot)))
                caster.location = point(pivot)
            bpy.context.collection.objects.link(caster)
        shadow.clear()
    for kind,hull in (collision or {}).items():
        if not hull.faces:
            continue
        shell = bpy.data.meshes.new("structural")
        hull.to_mesh(shell)
        hull.clear()
        obj = bpy.data.objects.new(f"zz_{kind}-colonly",shell)
        bpy.context.collection.objects.link(obj)
    bpy.ops.export_scene.gltf(
        filepath=str(out / (name + ".glb")),
        export_format="GLB",
        export_animations=False,
        export_vertex_color="ACTIVE",
        export_yup=True,
    )
    for obj in list(bpy.context.scene.objects):
        bpy.data.objects.remove(obj, do_unlink=True)


def beam(mat, a, b, w, d, z):
    x, y = a
    u, v = b
    box(
        mat,
        ((x + u) / 2, (y + v) / 2, z),
        (math.hypot(u - x, v - y), w, d),
        0.008,
        roll=math.atan2(v - y, u - x),
    )


def panel(mat, outline, z, thick):
    bm = bmesh.new()
    rows = [
        [bm.verts.new(point((x, y, z + s * thick / 2))) for x, y in outline]
        for s in [-1, 1]
    ]
    a, b = rows
    bm.faces.new(a)
    bm.faces.new(b)
    for i in range(len(a)):
        bm.faces.new([a[i - 1], a[i], b[i], b[i - 1]])
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    solid(bm, mat, 0)


def patch(mat, columns, rows, shape, uv_at=lambda u,v:(u,v)):
    """Open, UV-mapped grid. The material supplies the reverse side if visible."""
    sheet=bmesh.new()
    # A converted font or Boolean cutter can already own UV0. Blender
    # joins layers by name. Reuse the first layer so a subsequent lens
    # or map always reaches the renderer in TEXCOORD_0.
    maps=mesh.loops.layers.uv
    if not maps.keys():
        maps.new("Printed")
    uv=sheet.loops.layers.uv.new(maps.keys()[0])
    coords={}
    prev=[]
    for j in range(rows+1):
        row=[]
        v=j/rows
        for i in range(columns+1):
            u=i/columns
            vert=sheet.verts.new(point(shape(u,v)))
            row.append(vert)
            coords[vert]=uv_at(u,v)
            if j and i:
                face=sheet.faces.new((prev[i-1],prev[i],row[i],row[i-1]))
                face.smooth=True
                for loop in face.loops:loop[uv].uv=coords[loop.vert]
        prev=row
    solid(sheet,mat,0,False)


def fabric(mat, columns, rows, point_at, thickness=.007):
    """Sewn cloth grid. Solid hems keep the underside visible on double folds."""
    bm=bmesh.new()
    last=None
    for j in range(rows+1):
        row=[bm.verts.new(point(point_at(i/columns,j/rows))) for i in range(columns+1)]
        if last:
            for i in range(columns):
                f=bm.faces.new([last[i],row[i],row[i+1],last[i+1]])
                f.smooth=True
        last=row
    bmesh.ops.solidify(bm,geom=list(bm.faces),thickness=thickness)
    solid(bm,mat,0,False)


def loft(mat, sections, smooth=False, bevel=0, erosion=0):
    """Solid swept along a series of equally sampled, closed contours."""
    bm=bmesh.new()
    prev=None
    for section in sections:
        current=[bm.verts.new(point(p)) for p in section]
        if prev:
            assert len(current)==len(prev)
            for i in range(len(current)):
                face=bm.faces.new((prev[i-1],prev[i],current[i],current[i-1]))
                face.smooth=smooth
        else:
            bm.faces.new(current)
        prev=current
    bm.faces.new(prev)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    if erosion:
        bmesh.ops.subdivide_edges(bm,edges=list(bm.edges),cuts=1,use_grid_fill=True,smooth=.318)
        bm.normal_update()
        for v in bm.verts:
            p=placement@v.co
            n=noise.fractal(Vector((p.x*.634,p.y*.634,p.z*.98)),.627,2.094,4)
            v.co+=v.normal*(erosion*n)
        bm.normal_update()
        for face in bm.faces:
            face.smooth=True
        for e in bm.edges:
            e.smooth=e.calc_face_angle(0)<.823
    solid(bm,mat,bevel)


def bake_rubbing(distance, architecture=False, *, smooth_angle=0.):
    """Store convex-edge wear and contact shade in R and G on moving parts.

    Bake per object, since neighbouring subassemblies move independently.
    Store results in linear colour for the Godot material, not the diffuse map.
    """
    from mathutils.bvhtree import BVHTree

    rays=[]
    for n in range(28):
        y=(n+.5)/14.-1.
        r=math.sqrt(1-y*y)
        rays.append(Vector((r*cos(n*2.39996),y,r*sin(n*2.39996))))
    for obj in bpy.context.scene.objects:
        if obj.type!="MESH":continue
        data=obj.data
        b=bmesh.new()
        b.from_mesh(data)
        # A large paint panel needs an interior sample. Otherwise interpolating
        # four worn corners strips the entire face down to bare metal.
        panels = [
            f for f in b.faces
            if (len(f.verts)==4 or (not architecture and len(f.verts)>4
                and f.calc_area()>.12 and all(loop.is_convex for loop in f.loops)))
            and f.calc_area()>.012 and min(e.calc_length() for e in f.edges)>.061
        ]
        if panels:
            bmesh.ops.inset_individual(b, faces=panels, thickness=.013,
                                       use_even_offset=True, depth=0)
            b.verts.index_update()
        b.normal_update()
        if smooth_angle:
            # Preserve the machined rims, hexagon flats and the sharp seams
            # authored on turned profiles. Average only along round barrels.
            for edge in b.edges:
                if edge.calc_face_angle(0.) >= smooth_angle:
                    edge.smooth = False
            for face in b.faces:
                face.smooth = True
        if panels or smooth_angle:
            b.to_mesh(data)
        tree=BVHTree.FromBMesh(b)
        channel=data.color_attributes.new("Rubbing","BYTE_COLOR","POINT")
        for v in b.verts:
            n=v.normal
            p=v.co+n*(distance*.004)
            blocked=.0
            for ray in rays:
                incidence=n.dot(ray)
                if incidence<.038:continue
                d=tree.ray_cast(p,ray,distance)[3]
                if d is not None:blocked+=incidence*(1.-d/distance)
            edge=max((e.calc_face_angle_signed(0.) for e in v.link_edges),default=0.)
            curvature=max(.0,min(1.,(edge-.242)*1.66))
            occlusion=max(.173,1.-blocked*.122)
            if architecture:
                ao=.361+.639*occlusion
                channel.data[v.index].color=(ao,ao,ao,1.-curvature)
            else:
                channel.data[v.index].color=(curvature,occlusion,0.,1.)
        data.color_attributes.active_color=channel
        b.free()


def turned(mat, profile, n=36, bevel=0):
    """Lathe a closed (z, radius) profile about the local longitudinal axis.

    Unlike a capped tube, this models both sides of an open ring. Smooth only
    along the circumference, so a knuckle in the profile stays sharp.
    """
    bm=bmesh.new()
    rows=[[bm.verts.new(point((r*cos(i*tau/n),r*sin(i*tau/n),z))) for i in range(n)]
          for z,r in profile]
    for j,b in enumerate(rows):
        a=rows[j-1]
        for i in range(n):
            f=bm.faces.new((a[i-1],a[i],b[i],b[i-1]))
            f.smooth=True
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    bm.normal_update()
    for edge in bm.edges:
        edge.smooth=edge.calc_face_angle(0.)<.331
    solid(bm,mat,bevel,False)
