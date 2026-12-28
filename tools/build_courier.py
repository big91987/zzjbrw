"""The post rider's rebuilt flat-twin. Godot axes, dimensions in metres.
Wheel, swing arm, sliders, yoke, dial and prop stand have working pivots.
"""
from math import cos,sin,pi,tau,atan2,hypot,exp
from pathlib import Path

from coachwork import emboss, lamp_glass
from mesh_parts import (
    Vector, assembly, bake_rubbing, bmesh, box, bpy, finish, loft, fabric,
    palette, panel, point, solid, tube, turned
)

palette(
    enamel="27443e", pinstripe="f2d78e", cream="d9c9aa", oxide="ac4223",
    black="212627", rubber="242323", iron="565650", alloy="979894", nickel="cccdcc", header="bebfb8",
    brass="c0924a", leather="975033", bag="643524", edge="371f19",
    thread="ddc299", tail="d62c14", head="fff6dc", turn="ed8423", lamp="b4dbbc",
    glass="79a3ac", dial="161914", hole="0f1010", cloth="716946", hem="a69869", jacket="4e5144"
)

FRONT=(0,.347,-.755)
REAR=(0,.347,.736)
HEAD=(0,.914,-.493)
SWING=(0,.416,.292)
STAND=(-.134,.341,.27)
INSTRUMENT=(0,1.101,-.476)
TILT=-.991


def spline(points, sub):
    """Interpolate both the axis and the varying width of pressed silhouettes."""
    pts=list(map(Vector,points))
    samples=[]
    for i in range(len(pts)-1):
        a,b,c,d=pts[max(0,i-1)],pts[i],pts[i+1],pts[min(i+2,len(pts)-1)]
        for j in range(sub):
            t=j/sub
            samples.append((2*b+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*(b-c)+d-a)*t*t*t)*.5)
    samples.append(pts[-1])
    return samples


def path(mat,points,r=.007,n=8,sub=3):
    """Round tube through tangent-continuous sections, including tight U bends."""
    samples=spline(points,sub)
    sections=[]
    v=None
    for i,p in enumerate(samples):
        axis=(samples[min(i+1,len(samples)-1)]-samples[max(0,i-1)]).normalized()
        v=axis.orthogonal().normalized() if v is None else (v-axis*v.dot(axis)).normalized()
        w=axis.cross(v)
        sections.append([tuple(p+r*(v*cos(k*tau/n)+w*sin(k*tau/n))) for k in range(n)])
    loft(mat,sections,True)


def lathe(mat,profile,segments=48,start=0,end=tau):
    """Revolve a closed rubber or metal cross-section about the wheel axle."""
    bm=bmesh.new()
    rows=[]
    full=end-start>=tau-.0001
    for i in range(segments if full else segments+1):
        a=start+(end-start)*i/segments
        row=[bm.verts.new(point((x,r*cos(a),r*sin(a)))) for x,r in profile]
        rows.append(row)
    for i in range(0 if full else 1,len(rows)):
        for k in range(len(profile)):
            f=bm.faces.new((rows[i-1][k-1],rows[i-1][k],rows[i][k],rows[i][k-1]))
            f.smooth=True
    if not full:
        bm.faces.new(rows[0]);bm.faces.new(rows[-1])
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    for e in bm.edges:e.smooth=e.calc_face_angle(0)<.81
    solid(bm,mat,0)


def hoop(mat,r,thick,offset=0,n=48,sides=7):
    lathe(mat,[(offset+thick*cos(i*tau/sides),r+thick*sin(i*tau/sides)) for i in range(sides)],n)


def axle(mat,x1,x2,r,n=30,bevel=.0):
    tube(mat,(x1,0,0),(x2,0,0),r,n=n,bevel=bevel)


def tyre(rear):
    w=.080 if rear else .064
    profile=[(-.69,.228),(-.88,.239),(-1.,.271),(-.99,.296),(-.86,.318),
             (-.63,.33),(-.31,.338),(.0,.341),(.31,.338),(.63,.33),(.86,.318),
             (.99,.296),(1,.271),(.88,.239),(.69,.228)]
    lathe("rubber",[(k*w,r) for k,r in profile],72)
    for s in [-1,1]:
        for rad,bias in [(.244,.923),(.257,.972),(.287,1.),(.298,.989)]:
            hoop("black",rad,.00183,s*w*bias,64,5)
        # Raised sidewall makers' marks and staggered chevron blocks.
        for j in range(54):
            a=j*tau/54+(s*.012)
            with assembly((0,0,0),tilt=a):
                box("rubber",(.217*s*w,.34,.003),(.52*w,.012,.027),.0016,roll=-s*.11,yaw=s*.388)
                box("rubber",(.686*s*w,.327,.013),(.49*w,.014,.023),.0016,roll=-s*.432,yaw=-s*.344)
                box("rubber",(.909*s*w,.312,.008),(.231*w,.013,.021),.0014,roll=-s*1.02)
                if j%13<6:box("black",(s*w,.274,0),(.0036,.015,.006),0,tilt=.184)
    # Rolled rim edge, recessed spoke bed, true crossed wire lacing.
    lathe("alloy",[(-w*.801,.224),(-w*.784,.241),(-w*.718,.243),(-w*.672,.229),
                    (w*.672,.229),(w*.718,.243),(w*.784,.241),(w*.801,.224),
                    (w*.581,.219),(w*.414,.214),(-w*.414,.214),(-w*.581,.219)],64)
    for side in [-1,1]:
        hoop("nickel",.237,.0038,side*w*.812,64)
        hoop("iron",.218,.003,side*w*.478,64)
        for j in range(20):
            a=j*tau/20+side*pi/40
            shift=(1 if j%2==0 else -1)*.633
            inner=(side*.047,.062*cos(a+shift),.062*sin(a+shift))
            rim=(side*w*.311,.219*cos(a),.219*sin(a))
            tube("nickel",inner,rim,.00228,n=6)
            tube("brass",Vector(inner).lerp(Vector(rim),.952),rim,.0041,n=6)
    axle("iron",-.066,.066,.055)
    for s in [-1,1]:
        axle("alloy",s*.041,s*.052,.069,32,.002)
        axle("black",s*.05,s*.08,.043,20,.003)
    for s in ([-1] if rear else [1]):
        disc=.116 if rear else .148
        lathe("iron",[(.068*s,.045),(.068*s,disc),(.076*s,disc),(.076*s,.045)])
        hoop("alloy",disc-.002,.0027,.076*s)
        for j in range(20):
            with assembly((0,0,0),tilt=tau*j/20):
                tube("hole",(.075*s,disc-.019,0),(.077*s,disc-.019,0),.0072,n=8)
                if not j%2:
                    tube("brass",(.074*s,.066,.0),(.081*s,.066,0),.008,n=6)
                    box("black",(.0767*s,disc-.047,0),(.0016,.019,.03),.0007,tilt=.44)
    with assembly((-.015,.183,.117),tilt=.567):
        tube("iron",(0,-.031,0),(0,.018,0),.0057,n=8)
        tube("black",(0,-.037,0),(0,-.019,0),.007,n=8)


def mudguard(rear):
    half=.106 if rear else .086
    end=1.831 if rear else 1.097
    start=-1.176 if rear else -1.368
    profile=[(half*cos(i*pi/16),.33+.067*sin(i*pi/16)) for i in range(17)]
    lathe("enamel",profile+[(x,r-.006) for x,r in reversed(profile)],47,start,end)
    for s in [-1,1]:
        x=s*half*.952
        lathe("pinstripe",[(x,.352),(x*.956,.361),(x*.929,.361),(x*.956,.352)],38,start,end)
        lathe("nickel",[(s*half,.33),(s*half,.34),(s*half*1.032,.34),(s*half*1.04,.33)],42,start,end)
        for a in ([.405,1.399] if rear else [-.976,.653]):
            tube("alloy",(s*(half+.016),.009,0),(s*half,.348*cos(a),.348*sin(a)),.0076,n=7)
            tube("nickel",(s*(half-.011),.344*cos(a),.344*sin(a)),(s*(half+.011),.344*cos(a),.344*sin(a)),.011,n=7)


def front_suspension():
    with assembly(FRONT):mudguard(False)
    for s in [-1,1]:
        x=s*.119
        tube("alloy",(x,.317,-.767),(x,.609,-.634),.034,.031,n=18,bevel=.003)
        for y,r,mat in [(.362,.041,"iron"),(.558,.037,"enamel"),(.596,.04,"black")]:
            z=-.755+.462*(y-.347)
            tube(mat,(x,y,z),(x,y+.022,z+.01),r,n=16)
        tube("iron",(.089*s,.347,-.755),(.163*s,.347,-.755),.021,n=14)
        tube("nickel",(.152*s,.347,-.755),(.168*s,.347,-.755),.016,n=6)
        box("brass" if s>0 else "black",(s*.092,.398,-.64),(.046,.127,.068),.012,tilt=-.4)
    path("black",[(.125,.387,-.611),(.141,.472,-.564),(.147,.62,-.561),(.136,.828,-.58)],.006)
    finish("Sliders",FRONT)
    for s in [-1,1]:
        x=s*.119
        tube("nickel",(x,.521,-.675),(x,1.023,-.443),.022,n=24)
        tube("black",(x,.633,-.623),(x,.897,-.501),.028,n=20)
        for j in range(12):
            y=.641+j*.01647
            z=-.755+(y-.347)*.462
            tube("rubber",(x,y,z),(x,y+.011,z+.0051),.033,n=13,bevel=.002)
        for y in [.855,1.015]:
            z=-.755+.462*(y-.347)
            box("iron",(s*.062,y,z),(.162,.034,.069),.012,tilt=.419)
            tube("alloy",(x,y,z),(x,y+.032,z+.0147),.029,n=12,bevel=.003)


def suspension_rear():
    for s in [-1,1]:
        x=s*.126
        tube("black",(x,.416,.292),(x,.348,.737),.026,n=13)
        tube("nickel",(x*.74,.347,.736),(x*1.39,.347,.736),.023,n=6)
        box("enamel",(x,.352,.687),(.049,.077,.158),.018,tilt=.161)
    tube("alloy",(.12,.378,.324),(.122,.347,.736),.042,n=24)
    tube("iron",(.029,.347,.736),(.14,.347,.736),.107,n=32,bevel=.016)
    for j in range(9):
        a=tau*j/9
        y,z=.347+.083*sin(a),.736+.083*cos(a)
        tube("alloy",(.13,y,z),(.151,y,z),.009,n=6)
    box("brass",(-.108,.389,.634),(.069,.086,.065),.008,tilt=.41)
    finish("Swing",SWING)
    for s in [-1,1]:
        x=.154*s
        with assembly((x,.372,.688),tilt=-.348):
            tube("nickel",(0,0,0),(0,.341,0),.016,n=13)
            for start,end in [(-.017,.05),(.244,.362)]:
                tube("black",(0,start,0),(0,end,0),.03,n=16,bevel=.004)
                tube("alloy",(0,start+.011,0),(0,start+.021,0),.031,n=16)
            coil=[(.027*cos(j*tau/10),.049+j*.00218,.027*sin(j*tau/10)) for j in range(92)]
            path("alloy",coil,.005,6,1)
        finish("DamperL" if s<0 else "DamperR",(x,.699,.57))


def steering():
    # Upper fork crown, vibration isolated handlebar, levers and cables.
    front_suspension()
    tube("black",(-.135,.966,-.478),(.135,.966,-.478),.043,n=24)
    for s in [-1,1]:
        x=s*.063
        tube("alloy",(x,.996,-.452),(x,1.048,-.431),.024,n=12)
        box("black",(x,1.046,-.432),(.049,.04,.055),.012)
        for i in [-1,1]:
            z=-.432+i*.019
            tube("alloy",(x,1.056,z),(x,1.076,z),.007,n=6)
        path("nickel",[(0,1.039,-.428),(s*.108,1.039,-.428),(s*.213,1.108,-.41),
                       (s*.306,1.101,-.364),(s*.449,1.08,-.298)],.0136,12)
        with assembly((s*.383,1.091,-.329),yaw=-s*.431,roll=-s*.13):
            axle("rubber",-.079,.079,.022,24,.004)
            for j in range(-7,8):
                x=j*.0097
                axle("black",x-.002,x+.002,.0234,14)
            axle("alloy",.081*s,.088*s,.021,17,.002)
            axle("black",-.119*s,-.077*s,.038,14,.005)
            box("oxide",(-.092*s,.018,.031),(.018,.011,.016),.002)
            box("black",(-.098*s,.005,-.055),(.041,.054,.059),.007)
            path("alloy",[(-s*.084,0,-.056),(-s*.038,-.002,-.091),(s*.049,-.009,-.079),
                          (s*.091,-.015,-.05)],.007,9)
            tube("nickel",(-s*.091,.032,-.062),(-s*.091,-.032,-.062),.008,n=7)
            tube("nickel",(s*.085,-.013,-.053),(s*.096,-.017,-.048),.011,n=12)
        path("black",[(.289*s,1.097,-.394),(.224*s,.966,-.527),(.126*s,.901,-.523),
                      (.087*s,.867,-.413),(.042*s,.842,-.304)],.0066)
        tube("iron",(.279*s,1.091,-.402),(.274*s,1.154,-.411),.013,n=11)
        path("nickel",[(.274*s,1.153,-.411),(.295*s,1.246,-.429),(.365*s,1.31,-.448),
                        (.397*s,1.304,-.443)],.0075,9)
        with assembly((.407*s,1.307,-.434),tilt=-.107,yaw=-s*.34):
            tube("black",(0,0,-.026),(0,0,.005),.051,.068,n=32,bevel=.004)
            tube("nickel",(0,0,0),(0,0,.011),.069,n=32,bevel=.002)
        tube("iron",(.093*s,.859,-.567),(.2*s,.859,-.585),.012,n=9)
        tube("black",(.202*s,.861,-.552),(.202*s,.861,-.612),.022,.042,n=20)
        tube("nickel",(.202*s,.861,-.608),(.202*s,.861,-.616),.042,.04,n=28,bevel=.002)
        lamp_glass("turn",(.202*s,.861,-.616),.038,.013,pi,10)
    # Bullet lamp with a mesh rock guard and brass centre fastener.
    with assembly((0,.927,-.62),tilt=-.063):
        for z0,z1,mat,r1,r2 in [(.102,.051,"black",.052,.107),(.051,-.045,"enamel",.107,.132),
                               (-.037,-.061,"nickel",.136,.132),(-.06,-.064,"rubber",.124,.122)]:
            tube(mat,(0,0,z0),(0,0,z1),r1,r2,n=56,bevel=.002)
        lamp_glass("head",(0,0,-.0642),.121,.033,pi,18)
        for i in range(4):
            a=tau*i/4+pi/4
            x,y=.127*cos(a),.127*sin(a)
            tube("iron",(x,y,-.061),(x,y,-.065),.0042,n=12,bevel=.0007)
            box("hole",(x,y,-.065),(.007,.001,.0006),0,roll=a+.491)
        for i in range(-4,5):
            x=.027*i
            h=(.126**2-x*x)**.5
            path("black",[(x,h,-.053),(x,h*.72,-.107),(x,-h*.72,-.107),(x,-h,-.053)],.0035,6)
        tube("black",(-.118,0,-.109),(.118,0,-.109),.0036,n=6)
        for s in [-1,1]:
            tube("black",(.119*s,0,-.109),(.137*s,0,.112),.009,n=7)
    with assembly(INSTRUMENT,tilt=TILT):
        tube("enamel",(0,0,-.11),(0,0,0),.056,.083,n=32)
        tube("nickel",(0,0,-.008),(0,0,.011),.087,n=48,bevel=.003)
        tube("dial",(0,0,.01),(0,0,.012),.077,n=64)
        # Rolled bezel with a black rubber lip and two slotted fasteners.
        with assembly((0,0,.013),yaw=-pi/2):
            hoop("nickel",.081,.0034,0,64,12)
            hoop("rubber",.077,.0014,0,64,8)
            hoop("brass",.009,.001,.008,28,8)
        for k in [-1,1]:
            x=k*.061
            tube("iron",(x,-.054,.01),(x,-.054,.016),.003,n=16)
            box("hole",(x,-.054,.0162),(.005,.001,.0004),0,roll=k*.58)
        tube("iron",(0,0,.012),(0,0,.021),.009,n=28)
        tube("brass",(0,0,.021),(0,0,.023),.007,n=28,bevel=.0007)
        tube("nickel",(0,0,.023),(0,0,.024),.003,n=16)
        box("iron",(0,0,.0241),(.005,.0007,.0005),0,roll=.524)
    # Key barrel and worn leather fob hang below the headstock.
    with assembly((.108,1.047,-.402),tilt=-1.03,yaw=-.24):
        tube("black",(0,0,-.04),(0,0,.002),.021,n=20,bevel=.003)
        tube("nickel",(0,0,.001),(0,0,.006),.017,n=20,bevel=.002)
        tube("iron",(0,0,.005),(0,0,.007),.013,n=16)
        box("black",(0,0,.007),(.014,.0025,.002),0)
        box("brass",(0,0,.013),(.011,.002,.011),.0005)
        box("oxide",(0,0,.027),(.031,.007,.024),.003)
        with assembly((.016,0,.035)):
            hoop("nickel",.012,.0012,0,24)
        with assembly((.017,-.01,.04),roll=.51,tilt=.94):
            box("bag",(0,-.022,0),(.019,.052,.005),.002)
            tube("brass",(0,0,-.004),(0,0,.004),.003,n=12)
            box("leather",(0,-.028,.003),(.014,.024,.001),.0001)
    finish("Bars",HEAD)
    for s in [-1,1]:
        with assembly((.407*s,1.307,-.434),tilt=-.107,yaw=-s*.34):
            tube("glass",(0,0,.009),(0,0,.012),.062,n=32)
    finish("Mirrors",HEAD)
    with assembly(INSTRUMENT,tilt=TILT):
        panel("oxide",[(-.0033,-.011),(.0033,-.011),(.0009,.067),(-.0009,.067)],.018,.002)
    finish("Needle",INSTRUMENT)


def silencer(s):
    # A serviceable exhaust: double clamps, a removable drilled guard,
    # a rolled lip and the hollow return of the tail pipe.
    with assembly((.258*s,.292,.658),yaw=-.091*s,tilt=-.181):
        for a,b,r1,r2,mat in [(-.322,-.287,.037,.037,"iron"),(-.29,-.187,.037,.063,"alloy"),
                              (-.19,.208,.063,.071,"nickel"),(.206,.229,.073,.073,"black"),
                              (.225,.319,.071,.039,"alloy")]:
            tube(mat,(0,0,a),(0,0,b),r1,r2,n=36,bevel=.002)
        turned("iron",[(.315,.037),(.352,.037),(.36,.034),(.36,.029),(.315,.029)],32)
        turned("hole",[(.316,.03),(.316,.027),(.356,.027),(.356,.029)],32)
        tube("hole",(0,0,.318),(0,0,.321),.028,n=32)
        for side in (-1,1):
            z=.158*side
            r=.068+.0032*side
            turned("iron",[(z-.009,r-.003),(z-.009,r+.003),(z+.009,r+.003),(z+.009,r-.003)])
            tube("black",(s*(r-.008),.014,z),(s*.084,.014,z),.012,n=20)
            tube("nickel",(s*.08,.014,z),(s*.09,.014,z),.009,n=6,bevel=.001)
            tube("hole",(s*.089,.014,z),(s*.091,.014,z),.0043,n=6)
            box("iron",(.007,.094,z),(.024,.067,.018),.003)
        mesh=bmesh.new()
        prev=[]
        for j in range(17):
            a=-.48+.092*j
            row=[]
            for i in range(41):
                z=(i-20)*.009
                r=.082+.021*z
                z*=1.-.029*abs((j-8)/8.)**6
                vert=mesh.verts.new(point((s*r*cos(a),r*sin(a),z)))
                row.append(vert)
                slot=6<=i<36 and (i-6)%5<3 and j in [3,4,8,9,13,14]
                if j and i and not slot:
                    face=mesh.faces.new((prev[i-1],prev[i],row[i],row[i-1]))
                    face.smooth=True
            prev=row
        bmesh.ops.delete(mesh,geom=[v for v in mesh.verts if not v.link_faces],context="VERTS")
        bmesh.ops.solidify(mesh,geom=list(mesh.faces),thickness=.0023)
        bmesh.ops.recalc_face_normals(mesh,faces=list(mesh.faces))
        solid(mesh,"alloy",.0007)


def powerplant():
    # Cast crankcase and the two opposed finned cylinders.
    tube("alloy",(0,.411,-.278),(0,.411,.138),.14,.142,n=30,bevel=.016)
    tube("iron",(0,.409,.108),(0,.434,.279),.145,.074,n=20,bevel=.014)
    for i in range(5):
        box("iron",(0,.295-i*.014,-.071),(.171,.012,.264),.005)
    for r,z1,z2,mat in [(.141,-.245,-.267,"iron"),(.127,-.267,-.293,"alloy"),
                       (.102,-.292,-.303,"black"),(.079,-.303,-.318,"alloy")]:
        tube(mat,(0,.41,z1),(0,.41,z2),r,n=24,bevel=.004)
    for s in [-1,1]:
        z=-.153+.019*s
        with assembly((0,.454,z),roll=s*.172):
            axle("iron",.079*s,.336*s,.092,24,.01)
            for j in range(13):
                x=s*(.141+j*.0121)
                axle("alloy",x,x+.006*s,.118 if j>7 else .109,24,.001)
            axle("black",s*.303,s*.323,.119,24)
            axle("alloy",s*.321,s*.384,.114,12,.018)
            axle("iron",s*.381,s*.389,.083,24)
            for j in range(-2,3):
                box("alloy",(s*.39,j*.027,0),(.021,.009,.141-.011*j*j),.003)
            for j in range(6):
                a=j*tau/6
                y,b=.096*cos(a),.096*sin(a)
                tube("nickel",(.306*s,y,b),(.385*s,y,b),.008,n=6)
            for t in [-1,1]:
                tube("nickel",(.112*s,-.061,.097*t),(.342*s,-.06,.098*t),.01,n=11)
            tube("cream",(.253*s,.083,0),(.257*s,.153,0),.014,n=9)
            tube("black",(.253*s,.133,0),(.253*s,.169,0),.019,n=9)
            path("hole",[(.253*s,.165,0),(.181*s,.213,.073),(.121*s,.204,.017),(.056*s,.214,.046)],.008,8)
        # Carb, clamps, corrugated air hose and ignition cable.
        tube("iron",(.237*s,.506,z+.077),(.21*s,.495,.091),.037,n=18)
        tube("alloy",(.224*s,.424,.027),(.223*s,.554,.028),.053,.039,n=14,bevel=.008)
        tube("brass",(.222*s,.411,.027),(.222*s,.448,.027),.04,n=16)
        path("black",[(.209*s,.497,.082),(.163*s,.506,.161),(.129*s,.573,.198),(.129*s,.64,.216)],.039,12)
        for i in range(6):
            y=.545+i*.018
            tube("iron",(.132*s,y,.192),(.132*s,y+.009,.198),.047,n=14)
        path("rubber",[(.217*s,.552,.017),(.228*s,.631,.031),(.173*s,.738,-.049)],.0056)
        # Exhaust runs UNDER the rider's boots. Heat bands age toward the bend.
        path("header",[(s*.299,.498,z-.054),(s*.299,.48,z-.161),(s*.304,.409,-.388),
                       (s*.319,.258,-.286),(s*.321,.22,.017),(s*.289,.231,.334),(s*.249,.261,.486)],.027,16,5)
        silencer(s)
        path("black",[(s*.069,.657,-.36),(s*.409,.655,-.362),(s*.462,.56,-.331),
                      (s*.452,.342,-.302),(s*.371,.282,-.258),(s*.081,.283,-.249)],.0153,9)
        for j in range(5):
            tube("leather",(.456*s,.439+.023*j,-.32),(.457*s,.454+.023*j,-.32),.019,n=8)
        tube("iron",(.091*s,.274,.066),(.36*s,.274,.066),.019,n=9)
        for i in range(7):
            x=(.235+i*.018)*s
            tube("rubber",(x,.274,.066),(x+s*.014,.274,.066),.027,n=9)
        tube("nickel",(.206*s,.294,.076),(.328*s,.316,-.05),.007,n=8)
        tube("rubber",(.312*s,.318,-.056),(.36*s,.318,-.056),.015,n=9)

def teardrop():
    # A pressed petrol tank with a narrow waist, knee flutes and twin coach lines.
    stations=[(-.434,.041,.859,.036),(-.408,.126,.846,.092),(-.366,.182,.837,.129),
              (-.287,.205,.841,.143),(-.183,.199,.839,.139),(-.067,.154,.828,.112),
              (.021,.13,.799,.089),(.063,.107,.775,.068),(.089,.072,.764,.053),(.104,.028,.749,.032)]
    stations=spline(stations,4)
    rings=[]
    for z,w,y,h in stations:
        row=[]
        for i in range(48):
            a=tau*i/48
            row.append((w*sin(a)*(1.-.11*cos(a)),y+h*cos(a),z))
        rings.append(row)
    loft("enamel",rings,True)
    for s in [-1,1]:
        for a,th in [(.468,.0052),(.563,.0022),(2.209,.0024)]:
            path("pinstripe",[(s*w*sin(a)*(1.-.11*cos(a)),y+h*cos(a),z) for z,w,y,h in stations[4:-4]],th,8,1)
        path("black",[(s*w*.75,y-h*.83,z) for z,w,y,h in stations],.009,8,1)
        # Winged envelope stamped into a porcelain medallion, no shop text.
        with assembly((s*.204,.836,-.253),yaw=.093*s):
            for x1,x2,r,mat in [(-.006,.004,.071,"nickel"),(.004,.009,.065,"brass"),(.009,.012,.058,"enamel")]:
                axle(mat,s*x1,s*x2,r,32)
            box("cream",(.014*s,0,0),(.004,.053,.078),.001)
            for k in [-1,1]:
                tube("oxide",(.017*s,.024,.036*k),(.017*s,-.008,0),.0039,n=6)
                tube("oxide",(.017*s,-.024,.036*k),(.017*s,-.003,.009*k),.002,n=6)
            for j in range(3):
                z=.093-j*.009
                y=.033-j*.016
                tube("brass",(.006*s,y,.059),(-.021*s,y+.014,2*z-.049),.004,n=8)
        with assembly((.153*s,.803,-.064),yaw=.432*s,roll=.084*s):
            box("rubber",(0,0,0),(.022,.11,.193),.01)
            for j in range(5):
                box("black",(.012*s,-.031+.016*j,0),(.008,.008,.172-.009*abs(j-2)),.002)
    with assembly((0,.978,-.245),tilt=-pi/2,roll=.117):
        tube("black",(0,0,-.014),(0,0,.006),.064,n=48,bevel=.003)
        turned("nickel",[(.005,.061),(.011,.061),(.013,.057),(.013,.043),(.006,.043)],56)
        tube("rubber",(0,0,.004),(0,0,.013),.044,n=48)
        tube("alloy",(0,0,.012),(0,0,.018),.04,n=48,bevel=.002)
        for j in range(6):
            a=j*tau/6
            x,y=.052*cos(a),.052*sin(a)
            tube("iron",(x,y,.012),(x,y,.014),.0038,n=12)
            tube("hole",(x,y,.013),(x,y,.0141),.002,n=6)
        box("iron",(0,.024,.019),(.031,.008,.006),.001)
        tube("brass",(-.018,.024,.022),(.018,.024,.022),.003,n=12)
        box("nickel",(0,.004,.021),(.026,.033,.008),.003)
        tube("brass",(0,-.009,.023),(0,-.009,.027),.012,n=28,bevel=.0016)
        box("hole",(0,-.009,.027),(.003,.015,.0009),.0003,roll=.382)


def saddle():
    data=[(.032,.066,.768,.037),(.082,.125,.754,.051),(.163,.162,.748,.054),
          (.251,.181,.758,.055),(.358,.192,.789,.057),(.405,.184,.812,.052),
          (.441,.159,.827,.038),(.464,.096,.821,.028)]
    # The full leather cover is pulled into eight stitched transverse
    # channels. They flatten towards each side of the welt.
    sections=spline(data,10)
    def cover(z,w,y,h,a):
        ridge=exp(-((z-.235)/.181)**6)
        roll=sin(pi*(z-.085)/.0358)
        stitch=ridge*(.0034*roll**2-.0051*exp(-9.*roll**2))
        return w*sin(a),y+h*cos(a)+stitch*max(0.,cos(a))**3,z
    loft("leather",[[cover(*row,i*tau/44) for i in range(44)] for row in sections],True)
    for s in (-1,1):
        path("edge",[cover(*row,s*1.632) for row in sections],.006,8,1)
        path("hem",[cover(*row,s*1.288) for row in sections],.0027,8,1)
        for j in range(1,len(sections)-2,2):
            a=cover(*sections[j],s*1.151)
            b=cover(*sections[j+1],s*1.151)
            tube("thread",a,b,.0012,n=5)
        tube("iron",(.135*s,.691,.258),(.134*s,.759,.401),.009,n=8)
        for k in [18,28,38,48,58]:
            z,w,y,h=sections[k]
            tube("brass",(s*(w-.009),y-.013,z),(s*(w+.002),y-.013,z),.0044,n=12,bevel=.0012)
    box("edge",(0,.701,.232),(.22,.037,.394),.018,tilt=-.106)


def pannier(s):
    # Leather gussets, a rolled flap, saddle stitching and double brass clasps.
    with assembly((s*.226,.592,.749),tilt=.037*s):
        # The soft gussets pinch above and below the mail. A rolled lid
        # folds down from the inboard edge, under two separate keeper belts.
        def rounded(q):
            return q / max(abs(q),.0001)**.638
        stations=[(-.151,.053,.165),(-.144,.071,.182),(-.124,.086,.202),
                  (-.063,.097,.211),(.034,.095,.202),(.102,.088,.193),
                  (.124,.079,.182),(.135,.067,.174)]
        body=[]
        for y,w,d in spline(stations,3):
            ring=[]
            for i in range(40):
                a=i*tau/40
                pleat=.0016*sin(3.*a+66.*y)+.00193*cos(9.*a-14.*y)
                crease=.011*exp(-((y-.022)/.037)**2)*sin(a)**10
                ring.append(((w+pleat)*rounded(cos(a)),y,(d-crease)*rounded(sin(a))))
            body.append(ring)
        loft("bag",body,True)
        for at in [3,13,23,33]:
            path("edge",[r[at] for r in body],.0036,8,1)
        profile=spline([(-.081,.091),(-.082,.135),(-.061,.152),(.011,.16),
                        (.078,.157),(.102,.141),(.106,.102),(.108,.032),(.109,.006)],4)
        def flap(i,t):
            x,y=profile[i]
            fold=exp(-((abs(t)-.616)/.173)**2)
            crown=(1.-t*t)*.005-.003*fold
            lip=(i/(len(profile)-1))**8
            return s*(x+crown),y+crown+.014*t*t*lip,.211*t*(1.-.065*lip)
        edge=len(profile)-1
        cover=[[flap(i,j/10.-1.) for j in range(21)] for i in range(edge+1)]
        fabric("leather",20,edge,lambda u,v:cover[round(v*edge)][round(u*20)],.0076)
        for side in (-1,1):
            path("edge",[flap(i,side) for i in range(edge+1)],.0042,8,1)
            for i in range(0,edge-1,2):
                a,b=[Vector(flap(k,side*.943)) for k in [i,i+1]]
                shift=Vector((.004*s,.003,0.))
                tube("thread",a+shift,b+shift,.00145,n=6)
        path("edge",[flap(edge,i/14.-1.) for i in range(29)],.0048,8,1)
        for j in range(25):
            z=(j-12.37)*.0151
            y=.023+.009*(z/.186)**2
            tube("thread",(.117*s,y,z),(.117*s,y,z+.0105),.00143,n=6)
        for side in [-1,1]:
            z=.127*side
            # Thick hide through the brass frame. Rounded tongue, pin and
            # adjustment holes are separate from the stitched keeper.
            rings=[]
            for x,y in [*profile[:27],(.108,.046),(.11,.01),(.111,-.02),
                        (.1,-.053),(.097,-.077),(.096,-.087)]:
                width=.013 if y<-.08 else .021
                rings.append([(s*(x+.012+dx),y+.01,z+width*dz)
                              for dx,dz in [(-.005,-1),(-.005,1),(.005,1),(.005,-1)]])
            loft("edge",rings,True,.001)
            box("edge",(.101*s,-.071,z),(.019,.106,.036),.005,roll=-.127*s)
            box("bag",(.109*s,-.047,z),(.027,.014,.052),.004)
            for y in [-.026,.027]:
                tube("brass",(.131*s,y,z-.029),(.131*s,y,z+.029),.005,n=12)
            for k in [-1,1]:
                tube("brass",(.131*s,-.026,z+k*.029),(.131*s,.027,z+k*.029),.005,n=12)
            tube("brass",(.134*s,.026,z),(.132*s,-.005,z),.00374,n=10)
            for y in [.041,.059,.077]:
                tube("hole",(.124*s,y,z),(.127*s,y,z),.0036,n=10)
            for x,y in [(.123,.114),(.104,-.108)]:
                tube("brass",((x-.006)*s,y,z),((x+.006)*s,y,z),.0058,n=12,bevel=.001)
            tube("iron",(-s*.062,.126,side*.145),(-s*.102,.193,side*.138),.013,n=8)
        # Riveted post seal, smaller than the enamel tank badge.
        with assembly((s*.113,.085,0),yaw=s*pi/2):
            box("edge",(0,0,.002),(.111,.056,.006),.003)
            box("brass",(0,0,.006),(.101,.044,.003),.002)
            emboss("bag",(0,0,.008),"04-16",.022,.071,.0014)
            for k in [-1,1]:
                tube("iron",(.042*k,0,.007),(.042*k,0,.01),.0032,n=10)
    # Rail under each bag and the rear wheel guard.
    path("black",[(.145*s,.613,.362),(.139*s,.417,.524),(.143*s,.406,.917),
                   (.143*s,.679,.957),(.143*s,.752,.747)],.012,9)


def carrier():
    with assembly(REAR):mudguard(True)
    for s in [-1,1]:
        pannier(s)
        path("black",[(.137*s,.693,.286),(.151*s,.786,.479),(.143*s,.794,.982),
                       (.124*s,.793,1.03),(.0,.793,1.052)],.014,10)
        tube("black",(.139*s,.588,.373),(.134*s,.757,.918),.012,n=10)
        tube("iron",(.119*s,.406,.281),(.129*s,.74,.569),.018,n=10)
        tube("iron",(.134*s,.647,.943),(.127*s,.798,.904),.012,n=8)
    for j in range(5):
        z=.533+j*.107
        tube("iron",(-.144,.795,z),(.144,.795,z),.011,n=9)
    # Blanket rolled around a narrow core, with the overlap trailing
    # behind. The two leather belts compress the cloth beneath the buckles.
    with assembly((0,.895,.768),yaw=-.053):
        def canvas(u,v):
            x=(u-.5)*.439
            a=2.176-3.89*tau*(1.-v)+.045*sin(4.*pi*u)
            pinch=exp(-((abs(x)-.128)/.028)**2)
            r=(.013+.080*v)*(1.-.163*pinch+.029*cos(4*a+u*3.))
            r+=.0014*sin(a*5.+x*71.)+.0011*cos(x*84.-a*2.)
            curl=.0042*cos(a+u*2.)+.003*sin(2.*a+v*4.)
            return x+curl,r*cos(a),r*sin(a)
        fabric("cloth",24,140,canvas,.0173)
        path("hem",[canvas(i/32.,1.) for i in range(33)],.0036,8,1)
        for s in [-1,1]:
            u=.037 if s<0 else .963
            edge=[canvas(u,.755+i*.245/31.) for i in range(32)]
            path("hem",edge,.0027,8,1)
            x=s*.128
            lathe("edge",[(x-.017,.077),(x-.017,.089),(x-.013,.091),
                          (x+.013,.091),(x+.017,.089),(x+.017,.077)],40)
            for side in [-1,1]:
                hoop("bag",.091,.0018,x+side*.014,36,6)
            with assembly((x,.089,.026),tilt=.283):
                box("bag",(0,.001,0),(.032,.007,.101),.003)
                for sign in [-1,1]:
                    box("brass",(.021*sign,.009,0),(.005,.006,.039),.002)
                    box("brass",(0,.009,.019*sign),(.043,.006,.005),.002)
                box("brass",(0,.011,-.003),(.004,.005,.034),.002)
                for j in [-1,1]:
                    tube("hole",(0,.003,j*.031),(0,.005,j*.031),.0026,n=10)
            tube("iron",(x,-.069,-.054),(x,-.106,-.036),.009,n=12)
    box("black",(0,.591,1.032),(.215,.163,.056),.016,tilt=.333)
    with assembly((0,.634,1.066),tilt=.333):
        box("nickel",(0,0,-.005),(.159,.081,.025),.009)
        box("rubber",(0,0,.006),(.147,.073,.009),.004)
        lamp_glass("tail",(0,0,.011),.064,.018,aspect=.51)
        for s in [-1,1]:
            tube("alloy",(.068*s,0,.006),(.068*s,0,.014),.0033,n=12)
    for s in [-1,1]:
        tube("nickel",(0,.608,1.03),(.152*s,.594,1.046),.015,n=12)
        tube("black",(.152*s,.594,1.023),(.152*s,.594,1.066),.029,.034,n=24,bevel=.004)
        tube("alloy",(.152*s,.594,1.063),(.152*s,.594,1.071),.035,n=24,bevel=.002)
        lamp_glass("turn",(.152*s,.594,1.071),.032,.012,segments=10)
    # Follow the tangent of the rear mudguard. The centre of the guard
    # sits farther out than its rolled edge, especially under the plate.
    for s in (-1,1):
        path("black",[(s*.067,.593,1.054),(s*.067,.566,1.09),(s*.067,.531,1.104)],.008,10)
    with assembly((0,.519,1.114),tilt=-.326):
        box("iron",(0,0,0),(.187,.094,.009),.004)
        box("cream",(0,0,.0045),(.178,.087,.002),.001)
        for s in [-1,1]:
            tube("black",(.068*s,.033,.005),(.068*s,.033,.01),.005,n=6)
        emboss("black",(0,-.006,.006),"04-16",.052,.145,.0019)


def chassis():
    for s in [-1,1]:
        x=s*.117
        path("black",[(0,.986,-.456),(s*.051,.734,-.366),(x,.33,-.337),
                      (x,.233,-.214),(x,.247,.196),(x,.469,.31),(s*.103,.714,.289)],.0236,14)
        path("black",[(0,.949,-.433),(.044*s,.754,.006),(x,.674,.251),(.131*s,.749,.579)],.022,10)
        tube("black",(x,.284,.174),(x,.692,-.037),.021,n=14)
        box("enamel",(s*.123,.574,.302),(.073,.207,.238),.034,tilt=-.096)
        for j in range(4):
            box("black",(s*.159,.591-j*.017,.322),(.009,.008,.1),.002)
        tube("nickel",(s*.104,.418,.292),(s*.162,.418,.292),.034,n=12,bevel=.004)
        path("black",[(s*.042,.935,-.419),(s*.08,.789,-.317),(s*.09,.657,-.25),(.107*s,.602,-.134)],.009)
    tube("enamel",(0,.811,-.54),(0,1.006,-.45),.067,n=22)
    tube("black",(-.123,.416,.292),(.123,.416,.292),.038,n=14)
    box("black",(0,.589,.129),(.211,.183,.215),.017)
    powerplant()
    teardrop()
    saddle()
    carrier()
    finish("Frame")
    tube("iron",STAND,(-.412,.072,.441),.015,.012,n=10)
    box("black",(-.414,.067,.442),(.066,.012,.087),.006,roll=-.144)
    tube("alloy",(-.196,.279,.315),(-.117,.248,.24),.007,n=7)
    finish("Stand",STAND)


def gloves():
    for s in [-1,1]:
        with assembly((s*.383,1.091,-.329),yaw=-s*.431,roll=-s*.13):
            tube("edge",(0,.034,.002),(0,.015,.098),.054,.043,n=18,bevel=.015)
            box("black",(0,.068,.026),(.086,.037,.084),.014)
            for i in range(4):
                x=(i-1.5)*.0238*s
                path("edge",[(x,.052,.029),(x,.047,-.009),(x,.024,-.041),
                            (x,-.013,-.04),(x,-.031,-.015)],.013-i*.0005,9)
                box("iron",(x,.062,-.008),(.018,.012,.023),.005,tilt=.38)
            path("bag",[(-.029*s,.03,.079),(-.054*s,.007,.039),(-.047*s,-.031,.017),
                        (-.021*s,-.041,-.01)],.017,9)
            tube("black",(0,.018,.077),(0,.008,.115),.05,.052,n=12,bevel=.003)
            box("bag",(0,.064,.094),(.061,.012,.026),.004)
    finish("Gloves",HEAD)
    # Camera sleeves end at the real cuffs. The seated third-person mesh
    # supplies the animated shoulders and elbows when seen from outside.
    for s in [-1,1]:
        pts=[(.34*s,1.092,-.247),(.334*s,1.083,-.21),(.329*s,1.074,-.187),
             (.332*s,1.048,-.094),(.339*s,1.038,-.078),(.344*s,1.03,-.056),(.374*s,1.041,.073)]
        rings=[]
        for i,(x,y,z) in enumerate(pts):
            r=[.048,.054,.052,.074,.081,.079,.088][i]
            rings.append([(x+r*cos(k*tau/16),y+r*sin(k*tau/16),z+.003*sin(3*k+i)) for k in range(16)])
        loft("jacket",rings,True)
        tube("black",pts[0],pts[1],.051,.056,n=20,bevel=.004)
    finish("Sleeves",HEAD)


def build():
    for name,loc in [("Front",FRONT),("Rear",REAR)]:
        with assembly(loc):tyre(name=="Rear")
        finish(name,loc)
    steering()
    suspension_rear()
    chassis()
    gloves()
    bake_rubbing(.084,smooth_angle=.753)
    dest=Path(__file__).resolve().parents[1]/"godot/assets/courier.glb"
    bpy.ops.export_scene.gltf(filepath=str(dest),export_format="GLB",export_animations=False,
                              export_yup=True,export_vertex_color="ACTIVE",export_cameras=False)


if __name__=="__main__":
    build()
