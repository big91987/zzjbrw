"""Armoured barrier: geared collar, traversing deck, twin working slides.

The deck is 2.83 metres above the highway. Both mounts yaw with it, with
independent elevation and travel about each cradle. The dish scans above the
ammunition box, not on the gun slides.
"""

from math import cos, sin, pi, tau

from architecture import cable, pipe
from mesh_parts import assembly, box, finish, loft, panel, plate, tube


def plinth():
    # Retractable turret riding inside a toothed slewing ring.
    tube("slab",(0,-.756,0),(0,1.503,0),5.362,4.613,n=28,bevel=.082)
    tube("iron",(0,1.477,0),(0,1.834,0),4.614,4.491,n=44,bevel=.043)
    tube("slab",(0,1.768,0),(0,2.112,0),4.434,4.342,n=32,bevel=.016)
    tube("rubber",(0,1.982,0),(0,2.79,0),3.713,n=40,bevel=.043)
    for k in range(5):
        y=1.977+k*.164
        tube("steel" if k in (0,4) else "iron",(0,y,0),(0,y+.068,0),3.912,n=48,bevel=.016)
    for k in range(20):
        a=tau*k/20
        with assembly((0,0,0),yaw=a):
            with assembly((0,.768,4.919),tilt=-.313):
                box("slab",(0,0,0),(1.347,1.449,.329),.079)
                if k%5==0:
                    box("iron",(0,0,.17),(1.107,.788,.124))
                    for j in range(7):
                        box("steel",(0,-.278+j*.089,.235),(.936,.054,.107),.005,tilt=.219)
                else:
                    for s in [-1,1]:
                        for j in [-1,1]:
                            tube("iron",(s*.492,j*.447,.11),(s*.492,j*.447,.208),.069,n=7)
            with assembly((0,1.91,4.368)):
                box("iron",(0,0,0),(1.207,.284,.417),.032)
                for j in range(5):
                    box("trim" if (j+k)%2==0 else "bore",((j-2)*.213,0,.216),(.19,.261,.024),.002,roll=.374)
            if k%5==1:
                for x in [-.43,.43]:
                    pipe([(x,.433,4.937),(x,.491,5.429),(x,1.954,4.998),(x,2.382,4.687),(x,2.064,4.172)],.049,"oxide")
                for j in range(5):
                    y=.601+.334*j
                    z=5.427-.278*(y-.45)
                    tube("iron",(-.419,y,z),(.419,y,z),.037)
            for j in [-.286,.286]:
                box("iron",(j,2.459,3.794),(.374,.396,.296),.024)
                tube("steel",(j,2.474,3.917),(j,2.474,3.996),.064,n=6)
    finish("Base")


def radar():
    # Oval frame, reinforcing ribs, feed horn and back counterweight.
    with assembly((0,0,0),tilt=.396):
        def point(r,a):
            return (1.354*r*cos(a),.936*r*sin(a),-.531*r*r)
        for i in range(24):
            a,b=tau*i/24,tau*(i+1)/24
            for r in [.381,.737,1.]:
                tube("steel",point(r,a),point(r,b),.044 if r==1 else .019,n=7)
            if i%2==0:
                for j in range(3):
                    tube("iron",point(j/3,a),point((j+1)/3,a),.022,n=7)
            if i%6==0:
                tube("steel",point(1.,a),(0,0,-1.014),.021,n=7)
        tube("oxide",(0,0,-1.013),(0,0,-1.259),.167,.107,n=12,bevel=.013)
        tube("lamp",(0,0,-1.256),(0,0,-1.281),.064,n=12)
        tube("iron",(0,0,-.096),(0,0,.313),.217,n=14)
        box("olive",(0,0,.378),(.699,.463,.419),.071)
    finish("Finder")


def carriage():
    plate("olive",[(.0,2.826,-2.894,3.312,.817),(.833,3.246,-3.218,3.562,1.017),
                   (2.628,2.604,-2.417,3.317,.907),(2.935,2.118,-2.293,3.217,.731)],.072)
    plate("iron",[(.008,2.832,-2.901,3.33,.781),(.181,3.051,-3.098,3.451,.843)],.019)
    plate("paint",[(2.852,2.337,-2.378,3.301,.688),(3.008,2.162,-2.185,3.242,.715)],.036)
    box("rubber",(0,1.613,-2.978),(3.587,1.897,.691),.166,tilt=-.247)
    box("steel",(0,1.669,-3.112),(.166,1.986,.706),.039,tilt=-.284)
    for s in [-1,1]:
        with assembly((s*2.237,1.462,-2.712),yaw=-s*.551,tilt=-.324):
            box("oxide",(0,0,0),(1.334,1.917,.495),.087)
            box("bore",(0,-.273,-.247),(1.19,.988,.127))
            for j in range(6):
                box("iron",(0,-.661+j*.157,-.332),(1.107,.067,.147),.018,tilt=.391)
            box("trim",(0,.329,-.279),(1.119,.068,.076))
            for i in [-1,1]:
                x=i*.308
                tube("iron",(x,.597,-.173),(x,.597,-.418),.24,n=16,bevel=.012)
                tube("steel",(x,.597,-.399),(x,.597,-.455),.208,n=16)
                tube("bore",(x,.597,-.454),(x,.597,-.459),.163,n=16)
                tube("light" if i==s else "lamp",(x,.597,-.455),(x,.597,-.472),.122,n=16)
        # Reinforced side armour, cables, handles and flaking identification stripe.
        for j in range(4):
            z=-1.743+j*1.214
            with assembly((s*3.031,1.366,z),roll=s*.304):
                box("paint",(0,0,0),(.358,1.819,1.139),.072)
                box("olive",(s*.171,0,0),(.082,1.533,.881),.024)
                box("oxide",(s*.231,-.281,0),(.067,.343,1.131),.009)
                box("trim",(s*.244,-.078,0),(.054,.064,1.14),.006)
                for dy in [-.588,.618]:
                    for dz in [-.32,.32]:
                        tube("steel",(s*.172,dy,dz),(s*.245,dy,dz),.054,n=6)
                pipe([(s*.132,.938,-.281),(s*.132,1.057,-.256),(s*.132,1.057,.274),(s*.132,.92,.309)],.037,"iron")
        for j in range(2):
            cable((s*3.411,1.354,-1.682),(s*3.391,1.241,2.013),.388+.126*j,.036,"rubber")
        # Access rail over the ammunition chutes.
        for z in [-1.34,-.266,.816,1.941,2.516]:
            tube("iron",(s*2.175,2.716,z),(s*2.284,3.574,z),.034,n=8)
        tube("steel",(s*2.281,3.571,-1.373),(s*2.281,3.571,2.527),.042,n=10)
        for j in range(7):
            box("iron",(s*1.508,3.052,.101+j*.176),(.699,.093,.098),.019,tilt=.191)
        x=1.674*s
        tube("iron",(x,2.879,2.312),(x,3.74,2.312),.158,.071,n=18)
        tube("rubber",(x,3.674,2.312),(x+.125*s,5.57,2.503),.049,.016,n=8)
        tube("light",(x+.125*s,5.517,2.501),(x+.125*s,5.621,2.512),.049,n=10)
        box("oxide",(1.474*s,1.442,3.364),(1.652,1.163,.523),.069)
        for j in range(6):
            box("iron",(s*(1.016+.184*j),1.536,3.629),(.086,.793,.066))
        tube("iron",(x,3.027,-1.284),(x,3.457,-1.284),.173,n=19)
        tube("light",(x,3.392,-1.284),(x,3.532,-1.284),.199,n=20)
        tube("iron",(x,3.526,-1.284),(x,3.614,-1.284),.218,n=19)
    tube("iron",(0,2.91,-.406),(0,3.341,-.406),1.138,n=24,bevel=.046)
    box("ink",(0,3.46,-.52),(1.964,.421,1.594),.078)
    box("light",(0,3.476,-1.329),(1.47,.103,.057),.018)
    tube("iron",(0,2.979,1.838),(0,3.473,1.838),.51,.321,n=16,bevel=.03)
    tube("steel",(0,3.446,1.838),(0,4.532,1.838),.148,n=14)
    for i in range(4):
        tube("oxide",(0,3.678+.166*i,1.838),(0,3.731+.166*i,1.838),.176,n=12)
    finish("Turret")
    radar()


def cannon():
    plinth()
    carriage()
    for side, name in [(-1,"West"),(1,"East")]:
        pivot=(side*.917,1.63,-2.17)
        x=pivot[0]
        def sleeve(start,end,r,tint,tip=None):
            tube(tint,(x,1.63,-start),(x,1.63,-end),r,tip,n=28,bevel=min(.022,(end-start)*.214))
        sleeve(1.997,3.591,.774,"ink",.651)
        for j in range(7):
            sleeve(3.328+j*.133,3.417+j*.133,.679-j*.026,"rubber")
        sleeve(3.869,6.144,.517,"olive",.467)
        sleeve(5.719,10.871,.389,"iron",.284)
        for a,b,r,mat in [(4.163,4.327,.551,"steel"),(5.891,6.245,.489,"steel"),
                          (6.316,6.691,.451,"oxide"),(6.752,6.891,.434,"trim"),
                          (8.676,9.786,.378,"paint"),(9.769,9.93,.404,"steel"),(10.166,10.214,.343,"trim")]:
            sleeve(a,b,r,mat)
        for i in range(10):
            a=tau*i/10
            with assembly((x,1.63,0),roll=a):
                box("iron",(0,.489,-5.126),(.126,.118,1.671),.018)
                tube("steel",(0,.439,-6.046),(0,.439,-6.275),.044,n=6)
        for dy in [-.422,.422]:
            tube("iron",(x,1.63+dy,-2.471),(x,1.63+dy,-6.314),.149,n=14,bevel=.021)
            tube("steel",(x,1.63+dy,-6.237),(x,1.63+dy,-7.082),.077,n=12)
        sleeve(10.641,11.534,.327,"bore")
        for j in range(4):
            sleeve(10.512+j*.302,10.697+j*.302,.501,"iron")
        for y in [-.374,.374]:
            box("steel",(x,1.63+y,-11.074),(.627,.194,1.105),.042)
        # A recessed bore with a visible wall, so the muzzle remains hollow head on.
        for i in range(32):
            a,b=i*tau/32,(i+1)*tau/32
            def ring(phi):
                return [(x+r*cos(phi),1.63+r*sin(phi),-z) for r,z in
                   [(.483,11.451),(.467,11.664),(.291,11.665),(.284,11.433)]]
            loft("steel",[ring(a),ring(b)])
        sleeve(11.521,11.539,.291,"bore")
        finish(name,pivot)
