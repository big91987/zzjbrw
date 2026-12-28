"""Harbour tram extension. The local +Z axis points back to town. Rails at 0 m."""
from math import cos, sin, pi, tau
from random import Random

from architecture import arch, cable, pipe
from fittings import bolts, ring
from mesh_parts import assembly, beam, box, loft, panel, tube
from ruins import fall


def west_portal(seaward):
    # Splayed masonry wing walls, bonded stone courses and a salt-worn
    # fan of voussoirs. The anchor is cast into the keystone.
    for s in [-1,1]:
        box("cement",(s*5.887,3.318,-.847),(3.601,9.721,1.48),.046)
        for j in range(6):
            box("slate" if j%3==0 else "chipped",(s*4.621,.188+j*.469,.018),(1.206,.457,.633),.018)
        x=s*6.619
        for j in range(11):
            h=j*.761
            box("chipped" if j%5 else "slab",(x,h+.167,.149),(1.318-.025*j,.745,1.323-.019*j),.024)
        for y,w,h in [(.079,1.911,.982),(2.692,1.553,.241),(7.719,1.412,.238),(8.269,1.629,.183)]:
            box("slate",(x,y,.213),(w,h,w-.176),.023)
        with assembly((s*7.12,0,0),yaw=-.541 if s>0 else pi+.541):
            panel("brick",[(-.321,-2.13),(1.128,7.2),(6.232,1.772),(6.233,-2.13)],-.69,1.27)
            for a,b in [((.684,7.423),(1.764,7.123)),((1.653,7.086),(5.949,2.37))]:
                beam("slate",a,b,.491,1.629,-.58)
            for j in range(4):
                h=6.613-1.191*j
                box("chipped",(1.7+j*1.139,h*.5-1.12,-.034),(.494,h+2.193,.64))
        box("marine",(s*5.624,1.88,.279),(.418,.854,.35))
        for k in range(6):
            box("ink",(s*5.624,1.913+k*.042,.47),(.288,.017,.079),0)
        pipe([(s*5.624,1.973,.441),(s*5.624,.17,.499),(s*5.613,.14,2.993)],.037,"iron")
    box("slate",(0,7.921,-.558),(13.381,.49,1.803),.034)
    box("chipped",(0,8.271,-.57),(13.211,.22,1.574),.016)
    for j in range(23):
        def edge(k,r):
            a=k*pi/23
            return (r*cos(a),2.652+.923*r*sin(a))
        panel("slate" if j%4 else "chipped",[edge(j+.016,3.851),edge(j+.016,4.813),edge(j+.983,4.813),edge(j+.983,3.851)],.061,.834)
    panel("chipped",[(-.772,8.517),(-.481,6.043),(.481,6.043),(.772,8.517)],.318,.714)
    with assembly((0,7.364,.663)):
        tube("teal",(0,0,0),(0,0,.078),.77,n=40,bevel=.016)
        ring(0,0,.088,.697,.045,"brass")
        bolts(0,0,.097,.63,12,.022,.044)
        ring(0,.369,.146,.112,.033,"brass")
        box("brass",(0,-.103,.149),(.095,.804,.082),.016)
        box("brass",(0,.161,.149),(.547,.091,.1),.017)
        for d in [-1,1]:
            beam("brass",(0,-.427),(d*.328,-.249),.084,.093,.162)
            panel("brass",[(.226*d,-.231),(.39*d,-.303),(.404*d,-.092)],.178,.099)
    if not seaward:
        # The live feed terminates in a counterweight, not in mid-air.
        for k in range(6):
            tube("filament",(-4.327,2.066+k*.073,.583),(-4.327,2.118+k*.073,.583),.163,n=14)
        tube("frame",(-4.327,.013,.583),(-4.327,4.089,.583),.067)
        cable((-4.327,4.089,.583),(-2.684,5.642,.583),.066,.047)
        for s in [-1,1]:
            tube("iron",(s*2.984,5.497,.516),(0,5.213,.491),.047)


def outcrop(rng,x,y,z,rx,rz,h):
    # Erosion follows bedding. A single footprint keeps the larger fissures
    # aligned all the way from the foreshore to the cap.
    phi=rng.uniform(0,tau)
    boundary=[]
    for j in range(18):
        a=j*tau/18
        r=1.+.097*cos(phi+5*a)+rng.uniform(-.073,.071)
        boundary.append((rx*r*cos(a),rz*r*sin(a)))
    layers=[]
    for t,s in [(0.,.919),(.146,1.),(.34,.937),(.432,.914),(.461,.751),(.508,.872),
                (.733,.918),(.846,.78),(.962,.728),(1.,.557)]:
        layers.append([(x+u*s+.391*sin(t*6+phi),y+t*h+.127*u+.176*v+.069*sin(u+phi),z+v*s+.271*t) for u,v in boundary])
    loft("shale",layers,True,erosion=.272)


def passage():
    rng=Random(8644)
    # One continuous brick barrel, with soot-darkened ribs at each former
    # shoring bent. The carriageway is wide enough for a full tracked vehicle.
    arch(-4.086,4.086,2.652,3.802,8.031,-32.838,28.042,"brick","slate",27)
    for s in [-1,1]:
        box("brick",(s*5.91,3.18,-32.86),(3.721,9.676,28.002),.012)
        box("slate",(s*4.044,.326,-32.84),(.367,.816,28.129))
        box("chipped",(s*4.047,2.656,-32.84),(.218,.247,28.024))
        for y in [1.151,1.428,2.38]:
            tube("iron" if y>2. else "rust",(s*3.866,y,-18.913),(s*3.866,y,-46.922),.061 if y>2. else .11,n=13)
        for i in range(15):
            z=-19.242-i*1.943
            box("iron",(s*3.889,1.312,z),(.423,.67,.101))
            for y in [1.151,1.428]:
                tube("frame",(s*3.866,y,z-.087),(s*3.866,y,z+.088),.157,n=11)
        for j in range(4):
            z=-22.013-7.1*j
            box("marine",(s*3.928,2.049,z),(.23,.491,.297))
            tube("ink",(s*3.923,2.094,z),(s*3.53,2.121,z),.092)
            tube("frame",(s*3.503,2.103,z),(s*3.503,1.96,z),.161,.259,n=18)
            tube("light" if (j+(1 if s>0 else 0))%2 else "filament",(s*3.503,1.961,z),(s*3.503,1.857,z),.195,.116,n=14)
    for k in range(1,7):
        z=-18.852-4*k
        for s in [-1,1]:
            box("cement",(s*4.012,1.241,z),(.343,3.031,.522))
        for i in range(21):
            def rib(n,r):
                a=n*pi/21
                return r*cos(a),2.652+.93*r*sin(a)
            panel("chipped",[rib(i+.012,3.829),rib(i+.012,4.113),rib(i+.983,4.113),rib(i+.983,3.829)],z,.511)
        tube("iron",(0,6.244,z),(0,5.173,z),.05,n=9)
        for j in range(4):
            tube("filament",(0,5.512+j*.092,z),(0,5.577+j*.092,z),.137,n=13)
    for z,seaward in [(-18.85,False),(-46.85,True)]:
        with assembly((0,0,z),yaw=pi if seaward else 0.):west_portal(seaward)
    # The outer strata overhang the two independent masonry portals. Keep
    # all rocky outcrops outside the bore; terrain below the deck is cut in Godot.
    for j in range(6):
        z=-22.784-4.013*j
        for s in [-1,1]:
            for k in range(2):
                d=8.933+5.018*k+rng.uniform(-.721,.788)
                outcrop(rng,s*d,-6.016,z+rng.uniform(-1.3,1.3),rng.uniform(3.02,4.23),rng.uniform(3.8,5.377),rng.uniform(13.277,18.732)-2.74*k)
    for j in range(9):
        outcrop(rng,rng.uniform(-4.513,4.525),7.163,rng.uniform(-40.7,-24.22),rng.uniform(4.6,7.321),rng.uniform(3.86,5.213),rng.uniform(1.87,5.652))
    for s in [-1,1]:
        for j in range(7):
            outcrop(rng,s*rng.uniform(10.477,18.943),-9.57,rng.uniform(-54.208,-45.136),
                    rng.uniform(1.28,4.27),rng.uniform(2.58,4.923),rng.uniform(4.387,13.09))
        for j in range(4):
            outcrop(rng,s*rng.uniform(10.714,14.383),-3.721,-12.7+rng.uniform(-4.2,2.41),
                    rng.uniform(2.37,4.38),rng.uniform(2.41,4.92),rng.uniform(5.99,9.92))
        fall(rng,s*3.086,.102,-17.618,1.033,1.421,.405,19)


def rail_end():
    # Splayed rails reach a pair of old hydraulic stops, with a third, shorter
    # spring behind the weathered hardwood buffer beam.
    for s in [-1,1]:
        x=.756*s
        with assembly((x,0,0),yaw=pi*.5):
            for p in [-.153,.153]:
                beam("iron",(-1.149,.044),(.211,1.123),.146,.081,p)
                beam("iron",(1.036,.08),(.0,1.139),.134,.079,p)
            box("rust",(0,.103,0),(2.548,.203,.441))
            box("frame",(0,.731,0),(.319,1.128,.396))
            for u in [-.975,.798]:
                box("ink",(u,.193,0),(.397,.196,.579))
                for v in [-.197,.197]:
                    tube("zinc",(u,.239,v),(u,.36,v),.049,n=6)
        tube("iron",(x,.957,-.464),(x,.957,.511),.229,n=19,bevel=.019)
        tube("zinc",(x,.957,.467),(x,.957,.769),.116,n=17)
        for z in [-.512,.413]:
            tube("teal",(x,.957,z),(x,.957,z+.144),.298,n=18)
            bolts(x,.957,z+.151,.26,8,.026,.027)
        tube("ink",(x,.957,.739),(x,.957,.911),.327,n=22,bevel=.017)
        tube("frame",(x,.957,.909),(x,.957,.936),.259,n=19)
    box("frame",(0,.957,-.216),(3.081,.593,.167))
    for j in range(7):
        with assembly(((j-3)*.431,.957,-.119),roll=.613):
            box("hazard",(0,0,0),(.21,.711,.041),.004)
    box("timber",(0,1.37,-.107),(3.121,.197,.362),.013)
    tube("ink",(0,1.254,-.115),(0,2.188,-.115),.063,n=10)
    box("iron",(0,1.97,-.111),(.588,.524,.333),.031)
    tube("zinc",(0,1.978,.042),(0,1.978,.192),.227,n=18)
    tube("redlight",(0,1.978,.193),(0,1.978,.216),.169,n=23)


def trestle():
    from tramway import ironwork
    box("chipped",(0,-.426,-32.592),(7.513,.762,65.243),.023)
    for j in range(13):
        z=-2.477-j*5.
        box("asphalt",(0,-.056,z),(5.381,.169,4.996),.003)
        for d in [-1,1]:
            box("slab",(d*3.181,.01,z),(1.079,.242,4.991),.006)
            box("chipped",(d*2.746,.062,z),(.239,.172,4.989),.011)
            box("ink",(d*2.557,.031,z),(.136,.038,4.969),.001)
    for d in [-1,1]:
        x=d*.756
        box("ink",(x,.021,-31.326),(.226,.062,62.748),.002)
        box("zinc",(x,.049,-31.326),(.092,.031,62.737),.002)
        for j in range(75):
            box("frame",(x,.052,-.831*j),(.281,.029,.114),0)
        with assembly((3.567*d,-.031,-9.41),yaw=pi*.5):
            arch(-8.261,.0,-1.891,.997,-.725,0,.634,"brick","slate")
            arch(.0,8.261,-1.891,.997,-.725,0,.634,"brick","slate")
            box("cement",(.0,-2.,0.),(1.452,2.967,1.361))
            box("chipped",(-.867,.004,0),(17.691,.342,.65))
            for k in range(9):
                u=-9.15+k*2.109
                box("slate",(u,.591,0),(.333,1.024,.451))
                box("slab",(u,1.071,0),(.446,.128,.56))
            for y in [.374,.628,.913]:
                box("iron",(-.752,y,0),(16.813,.057,.051),0)
        ironwork(3.316*d,-8.684)
        ironwork(3.341*d,-51.151)
    for z in [-8.684,-51.151]:
        cable((-3.33,6.193,z),(3.33,6.193,z),.626,.031)
        tube("brass",(0,5.192,z),(0,5.663,z),.065)
    for a,b in [(2.699,-8.684),(-8.684,-18.372),(-18.37,-46.87),(-46.87,-51.151),(-51.151,-61.73)]:
        cable((0,5.259,a),(0,5.236,b),.021 if a==-18.37 else .166,.028,"brass")
    with assembly((0,0,-61.707)):rail_end()
    for z in [-47.772,-52.78,-58.73,-64.371]:
        for s in [-1,1]:
            x=s*(2.972 if z> -54 else 5.596)
            tube("cement",(x,-13.912,z),(x,-.716,z),.796,.589,n=14)
            tube("spall",(x,-9.103,z),(x,-7.142,z),.791,.743,n=14)
            tube("chipped",(x,-2.284,z),(x,-1.154,z),.581,1.113,n=14)
        box("slab",(0,-1.048,z),(abs(x)*2+2.,.927,1.264))
        box("ink",(0,-.733,z),(abs(x)*2+1.346,.791,1.011))
    for d in [-1,1]:
        with assembly((d*3.572,0,-50.375),yaw=pi*.5):
            for u in [-3.289,-1.648,0,1.64,3.283]:
                box("oxide",(u,.587,0),(.093,1.081,.104))
            for y in [.311,.633,1.134]:
                box("iron",(0,y,0),(6.832,.081,.069))
