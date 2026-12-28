"""Retopologize the CC0 rock scans and close their unsurveyed backs.

The original texture maps stay byte-for-byte intact. Only triangle density,
pivots, rock backs and collision proxies are changed. Blender uses +Y inland.
"""
import argparse
import hashlib
import json
from math import cos, pi, sin
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory

import bpy
import bmesh
from mathutils import Vector, noise

OUT = Path(__file__).resolve().parents[1]/"godot/assets/landforms"
# Maximum faces for one specimen at the highest in-game level of detail.
LIMITS = {
    "coastal_cliff_01": ("4k",68300),
    "namaqualand_cliff_01": ("2k",13900),
    "namaqualand_cliff_02": ("2k",24750),
    "rock_face_01": ("2k",10900),
    "rock_face_02": ("2k",12500),
    "namaqualand_boulders_01": ("1k",1083),
    "namaqualand_rocks_01": ("1k",496),
    "namaqualand_stones_01": ("1k",237),
}
MANIFEST=Path(__file__).with_name("landforms.json")


def source(folder,key,fetch):
    folder=folder/key
    folder.mkdir(parents=True,exist_ok=True)
    for filename,asset in json.loads(MANIFEST.read_text())[key].items():
        target=folder/filename
        target.parent.mkdir(parents=True,exist_ok=True)
        if fetch and not target.is_file():
            data=subprocess.check_output(["curl","-fsSL","--retry","3","--max-time","180",
                    "-A","RedWolf-Landscape/1.0 (local Godot art build)",asset["url"]])
        else:
            data=target.read_bytes()
        if hashlib.sha256(data).hexdigest()!=asset["sha256"]:
            raise ValueError(f"Unexpected content in {target}")
        if not target.exists():target.write_bytes(data)
    return folder/f"{key}_{LIMITS[key][0]}.gltf"


def geometry(obj):
    data=bmesh.new()
    data.from_mesh(obj.data)
    return data


def commit(obj,bm):
    bm.normal_update()
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()


def reduce_faces(obj,maximum):
    if len(obj.data.polygons)<=maximum:return
    bpy.context.view_layer.objects.active=obj
    modifier=obj.modifiers.new("collapse","DECIMATE")
    modifier.ratio=maximum/len(obj.data.polygons)
    modifier.use_collapse_triangulate=True
    bpy.ops.object.modifier_apply(modifier=modifier.name)


def seal(obj):
    """Roll the irregular edge backwards and bury the skirt. Keep the
    photographed front unchanged. The reverse uses triplanar cliff stone.
    """
    data=geometry(obj)
    boundary=[edge for edge in data.edges if edge.is_boundary]
    if not boundary:
        data.free()
        return
    x0,x1=(f(v.co.x for v in data.verts) for f in (min,max))
    y0,y1=(f(v.co.y for v in data.verts) for f in (min,max))
    z0,z1=(f(v.co.z for v in data.verts) for f in (min,max))
    h=z1-z0
    mid=(x0+x1)/2
    # Work from the oriented boundary. A cliff can have several disconnected
    # islands or holes. No assumption about a single ordered edge loop.
    # Continue each individual edge's UV chart around the rim, including
    # seams. UV2.x gives the game a distance to the photographic boundary.
    fade=data.loops.layers.uv.new("Rim")
    chart=data.loops.layers.uv[0]
    spans=[]
    for edge in boundary:
        a=edge.link_loops[0]
        b=a.link_loop_next
        spans.append((a.vert,b.vert,a[chart].uv.copy(),b[chart].uv.copy()))
    edges={v for pair in spans for v in pair[:2]}
    last={v:v for v in edges}
    reverse=bpy.data.materials.new("reverse")
    obj.data.materials.append(reverse)
    inland=[]
    for j in range(1,10):
        row={}
        t=j/9.
        for v in edges:
            p=v.co.copy()
            axis=(p.x-mid)/(x1-x0)
            z=(p.z-z0)/h
            reach=y1+h*(.966-.776*axis**2+.12*sin(1.28*p.x/h))
            s=sin(t*pi*.5)**1.463
            x=mid+(p.x-mid)*(1.-t*.28)
            y=p.y+(reach-p.y)*s
            top=z*cos(t*pi*.5)-.819*t**3+.08*sin(t*2*pi)*z
            n=noise.fractal(Vector((p.x/h*2.63,p.z/h*2.4,t*2.7)),.674,2.01,4)
            w=.28*h*sin(pi*t)*n
            row[v]=data.verts.new((x+.27*w,y+w,top*h+z0+.64*w))
        for a,b,uv_a,uv_b in spans:
            face=data.faces.new([last[b],last[a],row[a],row[b]])
            face.material_index=1
            face.smooth=True
            for loop,uv,k in zip(face.loops,(uv_b,uv_a,uv_a,uv_b),(j-1,j-1,j,j)):
                loop[chart].uv=uv
                loop[fade].uv=(k/9.,0.)
        if 1<j<9:
            inland.extend(row.values())
        last=row
    # The profile along the broken edge must not be extruded like a comb.
    # Leave both the welded rim and the buried base completely fixed.
    for _ in range(7):
        bmesh.ops.smooth_vert(data,verts=inland,factor=.544,use_axis_x=True,
                             use_axis_y=True,use_axis_z=True)
    bmesh.ops.triangulate(data,faces=[f for f in data.faces if len(f.verts)>3])
    commit(obj,data)


def build(key,path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(path),merge_vertices=True,import_pack_images=False)
    items=sorted([o for o in bpy.context.scene.objects if o.type=="MESH"],key=lambda o:o.name)
    assert len(items)==1 or LIMITS[key][0]=="1k",key
    original=json.loads(path.read_text())
    assert len(original["materials"])==1
    for index,obj in enumerate(items):
        obj.name=key+"_"+str(index)
        data=geometry(obj)
        bmesh.ops.remove_doubles(data,verts=list(data.verts),dist=1.e-5)
        for face in data.faces:face.smooth=True
        commit(obj,data)
        # All individual stones share one local contact plane.
        obj.location=Vector()
        if len(items)>1:
            corners=list(map(Vector,obj.bound_box))
            anchor=sum(corners,Vector())/8.
            anchor.z=min(c.z for c in corners)
            for vertex in obj.data.vertices:vertex.co-=anchor
        reduce_faces(obj,LIMITS[key][1])
        if len(items)==1:
            seal(obj)
            proxy=obj.copy()
            proxy.data=obj.data.copy()
            proxy.name="bedrock-colonly"
            bpy.context.scene.collection.objects.link(proxy)
            reduce_faces(proxy,7240 if key.startswith('coastal') else 1870)
            proxy.data.materials.clear()
            for face in proxy.data.polygons:face.material_index=0
    dest=OUT/key
    dest.mkdir(parents=True,exist_ok=True)
    with TemporaryDirectory() as temp:
        scene=Path(temp)/(key+".gltf")
        bpy.ops.export_scene.gltf(filepath=str(scene),export_format="GLTF_SEPARATE",
                     export_materials="PLACEHOLDER",export_texcoords=True,export_animations=False)
        export=json.loads(scene.read_text())
        for k in ("images","materials","textures","samplers"):
            if k in original:export[k]=original[k]
        if len(items)==1:
            export["materials"].append({"name":"reverse"})
        for node in export["nodes"]:
            for i,part in enumerate(export["meshes"][node["mesh"]]["primitives"]):
                if "colonly" not in node["name"]:
                    assert ("TEXCOORD_1" if i==1 else "TEXCOORD_0") in part["attributes"]
                    part["material"]=i
        for image in original["images"]:
            target=dest/image["uri"]
            target.parent.mkdir(exist_ok=True)
            shutil.copyfile(path.parent/image["uri"],target)
        for buffer in export["buffers"]:
            shutil.copyfile(scene.parent/buffer["uri"],dest/buffer["uri"])
        (dest/scene.name).write_text(json.dumps(export,indent=2)+"\n")
    print("Built",key,[len(o.data.polygons) for o in items],flush=True)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--cache",required=True,type=Path)
    cli.add_argument("--fetch",action="store_true",help="fetch missing original files from Poly Haven")
    cli.add_argument("assets",nargs="*")
    args=cli.parse_args()
    for key in args.assets or LIMITS:
        build(key,source(args.cache,key,args.fetch))
