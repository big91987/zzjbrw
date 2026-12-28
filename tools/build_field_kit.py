"""Bounty hunter's armour, belt, gloves and view models. Y up, -Z forward."""
from math import sqrt
from pathlib import Path

from mesh_parts import (bake_rubbing,Matrix,Vector,assembly,bmesh,box,bpy,cos,finish,loft,palette,pi,point,sin,solid,tau,tube)

palette(
    canvas="75694b", rubber="262524", webbing="a08063", hide="693b23",
    oxblood="78271f", saddle="715039", braid="c1b497", linen="f0dcc1", ruby="9c231d", red="8c3022", copper="be6639", gunmetal="414646", blued="313b43", ebony="41251e", optic="428678", nickel="918f82", silver="cbc2b9", visor="292e36",
    paint="d7bf8d", brass="c19453", charcoal="363533", leather="473224",
    black="1f1e1b", wood="6d3922", seam="977851", glow="77e7d9", bead="f69836"
)


def oval(mat,p,axes):
    bm=bmesh.new()
    xf=Matrix.Translation(point(p))@Matrix.Diagonal(Vector((axes[0],axes[2],axes[1],1)))
    bmesh.ops.create_uvsphere(bm,u_segments=22,v_segments=12,radius=1,matrix=xf)
    for face in bm.faces:face.smooth=True
    solid(bm,mat,0)


def wire(mat,points,radius):
    for a,b in zip(points,points[1:]):tube(mat,a,b,radius,n=9)
    for p in points[1:-1]:oval(mat,p,(radius,)*3)


def utility_belt():
    # Belt follows the profile of the tailored coat, with brass keepers on
    # the outside and a cutaway over each thigh for the riding position.
    def ring(y,r):
        return [(.208*r*cos(a),y-.007*cos(a)+.053,.186*r*sin(a)-.006) for a in [i*tau/48 for i in range(48)]]
    loft("leather",[ring(-.014,.968),ring(-.006,1.),ring(.048,1.),ring(.053,.97)],True,.003)
    for y in (.003,.041):
        loft("hide",[ring(y,1.011),ring(y+.005,1.011)],True,.001)
    with assembly((-.009,.076,.19),yaw=-.049):
        box("charcoal",(0,0,0),(.089,.059,.013),.004)
        box("nickel",(0,0,.009),(.101,.066,.012),.004)
        box("leather",(0,0,.016),(.073,.046,.013),.004)
        tube("brass",(.006,0,.021),(.04,0,.021),.003)
    # Twin speedloader pouches. Round the flaps and set the snaps proud.
    for a in (.432,.897):
        with assembly((.209*cos(a),.03,.182*sin(a)),yaw=pi*.5-a):
            box("leather",(0,-.018,0),(.081,.115,.051),.015)
            box("hide",(0,.013,.01),(.084,.067,.046),.012)
            box("leather",(0,-.011,.035),(.024,.056,.007),.002)
            tube("brass",(0,-.028,.036),(0,-.028,.044),.007,n=14,bevel=.001)
    # Double-wall holster. Keep the throat open and leave space for the rib
    # above the revolver barrel, including the front sight near the muzzle.
    with assembly((-.201,-.084,.004),tilt=-.197,roll=-.079):
        def profile(y,w,d):
            return [(.039*w*cos(t)-.007,y,d*sin(t)) for t in [k*tau/24 for k in range(24)]]
        loft("leather",[profile(y,w,d) for y,w,d in [
            (-.161,.76,.036),(-.144,.87,.047),(-.061,.958,.065),(.042,1.097,.078),
            (.053,1.1,.08),(.053,.965,.074),(.037,.951,.073),(-.136,.773,.042)]],True,.0013)
        edge=profile(.045,1.113,.081)
        wire("hide",edge+[edge[0]],.0046)
        box("hide",(.0,.084,0),(.029,.105,.092),.009)
        wire("seam",[(-.041,-.129,.014),(-.043,-.064,.026),(-.044,.02,.044)],.00168)
        for z in [-.03,.03]:
            box("leather",(-.021,.074,z),(.012,.118,.025),.003)
            tube("brass",(-.024,.084,z),(-.032,.084,z),.005,n=12)
    # Bar keepers hold the two runs of belt against the coat. Leave the
    # centre seam and the split of the coat visible below the waist.
    for a in [-pi*.5, -2.19, -.949, 2.52, 1.945, 1.251]:
        with assembly((.209*cos(a),.073-.007*cos(a),.184*sin(a)-.006),yaw=pi*.5-a):
            box("hide",(.0,.0,.0),(.027,.081,.018),.003)
            if abs(a+pi*.5)<.02:
                box("nickel",(.0,.0,.011),(.031,.076,.01),.002)
                box("leather",(.0,.0,.016),(.018,.072,.006),.001)
            else:
                tube("brass",(0,.027,.009),(0,.027,.012),.004,n=12)
    finish("Belt")


def headband():
    # Curved forehead guard in three articulated plates, recessed leather
    # lining and slotted studs. Local to the head, just above the brows.
    def height(t):
        return .092+.004*sin(t)
    def panel(a,b,half,depth):
        sections=[]
        for i in range(21):
            t=a+(b-a)*i/20
            sections.append([((.088+dr)*sin(t),height(t)+dh,(.118+dr)*cos(t)-.007)
                             for dr,dh in [(0,-half),(depth,-half),(depth,half),(0,half)]])
        return sections
    loft("leather",panel(-1.58,1.58,.017,.0025),True,.001)
    for a,b in [(-1.32,-.749),(.749,1.32)]:
        loft("gunmetal",panel(a,b,.012,.0036),True,.0011)
    loft("silver",panel(-.732,.732,.0136,.0045),True,.0013)
    for t in [-.482,.482]:
        with assembly((.0925*sin(t),height(t),.1225*cos(t)-.007),yaw=t):
            tube("gunmetal",(0.,0.,0.),(0.,0.,.0028),.0064,n=18,bevel=.0007)
            tube("silver",(0.,0.,.0028),(0.,0.,.005),.0051,n=18,bevel=.0009)
            box("charcoal",(0.,0.,.005),(.005,.0011,.0006),0.,roll=.436)
    finish("BrowPlate")


def goggles():
    # A wide band loops around the collar. Each folded end is caught
    # between the two cheeks of its buckle, below the turned lapel.
    for s in [-1,1]:
        path=[(.076,.305,.064),(.099,.314,.107),(.098,.32,.143),(.083,.33,.169),
              (.076,.323,.187),(.067,.31,.192)]
        loft("leather", [[((x+w)*s,y+h+s*.006,z) for w,h in
             [(-.005,-.014),(.005,-.014),(.005,.014),(-.005,.014)]] for x,y,z in path],True,.0014)
        with assembly((.079*s,.33+.006*s,.181),tilt=-.65,yaw=.52*s):
            box("charcoal",(0,0,0),(.029,.032,.014),.004)
            box("nickel",(0,0,.008),(.023,.03,.011),.003)
            box("leather",(0,0,.014),(.013,.022,.004),.001)
        with assembly((.040*s,.313+.006*s,.193),yaw=.24*s,tilt=-.336,roll=.108):
            oval("rubber",(0.,0.,-.005),(.04,.038,.016))
            for mat,r,z,h in [("charcoal",.036,-.003,.011),("nickel",.035,.003,.007),
                               ("gunmetal",.033,.007,.006),("nickel",.0325,.012,.004)]:
                tube(mat,(0,0,z),(0,0,z+h),r,n=40,bevel=.0011)
            oval("ruby" if s>0 else "visor",(0,0,.012),(.030,.030,.011))
            for i in range(12):
                a=i*tau/12
                box("gunmetal",(.035*cos(a),.035*sin(a),.006),(.002,.005,.006),.0006,roll=a)
            # Side catches go through the leather strap.
            box("leather",(.039*s,.0,.0),(.016,.022,.014),.002)
            tube("nickel",(.039*s,.0,.005),(.039*s,.0,.011),.0048,n=12,bevel=.0007)
    wire("gunmetal",[(-.018,.316,.204),(-.008,.324,.209),(.007,.326,.209),(.016,.321,.207)],.0045)
    wire("nickel",[(-.012,.307,.208),(-.003,.311,.212),(.01,.31,.21)],.002)
    finish("Goggles")


def shoulder(s):
    # Piped folded leather epaulettes over the cloth sleeves.
    def section(t,y):
        w=.092+.012*t
        return [(-.053*s+t*s*.098,y-.056*(z/w)**2,z) for z in [-w,-.59*w,0.,.59*w,w]]
    # Fit the lining to the outer curve. A domed shoulder pad protrudes
    # through the folded edge when seen along the seam.
    rows=[]
    backing=[]
    for k in range(10):
        t=k/9.
        y=.065+.023*sin(t*pi*.77)
        rows.append(section(t,y)+section(t,y-.031)[::-1])
        backing.append(section(t,y-.031)+section(t,y-.041)[::-1])
    loft("leather",backing,True,.002)
    loft("saddle",rows,True,.003)
    for k in [0,4]:
        wire("leather",[r[k] for r in rows],.003)
    for row in (rows[0],rows[-1]):
        wire("leather",row[:5],.003)
    tube("gunmetal",(.008*s,.078,0),(.008*s,.094,0),.014,n=20,bevel=.002)
    tube("brass",(.008*s,.094,0),(.008*s,.097,0),.009,n=18,bevel=.001)
    if s<0:
        # Small steel buckle and a unit patch on the other sleeve.
        tube("hide",(-.109,0,0),(-.155,0,.001),.078,.076,n=36,bevel=.003)
        for x,r in ((.11,.079),(.149,.0775)):
            tube("leather",(-x,0,.0005),(-x-.005,0,.0005),r,n=36,bevel=.0013)
        for x,r in ((.118,.0784),(.144,.0774)):
            tube("seam",(-x,0,.0005),(-x-.0016,0,.0005),r,n=36,bevel=.0004)
        box("leather",(-.133,.067,0),(.09,.019,.088),.007)
        box("nickel",(-.133,.079,0),(.073,.012,.072),.007)
        box("blued",(-.133,.087,0),(.054,.008,.055),.004)
        for x in (-.145,-.132,-.119):
            box("paint",(x,.092,0),(.006,.005,.036),.001,yaw=-.4)
        finish("SleeveBadge")
        return
    # Three strands twisted around a slack shoulder cord. Build a single
    # swept braid instead of a chain of overlapping rings.
    def arch(t):
        return Vector((-.032+.153*sin(t*pi),.044+.036*sin(t*pi),.104*cos(t*pi)))
    for k in range(3):
        strand=[]
        for j in range(181):
            t=j/180
            at=arch(t)
            tangent=(arch(t+.001)-arch(t-.001)).normalized()
            l=tangent.cross(Vector((0.,1.,0.))).normalized()
            m=l.cross(tangent)
            a=tau*(t*11.+k/3.)
            axis=l*cos(a)+m*sin(a)
            strand.append([tuple(at+axis*.0062+.0058*(l*cos(q)+m*sin(q))) for q in [tau*i/7 for i in range(7)]])
        loft("braid" if k!=1 else "linen",strand,True)
    for z in [-.104,.104]:
        tube("nickel",(-.052,.038,z),(-.016,.044,z),.015,n=18,bevel=.002)
        wire("leather",[(-.03,.043,z),(-.051,.033,z*.83),(-.032,.043,z*.64)],.01)
    finish("ShoulderCord")


def bracer():
    # Ox-blood leather cuffs and a worn steel buckle.
    tube("red",(-.16,0,.024),(-.239,0,.032),.066,.059,n=28,bevel=.004)
    for x,r in [(.148,.069),(.216,.064)]:
        tube("leather",(-x,0,.028),(-x-.019,0,.028),r,n=28,bevel=.002)
        box("nickel",(-x-.009,.0,.028+r),(.026,.026,.006),.003)
        box("leather",(-x-.009,.0,.033+r),(.017,.019,.005),.001)
    finish("Bracer")


def knee():
    for y,r in [(.042,.082),(.131,.08),(.188,.083)]:
        tube("leather",(0,y,-.018),(0,y+.027,-.018),r,r-.005,n=24,bevel=.003)
        for s in [-1,1]:
            box("nickel",(s*(r-.003),y+.013,-.012),(.012,.032,.035),.003)
            box("hide",(s*r,y+.013,-.012),(.013,.018,.018),.002)
    # The floating knee shell is rigid. The boot below bends at the ankle.
    def panel(y,w,z):
        return [(-w,y,z-.038),(-.79*w,y,z-.012),(0,y,z),(.79*w,y,z-.012),(w,y,z-.038),(.72*w,y,z-.057),(-.72*w,y,z-.057)]
    loft("leather",[panel(-.063,.053,.079),panel(-.025,.085,.102),panel(.091,.08,.093),panel(.13,.051,.071)],True,.005)
    loft("gunmetal",[panel(-.05,.045,.091),panel(-.018,.077,.109),panel(.061,.075,.112),panel(.107,.051,.093)],False,.006)
    for y in [-.018,.003,.024,.045,.066,.087]:
        w=.048-.137*abs(y-.035)
        z=.112-.4*max(0.,y-.061)
        wire("rubber",[(-w,y,z-.006),(0,y,z+.001),(w,y,z-.006)],.0047)
        wire("blued",[(-w,y-.005,z-.006),(0,y-.005,z+.002),(w,y-.005,z-.006)],.0023)
    for s in [-1,1]:tube("brass",(.062*s,.063,.096),(.062*s,.063,.104),.005,n=10)
    finish("Knee")


def glove(right,rest):
    # Articulated curved fingers with padded joints and reinforced backs.
    def finger(path,r):
        for k,(a,b) in enumerate(zip(path,path[1:])):
            tube("oxblood",a,b,r*(1-.084*k),r*(.94-.084*k),n=12,bevel=.0012)
        for k,q in enumerate(path):
            oval("oxblood",q,(r*(1.-.053*k),)*3)
    if right:
        oval("oxblood",(.033,-.053,.039),(.028,.053,.072))
        oval("rubber",(.052,-.047,.038),(.014,.039,.048))
        for i in range(3):
            y=-.048-.022*i
            z=.004+.007*i
            finger([(.041,y,z),(.019,y,z-.022),(-.009,y,z-.021),(-.025,y+.003,z-.007)],.0134-.00083*i)
            oval("hide",(.048,y,z),(.015,.011,.014))
        finger([(.039,-.023,-.003),(.031,-.019,-.043),(.018,-.016,-.059),(.001,-.009,-.055)],.011)
        finger([(.014,-.032,.078),(-.022,-.023,.052),(-.028,-.011,.014),(-.023,-.023,-.016)],.016)
        wrist=(.042,-.071,.092)
        end=(.068,-.101,.141)
        elbow=(.237,-.242,.377)
    else:
        z=rest
        oval("oxblood",(-.027,-.052,z),(.047,.035,.066))
        oval("rubber",(-.033,-.077,z),(.035,.016,.057))
        for i in range(4):
            k=z-.041+i*.025
            finger([(-.035,-.059,k),(.008,-.063,k-.003),(.033,-.044,k-.006),(.029,-.017,k-.008)],.0137-i*.00063)
            oval("hide",(.001,-.071,k),(.016,.012,.011))
        finger([(-.047,-.046,z+.032),(-.044,-.011,z-.007),(-.039,.002,z-.04),(-.03,.003,z-.064)],.0165)
        wrist=(-.064,-.072,z+.071)
        end=(-.079,-.098,z+.117)
        elbow=(-.224,-.243,z+.418)
    tube("oxblood",wrist,end,.043,.05,n=24,bevel=.006)
    mix=lambda a,b,t:tuple((1.-t)*x+t*y for x,y in zip(a,b))
    tube("webbing",mix(wrist,end,.36),mix(wrist,end,.81),.049,.052,n=24,bevel=.002)
    for i in range(3):
        tube("seam",mix(wrist,end,.151+i*.084),mix(wrist,end,.173+i*.084),.046,n=24,bevel=.0003)
    return wrist,end,elbow


def sleeve(wrist,end,elbow):
    a=Vector(end)
    b=Vector(elbow)
    axis=(b-a).normalized()
    edge=axis.cross(Vector((0.,1.,0.))).normalized()
    other=edge.cross(axis)
    rows=[]
    for i in range(25):
        p=i/24
        q=a.lerp(b,p)
        r=.049+.031*sqrt(p)+.003*sin(p*41.1)
        rows.append([tuple(q+(edge*cos(t)+other*sin(t))*(r+.004*cos(5*t-4*p)+.003*sin(t*7+p*45.))) for t in [k*tau/24 for k in range(24)]])
    loft("webbing",rows,True)
    for i in [.021,.09,.238]:
        tube("leather" if i==.09 else "canvas",a.lerp(b,i),a.lerp(b,i+.038),.058+.047*i,.059+.047*i,n=24,bevel=.002)


def shared_hands():
    hands=[]
    for name,right,z in [("Grip",True,.0),("Support",False,-.237),("Brace",False,.006)]:
        hands.append(glove(right,z))
        finish(name)
        sleeve(*hands[-1])
        finish(name+"Sleeve")


if __name__=="__main__":
    from armaments import sidearm, scattergun, carbine, induction, spent
    utility_belt()
    shoulder(1)
    shoulder(-1)
    bracer()
    headband()
    goggles()
    with assembly((0,0,0),yaw=pi):knee()
    shared_hands()
    sidearm()
    scattergun()
    carbine()
    induction()
    spent()
    bake_rubbing(.068)
    out=Path(__file__).resolve().parents[1]/"godot/assets/field_kit.glb"
    bpy.ops.export_scene.gltf(filepath=str(out),export_format="GLB",export_animations=False,export_vertex_color="ACTIVE")
