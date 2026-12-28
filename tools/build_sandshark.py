"""A derelict deep-stratum mining cutter turned predator. Y up, nose along -Z.

All pose pivots are in metres. The pilot light, twin-edged chisel teeth,
port jaw bearing, hydraulic linkage and tail have distinct silhouettes.
"""

from math import sin, cos, pi, tau
from pathlib import Path

from mesh_parts import (
    assembly, bake_rubbing, box, bpy, finish, loft, palette, panel, tube
)

palette(
    paint="446162", oxide="ad4324", trim="e4b678", steel="98938a",
    iron="4f5552", bore="151518", rubber="242326", copper="c88b49",
    ivory="e4d8b0", lens="451917", coil="ff3a09", lamp="ffb842",
)


def arc(z, width, bottom, top, count=32, exponent=.774):
    def power(v):
        return abs(v)**exponent * (-1 if v<0 else 1)
    return [(width*power(cos(a*tau/count)),
             (bottom+top)*.5+(top-bottom)*.5*power(sin(a*tau/count)),z)
            for a in range(count)]


def casing(mat, profile, bevel=.018):
    loft(mat,[arc(*values) for values in profile],True,bevel)


def rivets(positions, radius=.038, material="steel"):
    for x,y,z in positions:
        side=-1 if x<0 else 1
        tube(material,(x-side*.062,y,z),(x+side*.033,y,z),radius,n=8,bevel=.004)


def chisel(pos, angle, upper, scale):
    with assembly(pos, yaw=angle):
        teeth=[]
        for j,(width,depth,y,z) in enumerate([(.119,.12,0,0),(.131,.092,.057,.004),
                                    (.092,.076,.201,.016),(.013,.012,.349,.081)]):
            level=(-y if upper else y)*scale
            teeth.append([(x*scale,level,(k+z)*scale) for x,k in
                          [(-width,-depth*.21),(-.71*width,-depth),(.68*width,-depth),
                           (width,-.31*depth),(.9*width,depth*.859),(-.89*width,depth*.813)]])
        loft("ivory" if scale>1 else "steel",teeth,False,.005)
        tube("iron",(0,.064 if upper else -.064,0),(0,-.051 if upper else .051,0),
             .147*scale,.139*scale,n=8,bevel=.008)


def cutting_edge(upper):
    """Staggered outside chisels interlock without sharing a hinge."""
    for side in [-1,1]:
        for k in range(10 if upper else 9):
            t=(k+(.26 if upper else .768))/9.91
            x=side*(1.376*sin(t*pi*.5)**.866)
            z=-4.668+2.792*(1-cos(t*pi*.5))
            if not upper:
                x*=.913
                z+=.187
            s=.828+.317*cos(t*pi*.616)+.059*sin(k*5.237+side)
            chisel((x,(-.011+.065*t) if upper else (-.398-.063*t),z),-side*t*1.39,upper,s)
    # Steel baffles funnel gravel towards the rollers.
    for k in range(3):
        z=-2.26-.592*k
        r=1.103-.154*k
        y=.083 if upper else -.438
        tube("bore",(-r,y,z),(r,y,z),.212,n=16)
        for i in range(-4,5):
            tube("iron",(i*r*.219-.056,y,z),(i*r*.219+.056,y,z),.227,n=9,bevel=.012)


def upper():
    # Upper beak. Separate cutting edge, dull throat and enamelled cowl.
    casing("bore",[(-4.679,.368,-.058,.272),(-4.206,.774,-.021,.457),
                     (-3.415,1.127,-.002,.687),(-2.439,1.329,-.018,.876),(-1.39,1.365,-.035,.981)])
    casing("steel",[(-4.968,.267,-.054,.191),(-4.76,.631,-.087,.31),
                    (-4.3,.958,-.104,.489),(-3.457,1.274,-.063,.791),
                    (-2.464,1.478,-.046,.934),(-1.538,1.526,-.139,1.031)])
    casing("paint",[(-5.012,.243,.068,.242),(-4.76,.672,.104,.413),
                    (-4.096,1.093,.101,.682),(-3.223,1.369,.144,.988),
                    (-2.387,1.536,.147,1.212),(-1.501,1.543,.102,1.382)])
    # The ridge is a scarred, replaceable wedge.
    casing("iron",[(-5.102,.134,.066,.225),(-4.673,.331,.303,.473),
                    (-3.099,.258,.679,1.071),(-1.91,.373,.794,1.351)])
    for k in range(5):
        with assembly((0,.49+.137*k,-4.43+k*.393),tilt=-.287):
            box("oxide" if k==0 else "iron",(0,.027,0),(.437,.137,.152),.023)
            for x in [-.141,.141]:
                tube("steel",(x,.081,0),(x,.123,0),.038,n=6)
    cutting_edge(True)
    for s in [-1,1]:
        # Red ranging lens in a gimbal under a reinforced brow.
        with assembly((s*1.364,.579,-3.012),yaw=s*1.249):
            for z,r,mat in [(-.129,.491,"iron"),(-.028,.42,"paint"),(.017,.38,"steel"),
                          (.048,.324,"bore"),(.063,.267,"oxide"),(.082,.209,"lens"),
                          (.088,.148,"coil"),(.107,.083,"lamp")]:
                tube(mat,(0,0,z-.157),(0,0,z),r,n=32,bevel=.008)
            for j in range(12):
                p=(.369*cos(j*pi/6),.369*sin(j*pi/6))
                tube("copper",(p[0],p[1],-.016),(p[0],p[1],.048),.027,n=6)
            with assembly((.016,.381,-.164),roll=.22*s):
                box("paint",(0,.071,0),(1.173,.189,.389),.067)
                box("oxide",(0,.014,.144),(.982,.039,.125),.013)
        rivets([(s*x,y,z) for x,y,z in [(.796,.163,-4.509),(1.043,.208,-4.067),
                 (1.2,.291,-3.709),(1.418,.312,-2.437),(1.478,.503,-2.032)]])
        for k in range(4):
            with assembly((s*(.823+.063*k),.409+.052*k,-4.058+.148*k),yaw=s*1.309,roll=s*.338):
                box("bore",(0,0,0),(.079,.123,.182),.027)


def dorsal():
    with assembly((0,0,0),yaw=-pi*.5):
        outline=[(-1.506,1.098),(-.693,2.297),(.171,3.096),(1.116,3.656),
                 (1.436,3.718),(1.231,3.332),(1.062,2.537),(1.225,1.892),
                 (1.899,1.349),(2.168,1.173),(2.094,.996)]
        panel("iron",outline,0,.222)
        for s in [-1,1]:
            panel("paint",[(-1.211,1.222),(-.596,2.192),(.248,3.021),(1.106,3.525),
                           (.887,2.542),(1.069,1.873),(1.631,1.323)],.104*s,.093)
            panel("oxide",[(-.436,2.213),(-.327,2.491),(.991,3.373),(.934,3.096)],.16*s,.041)
            panel("trim",[(-.437,2.003),(-.354,2.111),(.881,2.983),(.845,2.834)],.161*s,.041)
            for k in range(4):
                x=-.171+.283*k
                box("iron",(x,1.858,.164*s),(.082,.537,.076),.029,roll=-.196)
            for k in range(6):
                t=k*.195
                x=-.933+t*1.806
                y=1.621+t*1.828+.133*sin(pi*t)
                tube("steel",(x,y,.128*s),(x,y,.2*s),.039,n=7)
    box("iron",(0,1.311,.226),(.549,.302,3.096),.119)
    for k in range(5):
        box("steel",(0,1.407,-.879+.565*k),(.481,.203,.161),.012)


def body():
    upper()
    casing("rubber",[(-2.103,1.391,-.786,1.312),(-1.382,1.539,-1.288,1.502),
                      (.163,1.601,-1.448,1.603),(1.838,1.424,-1.338,1.473),
                      (3.577,.964,-.951,1.008),(4.071,.807,-.707,.832)])
    casing("ivory",[(-1.696,.851,-1.177,-.63),(-.913,1.394,-1.407,.02),
                     (.538,1.417,-1.527,-.213),(2.23,1.112,-1.293,-.217),
                     (3.185,.719,-1.122,-.172)])
    casing("paint",[(-2.236,1.44,.002,1.246),(-1.427,1.635,-.334,1.538),
                    (-.146,1.712,-1.04,1.693),(1.069,1.643,-1.169,1.627),
                    (1.974,1.416,-.981,1.436)])
    # Radial cooling gills and riveted plates over flexible drive segments.
    for i in range(4):
        z=1.635+.544*i
        w=1.581-.149*i
        casing("iron",[(z,w,-.778*w,.977*w),(z+.111,w,-.772*w,.991*w)])
        casing("paint" if i!=2 else "oxide",[(z+.119,w,-.764*w,.974*w),
                    (z+.562,w-.143,-.831*w,.889*w)])
        casing("steel",[(z+.183,w+.014,-.782*w,.978*w),(z+.224,w+.012,-.781*w,.975*w)])
        for s in [-1,1]:
            rivets([(s*w,.093,z+.234),(s*w*.974,-.174,z+.23)],.047,"copper")
    for s in [-1,1]:
        for i in range(5):
            with assembly((s*(1.681-.018*abs(i-3)),.249,-1.124+i*.431),tilt=-.378):
                box("iron",(0,0,0),(.316,1.521,.316),.097)
                box("bore",(s*.154,.034,-.021),(.061,1.342,.236),.029)
                box("copper",(s*.218,.033,-.128),(.089,1.447,.082),.034)
                for k in [-1,1]:
                    tube("steel",(0,.582*k,.066),(.211*s,.582*k,.066),.051,n=6)
                for j in range(4):
                    box("oxide",(s*.186,.404-.276*j,-.017),(.024,.059,.146))
        # Outboard geared bearing, hub, sealing rings, inspection cap.
        for r,l,mat in [(.69,1.622,"iron"),(.548,1.685,"steel"),(.459,1.728,"oxide"),
                        (.391,1.761,"rubber"),(.282,1.808,"copper"),(.184,1.844,"bore")]:
            tube(mat,(s*(l-.209),-.149,-1.717),(s*l,-.149,-1.717),r,n=32,bevel=.018)
        rivets([(1.673*s,.495*sin(j*pi/6)-.149,.495*cos(j*pi/6)-1.717) for j in range(12)],.041)
        with assembly((s*1.419,-.456,.142),roll=-.293*s):
            # Swept shovel fins, tapered down to a tungsten leading edge.
            def fin_contour(u,y,z,length,r):
                return [(s*u,y+r*sin(a*tau/16),z+length*cos(a*tau/16)) for a in range(16)]
            loft("paint",[fin_contour(*c) for c in [(.0,0,.007,1.214,.203),(.959,-.069,.389,1.136,.153),
                (2.167,-.342,1.021,.745,.091),(3.108,-.474,1.995,.169,.033)]],True)
            for x1,y1,z1,x2,y2,z2 in [(0,.022,-1.195,.919,-.046,-.759),(.919,-.046,-.759,2.146,-.331,.282),
                                          (2.146,-.331,.282,3.071,-.476,1.873)]:
                tube("steel",(s*x1,y1,z1),(s*x2,y2,z2),.094,.048,n=10)
            for i in range(3):
                tube("oxide" if i==1 else "iron",(s*.171,.16,-.658+i*.503),(s*2.302,-.312,.793+i*.291),.061,.017,n=9)
    dorsal()
    finish("Cutter")


def jaw():
    casing("steel",[(-4.753,.319,-.583,-.343),(-4.443,.681,-.718,-.282),
                      (-3.763,1.079,-.982,-.316),(-2.693,1.309,-1.223,-.382),
                      (-1.946,1.429,-1.162,-.334),(-1.497,1.367,-.914,-.18)])
    casing("bore",[(-4.529,.503,-.58,-.314),(-3.606,.999,-.688,-.291),
                     (-2.534,1.193,-.741,-.312),(-1.791,1.236,-.848,-.287)])
    casing("ivory",[(-4.681,.336,-.641,-.477),(-3.714,1.036,-1.106,-.478),
                    (-2.781,1.274,-1.298,-.491),(-1.824,1.328,-1.293,-.618)])
    cutting_edge(False)
    for side in [-1,1]:
        tube("iron",(side*1.281,-.642,-2.616),(side*1.533,-.149,-1.717),.177,.326,n=15,bevel=.018)
        tube("copper",(side*1.27,-.881,-2.459),(side*1.462,-.234,-1.536),.07,n=9)
        for i in range(5):
            tube("steel",(side*(.998+.065*i),-.524,-3.837+.24*i),
                          (side*(1.094+.073*i),-.524,-3.837+.24*i),.044,n=6)
    finish("Shears",(0,-.149,-1.717))


def tail():
    for i in range(4):
        z=3.669+.388*i
        w=.948-.122*i
        casing("iron",[(z,w,-w,w),(z+.379,w-.107,-w+.107,w-.107)])
        casing("oxide" if i==0 else "paint",[(z+.039,w+.042,-w-.042,w+.042),
                (z+.296,w-.05,-w+.05,w-.05)])
        for s in [-1,1]:
            rivets([(s*w,.027,z+.129)],.065)
    with assembly((0,0,0),yaw=-pi*.5):
        panel("oxide",[(3.79,.463),(4.897,1.542),(4.863,.898),(5.181,.455),(5.03,.327)],0,.159)
    finish("Drive",(0,0,3.613))
    casing("rubber",[(4.897,.47,-.449,.449),(5.619,.343,-.53,.534),(6.221,.094,-.191,.278)])
    with assembly((0,0,0),yaw=-pi*.5):
        edge=[(5.112,.262),(5.518,1.167),(6.521,2.221),(7.372,2.616),
              (6.781,1.362),(6.654,.783),(6.026,.127),(5.946,-.291),
              (6.384,-.976),(6.681,-1.746),(5.819,-1.391),(5.104,-.563)]
        panel("steel",edge,0,.185)
        for s in [-1,1]:
            panel("paint",[(5.231,.282),(5.607,1.11),(6.615,2.151),(7.211,2.441),
              (6.697,1.412),(6.577,.819),(5.923,.149),(5.844,-.311),
              (6.221,-.982),(6.504,-1.592),(5.89,-1.289),(5.187,-.557)],s*.089,.111)
            for d in range(3):
                tube("iron",(5.443,.061,s*.143),(6.014+.276*d,1.577-.288*d,s*.143),.066,.023,n=9)
    finish("Fluke",(0,0,5.102))


body()
jaw()
tail()
bake_rubbing(.347)
out = Path(__file__).resolve().parents[1] / "godot/assets/shark.glb"
bpy.ops.export_scene.gltf(filepath=str(out),export_format="GLB",export_animations=False,
    export_yup=True,export_vertex_color="ACTIVE",export_cameras=False)
