"""The old bath house has become a lock-up. The road and loading yard are on +Z."""
from math import pi, sin, cos
from random import Random

from architecture import (
    air_conditioner, cable, drain, facade, gooseneck, ladder, pipe,
    razor_wire, transom,
)
from fittings import anglepoise, bolts, books, pressure_gauge, ring, wheel_valve
from letterpress import notice, page, mat
from mesh_parts import assembly, beam, box, panel, tube, turned
from residence import camp_bed, table
from ruins import pane
from stockade import lamp


def bars(x0,x1,bottom,top,z):
    span=x1-x0
    count=max(round(span/.163),2)
    for j in range(count+1):
        x=x0+span*j/count
        # Retain the individual rods. Shots may pass through the gaps
        # but must strike metal when the reticle is on the grille.
        tube("iron",(x,bottom,z),(x,top,z),.034 if j%5==0 else .024,n=9,collide=True)
    for y in (bottom+.061,top-.056):
        box("frame",((x0+x1)/2,y,z),(span+.086,.105,.086),.007)
    if top-bottom>2.:
        for y in (bottom+.585,bottom+1.84):
            box("rebar",((x0+x1)/2,y,z),(span+.068,.063,.083),.006)


def shutter():
    bars(-1.234,1.234,.041,2.735,0)
    for x in (-1.229,1.229):
        box("frame",(x,1.386,0),(.118,2.724,.116))
        tube("iron",(x,2.768,-.186),(x,2.768,.232),.147,n=15)
        tube("rust",(x,2.768,.213),(x,2.768,.26),.064,n=6)
    box("frame",(-1.05,1.089,.064),(.419,.429,.094),.021)
    box("ink",(-1.114,1.107,.139),(.051,.136,.074))
    pipe([(-.912,1.112,.126),(-.912,1.113,.236),(-.912,1.438,.236),(-.912,1.438,.052)],.026,"brass")


def infirmary():
    # Half-glazed steel windows on the boiler and changing-room sides. A
    # remnant of the original chequerboard still lies under the trackway.
    rng=Random(7496)
    box("slab",(0,-.184,0),(25.44,.436,10.476),.033)
    box("mosaic",(0,.061,0),(24.885,.054,9.815),.007)
    with assembly((0,0,5.051)):
        bays=[(x,3.482,.97,3.419) for x in (-9.925,-5.396,5.396,9.925)]
        facade(25.126,4.626,"brick",bays+[(0,4.518,.0,3.669)],.413)
        for x,w,a,b in bays:
            with assembly((x,(a+b)*.5,-.04)):
                pane(rng,w,b-a,"iron",.85)
            bars(x-w*.497,x+w*.497,a,b,.123)
            box("chipped",(x,.889,.042),(w+.262,.16,.495),.015)
            box("cement",(x,3.479,.086),(w+.527,.225,.602),.023)
            if x< -9 or x==5.396:
                for j in range(5):
                    box("timber",(x,a+.21+.414*j,.219),(w+.394,.286,.101),.015,roll=.118*sin(2.437*j))
        for x in (-12.267,-7.674,-3.081,3.081,7.674,12.267):
            box("chipped",(x,2.196,.01),(.491,4.916,.723),.048)
            box("slab",(x,.519,.109),(.712,1.284,.887),.045)
            if abs(x)<4.:
                lamp(x,2.907,.406)
        for s in (-1,1):
            # Welded guide channels from an old freight door.
            x=2.244*s
            box("frame",(x,1.82,-.132),(.142,3.781,.683))
            box("zinc",(x-s*.063,1.808,.239),(.096,3.706,.053))
            for j in range(8):
                tube("iron",(x, .182+j*.453,.221),(x,.182+j*.453,.296),.034,n=6)
            box("hazard",(x,1.761,.307),(.149,.813,.052))
            drain(8.19*s,4.748,.472,"rebar")
        box("iron",(0,3.706,.073),(5.921,.263,.752))
        box("rebar",(0,3.91,.516),(6.178,.135,1.883),.027,tilt=.123)
        for k in range(16):
            box("frame",((k-7.5)*.393,4.005,.518),(.073,.125,1.91),.007,tilt=.123)
        for x in (-1.392,1.392):
            gooseneck(x,3.619,.267)
    # Brick service wall and short tile skirting on either side of the entry.
    with assembly((0,0,-5.065),yaw=pi):
        windows=[(x,3.266,.841,3.227) for x in (-9.393,-5.22,0,5.22,9.393)]
        facade(25.114,4.677,"brick",windows,.403)
        for x,w,a,b in windows:
            if x!=0:transom(x,(a+b)/2,-.117,w,b-a,4,"iron","pane")
            bars(x-w*.5,x+w*.5,a,b,-.546)
            box("chipped",(x,.801,-.414),(w+.271,.141,.52))
    for s in (-1,1):
        with assembly((12.532*s,0,0),yaw=s*pi/2):
            slots=[(-1.981,2.568,1.824,3.419),(1.976,2.568,1.824,3.419)]
            facade(9.427,4.628,"brick",slots,.351)
            for x,w,a,b in slots:
                transom(x,(a+b)/2,-.093,w,b-a,3,"iron","pane")
                bars(x-w*.5,x+w*.5,a,b,-.452)
        box("tile",(12.084*s,.69,0),(.243,1.269,9.393),.009)
        box("jade",(11.922*s,1.283,0),(.114,.194,9.427))
        # The three rooms share one glazed entry corridor.
        box("brick",(s*3.349,2.174,-1.492),(.343,4.627,6.373))
        box("tile",(s*3.352,.758,-1.487),(.442,1.316,6.3))
        box("jade",(s*3.329,1.412,-1.476),(.529,.191,6.312))
        with assembly((s*7.82,0,1.529)):
            facade(8.817,3.939,"plaster",[(s*-.963,2.273,.0,2.739),(s*2.047,2.281,1.174,2.535)],.239)
            transom(s*2.047,1.845,.041,2.268,1.391,3,"jade","pane")
            for j in (-1,1):
                box("teal",(s*-.963+1.117*j,1.386,-.086),(.124,2.731,.427))
            box("teal",(-.963*s,2.73,-.096),(2.361,.134,.416))
            gooseneck(-.969*s,3.173,.0)
        left,right=(-3.28,-1.171) if s<0 else (1.171,3.28)
        bars(left,right,.094,4.329,1.549)
        box("frame",(1.177*s,1.827,1.529),(.173,3.674,.183))
    bars(-1.157,1.157,2.846,4.309,1.553)
    box("ink",(.987,2.86,1.746),(5.47,.148,.253))
    box("zinc",(1.096,2.781,1.856),(5.211,.084,.143))
    box("slab",(2.992,3.215,1.829),(.796,.487,.388))
    lamp(2.992,3.216,2.001)
    # Broken clerestory. The multi-pitch roof leaves direct sun on the bars.
    for i in (-1,0,1):
        with assembly((i*8.391,4.572,0)):
            for s in (-1,1):
                with assembly((s*2.084,.876,.09),roll=-s*.409):
                    if i==0:
                        for z,depth in ((-4.837,1.477),(3.249,4.331)):
                            box("roof",(0,0,z),(4.72,.157,depth),0)
                        box("pane",(0,.091,-1.515),(4.641,.027,5.296),0)
                        for j in range(5):
                            box("iron",((j-2)*1.061,.133,-1.528),(.093,.121,5.463))
                    else:
                        box("roof",(0,0,0),(4.732,.171,10.771))
                    for j in range(8):
                        box("frame",((j-3.5)*.647,.127,0),(.072,.128,10.801),.004)
                for z in (-5.136,-1.722,1.722,5.136):
                    beam("frame",(0,1.681),(s*4.387,-.12),.196,.163,z)
                    beam("iron",(0,-.081),(s*2.314,.729),.101,.116,z)
            for z in (-5.136,5.136):
                panel("brick" if i else "teal",[(-4.185,-.013),(4.185,-.013),(0,1.738)],z,.154)
                box("slab",(0,-.143,z),(8.558,.246,.518))
                for k in range(5):
                    box("ink",(0,.25+.196*k,z*1.016),(2.07-.207*k,.116,.103),.002,tilt=.32)
            for z in (-4.481,-1.681,1.681,4.481):
                box("iron",(0,-.439,z),(8.49,.208,.218))
                for s in (-1,1):
                    beam("frame",(s*4.062,-1.512),(s*2.802,-.427),.191,.179,z)
                    box("iron",(s*4.083,-.034,z),(.161,1.01,.139))
            box("rebar",(0,1.788,0),(.311,.194,10.879))
    for s in (-1,1):
        with assembly((s*4.152,.051,4.641),yaw=pi):
            ladder(4.481,.593,"iron")
    for x in (-10.123,-8.481,-6.884):
        air_conditioner(x,3.866,5.149)
    for x in (8.045,10.048):
        h=12.99 if x>9 else 10.561
        tube("frame",(x,5.145,-2.786),(x,h,-2.786),.612,.434,n=28)
        for j in range(6):
            y=6.323+j*(h-6.556)/5
            r=.71-.041*j
            tube("iron",(x,y,-2.786),(x,y+.152,-2.786),r,n=24)
        tube("ink",(x,h-.013,-2.786),(x,h+.031,-2.786),.419,n=28)
        for dx in (-4.146,2.254):
            cable((x,h-1.,-2.786),(x+dx,5.165,3.217),.33,.031)
    with assembly((9.684,4.264,5.369)):
        razor_wire(4.713,r=.249)


def ward():
    from preserves import bottle
    from lodging import traveling_lamp
    from motor_wrecks import bench
    # The orderly kept one ward functioning, even after the militia took over.
    with assembly((-7.908,0,0)):
        for x in (-2.951,-1.171,.641):
            with assembly((x,.0,-2.861),yaw=.055*x):
                camp_bed("paper" if x>0 else "cloth")
                with assembly((.017,.791,-1.026),tilt=-pi/2):
                    page(13,.217,.293)
            tube("iron",(x+.675,.021,-2.837),(x+.675,2.199,-2.837),.026,n=10)
            box("frame",(x+.675,2.174,-2.837),(.414,.025,.029))
            tube("brass",(x+.675,.003,-2.837),(x+.675,.073,-2.837),.143,n=12)
            tube("pane",(x+.492,1.827,-2.837),(x+.492,2.086,-2.837),.063,n=12)
            cable((x+.492,1.829,-2.837),(x+.117,.674,-2.326),.133,.009,"rubber")
        table(2.973,-3.672,1.892,.944,.898,"teal")
        for j in range(4):
            with assembly((2.632+j*.103,.898,-3.92)):
                bottle("wine",8)
        with assembly((3.461,.898,-3.486)):
            anglepoise(0,0,0,"bone")
        with assembly((3.131,.903,-3.365),tilt=-pi/2):
            page(12,.229,.309)
        with assembly((3.378,0,-1.549),yaw=-.659):
            bench(1.179)
        with assembly((-2.682,0,.684),yaw=pi):
            for i in range(3):
                x=(i-1)*.591
                box("ink",(x,1.051,0),(.574,2.107,.551),.022)
                with assembly((x-.267,0,.282),yaw=-.941 if i==2 else 0):
                    box("teal",(.259,1.076,0),(.527,2.018,.091),.025)
                    for k in range(6):
                        box("ink",(.254,1.547+.061*k,.046),(.342,.029,.051),.003)
                    box("brass",(.449,1.224,.066),(.061,.113,.084))
                    box("paper",(.261,1.397,.056),(.186,.071,.017))
    # A hastily abandoned guard station in the passage.
    table(9.538,2.012,3.221,.794,.878,"timber")
    for i in range(4):
        with assembly((10.449+.06*i,.905+.023*i,2.061),tilt=-pi/2,roll=.207*i):
            page(13,.292,.421)
    with assembly((8.618,.883,2.186)):
        traveling_lamp()
    books(9.118,.881,1.918,["blue","teal","stripe","frame","quilt"])
    for i in range(3):
        notice((4,8,11)[i],-8.024-.413*i,1.839+.117*sin(i),1.617,.411,.112*cos(i))
    box("timber",(-8.361,1.727,1.57),(2.31,1.312,.089))
    with assembly((-10.927,.132,3.126),yaw=.982):
        bench(1.371,"wine")
    # Mark the last occupied cell by its belongings, not a floating waypoint.
    with assembly((-2.279,.0,-2.381),yaw=.024):
        camp_bed("quilt")
    table(2.271,-3.944,1.313,.743,.74)
    with assembly((1.913,.742,-3.795)):
        traveling_lamp()
    with assembly((2.552,.749,-3.814),tilt=-pi/2,roll=-.307):
        page(15,.166,.214)
    with assembly((2.413,.743,-4.103)):
        bottle("jade",12,True)
    with assembly((2.091,.014,-2.881),yaw=-.376):
        for s in (-1,1):
            for t in (-1,1):
                box("timber",(.172*s,.212,.172*t),(.044,.43,.044))
        box("plank",(0,.439,0),(.511,.082,.424),.016)
    with assembly((-1.034,.018,-2.468),yaw=.121):
        mat(1,1.131,1.626)
    # Three groups of five scratches, then the stub of a sixteenth.
    for j in range(3):
        for k in range(4):
            box("iron",(-3.132,1.064+.012*sin(j*3.67+k),-2.612+.412*j+.061*k),(.017,.184,.013),.002,tilt=.123*sin(j+k))
        box("ink",(-3.127,1.063,-2.513+.412*j),(.011,.282,.015),.003,tilt=.935)
    box("ink",(-3.131,1.091,-1.398),(.017,.065,.014),.002)
    bowl=((-1.346,.027,-3.679),(-.849,.038,-3.784))
    for i,at in enumerate(bowl):
        with assembly(at,tilt=-pi*.5):
            turned("zinc",[(0,.099),(.017,.129),(.061,.168),(.079,.168),(.079,.151),(.027,.11),(.016,.084)],24)
        tube("brass",(at[0]+.121,.114,at[2]-.071),(at[0]+.313,.019,at[2]-.116),.013,n=7)


def boiler():
    # Steam manifolds and valves remain accessible from the rear of the room.
    for x in (5.187,7.313,9.513):
        with assembly((x,0,-2.947)):
            box("slab",(0,.201,0),(1.789,.4,1.924),.074)
            for s in (-1,1):
                box("iron",(s*.491,.422,0),(.169,.813,.844))
            with assembly((0,.477,0),tilt=-pi/2):
                turned("teal",[(0,.161),(.067,.549),(.326,.795),(.482,.884),
                    (2.457,.884),(2.683,.801),(2.892,.573),(2.914,.271)],36)
            for y in (1.,1.776,2.776):
                tube("frame",(0,y,0),(0,y+.092,0),.916,n=32)
            tube("iron",(0,1.264,.791),(0,1.264,.972),.339,n=18)
            tube("brass",(0,1.264,.969),(0,1.264,1.057),.247,n=18)
            bolts(0,1.264,.982,.293,12,.026,.033)
            pipe([(0,3.107,0),(0,3.763,0),(.0,3.974,.309),(.0,3.973,1.286),
                  (.0,3.79,1.546),(.0,1.976,1.546)],.098,"rebar")
            pressure_gauge(.0,2.714,1.694,.176,x)
            wheel_valve(0,2.069,1.754,.212)
            pipe([(-.821,2.073,0),(-.893,2.029,.341),(-.761,1.973,.668),(-.542,1.966,1.514),(-.376,1.957,1.572)],.07,"brass")
    tube("iron",(3.451,1.955,-1.396),(11.911,1.955,-1.396),.146,n=15)
    for i in range(12):
        x=i*.679+3.915
        tube("frame",(x,1.955,-1.396),(x+.082,1.955,-1.396),.178,n=16)
    for i in range(3):
        with assembly((11.923,0,.517-i*1.362),yaw=-pi/2):
            box("chipped",(0,.272,.297),(.862,.528,.623),.034)
            box("tile",(0,.617,.297),(.954,.189,.689),.042)
            for s in (-1,1):
                box("tile",(s*.441,.773,.292),(.076,.174,.691),.016)
                box("tile",(0,.778,.294+s*.319),(.906,.183,.075),.014)
            tube("ink",(0,.699,.36),(0,.724,.36),.061,n=14)
            pipe([(0,.946,0),(0,.964,.187),(0,.913,.224),(0,.894,.224)],.027,"zinc")
            box("ink",(0,1.852,.104),(.897,1.297,.066),.016)
            box("glass",(0,1.859,.163),(.821,1.21,.071))
    for s in (-1,1):
        for x in (-7.81,.0,7.81):
            z=3.198*s
            for u in (-.517,.517):
                tube("ink",(x+u,4.518,z),(x+u,3.572,z),.021,n=7)
            box("teal",(x,3.627,z),(1.549,.144,.337),.032)
            for dz in (-.077,.077):
                tube("light",(x-.658,3.537,z+dz),(x+.658,3.537,z+dz),.034,n=12)

