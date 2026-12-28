"""Lado's locomotive shed. Brick headwalls, clear fanlights and a paint loft."""
from math import cos, pi, sin, sqrt, tau

from architecture import aerial, cable, drain, facade, gooseneck, pipe, steps, transom, veranda
from fittings import bolts
from mesh_parts import assembly, beam, box, panel, tube, turned
from town_materials import save

WING=(8.691,0,-1.112)
LOFT=3.307


def headwall(front):
    # Individual voussoirs and staggered joints follow the same ellipse
    # as the roof trusses. The central drum ventilates the repair lane.
    def arch(angle, extra=0.):
        return ((7.001+extra)*cos(angle),3.306+(3.659+extra)*sin(angle))
    for i in range(38):
        a,b=pi*(i+.009)/38,pi*(i+.991)/38
        lip=.12 if i%6==0 else .0
        panel("chipped" if i%6==0 else "brick",[arch(a,-.32),arch(b,-.32),arch(b,.253+lip),arch(a,.253+lip)],.28,.668+lip)
        beam("slab",arch(a,.196),arch(b,.196),.148,.397,.595)
        beam("iron",arch(a,-.299),arch(b,-.299),.079,.158,.631)
    for sign in [-1,1]:
        x=6.778*sign
        box("brick",(x,1.731,.248),(.823,3.437,.821),.03)
        for y,w,h in [(0.294,1.014,.673),(.666,1.061,.138),(2.991,.886,.116),(3.233,1.04,.323)]:
            box("chipped",(x,y,.264),(w,h,w),.029)
        if front:
            box("slab",(sign*5.047,3.276,.412),(3.351,.241,.676),.015)
            # Dutch bond with clipped stone quoins on the rolling shutters.
            for j in range(12):
                x=(3.937+.039*(j%2))*sign
                box("brick" if j%4 else "chipped",(x,.126+.252*j,.329),
                    (.414+.079*(j%2),.247,.518),.005)
            with assembly((sign*6.397,0,.608)):drain(0,3.425,.163)
            for k in range(16):
                y=.206+.112*k
                box("marine",(sign*5.263,y,.403),(2.219,.121,.176),.005,tilt=.162)
            for y in [.395,1.719]:
                box("milk",(sign*5.263,y,.529),(2.242,.086,.047))
            transom(sign*5.253,2.442,.406,2.195,1.028,5,"iron","glass")
            for j in [-1,0,1]:
                box("frame",(sign*5.247,2.442+.196*j,.56),(2.28,.031,.032),0)
            box("chipped",(sign*5.251,1.871,.477),(2.241,.111,.347))
        # Glazed triangular spandrels. No solid sheet behind the glass.
        for k in range(7):
            x0=1.166+k*.793
            x1=x0+.793
            def line(x):return 3.314+3.369*sqrt(max(0.,1.-(x/6.82)**2))
            outline=[(sign*x0,3.459),(sign*x1,3.459),(sign*x1,line(x1)),(sign*x0,line(x0))]
            panel("pane",outline,.216,.024)
            box("iron",(sign*x0,(line(x0)+3.34)*.5,.23),(.093,line(x0)-3.34,.241))
            for dy in [.52,1.089,1.71,2.287,2.833]:
                if dy>line(x0)-3.392:break
                fin=min(x1,6.83*sqrt(1.-((dy+.056)/3.369)**2))
                beam("iron",(sign*x0,3.37+dy),(sign*fin,3.37+dy),.044,.157,.23)
        beam("teal",(sign*2.017,3.441),(sign*5.606,5.252),.113,.142,.381)
        for k in range(7):
            tube("zinc",(sign*(2.092+k*.553),3.479+.279*k,.447),
                 (sign*(2.092+k*.553),3.479+.279*k,.479),.027,n=7)
    box("iron",(0,3.355,.233),(13.56,.234,.39))
    if front:
        with assembly((0,5.16,.291)):
            # Close the corners of the fan frame without filling its aperture.
            for i in range(32):
                def corner(j,edge):
                    a=tau*j/32
                    r=(1.193/max(abs(cos(a)),abs(sin(a)))) if edge else 1.065
                    return (cos(a)*r,sin(a)*r)
                panel("teal",[corner(i,0),corner(i,1),corner(i+1,1),corner(i+1,0)],.0,.31)
            turned("iron",[(-.316,1.044),(-.276,1.121),(.338,1.136),(.417,1.061),(.37,1.006),(-.286,1.006)],64)
            turned("brass",[(.36,1.081),(.391,1.102),(.429,1.071),(.418,1.035)],64)
            bolts(0,0,.407,1.066,18,.028,.047)
            for i in range(-6,7):
                x=i*.145
                w=sqrt(1.-x*x)
                tube("iron",(x,-w,.293),(x,w,.293),.012,n=8)
            for i in range(3):
                a=tau*i/3+pi*.5
                tube("iron",(0,0,-.245),(cos(a),sin(a),-.245),.056,n=10)
            tube("marine",(0,0,-.43),(0,0,-.084),.287,.184,n=24)
        for y,h in [(3.732,.517),(6.502,.299)]:
            box("brick",(0,y,.336),(2.339,h,.383))
            box("chipped",(0,y-h*.5,.416),(2.404,.113,.447))
    else:
        transom(0,5.053,.24,2.422,3.185,4,"iron","pane")
        for i in range(4):
            box("iron",(0,3.974+i*.626,.296),(2.477,.055,.173))
    if front:
        # A narrow boarded canopy throws a shadow across the roller drum.
        for i in range(18):
            box("roof",((i-8.5)*.467,3.974,1.108),(.466,.077,1.216),.006,tilt=.097)
            box("iron",((i-8.98)*.467,4.003,1.108),(.042,.114,1.222),.004,tilt=.097)
        box("frame",(0,3.897,1.695),(8.52,.172,.139))
        for x in [-3.714,-1.22,1.22,3.714]:
            tube("iron",(x,3.93,1.621),(x,4.762,.331),.022,n=10)
            box("brass",(x,4.771,.339),(.128,.287,.1))
            if abs(x)<3:box("light",(x,3.868,1.217),(1.216,.074,.126))


def extractor():
    for j in range(7):
        with assembly((0,0,0),roll=tau*j/7):
            with assembly((0,.188,0),yaw=.426):
                panel("zinc",[(-.091,-.066),(.061,-.074),(.227,.514),(.196,.685),(.112,.734),
                              (-.094,.781),(-.219,.684),(-.186,.326)],0,.042)
                tube("frame",(0,-.066,.021),(-.024,.661,.04),.037,.009,n=8)
    tube("iron",(0,0,-.143),(0,0,.109),.241,n=31,bevel=.019)
    tube("rust",(0,0,.104),(0,0,.174),.193,.157,n=31)
    bolts(0,0,.166,.112,6,.023,.036)
    save("extractor")


def roof():
    # The ridge monitor lifts out of the main barrel. Side doors have
    # their own counterweights and a raised flashing along each seam.
    for i in range(24):
        a,b=pi*i/24,pi*(i+1)/24
        u,v=(7.14*cos(a),3.189+3.91*sin(a)),(7.14*cos(b),3.189+3.91*sin(b))
        if i<10 or i>=14:beam("roof",u,v,.145,12.391,0)
        else:
            for z in [-5.472,5.472]:
                beam("roof",u,v,.145,1.445,z)
        for z in [-5.886,-3,0,3,5.886]:
            beam("iron",u,v,.291,.142,z)
        if i<10 or i>=14:
            for j in range(9):
                beam("frame",u,v,.228,.073,(j-4)*1.494)
    for s in [-1,1]:
        z=s*4.823
        box("brick",(0,7.442,z),(3.654,1.134,.246))
        panel("slab",[(-1.926,7.949),(0,8.637),(1.926,7.949)],z,.28)
        transom(0,7.489,z+.142*s,2.331,.66,5,"frame","glass")
        x=s*1.844
        with assembly((x,7.478,0),yaw=s*pi/2):
            transom(0,0,0,9.611,1.146,15,"iron","pane")
            for j in range(3):
                box("teal",(0,.299-j*.301,.197),(9.631,.086,.453),tilt=.327)
            for d in [-4.81,-2.401,0,2.401,4.81]:
                box("iron",(d,0,.0),(.134,1.264,.329))
        beam("roof",(0,8.662),(s*2.299,7.932),.148,10.658,0)
        for j in range(13):
            beam("zinc",(0,8.662),(s*2.299,7.932),.178,.037,(j-6)*.879)
    for sign in [1,-1]:
        with assembly((0,0,sign*6.045),yaw=pi if sign<0 else 0):headwall(sign>0)


def wing():
    with assembly(WING):
        box("slab",(0,-.29,0),(3.822,.73,9.371))
        for y in [0,3.18,6.324]:
            box("cement",(0,y,0),(3.886,.254,9.619))
        # Narrow vehicle entrance for the old postal motorcycles.
        with assembly((0,.127,4.505)):
            facade(3.463,2.937,"brick",[(0,2.531,.0,2.531)])
            for s in [-1,1]:
                x=1.234*s
                box("frame",(x,1.276,.073),(.105,2.564,.197))
                box("teal",(x,1.269,.152),(.133,2.538,.084))
            for j in range(3):
                box("oxide",(0,2.567+j*.115,.18),(2.44,.118,.127),.0,tilt=.113)
            gooseneck(0,2.791,.116)
            box("cement",(0,-.117,.531),(2.74,.099,1.241),.014,tilt=.131)
            box("ink",(0,-.019,-1.61),(.494,.026,2.893),.002)
            for j in range(19):
                box("zinc",(0,-.003,-.245-j*.148),(.47,.023,.031),.0)
        with assembly((0,.127,-4.51),yaw=pi):
            facade(3.49,2.973,"brick",[(0,2.616,1.726,2.51)])
            transom(0,2.118,0,2.616,.791,6,"iron","pane")
            for j in range(3):
                box("jade",(0,1.862+j*.239,.114),(2.687,.037,.294),tilt=.372)
            drain(-1.554,6.618,.206)
            with assembly((0,LOFT-.127,.0)):
                facade(3.547,2.917,"brick",[(-.911,1.413,.863,2.516),(.91,1.41,.863,2.516)])
                for x in [-.91,.91]:
                    transom(x,1.696,0,1.426,1.668,2,"marine","pane")
                    box("chipped",(x,.813,.067),(1.578,.119,.4))
        with assembly((1.748,.127,0),yaw=pi*.5):
            facade(8.612,2.978,"brick",[(x,2.175,1.093,2.51) for x in [-2.898,0,2.898]])
            for x in [-2.898,0,2.898]:
                transom(x,1.805,0,2.204,1.427,4,"iron","pane")
                for k in range(9):
                    box("iron",(x+(k-4)*.236,1.794,.143),(.026,1.529,.047),0)
            with assembly((0,LOFT-.127,0)):
                facade(8.634,2.937,"slate",[(1.719,1.393,.0,2.378),(-2.011,3.394,.668,2.453)])
                transom(-2.011,1.561,0,3.412,1.799,6,"teal","pane")
                box("slab",(-2.011,.611,.058),(3.635,.164,.544))
                with assembly((1.026,0,.038),yaw=1.63):
                    box("oxide",(.669,1.172,0),(1.332,2.349,.092),.034)
                    box("glass",(.65,1.682,.048),(.821,.48,.042),.021)
                    box("ink",(.646,.433,.044),(1.028,.424,.051))
                    for j in [-1,1]:
                        tube("brass",(1.177,1.071,j*.047),(1.177,1.071,j*.114),.043,n=11)
                gooseneck(1.719,2.529,.193)
        with assembly((-1.676,LOFT,0.),yaw=-pi*.5):
            facade(8.742,2.897,"plaster",[(x,2.168,1.254,2.551) for x in [-2.651,0,2.651]])
            for x in [-2.651,0,2.651]:
                transom(x,1.893,0,2.19,1.325,3,"teal","pane")
            for z in [-3.739,-1.277,1.277,3.713]:
                box("frame",(z,1.471,0),(.137,2.931,.408))
        # Chamfered corner window and the shallow oriel over the motor door.
        with assembly((0,LOFT,4.141)):
            section=[(-1.787,-.116),(1.79,-.114),(1.79,.43),(.958,1.238),(-.958,1.238),(-1.787,.43)]
            for y,d in [(0,.16),(2.981,.191)]:
                with assembly((0,y-.081,0),tilt=pi/2):panel("chipped",section,0,d)
            for x,z,yaw,w in [(0,1.236,0,1.982),(-1.382,.827,-.771,1.204),(1.382,.827,.771,1.204)]:
                with assembly((x,0,z),yaw=yaw):
                    for y,h in [(.357,.714),(2.662,.463)]:
                        box("marine",(0,y,0),(w,h,.19))
                        box("brass",(0,.558 if y<1. else 2.563,.108),(w,.077,.037),.0)
                    transom(0,1.557,0,w,1.782,3,"iron","pane")
                    box("zinc",(0,.644,.084),(w+.019,.069,.391))
                    box("teal",(0,2.473,.183),(w+.079,.063,.636),tilt=.136)
            for s in [-1,1]:
                box("iron",(1.711*s,1.45,.233),(.152,2.934,.491))
        # The stringers sit clear of the motorcycle door and outside its sightline.
        with assembly((2.666,.008,4.181),yaw=pi/2):
            steps(5.14,LOFT-.008,1.608,18,"iron")
            box("iron",(6.014,LOFT-.073,0),(1.786,.146,1.842))
            veranda(5.138,6.912,LOFT,.849,"frame",1.04)
            with assembly((6.857,LOFT,0),yaw=pi/2):
                veranda(-.872,.879,0,0)
            for x in [2.569,5.135,6.813]:
                h=min(x/5.14,1.)*LOFT-.17
                for s in [-1,1]:
                    z=.724*s
                    box("slab",(x,.194,z),(.372,.481,.379))
                    box("iron",(x,h*.5,z),(.119,h,.142))
                    beam("frame",(x,h-.61),(x-.71,h-.465 if x<6.1 else h-.112),.102,.112,z)
                box("iron",(x,h,0),(.142,.138,1.607))
        for s in [-1,1]:
            x=s*1.724
            box("brick",(x,1.669,4.466),(.38,3.271,.451))
            for h in [.333,2.705,3.091]:
                box("slab",(x,h,4.515),(.473,.172,.576))
            box("brick",(x,3.213,-4.433),(.487,6.457,.414))
        for x in [-.564,.712]:
            for y,h,r in [(6.386,1.399,.469),(7.773,.139,.55),(8.04,.162,.49)]:
                tube("frame",(x,y,-2.791),(x,y+h,-2.791),r,n=18)
        for j in range(4):
            pipe([(1.471,6.431,1.837+.52*j),(.697,6.751,1.837+.52*j),(-2.36,6.746,1.837+.52*j),
                  (-2.797,6.116,1.837+.52*j),(-2.88,4.841,1.837+.52*j)],.141,"oxide" if j%2 else "zinc")
        with assembly((1.281,6.374,3.881),yaw=-.704):
            aerial(4.034)
