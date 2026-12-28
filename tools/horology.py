"""The clockmaker's stair and the municipal archive over the bounty board."""

from math import cos, pi, sin, tau
from random import Random

from architecture import cable, facade, steps
from fittings import anglepoise, bolts, books, ring
from letterpress import frame, mat, notice, page
from mesh_parts import assembly, beam, box, panel, tube, turned
from town_materials import save

LEVEL = 4.992
MID = 4.67
FLIGHT = 6.348
WINDOW = 3.681


def gallery():
    # The wide return on the north side keeps the public stair clear of the
    # map downstairs. Keep a real opening over the top fourteen treads.
    for a,b,c,d in [(-6.285,3.766,-5.44,5.44),(5.621,6.285,-5.44,5.44),
                    (3.766,5.621,-5.44,-FLIGHT/2),(3.766,5.621,.421,5.44)]:
        box("slab",((a+b)/2,LEVEL-.16,(c+d)/2),(b-a,.32,d-c),.007)
        box("boards",((a+b)/2,LEVEL+.012,(c+d)/2),(b-a-.013,.026,d-c-.014),.002)
    with assembly((MID,.047,FLIGHT/2),yaw=pi/2):
        steps(FLIGHT,LEVEL-.022,1.726,25,"timber")
        for i in range(25):
            x=(i+.5)*FLIGHT/25
            y=.001+(i+1)*(LEVEL-.022)/25
            box("brass",(x-.113,y,.0),(.035,.006,1.678),0)
            for side in [-1,1]:
                box("timber",(x,y+.369,side*.826),(.036,.977,.031),0)
        for side in [-1,1]:
            x=.061
            tube("timber",(x,-.021,.796*side),(x,1.059,.796*side),.077,n=12)
            tube("brass",(x,1.02,.796*side),(x,1.107,.796*side),.096,.078,n=12)
        # A solid stringer and underside screen the dead volume beneath.
        panel("plank",[(.09,.0),(FLIGHT,.0),(FLIGHT,LEVEL-.107)],-.716,.11)
    box("slate",(4.718,2.339,-3.073),(1.72,4.667,.199))
    for x,z,yaw,w in [(3.755,-1.373,pi/2,3.614),(4.683,.494,0,1.898)]:
        with assembly((x,LEVEL,z),yaw=yaw):
            for i in range(round(w/.158)+1):
                xx=w*(i/round(w/.158)-.5)
                box("iron",(xx,.518,0),(.033,1.029,.036),0)
                if i%2==0:
                    box("brass",(xx,.624,0),(.087,.087,.049),.003,roll=pi/4)
            for h in [.15,.893]:
                box("iron",(0,h,0),(w,.041,.052))
            box("timber",(0,1.032,0),(w+.163,.097,.139),.029)
    for x in [3.738,5.609]:
        box("timber",(x,5.581,.474),(.131,1.158,.131))
        tube("brass",(x,6.122,.474),(x,6.253,.474),.107,.039,n=8)
    # Only the cracked roof bay has fallen through, leaving a dry aisle.
    rng=Random(914)
    for _ in range(36):
        x=rng.uniform(2.561,5.44)
        z=rng.uniform(1.33,4.051)
        h=rng.uniform(.04,.162)
        box(rng.choice(["brick","plaster","slab","spall"]),(x,5.022+h*.413,z),
            (rng.uniform(.127,.537),h,rng.uniform(.072,.195)),.009,roll=rng.uniform(-.238,.256),yaw=rng.uniform(-pi,pi))
    for p,q in [((2.331,5.167,3.981),(5.217,5.433,1.76)),
                ((3.134,5.149,3.771),(5.34,8.741,1.446))]:
        tube("timber",p,q,.082,n=5)
    # A doorway in the north wall. The masonry stops behind the clock faces.
    for side in [-1,1]:
        box("slate",(side*1.865,6.423,WINDOW),(.243,2.866,3.899))
    box("slate",(0,6.482,5.478),(3.867,2.962,.31))
    with assembly((0,LEVEL,1.731),yaw=pi):
        facade(3.972,2.797,"slate",[(0.,1.912,.0,2.385)])
        for x in [-1.,1.]:
            box("chipped",(x,1.204,.078),(.172,2.412,.341))
            box("brick",(x,.181,.073),(.226,.38,.448))
        box("cement",(0,2.431,.063),(2.429,.229,.426))
    box("brick",(0,9.079,WINDOW),(3.92,2.517,3.87))


def card_case(width, rows, columns, seed):
    """Oak index drawers. The half-open ones hold stacked cloth-bound records."""
    rng=Random(seed)
    h=.204*rows+.149
    size=(width-.168)/columns
    box("timber",(0,h*.5,.0),(width-.062,h,.381),.014)
    for y in [.052,h]:
        box("plank",(0,y,0),(width,.097,.432),.017)
        box("timber",(0,y-.014,.215),(width,.027,.034))
    for i in range(columns):
        for j in range(rows):
            x=(i+.5-columns/2)*size
            y=.208+j*.204
            ext=rng.uniform(.081,.256) if rng.random()<.136 else .0
            if ext:
                box("plank",(x,y-.077,.18+ext*.5),(size-.047,.023,ext+.036),0)
                for side in [-1,1]:
                    box("boards",(x+(size*.5-.024)*side,y-.027,.176+ext*.5),(.022,.133,ext+.025),0)
                for k in range(int(ext/.036)+1):
                    box(rng.choice(["paper","canvas","wine","book","cloth"]),(x,y+.021,.187+.034*k),
                        (size-.074,.181+.029*rng.random(),.028),.002,tilt=.099)
            z=.208+ext
            box(rng.choice(["timber","timber","plank"]),(x,y,z),(size-.013,.192,.043),.006)
            box("brass",(x,y+.028,z+.026),(.147,.072,.013),.003)
            box("paper",(x,y+.028,z+.035),(.127,.05,.004),0)
            box("ink",(x,y+.024,z+.039),(rng.uniform(.054,.107),.008,.002),0)
            tube("iron",(x,y-.046,z+.023),(x,y-.046,z+.062),.013,n=7)
            tube("brass",(x,y-.046,z+.059),(x,y-.046,z+.079),.029,n=8)


def archive():
    # Low pendant over the stair approach and a wall-mounted ledger of routes.
    tube("iron",(3.85,4.741,3.067),(3.85,3.512,3.067),.021,n=9)
    tube("jade",(3.85,3.421,3.067),(3.85,3.539,3.067),.274,.093,n=22)
    tube("light",(3.85,3.404,3.067),(3.85,3.437,3.067),.217,n=22)
    with assembly((4.081,1.735,4.842),yaw=pi):
        box("boards",(0,0,0),(2.614,1.477,.093))
        box("quilt",(0,0,.052),(2.511,1.354,.036))
        for k,(cell,x,y,w,a) in enumerate([(7,-.812,.091,.642,.07),(13,-.19,.187,.422,-.057),
                (6,.507,.163,.55,.071),(4,.966,-.196,.402,-.061),(14,.146,-.257,.327,-.043)]):
            notice(cell,x,y,.079+k*.009,w,a)
        for x in [-1.175,-.32,.911]:
            tube("iron",(x,-.797,0),(x,-.797,.171),.023,n=10)
    # The quieter west wing holds the pre-collapse register and tracings.
    with assembly((-3.028,LEVEL+.028,-.131),yaw=-.062):mat(0,3.737,3.039)
    with assembly((-5.338,LEVEL+.027,.857),yaw=pi/2):
        card_case(2.917,6,9,175)
        books(-1.069,1.424,0,["wine","ink","frame"])
        for x in [-.667,.0,.753]:
            with assembly((x,1.82,-.329),yaw=.193,tilt=-.171):
                frame(10 if x<0 else (6 if x>0 else 9),.404,"iron")
    with assembly((-1.819,LEVEL+.027,-4.289)):
        card_case(3.651,4,10,714)
        for i in range(3):
            with assembly((.988+.242*i,1.021+.019*i,.039),yaw=.319*i):
                books(0,0,0,["marine","wine","book"][:3-i])
        for i in range(6):
            x=-1.409+.168*i
            h=.56+.042*sin(i)
            tube("canvas",(x,1.017,0),(x+.042,1.017+h,.071),.081,n=12)
            tube("oxide",(x+.012,1.185,.02),(x+.016,1.221,.026),.084,n=12)
            tube("timber",(x+.042,1.017+h,.071),(x+.042,1.023+h,.071),.046,n=13)
    with assembly((-3.38,LEVEL+.028,-1.638),yaw=.051):
        # Sloping drafting board with brass parallel straight-edge and dividers.
        for x in [-1.119,1.119]:
            for side in [-1,1]:
                tube("iron",(x,.0,side*.517),(x,.756,0),.048,n=9)
            tube("iron",(x,.767,-.388),(x,.767,.388),.044,n=11)
            for sign in [-1,1]:
                tube("brass",(x,.824,.0),(x+.104*sign,.824,.0),.117,n=14)
        box("timber",(0,.256,-.314),(2.294,.133,.092))
        with assembly((0,.928,0),tilt=.246):
            box("plank",(0,0,0),(2.759,.113,1.218),.016)
            box("book",(0,.056,0),(2.636,.018,1.149),.003)
            for cell,x,z,w,h,deg in [(12,-.532,.034,.757,.973,-.09),(4,.41,-.253,.31,.438,.128),
                                      (13,.247,.132,.402,.598,-.116),(0,.84,.03,.452,.627,-.045)]:
                with assembly((x,.069,z),yaw=deg,tilt=-pi/2):page(cell,w,h,.002)
            for x in [-1.329,1.329]:
                box("iron",(x,.078,0),(.047,.041,1.183))
            box("brass",(0,.086,.357),(2.689,.028,.07))
            for i in range(62):
                box("ink",(-1.226+.04*i,.101,.38),(.002,.002,.023 if i%5 else .042),0)
            box("timber",(0,.073,.578),(2.77,.077,.052))
            for x in [-1.142,-1.047]:
                tube("brass",(x,.091,-.016),(x+.118,.091,-.318),.013,n=8)
            for s in [-1,1]:
                tube("zinc",(.799,.091,.244),(.516,.091,.241+s*.116),.013,.006,n=8)
            tube("ink",(.799,.072,.244),(.799,.109,.244),.027,n=12)
            anglepoise(-1.013,.075,-.357)
    with assembly((-1.325,LEVEL+.016,.472),yaw=.153):
        for i in range(3):
            with assembly((.0,.02+.119*i,0),yaw=i*.177):
                box("frame",(0,.06,.0),(.493,.116,.786),.018)
                for z in [-.258,.258]:
                    box("canvas",(.0,.062,z),(.497,.132,.072),.008)
    # Tattered field surveys and salvage routes on the clock room partition.
    with assembly((-2.026,6.421,3.156),yaw=-pi/2):
        box("timber",(0,.0,0),(2.264,1.526,.089))
        box("quilt",(0,.0,.048),(2.164,1.418,.034))
        for i,(cell,x,y,w,a) in enumerate([(4,-.61,.163,.634,-.038),(5,.084,.139,.535,.085),
                (6,.691,.239,.459,-.073),(8,.532,-.326,.342,.028),(14,-.304,-.437,.232,-.087),
                (13,.0,-.425,.394,-.052)]):
            notice(cell,x,y,.078+i*.014,w,a)
        for s in [-1,1]:
            cable((s*.888,.443,.193),(0,-.378,.211),.157,.006,"stripe")
    for z in [-3.686,2.63]:
        box("timber",(-5.339,6.446,z),(.272,2.781,.239),.013)
    for x,z in [(-3.246,-1.511),(-2.637,2.038),(1.818,-2.108)]:
        tube("ink",(x,7.961,z),(x,7.587,z),.018,n=7)
        tube("jade",(x,7.443,z),(x,7.597,z),.25,.067,n=24)
        tube("light",(x,7.441,z),(x,7.358,z),.094,.061,n=14)
    save("dispatch_archive")


def spur(count):
    radius=.0095*count
    tube("iron",(0,0,-.432),(0,0,.122),.036,n=16)
    tube("frame",(0,0,-.067),(0,0,.058),.117,n=17)
    tube("brass",(0,0,.058),(0,0,.076),.11,.084,n=24)
    tube("iron",(0,0,.077),(0,0,.112),.054,n=6,bevel=.004)
    turned("brass",[(-.029,radius-.058),(-.028,radius-.009),(.026,radius-.009),
                    (.028,radius-.023),(.043,radius-.027),(.043,radius-.057)],count,.0017)
    for i in range(count):
        a=tau*i/count
        box("brass",(radius*cos(a),radius*sin(a),0),(.028,.026,.044),.002,roll=a)
    for i in range(6):
        a=tau*i/6
        with assembly((0,0,0),roll=a):
            outline=[(.071,-.043),(.16,-.026),(radius-.088,-.022),(radius-.047,-.047),
                     (radius-.047,.047),(radius-.088,.022),(.16,.026),(.071,.043)]
            if count==24:outline=[(.05,-.026),(.19,-.023),(.19,.023),(.05,.026)]
            panel("brass",outline,.0,.042)
    bolts(0,0,.076,.069,6,.009,.017)
    if count==48:
        tube("timber",(0,0,-.355),(0,0,-.082),.19,n=30)
        for z in [-.346,-.086]:
            tube("iron",(0,0,z-.011),(0,0,z+.011),.228,n=36)
        ring(0,0,-.324,.203,.011,"frame",9,.025)
    else:
        # The escape wheel shares the steel pinion's arbor.
        for i in range(30):
            a=tau*i/30
            with assembly((0,0,-.217),roll=a):
                panel("iron",[(.217,-.012),(.268,.018),(.257,.032),(.217,.015)],0,.032)
        turned("iron",[(-.25,.173),(-.25,.233),(-.195,.233),(-.195,.173)],36)
        for i in range(4):
            box("frame",(0,0,-.219),(.4,.041,.038),.004,roll=pi*i/4)
    save("striking_gear" if count==48 else "escape_pinion")


def driving_frame():
    # Split cast-iron bearing caps. Each countershaft passes through to a
    # drum behind the wheel. Counterweights hang behind the front guard.
    for side in [-1,1]:
        x=side*1.261
        for z in [.042,.719]:
            box("iron",(x,.114,z),(.245,.219,.267),.023)
            box("jade",(x,1.303,z),(.116,2.48,.127),.014)
            for y in [.24,1.1,1.862,2.396]:
                box("brass",(x,y,z),(.16,.064,.173),.011)
        for y in [.18,.896,2.396]:
            box("jade",(x,y,.394),(.113,.111,.724))
        box("timber",(.716*side,.167,.364),(.896,.253,.692))
        tube("iron",(.684*side,1.175,.12),(.684*side,.299,.12),.062,n=12)
        tube("frame",(.684*side,.29,.12),(.684*side,.469,.12),.116,.092,n=14)
        for x,low in [(side*.889,.368),(side*.482,.124)]:
            tube("frame",(x,1.49,.369),(x,low,.369),.014,n=10)
            for j in range(4):
                tube("iron",(x,low+.078*j,.369),(x,low+.075+.078*j,.369),.102,n=14,bevel=.005)
            tube("brass",(x,low-.013,.369),(x,low+.038,.369),.107,n=14)
        for j in range(3):
            tube("ink",(side*1.447,.0,.231+j*.153),(side*1.447,2.821,.231+j*.153),.021,n=8)
    for y in [.059,.918,2.234]:
        box("ink",(0,y,.074),(2.704,.144,.208))
        for x in [-1.173,-.698,0,.698,1.173]:
            tube("brass",(x,y,.174),(x,y,.203),.031,n=6)
    box("timber",(0,2.477,.424),(2.827,.211,1.129))
    box("jade",(0,2.364,.08),(.144,1.008,.112))
    for x in [-.684,0,.684]:
        box("teal",(x,1.427,.121),(.177,1.037,.192),.019)
        tube("zinc",(x,1.459,.098),(x,1.459,.246),.144,n=20)
    tube("zinc",(0,1.997,.056),(0,1.997,.876),.058,n=16)
    tube("brass",(0,1.997,.744),(0,1.997,.821),.143,n=20)
    # Railing keeps moving parts beyond reach.
    box("ink",(0,.094,1.101),(3.59,.194,.195))
    for y in [.274,.716]:
        tube("brass",(-1.76,y,1.127),(1.76,y,1.127),.032, n=14)
    for i in range(-8,9):
        tube("iron",(.206*i,.0,1.126),(.206*i,.723,1.126),.012,n=7)
    # Return pulley by the bell pull and a loose turn of rope above it.
    box("timber",(1.432,2.478,.971),(.153,.119,1.097))
    tube("iron",(1.277,2.437,1.274),(1.563,2.437,1.274),.051,n=6)
    for x in [1.354,1.415]:
        tube("brass",(x,2.437,1.274),(x+.028,2.437,1.274),.116,n=20)
    tube("canvas",(1.4,2.357,1.181),(1.4,2.792,1.181),.018,n=8)
    for side in [-1,1]:
        with assembly((side*1.171,2.324,.624)):
            tube("light",(0,.0,0),(0,-.162,0),.058,.039,n=15)
            tube("frame",(0,-.073,0),(0,.047,0),.174,.061,n=19)
    save("clock_frame")


def movable_parts():
    spur(48)
    spur(24)
    # A gridiron pendulum with a solid lenticular bob and an adjusting nut.
    for i in range(-2,3):
        x=i*.036
        tube("brass" if i%2 else "zinc",(x,-.034,0),(x,-1.327,0),.012,n=9)
    for y in [-.086,-.346,-.998,-1.213]:
        box("jade",(0,y,0),(.212,.048,.062))
    tube("brass",(0,-1.297,0),(0,-1.873,0),.019,n=9)
    tube("brass",(0,-1.819,0),(0,-1.856,0),.069,n=12)
    with assembly((0,-1.523,.0)):
        turned("brass",[(-.073,.019),(-.039,.201),(-.006,.258),(.036,.248),(.078,.183),
                        (.098,.098),(.101,.019)],40)
        ring(0,0,.063,.216,.013,"frame")
        ring(0,0,.093,.14,.008,"iron")
        tube("iron",(0,0,.091),(0,0,.119),.058,n=8)
    for s in [-1,1]:
        beam("iron",(.0,.0),(s*.264,-.189),.043,.043,-.524)
        beam("iron",(s*.264,-.171),(s*.185,-.391),.041,.042,-.524)
    tube("iron",(0,0,-.076),(0,0,.082),.101,n=16)
    tube("brass",(0,0,.074),(0,0,.119),.055,n=8)
    save("pendulum")

    tube("canvas",(0,1.433,0),(0,.097,0),.019,n=10)
    for i in range(4):
        tube("frame",(0,.129+i*.026,0),(0,.154+i*.026,0),.038,n=8)
    ring(0,0,0,.121,.026,"brass")
    tube("timber",(-.124,-.076,0),(.124,-.076,0),.038,n=13,bevel=.008)
    save("bell_rope")

    # A flared bronze casting with an open mouth, suspended from the headstock.
    with assembly((0,0,0),tilt=-pi/2):
        turned("brass",[(-1.231,.788),(-1.248,.861),(-1.184,.901),(-1.147,.884),
            (-1.113,.791),(-1.016,.697),(-.857,.614),(-.612,.54),(-.351,.483),
            (-.314,.511),(-.284,.493),(-.277,.473),(-.237,.464),(-.182,.319),
            (-.178,.091),(-.239,.098),(-.259,.319),(-.319,.398),(-.631,.454),
            (-.926,.549),(-1.123,.664)],48)
    for y,r in [(-1.147,.853),(-1.038,.722),(-.463,.519),(-.401,.507)]:
        with assembly((0,y,0),tilt=-pi/2):ring(0,0,0,r,.023,"frame")
    box("timber",(0,-.07,0),(2.43,.211,.262),.027)
    tube("iron",(-1.59,0,0),(1.59,0,0),.072,n=15)
    for side in [-1,1]:
        box("iron",(side*.278,-.109,.0),(.117,.341,.314))
    save("salvage_bell")
    tube("iron",(0,0,0),(0,-1.132,0),.042,n=10)
    tube("iron",(0,-.967,0),(0,-1.059,0),.076,.142,n=14)
    tube("iron",(0,-1.059,0),(0,-1.219,0),.142,.098,n=14)
    tube("iron",(0,-1.219,0),(0,-1.328,0),.098,.047,n=14)
    save("clapper")


def dial_hands():
    for length,w,name in [(.643,.071,"clock_hour"),(.893,.044,"clock_minute")]:
        panel("ink",[(-w*.4,-.236),(-w*.46,.051),(-w*.373,length*.47),(-w,length*.681),
            (0,length),(w,length*.681),(w*.373,length*.47),(w*.46,.051),(w*.4,-.236)],0,.024)
        tube("ink",(0,-.217,-.016),(0,-.217,.016),w*1.131,n=15)
        tube("brass",(0,-.217,.016),(0,-.217,.026),w*.446,n=15)
        panel("brass",[(0,length*.574),(-w*.432,length*.693),(.0,length*.862),(w*.432,length*.693)],.015,.009)
        tube("ink",(0,0,-.019),(0,0,.014),.102,n=20)
        tube("brass",(0,0,.014),(0,0,.045),.055,n=10)
        save(name)
