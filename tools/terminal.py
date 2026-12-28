"""Industrial-era station over the pit railway, dimensions measured from the forecourt."""

from math import cos, sin, pi, tau, sqrt
from random import Random

from architecture import cable, drain, facade, pipe, transom, veranda
from fittings import bolts, ring
from letterpress import frame, notice, page
from mesh_parts import assembly, beam, box, loft, panel, plate, tube
from residence import rubble, trunk


SLAB=.146
RISE=.177
TREAD=.316
TOP=SLAB+48*RISE
EDGE=5.28-48*TREAD-1.95
rng=Random(134891)


def staircase():
    # Cast concrete treads on two sloped flights. Handrails turn with the landing.
    for h,z in [(SLAB,5.28),(SLAB+24*RISE,5.28-24*TREAD-1.95)]:
        with assembly((0,h,z),yaw=pi*.5):
            run=24*TREAD
            rise=24*RISE
            for i in range(24):
                x=i*TREAD
                y=(i+1)*RISE
                box("slab",(x+.5*TREAD,y-.116,0),(TREAD+.003,.232,5.521),.004)
                box("brass",(x+.024,y+.003,0),(.04,.007,5.49),0)
            beam("cement",(-.016,-.196),(run,rise-.196),.337,5.262,0.)
            for s in [-1,1]:
                dx=s*2.702
                beam("chipped",(.056,.156),(run,rise+.156),.369,.239,dx)
                beam("brass",(.039,1.108),(run,rise+1.108),.077,.096,dx)
                beam("frame",(.01,.569),(run,rise+.569),.039,.063,dx)
                for i in range(25):
                    box("jade",(.044+i*TREAD,.702+i*RISE,dx),(.043,.767,.043),.005)
                for i in [0,12,24]:
                    box("chipped",(i*TREAD,.514+i*RISE,dx),(.186,1.144,.22),.026)
                    box("brass",(i*TREAD,1.108+i*RISE,dx),(.216,.06,.245),.014)
    box("cement",(0,SLAB+24*RISE-.191,-3.279),(5.732,.382,1.957))
    for s in [-1,1]:
        with assembly((s*2.702,SLAB+24*RISE,-3.279),yaw=pi*.5):
            veranda(-.957,.953,0,0,"jade",1.108)
            box("brass",(0,1.113,0),(2.013,.064,.091))
            box("chipped",(0,-2.32,0),(.718,4.176,.711))
            box("marine",(0,-1.214,0),(.74,.366,.746))
    for i in range(3):
        z=5.971-.166*i
        for s in [-1,1]:
            box("chipped",(s*(3.098+.055*i),.622,z),(.411,1.07,.142))


def platform():
    y=TOP
    # The outer lip is 14 cm from the train. Nose blocks, shelter columns and
    # handrails leave a usable connection between the stairs and central door.
    box("slab",(-3,y-.282,(-17.691+EDGE)*.5),(51.4,.564,EDGE+17.691))
    box("cement",(-3,y-.668,-13.268),(51.23,.491,1.648))
    for i in range(9):
        x=-27.277+i*6.059
        if abs(x)<2.64:continue
        with assembly((x,0,-13.6)):
            box("cement",(0,.714,0),(1.542,13.21,1.631),.121)
            box("chipped",(0,6.988,-.812),(1.369,1.637,3.184),.193)
            box("oxide",(0,6.107,0),(1.548,.57,1.687))
    for i in range(34):
        x=-27.939+i*1.513
        box("chipped",(x,y-.077,-17.563),(1.501,.178,.294),.011)
        if i not in [6,7,22,26,27]:
            box("hazard",(x,y+.011,-17.034),(1.486,.023,.102),.006)
    for side in [-1,1]:
        x=22.596 if side==1 else -28.58
        with assembly((x,y,-14.738),yaw=pi*.5):
            veranda(-2.867,2.749,.0,0,"jade")
    veranda(-28.609,-2.811,y,-11.91,"jade")
    veranda(2.811,22.61,y,-11.91,"jade")
    for x in [-24.821,-19.09,-13.359,-7.628,6.588,12.319,18.05]:
        with assembly((x,y,-13.425),yaw=pi*.5):
            box("chipped",(0,.287,0),(.746,.572,.791),.064)
            box("teal",(0,1.781,0),(.229,3.218,.244),.018)
            beam("frame",(-1.58,3.981),(3.763,3.446),.196,.203,0)
            for s in [-1,1]:
                beam("jade",(0,2.273),(s*1.687,3.784-s*.214),.142,.137,0)
            box("filament",(1.992,3.437,0),(.314,.064,1.616))
    for x,w in [(-17.02,21.34),(13.718,16.925)]:
        with assembly((x,y+3.772,-14.484),tilt=-.103):
            for k in range(7):
                box("teal" if k%2==0 else "roof",(0,.035,.804*k-2.428),(w,.109,.824),.022)
                box("frame",(0,.116,.804*k-2.049),(w,.132,.073))
            for z in [-2.827,0.,2.827]:
                box("frame",(0,-.121,z),(w+.34,.212,.146))


def vault():
    # Barrel vault in riveted iron. The eastern roof has lost two full panes
    # and the remnants of their diagonal braces hang in the stairwell.
    def curve(i,r=0):
        return ((6.86+r)*cos(i*pi/20),10.44+(4.86+r)*sin(i*pi/20))
    for j in range(8):
        z=8.698-j*3.174
        for i in range(20):
            m="frame" if j in [0,7] else "jade"
            beam(m,curve(i),curve(i+1),.231,.268,z)
            if j in [0,3,7]:
                beam("oxide",curve(i,-.432),curve(i+1,-.432),.098,.158,z-.153)
                beam("iron",curve(i),curve(i+1,-.432),.056,.115,z-.153)
            if j==7:continue
            u,v=curve(i)
            box("iron",(u,v+.034,z-1.587),(.094,.112,3.214))
            roof="pane" if 6<=i<14 else "teal"
            if (j,i) in [(3,8),(3,9),(4,8),(4,9),(4,10),(1,6),(5,13),(6,2)]:
                if i==8:
                    tube("frame",(u,v,z),(u+.286,v-1.66,z-2.38),.047,n=9)
                continue
            beam(roof,curve(i,.074),curve(i+1,.074),.064,3.224,z-1.587)
    cable((-6.41,10.846,.581),(6.7,10.958,.561),1.986,.024)
    for s in [-1,1]:
        for j in range(7):
            z=7.111-j*3.174
            with assembly((s*6.734,0,z),yaw=s*pi*.5):
                transom(0,8.341,0,2.824,3.964,4,"frame","pane" if not (s==1 and j in [3,4]) else None)
                box("teal",(0,10.493,0),(3.306,.32,.316))
        for j in range(8):
            z=8.698-j*3.174
            box("chipped",(6.751*s,5.063,z),(.543,10.86,.50),.052)
            box("jade",(6.751*s,6.221,z),(.785,.463,.697))
            box("slab",(6.751*s,10.11,z),(.872,.491,.721),.049)
            beam("frame",(s*6.66,8.441),(s*5.09,12.462),.213,.231,z)
    # A fan of glazing sits directly over the doors. Broken panes leave the
    # spokes exposed. The cast wheel and wings are part of the mullion work.
    z=8.756
    for i in range(20):
        a,b=curve(i,-.169),curve(i+1,-.169)
        if i not in [3,4,11,17]:
            panel("pane",[(0,10.432),a,b],z,.044)
        beam("jade",(0,10.433),a,.105,.119,z+.082)
        beam("brass",curve(i,-2.278),curve(i+1,-2.278),.126,.142,z+.119)
    for i in range(10):
        x=(i-4.5)*1.313
        box("pane",(x,7.678,z),(1.317,5.41,.044),0)
        box("iron",(x+.658,7.678,z+.069),(.091,5.518,.127))
    for y in [5.074,6.173,8.078,10.415]:
        box("jade",(0,y,z+.039),(13.663,.134,.194))
    with assembly((0,9.88,8.928)):
        tube("jade",(0,0,0),(0,0,.189),1.441,n=48,bevel=.081)
        ring(0,0,.216,1.267,.083,"brass")
        for i in range(10):
            beam("brass",(0,0),(1.248*cos(i*tau/10),1.248*sin(i*tau/10)),.092,.141,.184)
        tube("oxide",(0,0,.173),(0,0,.299),.416,n=24)
        tube("brass",(0,0,.302),(0,0,.367),.246,n=24)
        for s in [-1,1]:
            for k in range(4):
                y=.53-.312*k
                x=5.86-.872*k
                panel("jade",[(s*1.248,y),(s*x,y+.359),(s*(x-.31),y+.147),(s*1.248,y-.252)],.118,.182)
                beam("brass",(s*1.36,y),(s*x,y+.377),.091,.075,.242)


def canopy():
    # Six deep radial brackets carry a cantilever above the old taxi rank.
    box("chipped",(0,4.964,9.957),(17.05,.373,3.496),.104)
    for side in [-1,1]:
        for y,r,m in [(4.958,1.79,"chipped"),(5.132,1.843,"teal"),(4.762,1.847,"jade")]:
            tube(m,(side*8.51,y-.061,9.96),(side*8.51,y+.067,9.96),r,n=32,bevel=.016)
        for k in range(3):
            x=side*(3.34+k*2.37)
            with assembly((x,0,8.633),yaw=-pi*.5):
                beam("frame",(.29,3.483),(2.677,4.836),.176,.213,0)
                beam("brass",(.368,3.816),(1.866,4.82),.068,.22,.0)
    for y in [4.74,5.167]:
        box("teal",(0,y,11.729),(17.136,.136,.113))
    for dx in [-1,1]:
        x=dx*2.581
        box("chipped",(x,2.333,8.556),(.728,5.284,.875),.061)
        for bottom,high,m in [(.076,1.032,"slate"),(1.113,.263,"rust"),(3.859,.618,"marine")]:
            box(m,(x,bottom+high*.5,8.566),(.887,high,.962))
        for gap in [-.245,0,.245]:
            box("jade",(x+gap,2.631,9.021),(.046,2.493,.104))
        transom(dx*4.776,2.464,8.637,3.539,3.724,4,"frame","pane")
        box("brick",(dx*4.776,.067,8.473),(3.657,1.108,.346))
        box("chipped",(dx*4.776,4.473,8.457),(3.657,.587,.358))
        with assembly((dx*2.211,0,8.516),yaw=dx*1.286):
            # Hinged, partially open brass doors, outside the capsule path.
            x=-dx*.965
            box("jade",(x,.582,0),(1.889,.924,.108))
            transom(x,2.361,.0,1.912,2.699,2,"teal","pane")
            pipe([(x-dx*.701,1.071,.007),(x-dx*.701,1.064,.113),(x-dx*.701,1.941,.116),(x-dx*.701,1.944,.017)],.029,"brass")
    box("frame",(0,3.77,8.538),(4.394,.173,.293))
    transom(0,4.343,8.601,4.289,.943,6,"jade","pane")
    for x in [-5.887,-1.938,1.938,5.887]:
        tube("frame",(x,4.719,10.402),(x,4.422,10.402),.148,.369,n=16)
        tube("filament",(x,4.417,10.402),(x,4.371,10.402),.286,n=16)


def signal_box():
    # An oval observation gallery cantilevers over the baggage room.
    with assembly((-10.025,0,4.542)):
        for y,h,r,m in [(6.066,.36,4.012,"chipped"),(6.407,1.12,3.679,"brick"),(7.365,.215,3.84,"slab"),
                      (7.541,2.217,3.603,"glass"),(9.674,.459,3.937,"teal"),(10.043,.258,4.003,"chipped")]:
            tube(m,(0,y,0),(0,y+h,0),r,n=40,bevel=.044)
        for i in range(18):
            with assembly((0,0,0),yaw=i*tau/18):
                box("jade",(0,8.652,3.595),(.109,2.327,.157),.014)
                box("zinc",(0,8.978,3.568),(1.323,.062,.106),.006)
                if i%3==0:
                    box("cement",(0,8.211,3.734),(.319,3.612,.361),.047)
        for y in [7.1,7.241,9.827]:
            tube("brass",(0,y,0),(0,y+.052,0),3.948,n=40)
        tube("slab",(0,10.274,0),(0,10.548,0),2.602,n=32)
        tube("iron",(0,10.412,0),(0,14.715,0),.098,.047,n=12)
        for i in range(3):
            a=tau*i/3
            cable((0,13.621,0),(2.46*cos(a),10.401,2.48*sin(a)),.152,.019)
            box("iron",(0,13.276+i*.44,0),(2.41-.329*i,.051,.056),yaw=.5)
        tube("redlight",(0,14.613,0),(0,14.871,0),.073,n=9)


def parcel_room():
    # A bomb has opened the south gable. The last standing piers now expose
    # the headers and roof joists, with rubble spilling onto the former apron.
    x=11.529
    with assembly((x,0,5.339)):
        front=[(-4.77,6.238),(-3.52,6.197),(-3.477,5.163),(-3.085,4.949),
               (-3.246,4.336),(-2.61,3.863),(-2.49,3.316),(-2.114,3.039),(-2.192,2.289),
               (-1.833,1.946),(-1.241,1.821),(-1.022,.96),(-.292,.921),(.145,.427),(1.273,.49),
               (1.632,.997),(2.271,1.125),(2.288,1.717),(2.765,1.865),(3.019,3.242),
               (3.523,3.119),(3.548,4.472),(3.909,4.529),(4.006,5.747),(4.434,5.818),(4.78,6.252)]
        panel("brick",[(-4.77,-.183)]+front+[(4.78,-.183)],0,.493)
        for k,(u,v) in enumerate(front[2:-1]):
            box("spall",(u,v,.049),(.367,.28,.546),.023,roll=rng.uniform(-.43,.294),yaw=rng.uniform(-.21,.39))
            if k%3==0:
                pipe([(u,v-.17,0),(u-.28,v+.731,.19),(u-.82,v+.92,.33)],.039,"rebar")
        for x0 in [-3.374,1.229,3.29]:
            rubble(x0,.153,.168,1.994,48)
    with assembly((16.223,0,-2.97),yaw=pi*.5):
        facade(16.52,6.257,"brick",[(a,3.,1.771,4.41) for a in [-5.46,-1.627,2.247]])
        for j,a in enumerate([-5.46,-1.627,2.247]):
            transom(a,3.07,.06,3.,2.63,4,"frame",None if j==0 else "pane")
        for a in [-7.951,-3.683,.294,4.376,7.975]:
            box("chipped",(a,2.911,.068),(.454,6.803,.611),.049)
    box("slab",(11.48,6.168,-6.116),(9.6,.336,10.82))
    for j in range(6):
        z=-.398+j*1.064
        beam("frame",(6.51,6.184),(16.44 if j<4 else 10.37,6.122-.197*j),.228,.168,z)
    for i in range(6):
        x=7.652+i*1.466
        end=rng.uniform(1.36,3.75) if i in [0,1,5] else rng.uniform(-.61,1.732)
        box("roof",(x,6.288-.098*end,.5*end-.439),(1.391,.157,end+.862),tilt=.116)
    for z in [-7.584,-3.743,.671]:
        with assembly((12.375,.179,z),yaw=.293*sin(z)):
            for i in range(2):
                x0=(i-.5)*1.39
                box("plank",(x0,.516,0),(1.276,1.032,.958),.041)
                for dx in [-.509,.509]:
                    box("iron",(x0+dx,.518,0),(.048,1.067,1.006))
                for f in [-1,1]:
                    beam("timber",(x0-.573,.064),(x0+.552,.98),.118,.05,.51*f)
            trunk(.199,1.063,0,"wine")


def shell():
    # Only the full-height hall reaches the upper platform. Service wings
    # step back from the canopy and use different structural damage.
    box("slab",(0,-.122,-.938),(33.832,.461,22.468),.051)
    box("tile",(0,.091,-1.391),(32.61,.11,20.836),.019)
    box("chipped",(0,.041,10.96),(24.388,.128,1.793),.036)
    for x in [-6.774,6.774]:
        with assembly((x,0,-1.64),yaw=(pi*.5 if x>0 else -pi*.5)):
            sign=1 if x<0 else -1
            facade(20.36,6.327,"brick",[(-3.945*sign,2.593,0,3.427),(2.403*sign,2.587,0.,3.667)])
            for y in [.354,5.471]:
                if y>1:
                    box("teal",(0,y,.048),(20.42,.291,.206))
    with assembly((-11.556,0,6.832)):
        facade(9.728,6.329,"brick",[(-1.531,4.566,1.024,3.728),(2.581,1.98,.142,3.603)])
        transom(-1.531,2.376,0,4.566,2.704,5,"teal","pane")
        with assembly((2.581,1.856,.028)):
            box("jade",(0,0,0),(2.03,3.536,.133))
            transom(0,.589,.08,1.709,1.843,3,"frame","glass")
            box("brass",(0,-.518,.099),(1.749,.152,.073))
        for y in [.395,4.298,5.577]:
            box("marine",(0,y,.057),(9.842,.162,.253))
        for k in range(5):
            box("cement",(-4.218+1.323*k,5.026,.154),(.726,.806,.347))
    with assembly((-16.368,0,-2.416),yaw=-pi*.5):
        facade(18.557,6.328,"brick",[(a,3.097,1.194,4.231) for a in [-6.821,-2.274,2.273,6.819]])
        for a in [-6.821,-2.274,2.273,6.819]:
            transom(a,2.716,.037,3.097,3.023,4,"teal","pane")
        for a in [-9.066,-4.574,0.,4.574,9.067]:
            box("chipped",(a,3.019,.027),(.477,6.543,.519),.056)
            box("slate",(a,.426,.06),(.667,1.139,.643),.036)
        drain(-7.473,6.435,.261)
    box("cement",(-11.73,6.309,-2.452),(10.213,.432,19.147),.034)
    box("jade",(-11.73,6.551,-2.452),(10.227,.16,19.309))
    for x in [-14.974,-12.588,-9.523]:
        for m,y,r in [("cement",6.596,.727),("teal",6.952,.481),("iron",7.462,.654)]:
            tube(m,(x,y,-7.49),(x,y+.653,-7.49),r,n=18,bevel=.069)
    box("brick",(0,2.814,-11.537),(32.3,6.363,.458))
    for x in [-4.592,4.592]:
        box("slab",(x,7.292,-11.617),(3.646,2.249,.552))
        transom(x,3.014,-11.262,2.711,3.442,4,"jade","glass")
    for side in [-1,1]:
        x=side*6.788
        for y,h,m in [(.439,1.142,"slate"),(2.817,4.399,"chipped"),(6.612,3.445,"brick"),
                       (9.91,3.23,"chipped"),(11.736,.366,"jade")]:
            box(m,(x,y,8.563),(1.472,h,1.356),.099)
        for k in [-1,0,1]:
            box("teal",(x+k*.329,6.236,9.231),(.166,8.668,.191),.032)
        for k in [0,1]:
            box("brass",(x,10.918+.29*k,9.258),(1.343,.118,.171))
    staircase()
    platform()
    vault()
    canopy()
    signal_box()
    parcel_room()


def locker_door(marked=True):
    box("marine",(.341,0,0),(.683,.59,.052),.021)
    box("brass",(.56,.009,.029),(.114,.17,.025))
    tube("ink",(.561,.015,.031),(.561,.015,.057),.026,n=12)
    pipe([(.48,-.078,.022),(.48,-.078,.092),(.48,.1,.092),(.48,.1,.022)],.018,"zinc")
    for i in range(3):
        box("ink",(.23,-.167+.041*i,.029),(.189,.019,.023),.004,tilt=.22)
    if marked:
        box("brass",(.241,.074,.04),(.236,.136,.031),.016)
        pipe([(.184,.132,.043),(.184,.186,.043),(.297,.186,.043),(.297,.132,.043)],.014,"brass")
        for x in [.166,.316]:
            box("jade",(x,.074,.062),(.016,.137,.017),0)


def left_luggage():
    with assembly((-6.204,SLAB,3.974),yaw=pi*.5):
        box("jade",(0,1.126,-.286),(3.709,2.139,.069))
        box("timber",(0,.122,0),(3.706,.244,.745))
        for k in range(4):
            box("iron",(0,.251+.636*k,0),(3.691,.047,.682))
        for k in range(6):
            box("teal",((k-2.5)*.727,1.214,0),(.047,1.988,.676))
        for i in range(5):
            for j in range(3):
                if i==2 and j==1:continue
                with assembly(((i-2)*.727-.341,.568+j*.636,.361),yaw=-.621 if i==0 and j==2 else .0):
                    locker_door(False)
        with assembly((-.034,.923,.021),tilt=-pi*.5,yaw=.192):
            page(14,.2,.284,.003)
        trunk(-.874,2.187,.009,"wine")
        trunk(.339,2.187,.061,"ink")


def ticket_office():
    # The ticket office occupies the north wing below the signal box. Arched
    # grilles, queue rails, paper spools and brass trays replace a sign.
    with assembly((-9.971,SLAB,.763),yaw=pi*.5):
        box("jade",(0,.478,0),(7.383,.961,.586),.028)
        box("timber",(0,.984,0),(7.513,.114,.941),.033)
        box("timber",(0,3.149,.023),(7.526,.245,.521),.032)
        for i in [-1,0,1]:
            x=i*2.417
            for u in [-1,1]:
                box("frame",(x+u*1.125,2.021,.134),(.116,2.081,.184))
                box("ink",(x+u*1.076,1.941,.183),(.054,1.773,.124))
            for j in range(-8,9):
                y=1.043+.601*sqrt(max(.0,1.-(j/3.)**2))
                box("brass",(x+j*.117,(y+3.099)*.5,.14),(.022,3.099-y,.024),0)
            for k in range(14):
                a=pi*k/14
                b=a+pi/14
                beam("jade",(x+.356*cos(a),1.051+.63*sin(a)),(x+.356*cos(b),1.051+.63*sin(b)),.036,.073,.137)
            tube("jade",(x,2.419,.104),(x,2.419,.186),.259,n=20)
            ring(x,2.419,.197,.202,.023,"brass")
            box("brass",(x,1.059,.186),(.563,.042,.446),.015)
            box("ink",(x,1.078,.205),(.474,.012,.361),.005)
            with assembly((x,1.091,.224),yaw=.897+i*.553,tilt=-pi*.5):
                page(14,.132,.181)
            for k in range(4):
                tube("paper",(x-.983+k*.182,1.093,-.118),(x-.983+k*.182,1.093,-.246),.081,n=16)
            tube("ink",(x,2.64,.596),(x,3.36,.596),.022)
            tube("teal",(x,2.741,.596),(x,2.53,.596),.105,.286,n=16)
            tube("filament",(x,2.526,.596),(x,2.487,.596),.191,n=16)
        for side in [-1,1]:
            for k in [0,1]:
                x=1.232*side
                z=.913+k*1.841
                tube("iron",(x,.012,z),(x,.134,z),.215,.173,n=16)
                tube("brass",(x,.124,z),(x,1.068,z),.041,n=14)
                tube("ink",(x,.945,z),(x,1.133,z),.067,n=12)
            cable((x,1.0,.913),(x,1.,2.754),.214,.035,"wine")
    with assembly((-14.562,SLAB,-10.995)):
        box("plank",(0,1.092,0),(2.418,2.183,.496))
        for k in range(5):
            for i in range(4):
                x=(k-2)*.461
                y=i*.447+.376
                box("jade",(x,y,.281),(.428,.414,.067))
                box("brass",(x,y+.032,.319),(.197,.087,.027))
                tube("ink",(x,y-.076,.318),(x,y-.076,.384),.021,n=9)
    for i in range(3):
        with assembly((-12.639+i*1.267,2.447,6.473),yaw=pi):
            frame([4,8,6][i],.789,"brass")
    for i in range(3):
        trunk(-8.398+i*.779,.164,-5.941,["wine","ink","jade"][i])


def station_bench(length=2.64):
    for x in [-length*.381,0,length*.381]:
        pipe([(x,0,.226),(x,.428,.181),(x,.424,-.223),(x,0,-.254)],.039,"iron")
        pipe([(x,.189,-.248),(x,.536,-.168),(x,1.058,-.287)],.036,"jade")
        if x!=0:
            pipe([(x,.461,.21),(x,.679,.186),(x,.684,-.204)],.024,"frame")
    for j in range(5):
        box("timber" if j==3 else "plank",(0,.479,.231-j*.103),(length,.051,.095),.011)
    for j in range(4):
        box("plank",(0,.623+.127*j,-.164-j*.03),(length,.117,.048),.011,tilt=-.196)


def waiting():
    with assembly((5.719,SLAB,3.578),yaw=-pi*.5):
        station_bench(3.346)
        trunk(.333,.511,.134,"wine")
    with assembly((5.792,SLAB,-3.107),yaw=-pi*.5):
        station_bench(2.764)
    for j,x in enumerate([-22.,-15.651,-9.637,8.978,14.314]):
        with assembly((x,TOP,-12.476),yaw=pi):
            station_bench(3.39)
            if j in [0,3]:
                trunk(-1.027,.509,.043,"wine" if j else "teal")
                trunk(.627,.019,.699,"ink")
    # Three glass lanterns hang from the undamaged transverse beams.
    for z,h in [(5.515,5.843),(-.827,8.427),(-7.173,11.643)]:
        tube("iron",(0,h, z),(0,15.344,z),.029,n=12)
        tube("jade",(0,h+.719,z),(0,h+.412,z),.146,.479,n=12)
        tube("filament",(0,h+.418,z),(0,h-.127,z),.399,.343,n=12)
        for k in range(8):
            a=k*tau/8
            tube("brass",(.415*cos(a),h+.442,z+.415*sin(a)),(.363*cos(a),h-.126,z+.363*sin(a)),.021,n=8)
        tube("jade",(0,h-.082,z),(0,h-.194,z),.366,.196,n=12)
    for side in [-1,1]:
        with assembly((side*6.485,3.082,-2.428),yaw=-side*pi*.5):
            for k in range(2):
                with assembly((1.784*k-.83,0.,0.)):
                    frame(([5,11] if side==1 else [8,6])[k],1.26,"timber")
    # Dropped pages in the baggage room remain below the player's step height.
    for i in range(28):
        with assembly((rng.uniform(3.64,11.76),SLAB+.012,rng.uniform(-2.439,4.272)),yaw=rng.uniform(0,tau),tilt=-pi*.5):
            page(rng.choice([13,14,14,5]),rng.uniform(.119,.224),.241,.022)


def repair_cases():
    with assembly((-6.204,SLAB,3.974),yaw=pi*.5):
        for j in [0,1]:
            y=1.004+j*.184
            box("frame",(0,y,.029),(.545,.168,.436),.031)
            box("teal",(0,y+.056,.03),(.568,.074,.446),.031)
            for x in [-.18,.18]:
                box("brass",(x,y,.245),(.052,.107,.043))
        with assembly((.067,1.295,.083),tilt=-pi*.5,yaw=.197):page(14,.201,.296,.003)
        for y in [1.002,1.186]:
            pipe([(-.089,y,.219),(-.088,y,.306),(.088,y,.306),(.089,y,.219)],.014,"ink")


def station_key():
    ring(0,.0,.0,.036,.005,"brass")
    box("brass",(0,-.079,0),(.013,.118,.013))
    box("brass",(.016,-.127,0),(.031,.027,.012))
    with assembly((.042,-.068,.018),roll=.274):
        box("zinc",(0,0,0),(.051,.093,.009),.008)
        box("ink",(0,-.012,.005),(.038,.023,.004),.002)
        pipe([(-.009,.001,.007),(-.009,.01,.007),(.009,.01,.007),(.009,.001,.007)],.002,"ink")
