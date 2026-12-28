"""Lado's disused rolling mill. A single casting bay is still in service."""

from math import cos, pi, sin, tau

from architecture import arch, cable, facade, gooseneck, pipe, steps, transom, veranda
from fittings import bolts, pressure_gauge, ring, wheel_valve
from mesh_parts import assembly, beam, box, panel, plate, tube, turned
from town_materials import save

# All dimensions are local to the tank outfitters. The furnace tips around Z.
FLOOR=.188
AXLE=(-4.949,2.632,-9.622)
PAN=(-2.925,.991,-9.622)


def arch_light(x,w,base,sill,rise,z):
    """Deep arched reveal and a radial steel fanlight over the opening."""
    arch(x-w/2,x+w/2,base,rise,base+rise+.391,z,.284,"brick","slate",18)
    transom(x,(base+sill)/2,z+.021,w-.07,base-sill,5,"iron","pane")
    for j in range(18):
        a=j*pi/18
        b=a+pi/18
        p=(x+.489*w*cos(a),base+rise*sin(a))
        q=(x+.489*w*cos(b),base+rise*sin(b))
        panel("pane",[(x,base),p,q],z-.061,.01)
        beam("iron",p,q,.044,.066,z+.016)
        if j%3==0:beam("iron",(x,base),p,.041,.089,z+.024)
        if j%2:
            beam("chipped",p,q,.256,.491,z+.031)
    box("cement",(x,base+rise,z+.141),(.261,.452,.296),.017)
    box("slab",(x,sill-.081,z+.082),(w+.41,.174,.533),.009)


def emblem():
    # A cast track shoe and three turned shells carried over from the old plant.
    turned("ink",[(-.131,.584),(-.131,.723),(.0,.723),(.0,.584)],48)
    turned("brass",[(.006,.608),(.006,.702),(.059,.691),(.059,.611)],48)
    tube("jade",(0,0,-.126),(0,0,.0),.59,n=38)
    for i in range(18):
        a=i*tau/18
        box("frame",(.73*cos(a),.73*sin(a),-.072),(.186,.127,.144),.009,roll=a)
    for x in [-.228,.0,.228]:
        y=-.331
        h=.577-.588*abs(x)
        tube("brass",(x,y,.057),(x,y+.059,.057),.113,n=12)
        tube("brass",(x,y+.056,.057),(x,y+h,.057),.096,.083,n=12)
        tube("stripe",(x,y+h-.057,.057),(x,y+h,.057),.084,n=12)
        tube("brass",(x,y+h,.057),(x,y+h+.154,.057),.081,.017,n=12)


def street_face():
    for s in [-1,1]:
        x=s*3.759
        for dx in [-1.748,1.748]:
            box("brick",(x+dx,2.031,4.516),(.661,4.156,.354))
            box("brick",(x+dx,2.021,4.754),(.532,4.137,.323))
            box("chipped",(x+dx,.498,4.756),(.717,1.011,.543))
            for y in [1.036,2.622,3.953]:
                box("slab",(x+dx,y,4.721),(.686,.151,.496))
        box("slate",(x,.437,4.517),(3.171,.929,.364))
        arch_light(x,2.968,2.836,.919,.912,4.538)
        box("brass",(x,2.831,4.693),(3.19,.093,.102))
        # Interrupted lower course, filled in with mismatched salvaged stone.
        for j in range(6):
            box("chipped" if (j+int(s))%3 else "slab",(x+.494*(j-2.5),.416,4.729),(.48,.549,.122))
        at=x-s*1.489
        box("brick",(at*.372,3.656,4.498),(1.79,.954,.428))
    for x in [-5.85,5.85]:
        box("brick",(x,2.113,4.53),(.352,4.176,.384))
    for j in range(3):
        x=(j-1)*3.989
        box("cement",(x,4.233,4.733),(4.04,.204,.756))
        for k in range(10):
            box("slab",(x+.392*(k-4.5),4.054,4.726),(.191,.376,.39))
        for z in [4.761,4.579]:
            beam("brick",(x-1.933,4.336),(x+1.894,5.959),.161,.283,z)
    for s in [-1,1]:
        box("iron",(s*1.742,1.532,4.606),(.257,3.064,.537))
        for j in range(9):
            tube("brass",(s*1.742,.259+j*.321,4.858),(s*1.742,.259+j*.321,4.921),.036,n=7)
    with assembly((0,4.582,5.084)):emblem()
    box("iron",(0,3.092,4.587),(3.75,.197,.697))
    for i in range(11):
        box("ink",((i-5)*.303,3.469,4.792),(.266,.533,.118))
        for j in range(4):
            box("oxide",((i-5)*.303,3.265+.133*j,4.917),(.263,.057,.192),.006,tilt=-.43)
    # The breaker panel is bolted to a steel frame with a conduit to the floor.
    box("iron",(-5.546,1.473,4.943),(.498,.821,.155))
    pipe([(-5.614,1.31,5.019),(-5.614,.817,5.019),(-5.377,.558,5.074),(-5.377,.0,5.074)],.052,"ink")
    # Cutaway ordnance in the window. An overhead chain supports the winch outside.
    box("timber",(-3.747,.857,3.857),(3.008,.133,1.048))
    for x in [-4.904,-2.594]:
        for z in [3.48,4.17]:
            box("iron",(x,.432,z),(.079,.826,.079))
    for i in range(7):
        x=-4.863+.367*i
        h=[.579,.784,.893,1.076,.893,.784,.579][i]
        with assembly((x,.93,3.957),roll=-.012*cos(i)):
            tube("iron",(0,0,0),(0,.053,0),.153,n=20)
            tube("brass",(0,.058,0),(0,h*.548,0),.127,.111,n=24)
            tube("brass",(0,h*.548,0),(0,h*.671,0),.111,.091,n=16)
            tube("bottle",(0,h*.671,0),(0,h*.916,0),.097,.092,n=16)
            tube("ochre",(0,h*.837,0),(0,h*.891,0),.101,n=16)
            tube("teal",(0,h*.916,0),(0,h+.132,0),.091,.037,n=16)
            tube("frame",(0,h+.119,0),(0,h+.164,0),.044,.018,n=12)
    with assembly((1.337,.041,-4.49)):
        for x in [-.766,.766]:
            box("oxide",(x,1.367,.0),(.109,2.73,.333))
            box("iron",(x,.426,0),(.124,.851,.391))
        box("iron",(0,2.716,0),(1.621,.131,.431))
        for i in range(7):
            box("hazard",((i-3)*.215,2.716,.226),(.111,.156,.047),.003,roll=.496)
        tube("light",(-.663,2.919,.186),(.663,2.919,.186),.039,n=12)
        box("iron",(0,-.014,-.317),(1.678,.069,.946),.015,tilt=.118)
        box("iron",(0,.084,-.772),(1.678,.129,.401))
        for j in range(5):
            box("zinc",(.0,.033+.023*j,.017-.153*j),(1.44,.029,.053),.004)


def brick_mill():
    # A paved bay, separated from the counter by the original rear wall.
    box("slate",(0,-.178,-9.669),(12.804,.538,10.112))
    box("slab",(0,FLOOR-.057,-9.667),(12.431,.114,10.083))
    for s in [-1,1]:
        with assembly((0,0,-9.615)):
            with assembly((6.11*s,0,0),yaw=pi*.5*s):
                box("brick",(0,1.047,.0),(10.097,2.198,.396))
                for x in [-3.341,0,3.341]:
                    arch_light(x,2.808,5.09,2.136,1.034,.012)
                    for sign in [-1,1]:
                        box("brick",(x+1.532*sign,3.538,.0),(.275,2.981,.357))
                box("brick",(0,6.944,0),(10.051,.856,.372))
                for x in [-4.914,-1.661,1.661,4.914]:
                    box("brick",(x,3.561,.156),(.61,7.536,.658))
                    box("cement",(x,.791,.222),(.828,1.798,.784))
                    for h in [1.719,4.959,6.481,7.249]:
                        box("chipped",(x,h,.22),(.803,.212,.691))
                box("ink",(0,7.377,.15),(10.727,.121,.431))
                for x in [-4.317,4.251]:
                    pipe([(x,7.431,.316),(x,6.439,.29),(x,6.23,.834),(x,.577,.781),(x,.33,1.172)],.127,"frame")
                    for y in [1.822,4.341,5.949]:
                        box("zinc",(x,y,.426),(.195,.11,.943))
    for depth in [-14.574,-4.687]:
        z=depth
        if z< -9.:
            with assembly((0,0,z),yaw=pi):
                box("brick",(0,1.031,0),(11.84,2.193,.326))
                for x in [-4.431,-1.477,1.477,4.431]:
                    arch_light(x,2.44,5.128,2.129,1.041,.0)
                for j in range(5):
                    x=(j-2)*2.952
                    box("brick",(x,3.582,.023),(.558,3.079,.381))
                    box("brick",(x,3.689,.143),(.478,7.643,.594))
                    for y in [1.994,4.903,6.55]:
                        box("slab",(x,y,.177),(.629,.221,.589))
        else:
            with assembly((0,4.09,z)):
                slots=[(x,1.41,.47,2.098) for x in [-4.818,-2.911,-.973,.973,2.911,4.818]]
                facade(12.,2.43,"brick",slots,.25)
                for x,w,a,b in slots:transom(x,(a+b)*.5,0,w,b-a,4,"ink","pane")
        box("brick",(0,6.976,z),(12.184,.964,.318))
        box("slab",(0,7.176,z),(12.578,.206,.556))
        # Gable oculus split into a ring of coloured panes.
        with assembly((0,7.282,z),yaw=pi if z< -9. else .0):
            panel("brick",[(-6.212,0),(6.212,0),(0,2.783)],0,.266)
            for s in [-1,1]:
                beam("slab",(6.237*s,.031),(.0,2.822),.177,.391,.066)
            tube("ink",(0,1.154,.128),(0,1.154,.235),.894,n=44)
            turned_profile=[(.166,.638),(.166,.894),(.282,.894),(.282,.643)]
            with assembly((0,1.154,0)):
                turned("frame",turned_profile,44)
                for j in range(18):
                    a=j*pi/9
                    box("oxide",(.767*cos(a),.767*sin(a),.278),(.226,.238,.115),.003,roll=a)
                for j in range(-4,5):
                    box("zinc",(0,.138*j,.286),(2*max(.0,.379-(.133*j)**2)**.5,.057,.168),.004,tilt=-.416)
    for s in [-1,1]:
        beam("roof",(s*6.643,7.273),(s*.792,9.896),.193,10.867,-9.621)
        for z in [-14.977,-9.399,-4.241]:
            beam("frame",(6.637*s,7.193),(.606*s,9.906),.107,.197,z)
        for i in range(7):
            x=.77+i*.96
            box("iron",(s*x,10.377-x*.448,-9.622),(.094,.097,10.768),.007,roll=-.407*s)
        for y in [9.713,10.068,10.371,10.71]:
            box("ink",(.846*s,y,-9.628),(.236,.131,10.082),.009,roll=-.417*s)
        beam("frame",(s*1.221,10.733),(0,11.173),.112,10.754,-9.624)
        for z in [-14.711,-11.181,-7.811,-4.546]:
            box("iron",(.822*s,10.274,z),(.147,1.408,.156))
    for z in [-13.227,-10.362,-7.698,-5.512]:
        for s in [-1,1]:
            box("iron",(s*5.791,3.616,z),(.184,7.422,.224))
            box("frame",(s*5.809,.446,z),(.424,.783,.531))
            beam("ink",(s*5.778,5.33),(s*3.727,7.122),.182,.167,z)
            beam("iron",(s*5.841,7.17),(.0,9.871),.121,.138,z)
            for j in range(3):
                x=1.748*j
                high=9.886-(x+1.651)*.457
                beam("frame",(s*x,7.142),(s*(x+1.651),high),.098,.109,z)
                box("iron",(s*(x+1.651),(high+7.151)*.5,z),(.064,high-7.151,.079))
        box("iron",(0,7.107,z),(11.743,.144,.179))
        box("frame",(0,8.44,z),(.131,2.717,.164))
    save("pouring_hall")


def hood():
    # Suspended flue and four-chain lifting rail. The flue connects to the
    # two round stacks outside, well above the occupied sales floor.
    with assembly(AXLE):
        plate("frame",[(1.721,1.287,-1.586,1.586,.129),(1.864,1.267,-1.553,1.553,.128),
            (2.842,.627,-.781,.781,.183),(3.082,.488,-.577,.577,.137)],.027)
        box("ink",(0,1.709,0),(2.497,.058,3.032))
        for s in [-1,1]:
            for k in range(15):
                z=(k-7)*.189
                tube("zinc",(s*1.294,1.805,z),(s*1.327,1.805,z),.027,n=7)
            for z in [-1.439,1.439]:
                tube("iron",(s*1.144,1.854,z),(s*.587,2.917,z*.475),.047,n=7)
                tube("ink",(s*1.052,1.938,z),(s*.621,4.589,z),.036,n=7)
        pipe([(0,2.85,0),(0,3.415,0),(.221,3.71,0),(.611,3.931,0),(1.267,3.931,0)],.435,"iron")
        for s in [-1,1]:
            z=s*.367
            pipe([(1.011,3.915,.0),(1.012,3.934,z),(1.181,3.81,z*2),(1.23,3.778,z*3.5)],.291,"oxide")
    for z in [-.823,.824]:
        pipe([(-3.731,6.409,-9.622+z),(-3.531,6.133,-8.943+z),(-3.531,6.133,-6.383+z),
              (-4.14,6.421,-5.586+z),(-5.533,6.421,-5.31+z),(-6.91,6.212,-4.858+z),
              (-6.914,5.706,-1.97+z)],.286,"iron")
        for i in range(6):
            y=-8.723+i*.456+z
            tube("frame",(-3.531,6.133,y),(-3.531,6.133,y+.083),.314,n=15)
    for x in [-3.37,2.964]:
        box("ink",(x,5.777,-9.616),(.106,.368,9.742))
        for y in [5.581,5.933]:
            box("hazard",(x,y,-9.626),(.327,.046,9.819))
        for z in [-5.96,-9.977,-13.233]:
            box("ink",(x,6.578,z),(.106,1.523,.108))
        for z in [-8.641,-10.382]:
            box("iron",(x,5.397,z),(.408,.394,.673))
            for side in [-1,1]:
                tube("ink",(x-.232,5.649,z+side*.208),(x+.232,5.649,z+side*.208),.125,n=16)
        for z in [-6.738,-12.612]:
            box("jade",(x,5.451,z),(.519,.194,1.348),.034)
            for i in [-1,0,1]:
                tube("light",(x+i*.127,5.347,z-.568),(x+i*.127,5.347,z+.568),.044,n=8)
    for z in [-8.641,-10.382]:
        box("frame",(-.226,5.238,z),(6.366,.283,.166))
        for y in [5.061,5.404]:
            box("oxide",(-.234,y,z),(6.619,.081,.42))
        for k in range(21):
            x=2.75-.304*k
            for s in [-1,1]:
                box("ink",(x,5.219,z+s*.099),(.072,.275,.043),.004,roll=-.45)
        tube("iron",(.312,5.104,z),(.312,3.786,z),.021,n=9)
    box("iron",(.312,3.626,-9.513),(.197,.348,1.941))
    for z in [-8.711,-10.28]:
        tube("ink",(.316,3.496,z),(.316,3.113,z),.05,n=9)
        pts=[(.319,3.144),(.223,3.031),(.24,2.89),(.348,2.828),(.459,2.86),(.507,2.969)]
        for (x,y),(u,v) in zip(pts,pts[1:]):tube("oxide",(x,y,z),(u,v,z),.047,.039,n=9)


def trunnions():
    with assembly(AXLE):
        for s in [-1,1]:
            z=s*1.134
            box("cement",(-.077,-2.193,z),(1.435,.525,.666))
            box("frame",(-.061,-1.926,z),(1.367,.127,.574))
            box("iron",(0,-.451,z),(.299,.783,.328))
            for side in [-1,1]:
                beam("jade",(side*.517,-1.906),(side*.078,-.113),.241,.366,z)
                beam("iron",(side*.51,-1.881),(side*.074,-.117),.131,.396,z)
                for d in [-.187,.187]:
                    tube("ink",(side*.49,-1.948,z+d),(side*.49,-1.79,z+d),.049,n=6)
            tube("frame",(0,0,z-.238),(0,0,z+.238),.391,n=23)
            tube("iron",(0,0,z-.266),(0,0,z+.266),.303,n=22)
            for y in [-1.481,-.881,-.441]:
                box("iron",(0,y,z),(.969,.116,.43))
                for x in [-.236,.236]:
                    tube("brass",(x,y,z-.234),(x,y,z+.234),.029,n=8)
            # Trunnion motor and the high pressure return.
            tube("teal",(0,0,z*1.167),(0,0,z*1.666),.275,n=24)
            for j in range(10):
                q=z*1.268+j*s*.042
                tube("iron",(0,0,q),(0,0,q+.02*s),.312,n=18)
            tube("frame",(0,0,z*1.617),(0,0,z*1.659),.311,n=19)
            for x in [-.133,.122]:
                pipe([(x,0,z*1.4),(x,.585,z*1.4),(x+.228,.811,z*1.4),(x+.629,.811,z*1.4),
                      (x+.808,.626,z*1.4),(x+.808,-2.487,z*1.4)],.052,"frame")
    for d in [-1,1]:
        for x in [-3.502,-2.331]:
            z=-9.622+1.053*d
            box("ink",(x,.467,z),(.201,.592,.198))
            box("frame",(x,.251,z),(.293,.143,.341))
    with assembly(PAN):
        box("iron",(0,-.251,0),(1.94,.179,2.748),.021)
        for s in [-1,1]:
            box("ink",(0,-.038,s*1.221),(1.87,.219,.231),.028)
            box("ink",(s*.867,-.038,0),(.161,.219,2.411),.021)
            box("sand",(s*.76,-.044,0),(.106,.184,2.218),.012)
            box("sand",(0,-.043,s*1.097),(1.571,.187,.136),.006)
            for i in range(8):
                z=-.936+.268*i
                box("frame",(s*.947,-.081,z),(.079,.267,.091))
                tube("iron",(s*.886,.051,z),(s*.886,.113,z),.039,n=6)
            for d in [-1,1]:
                tube("ink",(s*.491,-.23,.786*d),(s*.491,.106,.786*d),.069,n=12,bevel=.006)
        box("sand",(0,-.142,.0),(1.501,.039,2.188))
        for s in [-1,1]:
            pipe([(-.734,-.691,s*1.477),(-.731,.121,s*1.477),(-.57,.273,s*1.477),
                  (.598,.273,s*1.477),(.774,.091,s*1.477),(.772,-.689,s*1.477)],.038,"teal")
            for i in range(4):
                x=-.397+.27*i
                tube("zinc",(x,.283,s*1.436),(x,.233,s*1.356),.059,.031,n=9)
    # Protective rail, two flights of pipe, emergency trip lever.
    for d in [-1,1]:
        box("slate",(-3.895,.359,-9.622+2.351*d),(4.704,.357,.331))
        for y in [.691,1.094,1.459]:
            tube("iron",(-5.896,y,-9.622+2.351*d),(-1.517,y,-9.622+2.351*d),.034,n=9)
        for x in [-5.54,-3.85,-2.37,-1.53]:
            box("hazard",(x,.977,-9.622+2.351*d),(.077,1.01,.079))
    with assembly((-1.544,.189,-9.622),yaw=pi/2):
        box("frame",(0,.113,0),(4.928,.241,.278))
        for i in range(6):
            x=(i-2.5)*.933
            box("ink",(x,.657,0),(.076,1.302,.106))
            for y in [.387,.909]:
                box("hazard",(x,y,0),(.097,.166,.124))
        for y in [.622,1.246]:
            tube("frame",(-2.372,y,0),(2.372,y,0),.038,n=10)
        for i in range(34):
            tube("zinc",(-2.232+.136*i,.185,0),(-2.232+.136*i,.708,0),.011,n=6)
        for x in [-1.121,1.312]:
            box("teal",(x,.651,.023),(.513,.927,.351),.031)
            pressure_gauge(x,.921,.203,.139,-.438 if x>0 else 1.113)
            wheel_valve(x,.551,.287,.153)
        with assembly((.682,1.088,.281),tilt=.461):
            box("ink",(0,0,0),(.461,.366,.27),.021)
            box("hazard",(0,0,.125),(.379,.332,.061),.012)
            for x in [-.089,.089]:
                tube("iron",(x,0,.15),(x,.0,.187),.067,n=12)
                tube("redlight" if x>0 else "bottle",(x,.0,.177),(x,.0,.236),.049,n=16,bevel=.007)


def loading_end():
    # Annealing rack and plate shear against the other wall.
    with assembly((5.018,.199,-9.476),yaw=-pi/2):
        for z in [-.717,.717]:
            box("iron",(0,.224,z),(6.41,.269,.123))
            for i in range(6):
                box("ink",(-3.09+i*1.232,.121,z),(.224,.257,.217))
        for i in range(18):
            x=-2.987+i*.347
            tube("iron",(x,.483,-.89),(x,.483,.89),.167,n=14)
            tube("zinc",(x,.483,-.93),(x,.483,.938),.072,n=9)
        for x in [-1.914,1.984]:
            for i in range(5 if x<0 else 3):
                with assembly((x,.653+i*.146,.0),yaw=sin(11.1*i)*.022):
                    plate(["iron","frame","ink"][i%3],[(.0,.915,-.597,.597,.121),(.134,.853,-.556,.556,.147)],.009)
                    for k in [-1,1]:
                        box("oxide",(k*.486,.071,0),(.071,.144,1.232))
                    for a in [-1,1]:
                        for b in [-1,1]:
                            tube("ink",(.727*a,.122,b*.425),(.727*a,.139,b*.425),.054,n=9)
        for z in [-.866,.753]:
            box("frame",(0,1.621,z),(.666,3.256,.282))
            box("jade",(0,3.209,z),(.973,.919,.436),.013)
        for x in [-.269,.269]:
            tube("ink",(x,2.326,-1.052),(x,2.326,1.156),.073,n=8)
            tube("frame",(x,3.782,0),(x,4.169,0),.16,n=24)
            tube("zinc",(x,1.619,0),(x,3.254,0),.121,n=24)
            cable((x,4.104,.178),(x,3.116,1.207),-.49,.054,"ink")
        box("iron",(0,3.34,.0),(1.197,.951,1.937),.021)
        box("blue",(0,1.456,0),(.975,.48,1.498),.037)
        box("ink",(0,1.168,0),(.718,.124,1.199))
        for j in range(7):
            box("hazard",((j-3)*.145,1.462,.764),(.087,.336,.053),.003,roll=.312)
        pressure_gauge(.0,3.412,.992,.388,.377)
    # Dry charges wait against the rear wall on an insulated brick bed.
    for i in range(8):
        x= -4.32+i*.538
        h=.781+.293*cos(i*6.96)
        box("brick",(x,.291,-13.916),(.546,.354,.954))
        tube("iron",(x,.445,-13.916),(x,h+.445,-13.916),.226,.196,n=16,bevel=.009)
        tube("teal",(x,h+.434,-13.916),(x,h+.493,-13.916),.182,.08,n=15)
        for y in [.582,h+.301]:
            tube("oxide",(x,y,-13.916),(x,y+.059,-13.916),.238,n=16)
    for i in range(3):
        y=1.134+i*.351
        pipe([(5.92,y,-13.831),(5.136,y,-13.936),(1.042,y,-13.936),
              (.927,y+.341,-13.936),(.926,3.782,-13.916)],.081,"frame")
    for y in [.478,.741,1.054]:
        box("iron",(1.124,y,-13.313),(1.42,.177,1.121))
        for x in [.714,1.536]:
            box("boards",(x,y+.138,-13.323),(.142,.112,1.141))
    pipe([(-.312,.246,-5.733),(-.312,1.71,-5.733),(-.316,1.94,-5.213),(-.316,1.943,-4.597)],.064,"teal")


def pot():
    # Clay-lined tilting ladle, laid out around the two trunnion centres.
    with assembly((0,0,0),tilt=-pi/2):
        turned("frame",[(-.909,.109),(-.905,.729),(-.724,.815),(.471,.922),
            (.724,.962),(.798,.929),(.809,.841),(.717,.756),(-.721,.621),(-.754,.104)],38)
        turned("brick",[(-.706,.617),(.743,.799),(.838,.807),(.837,.741),(.739,.732),(-.639,.576)],43)
        for y,r in [(-.718,.822),(-.511,.838),(.006,.886),(.177,.912),(.517,.937),(.684,.962)]:
            turned("iron",[(y-.051,r-.061),(y-.051,r+.049),(y+.051,r+.049),(y+.051,r-.061)],41)
            for j in range(18):
                a=j*tau/18
                tube("zinc",(r*cos(a),r*sin(a),y),((r+.072)*cos(a),(r+.072)*sin(a),y),.032,n=6)
    for j in range(12):
        with assembly((0,0,0),yaw=j*pi/6):
            box("oxide",(0,-.119,.877),(.071,1.453,.097),tilt=.117)
    for s in [-1,1]:
        tube("ink",(0,0,0),(0,0,s*1.366),.17,n=20)
        tube("teal",(0,0,s*.806),(0,0,s*1.032),.379,n=26)
        box("iron",(1.092,.822,s*.164),(.567,.149,.083),.007,roll=-.137)
    box("frame",(1.122,.763,.0),(.609,.091,.431),.01,roll=-.174)
    save("ladle")


def plant():
    hood()
    trunnions()
    loading_end()
    save("foundry_works")
    pot()
    plate("iron",[(-.151,.691,-1.011,1.011,.134),(.0,.681,-1.005,1.005,.163)],.009)
    save("cast_armour")
