"""Crushed radial engines, broken wings and the detached freighter empennage."""
from math import cos, pi, sin, tau
from random import Random

from architecture import cable, pipe
from fittings import ring, bolts
from mesh_parts import assembly, box, loft, panel, tube

def blade(broken=False,bent=False):
    sections=[]
    specs=[(.167,.066,.184),(.362,.109,.321),(.597,.142,.756),
        (1.026,.211,.977),(1.651,.229,1.213),(2.118,.149,1.281),
        (2.233,.121,1.296),(2.384,.096,1.314),(2.421,.018,1.341)]
    if broken:specs=specs[:4]
    for j,(radius,width,twist) in enumerate(specs):
        pts=[]
        dz=max(.0,radius-.836)**1.73*.645 if bent else .0
        for i in range(14):
            a=tau*i/14
            y=sin(a)*width
            z=cos(a)*(.051-.013*radius)
            r=radius-dz*.41
            if broken and j==3:r+=sin(3*a)*.231+.06*cos(7*a)
            pts.append((r,.047*r*r+y*sin(twist)+z*cos(twist),dz+y*cos(twist)-z*sin(twist)))
        sections.append(pts)
    if broken:
        loft("ink",sections,True)
    else:
        loft("ink",sections[:6],True)
        loft("ochre",sections[5:7],True)
        loft("stripe",sections[6:],True)

def motor(torn=False,side=1):
    # Leave steel cylinder heads and the reduction gearbox visible through
    # the missing nacelle covers. The exhaust stubs point behind the prop.
    tube("ink",(0,0,-.79),(0,0,1.735),.511,.693,n=27)
    tube("frame",(0,0,-.843),(0,0,-.284),.432,.714,n=24)
    for i in range(11):
        with assembly((0,0,0),roll=i*tau/11.):
            tube("iron",(.372,0,-.361),(.837,0,-.361),.151,.208,n=10)
            for j in range(7):
                x=.524+.048*j
                tube("zinc" if j==6 else "ink",(x,0,-.361),(x+.021,0,-.361),.21+.006*j,n=10)
            box("iron",(.866,0,-.371),(.123,.287,.343),.051)
            pipe([(.326,-.02,-.77),(.843,-.06,-.578),(.861,-.06,-.469)],.032,"zinc")
            pipe([(.859,.031,-.214),(.823,.072,.251),(.633,.126,.461)],.056,"rust")
            if torn and i in (3,4,5,6,7):continue
            with assembly((.985,.0,-.119)):
                box("marine",(.0,.0,.0),(.065,.572,1.612),.024)
                box("zinc",(.0,.0,-.881),(.084,.579,.162),.017)
                box("iron",(.0,.281,-.187),(.097,.032,1.691),.006)
    for z,g,mat in [(-1.019,.054,"zinc"),(-.842,.03,"ink"),(.616,.041,"ink")]:
        ring(0,0,z,1.,g,mat)
    for i in range(13):
        with assembly((0,0,0),roll=i*tau/13):
            box("frame",(.969,.0,.796),(.061,.423,.47),.013,tilt=-.139)
    tube("zinc",(0,0,.935),(0,.131,2.851),.955,.73,n=30)
    tube("ink",(0,.131,2.846),(0,.275,3.62),.727,.387,n=26)
    for s in [-1,1]:
        tube("rust",(.611*s,-.409,.904),(.739*s,-.581,2.151),.151,.226,n=14)
        tube("ink",(.719*s,-.556,2.06),(.739*s,-.581,2.17),.185,n=13)
    tube("ink",(0,0,-1.416),(0,0,-.672),.297,.356,n=22)
    bolts(0,0,-1.382,.266,11,.037,.085)
    for i in range(4):
        with assembly((0,0,-1.224),roll=(.411 if side==1 else -.237)+i*pi*.5):
            tube("iron",(.211,0,.0),(.519,0,.0),.131,.114,n=13)
            blade(torn and i==2,torn and i in (0,3))
    tube("frame",(0,0,-1.538),(0,.0,-1.368),.377,.38,n=28)
    tube("ochre",(0,0,-1.823),(0,0,-1.531),.222,.376,n=28)
    tube("zinc",(0,0,-1.912),(0,0,-1.82),.083,.222,n=28)

def foil(x,u,s,flip,tip=0.):
    y=.182+.007*x+tip
    chord=7.143-.189*x
    height=chord*.181*sin(pi*u**.721)**.82
    return (s*x,y+height*flip*.473+.041*chord*sin(pi*u),-1.37+chord*(u-.5)+.079*x)

def spar(s):
    # The port beam broke at the inner nacelle, splintering past the fuel cell.
    end=10.714 if s<0 else 19.36
    def skin(x):
        tip=.0 if s>0 else -.236*max(0.,x-8.14)**1.66
        return [foil(x,i/16,s,1,tip) for i in range(17)]+[foil(x,i/16,s,-1,tip) for i in range(15,0,-1)]
    with assembly((0,4.467,0)):
        stations=[.0,2.,4.,6.2,7.524,8.46,9.213,9.462,10.01,10.47,end]
        if s>0:stations=stations[:-1]+[11.68,13.259,15.74,16.318,17.538,18.514,19.187,end]
        for j,(a,b) in enumerate(zip(stations,stations[1:])):
            paint="milk"
            if j==5:paint="marine"
            if j==6:paint="oxide"
            if a>18.:paint="ochre"
            loft(paint,[skin(a),skin((a+b)*.5),skin(b)],True)
            hoop=skin(a)[::2]
            for u,v in zip(hoop,hoop[1:]+hoop[:1]):
                tube("iron",u,v,.018,n=6)
            for k in [0,4,11,16,21,26]:
                tube("zinc",skin(a)[k],skin(b)[k],.023,n=7)
        # Open spar and fractured fuel lines.
        if s<0:
            face=skin(end)
            for k in range(2,15):
                mat="frame" if k%3 else "iron"
                top=face[k]
                toe=face[-k]
                section=1.273+.731*sin(7.351*k)
                point=(top[0]-section,top[1]-.612*section,top[2]+.021*k)
                tube(mat,top,point,.053,.033,n=7)
                tube("iron",toe,(point[0]+.191,point[1]-.251,point[2]),.037,.014,n=6)
                if k in (3,9,13):
                    reach={3:1.32,9:.84,13:2.247}[k]
                    mid=(point[0]-.294,point[1]-.278,point[2]-.085)
                    tip=(point[0]-.468,point[1]-reach,point[2]-.267)
                    tube("ink",point,mid,.02,n=7)
                    cable(mid,tip,reach*.183,.022,"ink")
                    tube("brass",tip,(tip[0],tip[1]-.07,tip[2]),.036,n=8)
        else:
            tube("redlight",(end-.09,.366,-.16),(end+.116,.366,-.16),.073,n=14)
    for x in ([6.348] if s<0 else [6.348,13.139]):
        z=-5.681+.127*x
        with assembly((s*x,4.142+.018*x,z),tilt=-.089 if s<0 else .024,roll=.1*x):
            box("iron",(0,.19,2.421),(1.024,.773,2.16),.16)
            motor(s<0,s)
    # A dropped flap and the actuator scissors behind it.
    with assembly((s*5.97,4.669,1.619),tilt=.438 if s<0 else .214):
        box("zinc",(0,.0,.529),(6.126,.157,1.167),.054)
        box("marine",(0,.0,1.135),(6.14,.093,.151),.028)
        for j in range(11):
            x=-2.911+j*.567
            tube("iron",(x,-.058,0),(x,-.047,1.054),.041,n=9)
            if j%3==0:
                tube("frame",(x,.054,-.616),(x,-.349,.076),.075)
                tube("brass",(x,-.349,.076),(x,-.098,.859),.046)


def tail():
    # The tail carried on along the wash after the keel tore. The end of the
    # freight ramp is clear, but the fin is still visible from the town.
    with assembly((5.221,1.346,10.529),yaw=.941,roll=-.317,tilt=.222):
        profiles=[(.0,2.412,.0),(.44,2.38,.02),(3.221,1.91,.418),(6.214,1.291,.936),
                (9.313,.827,1.386),(11.94,.39,1.628),(12.818,.109,1.713)]
        def loop(z,r,y):
            return [(r*cos(tau*i/32),y+r*.92*sin(tau*i/32),z) for i in range(32)]
        for i,(a,b) in enumerate(zip(profiles,profiles[1:])):
            loft(["ink","zinc","marine","ochre","zinc","ink"][i],[loop(*a),loop(*b)],True)
        ring(0,0,-.017,2.289,.114,"iron")
        ring(0,0,-.091,1.89,.127,"frame")
        for s in [-1,1]:
            tube("jade",(.0,.0,-.113),(1.431*s,1.337,-.189),.091)
            tube("ink",(1.188*s,.0,-.211),(.337*s,1.714,-.201),.072)
            tube("brass",(.0,-1.981,-.093),(.141*s,.948,-.166),.063)
        cable((-1.485,1.517,-.53),(-.15,-.487,-1.267),.56,.04)
        cable((1.71,.813,-.782),(.457,-.687,-1.214),.37,.051,"oxide")
        rng=Random(4431)
        for i in range(28):
            a=tau*i/28
            x,y=2.369*cos(a),2.167*sin(a)
            tube("zinc",(x,y,.029),(x*1.066,y*.951,-rng.uniform(.41,1.8)),.059,.029,n=7)
        # Tapered backswept fin with a separated rudder and freight insignia.
        with assembly((0,0,0),yaw=pi*.5):
            outline=[(-2.892,2.091),(-6.197,4.856),(-8.235,10.194),(-8.788,10.372),(-11.174,10.284),(-11.583,2.)]
            panel("marine",outline,.0,.418)
            panel("oxide",[(-11.205,10.221),(-11.824,10.124),(-12.142,9.716),(-12.624,1.921),(-11.676,2.211)],.0,.284)
            for s in [-1,1]:
                panel("milk",[(-7.692,8.803),(-11.28,8.803),(-11.362,7.819),(-7.348,7.819)],s*.22,.029)
                panel("ochre",[(-7.224,7.613),(-11.312,7.613),(-11.337,7.291),(-7.119,7.291)],s*.222,.029)
                panel("zinc",[(-8.221,10.176),(-8.774,10.368),(-11.141,10.276),(-11.174,9.968),(-8.142,9.944)],s*.221,.026)
                for i in range(5):
                    box("ink",(-11.544-.03*i,3.33+1.354*i,s*.187),(.286,.167,.077),.019)
                # Twin chevrons, part of the air service's painted livery.
                for j in range(2):
                    x=-9.43
                    y=4.571+j*.815
                    panel("milk",[(x-1.22,y),(x,y+.713),(x+1.22,y),(x+1.22,y-.531),(x,y+.182),(x-1.22,y-.531)],s*.239,.023)
        for s in [-1,1]:
            with assembly((0,1.89,8.96),yaw=-s*.256,roll=s*(.061 if s==1 else .376)):
                box("zinc",(3.363*s,.0,.0),(6.776,.298,2.497),.074)
                box("jade",(5.937*s,.0,-.012),(.62,.323,2.503),.056)
                for j in range(8):
                    box("frame",(s*(.946+j*.811),.006,1.29),(.078,.244,.219),.012)
        tube("ink",(0.,10.27,10.215),(0.,10.991,10.215),.052,.014,n=10)
        for sign in [-1,1]:
            tube("iron",(sign*.884,1.288,5.323),(sign*.087,3.66,7.949),.097)
            tube("oxide",(sign*1.342,.414,5.922),(sign*2.735,1.869,9.287),.079)


def torn_engine():
    with assembly((0,0,0),roll=1.111,tilt=.107):
        motor(True,-1)
    tube("ink",(-.581,-.417,1.286),(-.82,-.344,3.48),.172,.088)
    cable((.453,.513,1.128),(-.316,-.448,4.01),.457,.028,"oxide")
    for i in range(5):
        box("frame",(.19+.208*i,-.342,.678),(.089,1.183,.883),.013,tilt=.539,roll=-.41+i*.19)


def end_panel():
    # Outboard section beside the engine. Exposed spar, tip lamp and
    # detached aileron follow the original section's taper and chord.
    def station(x):
        return [foil(x,i/12,-1,1) for i in range(13)]+[foil(x,i/12,-1,-1) for i in range(11,0,-1)]
    with assembly((14.557,.0,.186)):
        stations=[10.728,11.158,12.614,14.321,16.481,17.32,18.176,19.42]
        for j,(a,b) in enumerate(zip(stations,stations[1:])):
            loft(["frame","zinc","milk","marine","ochre","marine","zinc"][j],[station(a),station(b)],True)
        for j in range(1,9):
            a=station(10.779)[j]
            b=(a[0]+.71+.49*sin(j*14.2),a[1]-.147,a[2]+.067*sin(j))
            tube("iron",a,b,.073,.044,n=6)
        for j in range(4):
            tube("iron",station(10.88)[2+2*j],station(19.42)[2+2*j],.043,n=7)
    box("zinc",(-1.155,-.019,1.968),(5.832,.103,.834),.046,tilt=-.179,yaw=.36)
    for j in range(7):
        box("iron",(-3.651+.787*j,.061,2.967-j*.296),(.096,.064,.887),.016,tilt=-.18,yaw=.36)
