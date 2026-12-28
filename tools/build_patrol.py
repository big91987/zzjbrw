"""Patrol silhouettes and moving turrets. Origin at ground contact or rotor plane."""

from math import cos, pi, sin, tau
from scavengers import jeep, surveyor
from pathlib import Path

from checkpoint import cannon
from mesh_parts import (
    assembly, bake_rubbing, loft,
    Matrix,
    Vector,
    bmesh,
    box,
    bpy,
    finish,
    palette,
    plate,
    point,
    solid,
    tube,
)

palette(
    slab="aaa69b",
    iron="504d49",
    zinc="909187",
    ink="242427",
    stripe="b44422",
    ochre="d48737",
    olive="686452",
    light="ff631c",
    shell="8c3022", chitin="401919", eye="2b1722", amber="d97822",
    horn="c08f59",
    steel="a8a9a1", paint="495957", oxide="ad4829",
    trim="ddac58", rubber="212326", bore="0d0e12",
    lamp="ffb24b", copper="b28042", lens="283741",
)


def export(name):
    out = Path(__file__).resolve().parents[1] / "godot/assets" / f"{name}.glb"
    bake_rubbing(.438 if name=="cannon" else .162)
    bpy.ops.export_scene.gltf(
        filepath=str(out), export_format="GLB", export_animations=False, export_vertex_color="ACTIVE"
    )
    for obj in list(bpy.context.scene.objects):
        bpy.data.objects.remove(obj, do_unlink=True)


def body(mat, p, axes):
    bm = bmesh.new()
    xf = Matrix.Translation(point(p)) @ Matrix.Diagonal(
        Vector((axes[0], axes[2], axes[1], 1))
    )
    bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=12, radius=1, matrix=xf)
    for face in bm.faces:
        face.smooth=True
    solid(bm, mat, 0)


cannon()
export("cannon")

jeep()
export("raider")

surveyor()
export("drone")

# The abdomen is a chain of overlapping tergites. The ridge of the next
# segment starts at the inset of the one before, leaving a dark flexible band.
body("chitin", (0, .822, .977), (.554, .493, .762))
for j,(r,z,h,length) in enumerate([
    (.431,.294,.72,.36),(.588,.541,.819,.36),(.657,.821,.884,.349),
    (.608,1.156,.917,.297),(.477,1.437,.903,.216),(.27,1.62,.84,.208)]):
    loft("shell" if j%3 else "chitin",[
        [(r*size*cos(k*tau/32),h+.84*r*size*sin(k*tau/32),z+u*length+.051*sin(k*tau/32)) for k in range(32)]
        for u,size in [(-.48,.69),(-.19,.967),(.136,1.),(.413,.991),(.554,.766)]],True)
    for d in [-1,1]:
        body("horn",(d*.927*r,h+.219*r,z),(.051,r*.163,.082))
        tube("chitin",(d*r*.615,h+r*.611,z),(d*r*.872,h+r*.791,z+.198),.068,.005,n=9)
body("chitin",(0,.667,-.007),(.341,.313,.51))
for j in range(3):
    body("shell",(0,.782,-.366+.269*j),(.371,.281,.236))
body("shell",(0,.786,-.739),(.491,.427,.429))
for s in [-1,1]:
    with assembly((s*.244,.792,-.994),yaw=-s*.356):
        body("chitin",(0,.026,0),(.212,.257,.167))
        body("eye",(.031*s,.062,-.051),(.165,.192,.152))
        for i in range(3):
            for j in range(3):
                u,v=(i-1)*.071+.025*(j%2),.078*(j-1)
                body("amber",(.031*s+u,.062+v,-.19+2.51*(u*u+v*v)),(.033,.036,.026))
    for i in range(4):
        body("chitin",(s*(.051+.044*i),.997+.056*i,-1.072+.077*i),(.044,.063,.055))
    # Elbowed antennae, waxy tips, sensory palps.
    a=(s*.174,1.061,-.816)
    for j,(x,y,z,r) in enumerate([(.33,1.409,-1.072,.047),(.45,1.55,-1.195,.031),
            (.541,1.584,-1.376,.022),(.641,1.493,-1.644,.016),(.718,1.314,-1.791,.012)]):
        b=(s*x,y,z)
        tube("chitin",a,b,r,r*.694,n=10)
        body("horn" if j==4 else "shell",b,(r*1.16,r*1.12,r*1.31))
        a=b
    tube("chitin",(s*.148,.616,-.942),(s*.118,.402,-1.167),.038,.017)
    tube("horn",(s*.118,.402,-1.167),(s*.181,.497,-1.293),.021,.004)
finish("Base")
for s in [-1,1]:
    pivot=(s*.269,.591,-.946)
    body("chitin",pivot,(.163,.156,.152))
    loft("horn",[[(s*(x+rx*cos(k*tau/12)),y+ry*sin(k*tau/12),z+dz*cos(k*tau/12)) for k in range(12)]
                 for x,y,z,rx,ry,dz in [
                    (.273,.581,-.957,.093,.127,0),(.381,.511,-1.168,.106,.161,.025),
                    (.396,.506,-1.32,.089,.117,-.018),(.32,.582,-1.514,.058,.092,-.072),
                    (.174,.629,-1.631,.036,.051,-.053),(.016,.703,-1.68,.003,.006,-.008)]],True)
    for j in range(4):
        x=.356-.047*j
        tube("chitin",(s*x,.517+j*.031,-1.23-.097*j),(s*(x-.137),.467+.042*j,-1.187-.086*j),.049-.005*j,.004,n=9)
    finish("Jaw"+str(int(s>0)),pivot)
    for j in [-1, 0, 1]:
        a=(s*.193,.644,j*.307)
        b=(s*.891,1.021,j*.686)
        c=(s*1.241,.103,j*1.042)
        def span(a,b,t):
            return tuple(x+(y-x)*t for x,y in zip(a,b))
        body("chitin",a,(.181,.153,.152))
        tube("shell",a,b,.114,.064)
        tube("chitin",span(a,b,.286),span(a,b,.757),.129,.087)
        body("horn",b,(.113,.137,.124))
        tube("chitin",b,c,.121,.042)
        tube("shell",span(b,c,.084),span(b,c,.407),.135,.09)
        for k in range(4):
            x,y,z=span(b,c,.231+.172*k)
            tube("horn",(x,y,z),(x+s*(.188-.021*k),y+.056,z+.041),.028,.002,n=7)
        body("shell",c,(.067,.063,.087))
        for side in [-1,1]:
            tube("horn",c,(s*1.406,.009,j*1.133+side*.058),.051,.011)
        finish("Limb"+str(int(s>0)*3+j+1),a)
export("ant")
