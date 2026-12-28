"""Lake-facing turbo-generator hall. Local west bay survived a roof collapse."""

from math import cos, pi, sin, tau
from random import Random

from architecture import cable, facade, hoist, pipe, steps, transom, veranda
from fittings import books, pressure_gauge, wheel_valve
from mesh_parts import assembly, beam, box, panel, tube
from residence import fracture, rubble

rng=Random(9120)
DECK=4.25


def turbine():
    # A dismantled steam turbine alongside the surviving generator. Split
    # casing, vanes, exposed coupling, cooling jackets and instrument console.
    box("chipped",(-2.121,.264,0),(16.94,.625,4.004))
    for z in [-1.379,1.379]:
        box("teal",(-2.214,.631,z),(16.648,.337,.459))
        for x in [-9.771,-7.141,-3.031,.137,4.683]:
            box("frame",(x,.827,z),(.777,.219,.892))
            for dx in [-.278,.278]:
                tube("zinc",(x+dx,.842,z),(x+dx,1.033,z),.093,n=6)
    with assembly((0,2.296,0)):
        tube("ink",(-9.875,0,0),(5.887,0,0),.441,n=24)
        tube("teal",(-8.642,0,0),(-3.416,0,0),1.594,n=36)
        tube("marine",(-3.559,0,0),(-2.712,0,0),1.585,1.041,n=36)
        tube("marine",(-9.471,0,0),(-8.59,0,0),1.118,1.569,n=36)
        for x in [-8.666,-7.873,-5.873,-4.019,-3.451]:
            tube("jade",(x,0,0),(x+.169,0,0),1.718,n=36,bevel=.027)
            for i in range(18):
                y,z=1.632*cos(i*tau/18),1.632*sin(i*tau/18)
                tube("zinc",(x-.035,y,z),(x+.207,y,z),.051,n=6)
        for j in range(22):
            with assembly((-5.998,0,0),tilt=j*tau/22):
                box("marine",(0,1.59,0),(4.27,.127,.081))
        for s in [-1,1]:
            for x in [-7.411,-5.415]:
                box("iron",(x+.532,-.041,1.636*s),(1.412,1.117,.214))
                for i in range(11):box("jade",(x+i*.112,-.037,1.787*s),(.056,.931,.237),.015)
        for x in [-9.482,-2.267,5.252]:
            box("marine",(x,-.383,0),(1.047,2.145,1.661),.103)
            tube("teal",(x-.489,.024,0),(x+.482,.024,0),.824,n=24)
            for s in [-1,1]:
                tube("ink",(x+.478*s,.024,0),(x+.554*s,.024,0),.612,n=17)
                box("frame",(x,.053,.796*s),(1.151,.19,.152))
                box("iron",(x,-1.409,.993*s),(.9,.132,1.02))
        # Blades are separate, pitched radial vanes around a tapered spindle.
        tube("brass",(-1.427,0,0),(4.457,0,0),.823,.502,n=26)
        for j in range(9):
            x=-1.366+j*.679
            r=.851+.089*j
            tube("iron",(x-.123,0,0),(x+.174,0,0),.918-j*.024,n=27)
            for k in range(29):
                with assembly((x,0,0),tilt=k*tau/29+.172*j):
                    box("zinc" if j%2==0 else "brass",(0,r*.5+.346,0),(.297,r-.533,.064),.012,yaw=.592)
        # The lower half shell catches the blade tips.
        for j in range(24):
            with assembly((1.461,0,0),tilt=.5*pi+(j+.5)*pi/24):
                box("marine",(0,1.761,0),(6.143,.148,.247))
        for s in [-1,1]:
            box("frame",(1.473,0,s*1.809),(6.287,.157,.316))
            for i in range(17):
                tube("brass",(-1.394+.363*i,.064,s*1.815),(-1.394+.363*i,.194,s*1.815),.054,n=6)
        tube("ink",(5.412,0,0),(5.946,0,0),.533,n=24)
        tube("oxide",(5.889,0,0),(6.048,0,0),.576,n=24)
    for x in [-9.431,-2.346,5.19]:
        box("jade",(x,.946,0),(1.131,1.334,1.786))
        for i in [-1,1]:
            box("teal",(x,.898,i*1.239),(1.182,.451,1.221))
        pipe([(x,1.318,.883),(x,1.318,1.996),(x,.856,2.193),(x,.04,2.193)],.057,"oxide")
    for x,z in [(-8.861,.656),(-5.561,-.366)]:
        pipe([(x,3.467,z),(x,4.342,z),(x,4.714,z-.572),(x,4.748,-2.347),(x,4.377,-2.737),(x,.001,-2.737)],.324,"rust")
        tube("iron",(x,4.733,-1.009),(x,4.733,-1.193),.399,n=16)
    for s in [-1,1]:
        pipe([(-9.439,1.181,2.23*s),(-8.38,1.066,2.424*s),(-2.175,1.064,2.441*s),(-1.896,.665,2.441*s),(-1.896,.014,2.441*s)],.107,"teal")
    wheel_valve(-5.248,1.233,2.61,.28)
    for i in range(3):
        x=-8.097+i*.771
        pipe([(x,1.09,2.428),(x,1.538,2.429),(x,1.871,2.33)],.047,"brass")
        pressure_gauge(x,1.868,2.368,.263,.672*sin(i+2))


def overhead():
    # Bridge crane runway girders are tied into the transverse bents.
    for s in [-1,1]:
        z=s*4.921
        box("rust",(-2.813,9.118,z),(25.829,.716,.216))
        for y in [8.774,9.423]:box("iron",(-2.813,y,z),(25.817,.137,.557))
        for i in [-15.2,-10.175,-5.083,0.,5.064,10.165]:
            box("frame",(i,8.471,5.476*s),(.652,.493,1.946))
            tube("iron",(i,7.121,5.846*s),(i,8.431,4.947*s),.144,n=8)
    with assembly((1.214,0,0)):
        for s in [-1,1]:
            box("hazard",(s*1.151,10.179,0),(.346,.761,10.625))
            for z in [-4.794,4.794]:
                tube("ink",(s*1.15-.24,9.732,z),(s*1.15+.24,9.732,z),.267,n=15)
            for z in [-4.364,-2.549,-.755,1.15,2.955,4.636]:
                box("frame",(0,10.267,z),(2.364,.457,.216))
        box("rust",(0,10.422,.403),(2.739,1.022,2.525))
        for x in [-.51,.51]:
            tube("iron",(x,9.653,-.361),(x,9.653,1.07),.429,n=18)
            for j in range(11):
                z=-.241+.113*j
                tube("ink",(x,9.653,z),(x,9.653,z+.069),.468,n=16)
            for z in [.011,.498]:tube("ink",(x,9.481,z),(.319 if x>0 else -.319,5.616,z),.034,n=7)
        tube("iron",(0,5.574,-.11),(0,5.574,.628),.362,n=19)
        for z in [-.044,.589]:
            box("hazard",(0,5.41,z),(.812,.964,.133),.115)
            for j in [-1,0,1]:
                box("ink",(j*.213,5.489,z+.072),(.101,.72,.032),roll=-.193)
        pipe([(0,5.197,.233),(0,4.85,.245),(-.281,4.626,.246),(-.266,4.311,.246),
              (-.065,4.185,.246),(.215,4.213,.246),(.322,4.506,.246)],.107,"iron")
    for i in range(6):
        a=(-13.961+i*2.388,9.421,4.536)
        b=(a[0]+2.388,9.441,4.536)
        cable(a,b,.916+sin(i)*.244,.042,"rubber")


def gallery():
    # Right hand stairs from the breach lead into a glazed foreman's cabin.
    with assembly((12.975,0,-4.352),yaw=pi):
        steps(7.814,DECK,2.054,24,"iron")
    box("slab",(-1.801,DECK-.13,-4.536),(13.952,.264,2.902))
    veranda(-8.793,5.135,DECK,-3.123,"hazard",1.151,1.63)
    for x in [-7.25,-2.83,1.61,4.866]:
        box("rust",(x,DECK*.5,-3.384),(.236,DECK,.262))
        tube("frame",(x,2.741,-3.384),(x,4.062,-5.569),.113,n=7)
        box("iron",(x,4.019,-4.483),(.497,.22,3.013))
    box("frame",(-1.8,DECK-.234,-3.121),(13.941,.363,.126))
    box("slab",(-12.166,DECK-.12,-.142),(6.952,.251,11.751))
    for z in [-4.48,.016,4.453]:
        box("cement",(-11.053,2.13,z),(.449,4.261,.445))
    with assembly((-12.109,DECK,0)):
        box("cement",(-.048,3.727,-1.138),(6.902,.354,9.658))
        with assembly((3.28,0,-1.184),yaw=.5*pi):
            facade(9.293,3.671,"brick",[(-1.967,4.584,1.037,3.146),(3.257,1.714,0,2.567)])
            transom(-1.967,2.091,.058,4.617,2.153,6,"marine","pane")
        with assembly((0,0,3.408)):
            facade(6.796,3.671,"plaster",[(-2.11,1.496,0,2.472),(1.227,3.131,1.01,3.061)])
            transom(1.227,2.052,.019,3.172,2.101,4,"teal","pane")
        veranda(-3.21,3.294,0,5.54,"hazard",1.086,1.38)
        with assembly((3.267,0,4.376),yaw=.5*pi):veranda(-1.12,1.03,0,0,"hazard",1.084,1.2)
        with assembly((1.716,0,.134),yaw=-pi*.5):
            box("frame",(0,.439,0),(4.349,.864,1.309))
            box("teal",(0,.894,0),(4.398,.313,1.364),.052,tilt=.211)
            box("jade",(0,1.259,-.509),(4.312,.827,.27))
            for i in range(6):
                x=(i-2.5)*.678
                pressure_gauge(x,1.36,-.294,.199,1.591*cos(i*7))
                for j in range(3):
                    z=j*.211-.08
                    y=1.05-.215*z
                    box("ink",(x,y,z),(.522,.056,.152),tilt=.156)
                    for s in [-1,1]:
                        tube("filament" if i in [0,4] and j==2 else ("stripe" if i%2 else "milk"),
                             (x+.133*s,y+.016,z),(x+.133*s,y+.066,z),.044,n=11)
        box("timber",(-2.613,.833,-.109),(1.035,.097,2.217))
        for z in [-.927,.784]:box("timber",(-2.621,.401,z),(.911,.817,.172))
        books(-2.497,.883,.473,["book","wine","teal"])
        for i in range(5):
            box("paper",(-2.446,.887+.009*i,-.392-.062*i),(.502,.009,.702),0,yaw=.184*sin(i))
        for z in [-3.772,1.423]:
            box("iron",(-.267,3.242,z),(1.712,.131,.314))
            box("filament",(-.267,3.166,z),(1.521,.053,.232))
            for x in [-.839,.291]:box("ink",(x,3.419,z),(.036,.31,.036))


def clerestory():
    # Vertical north lights admit a broken stripe of sky over the crane.
    for x in [-15.234,-10.156,-5.078,0.,5.078,10.156]:
        for z in [-6.027,6.027]:
            box("cement",(x,6.331,z),(.464,12.718,.628))
            box("chipped",(x,.868,z),(.716,1.83,.812))
        box("rust",(x,12.091,0),(.271,.311,12.141))
        beam_y=12.249
        for s in [-1,1]:
            tube("frame",(x,beam_y+.046,6.319*s),(x,14.031,1.553*s),.177,n=6)
            for i in range(3):
                z1,z2=6.-1.488*i,4.501-1.488*i
                h1,h2=12.383+.544*i,12.929+.544*i
                tube("iron",(x,h1,z1*s),(x,12.116,z2*s),.071,n=7)
                tube("iron",(x,12.116,z2*s),(x,h2,z2*s),.082,n=7)
        if x<10.1:
            for s in [-1,1]:
                if x==5.078 and s>0:continue
                box("roof",(x+2.539,13.259,4.013*s),(5.131,.203,5.292),.017,tilt=s*.353)
                box("oxide",(x+2.539,12.336,6.528*s),(5.127,.281,.179))
                with assembly((x+2.539,14.791,s*1.614),yaw=0 if s>0 else pi):
                    transom(0,0,0,5.134,1.396,6,"frame","pane" if rng.random()<.568 else None)
            box("cement",(x+2.531,15.603,0),(5.159,.256,3.994),.019)
            box("teal",(x+2.542,15.753,0),(5.131,.114,4.168),.016)
    box("frame",(-2.538,14.016,0),(25.814,.192,3.423))
    for k in range(2):
        z=(-1 if k else 1)*6.117
        with assembly((-2.539,0,z),yaw=k*pi):
            slots=[(i*5.078,4.428,1.477,10.972) for i in range(-2,3)]
            # Broken lights on the windward corner, mullions on the sheltered face.
            if k==0:slots[-1]=(slots[-1][0],4.593,0,10.972)
            facade(25.39,12.179,"brick",slots)
            for i,(x,w,y,_) in enumerate(slots):
                rows=3 if y else 2
                for row in range(rows):
                    h=9.379-row*3.192
                    transom(x,h,.016,w+.037,3.246,6,"teal",None)
                    for j in range(6):
                        if rng.random()>.568 or (i==4 and k==0):continue
                        box("pane",(x+w*((j+.5)/6-.5),h,-.062),(w/6-.01,3.097,.024),0)
                box("cement",(x,11.867,.056),(5.087,.321,.371))
                if y:
                    box("cement",(x,1.327,.061),(4.654,.218,.497))
                if i%2==0:
                    pipe([(x-2.332,.046,.754),(x-2.35,.281,.319),(x-2.35,11.961,.319),(x-2.35,12.328,.634)],.092,"oxide")
            box("cement",(0,.224,.098),(19.746,.431,.39)) if k else box("cement",(-2.494,.228,.137),(20.422,.429,.416))
    with assembly((-15.319,0,0),yaw=-.5*pi):
        facade(12.264,12.214,"brick",[(-3.319,3.629,.827,3.622),(2.433,4.629,.817,3.517)])
        transom(-3.316,2.2,0,3.64,2.843,4,"frame",None)
        transom(2.433,2.2,0,4.637,2.786,6,"frame","pane")
        panel("brick",[(-6.124,12.04),(6.151,12.04),(1.779,14.321),
                     (1.799,15.603),(-1.799,15.603),(-1.775,14.322)],-.085,.29)
    # A damaged east wall with an open service doorway. The handrails are
    # set back so the full width of the original passage still works.
    for s in [-1,1]:
        with assembly((15.322,0,0),yaw=pi*.5):
            panel("brick",[(6.043*s,0),(2.271*s,0)]+fracture([(2.271*s,2.071),(3.851*s,3.543),
                   (4.185*s,5.714),(5.047*s,5.139),(5.157*s,7.868),(6.061*s,8.232)]),-.137,.326)
        with assembly((0,0,5.994*s)):
            edge=fracture([(12.694,.018),(12.857,1.932),(13.51,3.11),(13.176,5.231),(14.584,5.726),(14.293,7.271)])
            panel("brick",[(15.31,0)]+edge+[(15.331,8.218)],0,.324)
        tube("frame",(10.124,12.327,s*5.982),(15.731,7.341,s*6.04),.279,n=6)
        box("chipped",(15.216,4.034,s*6.052),(.468,8.182,.493))
        for j in range(6):
            z=(6.043+.116*cos(j*2.181))*s
            tube("rebar",(14.874,7.485,z),(14.632+sin(j),8.326+.924*rng.random(),z+.134),.027,n=7)
        cable((10.151,11.983,s*6.13),(14.951,6.891,s*6.13),2.431,.044,"rubber")
    for x in [-12.9,-7.481,-2.529,3.994,8.267]:
        for z in [-3.65,3.698]:
            tube("iron",(x,8.516,z),(x,13.035,z),.021,n=8)
            tube("teal",(x,8.061,z),(x,8.627,z),.512,.097,n=18)
            tube("filament",(x,8.012,z),(x,8.068,z),.458,n=18)
            box("iron",(x,12.164,z),(5.416,.097,.136))
    for i in range(3):
        cable((10.077,12.19,3.925+i*.241),(6.142,5.275-i,2.184+i*.21),1.257+i*.171,.032,"ink")


def build_hall():
    box("slab",(0,-.152,0),(31.736,.542,13.104))
    with assembly((0,.119,0)):
        clerestory()
        gallery()
        turbine()
        overhead()
        rubble(14.169,0,4.421,2.226,63)
        rubble(15.737,0,-2.132,.62,23)
        rubble(10.151,0,5.934,1.738,41)
        for x in [-11.776,-5.37,2.112]:
            for s in [-1,1]:
                box("hazard",(x,.014,3.101*s),(3.65,.017,.089))
        # Long grates frame the maintenance aisle.
        for z in [-3.688,4.667]:
            box("ink",(-2.046,.016,z),(20.128,.02,.433))
            for i in range(103):
                box("iron",(-12.019+i*.195,.032,z),(.144,.033,.427),.004)
