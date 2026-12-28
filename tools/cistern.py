"""Bobu's aqueduct. Geometry is dry until the wind pump has its new impeller."""
from math import cos, pi, sin, tau
from random import Random

from architecture import arch, facade, pipe, steps, transom, veranda
from caravan import pitcher, turned
from fittings import books
from letterpress import frame, mat
from mesh_parts import assembly, beam, box, fabric, tube

rng=Random(65017)
LEVEL=3.97


def lantern(x,y,z,h=1.):
    with assembly((x,y,z)):
        tube("iron",(0,0,0),(0,-h*.566,0),.014,n=6)
        with assembly((0,-h*.566,0)):
            turned("brass",[(0,.044),(-.122,.196),(-.151,.215),(-.179,.201)],8)
            turned("light",[(-.176,.18),(-.442,.138),(-.503,.08)],8)
            for k in range(8):
                a=k*pi*.25
                tube("brass",(.188*cos(a),-.17,.188*sin(a)),(.119*cos(a),-.495,.119*sin(a)),.016,n=6)
            turned("brass",[(-.471,.131),(-.525,.103),(-.604,.016)],8)


def lattice(w,h):
    for k in [-1,1]:
        box("timber",(k*w*.498,0,0),(.099,h,.129))
        box("timber",(0,k*h*.498,0),(w,.107,.129))
    for s in [-1,1]:
        n=int((w+h)/.324)
        for i in range(1,n):
            f=(i/n-.5)*(w+h)
            x=max(-w*.5,f-h*.5)
            y=min(w*.5,f+h*.5)
            beam("timber",(x,(x-f)*s),(y,(y-f)*s),.041,.041,.022*s)
    for i in range(3):
        box("jade",(0,-h*.372+i*.061,.062),(w,.034,.044),.004)


def palm_guard(x,z,r=.829):
    with assembly((x,0,z)):
        tube("spall",(0,-.177,0),(0,.052,0),r,r,n=16)
        for i in range(12):
            t=i*tau/12
            box("slate" if i%3 else "oxide",(r*cos(t),.093,r*sin(t)),(.27,.215,.52*r),.019,yaw=-t)


def pool():
    # Shallow octagonal catchment, the flow divides between the four spouts.
    with assembly((-.641,.051,1.971)):
        for j in range(8):
            with assembly((0,0,0),yaw=j*pi/4):
                box("sand",(0,.187,1.258),(1.075,.316,.251),.018)
                box("mosaic",(0,.207,1.132),(.933,.293,.047),.011)
                box("teal",(0,.145,1.384),(1.116,.192,.052),.009)
                box("brass",(0,.276,1.398),(1.114,.044,.034),.004)
                box("slate",(0,.376,1.267),(1.113,.133,.356),.023)
                box("oxide",(0,.188,1.417),(.139,.14,.046),.007,roll=pi*.25)
        with assembly((0,0,0),yaw=pi/8):
            tube("mosaic",(0,-.046,0),(0,.101,0),1.334,n=8)
        turned("chalk",[(.095,.423),(.239,.381),(.261,.259),(.414,.183),(.709,.163),(.754,.247),(.846,.274)],16)
        turned("brass",[(.829,.289),(.902,.421),(1.111,.524),(1.149,.537),(1.158,.46),(1.082,.388)],20)
        turned("teal",[(1.084,.154),(1.252,.106),(1.382,.158),(1.421,.049)],16)
        for s in range(4):
            with assembly((0,0,0),yaw=s*pi/2):
                pipe([(0,1.024,.407),(0,1.052,.682),(0,.926,.711)],.046,"brass")
        tube("brass",(0,1.376,0),(0,1.538,0),.026,n=9)
    # Painted plaster wash-line, indigo divans and a perforated vent.
    with assembly((-5.786,.056,2.09),yaw=pi/2):
        for i in [-1,1]:
            with assembly((1.048*i,0,0)):
                box("timber",(0,.193,0),(2.042,.349,.787),.027)
                box("quilt",(0,.461,.019),(2.032,.191,.793),.061)
                box("curtain",(0,.713,-.289),(2.016,.457,.196),.073,tilt=-.125)
                for s in [-1,1]:
                    box("canvas" if s==i else "wine",(s*.586,.714,-.03),(.481,.369,.211),.09,roll=.25*s,tilt=-.339)
    for i in range(3):
        with assembly((2.847+.434*(i%2),.063,3.311+.486*(i//2))):
            pitcher(["teal","clay","canvas"][i],.853-.212*i)


def sitting():
    with assembly((-3.801,.052,-2.256)):mat(3,4.158,2.428)
    with assembly((-1.274,.057,-2.315),yaw=pi*.5):mat(2,2.465,1.165)
    for i in range(3):
        x=-5.086+i*1.859
        box("plank",(x,.251,-3.764),(1.828,.391,.831),.043)
        box("curtain",(x,.508,-3.741),(1.813,.194,.799),.073)
        for j in [-1,1]:
            box("quilt" if i%2 else "wine",(x+.436*j,.821,-3.927),(.897,.61,.324),.105,tilt=-.24)
            box("canvas",(x+.831*j,.713,-3.533),(.188,.341,.419),.085,roll=.157*j)
    for x in [-3.412,.631]:
        with assembly((x,.064,-2.161)):
            turned("timber",[(0,.282),(.051,.351),(.308,.216),(.389,.424),(.416,.449)],12)
            for u in [-.271,.267]:
                tube("brass",(u,.422,.108),(u,.557,.108),.057,.069,n=14)
            with assembly((0,.422,-.019)):pitcher("brass",.336)
    for j in range(2):
        x=2.882+j*1.599
        box("timber",(x,.677,-3.748),(1.591,1.224,.803))
        for k in range(5):
            box("teal",(x,.289+k*.214,-3.334),(1.467,.194,.056))
            tube("brass",(x,.281+k*.214,-3.321),(x,.281+k*.214,-3.232),.043,n=10)
    books(3.436,1.292,-3.591,["wine","quilt","jade","timber"])
    with assembly((2.671,1.28,-3.614)):pitcher("clay",.681)
    for x,j in [(-2.835,6),(-1.436,11),(2.608,9)]:
        with assembly((x,2.013,-4.103)):frame(j,.778)
    lantern(-3.442,3.698,-2.388,1.618)
    lantern(2.881,3.698,-2.373,1.564)


def terrace():
    # Reused copper dome and the shaded flat roof share one flight of stairs.
    with assembly((-3.557,LEVEL,-2.142)):
        turned("sand",[(0,1.927),(.487,1.934),(.548,1.956),(.632,1.869)],20)
        curve=[(.595+1.986*sin(t*pi/20),1.842*cos(t*pi/20)+.03) for t in range(11)]
        turned("jade",curve,36)
        for i in range(15):
            t=i*tau/15
            pipe([(r*cos(t),y,r*sin(t)) for y,r in curve],.025,"brass")
        tube("brass",(0,2.555,0),(0,3.193,0),.087,.017,n=12)
        turned("brass",[(2.688,.057),(2.808,.164),(2.926,.061)],10)
    with assembly((1.086,LEVEL,-2.156)):
        mat(4,3.604,2.936)
        for i in range(3):
            box("wine" if i!=1 else "curtain",(-.957+i*.921,.138,-1.062),(.95,.219,.571),.093,roll=.041*i)
        for side in [-1,1]:
            for s in [-1,1]:
                box("timber",(side*1.973,1.433,s*1.762),(.139,2.917,.144))
            box("timber",(0,2.476,side*1.761),(4.414,.163,.191))
        for j in range(8):
            box("timber",(-1.936+j*.563,2.556,0),(.103,.148,4.175))
        def shade(u,v):
            return ((u-.5)*4.411,2.967-.262*abs(sin(2*pi*u))+.016*sin(12.64*v)-.109*sin(pi*v),(v-.5)*3.79)
        for j in range(2):
            fabric("curtain" if j else "cloth",35,10,lambda u,v:shade((j+u*.971)*.5,v))
        lantern(-.057,2.71,1.548,1.38)
        with assembly((1.381,0,-.547)):pitcher("sand",.877)
    for x in [-6.338,6.328]:
        box("sand",(x,LEVEL+.528,-2.189),(.287,1.128,4.551))
        box("teal",(x,LEVEL+1.099,-2.189),(.346,.092,4.574))
    box("sand",(0,LEVEL+.462,-4.297),(12.735,.963,.283))
    box("sand",(-1.281,LEVEL+.446,-.213),(10.437,.931,.286))
    for j in range(7):
        box("teal",(-5.735+j*1.517,LEVEL+.449,-.051),(.492,.44,.037),.007,roll=pi/4)


def spring_house():
    box("mosaic",(0,-.064,0),(12.928,.231,8.729))
    box("slab",(0,3.811,-2.233),(13.066,.318,4.556))
    with assembly((0,0,-4.481),yaw=pi):
        facade(12.915,3.699,"clay",[(-.419,1.331,1.217,2.909),(5.217,1.493,1.19,2.911)])
        for x in [-.419,5.217]:
            transom(x,2.056,.018,1.407,1.736,2,"timber","pane")
            with assembly((x,2.064,.097)):lattice(1.514,1.746)
    for side in [-1,1]:
        with assembly((side*6.491,0,-.259),yaw=side*pi/2):
            facade(8.537,3.651,"clay",[(-1.896,1.61,1.063,2.989),(1.846,1.633,1.08,2.983)])
            for x in [-1.896,1.846]:
                with assembly((x,2.051,.0)):lattice(1.713,2.063)
            box("teal",(0,3.613,0),(8.893,.171,.394))
    # Low arches lead to the cooled rear room, with the drinking pool open to the sky.
    for i in range(4):
        x=-6.258+4.192*i
        box("chalk",(x,1.849,-.171),(.661,3.67,.574))
        for y in [.248,2.316]:
            box("teal",(x,y,-.171),(.819,.162,.694))
        if i<3:
            arch(x+.313,x+3.879,2.249,1.068,3.681,-.17,.421,"sand","chalk")
    with assembly((5.097,.052,5.924),yaw=pi*.5):
        steps(6.027,LEVEL-.052,2.227,22,"slate")
    box("clay",(5.086,-.08,5.),(2.277,.271,2.109))
    box("sand",(2.53,.127,4.196),(2.805,.521,.478))
    box("sand",(-4.891,.185,4.196),(3.171,.615,.527))
    for x in [-6.179,-3.555,1.285,3.615]:
        turned_column(x)
    arch(-3.416,1.087,2.667,1.349,4.449,4.196,.655,"clay","sand")
    for x in [-4.886,2.434]:
        arch(x-1.117,x+1.117,2.127,.881,3.469,4.196,.517,"sand","chalk")
        box("teal",(x,3.461,4.213),(2.872,.188,.691),.029)
    box("teal",(-1.151,4.487,4.182),(5.686,.121,.789))
    for j in range(9):
        x=-3.274+j*.532
        box("chalk",(x,4.738,4.166),(.347,.418,.406),.038)
        box("jade",(x,4.992,4.166),(.162,.162,.162),.022,roll=pi*.25)
    for x in [-3.511,1.259]:
        lantern(x,2.632,4.694,.663)
        box("iron",(x,2.687,4.462),(.104,.083,.784))
    pool()
    sitting()
    terrace()
    # Insulated riser in the spring courtyard. The buried line keeps the
    # bulky transfer hose out of the tank lane.
    pipe([(-5.134,-.222,4.934),(-5.134,1.225,4.934),(-4.95,1.412,4.934),
          (-4.611,1.412,4.934),(-4.611,.323,4.934),(-4.611,.323,3.974)],.079,"jade")
    box("iron",(-4.862,.226,4.949),(.929,.31,.522))
    tube("brass",(-4.605,1.189,4.856),(-4.605,1.194,5.146),.165,n=18)
    tube("paper",(-4.605,1.191,5.144),(-4.605,1.194,5.16),.14,n=18)


def turned_column(x):
    with assembly((x,0,4.172)):
        turned("chalk",[(0,.415),(.329,.397),(.446,.266),(1.998,.214),(2.111,.244),
                        (2.196,.346),(2.217,.299),(2.769,.296)],12)
        for y in [.348,2.064,2.311]:
            tube("teal",(0,y,0),(0,y+.109,0),.318,n=12)
        box("clay",(0,3.053,0),(.593,1.438,.583))
        box("chalk",(0,3.779,0),(.681,.194,.678))


def conduit(length,open_start=False):
    box("mosaic",(0,.072,.5*length),(.642,.248,length))
    for side in [-1,1]:
        box("sand",(side*.379,.137,.5*length),(.166,.546,length))
        count=round(length/.841)
        for i in range(count):
            box("chalk" if i%4 else "teal",(side*.374,.421,(i+.5)*length/count),(.243,.101,length/count-.012),.014)
    if not open_start:
        box("sand",(0,.162,0),(.898,.587,.18))


def orchard():
    # The pipe surfaces after passing below the road. The channel is open
    # except where a pair of stone slabs let people reach the beds.
    pipe([(-17.67,.043,-4.231),(-17.67,.843,-4.231),(-18.793,.843,-4.231),
          (-18.941,.706,-4.231),(-18.941,.633,-4.231)],.083,"jade")
    with assembly((-18.539,0,-4.231),yaw=-pi/2):conduit(11.961)
    with assembly((-30.498,0,-4.231)):conduit(8.846,True)
    box("sand",(-30.499,.137,4.603),(.813,.534,.194))
    for i in range(4):
        x=-21.987-.362*i
        box("paving",(x,.512,-4.228),(.347,.168,1.583),.014)
        for s in [-1,1]:
            box("sand",(x,.211,-4.238+s*.704),(.336,.43,.397))
            box("slate",(x,.116,-4.244+s*1.093),(.336,.226,.413))
    # Straining grates and an old bypass gate.
    for z in [-3.44,3.911]:
        for i in range(11):
            box("zinc",(-30.51,.441,z+.066*i),(.788,.061,.034))
    for s in [-1,1]:
        box("iron",(-30.532+s*.314,.467,1.891),(.058,.744,.097))
    box("zinc",(-30.528,.805,1.89),(.783,.107,.201))
    tube("frame",(-30.523,.47,1.89),(-30.523,1.22,1.89),.053)
    tube("oxide",(-30.523,1.086,1.89),(-30.523,1.16,1.89),.335,n=17)
    for x,z,r in [(-28.147,-6.536,1.162),(-28.721,3.216,.81),(-22.612,-1.794,.854),
                  (11.769,-9.237,.931),(10.093,6.241,1.048),(6.777,27.874,1.384),
                  (25.762,11.861,.915),(-11.111,18.974,.789)]:
        palm_guard(x,z,r)
    for i in range(4):
        with assembly((-22.331-i*.711,.052,-5.693-.187*sin(4.837*i))):
            pitcher(["clay","jade","oxide","teal"][i],.913-.128*i)
    with assembly((1.97,0,3.4)):
        for x in [-28.761,-24.673]:
            for z in [-7.211,-9.341]:
                box("timber",(x,1.523,z),(.138,3.185,.139))
                box("brass",(x,3.102,z),(.161,.078,.169))
        for z in [-7.211,-9.341]:
            box("timber",(-26.687,2.984,z),(4.428,.096,.161))
        for k in range(12):
            box("plank",(-28.776+.373*k,3.061,-8.322),(.095,.128,2.599))
        for j in [0,1]:
            def cover(u,v):
                return (-28.813+4.133*u,3.164+.061*sin(6.28*u)+.012*cos(8.61*v),-9.442+1.161*j+1.149*v)
            fabric("cloth" if j else "curtain",26,7,cover)
