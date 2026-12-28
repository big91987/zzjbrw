"""The last municipal streetcar, pitched into the flooded washout."""
from math import cos, sin, pi, tau, atan2, hypot
from random import Random

from architecture import cable, pipe
from fittings import ring, bolts, wheel_valve
from letterpress import frame, notice
from mesh_parts import assembly, box, tube, loft, panel, beam
from railcar import truck
from ruins import fall, pane, concrete

def cab_end(rng):
    # A round, three-light dash, with a low life guard and wide headlamp.
    # Each plank in the outer skirt follows the curve of the platform end.
    for j in range(10):
        a=(j-4.5)*.237
        with assembly((6.882+1.479*cos(a),0,1.479*sin(a)),yaw=pi*.5-a):
            box("oxide",(0,1.746,.0),(.36,1.136,.137),.007)
            for y,m,h,r in [(1.129,"iron",.173,.247),(1.335,"brass",.049,.147),(2.107,"milk",.091,.156),(2.281,"timber",.116,.206),(3.336,"milk",.224,.16)]:
                box(m,(0,y,0),(.392,h,r),0)
            if j%2==1:
                box("chalk",(-.168,2.851,0),(.085,1.036,.119),.007)
            if j not in [1,2,7]:
                box("pane",(0,2.78,0),(.36,.943,.025),0)
    with assembly((8.382,1.819,0),yaw=pi*.5):
        for z,r,d,m in [(.011,.231,.129,"iron"),(.113,.194,.096,"brass"),(.201,.151,.016,"glass")]:
            tube(m,(0,0,z),(0,0,z+d),r,n=28,bevel=.009)
        ring(.0,.0,.205,.173,.015,"zinc")
        for i in [-1,1]:
            tube("rubber",(.228*i,-.172,.045),(.218*i,-.021,.061),.027,n=10)
            tube("frame",(.217*i,-.036,.059),(.144*i,.134,.077),.021,n=10)
            box("rust",(.437*i,-1.121,-.085),(.139,.152,1.188),.009)
        box("frame",(0,-1.203,.451),(1.863,.19,.134))
        for j in range(15):
            x=(j-7)*.118
            tube("frame",(x,-1.203,.451),(x,-1.501,.792),.023,n=9)
        tube("iron",(-.947,-1.507,.804),(.946,-1.507,.804),.058,n=10)
    box("plank",(7.746,1.591,.0),(.667,.852,1.653))
    box("iron",(7.746,2.041,0),(.731,.098,1.774))
    tube("frame",(7.553,2.028,.187),(7.553,2.231,.187),.126)
    tube("brass",(7.553,2.231,.187),(7.494,2.293,.496),.033)
    tube("ink",(7.494,2.293,.496),(7.494,2.451,.496),.031)

def streetcar():
    rng=Random(56)
    with assembly((15.12,-4.14,.31),roll=-.739):
        box("iron",(0,1.096,0),(15.226,.244,2.583),.037)
        box("boards",(0,1.212,0),(15.442,.068,2.701))
        for j in [-1,1]:
            with assembly((j*5.469,0,0)):
                truck()
            with assembly((0,0,0),yaw=pi if j<0 else 0):
                cab_end(rng)
        for s in [-1,1]:
            # Folded four leaf doors and a surviving boarding step.
            with assembly((0,0,s*1.336),yaw=pi if s<0 else 0):
                box("oxide",(0,1.701,0),(10.379,1.071,.139))
                box("milk",(0,3.389,0),(14.936,.301,.173))
                for m,y,h in [("brass",1.388,.043),("milk",2.151,.091),("timber",2.267,.087),("ink",1.117,.073)]:
                    box(m,(0,y,.035),(10.394,h,.16),0)
                for j in range(10):
                    x=(j-4.5)*1.035
                    box("milk",(x-.52,2.782,.013),(.109,1.13,.169))
                    with assembly((x,2.786,-.024)):
                        pane(rng,.935,1.009,"timber",.479)
                    for y in [1.563,1.952]:
                        for t in [-.43,.43]:
                            tube("frame",(x+t,y,.064),(x+t,y,.091),.019,n=7)
                for a in [-1,1]:
                    x=6.067*a
                    box("ink",(x,.971,.166),(1.852,.121,.515),.012)
                    box("hazard",(x,.663,.369),(1.839,.073,.331))
                    for d in [-.697,.696]:
                        box("frame",(x+d,1.894,.0),(.114,2.575,.137))
                        tube("brass",(x+d,1.168,.126),(x+d,2.179,.126),.026,n=9)
                    for i in range(4):
                        stuck=a*s<0
                        f=(i-1.5)*(.165 if stuck else .329)
                        with assembly((x+f+(.356 if stuck else 0),0,0),yaw=(.981 if not i%2 else -.981) if stuck else 0):
                            box("teal",(.0,1.686,0),(.326,.918,.07))
                            box("milk",(.0,3.136,0),(.329,.193,.074))
                            box("pane",(.0,2.591,0),(.298,.904,.018),0)
                            box("ink",(.14,2.573,0),(.046,.923,.064))
                for j in range(4):
                    ext=j*.138
                    box("plank",(0,1.695,-.196-ext),(9.741,.079,.129),.017)
                    box("timber",(0,1.891+ext,-.151+ext*.183),(9.679,.119,.071))
                for i in range(7):
                    x=(i-3)*1.514
                    box("iron",(x,1.415,-.528),(.084,.499,.294))
                    tube("brass",(x,2.082,-.199),(x,3.334,-.199),.026,n=10)
                tube("brass",(-5.114,3.147,-.779),(5.114,3.147,-.779),.034,n=10)
                for i in range(13):
                    x=(i-6)*.794
                    if rng.random()>.786:continue
                    tube("wine",(x,3.143,-.779),(x+.173*s,2.951,-.779),.021,n=8)
                    ring(x+.229*s,2.857,-.779,.098,.014,"cloth")
                with assembly((3.677,1.736,.121)):frame(11,.433,"frame")
        # Clerestory ventilator, double diamond collector and return shoe.
        for y,w,m in [(3.481,1.48,"frame"),(3.625,1.334,"jade"),(3.778,.884,"ink"),(3.904,.942,"milk")]:
            box(m,(0,y,0),(16.265,.165,2*w),.073)
        for s in [-1,1]:
            for i in range(23):
                box("brass",((i-11)*.679,3.777,.892*s),(.069,.163,.05),0)
            for x in [-5.,-3.,3.,5.]:
                tube("iron",(x,3.983,.506*s),(x,4.133,.506*s),.062,n=8)
            box("frame",(0,4.112,.506*s),(10.304,.065,.118),0)
        for x in [-6.133,6.133]:
            for i in range(13):
                box("zinc",(x+.074*(i-6),4.006,0),(.036,.057,1.017),.008,roll=-.271)
        for s in [-1,1]:
            for x in [-.929,.929]:
                tube("ink",(x,3.936,s*.618),(x,4.349,s*.618),.117,n=10)
                for i in range(6):
                    tube("iron",(x,4.013+.054*i,s*.618),(x,4.042+.054*i,s*.618),.171,n=10)
                beam("oxide",(x,4.283),(x*2.17-.299,5.163),.099,.108,s*.605)
                beam("rust",(x*2.17-.299,5.163),(-1.193,6.018),.093,.103,s*.605)
        tube("ink",(-1.193,6.018,-1.199),(-1.193,6.018,1.199),.058,n=12)
        cable((-2.3,4.149,.517),(-6.498,3.978,1.479),.534)
        tube("zinc",(-4.081,1.246,.123),(-4.081,3.355,.123),.043)
        for i in range(8):
            box("rust",(.349*i-.117,.713,.034),(.219,.511,1.532),.031)

def ironwork(x,z):
    with assembly((x,.0,z)):
        for mat,y,top,r1,r2 in [("frame",0,.31,.347,.34),("iron",.25,1.814,.218,.159),("jade",1.717,6.518,.128,.084)]:
            tube(mat,(0,y,0),(0,top,0),r1,r2,n=12,bevel=.014)
        for y,r in [(.376,.272),(1.716,.204),(1.816,.19),(4.744,.152),(5.745,.127),(6.431,.189)]:
            tube("brass",(0,y-.041,0),(0,y+.063,0),r,n=12)
        tube("jade",(0,6.574,0),(0,6.846,0),.157,.037,n=12)
        for j in range(6):
            a=tau*j/6
            tube("iron",(.236*sin(a),.297,.236*cos(a)),(.19*sin(a),.934,.19*cos(a)),.03,n=7)

def trackbed():
    rng=Random(723)
    for d in [-1,1]:
        z=.31+d*.756
        box("ink",(-16.112,.001,z),(50.4,.04,.189),.0)
        for width,y in [(.107,.023),(.05,.039)]:
            box("zinc",(-16.112,y,z),(50.358,.019,width),0)
        end=10.583 if d==1 else 11.38
        box("iron",((end+9.)*.5,.034,z),(end-9.,.068,.123),0)
        if d>0:
            pipe([(end,.033,z),(12.,-.118,z),(12.977,-.643,z),(14.04,-2.163,z+.26),(17.455,-4.37,z+1.938)],.079,"rust")
        else:
            pipe([(end,.033,z),(13.494,-.45,z),(16.265,-3.117,z-.663),(18.71,-5.873,z-1.583)],.079,"frame")
        box("ink",(40.461,.0,z),(4.633,.072,.136),0)
        pipe([(38.288,.0,z),(36.81,-.117,z),(34.313,-.653,z-.156),(32.309,-2.633,z+d*1.771)],.077,"rust")
    for x in [-38.452,-19.428,7.846,40.61]:
        for z in [-6.68,7.3]:
            if x==40.61 and z>0:
                with assembly((x,0,z),roll=.972,tilt=.213):ironwork(0,0)
            else:ironwork(x,z)
        if x!=40.61:
            cable((x,6.193,-6.681),(x,6.193,7.29),.725,.024)
            tube("brass",(x,5.21,.31),(x,5.59,.31),.063)
    for a,b in [(-38.452,-19.428),(-19.428,7.846)]:
        cable((a,5.311,.31),(b,5.311,.31),.296,.028)
        cable((a,6.265,-6.678),(b,6.265,-6.678),1.027,.024)
    cable((7.846,5.311,.31),(17.831,1.014,.4),1.061,.022)
    cable((40.61,6.19,-6.684),(30.91,-8.68,-.771),2.141,.033,"iron")
    for x in [-39.91,-33.531,-20.11,-12.998]:
        for z in [-1.647,1.901]:
            tube("frame",(x,-.114,z),(x,.037,z),.349,n=28)
            tube("ink",(x,.037,z),(x,.039,z),.304,n=28)
            for j in range(-3,4):
                h=.076*j
                w=(.302**2-h*h)**.5
                box("iron",(x+h,.043,z),(.035,.032,2*w),0)
    # Chunks of concrete road deck with the rails bent away from them.
    for j in range(34):
        a=tau*j/34
        if abs(sin(a))<.207:continue
        x,z=25.+13.361*cos(a),.31+9.836*sin(a)
        h=rng.uniform(-.39,.011)
        with assembly((x,h,z),yaw=-a,roll=rng.uniform(.153,.652)):
            shape=[(-2.49,-.783),(-1.431,-1.075),(.497,-.881),(1.723,rng.uniform(-.411,.089)),(1.021,1.457),(-1.537,1.636)]
            concrete("spall",shape,.0,.521)
            concrete("asphalt",shape,.117,.126)
            for k in range(3):
                p=-.42+.38*k
                tube("rebar",(-1.119,-.27,p),(-3.626,-.39-.431*rng.random(),p),.029,n=6)
        if not j%3:fall(rng,x+1.18*cos(a),.013,z+.855*sin(a),1.925,1.742,.594,16)
    # The sewer is still draining the upper city into the excavation.
    with assembly((27.83,-2.188,-5.371)):
        for i in range(24):
            a=tau*i/24
            box("chipped",(.864*cos(a),.864*sin(a),-2.633),(.21,.232,5.383),.012,roll=a)
        tube("ink",(0,0,-2.263),(0,0,-2.259),.791,n=24)
        ring(.0,.0,.079,.802,.097,"iron")
        bolts(0,0,.166,.814,14,.041,.037)
        for k in [-2,0,2]:
            tube("rebar",(k*.257,.536,.147),(k*.252,-.065,.219),.023,n=10)
        pipe([(1.421,-.718,-4.186),(1.421,-.718,-.273),(1.421,-.933,.293),(1.467,-2.292,.459)],.17,"rust")
