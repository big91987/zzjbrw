"""The old ice house family bottles windfalls from the orchards.

The external stair unloads crates into the wet bay. A glazed brick spine
keeps the noisy mill separate from the old keeper's living quarters.
"""
from math import cos, pi, sin, tau
from random import Random

from architecture import facade, gooseneck, pipe, steps, transom, veranda
from caravan import turned
from fittings import anglepoise, bolts, books, wheel_valve
from letterpress import frame, label, mat, notice, page
from lodging import curtain
from mesh_parts import assembly, beam, box, fabric, panel, plate, tube, turned as collar

FLOOR=3.872


def balcony(x, rear):
    # The sliding door sits behind a fixed light. Keep a true 1.44 m opening.
    transom(x+.788,1.239,-.034,.592,2.194,1,"jade","pane")
    transom(x,2.438,-.022,2.154,.308,4,"jade","pane")
    transom(x+1.312,1.235,-.348,1.493,2.227,3,"timber","pane")
    for y in [.116,2.369]:
        box("iron",(x+.512,y,-.284),(3.103,.041,.073),.006)
    for y in [1.033,1.361]:
        tube("brass",(x+.686,y,-.338),(x+.686,y,-.421),.017)
    tube("brass",(x+.686,1.022,-.415),(x+.686,1.372,-.415),.018)
    box("frame",(x,2.82,.28),(2.838,.07,.692),tilt=.151)
    if rear:
        # Stairs start at the north checkpoint, below and to the right.
        with assembly((-4.067,-3.819,1.238)):
            steps(5.608,3.972,1.566,21,"iron")
        box("slab",(2.833,.047,1.032),(2.602,.212,2.117))
        veranda(1.548,4.098,.15,2.018,"jade")
        with assembly((4.106,.154,1.022),yaw=pi/2):
            veranda(-.986,.988,0,0,"jade")
        gooseneck(1.504,2.274,.102)
        for col in [1.624,4.016]:
            box("iron",(col,-1.994,1.951),(.141,3.988,.141))
            box("cement",(col,-3.709,1.951),(.492,.384,.476),.054)
            with assembly((col,.0,1.938),yaw=pi/2):
                beam("frame",(0,-1.021),(.793,-.117),.114,.129,0.)
        beam("iron",(1.594,-1.231),(2.514,-.162),.093,.101,1.949)
        beam("iron",(4.026,-1.231),(3.118,-.162),.093,.101,1.949)
    else:
        box("slab",(x,.053,.668),(3.59,.198,1.469))
        veranda(x-1.689,x+1.688,.15,1.329,"jade")
        for s in [-1,1]:
            with assembly((x+s*1.69,.15,.681),yaw=pi/2):
                veranda(-.644,.645,0,0,"jade")
                beam("iron",(-.469,-.257),(.512,-.969),.116,.092,0.)
        # Marigolds come back in a zinc feed trough bolted to the balcony.
        for x0 in [1.619,3.853]:
            with assembly((x0,.907,1.521)):
                for dx in [-.336,.336]:
                    pipe([(dx,.296,-.12),(dx,.298,-.262),(dx,-.068,-.243),
                          (dx,-.068,.164),(dx,.198,.164)],.022,"iron")
                plate("zinc",[(0,.427,-.126,.126,.053),(.208,.49,-.162,.162,.057)],.012)
                box("sand",(0,.208,0),(.911,.034,.279))
                flowers()


def flowers():
    rng=Random(453)
    for i in range(29):
        x,y,z=rng.uniform(-.41,.41),rng.uniform(.325,.605),rng.uniform(-.198,.198)
        tube("bottle",(x,.141,z*.227),(x,y,z),.007,.004,n=5)
        for j in [-1,1]:
            box("bottle" if j<0 else "husk",(x+j*.031,y-.063,z),(.121,.014,.049),.004,roll=j*.554,yaw=i*1.377)
        if i%3:
            for k in range(5):
                a=k*tau/5+i
                tube("ochre" if i%2 else "oxide",(x,y-.012,z),(x+.029*cos(a),y+.028,z+.029*sin(a)),.011,.023,n=5)
            tube("crumb",(x,y,z),(x,y+.024,z),.021,n=7)


def bottle(color, cell, opened=False):
    turned(color,[(0,.041),(.009,.048),(.148,.048),(.173,.037),(.206,.019),(.262,.017),
                  (.268,.021),(.281,.021),(.282,.015),(.237,.013)],16)
    if not opened:
        tube("brass",(0,.271,0),(0,.289,0),.023,n=12,bevel=.001)
        label(cell,0,.037,0,.049,.086)
    else:
        tube("ink",(0,.265,0),(0,.271,0),.014,n=12)


def vat():
    turned("oxide",[(0,.281),(.019,.296),(.467,.316),(.546,.286),(.61,.224),
                    (.647,.118),(.696,.116),(.697,.093),(.641,.088)],32)
    for h,r in [(.054,.303),(.472,.318),(.667,.127)]:
        tube("brass",(0,h,0),(0,h+.034,0),r,n=32,bevel=.003)
    pipe([(0,.663,0),(0,.917,0),(-.238,1.164,0),(-.414,1.164,0)],.036,"oxide")
    for y in [.073,.391]:
        tube("brass",(.196,y,.188),(.225,y,.274),.023)
    tube("pane",(.225,.073,.274),(.225,.391,.274),.018)
    tube("wine",(.225,.073,.274),(.225,.284,.274),.01)
    with assembly((0,.136,.296)):
        pipe([(0,0,0),(0,0,.185),(0,-.067,.185)],.023,"brass")
        wheel_valve(0,.018,.104,.072)


def gear():
    # A paired spur drive. The two matching rotors turn in opposite directions.
    tube("iron",(0,0,-.361),(0,0,.549),.048,n=22)
    tube("zinc",(0,0,-.339),(0,0,.339),.149,n=28)
    for i in range(15):
        a=tau*i/15
        box("iron",(.148*cos(a),.148*sin(a),0),(.022,.039,.678),.002,roll=a)
    tube("iron",(0,0,.422),(0,0,.49),.064,n=24)
    collar("iron",[(.438,.129),(.438,.165),(.507,.165),(.507,.137)],36)
    for i in range(24):
        a=tau*i/24
        box("zinc",(.172*cos(a),.172*sin(a),.475),(.031,.022,.061),.003,roll=a)
        if i%4==0:
            beam("frame",(.047*cos(a),.047*sin(a)),(.139*cos(a),.139*sin(a)),.028,.036,.468)
    tube("brass",(0,0,.496),(0,0,.528),.052,n=6,bevel=.004)
    tube("iron",(0,0,.529),(0,0,.548),.032,n=15)
    box("iron",(0,0,.547),(.024,.071,.021),.002)


def pulper():
    for s in [-1,1]:
        for t in [-1,1]:
            p=(s*.462,.094,t*.369)
            box("iron",p,(.111,.177,.106))
            tube("zinc",p,(s*.356,1.289,t*.372),.034)
            tube("ink",(p[0],.0,p[2]),(p[0],.061,p[2]),.094,n=14)
        box("frame",(0,1.172,s*.363),(.794,.404,.068),.014)
        for x in [-.174,.174]:
            tube("zinc",(x,1.226,s*.379),(x,1.226,s*.409),.082,n=18,bevel=.003)
            if s>0:bolts(x,1.226,.404,.064,5,.009,.011)
        box("marine",(s*.346,1.181,0),(.046,.331,.665),.006)
        box("jade",(s*.416,1.615,0),(.038,.52,.74),.009,roll=-s*.356)
        box("timber",(s*.504,1.846,0),(.053,.042,.784),.007)
        box("zinc",(s*.209,.841,0),(.546,.028,.737),roll=.573*s)
        box("ink",(0,.177,s*.366),(.927,.074,.041))
    for s in [-1,1]:
        panel("jade",[(-.501,1.849),(-.318,1.347),(.316,1.347),(.501,1.849)],.347*s,.034)
        box("timber",(0,1.847,s*.352),(1.,.05,.049))
        for y in [1.43,1.759]:
            for x in [-1,1]:
                tube("zinc",(.333*x,y,.363),(.333*x,y,.379),.014,n=7)
    box("iron",(0,.222,0),(.866,.062,.786))
    with assembly((0,.254,.0)):
        turned("zinc",[(0,.159),(.026,.171),(.369,.232),(.385,.242),(.388,.222),(.051,.154)])
        tube("ochre",(0,.283,0),(0,.296,0),.216,n=24)
        for y in [.028,.354]:tube("frame",(0,y,0),(0,y+.021,0),.175+y*.174,n=28)
    # Sheet metal guard and a pair of wall feed cables behind the drive.
    tube("teal",(-.175,1.226,-.385),(-.175,1.226,-.689),.161,n=24,bevel=.024)
    for i in range(9):
        a=tau*i/9
        with assembly((-.175,1.226,-.536),roll=a):
            box("iron",(.162,0,0),(.038,.024,.243),.003)
    pipe([(-.175,1.385,-.527),(-.176,1.635,-.661),(.043,1.882,-.829),(.097,2.026,-.929)],.02,"ink")


def canning():
    # Reclaimed tiles and a stone drain under the wet half of the workshop.
    box("tile",(-2.376,-.02,0),(4.612,.044,7.468))
    box("ink",(-2.762,.004,1.178),(.97,.005,.213),.002)
    for i in range(19):
        box("iron",(-2.762+.05*(i-9),.008,1.178),(.029,.009,.213),.002)
    with assembly((-2.731,.0,2.743),yaw=pi):
        pulper()
    box("jade",(-2.826,2.016,3.614),(.269,.389,.16),.032)
    for i in range(2):
        tube("oxide" if i else "frame",(-2.823,1.937+i*.14,3.626),(-2.823,1.937+i*.14,3.496),.041)
    with assembly((-4.126,.0,-.668),yaw=pi/2):
        for x in [-1.64,.09,1.623]:
            for z in [-.324,.344]:
                box("jade",(x,.417,z),(.118,.852,.116))
        box("boards",(0,.826,0),(3.746,.111,.923))
        box("zinc",(0,.903,.014),(3.752,.041,.938))
        box("milk",(0,1.047,-.467),(3.749,.378,.069))
        with assembly((-.621,.925,-.008)):vat()
        with assembly((.431,.925,-.008),yaw=.147):vat()
        pipe([(-1.038,2.089,-.008),(-1.527,2.089,-.008),(-1.54,1.483,-.161)],.036,"oxide")
        pipe([(.022,2.089,.052),(-.337,2.089,.049),(-.859,2.089,-.008)],.034,"oxide")
        tube("brass",(-.901,2.089,-.008),(-.806,2.089,-.008),.054,n=8)
        # Barrel cooling coil.
        for i in range(47):
            a=i*tau/12
            b=(i+1)*tau/12
            tube("oxide",(-1.343+.217*cos(a),1.438-i*.009,-.11+.217*sin(a)),
                 (-1.343+.217*cos(b),1.429-i*.009,-.11+.217*sin(b)),.017,n=7)
        pipe([(-1.544,1.487,-.162),(-1.372,1.465,-.195),(-1.126,1.438,-.11)],.017,"oxide")
        for i in range(7):
            with assembly((1.106+.167*(i%4),.924,-.207+i//4*.293),yaw=i*2.1):
                bottle("bottle",1,i<5)
    with assembly((-.351,.0,-2.252),yaw=-pi/2):
        for s in [-1,1]:box("timber",(s*1.228,1.112,.0),(.072,2.234,.467))
        for j in range(5):
            y=.203+.451*j
            box("boards",(.0,y-.023,0),(2.541,.046,.46))
            box("plank",(.0,y+.035,.206),(2.508,.071,.036))
            for i in range(13):
                if (i+3*j)%8==5:continue
                with assembly((.178*(i-6),y,.03+.019*cos(i*4.873+j)),yaw=.266*sin(41.*i+3.14*j)):
                    bottle(["wine","bottle","jade","oxide"][(i//7+j*3)%4],(i//6+2*j+3)%8)
    with assembly((-.429,.0,2.337),yaw=-pi/2):
        for s in [-1,1]:
            box("timber",(s*1.03,.531,0),(.128,1.087,.637))
        box("plank",(0,1.039,0),(2.331,.089,.759))
        for j in range(6):
            with assembly((-.913+j*.153,1.084,.008+.063*cos(j*1.347)),yaw=.413*j):
                bottle("wine",6)
        anglepoise(.933,1.085,-.061)
        with assembly((.347,1.093,.062),tilt=-pi/2,yaw=.28):page(13,.357,.496,.018)
        box("timber",(.0,1.861,-.181),(1.884,.072,.067),.004)
        for x in [-.927,.927]:
            box("iron",(x,1.861,-.296),(.037,.084,.274),.003)
        for k in range(5):
            x=(k-2)*.319
            notice(6+k%6,x,1.684,-.132,.293,.061*cos(k))


def alcove():
    # Iron daybed under the shuttered window, re-covered with a stitched throw.
    with assembly((3.717,0,-2.408)):
        for s in [-1,1]:
            for t in [-1,1]:
                h=.739 if t>0 else .982
                tube("frame",(.648*s,0,1.051*t),(.648*s,h,1.051*t),.029)
                tube("brass",(.648*s,h-.054,1.051*t),(.648*s,h+.012,1.051*t),.043,.021,n=16)
            box("iron",(s*.626,.287,.0),(.036,.116,2.13))
            for i in range(9):
                x=(i-4)*.141
                tube("frame",(x,.282,s*1.051),(x,.664 if s>0 else .911,s*1.051),.013,n=9)
            tube("frame",(-.634,.664 if s>0 else .911,s*1.051),(.634,.664 if s>0 else .911,s*1.051),.023)
        box("cloth",(0,.43,.0),(1.236,.222,2.064),.097)
        with assembly((-.064,.537,-.677),yaw=.142,tilt=.119):
            plate("paper",[(0,.303,-.136,.136,.052),(.066,.442,-.238,.238,.084),
                             (.147,.384,-.207,.207,.065),(.189,.289,-.116,.116,.051)],.026)
        def fold(u,v):
            t=2*u-1
            edge=max(0,abs(t)-.826)
            return (.749*t*(1.-.67*edge),.568-.26*(edge/.174)**1.2+.032*sin(17*u+v*3.64)+.024*cos(u*37+v*5.1)*v,
                    -.344+1.296*v+.083*u+.041*cos(13.13*u+2.93*v))
        fabric("quilt",32,24,fold,.021)
        for pos in [.031,.095,.157,.917]:
            def edging(u,v):
                x,y,z=fold(u,pos+.023*v)
                return x,y+.019,z
            fabric("canvas",32,2,edging,.006)
    with assembly((1.663,0,-2.236),yaw=.114):mat(2,1.696,2.32)
    with assembly((4.222,.0,.571),yaw=-pi/2):
        box("timber",(0,.8,0),(1.887,.086,.972))
        for x in [-.836,.832]:
            for z in [-.353,.353]:box("timber",(x,.384,z),(.078,.831,.078))
        for k in range(2):
            box("boards",(.583,.495+k*.166,0),(.468,.149,.834))
            tube("brass",(.584,.495+k*.166,.406),(.584,.495+k*.166,.46),.021,.037)
        books(-.658,.843,.02,["book","ink","wine","canvas"])
        with assembly((-.09,.848,.23),yaw=.137,tilt=-pi/2):page(14,.287,.371)
        anglepoise(.637,.845,-.171,"frame")
        with assembly((.069,1.212,-.366),tilt=.153):frame(9,.293)
    with assembly((.379,1.673,-2.241),yaw=pi*.5):
        frame(11,.697)
    with assembly((.777,.0,2.339),yaw=pi*.5):
        box("timber",(0,.269,0),(1.987,.371,.742),.046)
        box("book",(0,.487,0),(1.896,.211,.793),.084)
        box("quilt",(0,.814,-.314),(1.984,.761,.244),.082,tilt=-.136)
        for s in [-1,1]:
            box("plank",(s*.954,.481,0),(.122,.462,.814),.032)
            box("curtain",(s*.716,.786,.013),(.286,.46,.491),.109,roll=-s*.266)
    with assembly((2.7,.001,1.794),yaw=-.116):mat(0,1.69,2.016)


def loft():
    with assembly((.0,FLOOR,.0)):
        with assembly((.23,.0,0),yaw=pi/2):
            facade(7.456,3.047,"plaster",[(-2.356,1.511,1.185,2.437),(.0,2.107,.0,2.422),
                                           (2.42,1.674,1.208,2.441)],.202)
            for s in [-1,1]:
                transom(s*2.389,1.818,0,1.61,1.223,3,"jade","pane")
                box("timber",(1.031*s,1.216,0),(.084,2.44,.279))
            box("timber",(0,2.462,0),(2.218,.11,.293))
        box("boards",(2.495,-.025,0),(4.541,.051,7.489))
        for k in range(17):
            box("plank",(2.447,.003,(k-8)*.431),(4.431,.004,.008),0)
        for x in [-3.751,-1.349,1.174,3.694]:
            box("timber",(x,2.939,0),(.179,.174,7.387))
        for x,z in [(-2.457,.928),(2.212,.349)]:
            tube("ink",(x,3.073,z),(x,2.647,z),.015,n=9)
            tube("jade",(x,2.637,z),(x,2.514,z),.066,.256,n=24,bevel=.009)
            tube("light",(x,2.518,z),(x,2.477,z),.219,.156,n=24)
        curtain(-3.352,2.651,3.566,1.67,"cloth",.319)
        with assembly((0,0,-3.55),yaw=pi):
            curtain(-3.393,2.671,.0,1.58,"quilt",.324,1.916)
        with assembly((4.508,2.62,2.371),yaw=-pi*.5):curtain(0,0,0,1.42,"curtain",.357,1.786)
        canning()
        alcove()
