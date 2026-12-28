"""Surveyed shoreline and industrial harbour. Coordinates in metres above mean water."""

from itertools import pairwise
from math import cos, pi, sin
from random import Random

from architecture import cable, hoist, ladder, pipe, searchlight, transom
from mesh_parts import assembly, beam, bmesh, box, panel, plate, point, solid, tube

# Hull stations, aft to fore. Beam tapers under the knuckle. The rake of
# each stem increases above the waterline. Both sides break at the same frames.
STATIONS = [
    (-21.62,.29,.87),(-21.32,1.42,.84),(-20.27,3.33,.69),(-18.86,4.32,.53),
    (-16.53,4.99,.373),(-13.27,5.24,.211),(-9.57,5.391,.042),(-4.966,5.448,0),
    (.383,5.415,0),(5.714,5.264,.167),(9.742,5.055,.338),(13.49,4.661,.649),
    (16.924,3.902,.986),(19.367,3.048,1.471),(21.842,1.961,2.101),
    (23.19,1.027,2.633),(24.084,.093,2.963)
]


def frame(i,t,side):
    x,w,s=STATIONS[i]
    flare=1-min(.91,(max(0.,-t+.8)/5.23)**2)
    if x>14: flare*=1-.044*max(0.,3.02-t)
    return (x+s*(t-2.96)*.141,t+s*(.72+.28*max(0.,t)/3.48),w*flare*side)


def hull_band(y0,y1,mat,ridge=0.):
    bm=bmesh.new()
    loops=[]
    for y in [y0,y1]:
        ring=[]
        for s in [1,-1]:
            for j in range(len(STATIONS)):
                i=j if s>0 else len(STATIONS)-1-j
                x,h,z=frame(i,y,s)
                ring.append(bm.verts.new(point((x,h,z+ridge*s))))
        loops.append(ring)
    lower,upper=loops
    for j in range(len(upper)):
        bm.faces.new((lower[j-1],lower[j],upper[j],upper[j-1]))
    bm.faces.new(lower)
    bm.faces.new(upper)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    solid(bm,mat,0)


def cable_rail(nodes,mat="zinc",height=1.087):
    for x,y,z in nodes:
        tube(mat,(x,y,z),(x,y+height,z),.038,n=8)
    for a,b in pairwise(nodes):
        for h in [.438,height]:
            tube(mat,(a[0],a[1]+h,a[2]),(b[0],b[1]+h,b[2]),.035,n=8)


def davit(x,y,z,yaw):
    with assembly((x,y,z),yaw=yaw):
        tube("frame",(0,-.33,0),(0,.311,0),.478,n=16)
        pipe([(0,.171,0),(0,2.466,0),(.617,3.411,0),(2.551,3.552,0)],.136,"milk")
        tube("frame",(0,1.165,0),(1.436,3.489,0),.084,n=8)
        tube("ink",(2.48,3.547,0),(2.48,.113,0),.019,n=6)


def wheelhouse():
    # Hull and deck are really heeled. Standpipes, air intakes and davits
    # share that frame; broken cables and loose tarps droop below the rigging.
    with assembly((-11.512,3.167,0)):
        plate("milk",[(0,5.19,-3.872,3.872,.357),(3.039,5.117,-3.773,3.773,.566)],.019)
        plate("oxide",[(2.891,5.317,-4.421,4.421,.413),(3.224,5.347,-4.409,4.409,.392)],.022)
        for side in [-1,1]:
            for j in range(6):
                x=(j-2.5)*1.534
                zz=side*3.853
                tube("frame",(x,1.866,zz-.126*side),(x,1.866,zz+.107*side),.342,n=20)
                tube("glass",(x,1.866,zz+.105*side),(x,1.866,zz+.139*side),.252,n=20)
                for k in range(6):
                    a=k*pi/3
                    dx=.302*cos(a)
                    dy=.302*sin(a)
                    tube("zinc",(x+dx,1.866+dy,zz+.088*side),(x+dx,1.866+dy,zz+.141*side),.021,n=6)
            for j in range(5):
                x=(j-2)*2.086
                box("zinc",(x,1.563,4.136*side),(.087,2.97,.083))
            cable_rail([((i-3)*1.685,3.222,side*4.337) for i in range(7)],"frame")
            box("rust",(-.284,.521,3.88*side),(9.24,.218,.099))
        # The bridge projects over the side walks. Glazing slopes outwards.
        with assembly((1.95,3.226,0)):
            plate("milk",[(0,2.691,-3.517,3.517,.592),(1.367,2.693,-3.602,3.602,.487)],.041)
            for s in [-1,1]:
                with assembly((0,1.915,s*3.641),yaw=pi if s<0 else 0,tilt=.134):
                    transom(0,0,0,4.403,1.293,5,"milk")
                with assembly((s*2.795,1.915,0),yaw=s*pi/2,tilt=.154):
                    transom(0,0,0,6.28,1.29,7,"milk")
                for t in [-1,1]:
                    box("frame",(2.542*s,1.958,t*3.412),(.983,1.376,.221),yaw=-pi*.25*s*t)
                    pipe([(2.29*s,.258,t*3.608),(2.29*s,1.169,t*3.644),(2.417*s,2.591,t*3.769)],.053,"zinc")
            plate("frame",[(2.528,3.163,-4.068,4.068,.581),(2.757,3.237,-4.112,4.112,.605)],.008)
            plate("milk",[(2.738,3.262,-4.114,4.114,.615),(2.871,3.092,-3.966,3.966,.582)],.011)
            cable_rail([(2.992,2.861,-3.472+i*1.354) for i in range(6)])
            for z in [-2.593,2.576]:
                with assembly((2.617,2.844,z),yaw=pi*.5-.16*z):
                    searchlight(0,0,0)
            for z in [2.986,-2.986]:
                box("marine",(-1.825,.77,z*1.179),(1.107,1.327,.153))
            # Radio mast, fins and the broken navigation radar.
            with assembly((-.223,2.872,-.282),roll=.052):
                tube("milk",(0,0,0),(0,7.92,0),.236,.057,n=12)
                for k in range(3):
                    y=1.883+k*1.761
                    box("iron",(0,y,0),(.127,.106,4.869-k*.772),0)
                    for s in [-1,1]:
                        tube("zinc",(0,y-.761,0),(0,y,s*(2.227-k*.391)),.042,n=8)
                        tube("ink",(0,y,s*(2.252-k*.383)),(0,y+.414,s*(2.252-k*.383)),.038,n=8)
                cable((0,6.521,0),(-1.956,.176,3.31),.514)
                cable((0,6.521,0),(-1.934,.176,-3.283),.341)
                tube("redlight",(0,7.84,0),(0,8.089,0),.091,n=10)
                with assembly((.08,3.99,-1.367),yaw=.57,roll=.223):
                    box("zinc",(0,.327,0),(2.711,.268,.248),.044)
                    tube("iron",(0,0,0),(0,.348,0),.248,n=12)
            with assembly((-3.912,.014,0),roll=.176):
                for mat,y,h,r in [("oxide",0,5.174,1.188),("milk",2.336,.615,1.213),("frame",4.211,1.173,1.217),("ink",5.307,.176,1.089)]:
                    tube(mat,(0,y,0),(0,y+h,0),r,n=24)
                for k in range(9):
                    a=k*pi/4.5
                    tube("rust",(1.181*cos(a),.001,1.181*sin(a)),(1.181*cos(a),2.216,1.181*sin(a)),.064,n=8)
            for z in [-2.039,1.886]:
                pipe([(-4.56,.163,z),(-4.56,2.268,z),(-4.331,2.539,z),(-3.871,2.539,z)],.268,"milk")
                tube("frame",(-3.934,2.538,z),(-3.718,2.538,z),.412,n=16)
        with assembly((5.189,0,2.128),yaw=pi*.5):
            ladder(3.096,.696)
        with assembly((-.757,3.224,3.857)):
            ladder(2.929,.61,"rust")
    for x in [-15.34,-10.126]:
        davit(x,3.584,4.162,-pi*.5)
    with assembly((-12.69,3.924,6.565),roll=-.204,tilt=.118):
        plate("oxide",[(0,2.119,-.334,.294,.176),(.821,3.259,-1.075,1.105,.931)],.042)
        plate("milk",[(.816,3.269,-1.089,1.112,.93),(1.,3.171,-1.017,.997,.899)],.019)
        for j in range(4):
            box("timber",((j-1.5)*1.07,1.064,0),(.309,.074,1.887))


def coaster():
    """The listing coastal freighter. Model origin is the loaded water line."""
    with assembly((0,-.369,0),roll=.067,tilt=.173):
        for mat,y0,y1 in [("frame",-4.086,-1.745),("oxide",-1.745,.896),("ink",.896,1.159),("marine",1.159,2.834),("milk",2.834,3.114),("frame",3.114,3.246)]:
            hull_band(y0,y1,mat)
        for y in [.896,2.523,3.204]:
            hull_band(y,y+.091,"rust" if y<1 else "frame",.106)
        rng=Random(909)
        for s in [-1,1]:
            for i in range(1,len(STATIONS)-1):
                a,b=frame(i,1.154,s),frame(i,3.214,s)
                tube("frame",a,b,.058,n=8)
                if i%3!=0: continue
                x,y,z=b
                tube("oxide",(x,y,z),(x,y+.638,z),.129,n=10)
                tube("frame",(x,y+.612,z),(x,y+.711,z),.211,n=12)
            for start,end in [(0,6),(7,10),(11,16)]:
                nodes=[]
                for k in range(start,end):
                    a,b=frame(k,3.247,s),frame(k+1,3.247,s)
                    for j in range(3):
                        nodes.append(tuple(p+(q-p)*j/3 for p,q in zip(a,b)))
                nodes.append(frame(end,3.247,s))
                cable_rail(nodes,"frame")
            # Naval draught marks, long orange weeps underneath the scuppers.
            for j in range(11):
                x,y,z=frame(6,2.679-j*.222,s)
                box("milk",(x+.033*(j%2),y,z+.057*s),(.311-.066*(j%2),.083,.139),0)
            for i in [4,5,6,7,8,9,10,11,12,13]:
                a,b=frame(i,2.334,s),frame(i+1,2.334,s)
                for j in range(3):
                    x,y,z=tuple(p+(q-p)*(j+.5)/3 for p,q in zip(a,b))
                    tube("rust",(x,y,z-s*.083),(x,y,z+s*.129),.2,n=12)
                    tube("ink",(x,y,z+.122*s),(x,y,z+.141*s),.146,n=12)
                    if i>10 or j%3==2:continue
                    for n in range(3):
                        dx=rng.uniform(-.14,.139)
                        h=rng.uniform(.28,1.565)
                        panel("oxide",[(x+dx-.052,y-.103),(x+dx+.045,y-.126),(x+dx+.053,y-h)],z+.055*s,.061)
            pipe([(17.68,4.32,s*3.389),(18.759,3.005,s*3.538),(19.767,2.942,s*3.354)],.224,"iron")
            for j in range(8):
                tube("ink",(19.689,3.116-.38*j,s*3.358),(19.462,2.779-.388*j,s*3.356),.129,n=8)
            box("frame",(19.42,.396,s*3.363),(.157,1.903,.145),roll=-.139)
            for d in [-1,1]:
                beam("iron",(19.53,-.547),(19.456+d*.921,.05),.205,.17,s*3.365)
        wheelhouse()
        with assembly((-.462,3.913,-1.661),yaw=.061,roll=-.061):
            freight("hazard")
        with assembly((-.392,6.369,-1.747),yaw=-.084,roll=-.047):
            freight("teal")
        with assembly((6.027,3.993,1.789),yaw=.206,roll=.018):
            freight("oxide",True)
        # Fore hold and the broken derrick. The whaleback has folded over the twisted boom.
        for xx in [-2.694,4.137,10.969]:
            h=.31 if xx<9 else .681
            box("frame",(xx,3.246+h*.5,0),(6.26,h,6.411))
            for j in range(6):
                x=xx-2.645+1.068*j
                y=3.295+h
                box("oxidized" if j%4==0 else "oxide",(x,y,.014),(1.011,.154,6.311))
                for z in [-2.615,2.637]:
                    box("iron",(x,y+.126,z),(.472,.161,.16))
        with assembly((5.012,3.602,0),roll=-.114):
            tube("iron",(0,-.68,0),(0,1.13,0),.931,n=24)
            tube("hazard",(0,.839,0),(0,9.167,0),.501,.224,n=16)
            for j in range(4):
                tube("rust",(0,1.033+2.533*j,0),(0,1.173+2.533*j,0),.596-.083*j,n=16)
            for z in [-1.014,1.027]:
                tube("frame",(0,8.569,0),(0,8.991,z),.131,n=8)
                tube("hazard",(0,8.948,z),(0,9.338,z),.214,n=10)
                cable((0,9.134,z),(8.636,3.033,.479*z),.216,.044)
                cable((0,8.999,z),(-4.728,.437,z*3.546),.397,.037)
            with assembly((0,1.367,0),roll=.205):
                for t in [-1,1]:
                    for u in [-1,1]:
                        box("hazard",(4.328,t*.469,u*.47),(8.856,.115,.101))
                    for k in range(9):
                        beam("frame",(k*.94,.475*(-1)**k),((k+1)*.94,-.475*(-1)**k),.085,.119,.475*t)
                box("ink",(8.674,0,0),(.624,1.104,1.171))
            hoist(8.266,3.015,-.012,1.466)
        cable((4.929,12.759,.044),(-10.704,15.977,-.314),2.102,.025)
        cable((5.073,12.744,0),(20.28,6.442,.128),1.187)
        cable((-10.655,16.124,0),(-19.72,5.34,.336),.967)
        for x,z in [(-19.461,1.928),(-19.506,-1.933),(19.204,-1.332),(19.017,1.231)]:
            y=4.417 if x>0 else 3.718
            tube("frame",(x,y-.281,z),(x,y+.502,z),.357,n=18)
            tube("rust",(x,y+.429,z),(x,y+.566,z),.489,n=18)
        with assembly((20.157,4.956,.017),yaw=pi*.5):
            searchlight(0,0,0)
            tube("iron",(0,0,0),(0,4.956,0),.086,.05,n=8)
            box("frame",(0,4.523,0),(2.493,.059,.077))


def freight(colour,open_end=False):
    box("frame",(0,.091,0),(6.058,.182,2.438))
    box("rust",(0,2.428,0),(6.058,.117,2.438))
    for s in [-1,1]:
        box(colour,(0,1.278,1.178*s),(5.912,2.299,.076))
        for j in range(31):
            x=-2.749+j*.183
            box(colour,(x,1.279,1.229*s),(.095,2.187,.067),.011)
        for y in [.143,2.373]:
            box("frame",(0,y,1.229*s),(6.058,.153,.119))
        for x in [-2.975,2.974]:
            box("rust",(x,1.276,s*1.204),(.127,2.447,.186))
        for i in [-1,1]:
            with assembly((i*2.988,0,0),yaw=pi*.5*i):
                x=.598*s
                angle=1.12*s if open_end and i>0 else 0
                with assembly((x*2,0,0),yaw=angle):
                    box(colour,(-x,1.242,.031),(1.149,2.267,.093))
                    for dx in [-.277,.278]:
                        tube("zinc",(-x+dx,.187,.151),(-x+dx,2.361,.151),.041,n=9)
                        box("frame",(-x+dx,.869,.179),(.371,.069,.091))
                    for y in [.391,1.264,2.021]:
                        box("iron",(-s*.072,y,.105),(.167,.129,.083))
        for i in range(3):
            box("hazard" if colour!="hazard" else "ink",(-2.68+.192*i,2.191,1.286*s),(.109,.381,.029),0,roll=-.373)


def quay():
    """Timber piles and a reinforced hammerhead, extending toward negative X."""
    rng=Random(723)
    for side in [-1,1]:
        z=side*1.897
        box("iron",(-12.337,1.063,z),(26.175,.366,.232))
        for i in range(8):
            x=.078-3.603*i
            top=1.742+.18*sin(5.036*i)
            tube("timber",(x,-4.227,z),(x,top,z),.218,.191,n=14)
            for y in [.726,top-.167]:
                tube("frame",(x,y,z),(x,y+.106,z),.221,n=14)
            if i not in [1,5,6,7]:
                cable((x,1.699,z),(x-3.603,1.683,z),.325,.042,"timber")
            if i<7:
                beam("timber",(x,1.052),(x-3.683,-1.315),.232,.161,z+side*.21)
            if side>0:
                box("timber",(x,1.001,0),(.191,.267,4.229))
        for z1 in [z*.442,z*.856]:
            box("frame",(-12.378,1.112,z1),(26.249,.227,.147))
    box("timber",(-11.042,1.074,0),(23.364,.126,3.862))
    for j in range(78):
        x=.542-.299*j
        z=rng.uniform(-.12,.08)
        box("timber" if j%7 else "boards",(x,1.242,z),(.287,.201,rng.uniform(4.02,4.392)),.011,roll=.009*sin(4.278*j))
        for s in [-1,1]:
            tube("frame",(x,1.321,s*1.606),(x,1.35,s*1.606),.024,n=6)
    # Hammerhead with a gap for loading salvage, a small gantry and a hoist.
    box("chipped",(-25.347,.899,.194),(5.313,.777,11.093),.093)
    box("slab",(-25.366,1.264,.194),(5.271,.153,11.15))
    for x in [-27.654,-22.996]:
        for z in [-5.039,-2.462,2.627,5.366]:
            tube("cement",(x,-4.981,z),(x,1.38,z),.396,n=12)
            box("hazard",(x,1.42,z),(.764,.109,.746))
            tube("frame",(x,1.433,z),(x,1.816,z),.203,n=10)
            tube("iron",(x,1.78,z),(x,1.903,z),.291,n=12)
    for z in [-5.011,5.45]:
        cable_rail([(-27.69+i*1.55,1.334,z) for i in range(4)],"oxide")
    cable_rail([(-27.783,1.313,-4.961+i*1.443) for i in range(8)],"oxide")
    with assembly((-26.018,1.321,3.067),yaw=.408):
        tube("iron",(0,0,0),(0,.365,0),.969,n=20)
        tube("hazard",(0,.313,0),(0,3.86,0),.547,.353,n=16)
        tube("frame",(0,3.441,0),(0,4.079,0),.437,n=14)
        box("frame",(.294,2.631,0),(1.663,.961,1.558))
        for s in [-1,1]:
            beam("hazard",(-5.361,5.572),(.818,1.988),.319,.171,s*.523)
            tube("iron",(.173,3.841,s*.317),(-5.343,5.634,s*.557),.058,n=8)
            tube("zinc",(-2.711,3.985,s*.493),(-.034,.75,s*.379),.086,n=12)
        hoist(-5.157,5.417,0,3.261)
        cable((.62,.617,.42),(.697,2.539,.349),.311,.029)
    # Hand winch and locker. The brass rotor is removable in play.
    with assembly((-23.956,1.341,-1.872)):
        box("teal",(.041,.442,0),(1.816,.884,.787),.027)
        box("timber",(0,.914,0),(1.941,.09,.963))
        for side in [-1,1]:
            box("frame",(.492*side,1.223,.102),(.166,.639,.452))
        tube("iron",(-.613,1.393,.102),(.614,1.393,.102),.183,n=16)
        for j in range(13):
            x=-.364+.057*j
            tube("rust",(x,1.393,.102),(x+.05,1.393,.102),.232+.012*cos(4.266*j),n=16)
        box("frame",(.724,1.17,.103),(.135,.576,.091))
        tube("timber",(.678,.955,.097),(.991,.955,.097),.048,n=8)
        for y in [.16,.61]:
            box("iron",(.031,y,.429),(1.787,.11,.057))
            box("hazard",(.031,y,.485),(.423,.053,.043))
    for x,z in [(-18.02,2.281),(-7.29,-2.167)]:
        tube("frame",(x,-3.632,z),(x,5.324,z),.163,.123,n=12)
        box("iron",(x,4.974,z*.841),(.113,.123,1.733))
        tube("oxide",(x,4.944,z*.576),(x,4.638,z*.576),.078,.317,n=16)
        tube("light",(x,4.662,z*.576),(x,4.472,z*.576),.141,.058,n=14)
    cable((-18.02,5.211,2.277),(-7.29,5.153,-2.162),.616,.028)
    cable((-7.29,5.153,-2.162),(2.304,4.35,-6.211),.929,.03)
    # Washed-up cabin and corrugated canopy at the head of the pier.
    with assembly((1.653,1.272,-6.662),yaw=.092):
        box("chipped",(0,-.734,0),(5.722,1.591,4.59))
        box("timber",(0,.191,0),(5.611,.245,4.583))
        box("rust",(0,1.964,-.662),(5.165,3.365,3.149))
        for x in [-1.669,.21,1.709]:
            box("frame",(x,1.852,2.048),(.139,3.334,.134))
        box("roof",(0,3.573,0),(6.248,.211,5.188),tilt=.112)
        for j in range(15):
            box("frame",(-2.973+.424*j,3.661,-.023),(.053,.056,5.261),0,tilt=.112)
        transom(-.981,2.107,1.007,2.369,1.468,4,"milk")
        box("teal",(1.474,1.569,.987),(1.323,2.547,.119))
        for y in [.514,1.179,2.64]:
            box("frame",(1.47,y,1.079),(1.33,.134,.114))
        for s in [-1,1]:
            with assembly((s*2.645,1.94,-.563),yaw=pi*.5*s):
                transom(0,0,.012,2.149,1.273,4,"zinc")
        box("iron",(-1.969,4.391,-.958),(.156,3.817,.15))
        with assembly((-1.977,3.735,-.932),yaw=-pi*.425):
            searchlight(0,0,0)
        for s in [-1,1]:
            pipe([(2.676,.228,s*.374),(2.872,.816,s*.374),(2.957,3.783,s*.377)],.061,"zinc")
    with assembly((-4.5,.568,-5.175),yaw=.312,roll=.103,tilt=-.238):
        freight("oxide",True)
    with assembly((-14.386,-.392,8.488),yaw=-.4,roll=.172,tilt=.236):
        freight("marine")


def impeller():
    """The salvaged pump part. The flat back of the hub rests on the crate."""
    tube("rust",(0,.031,0),(0,.108,0),.393,n=32)
    tube("zinc",(0,0,0),(0,.183,0),.103,n=16)
    tube("ink",(0,.166,0),(0,.199,0),.061,n=12)
    for i in range(10):
        with assembly((0,0,0),yaw=i*pi/5):
            box("hazard",(.236,.129,-.049),(.276,.115,.029),.005,yaw=.35)
            box("hazard",(.371,.136,-.138),(.098,.109,.028),.005,yaw=.779)
