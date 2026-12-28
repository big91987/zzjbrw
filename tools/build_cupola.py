"""Gyro-stabilised observation post. Model in metres at the commander's eye.
The dial pivots are also the origins used by the live instrument needles.
"""
from math import atan2, cos, pi, sin, sqrt, tau
from pathlib import Path

from mesh_parts import (
    assembly, bake_rubbing, beam, box, bpy, finish, palette, panel, patch,
    tube, turned,
)
from letterpress import sheet


palette(
    coating="60695b", shadow="151815", seal="282622", pad="46362b",
    aluminium="a7aaa2", gunmetal="515958", black="262b29", green="3b554e",
    brass="bf9657", gold="e4bb71", leather="875039", thread="c89d66",
    orange="da5428", vermilion="9f2e1e", yellow="ebab3c", canvas="bab077",
    card="e5d4ab", print="ffffff", lamp="e8d3ae", ink="181b1a",
    panel="ffffff", glass="4b685f", gauge="c6d4c4", needle="f5945b",
    on="a1ed8a", caution="fbb43a", empty="fc5035", cable="252522",
)

# From left to right, the map receiver, speed, tachometer and reserve power.
DIALS = [(-.412,-.212,.0562),(-.104,-.208,.0531),(.044,-.208,.0531),(.172,-.209,.0384)]
DASH_Z = -.564
WIPER = (-.246,-.188,-.672)


def screw(x,y,z,r=.0036,slot=True):
    tube("shadow",(x,y,z-.0015),(x,y,z+.001),r*1.33,n=16)
    tube("aluminium",(x,y,z),(x,y,z+.0022),r,n=12 if slot else 6,bevel=.00045)
    if slot:
        box("ink",(x,y,z+.00215),(r*1.58,.00104,.00015),0,roll=x*34.+y*23.)


def cable(mat,points,r=.004,n=9):
    for a,b in zip(points,points[1:]):
        tube(mat,a,b,r,n=n)


def flange(outline,skin,width,z,thickness):
    # Follow the chamfered outline on both sides of the welded joint.
    for a,b in zip(outline,outline[1:]+outline[:1]):
        beam(skin,a,b,width,thickness,z)


def casting():
    # Two stepped castings. The rebates and rubber seal sit at different
    # depths, so the sight aperture has parallax when the eye moves in.
    light = [(-.536,.237),(-.464,.287),(.465,.287),(.536,.237),
             (.536,-.101),(.465,-.175),(-.465,-.175),(-.536,-.101)]
    for z,width,mat,depth,stretch in [
        (-.717,.101,"black",.042,1.093),(-.684,.045,"seal",.024,1.025),
        (-.652,.067,"coating",.044,1.023),(-.621,.026,"gunmetal",.033,.992),
        (-.608,.014,"aluminium",.016,.985),(-.596,.014,"seal",.019,.979),
    ]:
        flange([(x*stretch,y*stretch) for x,y in light],mat,width,z,depth)
    for side in [-1,1]:
        x=side*.574
        body=[(.523,.245),(.693,.397),(1.26,.41),(1.26,-.53),(.481,-.34),(.481,-.16),(.523,-.106)]
        panel("coating",[(u*side,v) for u,v in body],-.61,.056)
        box("shadow",(x,.051,-.562),(.074,.414,.046),.016)
        # Six independent latch dogs and their locking tabs.
        for y in [-.083,.046,.18]:
            with assembly((.511*side,y,-.565)):
                box("gunmetal",(.021*side,0.,0.),(.073,.061,.015),.006)
                for d in [-1,1]:
                    tube("black",(.007*side,d*.022,-.011),(.007*side,d*.022,.017),.008,n=12)
                    screw(.007*side,d*.022,.016,.0048,False)
                tube("brass",(.005*side,-.014,.021),(.005*side,.014,.021),.005,n=10)
                box("green",(-.004*side,0,.026),(.042,.017,.012),.004)
                box("aluminium",(-.022*side,0,.024),(.008,.016,.019),.002)
        # Welded lower corner cheeks avoid a triangular gap behind the dash.
        panel("green",[(x*side,y) for x,y in [(.381,-.202),(.552,-.024),(.692,-.023),(.692,-.323),(.382,-.323)]],-.604,.03)
        for i in range(4):
            screw((.45+.019*i)*side,-.168+.019*i,-.585,.005)
        for y in (-.067,.167):screw(.48*side,y,-.575,.0053)
    box("coating",(0,.427,-.612),(2.766,.327,.068),.023)
    box("shadow",(0,-.359,-.634),(2.684,.414,.092),.022)
    # Sun blind, canvas lap seam, stitched leather crash rail.
    box("shadow",(0,.297,-.571),(1.137,.085,.044),.012)
    box("pad",(0,.313,-.521),(.941,.147,.065),.028)
    for s in [-1,1]:
        box("leather",(s*.39,.314,-.488),(.044,.156,.016),.006)
        box("brass",(s*.39,.263,-.474),(.051,.018,.009),.003)
        for dx in [-.014,.014]:screw(s*.39+dx,.263,-.472,.003)
    for j in range(-57,58):
        u=.0077*j
        box("thread",(u,.2577+sin(j*.87)*.0005,-.492),(.0051,.001,.0013),.0003)
    for s in [-1,1]:
        # Worn optical head adjustment bracket and serrated brass wheels.
        with assembly((s*.231,.253,-.562)):
            box("black",(0,.024,0),(.126,.054,.037),.009)
            for u in [-.045,.045]:screw(u,.016,.023,.004)
            tube("brass",(0,.009,.017),(0,.009,.036),.027,n=40,bevel=.001)
            tube("shadow",(0,.009,.035),(0,.009,.038),.021,n=36)
            screw(0,.009,.038,.0082)
            for k in range(24):
                a=tau*k/24
                box("aluminium",(.026*cos(a),.009+.026*sin(a),.03),(.003,.0015,.009),.00055,roll=a)
    finish("Casting")


def conduits():
    # The intercom lead is a spring, with real gaps in silhouette.
    coils = [(-.432+.011*cos(t),.199-t*.00178,-.512+.011*sin(t)) for t in [i*tau/12 for i in range(301)]]
    cable("cable",coils,.0039,7)
    cable("cable",[(-.383,.271,-.481),(-.403,.223,-.505),coils[0]],.0042)
    cable("cable",[coils[-1],(-.439,-.101,-.505),(-.468,-.129,-.494),(-.474,-.138,-.509)],.0042)
    tube("black",(-.474,-.138,-.552),(-.474,-.138,-.51),.012,n=14)
    tube("brass",(-.474,-.138,-.517),(-.474,-.138,-.506),.0102,n=6,bevel=.00045)
    tube("seal",(-.474,-.138,-.508),(-.474,-.138,-.499),.0067,.0048,n=12)
    for k in range(3):
        box("black",(-.429,.204+k*.004,-.513),(.031,.003,.028),.0013)
    for m,dx in [("seal",0),("orange",-.009),("black",-.016)]:
        wire=[(.463+dx,.25,-.553),(.468+dx,.183,-.541),(.463+dx,.081,-.536),
              (.46+dx,-.077,-.532),(.438+dx,-.139,-.543),(.365+dx,-.215,-.592)]
        cable(m,wire,.0046 if not dx else .0031)
    for y in [.201,.088,-.038]:
        box("brass",(.463,y,-.524),(.053,.009,.005),.0016)
        screw(.441,y,-.521,.0031)
        screw(.484,y,-.521,.0031)
    # One memento held by the visor clip. Leave an off-white contact border.
    with assembly((.379,.197,-.486),roll=-.092):
        box("card",(0,0,0),(.117,.091,.002),.0007)
        sheet("print",11,8,6,lambda u,v:((u-.5)*.108,(v-.5)*.076+.003,.00185))
        box("canvas",(-.011,.047,.0022),(.043,.022,.001),0,roll=-.087)
        box("shadow",(.026,.047,.0028),(.019,.024,.004),.001)
        box("brass",(.026,.047,.0051),(.017,.023,.002),.0007)
        for x in [.021,.031]:screw(x,.051,.0063,.0022,False)
    finish("Wiring")


def blade():
    with assembly(WIPER):
        # Blade points up in its own coordinate system. The servo turns
        # about +Z. A swept rubber edge, two pressure links and exposed spring.
        box("seal",(0,.322,-.009),(.007,.248,.005),.0019)
        box("gunmetal",(0,.322,-.005),(.011,.251,.005),.0019)
        for v in [.211,.433]:
            d=1 if v<.32 else -1
            tube("black",(0,v,-.004),(0,v+d*.081,.007),.0039,n=10)
            tube("black",(0,v+d*.081,.007),(0,.322,.013),.0045,n=10)
            screw(0,v,.0002,.0025)
        box("black",(-.009,.165,.013),(.012,.314,.007),.003)
        box("gunmetal",(.008,.156,.008),(.005,.292,.004),.001)
        for y in [.038,.312]:
            box("gunmetal",(0,y,.014),(.034,.016,.007),.002)
            screw(.007,y,.016,.0032)
        tube("ink",(0,0,-.016),(0,0,.026),.026,n=32)
        tube("aluminium",(0,0,.026),(0,0,.03),.018,n=6,bevel=.001)
    finish("Blade",WIPER)

def face(cell,x,y,z,w,h,round_face=False):
    # All gauges share an atlas. A disk parametrization keeps its corners
    # inside the bezel rather than painting a rectangle over the frame.
    def xy(u,v):
        a,b=2*u-1,2*v-1
        if round_face:return a*sqrt(1-b*b*.5),b*sqrt(1-a*a*.5)
        return a,b
    def surface(u,v):
        s,t=xy(u,v)
        return x+w*s*.5,y+h*t*.5,z
    def uv(u,v):
        s,t=xy(u,v)
        half=.355 if cell==0 else .475
        return (cell%4+.5+s*half)/4,(1-cell//4+.5+t*half)/2
    edges=14 if round_face else 2
    patch("panel",edges,edges,surface,uv)


def dial(index,x,y,r):
    with assembly((x,y,DASH_Z)):
        # Countersunk ring, machined retaining nut, convex protective glass.
        tube("black",(0,0,-.018),(0,0,.003),r+.015,n=72,bevel=.0023)
        turned("gunmetal",[(-.009,r+.012),(.011,r+.011),(.016,r+.007),
                           (.016,r+.004),(.005,r),(-.011,r)],72)
        turned("aluminium",[(.014,r+.006),(.017,r+.005),(.017,r+.004),(.015,r+.004)],72)
        turned("seal",[(.009,r),(.016,r+.0038),(.017,r+.001),(.016,r-.0004)],72)
        turned("brass",[(.0157,r+.0011),(.0177,r+.0006),(.0176,r),(.016,r-.0003)],72)
        face(index,0,0,.0067,r*2.087,r*2.087,True)
        for k in range(4):
            a=tau*(k+.5)/4.
            screw((r+.009)*cos(a),(r+.009)*sin(a),.0141,.0025)
        # Shallow curved glass, supported by the inner lip.
        tube("glass",(0,0,.015),(0,0,.01551),r-.0008,n=56)
    if not index:return
    pivot=x,y,DASH_Z+.009
    finish("Dial"+str(index))
    with assembly(pivot):
        tube("shadow",(0,0,-.003),(0,0,.001),.0081,n=24)
        panel("needle",[(-.0021,-r*.225),(-.0006,r*.799),(.0006,r*.799),(.0021,-r*.225)],.0011,.001)
        box("lamp",(0,r*.643,.00165),(.00165,r*.197,.00068),.00027)
        tube("brass",(0,0,.0016),(0,0,.004),.0058,n=18,bevel=.0005)
        tube("ink",(0,0,.004),(0,0,.0049),.0025,n=16)
    finish(["","Speed","Tach","Reserve"][index],pivot)


def screen(cell,x,y,w,h,z=DASH_Z):
    with assembly((x,y,z)):
        box("gunmetal",(0,0,-.009),(w+.031,h+.033,.028),.007)
        box("seal",(0,0,.003),(w+.02,h+.022,.014),.004)
        box("shadow",(0,0,.011),(w+.007,h+.008,.009),.003)
        face(cell,0,0,.0158,w,h)
        box("glass",(0,0,.0163),(w+.001,h+.001,.00068),.00018)
        for sx in [-1,1]:
            for sy in [-1,1]:
                screw(sx*(w+.015)*.5,sy*(h+.015)*.5,.009,.0026)


def switch(x,y,button,mat,flip):
    pivot=x,y,DASH_Z+.008
    with assembly(pivot):
        tube("seal",(0,0,-.012),(0,0,.006),.0148,n=24)
        tube("aluminium",(0,0,.005),(0,0,.009),.0106,n=6,bevel=.0006)
        tube("shadow",(0,0,.009),(0,0,.013),.0069,n=18)
        if button:
            tube(mat,(0,0,.013),(0,0,.026),.0075,.0078,n=22,bevel=.002)
        else:
            tube("aluminium",(0,0,.012),(0,flip*.012,.033),.0036,.0049,n=12)
            tube(mat,(0,flip*.012,.033),(0,flip*.016,.041),.0057,n=16,bevel=.001)


def dashboard():
    box("coating",(0,-.352,-.609),(2.05,.414,.082),.013)
    box("gunmetal",(0,-.154,-.594),(1.202,.018,.074),.004)
    # A split crash pad shelters the dial faces and leaves the central sight clear.
    for side in [-1,1]:
        with assembly((side*.362,-.135,-.556)):
            box("pad",(0,0,0),(.306,.033,.072),.013)
            box("leather",(0,.006,.033),(.306,.0035,.004),.0011)
            for j in range(27):
                box("thread",((j-13)*.011,.003,.0334),(.0063,.0009,.0014),.0003)
            for i in [-1,1]:
                box("black",(i*.124,0,0),(.016,.034,.073),.008)
                screw(i*.124,0,.036,.0037)
    box("black",(.003,-.144,-.568),(.449,.018,.047),.006)
    box("brass",(.003,-.143,-.541),(.438,.0025,.007),.0008)
    for x in [-.493,-.331,-.18,-.029,.116,.231,.383,.486]:
        box("shadow",(x,-.248,-.567),(.003,.18,.006),.0004)
        for y in [-.166,-.264]:
            screw(x+.010,y,-.562,.0045,False)
    # Each removable gauge has a thin service plate below it, with a rolled
    # lip that catches the light coming in past the opened top hatch.
    for index,(x,y,r) in enumerate(DIALS):
        w=2*r+.029
        box("green",(x,y-.011,-.569),(w,.169,.011),.004)
        box("gunmetal",(x,y-r-.017,-.563),(w-.005,.006,.006),.0017)
        for side in [-1,1]:screw(x+side*(r+.0027),y-r-.009,-.562,.0037)
    # Shielded main switch, charging sockets and guarded emergency cutoff.
    box("green",(.438,-.226,-.562),(.094,.136,.026),.006)
    for x in [.407,.468]:
        for y in [-.176,-.261]:screw(x,y,-.547)
    for i in range(6):
        x=.415+(i%2)*.045
        y=-.184-(i//2)*.036
        switch(x,y,i>3,"black" if i<3 else "orange" if i!=4 else "brass",-1 if i==1 else 1)
    for x in [.442,.48]:
        tube("vermilion",(x,-.206,-.554),(x,-.206,-.517),.0028,n=10)
        tube("vermilion",(x,-.206,-.517),(x,-.263,-.512),.0028,n=10)
        tube("vermilion",(x,-.263,-.512),(x,-.263,-.554),.0028,n=10)
    # Optical status lamps. A separate lens can light without illuminating the socket.
    box("gunmetal",(-.253,-.266,-.567),(.121,.038,.016),.004)
    for x,dy,light in [(-.289,0,"on"),(-.252,0,"caution"),(-.215,0,"empty")]:
        tube("black",(x,-.267+dy,-.573),(x,-.267+dy,-.543),.0119,n=24,bevel=.0011)
        tube("brass",(x,-.267+dy,-.544),(x,-.267+dy,-.541),.0097,n=24)
        tube(light,(x,-.267+dy,-.54),(x,-.267+dy,-.535),.0087,.0071,n=24,bevel=.0014)
    screen(4,-.254,-.201,.116,.065)
    screen(5,.303,-.201,.119,.068)
    screen(6,-.359,.216,.137,.032,-.551)
    screen(7,.302,-.267,.109,.017)
    finish("Pulpit")
    for index,(x,y,r) in enumerate(DIALS):
        dial(index,x,y,r)
        if index==0:finish("Receiver")


def build():
    casting()
    conduits()
    blade()
    dashboard()
    bake_rubbing(.054)
    target=Path(__file__).resolve().parents[1]/"godot/assets/cupola.glb"
    bpy.ops.export_scene.gltf(filepath=str(target),export_format="GLB",export_animations=False,
                              export_yup=True,export_vertex_color="ACTIVE",export_cameras=False)


if __name__=="__main__":
    build()
