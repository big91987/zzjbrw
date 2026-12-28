"""Bobu's wells, spice sellers, rammed-earth windbreaks and mail yard."""
from itertools import pairwise
from math import pi,sin,cos,tau,atan2,hypot
from random import Random

from architecture import (aerial, arch, cable, drain, facade, gooseneck, iron_door,
                          pipe, shutter, transom, veranda)
from mesh_parts import assembly, beam, box, fabric, loft, panel, plate, tube
from streets import pavement

rng=Random(8361)


def turned(mat,rings,segments=18):
    loft(mat,[[(r*cos(tau*i/segments),h,r*sin(tau*i/segments)) for i in range(segments)] for h,r in rings],True)


def pitcher(mat,h,s=.919):
    # Handles are actual loops. Dark throat inside a rolled lip.
    turned(mat,[(h*y,s*h*r) for y,r in [(0,.209),(.053,.257),(.398,.361),(.587,.373),(.724,.306),(.862,.112),
                 (.957,.131),(.971,.169),(1,.164),(1,.113),(.907,.093)]])
    tube("ink",(0,.912*h,0),(0,.922*h,0),.097*h*s,n=15)
    for delta in [-1,1]:
        pipe([(h*s*delta*x,h*y,0) for x,y in [(.109,.879),(.231,.907),(.342,.822),(.367,.73),(.337,.619)]],.028*h,mat)
    for y,w,r in [(.256,.051,.333),(.303,.023,.354),(.517,.036,.381)]:
        tube("oxide" if mat in ["sand","canvas"] else "sand",(0,h*y,0),(0,h*(y+w),0),s*h*r,n=18)


def spice(food):
    # Woven split-reed basket, powder spilling over the cloth lining.
    turned("timber",[(0,.184),(.043,.208),(.35,.289),(.469,.313),(.486,.286),(.446,.257)])
    for k in range(7):
        h=.076+k*.061
        tube("boards",(0,h,0),(0,h+.015,0),.222+.237*h,n=21)
    for i in range(15):
        a=i*tau/15
        tube("curtain",(.21*sin(a),.017,.21*cos(a)),(.311*sin(a),.463,.311*cos(a)),.011,n=5)
    turned(food,[(.421,.275),(.472,.281),(.548,.162),(.609,.048),(.613,.007)],14)
    with assembly((.041,.521,-.093),yaw=-.387,roll=-.319):
        tube("boards",(0,.003,0),(0,.323,0),.019,.027,n=8)
        tube("brass",(0,.268,0),(0,.274,0),.027,n=9)


def fly(color,width,depth,drop):
    """Sag in both directions between ridge and four distinct tie points."""
    def surface(u,v):
        fold=.049*sin(9*pi*u+2*v)*sin(pi*u)
        return ((u-.5)*width, -drop*v-.348*sin(pi*v)-.267*sin(pi*u)+fold,v*depth+.03*sin(u*13.9))
    fabric(color,44,11,surface,.011)
    for u in [.08,.162,.838,.92]:
        fabric("canvas" if color!="canvas" else "wine",2,12,lambda i,j: tuple(
            axis+(0,.019,0)[k] for k,axis in enumerate(surface(u+.016*i,j))))
    for i in range(23):
        x,y,z=surface((i+.5)/23,1)
        tube("curtain",(x,y,z),(x+.021,y-.14-rng.uniform(0,.08),z+.029),.012,.025,n=6)
    for x in [-width*.5,width*.5]:
        tube("timber",(x,-4.346,depth),(x,.281-drop,depth),.078,n=10)
        tube("brass",(x,.137-drop,depth),(x,.325-drop,depth),.104,.044,n=12)
        cable((x,.047,0),(x,-drop+.03,depth),.343,.027,"curtain")


def souk():
    # The family loft and stock room use the line of the original clay windbreak.
    with assembly((0,0,-.82)):
        box("sand",(0,-.346,0),(12.926,.887,6.448),.161)
        with assembly((0,0,3.029)):
            facade(12.481,4.041,"clay",[(-3.926,3.474,1.151,2.859),(.115,2.288,0,3.182),(3.993,3.14,1.13,2.863)],.418)
            for x in [3.949,-3.899]:
                transom(x,2.008,-.081,3.293,1.713,5,"teal","pane")
                box("timber",(x,1.148,.185),(3.543,.176,.733))
            box("timber",(.123,3.28,.013),(2.599,.233,.948))
        for s in [-1,1]:
            box("sand",(s*6.07,1.937,-.116),(.451,4.268,5.79),.053)
            for y in [.47,3.534]:
                box("clay",(s*6.187,y,-.116),(.349,.322,5.881))
            for z in [-2.57,.17,2.45]:
                box("clay",(s*6.259,1.927,z),(.457,4.226,.438))
        box("clay",(0,1.93,-2.883),(12.579,4.328,.361),.07)
        box("sand",(0,4.081,0),(13.117,.29,6.544),.073)
        box("timber",(0,4.329,0),(12.857,.212,6.181))
        for k in range(15):
            x=(k-7)*.824
            tube("timber",(x,3.801,-3.318),(x,3.801,3.708),.127,n=9)
        # Rear wall cubbies. Stock is kept away from the hot shopfront.
        for j in range(3):
            x=-3.866+j*3.814
            for dx in [-1.773,1.773]:
                box("timber",(x+dx,1.422,-2.119),(.145,2.628,.736))
            for i in range(3):
                y=.447+i*.872
                box("boards",(x,y,-2.119),(3.71,.123,.709))
                for k in range(5):
                    if (j+k+i*4)%6==3: continue
                    with assembly((x-1.357+k*.68,y+.065,-2.043),yaw=rng.uniform(-.594,.66)):
                        pitcher(rng.choice(["clay","sand","marine","frame"]),rng.uniform(.456,.769))
        for z in [-1.567,.224,1.933]:
            for sign in [-1,1]:
                with assembly((sign*4.739,.096,z)):
                    for k in range(rng.randint(1,4)):
                        with assembly((0,k*.328,0),yaw=rng.uniform(-.065,.265)):
                            plate("canvas" if k%2 else "curtain",[(0,.41,-.172,.202,.112),(.154,.637,-.381,.344,.18),
                                (.263,.619,-.341,.316,.164),(.342,.393,-.203,.158,.063)],.017)
        for x in [-4.301,0,4.463]:
            pipe([(x,4.159,-2.241),(x,3.458,-2.241),(x,3.458,-.041),(x,2.927,-.041)],.022,"iron")
            tube("brass",(x,2.979,-.046),(x,2.877,-.046),.126,.271,n=18)
            tube("light",(x,2.869,-.046),(x,2.769,-.046),.139,.084,n=14)
        drain(6.364,4.23,3.391)
    for side in [-1,1]:
        with assembly((3.627*side,3.592,2.393)):
            fly("wine" if side>0 else "jade",4.831,3.199,.681)
        x=3.685*side
        box("plank",(x,.443,4.366),(3.781,.871,1.104))
        box("timber",(x,.934,4.366),(3.881,.109,1.221))
        for k in range(5):
            with assembly((x+(k-2)*.698,1.001,4.447),yaw=.24*sin(float(k))):
                if side>0: spice(["rust","ink","ochre","wine","sand"][k])
                else: pitcher(["marine","clay","sand","oxide","jade"][k],rng.uniform(.615,.943))
        for i in range(4):
            with assembly((x+.771*(i-1.48),.056,5.427),yaw=rng.random()-.5):
                if side<0: spice(["wine","ochre","oxide","jade"][i])
                else: pitcher(["clay","marine","curtain","sand"][i],rng.uniform(.598,1.087))
    for x in [-5.284,5.112]:
        with assembly((x,.091,6.483),yaw=.487):
            pitcher("marine" if x>0 else "oxide",1.079)
    cable((-6.051,3.317,5.592),(6.038,3.326,5.593),.573,.027)
    for n in range(13):
        xx=(n-6)*.86
        h=2.741+.573*(xx/6.04)**2
        tube("brass",(xx,h+.026,5.606),(xx,h-.14,5.606),.031,.12,n=10)
        tube("light",(xx,h-.14,5.606),(xx,h-.266,5.606),.091,.045,n=10)
    for x in [-1.32,1.32]:
        box("plank",(x,.523,-.312),(.153,.881,.746))
    box("timber",(0,.969,-.329),(3.109,.137,.981))
    box("jade",(0,.633,.053),(2.817,.585,.088))
    for k in range(3):
        with assembly(([-1.17,.68,1.18][k],1.041,-.348)):
            if k==1: pitcher("sand",.496)
            else: spice("wine" if k==0 else "ochre")
    # Balance and nested brass weights leave the counter and the view
    # across it clear in front of the broker.
    with assembly((.159,1.038,-.393),yaw=-.28):
        box("iron",(0,.026,.0),(.421,.052,.189),.012)
        turned("brass",[(.042,.061),(.061,.066),(.078,.031),(.114,.019),(.38,.013),(.4,.027),(.44,.006)])
        box("iron",(0,.387,0),(.506,.022,.025),.004,roll=.054)
        for side in [-1,1]:
            x=.234*side
            with assembly((x,.111+.013*side,0)):
                turned("brass",[(0,.021),(.01,.069),(.046,.116),(.054,.123),(.055,.112),(.033,.079),(.022,.02)])
                for j in range(3):
                    a=tau*j/3
                    tube("iron",(.116*cos(a),.05,.116*sin(a)),(0,.272,0),.0025,n=7)
        for j in range(4):
            with assembly((j*.053-.088,0,.176)):
                turned("brass",[(0,.018),(.007,.023),(.034,.022),(.04,.009),(.05,.013),(.055,.008)])
    pavement(12.351,2.214,4.839,9,"sand")


def archway():
    # Northwest trade gate. A service gallery carries the old main over the road.
    for s in [-1,1]:
        with assembly((s*6.746,0,0)):
            plate("clay",[(-2.717,2.132,-2.88,2.88,.551),(.779,2.081,-2.71,2.815,.533),
                          (6.74,1.909,-2.299,2.41,.417)],.071)
            for y,w,d,mat in [(.57,2.192,2.878,"sand"),(1.631,2.147,2.788,"oxide"),(5.712,2.041,2.522,"sand"),
                             (6.74,2.311,2.941,"sand"),(6.994,2.166,2.789,"clay")]:
                plate(mat,[(y,w,-d,d,.472),(y+.21,w,-d,d,.466)],.026)
            for a in (0,pi):
                with assembly((0,0,0),yaw=a):
                    transom(0,4.392,2.556,1.953,1.521,3,"frame")
                    for x in [-.82,.82]:
                        box("timber",(x,5.252,2.824),(.138,.141,.979))
                    box("timber",(0,5.303,2.844),(2.358,.126,1.004),tilt=.08)
                    gooseneck(0,6.056,2.652)
                    box("oxide",(0,2.376,2.791),(.946,.946,.077),roll=pi/4)
                    box("jade",(0,2.376,2.838),(.496,.496,.065),roll=pi/4)
            for k in range(5):
                tube("timber",(k*.771-1.521,6.534,-2.863),(k*.771-1.521,6.534,2.949),.137,n=10)
            if s<0:
                with assembly((0,7.194,0)):
                    box("sand",(0,1.664,0),(3.655,3.693,4.289),.082)
                    for a in (0,pi):
                        with assembly((0,0,0),yaw=a):
                            transom(0,1.871,2.157,2.942,1.697,4,"timber")
                            shutter(1.175,1.87,2.268,.643,1.677,"jade")
                    box("boards",(0,3.526,0),(4.277,.238,4.847))
                    tube("oxide",(0,3.576,0),(0,4.084,0),1.888,1.817,n=20)
                    tube("teal",(0,4.071,0),(0,4.86,0),1.814,1.493,n=20)
                    tube("teal",(0,4.821,0),(0,5.414,0),1.528,.649,n=20)
                    tube("brass",(0,5.39,0),(0,6.716,0),.383,.039,n=14)
            else:
                with assembly((0,7.136,0)):
                    veranda(-2.038,2.083,0,2.236,"timber")
                    for x in [-1.733,1.731]:
                        box("timber",(x,1.363,-2.085),(.133,3.006,.216))
                    with assembly((0,2.737,-2.084)):
                        fly("wine",3.431,4.316,.38)
                    with assembly((.353,.01,-.848),yaw=-.367):
                        aerial(5.347)
    for z in [-1.577,1.515]:
        arch(-4.866,4.869,4.43,2.201,7.135,z,.813)
        box("clay",(0,7.164,z),(10.256,.307,1.077))
        for k in range(5):
            box("jade",((k-2)*1.917,6.927,z),(.448,.448,.886),.014,roll=.784)
    for x in [-4.713,4.706]:
        box("sand",(x,2.112,0),(.459,4.889,3.964))
    for x in [-4.285,4.264]:
        with assembly((x,0,-.333),yaw=pi*.5):
            iron_door(0,0,3.743,4.105,"frame")
    for z in [-.806,.437]:
        tube("jade",(-5.51,7.069,z),(5.48,7.069,z),.351,n=14)
        for i in range(7):
            x=(i-3)*1.319
            tube("frame",(x,7.069,z),(x+.161,7.069,z),.401,n=12)
    for i in range(11):
        x=(i-5)*.873
        box("timber",(x,7.445,0),(.856,.119,4.473))
    for z in [-1.944,1.944]:
        veranda(-4.394,4.394,7.506,z,"frame")
    cable((-6.244,10.241,2.302),(6.72,9.052,2.111),1.156,.031)


def freight():
    # Wheeled cargo trailer, sacks, rolled bedding and rope lashings.
    box("frame",(0,.739,0),(5.932,.259,2.018),.047)
    for x in [-1.972,1.897]:
        tube("iron",(x,.566,-1.223),(x,.566,1.227),.088)
        for d in [-1,1]:
            with assembly((x,.555,d*1.123),yaw=pi if d<0 else 0):
                tube("rubber",(0,0,-.161),(0,0,.183),.581,n=24,bevel=.074)
                tube("oxide",(0,0,.143),(0,0,.209),.392,n=18,bevel=.028)
                tube("iron",(0,0,.207),(0,0,.248),.179,n=16,bevel=.019)
                for k in range(8):
                    a=tau*k/8
                    tube("zinc",(.139*cos(a),.139*sin(a),.23),(.139*cos(a),.139*sin(a),.262),.032,n=6)
    for d in [-1,1]:
        tube("frame",(2.684,.771,d*.803),(4.531,.574,0),.078,n=8)
        for j in range(3):
            box("boards",(0,1.13+j*.293,d*1.019),(5.934,.278,.12))
        for k in range(5):
            box("frame",(-2.833+1.396*k,1.345,d*1.091),(.13,1.123,.096))
    tube("zinc",(4.44,0,0),(4.44,.886,0),.066,n=10)
    box("frame",(4.44,.017,0),(.381,.11,.322))
    for s in [-1,1]:
        box("timber",(s*2.903,1.358,0),(.133,.932,1.968))
    for k in range(3):
        box("plank",(-1.876+1.869*k,1.522,0),(1.821,1.341,1.839))
        for i in range(2):
            x=-1.896+1.885*k
            y=2.557
            z=(i-.5)*.861
            tube("quilt" if k==1 else "curtain",(x-.872,y,z),(x+.862,y,z),.414,n=19,bevel=.049)
            for j in [-.541,.577]:
                tube("timber",(x+j,y,z),(x+j+.066,y,z),.436,n=18)
    def tarp(u,v):
        theta=v*pi
        return (-3.11+6.187*u,1.793+1.527*sin(theta)+.091*sin(u*39+theta)-.19*u,
                1.169*cos(theta)-.063*sin(u*14)*sin(theta))
    fabric("teal",36,24,tarp)
    for j in range(4):
        x=-2.741+1.84*j
        for s in [-1,1]:
            pipe([(x,.743,s*1.129),(x,1.943,s*1.241),(x+.071,2.873,s*.878),(x+.21,3.341-.063*j,0)],.041,"curtain")


def windbreak(nodes):
    """Buttressed segments are cut to the actual alignment of the alleys."""
    for k,(a,b) in enumerate(pairwise(nodes)):
        dx,dz=b[0]-a[0],b[1]-a[1]
        span=hypot(dx,dz)
        with assembly((a[0],0,a[1]),yaw=-atan2(dz,dx)):
            h=.5*(a[2]+b[2])
            panel("clay",[(0,-1.811),(span,-1.811),(span,b[2]),(0,a[2])],0,.697)
            beam("sand",(0,a[2]),(span,b[2]),.171,.817,0)
            box("sand",(span*.5,.422,0),(span,.259,.747))
            count=max(1,round(span/3.65))
            for i in range(count):
                x=i/count*span
                y=(1-i/count)*a[2]+i/count*b[2]
                with assembly((x,0,0)):
                    plate("sand",[(-1.878,.657,-.743,.754,.11),(y+.37,.448,-.51,.532,.081)],.018)
                    box("clay",(0,y+.407,0),(1.078,.168,1.158),.029)
            if k%2==0:
                for x in [span*.27,span*.64]:
                    box("timber",(x,h-.29,0),(.076,.081,1.175))
    x,z,h=nodes[-1]
    box("sand",(x,.5*h-.42,z),(1.044,h+1.722,1.058),.051)


def courtyard():
    # From the pass the road bends at the well. A broken aqueduct continues
    # southwest, above a tally yard with open storage and wrapped bales.
    with assembly((-18.713,0,-28.691),yaw=.544):
        archway()
    windbreak([(-27.384,-22.975,3.25),(-31.831,-17.713,3.09),(-34.792,-5.327,2.256),
               (-33.511,6.412,2.73),(-31.762,14.569,2.274),(-27.683,21.761,3.415),(-23.07,23.4,3.836)])
    windbreak([(-10.135,-32.811,3.62),(1.893,-32.883,3.417),(12.551,-30.198,2.54),
               (24.618,-26.412,1.997),(32.65,-15.267,2.364),(35.211,-4.387,2.139)])
    windbreak([(-11.562,28.033,3.631),(-5.031,32.561,2.461),(8.161,32.616,3.101),
               (21.488,25.834,2.036),(29.527,17.397,1.617),(34.213,9.648,2.01)])
    with assembly((-24.096,0,11.143),yaw=-1.946):
        freight()
    with assembly((-28.934,0,10.55),yaw=1.32):
        for i in range(4):
            x=(i-1.5)*1.843
            box("timber",(x,2.139,-.886),(.188,4.663,.187))
            box("boards",(x,.766,-.219),(1.721,1.643,1.746))
            for dx in [-.613,.616]:
                box("frame",(x+dx,.821,.688),(.077,1.68,.043))
            for j in range(3):
                tube("frame",(x+(.421 if j==1 else -.421),1.789+j*.426,.172),
                    (x+(.421 if j==1 else -.421),2.358+j*.418,.172),.297,n=15)
        box("timber",(0,4.057,-.841),(8.192,.239,.221))
        with assembly((0,4.081,-.833)):
            fly("canvas",7.926,3.258,1.17)
    # Truncated south arch, broken open above the convoy lane.
    with assembly((-17.202,0,24.828),yaw=-.371):
        for d in [-1,1]:
            with assembly((d*6.384,0,0),yaw=pi if d<0 else 0):
                plate("clay",[(-1.613,1.94,-2.289,2.216,.279),(.96,1.83,-2.147,2.111,.317),
                       (4.881,1.57,-1.86,1.924,.219)],.047)
                box("sand",(0,4.772,0),(3.617,.354,4.075))
                panel("sand",[(-1.681,4.791),(1.623,4.791),(1.57,6.73),(.878,6.95),
                        (.577,6.447),(-.314,6.383),(-1.641,6.87),(-2.343,6.46),(-1.83,5.73),(-2.51,5.67)],0,3.071)
                for i in range(5):
                    pipe([(-1.594,6.022,.624*i-1.21),(-2.613,6.011,.624*i-1.21),(-2.764-rng.random(),5.821-rng.random(),.543*i-1.21)],.026,"rebar")
                for side in [0,pi]:
                    with assembly((0,0,0),yaw=side):
                        box("jade",(0,2.713,2.082),(1.338,1.339,.143),roll=.784)
                        box("oxide",(0,2.713,2.176),(.756,.746,.119),roll=.784)
                        gooseneck(.02,4.171,2)
        cable((-5.628,6.737,.724),(5.83,6.915,.534),.578,.037)
    # Separate high cable for the cistern pumps. Wrapped insulators at the poles.
    poles=[(-20.564,-8.153,7.615),(-11.491,-6.765,7.352),(7.188,-5.617,6.513),(9.472,7.839,7.513),
           (9.126,20.861,7.319),(-9.511,24.156,7.162)]
    for x,z,h in poles:
        tube("timber",(x,-.536,z),(x,h+.18,z),.17,.092,n=11)
        box("timber",(x,h-.163,z),(1.389,.116,.139))
        for sign in [-1,1]:
            tube("jade",(x+.569*sign,h-.199,z),(x+.569*sign,h+.068,z),.082,n=10)
    for a,b in pairwise(poles):
        for s in [-1,1]:
            cable((a[0]+s*.569,a[2],a[1]),(b[0]+s*.569,b[2],b[1]),.514 if s>0 else .676,.022)
    # Windblown pennants above the drinking water collection point.
    for side in [-1,1]:
        x=-16.603+side*5.117
        box("timber",(x,2.611,-7.424),(.121,5.574,.124))
        tube("brass",(x,5.346,-7.424),(x,5.719,-7.424),.13,.032,n=10)
    cable((-21.72,5.283,-7.424),(-11.486,5.283,-7.424),.811,.026)
    for i in range(16):
        x=-21.302+i*.619
        y=4.482+.809*((x+16.603)/5.117)**2
        panel(["oxide","paper","teal"][i%3],[(x-.27,y),(x+.27,y),(x-.139,y-.666-.122*sin(i))],-7.424,.022)
