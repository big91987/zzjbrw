"""Street furniture, trackside shelter and salvaged utilities for Grey Harbour."""

from math import cos, sin, pi, tau, atan2
from random import Random

from architecture import cable, pipe, sandbags
from fittings import bolts, ring
from letterpress import notice, page, sheet
from mesh_parts import assembly, beam, box, loft, panel, tube
from ruins import concrete, pane, fall


def sidewalk(rng,length,depth,ramps=(),gap=.0):
    # Build separately settled kerbs and flagstones. Each storm inlet replaces
    # one kerb. The missing stones reveal the terrain shader's original tar.
    for j in range(length):
        x=j-(length-1)*.5
        cut=any(abs(x-u)<1.344 for u in ramps)
        if rng.random()<gap and not cut:
            for k in range(4):
                box("spall",(x+rng.uniform(-.39,.48),.027,rng.random()*.378),(.333,.133,.231),
                    .009,yaw=rng.random()*pi,roll=rng.uniform(-.293,.297))
            continue
        top=.056 if cut else .131+rng.uniform(-.009,.009)
        box("chipped" if j%3 else "slate",(x,top-.128,0.),(.987,.256,.268),.017)
        for n in range(2):
            span=depth*.5
            box("paving" if n==0 else "slab",(x,.5*top-.091,-.123-(.5+n)*span),
                (.993,top+.182,span-.008),.006,tilt=-.021 if cut else 0.)
        if j%6!=3 or cut:continue
        box("ink",(x,-.021,.394),(.836,.092,.454))
        for k in range(12):
            box("iron",(x-.377+k*.069,.031,.397),(.033,.046,.457),.005)
        for z in [.187,.612]:box("frame",(x,.031,z),(.863,.082,.052),.006)


def signal(lean,turn):
    box("slate",(0,.176,0),(.531,.426,.541),.026)
    with assembly((0,.264,0),roll=lean):
        tube("ink",(0,.0,0),(0,4.973,0),.124,.074,n=16)
        for y,r,h in [(.064,.227,.51),(.573,.191,.128),(.669,.141,.431),(3.361,.136,.241),(4.737,.107,.293)]:
            tube("teal",(0,y,0),(0,y+h,0),r,r*.813,n=16,bevel=.012)
        for k in range(4):
            tube("hazard",(0,1.13+k*.373,0),(0,1.299+k*.373,0),.123-.007*k,n=15)
        for a in [0,1.571]:
            with assembly((0.,3.887,.0),yaw=a+turn):
                box("frame",(0,0,.226),(.334,.127,.418))
                box("ink",(0,0,.426),(.493,1.534,.291),.065)
                for i,tone in enumerate(["stripe","ochre","jade"]):
                    y=.486-.486*i
                    tube("iron",(0,y,.521),(0,y,.668),.214,n=22,bevel=.014)
                    tube(tone,(0,y,.672),(0,y,.691),.173,n=26)
                    for k in range(9):
                        b=(k+.5)*pi/9
                        box("teal",(.211*cos(b),y+.211*sin(b),.776),(.031,.079,.36),0,roll=b)
        box("marine",(0,1.49,-.189),(.364,.521,.226))
        tube("brass",(0,1.468,-.316),(0,1.468,-.34),.128,n=13)


def street_lamp(bent=0.,live=False):
    tube("iron",(0,-.167,0),(0,.718,0),.191,.148,n=16)
    for i in range(6):
        t=i*tau/6
        tube("zinc",(.211*sin(t),0,.211*cos(t)),(.211*sin(t),.224,.211*cos(t)),.036,n=6)
    tube("frame",(0,.071,0),(0,.204,0),.263,n=14)
    with assembly((0,.561,0),roll=bent):
        tube("teal",(0,0,0),(0,5.131,0),.133,.071,n=17)
        for y in [.123,.267,3.788,5.018]:
            tube("ink",(0,y,0),(0,y+.089,0),.148-.008*y,n=16)
        pipe([(0,4.756,.028),(0,5.113,.119),(0,5.366,.441),(0,5.538,.842),(0,5.539,1.532),
              (0,5.383,1.864),(0,5.132,1.971)],.056,"zinc")
        pipe([(0,3.754,.0),(0,4.767,.636),(0,5.374,1.704)],.026,"frame")
        for j in range(4):
            with assembly((0,4.321+.195*j,.557+.219*j),yaw=.5*pi):ring(0,0,0,.294-j*.043,.024,"iron")
        for h,r,t,m in [(4.901,.437,.326,"marine"),(5.041,.317,.126,"ink"),(4.771,.256,.441,"light" if live else "filament")]:
            tube(m,(0,h,1.979),(0,h+.14,1.979),r,t,n=21,bevel=.01)


def shelter(rng):
    # Cast ribs, broken green glass, local timetable and a bench with one
    # missing board. The roof drains to a chain at its low point.
    box("slate",(0,.034,-.187),(8.507,.251,2.491),.043)
    for j in range(4):
        x=-3.756+j*2.504
        for z in [-1.162,.871]:
            tube("teal",(x,.153,z),(x,2.736,z),.092,.063,n=14)
            for y,r in [(.159,.167),(.439,.129),(2.318,.097),(2.607,.176)]:
                tube("jade",(x,y,z),(x,y+.234,z),r,r*.794,n=13)
        with assembly((x,0,0),yaw=pi*.5):
            for i in range(9):
                a,b=pi*i/9,pi*(i+1)/9
                c,e=1.377*cos(a)+.088,1.377*cos(b)+.088
                d,f=2.677+.817*sin(a),2.677+.817*sin(b)
                beam("jade",(c,d),(e,f),.109,.163,.0)
                if not j or (i in [2,3,4] and j==2):continue
                beam("pane" if j==1 else "marine",(c,d),(e,f),.054,2.519,-1.249)
            beam("ink",(-1.347,2.668),(1.504,2.668),.081,.153,.0)
        if j==0:continue
        q=x-1.255
        with assembly((q,1.648,-1.172)):pane(rng,2.36,1.949,"jade",.468)
        box("teal",(q,.413,-1.159),(2.326,.535,.148))
        box("zinc",(q,2.687,1.297),(2.536,.126,.227))
        box("frame",(q,2.684,-1.391),(2.542,.173,.281))
    for x in [-3.863,3.871]:
        with assembly((x,1.721,-.11),yaw=pi*.5):
            pane(rng,1.842,1.82,"teal",.771)
    for j in range(4):
        if j!=2:box("timber",(-.716,.586,-.388+j*.143),(5.644,.084,.117),.013)
        box("boards",(-.716,.772+j*.146,-.479-j*.017),(5.644,.118,.064),.008,tilt=-.14)
    for x in [-3.337,-1.278,.871,1.873]:
        box("jade",(x,.322,-.194),(.109,.491,.53))
        pipe([(x,.483,.089),(x,.721,.134),(x,.818,.047),(x,.859,-.502),(x,.653,-.581)],.039,"iron")
        tube("iron",(x,.488,-.396),(x,1.265,-.566),.037,n=8)
    box("timber",(2.987,1.78,-1.03),(1.307,1.617,.155))
    notice(14,3.066,1.831,-.938,.934,-.041)
    notice(8,2.698,1.787,-.908,.479,.111)
    tube("frame",(3.827,.273,-1.321),(3.827,2.566,-1.321),.013,n=6)
    for j in range(31):
        box("zinc",(3.827,.264+j*.079,-1.321),(.071,.107,.028),0,yaw=(j%2)*1.571)
    with assembly((-2.436,.64,-.223),tilt=-pi*.5,roll=.319):page(4,.297,.438)
    fall(rng,3.661,.069,-.894,1.29,1.041,.231,16)


def hydrant():
    for a,b,r,m in [(0,.122,.247,"ink"),(.114,.748,.153,"oxide"),(.22,.354,.191,"frame"),
                    (.621,.702,.191,"stripe"),(.738,.868,.168,"stripe")]:
        tube(m,(0,a,0),(0,b,0),r,n=18,bevel=.014)
    tube("rust",(0,.863,0),(0,.986,0),.169,.083,n=19)
    tube("zinc",(0,.966,0),(0,1.069,0),.067,n=6)
    for s in [-1,1]:
        tube("oxide",(s*.068,.491,0),(s*.319,.491,0),.122,n=15)
        tube("brass",(s*.316,.491,0),(s*.391,.491,0),.143,n=14)
        tube("frame",(s*.379,.491,0),(s*.422,.491,0),.081,n=6)
        cable((s*.162,.616,0),(s*.349,.486,-.034),.231,.011,"ink")


def street():
    rng=Random(3905)
    for s in [-1,1]:
        with assembly((5.368*s,0,-24.732),yaw=-s*pi*.5):
            sidewalk(rng,38,2.916,(-s*2.,s*15.45),.071)
    for z,yaw in [(-4.279,0.),(4.871,pi)]:
        with assembly((-22.669,0,z),yaw=yaw):
            sidewalk(rng,34,1.672,(-.969,7.061),.041)
    with assembly((-5.879,.036,-6.154),yaw=pi):
        signal(.091,0.)
    with assembly((5.809,.043,-6.599),yaw=-pi*.5):
        signal(.511,-.312)
    with assembly((-28.878,0,-5.665)):shelter(rng)
    for x,z,yaw,tilt,alive in [
        (-6.416,-37.28,pi*.5,-.074,False),(6.713,-32.612,-pi*.5,.053,True),
        (-6.068,-19.511,pi*.5,-.131,True),(6.47,-13.44,-pi*.5,-.349,False),
        (-33.413,5.876,pi,.213,False),(-12.274,5.226,pi,-.021,True),
        (-10.682,11.641,pi*.5,.112,False),(11.416,10.631,-pi*.5,-.071,True)]:
        with assembly((x,.0,z),yaw=yaw):street_lamp(tilt,alive)
    for x,z in [(6.362,-23.276),(-6.078,-15.747),(-23.44,5.234),(-13.011,-5.159),(15.213,16.947)]:
        with assembly((x,.093,z),yaw=.333 if z<0 else -.168):hydrant()
    with assembly((-10.487,.011,-39.654),yaw=.419):
        sandbags(8,4)
    with assembly((9.177,.021,2.921),yaw=-1.426):
        sandbags(7,2)
    with assembly((9.947,0.,-4.119),yaw=.416):
        fall(rng,0.,.0,.0,2.063,1.118,.647,49)
    cable((-6.438,5.672,-36.964),(-6.119,5.496,-18.961),1.386,.026,"ink")
    cable((-6.116,5.512,-18.878),(-6.417,4.717,-6.122),1.317,.027,"ink")
    cable((-6.098,5.429,-18.84),(6.692,5.661,-32.538),1.324,.021,"ink")
