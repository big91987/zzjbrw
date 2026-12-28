"""Old flour-packing room, tracked vehicle shop and their salvaged supplies."""

from math import cos, pi, sin, tau
from random import Random

from architecture import (
    arch, cable, drain, facade, gooseneck, hoist, ladder, pipe,
    sandbags, transom,
)
from build_supplies import sack
from convoy import heavy_wheel
from fittings import anglepoise, bolts, power_unit, pressure_gauge, ring
from letterpress import box_label, notice, page
from mesh_parts import assembly, beam, box, fabric, loft, panel, plate, tube
from residence import table
from ruins import fall, pane
from stockade import handrail, lamp


def stores(medical):
    color="teal" if medical else "oxide"
    box("timber",(0,.067,.0),(1.392,.156,.813),.017)
    box("iron",(0,.156,.0),(1.339,.031,.776))
    for s in (-1,1):
        box(color,(.626*s,.329,0),(.119,.571,.81),.021)
        box(color,(0,.329,.354*s),(1.302,.571,.107),.018)
        for d in (-1,1):
            box("iron",(s*.644,.347,d*.369),(.122,.592,.117),.011)
            box("brass",(s*.652,.097,d*.359),(.123,.141,.147),.017)
        pipe([(.674*s,.396,-.166),(.786*s,.268,-.166),(.786*s,.268,.166),(.674*s,.396,.166)],.026,"zinc")
        box("brass",(.388*s,.451,.425),(.122,.296,.057),.012)
        tube("ink",(.39*s,.425,.419),(.39*s,.425,.501),.041,n=10)
        for y in (.089,.272,.498):
            tube("brass",(.557*s,y,.396),(.557*s,y,.447),.021,n=6)
    box("milk",(0,.359,.424),(.414,.297,.031),.011)
    if medical:
        box("stripe",(0,.353,.453),(.201,.072,.022))
        box("stripe",(0,.353,.459),(.073,.216,.022))
    else:
        box_label(13,0,.356,.448,.368,.261)
    lamp(.731,.131,-.231)


def lid():
    box("frame",(0,.062,.399),(1.428,.151,.878),.021)
    for j in range(6):
        box("plank",(0,.135,.069+.128*j),(1.322,.032,.119),.005)
    for s in (-1,1):
        box("iron",(.399*s,.097,.42),(.132,.16,.892),.023)
        box("brass",(.394*s,-.013,.883),(.147,.236,.056),.008)
        tube("iron",(.427*s,0,0),(.635*s,0,0),.061,n=12)
        tube("zinc",(.528*s,0,0),(.726*s,0,0),.035,n=12)
    pipe([(-.124,.14,.369),(-.124,.245,.369),(.124,.245,.369),(.124,.14,.369)],.026,"brass")


def abutment():
    rng=Random(72207)
    for x in (-1.354,1.354):
        with assembly((x,0,0),yaw=.011):
            plate("chipped",[(-.243,1.341,-.588,.589,.073),
                (.39,1.34,-.581,.581,.084),(.666,1.341,-.297,.313,.037),
                (1.337,1.341,-.276,.292,.088)],.043)
            for z in (-.33,.336):
                box("iron",(0,1.066,z),(2.426,.481,.084),.014)
                for k in range(5):
                    box("hazard",(-.967+k*.473,1.056,z*1.137),(.228,.433,.034),.006,roll=-.38)
            for dx in (-.889,.889):
                pipe([(dx-.127,1.19,0),(dx-.117,1.506,0),(dx+.112,1.506,0),(dx+.121,1.19,0)],.036,"rust")
    with assembly((.432,1.333,0)):
        sandbags(5,2)
    fall(rng,-2.081,-.171,-.049,1.636,.731,.626,17)


def packing_room():
    rng=Random(8175)
    box("slab",(0,-.184,0),(16.118,.56,9.064),.038)
    box("hearth",(0,.089,.053),(15.871,.072,8.846),.003)
    # Loading scales lived beneath the left arch, consignment windows in the right.
    for x in (-7.72,0,7.72):
        box("chipped",(x,2.642,4.17),(.867,5.736,.942),.052)
        box("cement",(x,.572,4.132),(1.139,1.349,1.285),.043)
        box("slab",(x,3.271,4.219),(1.174,.316,1.144),.028)
    for s in (-1,1):
        x=s*3.861
        arch(x-3.446,x+3.446,3.283,1.766,5.877,4.138,.611,"brick","milk",19)
        with assembly((x,0,4.169)):
            box("frame",(0,3.414,-.383),(6.916,.174,.284))
            if s<0:
                for t in (-1,1):
                    with assembly((t*3.344,0,-.451),yaw=t*.328):
                        box("iron",(-t*.784,1.758,0),(1.558,3.34,.143))
                        for k in range(7):
                            box("teal",(-t*(.119+.217*k),1.758,.069),(.198,3.272,.087))
                        for y in (.448,2.977):
                            box("rebar",(-t*.776,y,.137),(1.556,.127,.074))
                        pipe([(-1.35*t,1.113,.174),(-1.35*t,1.113,.249),(-1.35*t,1.474,.249),(-1.35*t,1.474,.161)],.022,"brass")
            else:
                box("chipped",(0,.607,.0),(6.864,1.239,.541),.017)
                for i in (-1,0,1):
                    with assembly((i*2.221,2.269,.012)):
                        pane(rng,2.212,2.092,"iron",.86)
                box("slab",(0,1.219,.122),(6.839,.161,.805))
                with assembly((.071,.119,.857),yaw=-.041):
                    sandbags(7,3)
            for y in (-1,1):
                box("zinc",(1.663*y,5.628,.426),(.233,.239,.263))
            gooseneck(0,5.493,.31)
        with assembly((s*7.817,0,0),yaw=s*pi/2):
            facade(8.117,5.912,"brick",[(-.341,4.118,1.71,3.62)],.382)
            transom(-.341,2.663,-.062,4.118,1.946,6,"iron","pane")
            for z in [-4.034,4.026]:
                box("cement",(z,2.711,0),(.502,5.967,.68),.029)
        box("iron",(s*7.409,2.689,-.038),(.318,5.537,.287))
        for i in range(3):
            z=.462+s*(.71+i*1.366)
            beam("timber",(-7.913,5.849),(.012,8.587),.239,.192,z)
            beam("timber",(7.913,5.849),(-.012,8.587),.239,.192,z)
            box("timber",(0,5.599,z),(15.767,.266,.161))
            for j in (-1,1):
                beam("frame",(0,8.499),(j*3.472,5.608),.113,.116,z)
        with assembly((s*3.94,7.121,0),roll=-s*.339):
            box("roof",(0,0,0),(8.643,.178,9.548),.017)
            for i in range(4):
                box("rebar",(i*2.27-3.31,.111,0),(.087,.124,9.581))
        drain(s*7.72,5.962,4.693,"rebar")
    for z in (4.264,-4.105):
        panel("brick",[(-7.81,5.792),(7.81,5.792),(0,8.553)],z,.387)
        box("slab",(0,5.797,z),(16.112,.332,.784),.018)
        for j in range(7):
            box("iron",(0,6.316+.169*j,z*1.057),(3.561-j*.296,.135,.199),.009,tilt=.209)
    box("brick",(0,2.891,-4.144),(15.727,5.911,.426))
    for x in (-5.77,-2.109,2.109,5.77):
        box("cement",(x,2.881,-3.968),(.312,5.899,.391))
        beam("frame",(x,5.387),(x+.669,6.334),.108,.143,4.579)
    with assembly((.326,6.514,-.479)):
        box("teal",(0,.744,0),(4.06,2.862,3.388),.022)
        box("frame",(0,2.233,0),(4.673,.196,3.914),.033)
        for u in [-.937,.937]:
            tube("ink",(u,2.275,0),(u,3.582,0),.498,n=24)
            for j in range(4):
                tube("zinc",(u,2.761+j*.185,0),(u,2.917+j*.185,0),.627,.474,n=20)
        tube("iron",(-.88,.026,.395),(-.88,1.71,.395),.212,n=16)
    for x in (-2.16,2.16):
        for z in (-1.836,2.192):
            cable((x,5.651,z),(x,4.271,z+.069),.146,.021)
            tube("teal",(x,4.139,z),(x,4.413,z),.41,.127,n=18)
            tube("light",(x,4.078,z),(x,4.136,z),.253,n=14)


def sacks_and_scales():
    rng=Random(72547)
    # A bagging hopper and the dropped belt that fed its weighing pan.
    for x in (-5.43,-1.772):
        with assembly((x,.0,-2.257)):
            for s in (-1,1):
                for t in (-1,1):
                    box("iron",(s*1.181,2.426,t*1.04),(.173,5.046,.163))
                beam("frame",(-1.156,2.231),(1.146,3.869),.106,.142,1.027*s)
            tube("oxide",(0,1.476,.0),(0,3.467,.0),.26,1.479,n=30)
            tube("frame",(0,3.444,.0),(0,3.556,.0),1.529,n=32)
            tube("bone",(0,3.536,.0),(0,5.382,.0),1.447,n=32)
            tube("iron",(0,1.17,.0),(0,1.534,.0),.3,n=16)
            box("frame",(0,1.246,0),(.889,.147,.683))
            box("teal",(0,.189,.53),(1.681,.356,1.621),.047)
            box("ink",(0,.39,.53),(1.486,.082,1.431))
            box("zinc",(.726,.87,1.088),(.136,1.491,.145))
            pressure_gauge(.756,1.48,1.254,.318,x)
            with assembly((0,.456,.51)):
                for i in range(6):
                    with assembly(((i-2.3)*.259,0,rng.uniform(.06,.312)),yaw=.438*i):
                        sack(rng,i%4)
    for i,(x,z,yaw) in enumerate([(5.659,-2.317,.068),(4.331,-2.192,-.132),(6.035,1.666,.184),(4.235,1.711,-.018)]):
        with assembly((x,0,z),yaw=yaw):
            for j in (-1,0,1):
                box("timber",(j*.51,.071,0),(.107,.147,2.054))
            for j in range(7):
                box("plank",(0,.158,.288*(j-3)),(1.249,.082,.253))
            for j in range(3):
                with assembly(((j-1)*.393,.199,.021),yaw=pi/2):
                    sandbags(3,5 if i<2 else 3)
    with assembly((6.871,0,-.319),yaw=-pi*.5):
        table(.0,.0,1.739,.868,.826,"teal")
        anglepoise(.528,.826,-.13,"jade")
        with assembly((0,.837,.0),tilt=-pi/2):
            page(13,.324,.466)
    # A patched tarpaulin slumps between the last stacks.
    def cover(u,v):
        return (3.928+2.467*u,1.287+.033*sin(31*u+v*5.441)-max(0,.226-u)*2.942-max(0,v-.622)*1.615,-3.241+1.968*v)
    fabric("curtain",19,16,cover)
    with assembly((-6.844,.0,2.93),yaw=.662):
        sandbags(4,4)
    table(2.0,-.741,2.087,.942,.847)
    for i in range(5):
        with assembly((2.006+.243*i,.851,-.828),yaw=rng.random()):
            sack(rng,i+8)
    with assembly((1.787,1.565,-3.689)):
        box("timber",(0,0,0),(2.167,1.112,.081))
        notice(8,-.453,0,.056,.533,.061)
        notice(13,.288,.06,.058,.544,-.042)


def recovery_bay():
    # A through girder carries a three-ton travelling chain hoist. The remains
    # of an armoured fighting vehicle serve as the forge's source of spares.
    rng=Random(65461)
    box("slab",(0,-.249,.0),(17.61,.687,10.165),.039)
    box("asphalt",(0,.06,.191),(16.989,.122,9.827))
    with assembly((0,0,-4.712),yaw=pi):
        slots=[(x,3.258,2.687,4.913) for x in (-6.311,-2.162,2.162,6.311)]
        facade(17.281,6.651,"cement",slots,.442)
        for x,w,a,b in slots:
            with assembly((x,(a+b)/2,-.138)):
                pane(rng,w,b-a,"jade",.614)
    for s in (-1,1):
        with assembly((8.514*s,0,.0),yaw=s*pi/2):
            facade(9.365,6.634,"chipped",[(0,5.582,2.117,4.615)],.398)
            with assembly((0,3.348,-.088)):
                pane(rng,5.584,2.531,"iron",.711)
            for j in range(6):
                box("frame",((j-2.5)*.948,3.328,.079),(.119,2.824,.194))
        for i in range(4):
            x=-7.586+4.917*i
            box("iron",(x,3.217,s*4.104),(.321,6.371,.426))
            box("slab",(x,.633,s*4.104),(.647,1.292,.762),.025)
            if s>0:
                box("hazard",(x,1.938,4.135),(.424,1.965,.481))
                for k in range(4):
                    box("ink",(x,1.331+.417*k,4.399),(.411,.187,.046),roll=-.422)
        for z in (-3.859,4.234):
            for y in (4.831,5.214):
                box("frame",(0,y,z),(17.179,.163,.651),.013)
            box("teal",(0,5.013,z),(17.351,.407,.274))
        # Side cantilevers make the stack taller than the roof to the north.
        box("rebar",(s*7.821,6.529,0),(.369,.496,10.424))
        for j in range(4):
            z=(j-1.5)*2.854
            beam("iron",(s*8.283,5.484),(s*6.712,6.699),.173,.192,z)
    for j in range(11):
        x=(j-5)*1.718
        box("frame",(x,6.403,.0),(.182,.442,10.409))
        if j not in (2,3,7):
            box("roof",(x,6.678,.0),(1.718,.181,10.606))
        else:
            box("pane",(x,6.627,.0),(1.698,.034,10.422))
            for k in range(8):
                box("zinc",(x,6.656,(k-3.5)*1.29),(1.769,.133,.095))
    box("chipped",(0,6.501,5.073),(18.786,.892,.609),.062)
    box("oxide",(0,6.613,5.413),(18.871,.531,.121),.015)
    for i in range(23):
        x=5.138+i*.142
        box("iron",(x,2.816,4.195),(.186,5.654,.185),0)
    # Service gantry and worn hook.
    for side in (-1,1):
        x=-2.612+.411*side
        box("hazard",(x,5.756,.033),(.127,.711,9.341))
        for y in (5.413,6.044):
            box("iron",(x,y,.033),(.297,.111,9.445))
        for z in (-3.838,4.177):
            box("teal",(x,5.516,z),(.58,.687,1.641),.041)
            for i in (-1,1):
                tube("ink",(x-.24,5.401,z+.51*i),(x+.243,5.401,z+.51*i),.225,n=16)
    hoist(-2.612,5.49,.412,2.234)
    for x in (-4.768,-.547):
        tube("iron",(-2.612,2.677,.418),(x,1.444,.21),.027,n=7)
    for x in (1.261,-4.807):
        for d in (-.557,.557):
            tube("iron",(x+d,6.568,2.816),(x+d,4.824,2.816),.022,n=9)
        box("frame",(x,4.876,2.816),(1.347,.123,.259))
        tube("light",(x-.61,4.794,2.816),(x+.61,4.794,2.816),.052,n=13)
    for x in (-6.059,.074,6.044):
        gooseneck(x,6.427,5.553)
    for y in (5.629,5.826):
        cable((-8.47,y,4.792),(8.597,y,4.833),.538,.032)
    with assembly((7.334,6.804,-1.653)):
        box("frame",(0,.476,0),(2.067,1.124,3.093),.094)
        for j in range(5):
            box("ink",(0,.172+j*.173,1.567),(1.634,.106,.043))
        for x in (-.53,.53):
            tube("zinc",(x,1.013,0),(x,1.89,0),.419,n=17)
            tube("iron",(x,1.738,0),(x,1.884,0),.468,n=17)
    with assembly((8.386,.114,-3.681),yaw=-pi*.5):
        ladder(6.641)
    drain(7.192,6.252,5.247,"frame")
    lamp(-2.313,3.397,4.423)


def dismantler():
    from motor_wrecks import steering
    # Jacked-up hull with one side stripped for the running gear.
    with assembly((-2.474,.008,.223),yaw=.171,roll=-.041):
        for s in (-1,1):
            for t in (-1,1):
                x,z=1.639*s,.872*t
                plate_stock=[(.0,.37,-.312,.312,.081),(.486,.195,-.19,.19,.072)]
                with assembly((x,0,z)):
                    plate("hazard",plate_stock,.019)
                    tube("iron",(0,.49,0),(0,.883,0),.091,n=12)
                    box("ink",(0,.821,0),(.326,.092,.31))
        plate("frame",[(.641,2.383,-.748,.799,.208),(1.292,2.817,-1.25,1.27,.34),
            (1.503,2.861,-1.285,1.291,.213)],.032)
        for x in [-1.998,-1.046,0,1.046,1.998]:
            tube("iron",(x,.894,-1.321),(x,.894,1.227),.096,n=13)
            for z in (-1.24,1.016):
                tube("rebar",(x,.894,z),(x,.894,z+.199),.168,n=14)
                bolts(x,.894,z+.197,.129,6,.026,.033)
            tube("rubber",(x,.924,-1.312),(x,.924,-.831),.455,n=23)
            tube("jade",(x,.924,-1.316),(x,.924,-1.336),.372,n=22)
        for i in range(6):
            x=-2.324+.929*i
            box("iron",(x,1.56,-1.203),(.88,.117,.419))
            if i in (0,1,5):
                box("teal",(x,1.57,1.219),(.846,.119,.52),.012,roll=.046*i)
        for s in (-1,1):
            box("iron",(.0,1.667,.516*s),(2.338,.311,.608))
            for i in range(13):
                box("zinc",(-1.093+.186*i,1.864,.518*s),(.069,.094,.582),.007,roll=.247)
            tube("ink",(1.466,1.729,.886*s),(2.552,1.729,.886*s),.146,n=18)
            pipe([(1.996,1.738,s*.819),(2.697,1.691,s*.845),(2.843,1.438,s*.845)],.084)
        with assembly((-1.733,1.545,.517),tilt=-pi/2):
            steering()
    for i in range(3):
        x=-3.297+1.173*i
        with assembly((x,.468,2.386+.144*i),yaw=i*.439,tilt=-.219*i):
            tube("rubber",(0,0,-.19),(0,0,.172),.481,n=27)
            tube("iron",(0,0,.153),(0,0,.198),.413,n=24)
            tube("jade",(0,0,.161),(0,0,.214),.319,n=24)
            tube("rebar",(0,0,.171),(0,0,.244),.115,n=16)
            bolts(.0,.0,.21,.235,10,.029,.046)
    with assembly((2.871,0,-.431)):
        power_unit()
    table(-1.315,-3.376,4.418,1.015,.91,"teal")
    for j in range(4):
        with assembly((-2.876+.989*j,.911,-3.313),yaw=.371*j):
            for i in range(4):
                tube("rust",(0,.029+.062*i,0),(0,.071+.062*i,0),.351-.022*i,n=14)
                tube("iron",(0,.062+.062*i,0),(0,.099+.062*i,0),.224,n=14)
    anglepoise(-.135,.911,-3.571,"jade")
    with assembly((-5.819,0,-2.873)):
        heavy_wheel(.0,.595,0,1)
        heavy_wheel(1.216,.595,0,1)
    for j in range(3):
        x=j*.637+5.626
        box("frame",(x,1.092,.622),(.612,2.218,.56),.027)
        box("oxide",(x,1.118,.924),(.548,2.086,.129),.017)
        for k in range(6):
            box("ink",(x,1.592+.073*k,1.003),(.316,.033,.061))
        box("brass",(x+.172,1.287,1.024),(.056,.199,.082))
    for i in (-1,1):
        with assembly((6.213+i*.377,0,2.734),yaw=.287*i):
            tube("marine" if i<0 else "oxide",(0,.0,0),(0,1.41,0),.209,n=21,bevel=.041)
            tube("zinc",(0,1.382,0),(0,1.643,0),.169,.053,n=17)
            tube("brass",(0,1.589,0),(0,1.726,0),.047,n=12)
            pressure_gauge(.0,1.739,.164,.085,.382)
            cable((0,1.621,.056),(0,.086,.5),.346,.026,"rubber")
    ring(5.138,.27,3.048,.319,.029,"rubber",4,.051)
    with assembly((-7.168,0,1.236)):
        heavy_wheel(0,.552,.14,1,True)
        fall(Random(8247),-.016,-.182,.0,1.641,2.012,.441,22)


def dead_scale():
    # The old lorry weighbridge. Counterweights and a slanted glass dial
    # remain above its inspection cover, pressed into service as a barricade.
    plate("chipped",[(-.19,3.499,-1.226,1.187,.15),(.21,3.442,-1.217,1.176,.138),
          (.449,2.611,-1.087,1.031,.14)],.035)
    box("frame",(0,.457,0),(5.284,.124,2.14))
    for i in range(11):
        x=(i-5)*.467
        box("iron",(x,.529,0),(.442,.063,2.041))
        for z in (-.818,.818):
            tube("zinc",(x,.531,z),(x,.574,z),.034,n=6)
    for z in (-.902,.921):
        box("rebar",(0,.671,z),(5.242,.23,.164),.021)
        for x in (-2.437,-1.931,1.954,2.378):
            box("hazard",(x,.682,z),(.264,.229,.177),.016,roll=.14)
    box("teal",(1.029,1.126,.014),(1.716,1.207,1.149),.083)
    box("iron",(1.028,1.713,.024),(1.842,.167,1.286))
    box("oxide",(1.047,2.01,.014),(1.417,.478,.89),.029)
    for s in (-1,1):
        with assembly((1.029,2.178,s*.419),yaw=pi if s<0 else 0):
            pressure_gauge(0,0,.0,.547,-.398)
            for j in range(5):
                box("ink",((j-2)*.248,-1.126,.163),(.112,.538,.062))
    for y in (.661,1.211):
        tube("iron",(-2.18,y,0),(.32,y,0),.087,n=12)
        for j in range(4):
            x=.07-j*.134
            tube("brass",(x,y,0),(x-.098,y,0),.218,n=16)
    for s in (-1,1):
        with assembly((-1.438,.573,s*.494),yaw=.03):
            sandbags(3,4 if s<0 else 3)
    fall(Random(5778),-2.087,-.139,.7,2.074,.733,.559,19)


def broken_carrier():
    rng=Random(16738)
    with assembly((.133,-.041,.146),tilt=.124,roll=-.072):
        plate("iron",[(.162,2.882,-.974,.987,.477),(.987,3.526,-1.223,1.219,.471),
            (1.184,3.124,-1.179,1.21,.531)],.031)
        plate("teal",[(1.124,3.226,-1.248,1.227,.439),(1.623,2.539,-.859,.851,.407)],.046)
        for s in (-1,1):
            x=s*2.29
            for i in range(5):
                box("iron",(x+(i-2)*.217,1.652,.018),(.098,.063,1.53))
            for j in range(6):
                xx=(j-2.5)*.939
                tube("frame",(xx,.528,s*.864),(xx,.528,s*1.381),.129,n=12)
                if s<0 or j in [2,3,5]:
                    tube("rubber",(xx,.528,s*.884),(xx,.528,s*1.334),.419,n=19)
                    tube("rebar",(xx,.528,s*1.331),(xx,.528,s*1.359),.361,n=19)
                    tube("iron",(xx,.528,s*1.343),(xx,.528,s*1.381),.272,n=17)
                    if s>0:bolts(xx,.528,1.379,.188,8,.037,.041)
                box("oxide" if j%3==1 else "teal",(xx,1.159,s*1.297),(.901,.106,.494),.029,
                     tilt=rng.uniform(-.583,.021),roll=rng.uniform(-.126,.127))
        for j in range(3):
            tube("frame",(.0,1.608+.062*j,.0),(.0,1.679+.062*j,.0),.849-.046*j,n=31)
        tube("ink",(.0,1.817,.0),(.0,1.841,.0),.681,n=28)
        pipe([(-1.15,1.599,.318),(-1.15,2.127,.825),(-.882,2.517,.879),(.556,2.883,.795),(.861,1.753,.224)],.038)
        plate("iron",[(1.609,1.439,-.767,-.08,.114),(2.121,1.291,-.682,-.16,.097)],.022)
        box("oxide",(.112,2.138,-.438),(2.751,.098,.677),.012,roll=-.063)
    fall(rng,-1.08,-.196,.96,2.873,.931,.947,34)
    with assembly((2.418,.09,1.082),yaw=-.466):
        heavy_wheel(.1,.436,0,1,True)



def grain_stop():
    """A bent loading chute salvaged as a revetment below the elevator."""
    rng=Random(53321)
    # The ends of the broken boards sit inside the flanges of old rails.
    for x in (-2.397,-.993,1.351,2.397):
        box("iron",(x,.437,0),(.058,1.05,.708),.008)
        for s in (-1,1):
            box("rust",(x,.451,s*.353),(.127,1.023,.037),.005)
            box("frame",(x,.076,s*.361),(.249,.114,.094),.007)
            for j in range(5):
                y=.101+.194*j
                tube("iron",(x,y,s*.355),(x,y,s*.389),.027,n=6)
    for s in (-1,1):
        for j in range(5):
            outer="timber" if (s+j)%3 else "plank"
            box(outer,(0,.1+.194*j,s*.284),(5.086,.184,.101),.013,roll=.002*sin(j*4.3))
        for i in range(5):
            box("iron",(i*.972-1.913,.054,s*.086),(.213,.124,.789),.008)
        box("plank",(0,.989,s*.271),(5.169,.093,.193),.012)
        box("zinc",(0,1.034,s*.351),(5.153,.017,.028),.003)
    with assembly((0,.045,0)):
        sandbags(6,4)
    # Salvaged braided rope and bits of old ochre road paint on the ends.
    for x in (-2.124,1.911):
        for j in range(4):
            q=x+j*.037
            z=rng.uniform(.379,.395)
            pipe([(q,.217,-z),(q,.928,-z),(q,1.058,-.33),(q-.079,.981,0),
                (q,1.053,.338),(q,.931,z),(q,.424,z),(q+.053,.396,z+.015)],.017,"sand")
        for j in range(5):
            box("ochre" if j%2==0 else "ink",(x-.173,.337+j*.114,.341),
                (.187,.098,.011),.003,roll=-.192)
    # Torn tarpaulin, its upper edge held under the cap.
    def cloth(x,t):
        return (-1.724+x*.679+.017*sin(2.91*t+x*12.),
            1.022-t*(.436+.148*sin(5.6*x)+.021*sin(19.*x)),
            .379+.034*sin(21.*x+3.147*t)+.065*t)
    fabric("quilt",23,11,cloth)
    for i in range(13):
        tube("canvas",cloth(i/13.,1.),cloth((i+1)/13.,1.),.007,n=6)
    for x in (-2.513,2.549):
        fall(rng,x,-.116,-.031,.731,.335,.201,9)

