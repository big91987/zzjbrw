"""The east battery was built into a cut for the old water main.

The local centre is the surviving turret. The western approach runs towards -Z
and turns southeast behind the concrete apron. All dimensions in metres.
"""
from math import pi, sin, cos, tau
from random import Random

from architecture import (cable, drain, facade, gooseneck, hoist, iron_door,
                          ladder, pipe, razor_wire, sandbags, searchlight, transom, veranda)
from mesh_parts import assembly, beam, box, loft, panel, plate, tube

rng=Random(9814)


def antenna():
    """Open lattice reflector on a gimballed turntable."""
    for h,r in [(0,1.52),(.13,1.26),(.36,.95),(.73,.71)]:
        tube("iron",(0,h,0),(0,h+.292,0),r,n=36,bevel=.016)
    for x in [-1.17,1.17]:
        beam("frame",(x*.46,.45),(x,1.32),.23,.257,0)
        beam("frame",(x,1.22),(x,3.12),.22,.238,0)
        box("frame",(x,1.19,0),(.207,.234,1.756))
        for z in [-1,1]:
            tube("rust",(x,1.19,z*.849),(x,2.84,0),.075,n=8)
    with assembly((0,3.129,0),tilt=-.23):
        tube("iron",(-1.43,0,0),(1.43,0,0),.212,n=24)
        box("marine",(0,0,-.473),(2.05,1.32,.831),.09)
        for k in range(9):
            box("ink",(0,.113*k-.48,-.912),(1.61,.065,.127),tilt=-.358)
        def dish(r,a):
            return (r*cos(a),r*sin(a),.208+.081*r*r)
        for i in range(18):
            a=tau*i/18
            for j in range(6):
                r=.42+j*.52
                tube("milk",dish(r,a),dish(r+.52,a),.061,n=7)
                tube("frame",dish(r+.52,a),dish(r+.52,a+tau/18),.048,n=6)
            tube("frame",(.45*cos(a),.45*sin(a),-.341),dish(3.54,a),.049,n=6)
            if i%6==0:
                tube("oxide",dish(2.5,a),(0,0,3.43),.072,n=8)
        for j in range(23):
            r=.47+j*.139
            for k in range(36):
                tube("zinc",dish(r,tau*k/36),dish(r,tau*(k+1)/36),.015,n=5)
        tube("frame",(0,0,-.76),(0,0,.518),.529,n=22)
        tube("milk",(0,0,3.61),(0,0,2.71),.138,.322,n=15)
        tube("ink",(0,0,2.717),(0,0,2.691),.264,n=18)
        cable((.21,0,.319),(.119,0,3.59),.389,.031)


def switchgear():
    """Instrument banks, handwheels and a dismantled receiver."""
    box("frame",(0,.43,0),(4.96,.82,.84),.049)
    box("jade",(0,.96,.22),(5,.37,.96),.038,tilt=.307)
    for i in range(5):
        with assembly((i-2,0,0)):
            box("iron",(0,.462,.434),(.91,.69,.088))
            box("brass",(.28,.52,.497),(.147,.044,.071))
            box("ink",(0,1.2,.089),(.896,.031,.491),tilt=.307)
            for x in [-.253,0,.253]:
                with assembly((x,1.258,.038),tilt=-1.262):
                    tube("zinc",(0,0,0),(0,0,.037),.109,n=12)
                    tube("paper",(0,0,.035),(0,0,.041),.092,n=16)
                    a=rng.uniform(-.99,1.01)
                    beam("ink",(0,-.026),(.083*sin(a),.068*cos(a)),.008,.007,.044)
                tube("rubber",(x,1.07,.569),(x,1.142,.603),.042,n=10)
            for j in range(6):
                tube("ochre" if j%4 else "redlight",(-.352+.139*j,1.06,.458),(-.352+.139*j,1.161,.498),.023,n=6)
    for x in [-1.667,1.667]:
        box("jade",(x,1.801,-.315),(1.113,1.789,.386))
        for h in [1.61,2.25]:
            box("ink",(x,h,-.104),(.87,.535,.061))
            box("glasslit",(x,h,-.053),(.687,.4,.081),.034)
        for dx in [-.419,.419]:
            pipe([(x+dx,2.648,-.368),(x+dx,2.924,-.368),(x+dx,3.12,-.609)],.037,"zinc")


def battery():
    # Hardened lower room, walk-in door under the projecting firing slit.
    with assembly((-16.1,0,2.25)):
        box("slab",(0,-.432,0),(16.61,1.09,15.92),.065)
        box("cement",(0,2.155,-7.38),(15.98,4.89,.84))
        for s in [-1,1]:
            box("cement",(s*7.413,2.285,0),(.867,4.66,14.97))
            for x in [-5.7,-2.33,2.25,5.85]:
                box("iron",(x,3.792,s*6.617),(.134,.437,.29))
                beam("frame",(x,3.76),(x,4.515),.195,.245,s*6.617)
        with assembly((0,0,7.43)):
            facade(15.637,4.56,"chipped",[(-3.91,5.27,1.45,2.269),(2.98,2.08,0,2.931)],.671)
            transom(-3.91,1.863,.014,5.26,.81,6,"iron","pane")
            box("frame",(-3.91,2.435,.22),(5.9,.27,.865),.021,tilt=.11)
            for s in [-1,1]:
                box("iron",(2.98+s*1.083,1.49,.082),(.156,3.02,.363))
            box("iron",(2.98,3.022,.08),(2.483,.218,.37))
            with assembly((4.113,0,.196),yaw=.237):
                iron_door(1.02,0,2.031,2.934,"teal")
            gooseneck(2.98,3.45,.13)
            for x in [.316,6.88,-7.247]:
                with assembly((x,0,.103),yaw=pi*.5):
                    panel("cement",[(-1.39,-1.3),(-1.16,.951),(-.44,4.552),(.532,4.552),(.518,-1.3)],0,.852)
                box("oxide",(x,1.727,.989),(.87,.284,.117),tilt=-.2)
        with assembly((-.024,0,0)):
            plate("chipped",[(4.35,8.831,-7.871,8.635,1.71),(5.23,8.88,-7.952,8.736,1.72),
                (6.84,7.982,-7.112,7.807,1.49)],.071)
            plate("cement",[(6.819,7.838,-7.024,7.763,1.481),(7.161,7.834,-7.026,7.765,1.48)],.039)
        for x in [-5.95,-1.464,1.455,5.91]:
            box("frame",(x,4.278,0),(.171,.307,14.272))
            pipe([(x,4.056,6.75),(x,4.056,-6.677),(x,3.711,-6.803),(x,0,-6.803)],.077,"rust")
            for z in [-3.54,3.8]:
                box("light",(x,4.023,z),(.19,.061,1.381))
        for dx in [-5.7,5.7]:
            box("chipped",(dx,2.132,-1.679),(.717,4.52,.63))
        with assembly((2.877,.098,-6.265)):
            switchgear()
        for j in range(5):
            x=-5.905+1.109*j
            box("marine",(x,1.56,-6.532),(.99,2.988,.68),.044)
            for i in range(5):
                box("iron",(x,2.833-.13*i,-6.168),(.815,.07,.105),tilt=-.21)
            box("zinc",(x+.362,1.06,-6.098),(.058,.31,.079))
            for i in range(3):
                tube("hazard" if i else "ink",(x+.165*i-.2,1.89,-6.23),(x+.165*i-.2,1.89,-6.14),.052,n=10)
        with assembly((-4.22,.115,6.264)):
            sandbags(6,5)
        for z in [-4.19,2.64,3.99]:
            with assembly((-6.726,.106,z),yaw=pi*.5):
                pipe([(-.462,0,0),(-.462,2.615,0),(0,3.14,0),(.46,2.619,0),(.46,0,0)],.117)
                tube("iron",(.46,1.29,0),(.46,1.29,.446),.072)
                for i in range(12):
                    a=tau*i/12
                    b=a+pi/6
                    tube("oxide",(.46+.261*cos(a),1.29+.261*sin(a),.432),(.46+.261*cos(b),1.29+.261*sin(b),.432),.026,n=6)
                    if i%3==0:
                        tube("oxide",(.46,1.29,.432),(.46+.261*cos(a),1.29+.261*sin(a),.432),.027,n=6)
        # Stepped blast-proof observation gallery with a continuous shadow line.
        with assembly((-1.41,7.13,-.92)):
            for y0,y1,w,z,back,finish in [(0,1.67,5.386,-5.89,5.608,"cement"),(1.652,2.98,4.796,-5.53,4.911,"ink"),
                                        (2.97,3.491,5.86,-6.12,5.989,"chipped"),(3.477,4.52,5.817,-6.142,5.941,"cement")]:
                plate(finish,[(y0,w,z,back,1.166),(y1,w-.27,z+.292,back-.296,1.156)],.036)
            for s in [-1,1]:
                with assembly((0,2.279,4.97 if s>0 else -5.55),yaw=0 if s>0 else pi):
                    transom(0,0,0,7.16,1.149,8,"frame")
                    for i in range(4):
                        box("iron",(-2.718+i*1.827,.698,.469),(1.808,.13,1.339),tilt=.148)
                with assembly((s*4.788,2.266,-.31),yaw=s*pi*.5):
                    transom(0,0,0,7.726,1.16,7,"frame")
            tube("cement",(0,4.379,0),(0,5.271,0),2.478,2.104,n=32,bevel=.045)
            tube("oxide",(0,5.221,0),(0,5.496,0),1.993,n=32,bevel=.045)
            veranda(-4.677,4.677,4.531,5.14)
            for x in [-4.893,4.657]:
                searchlight(x,4.525,4.29)
        drain(-7.451,6.572,7.872,"frame",-.1)
        veranda(-6.645,6.433,7.177,7.453)
        with assembly((7.964,0,1.857),yaw=pi*.5):
            ladder(7.78)
        with assembly((-2.121,7.16,6.843)):
            sandbags(9,3)
        # Faded hazard chevrons on the corner of the casting, not billboard decals.
        for j in range(5):
            box("oxide",(-5.36+1.069*j,4.95,8.729),(.432,.805,.055),.002,roll=-.476)
        for x in [-8.846,-9.141]:
            pipe([(x,7.4,6.117),(x,3.131,6.117),(x,2.612,6.824),(x,2.612,10.39),(x,-1,10.39)],.132)
        # Four air intakes on the ridge-facing side, divided at different heights.
        for i in range(4):
            with assembly((i*3.556-5.361,0,-8.067),yaw=pi):
                box("iron",(0,2.28,0),(3.127,3.616,.836))
                for j in range(12):
                    box("marine",(0,.669+.291*j,.48),(3.023,.273,.152),tilt=-.637)


def fractured_wall():
    # Heavy blast wing opened up by a hit. Real thickness and projecting steel.
    edge=[(-6.4,6.27),(-4.26,6.24),(-4.2,5.19),(-3.36,4.99),(-3.06,4.298),(-2.568,4.643),
          (-2.18,2.706),(-1.31,2.86),(-.759,1.693),(-.198,2.12),(.832,.97),(1.67,.694),(2.571,1.242),
          (2.813,2.921),(3.963,3.45),(4.129,2.82),(4.779,4.52),(6.15,4.56)]
    for (x,y),(u,v) in zip(edge,edge[1:]):
        panel("chipped",[(x,-1.97),(u,-1.97),(u,v),(x,y)],0,.91)
        beam("spall",(x,y),(u,v),.107,.954,0)
        if abs(x)<4:
            w=rng.uniform(-.42,.42)
            pipe([(x,y-.376,w),(x-.116,y+.831,w+.107),(x+rng.uniform(-.8,.8),y+1.55,w+.19)],.027,"rebar")
    for i in range(28):
        w=rng.uniform(.149,.755)
        with assembly((rng.uniform(-3.5,4.71),.004,rng.uniform(.55,3.06)),
                      rng.random()*tau,rng.uniform(-.36,.341),rng.uniform(-.25,.22)):
            plate("spall" if i%3 else "chipped",[(-.213,w,-w*.496,w*.46,w*.24),(.45*w,w*.717,-w*.347,w*.411,w*.143)],0)


def machine_bay():
    """Armoured generator hall protecting the right (inside) toe of the ridge."""
    with assembly((17.093,0,8.94)):
        box("slab",(0,-.749,-.086),(16.677,1.779,12.97),.037)
        box("cement",(0,2.61,-5.665),(15.912,5.897,.71))
        for s in [-1,1]:
            with assembly((s*6.672,0,.091)):
                plate("cement",[(-1.168,1.512,-6.18,6.74,.884),(3.306,1.377,-6.03,6.616,.772),
                     (5.264,1.194,-5.919,5.558,.617)],.046)
                box("oxide",(0,2.17,6.703),(1.381,.611,.076),.014,tilt=-.025)
                for z in [-3.98,.298,4.513]:
                    box("rust",(0,2.652,z),(3.077,5.463,.271))
        plate("chipped",[(5.14,8.377,-6.417,6.41,.872),(6.11,8.541,-6.452,6.473,.822),
                         (6.81,8.036,-5.99,5.788,.824)],.053)
        with assembly((0,5.03,4.379)):
            box("iron",(0,0,0),(11.51,.49,.296))
            box("oxide",(0,-.156,0),(11.32,.092,.538))
            hoist(1.03,-.238,0,1.36)
        for x in [-3.48,.15,3.69]:
            with assembly((x,.13,-1.946)):
                box("chipped",(0,.327,0),(3.126,.614,5.81),.03)
                tube("marine",(0,1.975,-2.611),(0,1.975,2.76),1.226,n=32,bevel=.09)
                for z in [-2.4,-1.58,1.22,2.391]:
                    tube("iron",(0,1.975,z),(0,1.975,z+.186),1.297,n=26)
                for z in [2.763,2.91,3.16]:
                    tube("oxide",(0,1.975,z),(0,1.975,z+.151),.942-(z-2.749)*1.101,n=24)
                for i in range(14):
                    a=i*tau/14
                    tube("iron",(.76*sin(a),1.975+.76*cos(a),2.922),(.76*sin(a),1.975+.76*cos(a),3.041),.064,n=6)
                pipe([(0,1.975,3.114),(0,1.975,3.794),(.653,1.977,4.639),(.653,.149,4.639)],.237,"hazard")
                pipe([(0,3,-1.389),(0,4.121,-1.389),(.62,4.68,-1.389),(.62,7.39,-1.389)],.338)
        # Circular exhaust shafts, cowls and external cooling lines.
        for dx,high in [(4.01,4.07),(.582,3.73),(-2.987,2.541)]:
            z=-3.337
            tube("cement",(dx,6.52,z),(dx,7.501,z),1.251,1.006,n=21)
            tube("frame",(dx,7.406,z),(dx,6.677+high,z),.874,.68,n=21)
            for y in [6.479+high,6.232+high]:
                tube("rust",(dx,y,z),(dx,y+.127,z),.76,n=18)
            tube("ink",(dx,6.665+high,z),(dx,6.696+high,z),.574,n=20)
        with assembly((.952,6.81,5.03)):
            sandbags(11,4)
            razor_wire(10)
        veranda(-6.749,6.749,6.813,-5.623)
        for x in [-5.322,5.322]:
            searchlight(x,6.828,4.643)
            box("ink",(x,4.691,5.633),(.512,.213,.511))
            tube("light",(x,4.672,5.674),(x,4.564,5.674),.144,.248)
        for y in [.31,.59]:
            pipe([(-5.199,y,3.81),(-3.831,y,4.33),(4.13,y,4.33),(5.167,y,3.877)],.128,"rust")
        with assembly((5.7,0,7.284),yaw=.934):
            fractured_wall()


def crossing():
    # Unequal tower heights. Maintenance footway crosses *above* the artillery.
    for x in [-9.45,9.45]:
        foot=6.37
        for z in [4.211,6.36]:
            box("frame",(x,10.288,z),(.54,7.921,.473))
            box("rust",(x,7.294,z),(.887,1.239,.936),.039)
            beam("frame",(x,9.46),(x*.678,12.14),.313,.29,z)
            tube("redlight",(x,14.14,z),(x,14.761,z),.158,n=10)
        for i in range(4):
            for s in [-1,1]:
                tube("iron",(x,foot+1.862*i,5.286+s*1.102),(x,foot+1.862*(i+1),5.286-s*1.102),.087,n=8)
    for y in [11.951,14.248]:
        for z in [4.211,6.36]:
            box("oxide",(0,y,z),(19.726,.223,.319))
            box("frame",(0,y-.166,z),(19.741,.108,.44))
    for i in range(12):
        x=-9.45+1.575*i
        for z in [4.209,6.369]:
            beam("frame",(x,11.908),(x+1.575,14.251),.166,.17,z)
            if i%4 in [0,3]:
                beam("rust",(x,14.251),(x+1.575,11.908),.151,.166,z)
        box("iron",(x,11.926,5.258),(.146,.213,2.592))
    box("roof",(0,12.057,5.265),(19.46,.079,2.278))
    veranda(-10.04,10.04,12.064,6.731)
    for z in [4.671,5.487]:
        tube("marine",(-9.46,12.796,z),(9.475,12.796,z),.322,n=16)
        pipe([(-9.46,12.796,z),(-10.18,12.243,z),(-10.24,6.156,z)],.321,"marine")
        pipe([(9.461,12.796,z),(10.099,12.244,z),(10.099,6.413,z)],.319,"marine")
        for x in [-9.434,-6.336,-3.139,0,3.146,6.27,9.287]:
            tube("iron",(x-.109,12.796,z),(x+.109,12.796,z),.393,n=12)
    cable((-9.49,12.498,6.695),(9.48,12.503,6.724),2.213,.039)
    cable((-9.49,12.498,6.695),(9.48,12.503,6.724),1.517,.028)
    for x in [-3.481,4.168]:
        box("frame",(x,11.583,5.69),(.711,.417,.704))
        box("light",(x,11.502,6.052),(.647,.185,.059))


def emplacement():
    battery()
    machine_bay()
    crossing()
    with assembly((-24.887,0,12.081),yaw=.624):
        fractured_wall()
    for x,z,yaw in [(-9.949,17.895,.194),(12.996,19.592,-.348)]:
        with assembly((x,.024,z),yaw=yaw):
            sandbags(8,5)
            with assembly((0,1.267,0)):
                razor_wire(6.313)
            for dx in [-2.99,2.99]:
                box("frame",(dx,.524,-.211),(.123,2.142,.157),roll=.126)
    # The road conceals the loading pit. Bolted radial seams survive the gun.
    for k in range(28):
        def sector(r,t):
            a=(k+t)*tau/28
            return (r*cos(a),r*sin(a))
        with assembly((0,.038,0),tilt=pi*.5):
            panel("chipped" if not k%3 else "slab",[sector(2.04,.006),sector(7.46,.006),
                         sector(7.46,.994),sector(2.04,.994)],0,.081)
            panel("iron",[sector(6.71,.003),sector(7.034,.003),sector(7.034,.997),sector(6.71,.997)],-.051,.029)
            x,y=sector(6.882,.5)
            tube("frame",(x,y,-.067),(x,y,-.104),.082,n=6)
    tube("ink",(0,-.13,0),(0,.087,0),2.081,n=32)
