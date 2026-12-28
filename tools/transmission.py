"""Three-phase line from the turbine hall to the severed southern span.

Coordinates are in metres relative to the switch yard elevation. Each support
and its incoming span share a mesh, keeping the culling bounds local.
"""
from itertools import pairwise
from math import atan2, cos, pi, sin, sqrt

from architecture import cable, pipe
from mesh_parts import assembly, box, panel, tube
from substation import bushing
from town_materials import save

PHASES = (-1, 0, 1)
BASE = 7.46
# centre X, centre Z, surveyed footing, bearing of the local line
YARD = (-58.371, -139.553, 7.46, .636)
BANK = (-15.642, -97.876, 4.891, .533)
HILL = (-.314, -45.631, 12.146, .29)
BREAK = (19.758, 21.545, 7.583, .274)
FALL = (34.782,65.83,7.442,.316)


def place(site,x,y,z=0.):
    dx,dz,h,a=site
    return dx+x*cos(a)+z*sin(a),h-BASE+y,dz-x*sin(a)+z*cos(a)


def bus(side,j):
    return -66.98,13.268,-177-side*7.852+1.618-j*1.174


def strut(a,b,r=.073,metal="frame"):
    tube(metal,a,b,r,n=4)


def duct(origin, yaw, height):
    """Raked cross-arm carried by a pair of concrete poles."""
    x,z=origin
    with assembly((x,0,z),yaw=yaw):
        for d in (-1,1):
            p=1.433*d
            tube("cement",(p,-2.4,0),(p,height+.13,0),.235,.112,n=10)
            box("chipped",(p,.416,0),(.756,.896,.772),.024)
            for y in (.736,5.21,height-2.828):
                tube("iron",(p,y,0),(p,y+.094,0),.251 if y<2 else .215,n=10)
            strut((p,height-3.37,.081),(-p,height,.081),.086)
            strut((p,height-1.55,-.09),(d*2.376,height,-.09))
        box("frame",(0,height,0),(5.46,.191,.262))
        for j in PHASES:bushing(j*2.07,height+.092,0,5)
    return [place((x,z,BASE,yaw),j*2.07,height+.831) for j in PHASES]


def feeder():
    # The two overhead supports clear the cooling cells, stack and pipework.
    a=duct((-86.974,-179.947),-.891,15.35)
    b=duct((-95.832,-162.974),-.557,18.127)
    roof=(-113.028,-152.307,BASE,-.232)
    with assembly(place(roof,7.632,15.864,-.86),yaw=roof[3]):
        box("frame",(0,.34,0),(4.338,.671,1.283),.051)
        for s in [-1,1]:
            strut((s*1.933,.672,0),(s*1.933,1.09,0),.138)
            for i in range(4):
                box("ink",(s*1.624,.174+.121*i,.659),(.571,.054,.084))
        box("zinc",(0,1.054,0),(4.375,.146,.342))
        for j in PHASES:bushing(j*1.603,1.083,0,6)
    for j in PHASES:
        roof_pin=place(roof,7.632+j*1.603,17.813,-.86)
        knots=[bus(1,-j),a[j+1],b[j+1],roof_pin]
        for (p,q),drop in zip(pairwise(knots),(.918,.83,.581)):
            cable(p,q,drop,.031,"ink")


def porcelain(x,y,z,count=10):
    head=y-.139*count-.321
    tube("zinc",(x,y+.04,z),(x,head-.08,z),.049,n=8)
    for j in range(count):
        top=y-.107-j*.139
        tube("bottle",(x,top,z),(x,top-.078,z),.087,.162,n=11)
        tube("jade",(x,top-.079,z),(x,top-.098,z),.162,n=11)
    box("iron",(x,head+.06,z),(.205,.189,.234))
    tube("zinc",(x,head,z-.225),(x,head,z+.226),.079,n=8)
    return x,head,z


def lattice(rings, battered=False):
    """Tapered four-legged trellis with alternating lacing and bolted nodes."""
    for i,(lo,hi) in enumerate(pairwise(rings)):
        bottom,w=lo
        top,v=hi
        for j in range(4):
            with assembly((0,0,0),yaw=j*pi*.5):
                a=(-w,bottom,w)
                b=(w,bottom,w)
                c=(-v,top,v)
                d=(v,top,v)
                strut(a,c,.158 if bottom<7 else .121,"frame")
                strut(c,d,.104,"iron")
                if not battered or (i+j)%5!=2:strut(a,d,.071,"iron")
                if not battered or (i-j)%6!=1:strut(b,c,.093,"rust" if (i*2+j)%7==0 else "frame")
                box("iron",c,(.383,.346,.348),0,yaw=.785)
                if bottom<4:
                    for dx in [-.082,.115]:
                        tube("zinc",(c[0]+dx,top,v+.148),(c[0]+dx,top,v+.291),.041,n=6)
                if i%2==1:
                    k=(0,(bottom+top)*.5,(w+v)*.5)
                    strut(k,(0,top,v),.067)


def base(depth,sections,battered):
    for s in [-1,1]:
        for u in [-1,1]:
            x,z=s*2.683,u*2.683
            box("chipped",(x,-depth*.5+.379,z),(1.416,depth+.733,1.421),.051)
            box("cement",(x,.729,z),(1.616,.221,1.586),.026)
            box("rust",(x,.879,z),(.847,.122,.852),.018)
            for a in [-.313,.313]:
                for b in [-.316,.316]:
                    tube("iron",(x+a,.918,z+b),(x+a,1.056,z+b),.064,n=6)
                    tube("zinc",(x+a,1.054,z+b),(x+a,1.087,z+b),.041,n=7)
    lattice(sections,battered)
    # A faded electrical hazard triangle riveted to the service leg.
    with assembly((-2.42,2.766,2.585)):
        box("iron",(0,.119,-.046),(.132,.773,.059))
        panel("ink",[(-.331,-.224),(.331,-.224),(0,.344)],.033,.024)
        panel("ochre",[(-.267,-.187),(.267,-.187),(0,.269)],.049,.009)
        panel("ink",[(.029,.121),(-.091,-.012),(-.013,-.009),(-.052,-.136),
            (.088,.026),(.014,.02),(.059,.121)],.063,.008)
        for x in [-.19,.19]:tube("zinc",(x,-.154,.04),(x,-.154,.084),.018,n=7)
    for i in range(18):
        y=1.261+i*.338
        x=2.683-(y-.834)*.104
        strut((x,y,x),(x+.34*(1 if i%2 else -1),y,x),.038,"zinc")


def crossarm(y,half,depth):
    for sign in [-1,1]:
        z=depth*sign
        strut((-half,y,z),(half,y,z),.111)
        strut((.469-half,y+1.51,z),(half-.469,y+1.51,z),.094)
        for j in range(16):
            x0=(j-8)*half/8.
            x1=(j-7)*half/8.
            a=(x0,y,z)
            b=(x1*(1.-.469/half),y+1.51,z)
            if j%2==0:
                a=(x0*(1.-.469/half),y+1.51,z)
                b=(x1,y,z)
            strut(a,b,.079,"frame" if j%3 else "rust")
            if j%2==0:strut((x0,y,z),(x0,y,-z),.064,"iron")
        strut((sign*(half-.571),y+1.46,z),(sign*(half-1.141),y+3.161,0),.077)
        strut((sign*(half-1.141),y+3.161,0),(sign*(half-2.468),y+1.512,z),.071)
        box("zinc",(sign*(half-1.141),y+3.144,0),(.226,.137,.216))
        strut((sign*half,y,-z),(sign*half,y,z),.074)


def crown(h,span=6.482):
    arm=h+5.814
    for s in [-1,1]:
        for side in [-1,1]:
            for j in range(4):
                y=h+j*1.4535
                x0=s*(.958+j*.689)
                x1=x0+s*.689
                z=.863*side
                strut((x0,y,z),(x1,y+1.4535,z),.126)
                strut((x0-s*.912,y,z),(x1-s*.913,y+1.4535,z),.083)
                strut((x0,y,z),(x1-s*.913,y+1.4535,z),.077,"iron")
                strut((x0-s*.912,y,z),(x1,y+1.4535,z),.066)
                if side>0:
                    strut((x0,y,-z),(x1,y+1.4535,z),.081)
                    strut((x0,y,z),(x1,y+1.4535,-z),.086)
            strut((s*2.638,arm-2.261,.863*side),(s*(span-.237),arm,.863*side),.103)
    crossarm(arm,span+.774,.863)
    for j in PHASES:
        strut((j*span,arm,-.863),(j*span,arm,.863),.109,"iron")
    phases=[porcelain(j*span,arm,0.) for j in PHASES]
    shield=[(s*(span-.367),arm+3.161,0.) for s in [-1,1]]
    return phases+shield


def turn(site,high=18.284,span=6.482):
    with assembly(place(site,0,0),yaw=site[3]):
        base(3.36 if site==HILL else 1.443,
             [(.853,2.683),(5.364,2.227),(8.993,1.822),(12.391,1.494),(high-3.214,1.182),(high,.949)],site==HILL)
        points=crown(high,span)
    return [place(site,*p) for p in points]


def line(start,end,slack,warning=False):
    """Bundled conductors with counterweights either side of each clamp."""
    for i,(a,b) in enumerate(zip(start,end)):
        drop=slack*(.663 if i>2 else 1.)
        def knot(t):
            return a[0]+t*(b[0]-a[0]),a[1]+t*(b[1]-a[1])-4*t*(1-t)*drop,a[2]+t*(b[2]-a[2])
        n=29 if slack>1.61 else 18
        for j in range(n):
            tube("ink",knot(j/n),knot((j+1)/n),.031 if i>2 else .039,n=6)
        for t in [.058,.949]:
            x,y,z=knot(t)
            yaw=atan2(b[0]-a[0],b[2]-a[2])
            with assembly((x,y,z),yaw=yaw):
                box("iron",(0,-.099,0),(.084,.257,.104),0)
                tube("frame",(0,-.201,-.343),(0,-.201,.343),.024,n=6)
                for s in (-1,1):
                    tube("zinc",(0,-.201,.22*s),(0,-.201,.343*s),.048,.082,n=8)
        if warning and i==3:
            for k,t in enumerate([.28,.51,.746]):
                x,y,z=knot(t)
                for j in range(-4,4):
                    def r(a):return .397*sqrt(max(.002,1-(a/4.)**2))
                    tube("rust" if k!=1 else "milk",(x,y+.099*j,z),(x,y+.099*(j+1),z),r(j),r(j+1),n=12)
                tube("iron",(x,y-.016,z),(x,y+.016,z),.416,n=14)


def tilted(site,height,tilt,span):
    """The kneeling tower and its neighbour fell in opposite directions."""
    with assembly(place(site,0,0),yaw=site[3]):
        base(1.776,[(.851,2.683),(4.576,2.224)],True)
        for s in [-1,1]:
            for u in [-1,1]:
                a=(s*2.224,4.576,u*2.224)
                b=(s*2.216,4.576-u*2.216*sin(tilt),u*2.216*cos(tilt))
                m=(s*2.62,(a[1]+b[1])*.5,1.523*u+.368)
                strut(a,m,.156,"rust")
                strut(m,b,.143,"frame")
                strut(a,(s*2.751,6.646+u*1.293,1.745*u+1.275),.099,"rust")
        with assembly((0,4.576,0),tilt=tilt):
            lattice([(0,2.216),(3.474,1.967),(6.371,1.574),(height-2.789,1.324),(height,.967)],True)
            contacts=crown(height,span)
            for s in [-1,1]:
                pipe([(s*1.09,10.975,.974),(s*1.407,7.462,1.917),
                      (s*2.006,6.638,2.448),(s*2.513,6.233,2.787)],.057,"rust")
    return [place(site,x,4.576+y*cos(tilt)-z*sin(tilt),y*sin(tilt)+z*cos(tilt)) for x,y,z in contacts]


def breach(start):
    end=tilted(FALL,13.416,-1.697,5.948)
    # Two phase lines still pull on the top. The third slipped out of
    # the clevis, tangled in a lower cross-beam and unbraided in the mud.
    for index in [0,2,3]:
        cable(start[index],end[index],1.616 if index!=3 else 1.317,.041,"ink")
    for i,anchor in [(1,(26.528,.92,36.526)),(4,(32.207,.641,39.48))]:
        cable(start[i],anchor,3.437,.042,"ink")
        x,y,z=anchor
        for strand in range(5):
            run=.883+.54*cos(strand*2.549)
            across=(strand-2)*.341
            def soil(u,v):
                # Rise on the two sides of the shallow gully.
                return y-.079+(.143*v-.149*u if i==1 else .214*v-.118*u)
            bent=[anchor]
            for j in range(1,10):
                t=j/9.
                dx=across*t+.103*sin(t*pi)*cos(strand)
                dz=run*t+.084*sin(t*pi)*(strand-2)
                raised=.024+.121*sin(pi*t)**2*(.8+.56*sin(3*pi*t+strand))
                bent.append((x+dx,soil(dx,dz)+raised,z+dz))
            pipe(bent,.013,"zinc")
    for offset in [1,4]:
        x,y,z=end[offset]
        cable((x,y,z),(x+3.143,1.119,z-1.348),.313,.04,"ink")


def shatter():
    # The ferrule is still in the centre of the lowest disc. Several
    # sectors broke away when the arm hit the bank.
    from mesh_parts import loft
    from random import Random
    rng=Random(87163)
    for i in range(26):
        x,z=rng.uniform(-.692,.692),rng.uniform(-.582,.588)
        if i<2:x,z=.302-i*.552,.213-i*.383
        with assembly((x,-.016,z),yaw=rng.random()*pi*2.,tilt=rng.uniform(-.267,.383),roll=rng.uniform(-.189,.411)):
            if i<2:
                tube("zinc",(0,0,0),(0,.184,0),.058,n=9)
                tube("bottle",(0,.017,0),(0,.098,0),.152,.066,n=15)
                tube("jade",(0,.009,0),(0,.023,0),.157,n=15)
                continue
            arc=rng.uniform(.361,1.422)
            end=rng.uniform(.098,.159)
            rows=[]
            for j in range(5):
                a=arc*j/4.
                r=end+rng.uniform(-.013,.011)
                rows.append([(radius*cos(a),y,radius*sin(a)) for radius,y in
                              [(.061,.055),(r,.002),(r,.031),(.068,.088)]])
            loft("bottle" if i%2 else "jade",rows,bevel=.002)


def build():
    feeder()
    save("boiler_feed")
    prev=turn(YARD,21.618,5.832)
    line([bus(-1,j) for j in PHASES],prev,.837)
    save("takeoff_tower", place(YARD,0,0))
    pole=turn(BANK,18.61,6.671)
    line(prev,pole,3.424,True)
    save("crossing_tower", place(BANK,0,0))
    prev=turn(HILL,17.789,6.348)
    line(pole,prev,3.964)
    save("ridge_tower", place(HILL,0,0))
    pole=tilted(BREAK,13.699,.354,6.017)
    line(prev,pole,5.387,True)
    save("kneeling_tower", place(BREAK,0,0))
    breach(pole)
    save("downed_line", place(FALL,0,0))
    shatter()
    save("shattered_discs")
