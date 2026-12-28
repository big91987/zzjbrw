"""The east tower. One stair is still sound up to the third floor."""
from math import cos, sin, pi, tau
from random import Random
from architecture import sandbags, steps, aerial, air_conditioner, facade, veranda, cable, pipe, ladder
from mesh_parts import fabric, assembly, box, tube, panel, beam, turned
from ruins import concrete, broken_floor, pane, fall
from letterpress import frame, mat, page
from lodging import curtain
from fittings import books, anglepoise
from residence import camp_bed, table, trunk
from terminal import station_key
from caravan import turned as lathe

FIRST=4.18
SECOND=7.564
FLOOR=3.384

def concierge():
    """The left end of the counter became a depot for passengers stranded here."""
    rng=Random(20183)
    # Bronze skirting and a worn shoe rail, fixed to the public side of the desk.
    for h in (.122,.927,1.014):
        box("brass",(0,h,.568),(6.533,.026,.018),.004)
        for d in (-1,1):
            box("brass",(3.277*d,h,0),(.02,.026,1.081),.004)
    tube("bronze",(-3.118,.231,.733),(3.118,.231,.733),.026,n=14)
    for x in (-3.097,-1.544,0.,1.544,3.097):
        tube("brass",(x,.203,.551),(x,.232,.731),.028,n=10)
        tube("iron",(x,.231,.707),(x,.233,.763),.038,n=10)
    for d in (-1,1):
        box("frame",(3.276*d,.524,0),(.018,.773,.889),.006)
        for k in range(7):
            box("plank",(3.292*d,.524,(k-3)*.112),(.023,.712,.087),.005)
    with assembly((-2.198,1.153,.15)):
        box("plank",(0,.517,.075),(1.633,1.018,.054),.006)
        for i in range(9):
            box("timber",((i-4)*.195,.492,-.031),(.021,.979,.203),.002)
        for i in range(5):
            h=.244*i+.026
            box("timber",(0,h,-.062),(1.604,.029,.266),.003)
            box("bronze",(0,h-.003,-.201),(1.602,.022,.014),.002)
        for i in range(8):
            x=(i-3.5)*.195
            for j in range(4):
                h=.244*j+.226
                tube("brass",(x,h,.047),(x,h,-.072),.009,n=6)
                tube("brass",(x,h,-.07),(x,h+.026,-.084),.009,n=6)
                if (i,j) in [(1,1),(1,2),(2,0),(2,2),(3,2),(4,3),(7,3),(6,1)]:
                    with assembly((x,h-.029,-.027),yaw=pi+rng.uniform(-.39,.25),roll=rng.uniform(-.11,.15)):
                        station_key()
                elif rng.random()<.39:
                    for k in range(rng.randrange(2,7)):
                        box("paper",(x,.048+j*.244+k*.009,-.073),(.146,.008,.224),.002,yaw=rng.uniform(-.089,.087))
        for h,w in [(.032,1.761),(.985,1.659),(1.028,1.712)]:
            box("timber",(0,h,-.034),(w,.057,.343),.009)
            box("brass",(0,h+.004,.139),(w-.04,.016,.009),.002)
        # Brass sunrise inlay. No lettering visible from the street.
        for side in (-1,1):
            for j in range(3):
                w=.746-.092*j
                box("brass",(side*w*.5,.36-j*.063,.113),(w,.028,.018),.003)
        for i in range(13):
            a=(i-6)*.209
            tube("brass",(.214*sin(a),.326+.214*cos(a),.117),
                 (.593*sin(a),.326+.593*cos(a),.117),.012,n=6)
        tube("brass",(0,.326,.107),(0,.326,.133),.201,n=32)
        tube("teal",(0,.326,.131),(0,.326,.151),.161,n=32)
    books(1.257,1.158,-.171,["jade","wine","book"])
    with assembly((1.793,1.164,.103),yaw=-.183):
        box("wine",(0,.012,0),(.486,.031,.371),.007)
        for d in (-1,1):
            box("paper",(d*.114,.039,0),(.219,.031,.354),.004)
            with assembly((d*.114,.057,0),tilt=-pi*.5):page(13 if d==1 else 14,.219,.349,.004)
        tube("ink",(-.124,.075,-.117),(.026,.075,-.068),.009,n=9)
        tube("brass",(.026,.075,-.068),(.051,.075,-.061),.009,.002,n=9)
    # Portable lamp and the lead down the clerk's side of the desk.
    with assembly((2.795,1.152,-.082),yaw=pi):anglepoise(0.,0.,0.,"jade")
    cable((2.747,1.196,-.116),(2.646,1.185,-.67),.026,.009,"rubber")
    tube("rubber",(2.646,1.185,-.67),(2.711,.119,-.675),.009,n=7)
    with assembly((.264,.012,1.534),yaw=.039):mat(0,3.87,1.46)


def luggage():
    # The space below the lower stair holds the night porter's folding rack.
    with assembly((-5.606,.068,1.735),yaw=.082):
        for s in (-1,1):
            for d in (-1,1):
                tube("timber",(s*.869,.032,d*.354),(s*.869,.706,-d*.314),.037,n=10)
                tube("brass",(s*.869,.016,d*.362),(s*.869,.119,d*.265),.044,n=12)
            tube("brass",(s*.818,.389,0),(s*.923,.389,0),.054,n=12)
            tube("bronze",(-.944,.693,.287*s),(.944,.693,.287*s),.034,n=12)
        for j in range(10):
            box("frame",((j-4.5)*.181,.721,0),(.122,.027,.611),.005)
        for x,h,z,yaw,w,c in [(-.366,.738,.018,.092,.883,"wine"),
                              (-.396,1.071,.022,-.084,.731,"book"),
                              (.481,.734,-.012,-.077,.659,"timber")]:
            with assembly((x,h,z),yaw=yaw):
                box(c,(0,.128,0),(w,.256,.521),.048)
                box(c,(0,.293,0),(w-.006,.081,.518),.023)
                for s in [-1,1]:
                    dx=s*w*.329
                    box("frame",(dx,.168,0),(.059,.344,.533),.007)
                    box("brass",(dx,.237,.274),(.067,.098,.019),.004)
                    box("bronze",(dx,.247,.285),(.039,.043,.017),.004)
                    for b in [-1,1]:
                        box("bronze",(s*(w*.5-.027),.033,b*.233),(.06,.056,.067),.018)
                pipe([(-.106,.191,.258),(-.106,.191,.314),(.106,.191,.314),(.106,.191,.258)],.018,"ink")
                with assembly((.111,.337,.046),tilt=-pi*.5,roll=.314):page(14,.146,.189,.002)
        with assembly((.428,1.069,-.041)):
            lathe("clay",[(0,.216),(.231,.213),(.249,.201)],22)
            tube("frame",(0,.228,0),(0,.265,0),.225,n=24,bevel=.006)
            tube("cloth",(0,.232,0),(0,.255,0),.228,n=24)
            pipe([(-.118,.256,0),(-.104,.331,0),(.104,.331,0),(.118,.256,0)],.014,"frame")


def hall():
    rng=Random(728)
    # In plan the central stair runs along X in two opposed flights. The
    # hotel counter, staircase and windows all overlook the interrupted line.
    box("mosaic",(.018,-.069,0),(29.44,.262,18.51),.017)
    box("chipped",(0,-.34,0),(30.553,.553,19.618),.018)
    with assembly((-11.238,.062,1.221)):
        steps(7.36,FIRST-.062,2.261,23,"chipped")
    with assembly((-3.86,FIRST,-1.621),yaw=pi):
        steps(6.46,FLOOR,2.26,19,"chipped")
    box("slab",(-7.632,FIRST-.141,-1.621),(7.737,.282,2.939),.003)
    box("chipped",(-1.987,FIRST-.141,.136),(3.84,.282,5.897),.003)
    box("slab",(-12.913,FIRST-.141,.136),(3.358,.282,5.897),.003)
    for h,stop in [(FIRST,-11.298),(SECOND,-10.317)]:
        box("slab",(-7.018,h-.141,-5.963),(15.21,.282,6.068),.009)
        broken_floor(rng,-14.617,1.055,-.014 if h==SECOND else 2.47,9.187,h)
        if h==SECOND:
            box("slab",(-12.487,h-.141,-1.38),(4.33,.282,3.108),.006)
            box("slab",(-1.583,h-.141,-1.38),(4.62,.282,3.108),.006)
        veranda(stop+.06,-4.,h,2.56 if h==FIRST else .05,"brass")
        veranda(-10.433,-3.887,h,-3.013)
        with assembly((-8.063,h,-4.181)):
            facade(12.925,3.381,"plaster",[(-4.36,1.49,0,2.451),(.345,1.25,0,2.412),(4.77,1.412,0,2.416)],.173)
        for x in [-10.13,-5.14]:
            box("chalk",(x,h+1.597,-6.497),(.137,3.148,4.313),0)
        for x in [-12.538,-7.632,-2.685]:
            box("tile",(x,h+.594,-8.459),(1.477,1.13,.727),.056)
            box("mosaic",(x,h+1.165,-8.459),(1.689,.094,.764))
            tube("brass",(x,h+1.131,-8.636),(x,h+1.383,-8.636),.038)
            tube("zinc",(x,h+1.383,-8.636),(x,h+1.383,-8.317),.028)
            box("glass",(x,h+1.931,-8.728),(.853,.868,.096))
    box("brick",(-.022,2.013,-8.887),(29.243,4.103,.424))
    with assembly((-14.412,.029,.0),yaw=-pi/2):
        facade(17.971,4.1,"slate",[(-5.731,3.927,.738,3.617),(-.631,3.121,.783,3.679),(5.248,3.546,0,3.583)])
    for x in [-14.185,-10.991,-6.986,-3.19,.256,4.813,9.26,14.32]:
        for z in [8.327,-8.273]:
            box("chipped",(x,1.965,z),(.472,4.233,.574),.014)
            box("slate",(x,.36,z),(.621,.728,.769))
            box("oxide",(x,3.847,z),(.818,.162,.846))
    for x in [-12.546,-8.983,-5.105,2.487,7.056]:
        with assembly((x,1.998,8.371)):
            pane(rng,3.052 if x<0 else 4.04,3.704,"brass",.768,clear=True)
    for x,drop in [(-12.546,3.376),(-5.105,3.414)]:
        curtain(x,3.612,7.899,2.367,"curtain",.272,drop)
        for s in [-1,1]:
            tube("brass",(x+s*1.583,3.626,7.892),(x+s*1.583,3.75,8.343),.022,n=8)
    luggage()
    # Folded, pierced rain canopy. A pair of brass luggage trolleys sits
    # behind the rotating door which has lost two of its wings.
    for x,w,tilt in [(-10.45,8.,.021),(-2.083,8.69,-.054),(5.322,5.92,-.237)]:
        with assembly((x,3.845 if x<0 else 3.03,9.669),roll=tilt):
            box("jade",(0,.0,0),(w,.169,3.652),.02)
            for j in range(round(w*1.86)):
                box("brass",(-w*.49+j*.539,-.136,0),(.054,.117,3.481),0)
            box("milk",(0,-.075,1.817),(w,.382,.154),.008)
            box("brass",(0,.128,1.884),(w,.086,.104),0)
            for dx in [-.35*w,.35*w]:
                tube("frame",(dx,.02,1.51),(dx,1.439,-1.129),.045,n=9)
    with assembly((-1.871,.064,7.885),yaw=1.633):
        tube("brass",(0,.0,0),(0,3.393,0),.073,n=16)
        for turn in [0,pi*.5]:
            with assembly((0,0,0),yaw=turn):
                box("pane",(.763,1.608,0),(1.415,3.13,.027),0)
                box("frame",(1.487,1.608,0),(.075,3.19,.076))
                for h in [.068,.149,1.031,3.172]:
                    box("brass",(.738,h,0),(1.548,.064,.065))
    with assembly((-9.071,.058,5.337)):
        concierge()
        box("timber",(0,.516,0),(6.539,1.023,1.062))
        for i in range(11):
            box("plank",((i-5)*.578,.527,.541),(.511,.82,.029))
        box("slate",(0,1.073,0),(6.787,.159,1.292),.042)
        for i in range(13):
            with assembly((rng.uniform(-1.139,.944),1.156+.00089*i,rng.uniform(-.245,.274)),yaw=rng.uniform(-.873,.276),tilt=-pi/2):
                page(13 if i%2 else 14,.291,.358)
        with assembly((2.25,1.154,.244)):
            lathe("ink",[(0,.121),(.017,.126),(.031,.116),(.036,.092)],32)
            lathe("brass",[(.022,.121),(.027,.121),(.031,.118)],32)
            lathe("bronze",[(.044,.104),(.055,.104),(.059,.096),(.08,.089),
                           (.099,.076),(.112,.054),(.116,.024),(.116,.014)],32)
            tube("zinc",(0,.032,0),(0,.144,0),.013,n=12)
            tube("brass",(0,.138,0),(0,.157,0),.039,n=20,bevel=.006)
    for j in range(2):
        with assembly((1.979+j*1.589,.092,5.32),yaw=.734-1.136*j):
            for dx in [-.514,.514]:
                for z in [-.289,.289]:
                    tube("rubber",(dx-.041,.092,z),(dx+.041,.092,z),.115)
                tube("brass",(dx,.18,0),(dx,1.54,0),.029,n=10)
                tube("brass",(dx,1.54,0),(dx*.52,1.87,0),.034,n=10)
            tube("brass",(-.27,1.87,0),(.27,1.87,0),.039,n=10)
            box("frame",(0,.218,0),(1.362,.126,.802))
            box("wine",(0,.47,0),(.819,.397,.62),.077)
            for x in [-.281,.281]:box("timber",(x,.478,0),(.057,.402,.635))
    fall(rng,7.261,.04,2.563,5.917,5.74,3.21,84)
    fall(rng,11.572,.04,8.635,4.445,3.082,1.17,62)
    fall(rng,2.976,.04,-5.344,4.614,3.498,1.384,48)

def optics():
    # Telescopic oak legs, shoes, spreader stays and a calibrated azimuth disc.
    for i in range(3):
        a=i*tau/3+.287
        with assembly((0,0,0),yaw=a):
            tube("ink",(.488,.002,0),(.456,.081,0),.028,.034,n=12)
            tube("brass",(.466,.062,0),(.427,.157,0),.031,n=12,bevel=.003)
            tube("timber",(.435,.132,0),(.212,.682,0),.023,.029,n=9)
            for side in [-1,1]:
                tube("plank",(.319,.414,.028*side),(.031,1.178,.043*side),.021,.032,n=8)
                tube("iron",(.053,1.119,.042*side),(.031,1.179,.044*side),.036,n=10)
            for distance,y in [(.297,.474),(.193,.745)]:
                with assembly((distance,y,0),roll=.367):
                    box("brass",(0,0,0),(.058,.045,.115),.005)
                    tube("ink",(-.012,0,0),(.048,0,0),.011,n=12)
                    tube("brass",(.044,0,0),(.063,0,0),.022,n=7)
            tube("brass",(0,.682,0),(.301,.465,0),.01,.014,n=8)
    for m,a,b,r in [("ink",.391,1.194,.026),("brass",.663,.689,.053),
                    ("iron",1.148,1.203,.096),("zinc",1.201,1.543,.036),
                    ("frame",1.515,1.546,.124),("brass",1.545,1.558,.119)]:
        tube(m,(0,a,0),(0,b,0),r,n=32,bevel=.002)
    for i in range(72):
        with assembly((0,1.559,0),yaw=i*tau/72):
            box("ink" if i%6 else "stripe",(.105,0,0),(.014 if i%6 else .025,.002,.003),0)


def coast_watch():
    # The paired objectives face local -Z. The two rear prisms step the
    # optical axes inwards from 177 mm at the objectives to 66 mm at the eyes.
    tube("iron",(-.131,0,0),(.131,0,0),.036,n=24)
    for side in [-1,1]:
        with assembly((.0885*side,0,0)):
            turned("jade",[(-.329,.067),(-.324,.079),(-.261,.081),(-.172,.074),
                           (-.08,.062),(.027,.058),(.081,.055),(.081,.043),(-.326,.057)],36)
            turned("brass",[(-.393,.072),(-.393,.081),(-.379,.084),(-.256,.084),
                            (-.253,.081),(-.309,.071)],48,.0015)
            for z,r in [(-.387,.084),(-.379,.084),(-.35,.084),(-.265,.084),(-.099,.066),(.024,.061)]:
                turned("ink",[(z-.003,r-.006),(z+.004,r-.006),(z+.004,r+.002),(z-.003,r+.002)],40)
            tube("glass",(0,0,-.342),(0,0,-.332),.071,n=40,bevel=.003)
            tube("jade",(0,0,-.344),(0,0,-.341),.041,n=32)
            box("ink",(-.016*side,.0,.107),(.126,.118,.13),.022)
            box("teal",(-.016*side,.0,.141),(.132,.121,.067),.016)
            box("brass",(-.019*side,0,.174),(.122,.113,.008),.003)
            for dz in [-1,1]:
                tube("zinc",(.018*side,.036*dz,.171),(.018*side,.036*dz,.183),.005,n=8)
        with assembly((side*.033,.0,.175)):
            for z,rr,mat in [(0,.036,"brass"),(.036,.031,"ink"),(.079,.029,"rubber")]:
                tube(mat,(0,0,z),(0,0,z+.041),rr,n=28,bevel=.0024)
            for n in range(20):
                a=n*tau/20
                tube("frame",(.031*cos(a),.031*sin(a),.041),(.031*cos(a),.031*sin(a),.071),.0023,n=6)
            turned("rubber",[(.101,.02),(.104,.029),(.133,.032),(.134,.021)],32)
            tube("glass",(0,0,.111),(0,0,.113),.022,n=24)
        with assembly((side*.147,-.007,.0),yaw=side*pi*.5):
            tube("brass",(0,0,-.012),(0,0,.038),.052,n=24,bevel=.004)
            tube("ink",(0,0,.031),(0,0,.047),.027,n=9)
            tube("zinc",(0,0,.046),(0,0,.05),.016,n=9)
        tube("brass",(side*.175,-.046,.0),(side*.201,-.126,.134),.014,n=16)
        tube("timber",(side*.201,-.126,.134),(side*.201,-.153,.297),.024,.029,n=18,bevel=.004)
        tube("brass",(side*.201,-.152,.292),(side*.201,-.154,.304),.03,n=18)
    tube("ink",(0,-.073,0),(0,.036,0),.052,n=18)
    tube("brass",(0,.03,0),(0,.057,0),.043,n=24)
    for i in range(25):
        a=i*tau/25
        tube("ink",(.042*cos(a),.032,.042*sin(a)),(.042*cos(a),.055,.042*sin(a)),.003,n=6)


def room(j,k,rng):
    if j==0 and k==0:
        with assembly((-1.111,0,.327)):
            camp_bed("wine",True)
        trunk(.72,.0,-1.913,"oxide")
        trunk(1.223,.0,1.052,"timber")
        with assembly((-1.136,.0,-1.647)):
            table(0,0,1.303,.771,.57)
            anglepoise(.301,.57,-.17,"milk")
        with assembly((.352,.0,.563)):mat(1,1.06,3.568)
    elif j==0 and k==1:
        with assembly((.136,0,.421),yaw=.489):
            mat(2,2.858,2.683)
            table(0,0,1.393,1.14,.769,"plank")
            box("quilt",(0,.771,0),(1.158,.018,.936),.007)
            for i in range(6):
                with assembly((rng.uniform(-.32,.31),.786+i*.002,rng.uniform(-.263,.279)),yaw=rng.uniform(-2.,2.)):
                    box("paper",(0,0,0),(.111,.004,.164),0)
                    for x in [-.029,.029]:
                        box("stripe" if i%2 else "ink",(x,.004,x*1.68),(.019,.003,.021),0,yaw=.785)
            for x,z in [(-.57,.28),(.516,-.34),(.384,-.391)]:
                tube("bottle",(x,.783,z),(x,.989,z),.038)
                tube("bottle",(x,.988,z),(x,1.051,z),.038,.017)
                tube("ink",(x,1.048,z),(x,1.11,z),.016)
    elif j==0:
        fall(rng,.235,.013,-.211,2.276,2.484,1.136,67)
        box("timber",(-1.447,.861,.493),(.93,1.889,1.639),.038,roll=.566)
        box("cloth",(.151,.637,-.249),(2.19,.276,1.369),.102,tilt=.385,roll=.373)
        for jx in [1.51,1.697,1.932]:
            tube("rebar",(jx,.132,-.363),(jx-.686,2.71,.44),.027,n=9)
    elif k==0:
        with assembly((-1.563,0,-.441)):
            camp_bed()
        with assembly((.394,.0,1.439),yaw=.293):
            optics()
        table(1.704,-1.402,.878,1.905,.839,"plank")
        books(1.63,.841,-1.833,["wine","book","jade"])
        anglepoise(1.97,.841,-2.081)
        with assembly((1.706,.846,-1.383),tilt=-pi*.5):page(7,.298,.436,.007)
        with assembly((.081,.016,-.563),yaw=-.07):mat(0,1.313,2.892)
        with assembly((-1.316,.0,1.465)):sandbags(4,2)
        cable((1.776,.79,-1.955),(1.837,2.713,1.956),1.282,.013)
        trunk(-1.863,0,-1.977,"timber")
    elif k==1:
        # Two long-displaced families shared this space.
        for s in [-1,1]:
            with assembly((1.469*s,0,.283),yaw=pi if s>0 else 0):
                camp_bed("curtain" if s<0 else "quilt")
                trunk(.034,0,1.262,"book" if s<0 else "wine")
        cable((-2.362,2.672,1.611),(2.364,2.613,1.483),.223,.016)
        for i in range(4):
            x0=-1.25+i*.85
            def towel(u,v):
                x=x0+.657*(u-.5)
                return (x,2.422+.037*x*x-v*(.717+.084*i),1.55+.047*sin(u*23+i+v*.261)-.162*v*v)
            fabric(["milk","stripe","quilt","canvas"][i],12,6,towel,.014)
    else:
        with assembly((-.151,0,-.488),yaw=.37):
            mat(3,2.227,2.792)
            table(.396,.664,1.074,.861,.511)
            books(.274,.512,.673,["book","quilt","wine"])
        with assembly((1.864,.0,-.33),roll=-.107):
            box("plank",(0,1.039,0),(.728,2.039,1.384))
            box("glass",(-.38,1.218,.326),(.032,1.337,.57))
            box("ink",(-.426,1.079,0),(.1,.353,.041))
        fall(rng,-1.31,.023,.969,1.122,1.486,.611,18)
        with assembly((-.838,.483,.159),roll=-.089):
            frame(15,.429)

def guestrooms():
    rng=Random(774)
    for j,y in enumerate([FIRST,SECOND]):
        # Real rooms with a bed, suspended curtains pulled off their rails,
        # leaning wardrobes, small lamps and damaged partitions.
        with assembly((-7.376,y,3.966)):
            facade(14.28,3.133,"plaster",[(-4.761,1.368,0,2.369),(.12,1.294,0,2.347),(4.879,1.353,0,2.38)],.125)
        for x in [-14.47,-9.761,-4.84]:
            box("plaster",(x,y+1.543,6.57),(.207,3.12,5.315),0)
        for k,x in enumerate([-12.071,-7.249,-2.424]):
            with assembly((x,y,6.486)):
                room(j,k,rng)
                if j==1 and k==0:
                    curtain(-2.072,2.944,1.879,.366,"curtain",.337,2.026)
                else:
                    curtain(-1.32,2.944,1.879,.79,"curtain",.449,2.343)
                if not j or k<2:curtain(1.433,2.944,1.867,.701,"cloth",.323,2.141)
                else:fall(rng,.69,0,.774,1.317,1.487,.837,21)
                with assembly((-2.2,2.134,.364),yaw=pi*.5):
                    frame((10+k+j)%12,1.157)
    # The way up ends at a scissor-folded flight. Nothing floats in the void.
    fall(rng,-8.396,SECOND,1.64,2.491,1.246,1.326,46)
    box("chipped",(-7.92,SECOND+1.652,1.418),(5.784,.369,2.05),.018,roll=.458)
    for i in range(7):
        box("slab",(-10.22+i*.442,SECOND+.835+i*.227,1.394),(.474,.25,2.07),.0)

def skeleton():
    rng=Random(4831)
    # The far end of the slab is torn open. A projecting service core with
    # a steel aerial survives while the adjoining block has pitched forward.
    for j in range(10):
        h=FIRST+j*FLOOR
        outer=.349 if j<2 else 1.51+2.06*sin(.94*j)-max(0,j-6)*1.139
        if j>=2:
            broken_floor(rng,-14.59,outer,-9.032,9.106,h+FLOOR,irons=12)
            for x in [-13.262,-8.842,-4.543]:
                if x>outer:continue
                for z in [-7.44,2.418,7.198]:
                    if z>5. and j>5 and x>-6.:continue
                    box("cement",(x,h+1.624,z),(.363,3.418,.411),0)
            box("plaster" if j%3 else "chalk",((outer-15.)*.5,h+1.173,1.642),(outer+13.6,2.644,.157),0)
        for side in [-1,1]:
            z=side*8.649
            count=3 if j<2 else max(1,min(3,int((outer+14.73)/4.69)))
            for k in range(count):
                x=-12.074+4.809*k
                with assembly((x,h,z),yaw=pi if side<0 else 0):
                    exposed=(k==count-1 and j>=2 and rng.random()<.5) or k==0 and j in [5,9]
                    if not exposed:
                        box("chipped",(0,.441,0),(4.826,.927,.431),0)
                        box("milk",(0,3.149,.068),(4.826,.524,.553),0)
                        box("slab",(-2.203,2.019,0),(.477,2.33,.322),0)
                        with assembly((.214,1.876,.076)):
                            if j==1 and k==0 and side==1:
                                for dx in [-1.827,1.835]:
                                    box("zinc",(dx,0,0),(.086,2.127,.081))
                            else:pane(rng,4.231,1.983,"frame",.412+j*.049)
                        box("blue",(0,.646,.255),(4.832,.201,.089),0)
                    else:
                        panel("chipped",[(-2.412,0),(2.401,0),(2.41,.241),(1.22,.131),(.423,.375),(-.385,.201),(-1.159,.728),(-2.411,.941)],.07,.373)
                        tube("rebar",(-1.512,.327,0),(-.854,1.386,.388),.025,n=6)
                    if j in [0,2,3,7] and side==1 and k==1:
                        air_conditioner(1.612,.639,.636)
                    if (k==0 and j in [3,4,5,6]) or j in [0,1] and side>0:
                        box("cement",(0,-.031,.673),(4.821,.199,1.452),.002)
                        if j<3:
                            veranda(-2.376,2.384,.051,1.345,"iron",.991)
                        else:
                            with assembly((.0,0,1.377),roll=-.043*j,tilt=.197*(j-3)):
                                for i in range(14):
                                    box("iron",((i-6.5)*.33,.47,0),(.035,.928,.052),0)
                                box("rust",(0,.931,0),(4.733,.067,.065),0)
                    if j==0 and k==0:
                        for r in range(4):
                            box("plank",(0,1.265+r*.339,-.137),(3.614,.276,.067),0,roll=rng.uniform(-.104,.137))
        # The blind end wall still carries cool horizontal speed lines.
        with assembly((-14.511,h,0),yaw=-pi*.5):
            if j<9:
                facade(17.64,FLOOR,"cement",[(-5.792,2.789,1.251,2.599),(.381,2.184,.791,2.841),(4.745,1.769,.955,2.381)],.297)
                box("milk",(0,.208,.061),(17.89,.427,.288),0)
                box("jade",(0,.437,.137),(17.679,.093,.283),0)
            else:
                panel("spall",[(-8.52,0),(8.393,0),(8.617,2.26),(7.036,3.419),(6.29,3.239),(5.31,2.941),(3.918,2.361),(3.184,1.017),(-.242,2.61),(-3.383,1.612),(-5.743,1.824),(-8.6,.826)],0,.247)
    # Vertical pilotis, cracked stucco returns, open elevator doors.
    for z in [-7.625,-3.949,-1.814,2.98,6.788]:
        box("slate",(-14.716,18.831,z),(.606,37.553,.641),.012)
    with assembly((0,0,-8.833)):
        for x in [-13.066,-9.61]:
            box("cement",(x,22.017,-4.247),(.654,43.924,7.937),0)
        box("slab",(-11.34,21.97,-7.931),(3.81,43.921,.618),0)
        box("cement",(-11.34,22.007,-.452),(3.742,43.856,.613),0)
        # The old maintenance shaft crosses the back wall, with external
        # steel rungs where a concrete edge has come down.
        box("chipped",(-11.201,44.047,-4.009),(4.487,.452,8.146),.015)
        with assembly((-11.274,44.233,-3.841)):aerial(6.968)
        for z in [-6.69,-2.423]:
            pipe([(-12.77,44.234,z),(-12.772,45.873,z),(-13.93,45.871,z),(-13.927,37.789,z)],.114,"oxide")
        with assembly((-11.112,38.011,-.021)):ladder(6.633)
    cable((-10.147,42.051,-8.81),(-7.845,22.396,9.933),4.49,.027)
    cable((-13.792,28.994,8.979),(-14.09,13.428,10.465),4.718,.039,"rust")

    for j in range(4):
        with assembly((7.421,j*1.113+1.164,-.466),yaw=-.042*j,tilt=.06*j,roll=-.067*j):
            broken_floor(rng,-5.48,6.913,-7.576,8.219,.0,"spall",.277,11)
    # The remaining wing yawed away as the lower storeys pancaked.
    with assembly((8.246,4.273,-.696),yaw=-.084,tilt=.319,roll=-.087):
        for j in range(8):
            h=j*FLOOR
            with assembly((0,h,0),yaw=pi):
                broken_floor(rng,-6.865,rng.uniform(4.389,6.746) if j<6 else rng.uniform(2.446,4.103),-8.458,7.714,0,"cement")
            for z in [-6.827,-1.744,6.963]:
                for x in [-1.243,5.59]:
                    box("chipped",(x,h+1.603,z),(.637,3.343,.661),0)
            with assembly((6.566,h,.387),yaw=pi*.5):
                facade(15.637,FLOOR,"chipped",[(-5.68,3.068,.739,2.487),(-1.754,2.939,.713,2.399),(2.654,2.542,.918,2.58),(6.385,1.973,.782,2.59)])
            for z in [8.006,-7.391]:
                for i in range(2):
                    x=3.756-i*5.442
                    if j>2 and i==1 and j%3!=0:continue
                    box("slate",(x,h+.418,z),(5.466,.864,.441),0)
                    box("brick",(x-2.231,h+1.854,z),(.97,2.688,.368),0)
                    box("blue",(x,h+.259,z+.24),(5.41,.212,.062),0)
                    with assembly((x+.497,h+1.99,z)):
                        pane(rng,4.383,2.32,"iron",.809)
            if j<7:
                box("plaster",(1.72,h+1.64,-.634),(9.483,3.177,.283),0)
                box("slab",(2.307,h+3.291,4.084),(.493,.327,7.934),0)
            if j in [3,6]:
                cable((-3.,h+.328,7.3),(5.343,h+.217,8.487),3.423,.02)
        broken_floor(rng,-2.423,6.98,-7.714,8.36,8*FLOOR,"asphalt")
        for i in range(16):
            x=rng.uniform(-2.334,5.717)
            tube("rebar",(x,8*FLOOR-.28,7.801),(x+.427,8*FLOOR+rng.uniform(.322,1.686),7.83),.029,n=7)
    # Crushed ground storey under the upended south wall. Columns have
    # sheared diagonally, the beam is still attached at the southern end.
    for j in range(8):
        dz=j*2.223-7.78
        h=4.711-dz*.322
        box("spall",(14.07,h*.46,dz),(1.934,h,.912),.003,roll=rng.uniform(-.384,.113))
        tube("rebar",(15.,.07,dz),(16.68,h*.937,dz-.529),.069,n=7)
    box("chipped",(14.353,3.683,-.97),(1.317,.975,17.143),.017,tilt=.319)
    for i in range(5):
        with assembly((12.247,.378+.782*i,-2.853),yaw=.14*i,tilt=.074*i,roll=-.092*i):
            broken_floor(rng,-5.312,5.01,-6.2,4.62,.0,"spall",.312)
    fall(rng,11.409,.0,-.86,5.861,10.279,6.82,131)
    fall(rng,15.199,.0,-2.738,4.051,7.88,4.52,115)
    fall(rng,7.042,0,10.753,7.638,3.71,1.312,112)
