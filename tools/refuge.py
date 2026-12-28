"""Pressurised refuge and its battery compressor, fitted to a recess in the workings."""
from math import cos, pi, sin, tau

from architecture import cable, facade, pipe, transom
from fittings import anglepoise, bolts, pressure_gauge, ring, wheel_valve
from letterpress import frame, label, notice, page
from mesh_parts import assembly, beam, box, fabric, loft, panel, tube


def helmet(paint):
    bands=[]
    for y,r in [(0,.141),(.056,.137),(.096,.115),(.135,.082),(.157,.025)]:
        bands.append([(r*cos(i*tau/24),y,1.14*r*sin(i*tau/24)) for i in range(24)])
    loft(paint,bands,smooth=True)
    tube(paint,(0,-.011,.022),(0,.014,.022),.172,n=28,bevel=.006)
    box(paint,(0,.14,0),(.051,.029,.137),.006)
    box("ink",(0,.063,.141),(.071,.092,.058))
    tube("zinc",(0,.074,.156),(0,.074,.208),.043,n=16)
    tube("milk",(0,.074,.204),(0,.074,.216),.032,n=16)


def lock_door():
    # The door is parked on the right. The radial bars close against the
    # four lugs on the jamb, leaving a true walk-through threshold.
    with assembly((.898,0,2.222),yaw=-1.371):
        outline=[(.048,.16),(.178,.029),(1.827,.029),(1.967,.163),(1.967,2.064),(1.791,2.253),(.193,2.253),(.048,2.068)]
        panel("marine",outline,0,.123)
        for x in [.212,1.81]:
            box("frame",(x,1.144,.097),(.096,1.897,.086))
        for y in [.214,.683,1.424,2.037]:
            box("frame",(1.01,y,.089),(1.669,.091,.096))
        tube("iron",(1.011,1.766,-.146),(1.011,1.766,.114),.263,n=24)
        tube("glass",(1.011,1.766,-.157),(1.011,1.766,.132),.192,n=24)
        bolts(1.011,1.766,.121,.223,12)
        bolts(1.011,1.766,-.161,.223,12)
        for s in [-1,1]:
            with assembly((1.012,1.072,s*.191),yaw=pi if s<0 else 0):
                wheel_valve(0,0,.0,.274)
        for z in [.109,-.086]:
            for angle in [.24,1.162,pi+.24,pi+1.162]:
                beam("zinc",(0.987,1.071),(.985+.93*cos(angle),1.085+.94*sin(angle)),.048,.047,z)
        for y in [.313,1.131,1.945]:
            tube("iron",(0,y-.169,0),(0,y+.169,0),.082,n=12)


def shelter():
    box("frame",(0,.035,0),(8.598,.151,4.469))
    box("slate",(0,.114,0),(8.443,.042,4.211))
    with assembly((0,0,2.106)):
        facade(8.421,2.783,"teal",[(-2.573,2.16,1.116,2.146),(0,1.774,0,2.32),(2.567,1.84,1.117,2.147)],.132)
        for x,w in [(-2.573,2.156),(2.567,1.833)]:
            transom(x,1.627,.033,w,1.025,3,"ink","pane")
        for s in [-1,1]:
            box("iron",(.909*s,1.143,.049),(.116,2.36,.195))
            for y in [.336,2.107]:
                box("ochre",(.96*s,y,.194),(.18,.152,.13))
        box("stripe",(0,2.504,.08),(1.964,.14,.067))
        # Enamel first-aid cross, just above the supply hatch.
        box("milk",(-1.221,1.591,.039),(.487,.558,.062),.027)
        for w,h in [(.129,.434),(.398,.126)]:
            box("stripe",(-1.221,1.59,.081),(w,h,.026),.004)
        for z in [.792,1.134]:
            box("iron",(0,.014,z),(1.762,.04,.158))
    lock_door()
    for side in [-1,1]:
        box("marine",(4.191*side,1.401,0),(.134,2.722,4.204))
        beam("frame",(4.184*side,2.745),(3.827*side,3.099),4.318*.041,4.327,.0)
    box("marine",(0,1.381,-2.101),(8.465,2.797,.166))
    for j in range(11):
        x=(j-5)*.832
        box("frame",(x,2.841,0),(.16,.246,4.512))
        box("frame",(x,1.42,-1.975),(.132,2.749,.149))
        if abs(j-5) in (1,2,4,5):
            for k in [0,1,2]:
                box("iron",(x,.516+k*.258,2.16),(.101,.213,.107))
    box("roof",(0,2.947,0),(8.746,.171,4.731))
    for i in range(5):
        z=-1.896+i*.927
        tube("frame",(-4.399,3.111,z),(4.399,3.111,z),.089,n=12)
    for z in [-1.711,1.686]:
        box("ink",(0,2.584,z),(8.578,.221,.172))
    for x in [-2.698,0,2.646]:
        box("ink",(x,2.624,.172),(1.342,.093,.439))
        box("milk",(x,2.568,.172),(1.258,.037,.35))
    for i in range(3):
        x=3.559+i*.193
        pipe([(x,.0,2.741),(x,1.371,2.741),(x,1.675,2.459),(x,1.675,2.03)],.083,"rust" if i==0 else "iron")
    # Valve manifolds, oxygen bottles and a pressure regulator.
    with assembly((3.138,.146,-1.234),yaw=-.343):
        box("iron",(0,.166,0),(1.414,.274,.784))
        for i in range(4):
            x=.337*(i-1.5)
            tube("marine",(x,.237,0),(x,1.495,0),.144,n=16,bevel=.024)
            tube("milk",(x,1.312,0),(x,1.449,0),.15,n=16)
            tube("teal",(x,1.479,0),(x,1.592,0),.142,.068,n=16)
            tube("brass",(x,1.539,0),(x,1.791,0),.05,n=10)
            tube("frame",(x,1.779,0),(x,1.832,0),.084,n=10)
        box("iron",(0,.921,.184),(1.456,.089,.092))
        tube("brass",(-.65,1.718,.052),(.635,1.718,.052),.024,n=10)
        pressure_gauge(-.47,1.909,.063,.133,.716)
        wheel_valve(.394,1.741,.178,.117)
    with assembly((-3.587,.142,0),yaw=pi*.5):
        for i in range(4):
            x=(i-1.5)*.773
            box("teal",(x,1.02,0),(.751,2.013,.579))
            box("iron",(x,1.067,.274),(.68,1.882,.069))
            box("jade" if i%3 else "marine",(x,1.067,.313),(.666,1.843,.054))
            for j in range(6):
                box("ink",(x,1.518+.054*j,.352),(.431,.018,.026),.002)
            box("brass",(x+.218,.928,.364),(.039,.226,.079))
            box("paper",(x,1.351,.347),(.186,.063,.023),.002)
        box("zinc",(0,.409,.871),(3.579,.09,.38))
        for x in [-1.364,1.364]:
            box("frame",(x,.2,.871),(.109,.409,.363))
        with assembly((-1.397,.481,.865),yaw=.696):helmet("ochre")
    # One worker has left a coat, a lunch tin and the last shift ledger.
    with assembly((.0,.137,-1.261)):
        box("plank",(0,.833,0),(4.619,.103,1.006),.028)
        for s in [-1,1]:
            for z in [-.342,.342]:
                box("frame",(s*2.013,.387,z),(.12,.819,.12))
            box("timber",(2.018*s,.29,0),(.154,.112,.853))
        with assembly((1.827,.898,-.013),yaw=-.464):helmet("hazard")
        with assembly((-.23,.891,.122),tilt=-pi*.5,roll=-.079):
            box("book",(0,0,-.004),(.735,.52,.031))
            for sign in [-1,1]:
                with assembly((.178*sign,0,.018)):page(13,.339,.474,.023)
        for i,color in enumerate(["iron","jade","rust"]):
            tube(color,(-1.279,.889+i*.079,0),(-1.279,.962+i*.079,0),.119,n=24,bevel=.007)
        label(6,-1.279,.928,0,.122,.071,.036)
        anglepoise(-1.823,.889,.166,"marine")
        with assembly((.978,.956,.177),yaw=-.146):
            box("bottle",(0,0,0),(.296,.142,.224),.03)
            box("teal",(0,.083,0),(.307,.032,.242),.012)
            box("brass",(0,0,.116),(.059,.059,.024))
        for z in [-.259,.016]:
            tube("milk",(.545,.872,z),(.545,1.09,z),.075,n=16)
            tube("ink",(.545,1.092,z),(.545,1.096,z),.059,n=16)
    with assembly((1.116,0,-1.893)):
        box("plank",(0,1.911,0),(1.447,1.062,.084))
        for i in range(6):
            x=(i-2.5)*.222
            for j in range(3):
                y=2.25-j*.328
                tube("iron",(x,y,0),(x,y,.115),.017,n=6)
                if i+j*6 in [1,4,6,15]:continue
                with assembly((x,y-.108,.077),roll=.112*sin(3*i+j)):
                    tube("brass",(0,0,0),(0,0,.023),.081,n=12)
                    box("ink",(0,.026,.022),(.044,.012,.006))
                    tube("brass",(0,.051,.001),(0,.149,.001),.018,n=6)
    with assembly((-1.863,1.91,-1.899),roll=.065):frame(9,.447)
    notice(4,-.998,1.887,-1.883,.589,-.067)
    # A folding cot along the short wall; uneven wool fabric drapes below its frame.
    for z in [-.363,1.641]:
        for x in [3.016,3.864]:
            tube("zinc",(x,.145,z),(x,.877,z),.029,n=10)
        box("timber",(3.44,.655,z),(.931,.234,.076))
    box("cloth",(3.448,.604,.648),(.914,.207,2.029),.074)
    box("milk",(3.464,.759,1.384),(.769,.152,.402),.091,roll=.057)
    def wool(u,v):
        t=max(0.,.227-u)
        return (2.975+max(0.,u-.227)*1.16-.079*sin(t*6.2),
                .741-1.417*t+.036*sin(21*v+1.23*u)+.013*sin(31*u+v*5.),
                -.372+v*1.349+.053*sin(7*u))
    fabric("quilt",27,25,wool,.019)


def battery():
    box("chipped",(0,.131,.04),(3.161,.345,1.428))
    for x in [-1.066,-.519,.028]:
        box("iron",(x,.744,0),(.513,.927,.865))
        box("ink",(x,1.238,0),(.546,.136,.909))
        for z in [-.218,.218]:
            tube("brass",(x,1.241,z),(x,1.403,z),.071,n=8)
        box("rust" if x<-.87 else "marine",(x,.779,.458),(.457,.766,.042))
        for j in range(9):
            box("ink",(x,.553+.047*j,.489),(.326,.016,.033),.002)
    for z in [-.21,.213]:
        cable((-1.061,1.378,z),(.021,1.367,z),-.086,.035,"stripe" if z>0 else "ink")
    box("iron",(.929,1.083,-.102),(1.104,1.618,.663))
    box("teal",(.929,1.122,.247),(1.017,1.492,.091))
    for x in [.713,1.159]:
        pressure_gauge(x,1.519,.431,.142,.44 if x<1 else -1.127)
    for j in range(4):
        x=.584+j*.226
        tube("ink",(x,.798,.273),(x,.798,.362),.079,n=10)
        tube("redlight" if j==0 else "jade",(x,.798,.366),(x,.798,.411),.057,n=10)
    for x in [-1.36,1.51]:
        tube("zinc",(x,.089,-.441),(x,2.122,-.441),.051,n=10)
    tube("frame",(-1.36,2.115,-.441),(1.51,2.115,-.441),.063,n=10)
    box("light",(0,2.041,-.416),(.694,.087,.144))


def compressor():
    """A propeller-driven air trunk. Looking at the flange along -Z."""
    tube("ink",(0,1.937,-3.182),(0,1.937,-.297),1.596,n=48)
    for z in [-2.611,-1.816,-1.067,-.432]:
        tube("marine",(0,1.937,z-.172),(0,1.937,z),1.651,n=42)
    ring(0,1.937,.09,1.526,.116,"oxide")
    ring(0,1.937,-.128,1.536,.144,"frame")
    bolts(0,1.937,.154,1.538,24,.048,.062)
    for s in [-1,1]:
        box("slab",(s*.98,.323,-1.329),(1.088,.756,3.436))
        box("frame",(s*.987,.789,-1.419),(.977,.467,3.171))
        for z in [-2.399,-.711]:
            girder_x=s*1.826
            box("frame",(girder_x,1.816,z),(.193,3.582,.21))
            beam("teal",(girder_x,2.397),(1.233*s,3.611),.131,.187,z)
        tube("iron",(s*1.802,3.657,-2.538),(s*1.802,3.657,-.48),.133,n=10)
    box("iron",(0,3.699,-.533),(4.427,.197,.456))
    # Round safety screen, with straight spokes only in the fixed part.
    for radius in [.481,.721,.967,1.213,1.441]:
        ring(0,1.937,.342,radius,.023,"iron")
    for i in range(8):
        box("iron",(0,1.937,.349),(.037,3.107,.057),.003,roll=pi*i/8)
    tube("oxide",(0,1.937,.317),(0,1.937,.409),.219,n=16)
    bolts(0,1.937,.399,.143,6)
    for i in range(3):
        x=-2.044-i*.216
        pipe([(x,.026,-.266),(x,2.195,-.266),(x,2.471,-.581),(x,2.471,-4.57)],.076,"rust" if i!=1 else "zinc")
    box("light",(1.64,3.532,-.394),(.771,.117,.316))


def blades():
    tube("frame",(0,0,-.286),(0,0,.213),.428,n=32)
    tube("teal",(0,0,.221),(0,0,.314),.395,.223,n=28)
    for i in range(8):
        with assembly((0,0,0),roll=i*pi/4):
            paths=[]
            for radius,angle,w in [(.317,.561,.122),(.846,.281,.292),(1.381,.122,.351)]:
                paths.append([(x*cos(angle)+z*sin(angle)-radius*.244,radius,z*cos(angle)-x*sin(angle))
                              for x,z in [(-w,-.027),(w,-.023),(w,.043),(-w,.037)]])
            loft("teal" if i!=3 else "oxide",paths,bevel=.009)


def electric_loco():
    # A narrow gauge battery locomotive, with the hood hinged up for repairs.
    for z in [-.981,.981]:
        tube("frame",(-.719,.326,z),(.719,.326,z),.089,n=12)
        for side in [-1,1]:
            tube("iron",(.318*side,.334,z),(.356*side,.334,z),.319,n=24)
            tube("frame",(.354*side,.334,z),(.468*side,.334,z),.277,n=24)
            tube("zinc",(.454*side,.334,z),(.512*side,.334,z),.181,n=18)
            tube("iron",(.45*side,.334,z),(.722*side,.334,z),.124,n=10)
            box("teal",(.653*side,.381,z),(.199,.392,.323))
            for j in range(5):
                box("iron",(.701*side,.363+.042*j,z),(.142,.026,.582-j*.056),.003)
    box("frame",(0,.681,0),(1.501,.239,3.554))
    for side in [-1,1]:
        box("ochre",(0,.564,1.727*side),(1.614,.393,.169))
        for j in range(4):
            box("ink",((j-1.5)*.355,.568,1.819*side),(.167,.356,.038),.004,roll=.373)
        box("frame",(0,.376,1.869*side),(.543,.237,.26))
        tube("iron",(0,.299,1.813*side),(0,.518,1.813*side),.058,n=8)
        for z in [-1.347,-.431]:
            box("teal",(.656*side,1.198,z),(.092,.696,.894))
            for i in range(13):
                box("ink",(.706*side,1.207,z-.31+i*.052),(.033,.426,.024),.002)
        box("teal",(.626*side,1.128,1.206),(.177,.691,.639))
        for z in [.096,1.341]:
            tube("iron",(.674*side,1.368,z),(.674*side,2.023,z),.048,n=8)
        pipe([(.784*side,.659,.133),(.86*side,.227,.133),(.86*side,.227,.859),(.784*side,.659,.919)],.047)
    box("teal",(0,1.163,-1.667),(1.334,.736,.144))
    for i in range(16):
        box("iron",((i-7.5)*.069,1.166,-1.751),(.034,.54,.039),.002)
    for x in [-.444,.436]:
        tube("frame",(x,1.53,-1.578),(x,1.53,-1.884),.159,n=18)
        tube("milk",(x,1.53,-1.89),(x,1.53,-1.941),.122,n=20)
    # Alternating cells and the insulated cables in the opened compartment.
    for z in [-1.34,-.926,-.508]:
        for x in [-.384,0,.384]:
            box("ink",(x,1.13,z),(.362,.627,.386))
            tube("brass",(x,1.433,z),(x,1.519,z),.044,n=8)
            cable((x,1.491,z),(x,1.491,z+.414),-.073,.023,"stripe" if x==.384 else "ink")
    box("marine",(-.889,1.948,-.834),(1.076,.094,1.724),.019,roll=-1.053)
    for z in [-1.323,-.391]:
        tube("frame",(.553,1.491,z),(-1.014,2.178,z),.022,n=8)
    box("iron",(0,1.115,.084),(1.273,.716,.222))
    for x in [-.362,.362]:
        pressure_gauge(x,1.299,.298,.127,x*3.)
    wheel_valve(0,1.159,.433,.218)
    box("wine",(0,1.127,1.256),(.971,.16,.453),.058)
    box("wine",(0,1.411,1.496),(.989,.454,.126),.079)
    box("roof",(0,2.104,.799),(1.621,.136,1.899),.025,tilt=-.029)
    with assembly((-.271,1.223,1.286),yaw=-.377): helmet("hazard")


def bypass():
    # The spur branches from the gallery and runs the full length of
    # the charging road. The old locomotive is parked over its own rails.
    from math import atan2, hypot
    values=[(.0,-19.412),(.331,-21.127),(1.227,-23.224),(2.202,-25.318),(2.888,-27.371),(3.223,-29.418),(3.279,-31.67),(3.279,-37.64),(3.279,-41.826)]
    for (x,z),(xx,zz) in zip(values,values[1:]):
        length=hypot(xx-x,zz-z)
        with assembly(((xx+x)*.5,0,(zz+z)*.5),yaw=atan2(x-xx,z-zz)):
            for sign in [-1,1]:
                box("iron",(sign*.392,.044,0),(.104,.067,length),.008)
            if x>.61:
                n=round(length/.591)
                for i in range(n):
                    box("timber",(0,-.017,length*((i+.5)/n-.5)),(1.447,.073,.169))
    for s in [-1,1]:
        with assembly((3.279+s*.398,.012,-41.536)):
            tube("frame",(0,0,-.631),(0,.681,0),.123,n=8)
            tube("iron",(0,0,.527),(0,.678,0),.089,n=8)
    box("oxide",(3.279,.74,-41.533),(1.984,.266,.237))
    for x in [2.911,3.642]:
        box("rubber",(x,.731,-41.361),(.334,.286,.112))
    for i in range(4):
        z=-28.733-i*1.884
        box("zinc",(5.177,.447,z),(.092,.903,.109))
        if i<3:cable((5.177,.831,z),(5.177,.831,z-1.884),.243,.037,"frame")
    for z in [-36.418,-30.471]:
        box("teal",(3.197,.463,z),(.363,.342,.372))
        box("frame",(3.197,.676,z),(.413,.109,.389))
        for x in [3.023,3.477]:
            tube("iron",(x,.311,z),(x,.166,z+.279),.067,n=10)
