"""Old condenser outfall. The centre slide can still travel in its guides."""
from math import pi, tau, sin, cos
from random import Random
from architecture import pipe, gooseneck, cable, ladder
from fittings import pressure_gauge, wheel_valve, bolts
from intake import rail
from mesh_parts import assembly, beam, box, tube, panel

LEVEL=6.738


def slide():
    box("marine",(0,1.463,0),(4.114,2.926,.207),.032)
    for i in range(13):
        x=(i-6)*.313
        box("jade",(x,1.438,.124),(.123,2.805,.136))
        for j in range(3):
            box("rust",(x,.62+j*.847,.198),(.073,.073,.026),.008)
    for x in [-1.914,1.914]:
        box("frame",(x,1.442,.16),(.224,2.953,.201))
        for i in range(9):
            tube("zinc",(x,.181+i*.311,.244),(x,.181+i*.311,.298),.037,n=6)
        for z in [-.376,.232]:
            box("iron",(x,2.821,z),(.218,.736,.087))
    for y in [.171,1.742,2.79]:
        box("ink",(0,y,.192),(4.188,.136,.312))
        box("teal",(0,y,.338),(4.238,.247,.067))
        for k in range(8):
            tube("iron",(k*.54-1.899,y,.327),(k*.54-1.899,y,.409),.041,n=6)
    beam("frame",(-1.746,.241),(-.029,1.746),.211,.151,.24)
    beam("frame",(1.746,.241),(.029,1.746),.211,.151,.24)
    for s in [-1,1]:
        tube("zinc",(s*1.486,2.868,0),(s*1.486,5.692,0),.093,n=10)
        box("frame",(s*1.486,2.84,.0),(.461,.573,.528))
        tube("iron",(s*1.486,2.85,.261),(s*1.486,2.85,.34),.126,n=8)


def winch():
    # The horizontal lifting shaft spans two hydraulic screw jacks.
    y=8.774
    box("slate",(0,8.261,0),(4.987,.172,1.942))
    for s in [-1,1]:
        x=1.489*s
        for z in [-.43,.43]:
            box("frame",(x,8.918,z),(.212,1.093,.179))
        tube("marine",(x,y-.476,.0),(x,y+1.109,.0),.36,.307,n=18)
        for j in range(5):
            tube("iron",(x,y+.346+.107*j,0),(x,y+.382+.107*j,0),.376,n=14)
        box("iron",(x,9.147,.0),(.882,.119,1.041))
        for j in range(4):
            tube("ink",(x-.324,y+.152+.164*j,.368),(x+.324,y+.152+.164*j,.368),.057,n=10)
    tube("iron",(-1.992,y,0),(1.992,y,0),.134)
    tube("marine",(-.818,y,0),(.536,y,0),.464,n=22)
    for j in range(14):
        a=tau*j/14
        with assembly((.0,y,0),tilt=a):
            box("jade",(-.117,.456,.0),(1.268,.123,.114))
    tube("frame",(-.691,y,0),(-.612,y,0),.531,n=20)
    pressure_gauge(-.376,9.036,.483,.208,.681)
    wheel_valve(.28,8.799,.504,.262)
    for x in [-1.906,1.906]:
        for z in [-.674,.716]:
            box("frame",(x,9.71,z),(.093,2.89,.103))
    box("rust",(0,11.07,.0),(5.141,.158,2.681),tilt=.089)
    for j in range(18):
        box("frame",(-2.42+j*.284,11.181,.014),(.063,.101,2.678),tilt=.089)


def spillway():
    rng=Random(4217)
    # An earth-backed headwall. Sections still have the shuttering tie holes
    # and old high-water marks below the shelf carrying the slide gates.
    box("cement",(0,1.286,-5.921),(17.409,3.186,11.532))
    box("chipped",(0,4.028,-8.823),(17.391,5.016,6.53))
    box("asphalt",(0,6.589,-8.579),(17.937,.298,9.276))
    for j in range(3):
        x=(j-1)*5.538
        box("chipped",(x,1.039,-.661),(4.725,3.402,1.421))
        box("frame",(x,2.709,-.998),(4.824,.244,2.419))
        box("ink",(x,4.484,-5.529),(4.921,3.152,.539))
        box("slab",(x,2.867,-2.32),(4.884,.117,4.635))
        for s in [-1,1]:
            box("iron",(x+s*2.158,4.74,-1.768),(.204,4.549,.583))
            box("rust",(x+s*2.073,4.71,-1.565),(.216,4.409,.136))
            box("cement",(x+s*2.336,4.324,-3.521),(.242,3.791,4.336))
            box("frame",(x+s*2.162,6.462,-1.479),(.484,4.008,.234))
        for k in range(17):
            box("ink",(x-2.132+k*.263,1.281,.107),(.094,2.695,.137))
        if j==1:
            with assembly((x,0,-1.713)):winch()
        else:
            with assembly((x,2.854,-1.705),roll=.007 if j==2 else -.019):slide()
            for k in range(14):
                with assembly((x-1.952+.31*k,4.202,-.872),tilt=-.226):
                    box("rust",(.0,.0,.0),(.129,rng.uniform(2.152,3.633),.131))
            rail(x-2.137,x+2.137,LEVEL,-2.121)
    for i in range(4):
        x=(i-1.5)*5.538
        with assembly((x,0,0),yaw=pi*.5):
            panel("cement",[(.925,-2.477),(.925,6.721),(-.662,6.723),(-.673,4.533),
                            (-1.857,2.361),(-3.321,1.845),(-3.382,-2.401)],.0,1.272)
            box("slab",(.127,6.732,.0),(1.825,.196,1.372))
            box("slate",(-2.491,2.108,0),(1.731,.173,1.345),roll=.338)
            for y in [.113,.62,1.171]:
                box("spall",(-3.421,y,.0),(.097,.099,1.21))
        for s in [-1,1]:
            box("iron",(x+s*.454,7.762,-1.642),(.202,2.219,.221))
        box("frame",(x,7.719,-1.642),(1.062,.168,.236))
        box("rust",(x,8.733,-1.642),(1.244,.193,.294))
        for sign in [-1,1]:
            for k in range(10):
                y=.299+k*.432
                box("ink",(x+.644*sign,y,-.116),(.027,.059,.063),.0)
        # Black and ivory flood gauge, no hovering label.
        box("chalk",(x,3.595,.724),(.323,4.139,.109))
        for j in range(42):
            box("stripe" if j>29 else "ink",(x-.031,1.587+j*.098,.791),(.221 if j%5==0 else .121,.034,.044),0)
    rail(-8.39,8.41,LEVEL,-4.067)
    box("frame",(0,6.446,-3.207),(17.362,.481,1.538))
    box("iron",(0,6.609,-3.243),(17.385,.254,1.441))
    # Valve manifold, collector pipes and an overgrown retaining wall.
    for s in [-1,1]:
        with assembly((8.693*s,0,-1.819),yaw=s*.254):
            for i in range(5):
                x=s*(i+.5)*3.433
                y=6.386-.317*i-.225*rng.random()
                box("cement",(x,.5*y-1.,-1.947),(3.427,y+2.,1.732))
                box("slab",(x,y,-1.889),(3.421,.224,1.949))
                box("chipped",(x+s*1.497,.5*y-.146,-.843),(.405,y+.218,.615))
                for dx in [-1.,1.]:
                    for j in range(3):
                        y1=.813+j*1.343
                        tube("ink",(x+dx*.853,y1,-1.101),(x+dx*.853,y1,-1.041),.074,n=9)
                if i!=3 or s>0:
                    rail(x-1.629,x+1.627,y+.116,-1.216)
                else:
                    with assembly((x,y+.122,-1.26),roll=-.152):
                        tube("rust",(-1.673,.979,.0),(.516,.581,.0),.033)
                        tube("rust",(1.64,1.02,.0),(.737,.628,.529),.037)
            for i in range(29):
                x=rng.uniform(.5,17.18)
                with assembly((s*x,-.291+x*.094,-.116+rng.uniform(-.718,1.247)),yaw=rng.random()*tau,roll=rng.random()*.416):
                    box("spall",(.0,.0,.0),(rng.uniform(.64,2.32),rng.uniform(.539,1.538),rng.uniform(.46,1.47)),.096)
    for j in range(2):
        x=6.144+j*1.396
        pipe([(x,6.439,-5.44),(x,7.077,-5.44),(x,7.321,-5.818),(x,7.321,-14.59),
              (x,7.172,-15.181),(x,6.81,-15.521),(x,4.947,-15.521)],.369,"teal")
        for i in range(5):
            z=-6.831-i*1.663
            tube("rust",(x,7.323,z),(x,7.323,z+.185),.475,n=18)
            box("frame",(x,6.823,z),(.655,.253,.386))
        wheel_valve(x,7.249,-4.981,.224)
    for j in [0,1,2]:
        x=(j-1)*8.219
        tube("frame",(x,6.79,-4.098),(x,10.93,-4.098),.089,n=10)
        gooseneck(x,10.449,-4.117)
        if j:
            cable((x-8.219,10.823,-4.094),(x,10.823,-4.094),.586,.022)
    with assembly((-3.852,6.738,-5.75),yaw=pi):
        box("teal",(0,1.068,0),(1.397,2.092,.756))
        box("slate",(0,.113,.0),(1.682,.225,.937))
        for s in [-1,1]:
            pressure_gauge(.326*s,1.672,.514,.207,s*.911)
            wheel_valve(.339*s,1.037,.493,.171)
            for k in range(5):
                box("ink",(s*.334,.354+.061*k,.38),(.372,.029,.028))
        for u in [-.33,.0,.33]:
            pipe([(u,1.635,-.313),(u,1.635,-.814),(u,1.246,-1.053),(u,.331,-1.053)],.089,"frame")
