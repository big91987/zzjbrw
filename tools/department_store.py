"""Streamline department store on the tram corner, now a relief kitchen."""
from math import pi, cos, sin, tan, tau, atan2, hypot
from random import Random

from receiving import rear, western, records
from architecture import cable, facade, veranda, pipe, aerial, air_conditioner
from fittings import anglepoise, books, bolts, ring
from mesh_parts import assembly, box, tube, beam, panel, fabric, loft
from letterpress import box_label, frame, mat, label, page
from residence import table, trunk, camp_bed
from ruins import fall, concrete, pane, broken_floor

ARC=4.62
RADIUS=9.764
FACE=ARC+RADIUS
H=4.846
TOP=9.509

def arc(r,res=20):
    return [(ARC+r*cos(j*pi/(2*res)),ARC+r*sin(j*pi/(2*res))) for j in range(res+1)]

def band(y,h,w,m,out=.0):
    # Tangent strips of an uninterrupted cornice around the rounded corner.
    a=arc(RADIUS+out)
    b=arc(RADIUS+out-w)
    concrete(m,a+list(reversed(b)),y+h,h)
    for side in range(2 if y>1. else 0):
        with assembly((0.,0.,0.),yaw=side*pi*.5):
            end=ARC if not side else 14.39
            box(m,(end-9.501,y+h*.5,FACE+out-w*.5),(19.032,h,w),.01)

def front(rng,side):
    # One street has full-height displays and central doors. The cross
    # street has a recessed service entry and carved limestone louvers.
    with assembly((0.,0.,0.),yaw=side*pi*.5):
        start=-ARC if side else -14.382
        for idx in range(4):
            x=start+(idx+.5)*4.746
            entry=idx==(0 if side else 3)
            with assembly((x,.04,FACE)):
                box("slate",(-2.129,2.341,-.249),(.486,4.726,.683))
                box("slate",(-2.129,.377,-.254),(.708,.789,.834))
                box("milk",(-2.129,4.081,-.269),(.737,.277,.926))
                if entry:
                    for d in [-1,1]:
                        xx=d*1.919
                        with assembly((xx,.0,-.321),yaw=-d*(1.37 if d==1 else .989)):
                            box("pane",(-d*.704,1.553,0),(1.301,2.565,.037),0)
                            for u in [.0,-d*1.407]:
                                box("brass",(u,1.54,0),(.11,3.161,.107))
                            for yy in [.214,1.016,2.973]:
                                box("jade",(-d*.694,yy,.0),(1.461,.195,.149))
                            tube("brass",(-d*1.109,.841,.121),(-d*1.109,1.651,.121),.036,n=10)
                    with assembly((.032,3.673,-.133)):pane(rng,3.862,1.023,"brass",.0)
                    box("oxide",(0,.011,-.641),(4.,.077,1.438))
                else:
                    box("marine",(.0,.357,-.206),(4.246,.738,.429))
                    box("milk",(.0,.789,-.161),(4.21,.094,.568))
                    with assembly((0,2.432,-.214)):pane(rng,4.117,3.203,"brass",.48)
                    # Display risers with the remnants of their red felt.
                    box("wine",(.0,.553,-1.071),(4.193,.238,1.734))
                    box("ink",(.0,.283,-1.141),(4.119,.537,1.604))
                box("chipped",(0,4.429,-.171),(4.768,.634,.523))
                box("chalk",(1.995,7.074,-.341),(.682,4.358,.546))
                box("chipped",(.0,5.254,-.221),(4.777,.826,.321))
                if (side+idx)%3:
                    with assembly((-.153,7.313,-.212)):pane(rng,4.003,3.236,"teal",.412)
                else:
                    for i in range(8):
                        box("milk",(0,5.966+.401*i,.043),(3.986,.208,.44),.014,tilt=.394)
                for d in [-1,1]:
                    box("brass",(1.984+d*.187,7.168,-.038),(.049,3.677,.074),0)

def streamlined():
    rng=Random(27)
    concrete("mosaic",[(-14.48,-14.42),(14.462,-14.42),*arc(RADIUS+.073),(-14.48,14.461)],.054,.339)
    for side in range(2):front(rng,side)
    # Radial curtainwall sections, each with three upright lights. Terra
    # cotta spandrels alternate with narrow strips of green glazed tile.
    for i in range(9):
        a=(i+.5)*pi/18
        x,z=ARC+RADIUS*cos(a),ARC+RADIUS*sin(a)
        with assembly((x,0,z),yaw=pi*.5-a):
            for y,h in [(2.402,3.226),(7.109,3.492)]:
                with assembly((0,y,-.178)):pane(rng,1.702,h,"brass",.318)
            box("jade",(.852,4.576,-.11),(.153,9.187,.269),.012)
            box("brass",(.852,4.619,.068),(.059,8.393,.071),.0)
            box("chipped",(0,.411,-.206),(1.786,.823,.409),.006)
            box("oxide",(0,4.722,-.224),(1.734,1.336,.323))
            box("slate",(0,9.131,-.249),(1.764,.621,.513))
            if i%2==0:
                box("zinc",(0,9.735,.147),(.13,1.453,.247))
    for y,h,w,m,out in [(.171,.54,.447,"slate",.104),(.739,.084,.23,"brass",.123),
                         (4.023,.232,1.943,"teal",1.629),(4.221,.394,.244,"marine",1.743),
                         (4.271,.056,.149,"brass",1.777),(4.535,.056,.149,"brass",1.777),
                         (5.165,.183,.417,"milk",.158),(8.964,.166,.615,"jade",.371),
                         (9.295,.265,.926,"chipped",.698),(9.557,.581,.387,"jade",.329),
                         (10.122,.102,.46,"brass",.359)]:
        band(y,h,w,m,out)
    for i in range(18):
        a=(i+.5)*pi/36
        x,z=ARC+RADIUS*cos(a),ARC+RADIUS*sin(a)
        with assembly((x,4.,z),yaw=pi/2-a):
            box("frame",(0,-.041,.864),(.091,.117,1.641),0)
            if i%2==0:
                tube("iron",(0,1.419,-.151),(0,.409,1.397),.025,n=8)
                tube("brass",(0,-.109,1.284),(0,-.221,1.284),.086,n=10)
    # Layered blade fins terminate the curve. No external names or placards.
    for d in [-1,1]:
        with assembly((ARC,0,FACE),yaw=.0) if d<0 else assembly((FACE,0,ARC),yaw=pi*.5):
            for i in range(3):
                yy=9.983+i*.463
                box("chalk",(.282*(i-1),yy*.5,-.194),(.249,yy,.967+.132*i),.018)
    # Rear masonry has lost its northwest corner and much of its roof.
    with assembly((-14.39,.0,.0),yaw=-pi*.5):
        western()
        for x in [-11.67,-5.399,1.74,7.916]:
            with assembly((x+.588,8.314,.024)):air_conditioner(0.,.0,.0)
    with assembly((.0,.0,-14.39),yaw=pi):
        rear()
    # Two storeys around a gallery. Light comes down through the missing
    # panels in a riveted lantern roof, not through a hidden ceiling.
    for h in [H,TOP]:
        z0,z1=-2.036,7.16
        edge=6.337
        concrete("tile",[(-14.484,-14.487),(14.417,-14.487),(14.417,z0),(-14.484,z0)],h,.277)
        concrete("tile",[(-14.418,z0),(-edge,z0),(-edge,z1),(-14.418,z1)],h,.277)
        curve=arc(RADIUS)
        first=[(edge,z0),(FACE,z0),(FACE,ARC)]
        for x,z in curve[1:]:
            if z<z1:first.append((x,z))
        corner=ARC+(RADIUS**2-(z1-ARC)**2)**.5
        concrete("slab",[*first,(corner,z1),(edge,z1)],h,.277)
        concrete("tile",[(-14.418,z1),(corner,z1),*[(x,z) for x,z in curve if z>z1],(-14.418,FACE)],h,.277)
        for x in [-6.471,6.471]:
            for z in [-2.277,7.397]:
                tube("chipped",(x,h-4.865,z),(x,h-.19,z),.382,.333,n=16)
                tube("slate",(x,h-4.872,z),(x,h-4.186,z),.538,.473,n=16)
                tube("milk",(x,h-.671,z),(x,h-.265,z),.382,.857,n=16)
                for j in range(12):
                    a=j*tau/12
                    tube("brass",(x+.37*cos(a),h-4.34,z+.37*sin(a)),(x+.337*cos(a),h-.589,z+.337*sin(a)),.019,n=6)
    veranda(-6.275,-2.406,H,-2.117,"brass",1.137)
    veranda(2.478,6.273,H,-2.117,"brass",1.137)
    veranda(-6.275,6.297,H,7.251,"brass",1.137)
    for x in [-6.492,6.492]:
        with assembly((x,H,2.681),yaw=pi/2):veranda(-4.525,4.527,0,.0,"brass",1.137)
    for i in range(11):
        z=-2.16+i*.957
        for sign in [-1,1]:
            beam("teal",(.0,13.256),(sign*7.334,9.67),.203,.127,z)
            beam("frame",(0,12.278),(sign*7.334,9.511),.101,.104,z)
            if i%3==0:
                beam("rust",(-6.511,9.578),(6.551,9.578),.117,.103,z)
                tube("brass",(0,9.586,z),(0,13.286,z),.041,n=9)
            for j in range(5):
                t=(.5+j)/5
                xx=sign*t*7.334
                h=13.256-t*3.586
                if i<10 and rng.random()>.431 and abs(i-5.3)+abs(j-2.1)>2.17:
                    box("pane",(xx,h,z+.481),(1.594,.021,.926),0,roll=-.453*sign)
                if i%3==0:tube("iron",(xx,h-.42,z),(xx,h,z),.024,n=7)
    for x in [-7.367,0.,7.367]:
        y=9.616 if x else 13.282
        box("oxide",(x,y,2.571),(.179,.19,9.884))
    fall(rng,-10.149,TOP,-9.372,4.28,3.013,1.58,68)
    fall(rng,-11.645,.04,-5.767,3.332,4.567,1.353,49)
    # One irregular block with a dumbwaiter and damaged stock room remains above.
    with assembly((-6.225,TOP,-8.322),yaw=.022):
        for i in range(3):
            y=i*3.065
            w=13.432-i*.561
            broken_floor(rng,-7.827,6.136-i*.417,-5.362,5.32,y+3.061,"cement")
            with assembly((-1.29,y,4.8)):
                facade(w,3.064,"chipped",[(-3.834,1.847,.914,2.381),(-.774,2.246,.923,2.386),(2.831,2.684,.837,2.286)])
                if i==1:cable((-1.478,2.731,.418),(5.72,1.328,.0),2.116,.021)
            with assembly((-7.455,y,0),yaw=-pi*.5):
                facade(10.384,3.063,"brick",[(-3.73,1.637,.793,2.42),(.403,1.919,.739,2.589),(3.671,1.479,.694,2.342)])
            with assembly((-.723,y,-5.212),yaw=pi):
                facade(13.968,3.063,"cement",[(-4.163,3.29,1.04,2.476),(.81,3.147,1.03,2.453),(4.698,2.441,.994,2.619)])
                records(i)
                box("teal",(0,.24,.014),(13.941,.198,.194),0)
        with assembly((-2.278,9.134,.0)):aerial(3.514)
        for x in [-5.42,-4.016]:
            pipe([(x,9.017,3.142),(x,10.284,3.142),(x,10.558,3.692),(x,10.558,5.716),(x,10.316,5.961),(x,3.346,5.961)],.182,"rust")

def escalators():
    run=9.196
    rise=H-.054
    for i in [-1,1]:
        with assembly((i*1.181,.054,7.16),yaw=pi*.5):
            for j in range(27):
                u=(j+.5)*run/27
                y=(j+1)*rise/27
                box("zinc",(u,y-.082,0),(.346,.164,1.957),.006)
                for d in [-1,1]:
                    box("ochre",(u,y+.004,.881*d),(.341,.009,.032),0)
                box("frame",(u-.148,y-.115,0),(.051,.154,1.833),0)
                # The comb ridges are grouped. A fine pitch would shimmer
                # on every tread when the driver is crossing the atrium.
                for n in range(-6,7):
                    box("iron",(u,y-.002,.131*n),(.337,.011,.024),0)
            for s in [-1,1]:
                z=s*1.023
                beam("teal",(-.01,-.552),(run,rise-.554),.726,.214,z)
                beam("milk",(-.011,-.516),(run,rise-.518),.079,.236,z)
                beam("jade",(-.071,.14),(run,rise+.127),.406,.154,z)
                beam("glass",(.0,.67),(run,rise+.67),.81,.051,z)
                for j in range(8):
                    box("brass",(j*run/7,.628+j*rise/7,z),(.061,1.114,.079),.004)
                beam("rubber",(0,1.122),(run,rise+1.122),.108,.158,z)
                for x,h,sign in [(0,0,-1),(run,rise,1)]:
                    for j in range(14):
                        def arc_point(k):
                            a=pi*k/14
                            return (x+sign*.495*sin(a),h+.632+.498*cos(a),z)
                        tube("rubber",arc_point(j),arc_point(j+1),.063,n=9)
                    tube("jade",(x,h+.634,z-.043),(x,h+.634,z+.043),.483,n=18)
                    tube("zinc",(x,h+.634,z-.054),(x,h+.634,z+.054),.382,n=18)
            beam("ink",(.0,-.716),(run,rise-.744),.152,2.039,0)
            box("iron",(-.557,-.013,0),(1.126,.064,2.073))
            box("iron",(run+.59,rise-.013,0),(1.203,.053,2.073))
