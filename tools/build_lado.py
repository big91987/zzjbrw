"""Town buildings in local coordinates. Facades face +Z, floor datum is 0."""

from itertools import pairwise
import wash_house
import inn_yard
from math import hypot

from architecture import (
    aerial,
    air_conditioner,
    arch,
    cable,
    drain,
    facade,
    gooseneck,
    hoist,
    iron_door,
    ladder,
    pipe,
    razor_wire,
    sandbags,
    searchlight,
    shutter,
    steps,
    transom,
    veranda,
)
from dispensary import ambulance, tin
import preserves
import horology
import trading_house
import ward
import foundry as steelworks
import watchtower
import roundhouse
import paint_shop
import service_rig
from fittings import exchange_cases, power_unit, racks, service_bay, surgery
from lodging import curtain, laundry, lobby, room_contents
from letterpress import box_label, frame, hanging, label, notice, page, warrant
from mesh_parts import (
    assembly,
    beam,
    box,
    cos,
    panel,
    pi,
    plate,
    sin,
    tube,
)
from streets import lado_streets, pavement, pump_fan, pump_station

from town_materials import save


def wall(mat, x0, x1, y0, y1, z, thick=0.26):
    box(mat, ((x0 + x1) / 2, (y0 + y1) / 2, z), (x1 - x0, y1 - y0, thick))


def foundation(w, d, h, mat, floor, windows=True, rear=()):
    box("slab", (0, -0.37, 0), (w + 0.44, 0.68, d + 0.42), 0.025)
    box(floor, (0, 0.008, 0), (w + 0.25, 0.08, d + 0.26))
    with assembly((0, 0, -d / 2 + .13)):
        facade(w,h,mat,rear,.26)
    for side in [-1, 1]:
        x = side * (w / 2 - 0.12)
        if not windows:
            box(mat, (x, h / 2, 0), (0.24, h, d))
        else:
            for y, height in [(0.55, 1.1), ((h + 2.52) / 2, h - 2.52)]:
                box(mat, (x, y, 0), (0.24, height, d))
            for z in [-d / 2 + 1, 0, d / 2 - 1]:
                box(mat, (x, 1.81, z), (0.24, 1.42, 2))
            for z in [-d / 4, d / 4]:
                span = d / 2 - 2
                box("pane",(x-.048*side,1.81,z),(.012,1.368,span-.039),0)
                for y in [1.1, 1.82, 2.52]:
                    box("timber", (x, y, z), (0.34, 0.078, span + 0.18))
                for k in range(6):
                    box("iron", (x, 1.81, z + span * (k / 5 - 0.5)), (0.05, 1.43, 0.05))
        for z in [-d / 2, d / 2]:
            box("iron", (x, h / 2, z), (0.32, h, 0.35))
        box("slab", (x, 0.21, 0), (0.34, 0.44, d))
        box("timber", (x, h - 0.09, 0), (0.36, 0.21, d + 0.55))
    for z in [-d / 2, d / 2]:
        box("iron", (0, h - 0.05, z), (w + 0.2, 0.15, 0.35))


def doorway(x, z, width, h, mat="iron"):
    for s in [-1, 1]:
        box(mat, (x + width * s / 2, h / 2, z), (0.164, h, 0.4))
    box(mat, (x, h, z), (width + 0.24, 0.16, 0.4))
    for i in [-1, 1]:
        box("zinc", (x + width * i / 2, 0.22, z), (0.19, 0.44, 0.43))


def window(x, z, width, bars=5, mat="timber"):
    if mat != "iron":
        box("pane",(x,1.776,z-.069),(width-.047,1.518,.012),0)
    for y in [1, 2.05, 2.55]:
        box(mat, (x, y, z), (width + 0.15, 0.094, 0.36))
    box("slab", (x, 0.934, z), (width + 0.23, 0.115, 0.56))
    for i in range(bars + 1):
        box(mat, (x + (i / bars - 0.5) * width, 1.78, z), (0.056, 1.57, 0.095))


def counter(x, z, w, mat):
    box(mat, (x, 0.53, z), (w, 0.99, 0.69), 0.02)
    box("timber", (x, 1.067, z), (w + 0.14, 0.095, 0.83), 0.026)
    box("iron", (x, 0.116, z), (w + 0.04, 0.15, 0.74))
    for dx in [-w * 0.46, 0, w * 0.46]:
        box("iron", (x + dx, 0.57, z + 0.35), (0.058, 0.92, 0.036))


def pendant(x, y, z, drop):
    tube("ink", (x, y, z), (x, y - drop, z), 0.015, n=8)
    tube("iron", (x, y - drop, z), (x, y - drop - 0.18, z), 0.055, 0.32, n=24)
    tube("light", (x, y - drop - 0.18, z), (x, y - drop - 0.202, z), 0.266, n=24)


def runner(x, z, w, d, mat):
    # Woven borders, fringe and repeating diamond field.
    box(mat, (x, 0.052, z), (w, 0.008, d), 0)
    for side in [-1, 1]:
        for offset, width in [(0.065, 0.042), (0.17, 0.018)]:
            box("canvas", (x + side * (w / 2 - offset), 0.057, z), (width, 0.003, d), 0)
        for i in range(23):
            box(
                "paper",
                (x + w * (i - 11) / 24, 0.052, z + side * (d / 2 + 0.045)),
                (w / 40, 0.005, 0.09),
                0,
            )
    for i in range(5):
        zz = z + (i - 2) * d / 5
        box("ochre", (x, 0.057, zz), (0.44, 0.003, 0.44), 0, yaw=pi / 4)
        box(mat, (x, 0.059, zz), (0.318, 0.002, 0.318), 0, yaw=pi / 4)
        box("canvas", (x, 0.061, zz), (0.15, 0.002, 0.15), 0, yaw=pi / 4)


def roadhouse():
    # The builders set a salvaged second storey on the brick tavern's joists.
    deck=3.92
    room_contents()
    box("boards",(0,deck-.114,0),(12.24,.228,9.133))
    box("boards",(0,deck-.114,5.676),(12.34,.228,2.24))
    for z in [-4.52,4.52]:
        box("plank",(0,6.965,z),(12.045,.169,.344))
    for s in [-1,1]:
        with assembly((s*5.994,deck,0),yaw=s*pi/2):
            facade(8.761,3.171,"plaster",[(x,1.28,.83,2.56) for x in [-2.625,.77,3.17]])
            for i,x in enumerate([-2.625,.77,3.17]):
                transom(x,1.695,0,1.28,1.73,2,pane="pane")
                if s==1 and i!=1:
                    curtain(x,2.671,-.386,1.28,"cloth",.29)
            drain(-4.17,3.01,.19,foot=.006)
        for z in [-4.465,-1.42,.58,4.48]:
            box("timber",(s*6.003,deck+1.63,z),(.228,3.36,.177))
        # Private rooms, one open door per landing.
        box("plank",(s*1.006,5.465,0),(.181,3.091,8.47))
        box("boards",(s*3.67,3.938,-.77),(3.75,.032,4.87))
        box("stripe",(s*3.661,3.958,-.767),(3.71,.021,4.831))
        box("timber",(s*1.251,4.573,-2.718),(.39,1.3,2.52))
        for j in range(5):
            box("boards",(s*1.294,4.17+j*.232,-2.718),(.426,.051,2.494))
        for i in range(4):
            for j in range(4):
                x1=s*1.369
                box("curtain" if i%2 else "canvas",(x1,4.306+.233*i,-3.56+j*.513),(.267,.161,.418),.023)
                box("zinc",(x1+s*.139,4.314+.233*i,-3.56+j*.513),(.027,.036,.124))
        for i in range(3):
            box("canvas",(s*3.655,3.973,-.771+(i-1)*1.97),(3.613,.01,.041))
        for i in range(5):
            box("boards",(s*3.65,3.974,-.769+.44*i),(.141,.012,.14),0,yaw=pi/4)
        pendant(s*3.47,7.023,.12,.726)
    with assembly((0,deck,4.541)):
        facade(11.88,3.14,"plaster",[(-4.28,1.57,.77,2.46),(-2.13,1.45,0,2.526),(2.15,1.46,0,2.526),(4.36,1.673,.77,2.46)])
        for s in [-1,1]:
            x=2.134*s
            doorway(x,-.117,1.487,2.53,"timber")
            with assembly((x-.718*s,0,0),yaw=1.72*s):
                box("plank",(s*.698,1.224,0),(1.423,2.442,.094))
                for yy in [.193,1.331,2.278]:
                    box("timber",(s*.71,yy,.04),(1.41,.11,.113))
                tube("brass",(s*1.268,1.183,-.12),(s*1.268,1.183,.17),.046)
            transom(4.319*s,1.615,0,1.626,1.69,3,"timber","pane")
            curtain(4.319*s,2.59,-.393,1.626,"quilt" if s<0 else "cloth",.363)
            shutter(5.399*s,1.616,.124,.484,1.699,"oxide",-.113*s)
            gooseneck(s*1.039,2.371,.047)
        box("brick",(0,1.555,.053),(1.504,3.11,.294))
    with assembly((0,deck,-4.569),yaw=pi):
        facade(12,3.14,"brick",[(x,1.661,.836,2.469) for x in [-3.653,0,3.631]])
        for x in [-3.653,0,3.631]:
            transom(x,1.652,0,1.661,1.633,pane="pane")
            if abs(x)>2.:
                curtain(x,2.615,-.368,1.661,"cloth" if x>0 else "wine",.317)
            box("boards",(x,1.506,.153),(1.965,.228,.061),roll=.42)
    # A deep covered gallery. A continuous floor and stair, no fake upper doorway.
    box("timber",(0,3.69,6.662),(12.371,.283,.206))
    box("timber",(0,6.986,6.662),(12.565,.232,.226))
    for x in [-5.881,-3.772,-1.408,1.408,3.772,5.862]:
        box("timber",(x,3.473,6.669),(.194,7.177,.183))
        box("brick",(x,.436,6.669),(.427,.957,.486))
        box("slab",(x,.941,6.669),(.505,.103,.517))
        for y in [3.57,6.891]:
            for d in [-1,1]:
                beam("timber",(x,y-.703),(x+.613*d,y),.147,.168,6.65)
            box("iron",(x,y-.72,6.674),(.217,.144,.207))
    veranda(-5.91,5.916,deck,6.63,"frame",1.037)
    with assembly((5.936,deck,5.625),yaw=pi/2):
        veranda(-1.01,1.063,0,0,"frame")
    with assembly((-7.11,.006,-1.507),yaw=-pi/2):
        steps(6.12,3.914,1.669,24,"boards")
        box("boards",(7.182,3.803,-.082),(2.141,.222,1.907))
        veranda(6.124,8.216,3.914,.758,"frame")
        for x in [1.713,3.624,6.236,8.123]:
            h=min(x/6.12,1)*3.83
            box("timber",(x,h*.5,.663),(.163,h,.189))
    veranda(-7.864,-5.824,deck,6.661,"frame")
    # Unequal roof pitches, eave outriggers and a flue cover.
    for z in [-4.471,4.452]:
        panel("plank",[(-6.02,7.018),(6.02,7.018),(-1.455,9.265)],z,.214)
        for j in range(4):
            box("iron",(-1.34,7.517+.181*j,z+.129*(1 if z>0 else -1)),(1.193,.103,.081))
    for side,end in [(-1,-6.699),(1,6.823)]:
        peak=(-1.455,9.339)
        beam("roof",peak,(end,6.75),.146,10.19,0)
        for z in [-5.113,-3.58,-1.48,.648,2.885,5.113]:
            beam("frame",peak,(end,6.75),.171,.121,z)
        for z in [-4.39,-.32,4.341]:
            beam("timber",(-1.455,9.082),(end,6.517),.228,.19,z)
        for j in range(1,4):
            t=j*.248
            box("iron",(-1.455+(end+1.455)*t,9.445-2.589*t,.02),(.057,.063,10.174),0)
        tube("frame",(end,6.727,-5.086),(end,6.727,5.075),.132)
        drain(side*6.171,6.752,-4.807)
    box("roof",(0,7.066,5.993),(12.953,.125,2.877),tilt=.194)
    for x in range(-6,7):
        box("timber",(x,6.978,5.96),(.115,.152,2.838),tilt=.193)
    box("iron",(0,6.793,7.388),(13.163,.14,.189))
    for z in [-3.57,-.47,1.741,4.428]:
        box("timber",(0,6.964,z),(12.43,.237,.181))
    box("brick",(-4.348,4.667,-3.818),(1.074,9.429,.932))
    for y in [8.621,9.294,9.559]:
        box("slab",(-4.344,y,-3.819),(1.29,.179,1.113))
    for x in [-4.55,-4.106]:
        tube("rust",(x,9.57,-3.841),(x,9.949,-3.841),.195,.127)
    with assembly((3.297,7.467,-3.141),yaw=.381):
        aerial(3.819)
    # Different tenants. Flower boxes, hooked fire buckets and a washing line.
    for x in [-4.456,.081,4.06]:
        box("plank",(x,4.687,6.824),(1.398,.291,.357))
        box("ink",(x,4.826,6.84),(1.305,.06,.28))
        for dx in [-.53,.533]:
            box("iron",(x+dx,4.683,6.844),(.063,.319,.354))
        for k in range(17):
            dx=sin(5.617*k)*.59
            tube("bottle",(x+dx,4.85,6.817),(x+dx+.128*sin(k),4.979+.179*cos(k*3.11),6.813+.139*sin(2.14*k)),.018,.041,n=5)
    box("timber",(0,5.42,6.632),(.164,3.246,.166))
    cable((-5.879,6.554,6.625),(0,6.584,6.631),.322)
    for k in range(5):
        x=-5.12+.819*k
        laundry(x,k)
    for x in [1.778,3.818]:
        box("frame",(x,2.96,6.759),(.044,.12,.16))
        tube("frame",(x,2.876,6.773),(x,2.493,6.773),.019)
        tube("oxide",(x,2.207,6.773),(x,2.501,6.773),.125,.188,n=14)
        tube("iron",(x,2.461,6.773),(x,2.493,6.773),.191,n=14)


def lodge():
    foundation(12, 9, 3.8, "brick", "boards")
    for s in [-1, 1]:
        x = s * 3.38
        for mat, low, high in [("slate", 0, 1), ("plank", 2.55, 3.8)]:
            wall(mat, x - 2.61, x + 2.61, low, high, 4.5)
        for dx in [-1.9, 1.9]:
            wall("plank", x + dx - 0.73, x + dx + 0.73, 1, 2.55, 4.5)
        window(x, 4.5, 2.44, 4)
        for dx in [-1.52, 1.52]:
            box("stripe", (x + dx, 1.77, 4.68), (0.49, 1.54, 0.09))
            for j in range(9):
                box("timber", (x + dx, 1.15 + j * 0.154, 4.74), (0.5, 0.044, 0.05))
        # Sleeping alcoves and timber headboards
        box("plank", (s * 2.19, 1.25, -2.67), (0.14, 2.5, 3.28))
        box("timber", (s * 2.19, 1.29, -1.02), (0.21, 2.58, 0.21))
    wall("plank", -0.83, 0.83, 2.62, 3.8, 4.5)
    doorway(0, 4.5, 1.74, 2.62, "timber")
    for z in [-3.2, -1, 1.2, 3.4, 5.19]:
        box("timber", (0, 3.74, z), (12.62, 0.2, 0.19))
    box("boards", (0, -0.056, 5.76), (12.34, 0.204, 2.6))
    roadhouse()
    counter(-0.19, -1.55, 3.44, "plank")
    pendant(0, 3.64, 0.36, 0.89)
    runner(0, 1.63, 1.87, 4.88, "stripe")
    # Front desk bell, open guest ledger and a board with brass-tagged room keys.
    for a, b, r, r2, mat in [
        (0, 0.036, 0.125, 0.125, "iron"),
        (0.036, 0.115, 0.109, 0.052, "ochre"),
        (0.115, 0.153, 0.023, 0.021, "zinc"),
    ]:
        tube(mat, (1.14, 1.115 + a, -1.35), (1.14, 1.115 + b, -1.35), r, r2)
    box("stripe", (-0.25, 1.13, -1.44), (0.59, 0.031, 0.355))
    for x in [-0.39, -0.11]:
        box("paper", (x, 1.156, -1.44), (0.27, 0.036, 0.34), tilt=0.023)
    for i,x in enumerate([-.39,-.11]):
        with assembly((x,1.178,-1.443),tilt=-pi*.5):page(13,.253,.326,.002)
    for side,cell in [(-1,6),(1,4)]:
        with assembly((side*2.109,1.598,-1.955),yaw=-side*pi*.5):
            frame(cell,.823)
    box("timber", (0, 1.94, -4.2), (3.44, 1.93, 0.24))
    for i in range(7):
        for j in range(3):
            x, y = (i - 3) * 0.456, 1.415 + j * 0.53
            box("plank", (x, y, -4.056), (0.42, 0.49, 0.066))
            box("paper", (x, y + 0.137, -4.012), (0.173, 0.082, 0.035))
            tube("ochre", (x, y + 0.02, -4.05), (x, y + 0.02, -3.939), 0.023, n=8)
            if (i, j) not in [(3, 0), (1, 2), (6, 1), (5, 0)]:
                box("ink", (x, y - 0.075, -3.963), (0.023, 0.175, 0.02))
                box(
                    "ochre",
                    (x, y - 0.137, -3.945),
                    (0.105, 0.122, 0.021),
                    roll=0.19 * sin(i + j),
                )
    for side in [-1, 1]:
        x = 3.98 * side
        tube("timber", (x - 1.64, 2.76, -0.89), (x + 1.64, 2.76, -0.89), 0.043)
        curtain(x,2.764,-.882,2.66,"stripe" if side>0 else "curtain",.341,2.506)
        box("timber", (side * 2.29, 2.86, -1.026), (0.141, 0.855, 0.146))
        for k in range(3):
            box("timber", (side * 2.29, 2.68 + k * 0.269, -2.65), (0.1, 0.12, 3.22))
    lobby()
    pendant(-4.005,3.759,1.884,1.16)
    pavement(12.62,7.068,1.182,10,'brick')
    save("inn")
    inn_yard.arrival()
    inn_yard.allotment()


def tenement():
    # The cold store survived under half of an old apartment block.
    with assembly((0,3.819,0)):
        for s in [-1,1]:
            with assembly((0,0,4.003*s),yaw=pi if s<0 else 0):
                bays = [(-3.45,1.621,.78,2.551),(-.676,2.047,.78,2.551),(2.723,2.173,.073,2.591)]
                facade(9.956,3.298,"milk" if s>0 else "brick",bays)
                for i,(x,w,y,top) in enumerate(bays):
                    if i==2:preserves.balcony(x,s<0)
                    else:transom(x,(top+y)/2,0,w,top-y,4 if i>0 else 2,"jade","pane")
                shutter(-2.326,1.664,.181,.54,1.847,"jade",.331)
                shutter(-4.539,1.664,.181,.51,1.847,"jade",-.337)
                for x in [-4.821,-1.982,.777,4.793]:
                    box("cement",(x,1.654,.041),(.234,3.34,.292))
                if s>0:air_conditioner(-.535,.362,.123)
                drain(4.576,3.238,.235)
            with assembly((4.985*s,0,0),yaw=pi*.5*s):
                facade(7.384,3.286,"brick",[(x,1.323,.809,2.44) for x in [-2.37,0,2.37]])
                for i,x in enumerate([-2.37,0,2.37]):
                    transom(x,1.625,0,1.323,1.631,3,"milk","pane")
                    if i==0:
                        for y,angle in [(1.3,.23),(1.8,-.464),(2.189,.075)]:
                            box("timber",(x,y,.16),(1.789,.187,.083),roll=angle)
                box("slab",(0,2.63,.13),(7.22,.143,.361))
                pipe([(-2.108,.5,.104),(.393,.5,.108),(1.024,1.077,.108),(1.01,3.79,.108)],.062,"rust")
        # Stagger the demolished floor plates. Exposed, bent reinforcement on each break.
        box("cement",(0,3.233,-.393),(10.354,.302,7.414))
        box("slab",(-1.55,3.236,3.689),(7.273,.309,.875))
        box("slab",(4.352,3.238,3.678),(1.664,.291,.854))
        for z in [-4.013,3.945]:
            for x in [-4.793,-1.971,.755,4.777]:
                h = 3.05 if x<.5 and z<0 else 1.147+.722*cos(4.14*x)
                box("chipped",(x,3.381+h*.5,z),(.311,h,.33))
                if h<2.85:
                    for j in [-1,1]:
                        pipe([(x+.113*j,3.381+h,z-.081),(x+.113*j,3.579+h,z-.059),
                               (x+.298*j,3.887+h+.21*cos(x),z+.091*j)],.023,"rebar")
                else:
                    box("frame",(x,6.461,z),(.359,.197,.483))
        with assembly((0,0,-3.89),yaw=pi):
            panel("plaster",[(-4.696,3.33),(-4.696,3.956),(-3.13,3.999),(-2.97,3.61),(-1.87,3.71),(-1.6,4.123),(.456,4.071),(.883,5.076),(2.421,5.641),(2.687,6.184),(4.796,6.117),(4.801,3.33)],0,.237)
            box("brick",(3.091,5.829,0),(3.49,.281,.313))
            for i in range(7):
                box("chipped",(3.152+.354*i,6.231-.155*(i%4),.046),(.332,.181,.273),0,roll=-.058*i)
            shutter(2.077,5.219,.23,.671,1.414,"jade",.15)
        with assembly((-4.823,0,0),yaw=-pi/2):
            panel("brick",[(-4,3.319),(-4,6.26),(-2.572,6.245),(-1.625,5.992),(-1.409,5.531),(-1.171,5.45),(-.12,3.89),(2.979,3.923),(3.735,3.312)],0,.287)
        panel("brick",[(-4.79,3.292),(-4.79,5.482),(-4.17,5.17),(-4.141,4.73),(-3.61,4.697),(-2.89,4.271),(-1.83,4.27),(-1.656,3.838),(-.572,3.736),(-.37,3.334)],3.815,.288)
        box("chipped",(-3.121,6.481,-2.738),(3.96,.246,2.756),roll=-.032)
        box("iron",(-1.341,5.239,-1.431),(.131,2.29,.113),roll=-.146)
        for j in range(7):
            x=2.12+.195*j
            pipe([(x,3.234,3.199),(x,3.202,3.584),(x+.123*cos(j),3.001+.121*sin(j),3.723+.337*cos(j*1.346))],.017,"rebar")
        for i in range(25):
            x=-1.717+2.894*sin(3.953*i)
            z=.294+2.74*cos(4.471*i)
            box("spall",(x,3.494,z),(.452+.248*sin(i),.294,.597),.041,yaw=.731*i,tilt=.289*cos(i))
        # Patched low tin roof over the old cisterns and illegal distillery.
        for x in [1.85,4.177]:
            for z in [-2.938,-.212]:
                tube("ink",(x,3.32,z),(x,5.931+z*.289,z),.051,n=8)
            for y,delta,r,mat in [(3.386,.26,.868,"iron"),(3.646,1.479,.714,"teal"),(5.116,.118,.746,"frame"),(5.221,.159,.301,"zinc")]:
                tube(mat,(x,y,-1.726),(x,y+delta,-1.726),r,n=24)
        box("roof",(3.046,5.644,-1.386),(3.921,.127,3.807),tilt=-.183,roll=.043)
        with assembly((-.653,3.39,-1.723),yaw=-.76):
            aerial(4.844)
        cable((-4.863,5.441,3.674),(4.783,4.879,3.865),.732,.022)
    # Low covered produce tables. Open slats, fruit and hand-tied baskets.
    for x,z,w in [(-3.624,5.132,1.69),(3.183,5.371,1.723)]:
        for i in [-1,1]:
            for j in [-1,1]:
                box("timber",(x+i*w*.441,.421,z+.356*j),(.085,.872,.088))
        box("boards",(x,.729,z),(w,.085,.905),tilt=.171)
        for i in [-1,1]:
            xx=x+.251*w*i
            for edge in [-1,1]:
                box("boards",(xx,.847-.061*edge,z+.424*edge),(w*.458,.239,.042))
                box("plank",(xx+w*.227*edge,.851,z),(.031,.21,.923),tilt=.12)
            # The top tier uses fruit scans at runtime. A slatted bottom
            # and raised lining keep each open crate full to the edge.
            for k in range(7):
                with assembly((xx,.836-.019*(k-3),z+(k-3)*.113),tilt=.17):
                    box("plank",(.0,.0,.0),(w*.435,.09,.104),.004)
            box("curtain",(xx,.882,z),(w*.425,.018,.78),.009,tilt=.17)
    for x in [-4.778,4.757]:
        pipe([(x,2.732,5.924),(x,3.469,4.241),(x,3.196,4.105)],.044)
    gooseneck(1.077,3.43,4.098)


def market():
    foundation(10, 8, 3.7, "plaster", "tile")
    wall("jade", -5, 5, 2.55, 3.7, 4)
    for left, right in [(-5, -4.04), (-1.13, -0.98), (0.98, 1.31), (4.1, 5)]:
        wall("plaster", left, right, 0, 2.55, 4)
    for x in [-2.59, 2.71]:
        wall("jade", x - 1.477, x + 1.477, 0, 1, 4)
        window(x, 4, 2.89, 3, "jade")
    doorway(0, 4, 2.1, 2.55, "jade")
    box("slab", (0, 3.723, 0), (10.65, 0.21, 8.64))
    tenement()
    preserves.loft()
    for i in range(23):
        x = (i - 11) * 0.456
        fabric = "canvas" if i % 2 else "jade"
        box(fabric, (x, 3.128, 5.014), (0.457, 0.044, 2.186), tilt=0.29)
        panel(fabric,[(x-.227,2.847),(x+.227,2.847),(x+.227,2.626),(x,2.526+.054*sin(i*3.417)),(x-.227,2.626)],6.052,.034)
    for x in [-4.96, 4.96]:
        tube("iron", (x, 0, 6), (x, 2.867, 6), 0.058)
    counter(1.21, -1.42, 4.25, "jade")
    for x in [-3.16, 2.5]:
        for z in [-2.451, 0.965]:
            pendant(x, 3.66, z, 0.85)
    with assembly((4.866,1.85,0),yaw=-pi*.5):
        frame(15,.886)
    # Stock racks, shelf lips and assorted returnable bottles
    for bay, x in enumerate([-3.45, -1.23, 1.05, 3.34]):
        for dx in [-1, 1]:
            box("timber", (x + dx, 1.28, -3.48), (0.075, 2.56, 0.557))
        for row in range(5):
            y = 0.23 + 0.52 * row
            box("boards", (x, y, -3.48), (2.06, 0.074, 0.58))
            stock = (bay * 3 + row * 2 + row // 2) % 5
            for k in range(9):
                xx = x + (k - 4) * 0.202
                if (k + bay * 2 + row * 3) % 11 in [0, 1]:
                    continue
                mat = ["bottle", "stripe", "ochre", "blue", "jade"][
                    (row + bay + k // 4) % 5
                ]
                if stock in (0, 1):
                    h = 0.231 + 0.06 * sin(bay + row + k * 0.3)
                    for layer in range(2 if h < 0.204 and k % 3 else 1):
                        yy = y + 0.037 + layer * h
                        tube(mat, (xx, yy, -3.4), (xx, yy + h, -3.4), 0.091, n=12)
                        tube(
                            "zinc",
                            (xx, yy + h - 0.017, -3.4),
                            (xx, yy + h, -3.4),
                            0.094,
                            n=12,
                        )
                        tube(
                            "canvas",
                            (xx, yy + h * 0.4, -3.4),
                            (xx, yy + h * 0.54, -3.4),
                            0.092,
                            n=12,
                        )
                        label((bay*3+row+k//5)%8,xx,yy+.012,-3.4,.094,h-.033,.381*sin(k*3.14+bay))
                    continue
                if stock == 2:
                    if k % 2:
                        continue
                    box("canvas", (xx, y + 0.187, -3.47), (0.355, 0.30, 0.45))
                    box(mat, (xx, y + 0.187, -3.465), (0.069, 0.305, 0.46))
                    box(
                        "paper",
                        (xx + 0.104, y + 0.229, -3.239),
                        (0.097, 0.066, 0.012),
                        0,
                    )
                    box_label(8+(k//4+bay+row)%4,xx,y+.187,-3.227,.298,.241)
                    continue
                tube(mat, (xx, y + 0.043, -3.36), (xx, y + 0.307, -3.36), 0.079, n=10)
                tube(
                    mat,
                    (xx, y + 0.306, -3.36),
                    (xx, y + 0.391, -3.36),
                    0.079,
                    0.028,
                    n=10,
                )
                tube(
                    "paper", (xx, y + 0.098, -3.36), (xx, y + 0.217, -3.36), 0.081, n=10
                )
                label(4+(4*bay+row+k//4)%8,xx,y+.098,-3.36,.084,.139,.391*sin(k+bay))
                tube("zinc",(xx,y+.396,-3.36),(xx,y+.414,-3.36),.037,n=10)
    # Chipped sideboard with labelled apothecary drawers, scale and sample jars.
    box("timber", (-4.18, 0.83, -1.25), (0.92, 1.58, 2.66))
    for row in range(5):
        for col in range(6):
            y, z = 0.226 + 0.307 * row, -2.337 + col * 0.434
            box("plank", (-3.687, y, z), (0.086, 0.282, 0.407))
            box("paper", (-3.636, y + 0.052, z), (0.019, 0.078, 0.198))
            tube("ochre", (-3.65, y - 0.046, z), (-3.561, y - 0.046, z), 0.031, 0.045)
    for i in range(8):
        z = -2.32 + i * 0.295
        h = 1.99 + 0.098 * sin(i * 3.4)
        tube("bottle", (-4.06, 1.62, z), (-4.06, h, z), 0.112)
        tube("ochre", (-4.06, h, z), (-4.06, h + 0.038, z), 0.116)
        tube("paper", (-4.06, 1.733, z), (-4.06, 1.841, z), 0.113)
        label(12+i%2,-4.06,1.703,z,.116,.164,1.26+.247*sin(i))
    box("stripe", (-0.48, 1.23, -1.41), (0.42, 0.23, 0.396), 0.043)
    tube("ink", (-0.48, 1.245, -1.23), (-0.48, 1.245, -1.184), 0.11)
    tube("paper", (-0.48, 1.245, -1.183), (-0.48, 1.245, -1.168), 0.098)
    box("stripe", (-0.48, 1.281, -1.152), (0.014, 0.097, 0.017), roll=0.35)
    tube("zinc", (-0.48, 1.35, -1.41), (-0.48, 1.435, -1.41), 0.126, 0.294)
    # The lake road sees the refrigeration plant and back loading door first.
    for x in [-4.36, 3.95, 4.428]:
        tube("zinc", (x, 0, -4.269), (x, 3.68, -4.269), 0.084)
        for h in [0.21, 1.1, 3.13]:
            tube("iron", (x, h, -4.269), (x, h + 0.103, -4.269), 0.106)
            box("iron", (x, h, -4.18), (0.093, 0.076, 0.254))
    # One condenser sits under the high end of the stairs. The second
    # vents into the side alley between the two windows.
    for x,at,heading in [(-.187,(0,-1.456,0),0),(0,(-.914,0,0),pi/2)]:
        with assembly(at,yaw=heading):
            box("zinc", (x, 2.437, -4.451), (1.79, 1.273, 0.613), 0.046)
            tube("ink", (x, 2.437, -4.741), (x, 2.437, -4.813), 0.511, n=32)
            for j in range(6):
                a = pi * j / 3
                box(
                    "iron",
                    (x + 0.269 * cos(a), 2.437 + 0.269 * sin(a), -4.824),
                    (0.416, 0.135, 0.047),
                    roll=a + 0.248,
                )
            for k in range(-4, 5):
                box("zinc", (x, 2.437 + k * 0.111, -4.853), (1.125, 0.024, 0.024), 0)
            for dx in [-0.676, 0.676]:
                box("ink", (x + dx, 1.748, -4.441), (0.085, 0.096, 0.772))
    box("timber", (-2.476, 1.31, -4.184), (2.611, 2.62, 0.176))
    for k in range(12):
        box("jade", (-3.643 + 0.214 * k, 1.31, -4.304), (0.202, 2.568, 0.071))
    for h in [0.531, 2.143]:
        box("iron", (-2.476, h, -4.356), (2.496, 0.162, 0.075))
    box("roof", (-2.477, 2.798, -4.966), (3.339, 0.121, 1.815), tilt=-0.184)
    pavement(10.872,4.157,2.44,8)
    save("shop_item")
    preserves.gear()
    save("apple_roll")


def gatehouse():
    # A reinforced checkpoint kept the street-front armourer's workshop intact.
    for s in [-1,1]:
        x=s*1.414
        box("chipped",(x,1.883,4.247),(.587,3.763,.914),.043)
        box("iron",(x,1.276,4.709),(.73,2.563,.15))
        box("hazard",(x,.557,4.795),(.714,.187,.036))
        for y in [.196,.926,2.37]:
            for d in [-1,1]:
                tube("zinc",(x+d*.269,y,4.79),(x+d*.269,y,4.84),.038,n=6)
        with assembly((s*3.622,.029,4.479),yaw=s*.052):
            sandbags(4,4 if s>0 else 3)
        for j in range(3):
            beam("iron",(s*(1.53+.273*j),2.934),(s*(1.03+.21*j),3.401),.098,.166,4.814)
    box("cement",(0,3.394,4.644),(4.056,.394,1.508),.016)
    box("iron",(0,3.584,4.641),(4.207,.088,1.639))
    for x in [-.578,.578]:
        box("light",(x,3.152,4.941),(.853,.061,.142))
    for x in [-4.986,1.047,4.979]:
        box("cement",(x,2.194,4.173),(.462,4.342,.434))
    # Octagonal glassed observation cabin on the north corner, angled armoured skirts.
    with assembly((-2.524,4.411,-1.427),yaw=-.067):
        tube("cement",(0,-.03,0),(0,2.979,0),2.208,2.007,n=8)
        tube("oxide",(0,1.665,0),(0,1.962,0),2.161,2.14,n=8)
        tube("slab",(0,2.779,0),(0,3.147,0),2.603,2.856,n=8)
        tube("iron",(0,3.108,0),(0,3.237,0),2.89,n=8)
        for i in range(8):
            with assembly((0,0,0),yaw=pi*.25*(i+.5)):
                if i==4:
                    watchtower.bridge_entry()
                    continue
                box("frame",(0,3.702,2.17),(1.842,1.016,.105),tilt=.011)
                box("hazard",(0,4.104,2.229),(1.81,.133,.031))
                transom(0,4.793,2.19,1.796,1.222,3,"iron","pane")
                box("iron",(.899,4.233,2.192),(.134,2.107,.146))
                box("ink",(0,2.176,1.978),(.935,.211,.217))
                box("slab",(0,2.368,2.05),(1.301,.134,.462))
                if i in [2,6,7]:
                    searchlight(0,3.183,2.438)
        with assembly((0,3.237,0),yaw=pi*1.125):
            watchtower.console()
        tube("roof",(0,5.374,0),(0,5.615,0),3.098,2.783,n=8)
        tube("frame",(0,5.608,0),(0,6.031,0),2.792,1.071,n=8)
        tube("teal",(0,6.011,0),(0,6.144,0),1.147,n=12)
        tube("ink",(0,6.019,0),(0,7.659,0),.194,.146,n=16)
        for yy in [6.492,7.559]:
            box("zinc",(0,yy,0),(1.471,.098,.162),0)
        for s in [-1,1]:
            tube("iron",(s*.639,6.478,0),(s*.639,7.634,0),.061,n=10)
            cable((0,7.502,0),(1.817*s,5.711,.624),.319)
        tube("ink",(2.168,5.592,.222),(2.168,8.782,.222),.057,.042,n=11)
        tube("redlight",(2.168,8.756,.222),(2.168,8.922,.222),.098,n=12)
    # Vault vents and a vertical service ladder on the east wall.
    box("chipped",(2.692,5.377,-1.054),(4.61,1.973,5.549),.065)
    box("cement",(2.692,6.376,-1.054),(4.892,.238,5.779))
    for side in [-1,1]:
        z=1.807 if side>0 else -3.877
        for x in [1.496,2.663,3.814]:
            box("ink",(x,5.691,z),(.916,.581,.222))
            for j in range(5):
                box("iron",(x,5.456+.116*j,z+.121*side),(.897,.071,.169),tilt=.234*side)
            box("rust",(x,5.684,z),(.053,.647,.342))
    for x in [1.48,2.774,4.092]:
        box("zinc",(x,6.741,-1.188),(1.136,.642,2.637))
        for z in [-1.845,-.569]:
            tube("ink",(x,7.034,z),(x,7.099,z),.479,n=16)
            for j in range(7):
                a=j*pi/3.5
                box("iron",(x+.194*cos(a),7.115,z+.194*sin(a)),(.371,.056,.131),0,yaw=-a+.23)
            for j in range(-4,5):
                box("zinc",(x,7.151,z+.105*j),(1.038,.027,.021),0)
    with assembly((5.589,.011,-.834),yaw=pi/2):
        ladder(4.442,.683,"rust")
    for x in [-5.178,-2.433,-.153,2.989,5.194]:
        box("frame",(x,5.391,3.992),(.096,1.107,.091))
    with assembly((.016,5.616,3.985)):
        razor_wire(10.51)
    with assembly((2.029,4.96,-4.008)):
        razor_wire(5.737)
    for x in [-5.132,-2.341,2.46]:
        with assembly((x,3.636,-4.226),yaw=pi):
            gooseneck(0,0,0)
    with assembly((-5.428,0,.683),yaw=-pi/2):
        for i in range(3):
            xx=-.174+i*.85
            box("teal",(xx,1.798,.255),(.772,1.22,.438))
            for j in range(7):
                box("ink",(xx,1.341+.049*j,.48),(.534,.024,.034),0)
            pipe([(xx,1.251,.187),(xx,.778,.187),(xx+.372,.58,.187),(xx+.372,-.17,.187)],.044,"zinc")
    # Layered ballistic doors folded out from the passage.
    for s in [-1,1]:
        with assembly((s*.916,0,3.924),yaw=-s*pi*.511):
            box("teal",(-s*.424,1.239,0),(.88,2.455,.153))
            for y in [.165,1.495,2.144]:
                box("iron",(-s*.424,y,.061),(.897,.174,.107))
            box("ink",(-s*.444,1.774,.084),(.596,.211,.047))
            tube("zinc",(-s*.682,.96,.129),(-s*.682,1.37,.129),.031,n=8)


def armory():
    foundation(11, 8, 4.2, "brick", "slab", False)
    wall("brick", -5.5, 5.5, 2.55, 4.2, 4)
    for a, b in [(-5.5, -4.27), (-2, -0.884), (0.884, 2), (4.27, 5.5)]:
        wall("brick", a, b, 0, 2.55, 4)
    for side in [-1, 1]:
        x = 3.132 * side
        wall("slab", x - 1.14, x + 1.14, 0, 1, 4)
        window(x, 4, 2.3, 12, "iron")
        for k in range(5):
            box("iron", (x, 1.19 + 0.29 * k, 4.06), (2.36, 0.035, 0.07))
        for z in [-3.96, -0.54, 3.9]:
            box("slab", (5.47 * side, 2.317, z), (0.637, 4.683, 0.692))
        box("iron", (x, 2.94, 4.59), (3.564, 0.108, 1.322), tilt=0.2)
    doorway(0, 4, 1.91, 2.55)
    box("slab", (0, 4.243, 0), (11.85, 0.38, 8.87), 0.034)
    for z in [-4, 4]:
        wall("brick", -5.5, 5.5, 4.38, 4.94, z, 0.44)
        box("slab", (0, 4.959, z), (11.45, 0.167, 0.54))
    for x in [-4.9, 4.9]:
        tube("iron", (x, 4.35, 3.56), (x, 6.38, 3.56), 0.062)
        for y in [5.18, 5.68, 6.14]:
            tube("zinc", (-4.9, y, 3.56), (4.9, y, 3.56), 0.014, n=8)
    counter(0, -0.805, 6.884, "iron")
    racks()
    for x in [-3.24,-1.1,1.1,3.24]:
        pendant(x, 4.076, -1.62, 1.034)
    for x in [-3.9, 3.9]:
        for k in range(4):
            box("bottle", (x, 0.155 + 0.217 * k, -3.04), (0.92, 0.209, 0.529), 0.022)
            for off in [-0.32, 0.32]:
                box("zinc", (x + off, 0.155 + 0.217 * k, -2.77), (0.057, 0.149, 0.03))
    for k in range(18):
        box("iron", (0, 0.106 + k * 0.171, -4.174), (4.007, 0.153, 0.093))
    box("ink", (0, 3.232, -4.264), (4.453, 0.377, 0.479))
    for side in [-1, 1]:
        box("zinc", (side * 2.082, 1.56, -4.202), (0.169, 3.12, 0.183))
        x = side * 3.863
        box("slab", (x, 2.573, -4.183), (1.696, 0.947, 0.123))
        for i in range(8):
            box(
                "ink", (x, 2.213 + 0.103 * i, -4.283), (1.565, 0.063, 0.135), tilt=-0.23
            )
        for dx in [-0.656, 0.656]:
            tube("ochre", (x + dx, 0, -4.853), (x + dx, 1.14, -4.853), 0.103)
            tube("ink", (x + dx, 0.73, -4.853), (x + dx, 0.936, -4.853), 0.106)
    gatehouse()
    pavement(11.787,4.144,1.704,9,'cement')
    save("shop_wpn")
    watchtower.yard_lamp()
    watchtower.scanner()


def dispatch_hall():
    # A damaged civil hall rebuilt as a hunter dispatch office. The old salvage
    # bell still hangs above the four clock faces; one wing lost most of its roof.
    for s in [-1,1]:
        x=s*4.011
        with assembly((x,4.987,4.976)):
            facade(3.911,3.021,"brick",[(-.77,1.106,.533,2.456),(.77,1.106,.533,2.456)])
            for dx in [-.77,.77]:
                transom(dx,1.491,0,1.106,1.923,2,"timber","pane")
                for depth in [.112,.231]:
                    box("slab",(dx,.45-.43*depth,.118),(1.431,.112,depth+.134))
                for j in range(5):
                    box("chipped",(dx-.546+j*.272,2.591,.057),(.261,.244,.257),.01,roll=.028*(2-j))
                if s>0:
                    for y,angle in [(.891,.233),(1.291,.119),(1.826,-.264)]:
                        box("plank",(dx,y,.097),(1.284,.157,.079),roll=angle+dx*.197)
            box("chipped",(0,2.921,.112),(4.247,.184,.462))
            box("slab",(0,3.095,.112),(4.363,.084,.564))
        with assembly((s*5.973,4.93,.01),yaw=s*pi*.5):
            facade(9.62,3.113,"brick",[(x,1.31,.52,2.656) for x in [-3.571,-1.184,1.184,3.571]])
            for j in range(4):
                transom((j-1.5)*2.38,1.589,.023,1.31,2.14,3,"iron","pane")
            for j in range(5):
                x=(j-2)*2.376
                box("cement",(x,1.526,.058),(.312,3.132,.361))
                box("slab",(x,2.827,.096),(.489,.212,.452))
            box("slab",(0,3.123,.087),(10.23,.201,.45))
        for dx in [1.922,5.773]:
            box("cement",(s*dx,6.49,5.108),(.348,3.139,.434))
            for y in [1.083,4.533,5.09,7.686]:
                box("chipped",(s*dx,y,5.26),(.715,.148,.79))
        drain(5.437*s,7.982,5.406)
        gooseneck(2.471*s,3.699,5.163)
    with assembly((0,4.995,-5.008),yaw=pi):
        facade(12.057,3.01,"brick",[(x,1.23,.677,2.547) for x in [-4.612,-2.386,.014,2.386,4.612]])
        for j,x in enumerate([-4.612,-2.386,.014,2.386,4.612]):
            transom(x,1.613,0,1.228,1.872,2,"ink","pane")
            box("slab",(x,2.617,.057),(1.57,.201,.423))
            if j>2:
                shutter(x,1.637,.167,1.146,1.867,"oxide",.123)
    # Exposed trusses on the damaged side, sheeted repairs above the intact archive.
    box("slab",(-1.516,7.976,0),(9.044,.163,10.348))
    for end in [-1,1]:
        panel("brick",[(-5.967,7.974),(5.967,7.974),(.001,10.899)],-4.883 if end<0 else 4.631,.227)
    for j in range(8):
        z=-5.031+j*1.461
        box("timber",(0,8.11,z),(12.248,.168,.194))
        for s in [-1,1]:
            beam("timber",(s*6.27,7.964),(0,10.952),.214,.184,z)
            beam("iron",(s*5.116,8.123),(s*2.069,9.871),.09,.098,z)
    beam("jade",(-6.443,8.019),(0,11.032),.171,10.64,0)
    beam("roof",(0,11.034),(6.517,8.02),.146,4.459,-3.052)
    for j in range(8):
        end=5.548+1.041*sin(4.26*j) if j in [0,7] else 2.137+.73*sin(j*4.332)
        beam("roof",(0,11.037),(end,11.037-end*.462),.097,.757,-.382+.747*j)
        box("iron",(-.823,10.687,-.38+.747*j),(.098,.106,.776))
    # A hollow tower above the entrance carries the town's four clocks.
    horology.gallery()
    for y,w,h in [(4.898,4.294,.246),(7.732,4.283,.314),(8.003,4.444,.168),(10.611,4.361,.318),(10.887,4.61,.278)]:
        box("slab",(0,y,3.681),(w,h,w))
    box("brick",(0,10.109,3.681),(3.897,1.031,3.892))
    for i in range(4):
        with assembly((0,9.273,3.681),yaw=i*.5*pi):
            box("cement",(-1.786,-1.348,1.931),(.332,5.067,.335))
            box("cement",(1.786,-1.348,1.931),(.332,5.067,.335))
            for mat,z,rad in [("iron",2,1.256),("brass",2.081,1.164),("ink",2.129,1.109),("paper",2.167,1.024)]:
                tube(mat,(0,0,z-.105),(0,0,z),rad,n=48)
            for k in range(60):
                a=k*pi/30
                box("ink",(.911*cos(a),.911*sin(a),2.173),(.186 if k%5==0 else .054,.058 if k%5==0 else .016,.024),0,roll=a)
            tube("brass",(0,0,2.173),(0,0,2.308),.098,n=12)
            for j in ([] if i==2 else range(4)):
                box("cement",((-1.5+j)*1.008,-3.232,1.992),(.307,1.802,.183))
                for y in [-2.399,-3.927]:
                    box("chipped",((-1.5+j)*1.008,y,2.021),(.481,.17,.242))
            arch(-1.159,1.159,2.896,.612,3.702,1.621,.247,"brick","cement")
            box("brick",(1.441,2.716,1.417),(.6,2.011,.66))
    for j in range(4):
        box("timber",(0,12.961,3.681),(3.677,.162,.163),yaw=.25*j*pi)
    with assembly((0,13.021,3.68),yaw=pi/4):
        tube("jade",(0,-.067,0),(0,.407,0),3.043,2.153,n=4)
        tube("teal",(0,.362,0),(0,2.879,0),2.232,.194,n=4)
        for j in range(4):
            angle=j*pi/2
            tube("frame",(2.257*cos(angle),.351,2.257*sin(angle)),(.19*cos(angle),2.863,.19*sin(angle)),.046,n=8)
    tube("zinc",(0,15.697,3.681),(0,17.01,3.681),.065,.029,n=10)
    # A bronze relief of a winged wheel over the public entry, no text.
    for s in [-1,1]:
        for j in range(3):
            x=.28-.031*j
            outline=[(x*s,4.472-.134*j),((1.531-.213*j)*s,4.71-.132*j),((1.366-.236*j)*s,4.56-.151*j),(x*s,4.301-.144*j)]
            panel("brass",outline,5.264,.111)
    for mat,r,z in [("frame",.421,5.271),("brass",.373,5.337),("iron",.31,5.414),("brass",.176,5.479)]:
        tube(mat,(0,4.339,z-.158),(0,4.339,z),r,n=16)
    for k in range(8):
        a=k*pi/4
        box("brass",(.229*cos(a),4.339+.229*sin(a),5.453),(.19,.041,.034),0,roll=a)


def guild():
    foundation(12, 10, 4.8, "slate", "tile")
    for s in [-1, 1]:
        wall("slate", min(1.54 * s, 6 * s), max(1.54 * s, 6 * s), 0, 4.8, 5)
        for x in [1.65 * s, 5.7 * s]:
            box("slab", (x, 2.415, 5.22), (0.54, 4.9, 0.72))
            box("brick", (x, 0.48, 5.22), (0.72, 0.96, 0.95))
        # Cut and pieced pennants with a winged-wheel guild device.
        xx=3.68*s
        for i in range(15):
            u=(i-7.0)/15.0
            d=3.257-.96*abs(u)+.077*sin(2.147*i+s)+.08*sin(i*7.72)
            box("stripe",(xx+1.389*u,4.271-d*.5,5.278+.039*sin(2.417*i)),(.116,d,.048),0,tilt=-.039+.016*sin(i*.916))
        tube("iron",(xx-.879,4.317,5.321),(xx+.879,4.317,5.321),.055)
        for dx in [-.67,.67]:
            box("brass",(xx+dx,4.259,5.292),(.104,.218,.142))
        for mat,r,z in [("ochre",.446,5.399),("stripe",.344,5.415),("ochre",.163,5.437)]:
            tube(mat,(xx,2.962,z-.017),(xx,2.962,z+.019),r,n=24)
        for k in range(8):
            a=k*pi/4
            box("ochre",(xx+.254*cos(a),2.962+.254*sin(a),5.449),(.22,.058,.028),0,roll=a)
        for j in range(3):
            beam("ochre",(xx-.465+.053*j,2.247-.261*j),(xx,1.928-.261*j),.101,.036,5.419)
            beam("ochre",(xx+.465-.053*j,2.247-.261*j),(xx,1.928-.261*j),.101,.036,5.419)
    wall("slate", -1.64, 1.64, 3.53, 4.8, 5)
    for i in range(16):
        a, b = pi * i / 16, pi * (i + 1) / 16
        beam(
            "slab",
            (1.57 * cos(a), 2.16 + 1.57 * sin(a)),
            (1.57 * cos(b), 2.16 + 1.57 * sin(b)),
            0.402,
            0.654,
            5,
        )
        panel(
            "slate",
            [
                (1.57 * cos(a), 2.16 + 1.57 * sin(a)),
                (1.57 * cos(b), 2.16 + 1.57 * sin(b)),
                (1.57 * cos(b), 3.91),
                (1.57 * cos(a), 3.91),
            ],
            5,
            0.26,
        )
    dispatch_hall()
    wall("timber", -4.9, 4.9, 0.7, 3.615, -4.73)
    # The central operations map and the flanking dispatch boards.
    box("paper", (0, 2.17, -4.55), (4.16, 2.28, 0.052))
    for side in [-1,1]:
        box("ink",(side*3.516,2.174,-4.592),(2.496,2.571,.061))
        for x in [2.284,4.716]:
            box("timber",(side*x,2.171,-4.538),(.112,2.673,.126))
        for y in [.914,3.411]:
            box("brass",(side*3.516,y,-4.506),(2.467,.094,.131))
    # Three posted prices match the active contracts. Smaller dispatches
    # are field sketches, supply notes and the two patrol silhouettes.
    for cell,x,y,width,angle in [(2,-2.801,2.866,.528,.069),(13,-2.812,1.946,.573,-.121),
                               (5,-4.103,1.396,.466,.077),(14,-3.321,1.382,.294,-.134),
                               (8,-3.003,1.344,.344,.177),
                               (7,4.101,1.528,.639,-.056),(13,3.121,1.388,.418,.074),
                               (12,2.574,1.443,.416,-.091)]:
        notice(cell,x,y,-4.528,width,angle)
    notice(0,-3.831,2.517,-4.481,1.042,.034)
    notice(1,3.001,2.496,-4.461,1.081,-.045)
    warrant(4.112,2.563,-4.481,.054)
    for s in [-1,1]:
        gooseneck(s*3.416,3.622,-4.544)
    for i in [-1, 1]:
        box("timber", (i * 2.09, 2.17, -4.507), (0.098, 2.461, 0.123))
        box("timber", (0, 2.17 + i * 1.146, -4.507), (4.272, 0.098, 0.123))
    for x in [-2, 2]:
        pendant(x, 4.67, -1.817, 1.45)
    runner(0, 2.18, 2.49, 5.06, "blue")
    # Dispatch archive and rolled charts along the west wall.
    for j in range(3):
        x = -5.16
        z = -3.15 + 0.694 * j
        box("blue", (x, 0.929, z), (0.88, 1.76, 0.663), 0.023)
        for i in range(4):
            y = 0.29 + i * 0.422
            box("iron", (x + 0.452, y, z), (0.062, 0.398, 0.626))
            box("paper", (x + 0.49, y + 0.095, z), (0.017, 0.079, 0.215))
            box("zinc", (x + 0.512, y - 0.027, z), (0.079, 0.047, 0.225))
        for i in range(3 - j):
            zz = z + i * 0.17 - 0.17
            tube("canvas", (-5.52, 1.91, zz), (-4.76 + 0.1 * sin(i), 1.91, zz), 0.097)
            tube("stripe", (-5.01, 1.91, zz), (-4.95, 1.91, zz), 0.099)
    pavement(12.294,5.128,2.094,8,'slate')
    save("bounty")
    horology.archive()
    horology.driving_frame()
    horology.movable_parts()
    horology.dial_hands()


def recovery_winch(x,y,z):
    # Cable drum lifted from a demolition truck and converted to a wall capstan.
    with assembly((x,y,z)):
        for mat,z1,z2,r in [("frame",0,.219,.798),("ink",.217,.305,.647),("hazard",.28,.339,.531),("iron",.328,.357,.399),("zinc",.344,.527,.241)]:
            tube(mat,(0,0,z1),(0,0,z2),r,n=32,bevel=.014)
        for j in range(12):
            a=j*pi/6
            tube("zinc",(.454*cos(a),.454*sin(a),.33),(.454*cos(a),.454*sin(a),.374),.041,n=6)
        for j in range(22):
            a=j*pi/11
            box("iron",(.748*cos(a),.748*sin(a),.141),(.227,.113,.313),0,roll=a)


def foundry():
    # Retrofitted overhead rail with block, service cabling, pulley and hanging wheel.
    box("frame",(2.043,3.985,5.909),(8.81,.365,.298))
    for y in [3.799,4.163]:
        box("rust",(2.043,y,5.911),(8.887,.068,.55))
    for x in [-1.925,5.969]:
        for y in [3.066,3.477]:
            tube("frame",(x,y,4.514),(x,3.886,5.909),.087,n=8)
        box("iron",(x,3.879,5.229),(.257,.276,1.827))
        for z in [4.662,5.618]:
            box("rust",(x,3.791,z),(.423,.494,.093))
    box("blue",(5.941,2.076,5.91),(.289,4.212,.284))
    box("chipped",(5.941,.464,5.91),(.697,1.006,.687))
    for i in range(5):
        cable((1.032+i*.491,3.818,5.671),(1.523+i*.491,3.819,5.671),.23+.134*sin(i*2.31),.034)
    hoist(3.713,3.818,5.944,.674)
    with assembly((3.68,.069,5.79),yaw=-.173):
        box("timber",(0,.09,0),(2.398,.18,1.489))
        for x in [-.784,.781]:
            box("iron",(x,.367,0),(.147,.507,1.221))
            box("frame",(x,.578,0),(.469,.145,1.192))
        recovery_winch(0,1.363,.291)
        tube("zinc",(0,1.363,-.889),(0,1.363,.392),.324,n=24)
        for j in range(9):
            z=-.918+j*.126
            tube("iron",(0,1.363,z),(0,1.363,z+.049),.473,n=24)
        for s in [-1,1]:
            tube("iron",(0,2.35,.101),(s*.691,1.729,.293),.021,n=8)
    # Sooted daylighting along the high sides of the three saw teeth.
    for x in [-4,0,4]:
        for j in range(9):
            if (x,j) in [(-4,2),(4,3),(4,5)]:continue
            box("pane",(x+1.981,4.961,j-4),(.032,1.538,.935),0)
        for z in [-4.73,4.748]:
            beam("frame",(x-2,4.222),(x+1.923,5.817),.158,.104,z)
            beam("iron",(x+1.897,5.82),(x+1.897,4.116),.192,.129,z)
            box("iron",(x,4.117,z),(4.084,.136,.113))
            for i in range(1,5):
                beam("frame",(x-1.84+.778*i,4.127),(x-1.841+.778*i,4.147+.341*i),.097,.103,z)
        for j in range(4):
            xx=x+.1+.373*j
            box("ink",(xx,4.521+.071*j,4.648),(.282,.438+.123*j,.098))
            for y in range(4):
                box("zinc",(xx,4.367+y*.123,4.719),(.229,.043,.055),0,tilt=-.38)
    # Service annex, round flues, return lines and an overhead ventilation duct.
    for j in range(2):
        z=-2.846+j*1.715
        x=-6.914
        tall=11.873-3.761*j
        box("brick",(x,1.55,z),(1.673,3.189,1.644))
        tube("rust",(x,3,z),(x,tall,z),.68,.41,n=24)
        for i in range(7):
            y=3.222+(tall-3.368)*i/6
            tube("frame",(x,y,z),(x,y+.146,z),.727-i*.042,n=24)
        pipe([(x,3.341,z),(-6.043,3.362,z),(-5.672,2.948,z)],.314,"iron")
        for y in [tall-1.93,tall-.842]:
            tube("milk",(x,y,z),(x,y+.426,z),.492,n=24)
        tube("ink",(x,tall-.037,z),(x,tall+.054,z),.39,n=24)
    for z in [1.18,2.488,3.8]:
        x=-6.869
        tube("oxide",(x,0,z),(x,.47,z),.62,n=16)
        tube("teal",(x,.374,z),(x,3.919,z),.543,n=16)
        tube("zinc",(x,3.88,z),(x,4.286,z),.531,.24,n=16)
        for y in [.513,1.645,3.761]:
            tube("frame",(x,y,z),(x,y+.089,z),.576,n=16)
        pipe([(x,4.225,z),(x,4.69,z),(-7.14,4.883,z),(-7.871,4.883,z)],.118,"rust")
    pipe([(-7.804,-.07,4.255),(-7.804,4.446,4.255),(-7.804,4.879,3.847),(-7.804,4.879,-1.719),(-6.917,4.536,-1.244)],.154,"frame")
    with assembly((6.089,0,-1.133),yaw=pi*.5):
        iron_door(0,0,2.479,2.737,"blue")
        drain(2.879,4.182,.016)
        drain(4.019,4.179,.057,"rust")
        gooseneck(0,2.842,.064)
    for x in [-1.919,1.838]:
        box("frame",(x,1.816,4.761),(.423,3.652,.398))
        box("chipped",(x,.386,4.764),(.523,.781,.586))
        tube("light",(x,2.356,4.993),(x,2.887,4.993),.047,n=10)
    cable((-5.84,4.376,4.72),(2.703,4.174,4.769),.699)


def workshop():
    foundation(12, 9, 4.14, "brick", "slab",rear=[(1.337,1.591,0,2.716)])
    steelworks.street_face()
    for x in [-4, 0, 4]:
        for z in [-4.5, 4.5]:
            panel("brick", [(x - 2, 4.12), (x + 2, 4.12), (x + 2, 5.81)], z, 0.259)
        beam("roof", (x - 2.22, 4.14), (x + 2.25, 6.01), 0.172, 10.184, 0)
        for z in [-4.86, -1, 1, 4.86]:
            beam("iron", (x - 2.22, 4.06), (x + 2.25, 5.93), 0.153, 0.16, z)
        for z in range(-4, 5):
            box("zinc", (x + 1.98, 4.958, z), (0.09, 1.72, 0.076))
        for y in [4.14, 5.03, 5.795]:
            box("iron", (x + 1.98, y, 0), (0.117, 0.091, 9.11))
    for s in [-1, 1]:
        for z in [-3, 0, 3]:
            box("iron", (s * 5.969, 2.06, z), (0.334, 4.12, 0.25))
        pendant(s * 3.42, 4.88, -1, 1.907)
    tube("stripe", (-4.72, 4.091, -1.8), (-4.72, 7.78, -1.8), 0.541, 0.37, n=24)
    for y in [6.13, 7.35, 7.66]:
        tube("canvas", (-4.72, y, -1.8), (-4.72, y + 0.13, -1.8), 0.462, n=24)
    counter(-2.54, -0.59, 4.47, "blue")
    for x in [2.47, 4.25]:
        box("ink", (x, 1.32, -3.67), (0.226, 2.64, 0.263))
        for y in [0.31, 1.426, 2.52]:
            box("zinc", (x, y, -3.67), (1.735, 0.096, 1.152))
    # Cross-section exhibit with axle hubs and radiator cores.
    box("blue", (-1.56, 2.17, -4.184), (4.20, 2.536, 0.151))
    for k in range(3):
        x = -2.89 + 1.344 * k
        y = 2.32 + 0.271 * sin(k * 3.46)
        for mat, rad, depth in [
            ("ink", 0.589, 0.19),
            ("zinc", 0.475, 0.214),
            ("iron", 0.394, 0.226),
            ("ochre", 0.172, 0.318),
        ]:
            tube(mat, (x, y, -4.126), (x, y, -4.126 + depth), rad, n=32, bevel=0.009)
        for j in range(10):
            a = j * pi / 5
            xx, yy = x + cos(a) * 0.282, y + sin(a) * 0.282
            tube("zinc", (xx, yy, -3.92), (xx, yy, -3.846), 0.041, n=6)
        box("paper", (x, 1.347, -4.084), (0.52, 0.166, 0.035))
    for x in [2.38, 3.49, 4.58]:
        box("ink", (x, 2.968, -3.649), (0.89, 0.794, 0.243))
        for j in range(11):
            box("zinc", (x, 2.643 + j * 0.064, -3.521), (0.832, 0.016, 0.026), 0)
        for s in [-1, 1]:
            tube(
                "iron",
                (x + s * 0.432, 2.594, -3.516),
                (x + s * 0.432, 3.379, -3.516),
                0.061,
            )
    power_unit()
    foundry()
    pavement(12.893,4.655,2.186,7)
    save("shop_tank")
    steelworks.brick_mill()
    steelworks.plant()


def service_crane():
    # Dismantlers' lattice derrick. Double chords, travelling cable, weighted return and hook.
    with assembly((-7.893,0,4.841),yaw=-.334):
        box("slab",(0,.302,0),(2.479,.844,2.412),.07)
        for i in range(3):
            for s in [-1,1]:
                for t in [-1,1]:
                    x,z=.722*s,.705*t
                    y=.61+1.928*i
                    box("hazard",(x,y+.954,z),(.186,1.949,.177))
                    beam("frame",(x,y),(-x,y+1.938),.108,.096,z)
                    tube("iron",(x,y,z),(x,y+1.938,-z),.059,n=8)
                    box("iron",(x,y,z),(.289,.254,.316))
        for y in [.742,2.668,4.575,6.432]:
            for z in [-.719,.719]:
                box("frame",(0,y,z),(1.774,.119,.221))
                box("frame",(z,y,0),(.21,.119,1.714))
        tube("iron",(0,6.231,0),(0,6.948,0),1.079,n=24)
        box("hazard",(-.68,7.046,0),(4.064,.303,2.228))
        for k in range(5):
            box("cement",(-2.089,7.251+.209*k,0),(1.452,.196,1.903),.02)
        for s in [-1,1]:
            z=s*.792
            beam("hazard",(-1.287,7.214),(-.108,10.059),.192,.183,z)
            beam("hazard",(1.127,7.221),(-.108,10.058),.199,.183,z)
            tube("ink",(-.108,10.041,z),(-2.492,7.572,z),.037,n=8)
            tube("ink",(-.108,10.041,z),(8.804,12.917,z*.536),.026,n=8)
        with assembly((.978,7.399,0),roll=.543):
            for s in [-1,1]:
                for t in [-1,1]:
                    box("hazard",(4.63,s*.404,t*.413),(9.593,.107,.135),.006)
                for j in range(13):
                    x=j*.726
                    beam("iron",(x,s*.404*(-1)**j),(x+.727,-s*.404*(-1)**j),.071,.078,.413*s)
                    tube("frame",(x,.404*s,.41*(-1)**j),(x+.729,.404*s,-.41*(-1)**j),.041,n=8)
            box("hazard",(9.29,0,0),(.526,1.097,1.138))
        hoist(8.896,12.17,.122,2.881)
        cable((-1.671,7.981,-.147),(-.139,10.057,-.073),.31,.034)
        cable((-.139,10.057,-.073),(8.911,12.29,0),.467,.036)
        with assembly((-2.723,5.17,.582),yaw=pi):
            searchlight(0,0,0)
        with assembly((-.548,0,1.047)):
            ladder(7.242,.667,"hazard")
        box("frame",(-2.493,5.017,.038),(3.24,.216,2.349))
        box("teal",(-2.691,5.507,-.24),(2.568,.877,1.761))
        box("roof",(-2.642,6.801,-.148),(3.047,.144,2.27))
        for s in [-1,1]:
            transom(-2.691,6.326,s*.889-.24,2.595,.897,4,"iron")
            with assembly((-2.678+s*1.271,6.284,-.24),yaw=s*pi*.5):
                transom(0,0,.0,1.779,.886,3,"iron")


def machine_shop():
    roundhouse.roof()
    # Rolled back corrugated vehicle door with guide rails and a chain motor.
    tube("teal",(-3.399,3.529,6.57),(3.399,3.529,6.57),.275,n=20)
    for x in [-3.205,-1.917,1.917,3.205]:
        tube("iron",(x-.073,3.516,6.57),(x+.073,3.516,6.57),.316,n=16)
    for s in [-1,1]:
        x=s*3.669
        box("frame",(x,1.786,6.414),(.106,3.581,.248))
        box("hazard",(x,3.509,6.523),(.673,.661,.923),.044)
        tube("iron",(x,3.546,6.834),(x,3.546,7.046),.225,n=18)
        for y in [.419,.73,1.041,1.352]:
            box("zinc",(x,y,6.556),(.156,.061,.043))
        for z in [-5.779,-2.868,0,2.861,5.772]:
            box("cement",(s*6.949,1.713,z),(.457,3.506,.329))
            box("brick",(s*6.978,.468,z),(.531,1.109,.499))
        for z in [-2.38,0,2.38]:
            box("iron",(s*4.79,.514,z),(.194,.229,1.062))
            for dy in [.342,.654]:
                box("ink",(s*4.78,dy,z),(.29,.067,1.132))
    # Continuous service pit grating and tyre guides. Grate sits flush with the floor.
    box("ink",(0,.055,.093),(1.405,.014,10.357),0)
    for j in range(54):
        box("iron" if j%11 else "hazard",(0,.068,5.076-.19*j),(1.391,.028,.063),0)
    for s in [-1,1]:
        box("frame",(s*.716,.063,.013),(.087,.046,10.249),0)
    roundhouse.wing()
    service_crane()


def garage():
    foundation(14, 12, 3.24, "slab", "slab", False)
    for s in [-1, 1]:
        box("slab", (s * 5.182, 1.651, 6), (3.647, 3.32, 0.363))
        box("ochre", (s * 3.42, 1.651, 6.24), (0.314, 3.35, 0.255))
        for j in range(7):
            box(
                "ink",
                (s * 3.42, 0.184 + j * 0.445, 6.382),
                (0.327, 0.181, 0.03),
                roll=s * 0.265,
            )
        for z in [-5, 0, 5]:
            box("blue", (s * 4.274, 2.064, z), (0.281, 4.124, 0.304))
        box("ochre", (s * 4.25, 4.182, 0), (0.328, 0.283, 11.9))
        box("ochre", (s * 1.692, 0.055, 0), (0.126, 0.012, 11.9), 0)
        for z in [-3, 1.5]:
            pendant(s * 3, 6.796, z, 2.149)
    for x in [-5.57, 5.57]:
        tube("zinc", (x, 0.14, -5.589), (x, 3.98, -5.589), 0.13)
        tube("zinc", (x, 3.98, -5.589), (x * 0.51, 3.98, -5.589), 0.13)
        box("blue", (x * 0.47, 2.02, -5.775), (1.48, 2.54, 0.219))
        for z in [-3.28, 0.04, 3.28]:
            box("stripe", (x * 0.88, 1.024, z), (0.352, 2.04, 0.352))
            box("ink", (x * 0.88, 1.984, z), (0.386, 0.182, 0.386))
    for x in [-5.67, 5.67]:
        counter(x, -4.412, 2.14, "stripe")
    service_bay()
    for side in [-1,1]:
        for i in range(3):
            xx = side * (3.745 + 0.309 * i)
            tube(
                ["stripe", "zinc", "ochre"][i],
                (xx, 0.04, -5.571),
                (xx, 3.55, -5.571),
                0.103,
            )
            for yy in [0.29, 1.31, 2.93]:
                tube("ink", (xx, yy, -5.571), (xx, yy + 0.112, -5.571), 0.137)
    machine_shop()
    save("garage")
    roundhouse.extractor()
    paint_shop.fit_out()
    service_rig.build()


def windcatcher(x,y,z,w,h):
    # Open wind scoops face all directions. The timber dividers run to the shafts.
    with assembly((x,y,z)):
        for i in range(4):
            with assembly((0,0,0),yaw=.5*pi*i):
                box("clay",(0,h*.25,w*.405),(w,h*.52,w*.19))
                box("sand",(-w*.427,h*.75,w*.414),(w*.162,h*.502,w*.162))
                for j in [-1,0,1]:
                    box("timber",(j*w*.206,h*.712,w*.253),(.077,h*.533,w*.458))
                box("ink",(0,h*.728,w*.154),(w*.671,h*.451,.094))
                for k in range(3):
                    box("jade",(0,h*.552+k*.143,w*.484),(w*.848,.061,.076))
                box("plank",(0,h-.135,w*.451),(w+.304,.137,.223))
        for yy,width,mat in [(h*.448,w+.186,"clay"),(h*.479,w+.214,"teal"),(h,w+.381,"sand"),(h+.179,w+.127,"clay")]:
            box(mat,(0,yy,0),(width,.166,width),.025)


def caravanserai():
    # One of the old workshops stood in the lee of a trading inn. Reloading
    # equipment is stored behind the arcades; textiles and copperware face the sun.
    for s in [-1,1]:
        x=s*6.764
        box("clay",(x,2.327,6.751),(.792,4.667,2.805),.065)
        for xx in [s*6.496,s*2.171]:
            for y,h,r,mat in [(.233,.529,.57,"slab"),(.448,.317,.452,"sand"),(.636,2.377,.359,"clay"),(2.907,.226,.437,"jade"),(3.128,.21,.491,"sand")]:
                tube(mat,(xx,y-.326 if y<.27 else y,7.953),(xx,y+h,7.953),r,n=8)
            box("clay",(xx,3.866,7.953),(.781,1.416,.808))
            box("sand",(xx,4.149,7.954),(.218,1.211,1.128))
        for xx in [s*6.796,s*2.163]:
            box("sand",(xx,1.527,5.536),(.943,3.149,.691))
        with assembly((7.153*s,0,-.267),yaw=pi*.5*s):
            for xx in [-2.536,.593,3.406]:
                box("timber",(xx,2.863,0),(1.694,1.347,.162))
                for j in range(2):
                    shutter(xx-.389+.778*j,2.863,.124,.747,1.263,"teal")
                box("plank",(xx,3.59,.201),(2.267,.092,.928),tilt=.247)
            drain(-3.963,4.654,.161,"frame")
    for i in range(3):
        x=(i-1)*4.329
        arch(x-1.836,x+1.836,3.135,1.117,4.693,7.944,.671,"clay","sand",17)
        for s in [-1,1]:
            box("jade",(x+s*1.508,4.249,8.31),(.347,.349,.079),.01,roll=pi/4)
    box("sand",(0,4.796,6.655),(14.297,.301,3.406),.047)
    for i in range(24):
        x=(i-11.5)*.58
        box("timber",(x,4.594,7.005),(.143,.172,3.627+.131*sin(9.12*i)),.009)
        if i%3:
            box("marine",(x,4.826,8.371),(.202,.149,.09),0,roll=pi/4)
    # The counting rooms and roof terrace were built in stages, on different axes.
    with assembly((-.987,4.84,1.038)):
        with assembly((0,0,3.211)):
            facade(11.491,3.511,"sand",[(.0,1.882,.0,2.493)]+[(x,1.337,.672,2.591) for x in [-4.464,-2.219,2.218,4.462]])
            for k in range(-2,3):
                x=2.222*k
                if k==0:continue
                transom(x,1.629,0,1.345,1.92,2,"timber","pane")
                for j in range(5):
                    box("timber",(x+.311*(j-2),1.64,.117),(.062,1.984,.081))
                for j in range(3):
                    box("timber",(x,1.357+j*.326,.117),(1.426,.047,.119))
                for dx in [-.597,.597]:
                    beam("timber",(x+dx,2.169),(x+dx,2.713),.106,1.113,.542)
                box("plank",(x,2.818,.573),(1.829,.112,1.217),tilt=.158)
        for s in [-1,1]:
            with assembly((s*5.666,0,.031),yaw=s*pi/2):
                slots=[(-1.829,1.82,.0,2.581)] if s<0 else [(-1.559,1.541,1.093,2.685)]
                slots.append((1.027,1.542,1.093,2.685))
                facade(5.973,3.489,"clay",slots)
                for x,w,a,b in slots:
                    if a>.0:
                        transom(x,1.881,0,w,b-a,3,"timber","pane")
                        if s>0 and x<0:shutter(x,1.883,.129,1.524,1.68,"jade")
        box("sand",(0,1.811,-2.939),(11.51,3.462,.489))
        box("clay",(0,3.558,.073),(11.743,.283,6.794))
        box("sand",(0,3.711,.1),(11.892,.173,6.881))
        for s in [-1,1]:
            for i in range(14):
                tube("timber",(-5.353+i*.821,3.363,s*3.23),(-5.353+i*.821,3.363,s*3.846),.094,n=9)
    windcatcher(-4.42,8.559,-.172,2.991,5.117)
    windcatcher(2.199,8.589,-.807,2.316,3.754)
    box("clay",(5.831,5.369,.359),(2.314,1.077,6.959))
    for x in [5.336,6.421]:
        tube("teal",(x,5.869,1.827),(x,7.956,1.827),.467,n=14)
        for y in [6.132,7.259,7.813]:
            tube("iron",(x,y,1.827),(x,y+.116,1.827),.511,n=14)
    veranda(-6.743,6.816,4.952,7.992,"timber",1.067,1.118)
    for s in [-1,1]:
        with assembly((s*6.756,4.94,6.172),yaw=pi*.5):
            veranda(-1.83,1.731,0,0,"timber")
        box("timber",(s*5.946,6.871,6.597),(.149,3.876,.152))
        tube("brass",(s*5.946,8.69,6.597),(s*5.946,8.97,6.597),.166,.03)
    cable((-5.938,8.638,6.587),(5.939,8.638,6.587),1.043,.026)
    for i in range(19):
        x=(i-9)*.578
        y=7.586+1.041*(x/5.94)**2
        panel(["jade","stripe","canvas","oxide"][i%4],[(x-.23,y),(x+.23,y),(x+.043,y-.508-.124*sin(i))],6.59,.026)
    for x,y,w,h,idx in [(-4.741,5.327,1.379,1.87,0),(-3.237,5.268,1.164,1.614,1),(4.269,5.447,1.922,1.657,5)]:
        with assembly((x,y,8.517)):
            hanging(idx,w,h)

    for side in [-1,1]:
        for j in range(3):
            x=side*(2.91+j*.612)
            pendant(x,4.523,6.681,.681+.442*sin(.87*x))
            for i in range(3):
                z=5.971+.817*i
                tube("brass" if j%2 else "clay",(x,.042,z),(x,.496,z),.132,.289,n=12)
                tube("brass" if j%2 else "clay",(x,.49,z),(x,.703,z),.293,.113,n=12)
                tube("sand",(x,.699,z),(x,.778,z),.106,.149,n=12)
    # The patched roof over the shipping doors and its watch mirror.
    with assembly((0,0,-5.206),yaw=pi):
        iron_door(0,0,3.724,3.368,"timber")
        box("timber",(0,3.662,.693),(4.743,.201,1.568),tilt=.269)
        for x in [-5.058,-3.292,3.538,5.275]:
            transom(x,2.893,0,1.43,1.189,3,"teal")
        with assembly((6.17,0,0)):
            ladder(4.863)


def exchange():
    # Adobe exchange with an arcaded loading courtyard.
    foundation(14, 10, 4.67, "plaster", "slate", False)
    for side in [-1, 1]:
        x = side * 4.46
        wall("plaster", x - 2.56, x + 2.56, 0, 4.69, 5, 0.51)
        for dx in [-1.82, 1.82]:
            box("brick", (x + dx, 2.65, 5.275), (0.72, 5.33, 0.97))
            box("slate", (x + dx, 5.312, 5.275), (0.97, 0.25, 1.16))
        box("timber", (x, 2.44, 5.32), (2.36, 2.89, 0.11))
        for k in range(6):
            box("jade", (x - 0.931 + 0.373 * k, 2.43, 5.42), (0.334, 2.66, 0.14))
        for y in [1.59, 3.27]:
            box("iron", (x, y, 5.521), (2.25, 0.137, 0.075))
        for z in [-4.63, -1.82, 1.21, 4.52]:
            box("brick", (side * 6.86, 2.553, z), (0.68, 5.12, 0.63))
            beam("timber", (side * 6.61, 2.96), (side * 5.29, 4.425), 0.158, 0.19, z)
            box("timber", (0, 4.411, z), (14.89, 0.232, 0.253))
    box("plaster", (0, 4.71, 0), (14.26, 0.253, 10.38))
    wall("brick", -1.95, 1.95, 3.17, 4.74, 5, 0.49)
    doorway(0, 5, 3.84, 3.19, "timber")
    caravanserai()
    trading_house.base()
    for z in [-2.1, 2.38]:
        pendant(0, 4.6, z, 1.51)
    runner(0, 2.075, 2.784, 4.82, "jade")
    counter(0, -1.217, 6.39, "timber")
    exchange_cases()
    for x in [-5.89, 5.89]:
        for k in range(3):
            y = 0.326 + k * 0.561
            box("plank", (x, y, -3.523), (1.22, 0.546, 1.6))
            for dx in [-0.394, 0.394]:
                box("iron", (x + dx, y, -3.523), (0.084, 0.559, 1.629))
    pavement(14.74,5.296,3.477,12,'sand')
    save("exchange")
    trading_house.offices()
    trading_house.chart_pin()


def medic_mark(x,y,z,size=.973):
    for w,h in [(.342,1.),(1.,.342)]:
        box("teal",(x,y,z),(size*w,size*h,.066 if w==1 else .062),.017)


def infirmary():
    # A pre-collapse streamline pumping station, converted to a field hospital.
    # The round stair drum and shaded ward retain the old ceramic green belt courses.
    ward.stairwell()
    with assembly((1.468,4.108,-.28)):
        box("slab",(0,.073,0),(6.967,.241,6.598))
        for s in [-1,1]:
            with assembly((0,0,s*3.128),yaw=pi if s<0 else 0):
                facade(6.435,3.118,"milk",[(-1.43,2.447,.858,2.491),(1.426,2.447,.858,2.491)])
                for x in [-1.43,1.426]:
                    transom(x,1.674,0,2.446,1.633,5,"jade","pane")
                    for i in range(4):
                        box("blue",(x,2.412-.132*i,.117),(2.477,.073,.289),tilt=.26)
                box("teal",(0,.669,.054),(6.516,.217,.13))
                box("zinc",(0,2.594,.227),(6.656,.122,.761))
                drain(-2.917,3.139,.249)
            with assembly((s*3.178,0,0),yaw=s*pi*.5):
                slots=[(-1.267,1.663,.909,2.49)]
                if s>0:slots.append((1.267,1.663,.909,2.49))
                else:slots.append((1.789,1.942,0.,2.621))
                facade(5.774,3.093,"plaster",slots)
                for x,w,base,h in slots:
                    if base>0:
                        transom(x,1.689,0,w,1.587,3,"teal","pane")
                        if s>0:air_conditioner(x,.491,0)
                    else:doorway(x,.0,1.942,2.623,"jade")
        box("teal",(0,3.056,0),(6.84,.218,6.417))
        box("slab",(0,3.236,0),(7.121,.182,6.688))
        with assembly((2.799,3.147,-2.638),yaw=.62):
            aerial(3.972)
    # Ambulance entrance. Cantilevered concrete visor and a lamp let the medic
    # wheel the stretcher out into the shade without crossing a threshold.
    box("cement",(.54,3.491,5.482),(12.349,.187,3.333),.062)
    box("teal",(.54,3.614,7.071),(12.358,.237,.22),.036)
    for s in [-1,1]:
        tube("jade",(s*5.511,.03,6.633),(s*5.511,3.558,6.633),.167,n=18)
        box("slab",(s*5.511,.17,6.633),(.514,.34,.527))
        for y in [.646,.95,1.257]:
            tube("paper",(s*5.511,y,6.633),(s*5.511,y+.151,6.633),.179,n=18)
        box("light",(s*2.629,3.361,5.617),(.156,.047,2.171))
        box("zinc",(s*1.147,1.303,4.272),(.161,2.61,.163))
        for z in [4.573,5.329,6.069]:
            box("zinc",(s*2.211,3.347,z),(3.406,.122,.129))
    box("slab",(0,-.061,5.977),(11.353,.218,4.016))
    for i in range(6):
        box("zinc",(-5.112+i*1.029,.054,7.811),(.907,.016,.175),0)
    # Oxygen manifold, emergency generator exhaust and shaded waiting bench.
    for i in range(5):
        x=-6.469+i*.388
        tube("teal" if i%2 else "zinc",(x,0,4.541),(x,1.762,4.541),.169,n=14)
        tube("zinc",(x,1.762,4.541),(x,1.883,4.541),.169,.074,n=14)
        tube("brass",(x,1.883,4.541),(x,2.176,4.541),.031,n=8)
    pipe([(-6.668,2.165,4.54),(-4.386,2.165,4.54),(-4.294,2.447,4.52),(-4.216,2.572,4.002)],.061,"zinc")
    for y in [.79,1.563]:
        box("frame",(-5.672,y,4.772),(2.18,.096,.058))
    for x in [-4.382,-1.893]:
        box("teal",(x,.241,5.384),(.115,.412,.504))
    box("timber",(-3.147,.495,5.381),(2.968,.103,.641))
    for z in [-3.369,-1.818]:
        x=5.226
        pipe([(x,.128,z),(x,3.046,z),(x+.159,3.599,z),(x+.16,4.499,z),(x-.211,4.688,z),(x-1.271,4.688,z)],.163,"zinc")


def clinic():
    # Tiled infirmary with an air intake above the treatment rooms.
    ward.admission()
    for side in [-1, 1]:
        x = side * 3.023
        wall("plaster", x - 2, x + 2, 0, 1.18, 4)
        wall("plaster", x - 2, x + 2, 2.56, 3.88, 4)
        for dx in [-1.674, 1.674]:
            box("plaster", (x + dx, 1.86, 4), (0.663, 1.46, 0.25))
        window(x, 4, 2.718, 4, "blue")
        for dx in [-1.761, 1.761]:
            box("blue", (x + dx, 1.81, 4.19), (0.119, 3.62, 0.185))
    infirmary()
    doorway(0, 4, 2.081, 2.721, "blue")
    wall("jade", -1.12, 1.12, 2.66, 3.88, 4)
    box("slab", (0, 3.935, 0), (10.763, 0.217, 8.584))
    box("jade", (0, 4.068, 0), (10.876, 0.144, 8.68))
    for y, h, r, mat in [
        (4.135, 1.472, 1.453, "plaster"),
        (5.607, 0.16, 1.534, "blue"),
        (6.77, 0.203, 1.515, "jade"),
    ]:
        tube(mat, (-2.911, y, -1.72), (-2.911, y + h, -1.72), r, n=32)
    for i in range(20):
        a = i * pi / 10
        box(
            "timber",
            (-2.911 + 1.332 * cos(a), 6.26, -1.72 + 1.332 * sin(a)),
            (0.434, 1.068, 0.077),
            yaw=0.87 - a,
        )
    tube("jade", (-2.911, 6.952, -1.72), (-2.911, 7.84, -1.72), 1.671, 0.213, n=32)
    counter(-0.24, -1.375, 3.43, "jade")
    pendant(0, 3.818, 0.059, 0.931)
    with assembly((2.229,3.184,-3.837)):
        frame(15,.567,"jade")
    # One treatment bay, supply lockers opposite it and a wheeled instrument tray.
    tube("zinc", (-4.789, 2.66, -0.61), (-1.848, 2.66, -0.61), 0.036)
    tube("zinc", (-1.848, 2.66, -0.61), (-1.848, 3.87, -0.61), 0.028)
    surgery()
    box("blue", (-1.93, 1.058, -2.154), (0.143, 2.041, 3.052))
    for side in [-1, 1]:
        xx = -3.218 + 0.816 * side
        for z in [-2.56, -1.802]:
            tube("ink", (xx, 0.156, z - 0.052), (xx, 0.156, z + 0.052), 0.104)
            tube("zinc", (xx, 0.226, z), (xx, 0.766, z), 0.033)
            tube("zinc", (xx, 0.248, z), (-3.218 - side * 0.816, 0.715, z), 0.021)
    box("zinc", (-3.218, 0.766, -2.18), (2.156, 0.13, 0.916), 0.045)
    box("jade", (-2.879, 0.931, -2.18), (1.471, 0.203, 0.886), 0.055)
    box("jade", (-3.948, 1.057, -2.18), (0.713, 0.20, 0.885), 0.053, roll=-0.39)
    box("paper", (-3.971, 1.211, -2.18), (0.53, 0.13, 0.621), 0.038, roll=-0.39)
    tube("zinc", (-3.841, 0.05, -2.925), (-3.841, 2.485, -2.925), 0.026)
    tube("zinc", (-4.134, 2.481, -2.925), (-3.545, 2.481, -2.925), 0.022)
    box("paper", (-3.621, 2.222, -2.922), (0.235, 0.439, 0.101), 0.03)
    box("blue", (-3.621, 2.181, -2.861), (0.158, 0.084, 0.022))
    for k in range(3):
        x = 2.464 + k * 0.839
        box("blue", (x, 1.387, -3.411), (0.814, 2.68, 0.764), 0.037)
        for i in range(2):
            y = 0.747 + i * 1.296
            box("jade", (x, y, -3.022), (0.748, 1.238, 0.085), 0.012)
            for j in range(5):
                box("ink", (x, y + 0.226 + 0.055 * j, -2.976), (0.404, 0.022, 0.011))
            box("zinc", (x + 0.246, y, -2.918), (0.053, 0.255, 0.088))
    for y in [0.21, 0.76, 1.21]:
        box("zinc", (2.861, y, -1.413), (1.23, 0.067, 0.67))
    for x in [2.315, 3.405]:
        for z in [-1.67, -1.155]:
            tube("iron", (x, 0.092, z), (x, 1.37, z), 0.023)
            tube("ink", (x, 0.123, z - 0.035), (x, 0.123, z + 0.035), 0.075)
    for i in range(4):
        x = 2.498 + 0.25 * i
        tube("paper", (x, 1.245, -1.497), (x, 1.498, -1.497), 0.089)
        label(12+i%2,x,1.293,-1.497,.092,.137,.329*sin(i))
        tube("blue", (x, 1.498, -1.497), (x, 1.546, -1.497), 0.081)
    for x in [-1.17, 0, 1.17]:
        box("jade", (x, 1.313, -3.54), (1.136, 2.505, 0.567))
        for i in range(6):
            y = 0.284 + i * 0.394
            box("paper", (x, y, -3.233), (1.077, 0.362, 0.065))
            box("ink", (x, y, -3.183), (0.241, 0.041, 0.059))
    save("clinic")
    ward.contents()
    ambulance()
    save("ambulance")
    tin()
    save("pharmacy_tin")


def gravity_feed():
    # Refill tower. Fuel now runs by gravity from the old railway loading equipment.
    for j in range(2):
        x,z=(7.207 if j==0 else -7.916),-10.139
        height=12.417-j*3.419
        with assembly((x,0,z)):
            tube("slab",(0,-.271,0),(0,.74,0),3.052,n=36)
            tube("oxide" if j else "milk",(0,.559,0),(0,height,0),2.746,n=36)
            for y in [.705,1.329,height*.485,height*.733,height-.937,height]:
                tube("iron",(0,y,0),(0,y+.108,0),2.793,n=36)
            tube("teal" if j==0 else "milk",(0,height-.828,0),(0,height-.294,0),2.763,n=36)
            tube("frame",(0,height+.03,0),(0,height+.841,0),2.804,.761,n=36)
            tube("iron",(0,height+.84,0),(0,height+1.213,0),.392,n=14)
            tube("zinc",(0,height+1.176,0),(0,height+1.297,0),.531,n=14)
            for k in range(24):
                a,b=pi*k/12,pi*(k+1)/12
                x1,z1=2.712*cos(a),2.712*sin(a)
                x2,z2=2.712*cos(b),2.712*sin(b)
                tube("hazard",(x1,height,z1),(x1,height+1.223,z1),.027,n=8)
                for dy in [.636,1.21]:
                    tube("hazard",(x1,height+dy,z1),(x2,height+dy,z2),.034,n=8)
                if k%3==0:
                    tube("zinc",(x1*1.012,.809,z1*1.012),(x1*1.012,height,z1*1.012),.066,n=8)
            with assembly((-2.746,0,0),yaw=-pi/2):
                ladder(height,.686,"hazard")
                for h in range(2,int(height)):
                    for q in range(7):
                        a,b=q*pi/7,(q+1)*pi/7
                        tube("frame",(.539*cos(a),h,.146+.798*sin(a)),(.539*cos(b),h,.146+.798*sin(b)),.032,n=6)
            for angle in [-.31,.49]:
                with assembly((0,0,0),yaw=angle):
                    pipe([(0,height+.878,0),(0,height+.88,2.668),(0,height+.341,3.165),(0,1.162,3.165),(0,.476,2.735),(0,.487,1.96)],.138,"frame")
    for s in [-1,1]:
        x=s*6.366
        box("frame",(x,2.537,-.56),(.251,5.299,9.967),.05)
        for z in [-4.821,-2.942,-.931,1.042,3.101]:
            box("marine",(x-s*.157,2.624,z),(.128,4.809,1.893))
            for i in range(8):
                box("frame",(x-s*.243,2.489,z+(i-3.5)*.227),(.065,4.717,.057),0)
        for zz in [4.269,-5.47]:
            box("chipped",(x,.573,zz),(.933,1.481,1.131))
            box("frame",(x,3.07,zz),(.459,3.934,.466))
        for z in [-.466,.672]:
            pipe([(s*6.37,.83,z),(s*5.86,.83,z),(s*5.47,1.137,z),(s*5.473,3.643,z),(s*5.126,4.311,z),(s*4.337,4.311,z)],.139,"oxide")
            box("hazard",(s*5.323,2.683,z),(.207,.232,.202))
        for z in [-4.25,4.255]:
            for j in range(6):
                box("ink",(s*4.812,4.639,z-.511+.209*j),(.663,.312,.116),0,roll=.232)
    with assembly((-6.278,0,.061),yaw=-pi/2):
        for s in [-1,1]:
            z=s*2.414
            with assembly((z,0,0),yaw=0):
                for x in [-1.48,1.499]:
                    box("chipped",(x,.648,1.297),(.64,1.521,2.324))
                tube("teal" if s>0 else "rust",(-2.193,1.672,1.292),(2.183,1.672,1.292),1.018,n=24)
                for xx in [-2.251,2.254]:
                    tube("frame",(xx*.937,1.672,1.292),(xx,1.672,1.292),1.044,.867,n=24)
                    tube("zinc",(xx,1.672,1.292),(xx*1.069,1.672,1.292),.274,n=12)
                for j in range(4):
                    xx=j-1.498
                    tube("iron",(xx-.037,1.672,1.292),(xx+.037,1.672,1.292),1.069,n=24)
        box("iron",(0,3.299,1.301),(10.041,.191,2.833))
        veranda(-4.973,4.976,3.411,2.652,"hazard")
        for x in [-4.87,-2.427,.012,2.442,4.886]:
            for j in range(2):
                box("frame",(x,1.662,.147+j*2.47),(.162,3.388,.162))
        with assembly((3.388,0,2.734)):
            ladder(3.379,.636)
        with assembly((-.483,3.403,.292)):
            ladder(2.13,.681)
        for j in range(3):
            pipe([(-5.449,.144,1.461+j*.315),(-5.449,2.977+j*.174,1.462+j*.315),(-4.923,3.516+j*.176,1.461+j*.315),(-4.258,3.513+j*.177,.993),(-4.265,4.445,.147)],.147,"oxide")
    wash_house.booth()
    # Twin gravity lines follow the outside of the eastern portal. Access
    # beneath the truss stays high enough for a long gun on a raised mount.
    for sign in [-1,1]:
        x = sign * 5.39
        for u in [-.216, .216]:
            for v in [-.23, .23]:
                box("frame",(x+u,3.327,-6.138+v),(.091,6.86,.109))
                box("slab",(x+u,.113,-6.138+v),(.326,.6,.36))
            for j in range(5):
                y=.46+1.227*j
                tube("iron",(x+u,y,-6.369),(x+u,y+1.227,-5.913),.035,n=7)
        box("iron",(x,6.072,-6.138),(.725,.317,.706))
        for j in range(2):
            a=sign*(4.733+.53*j)
            b=sign*(7.207 if sign>0 else 7.916)
            z=-9.63+.637*j
            pipe([(b,6.717,z),(a+.362*sign,6.717,z),(a,6.717,z+.345),
                  (a,6.717,-3.116),(a,6.414,-2.80),(a,4.281,-2.80)],.144,"rust")
            for w in [-7.98,-5.798,-3.834]:
                tube("iron",(a,6.717,w),(a,6.717,w+.135),.204,n=14)
        cable((7.204 if sign>0 else -7.913,12.542 if sign>0 else 9.146,-10.14),
              (-2.702,10.489,2.951),1.073,.029)
    for z in [-6.365,-5.907]:
        for y in [5.853,6.56]:
            box("frame",(0,y,z),(11.254,.116,.087))
        for i in range(19):
            beam("iron",(-5.344+.556*i,5.838),(-4.788+.556*i,6.552),.063,.063,z)
    for s in [-1,1]:
        for i in range(4):
            with assembly((s*3.863,.0,-8.386-i*1.573)):
                tube("iron",(0,-.192,0),(0,.857,0),.151,n=10)
                tube("hazard",(0,.353,0),(0,.667,0),.156,n=10)
                tube("zinc",(0,.856,0),(0,.913,0),.144,.077,n=10)
    # Cracked concrete apron, rails and embedded drainage across both entrances.
    box("asphalt",(0,-.143,0),(7.735,.314,16.343),.039)
    for z in [-5.934,5.934]:
        box("ink",(0,.023,z),(6.912,.019,.369),0)
        for i in range(40):
            box("zinc",((i-19.5)*.173,.036,z),(.077,.016,.349),0)
    for s in [-1,1]:
        for j in range(8):
            box("hazard",(s*2.149,.023,-6.468+j*1.864),(.125,.017,.824),0)


def depot():
    # Drive-through ammunition depot. Leave the lane at grade.
    for s in [-1, 1]:
        x = 4.891 * s
        box("slab", (x, 0.121, 0), (2.464, 0.32, 10.434), 0.073)
        for z in [-3.874, 3.874]:
            box("jade", (x, 2.565, z), (0.46, 5.12, 0.46))
            for dx in [-1, 1]:
                beam("jade", (x, 3.72), (x + dx * 1.67, 5.054), 0.245, 0.32, z)
            for i in range(5):
                box(
                    "paper" if i % 2 else "stripe",
                    (x, 0.56 + i * 0.303, z),
                    (0.47, 0.285, 0.474),
                )
        for z in [-1.791, 1.791]:
            # Articulated loading arm and hoist drum.
            tube("ink", (x, 0.271, z), (x, 0.59, z), 0.73, n=24)
            tube("ochre", (x, 0.49, z), (x, 2.46, z), 0.456, n=24)
            tube("zinc", (x, 2.463, z), (x, 3.58, z), 0.256, n=24)
            beam("ochre", (x, 3.58), (x * 0.58, 3.989), 0.291, 0.372, z)
            tube(
                "iron", (x * 0.58, 3.989, z - 0.35), (x * 0.58, 3.989, z + 0.35), 0.293
            )
            tube("ink", (x * 0.58, 3.947, z), (x * 0.58, 3.354, z), 0.04)
            for k in range(5):
                tube("iron", (x, 0.68 + k * 0.309, z), (x, 0.756 + k * 0.309, z), 0.486)
        box("stripe", (s * 7.02, 5.342, 0), (0.223, 0.613, 12.18))
        for z in [-2.34, 2.34]:
            box("light", (s * 2.817, 4.904, z), (0.25, 0.087, 3.283))
    for z in [-5.93, -3.874, 0, 3.874, 5.93]:
        box("iron", (0, 5.113, z), (14.04, 0.29, 0.247))
    box("roof", (0, 5.374, 0), (14.088, 0.116, 12.131))
    for z in [-5.99, 5.99]:
        box("stripe", (0, 5.38, z), (14.26, 0.62, 0.226))
    gravity_feed()
    for x in [-4.57, 0, 4.57]:
        for z in [-3.726]:
            box("blue", (x, 5.971, z), (4.33, 0.092, 3.47), tilt=0.276)
            for j in range(8):
                box(
                    "zinc",
                    (x - 2.143 + j * 0.611, 6.014, z + 0.013),
                    (0.043, 0.042, 3.476),
                    tilt=0.276,
                )
            for xx in [x - 1.875, x + 1.875]:
                box("iron", (xx, 5.878, z - 1.393), (0.126, 0.919, 0.125))
    save("depot")
    wash_house.interior()


for build in [lodge, market, armory, guild, workshop, garage, exchange, clinic, depot]:
    build()

lado_streets()
save("streets")
pump_station()
save("pump")
pump_fan()
save("rotor")

# Overhead feeder follows the town blocks. One continuous curve per conductor.
poles=[(-35,-23),(-16,-30),(-7.8,-32.2),(10.13,-32.5),(25,-26.2),(36,-9.029),(37.25,5.72),(33.83,24.973),(26.2,29.51),(11,30.417),(-8.79,27.2),(-10.346,21.7),(-11.46,4.57),(-19,4.076),(-34.703,3.019),(-35,-23)]
for x, z in poles[:-1]:
    tube("timber", (x, -0.4, z), (x, 8.39, z), 0.164, 0.101, n=12)
    tube("slab", (x, -0.18, z), (x, 0.87, z), 0.219, n=12)
    for h in [6.62, 7.46]:
        box("iron", (x, h, z), (2.36, 0.126, 0.137))
        for d in [-1, 1]:
            tube("ink", (x, h - 0.42, z), (x + d * 0.72, h, z), 0.028, n=8)
            tube("jade", (x + d, h, z), (x + d, h + 0.252, z), 0.062, n=10)
    for s in [-1, 1]:
        tube("zinc", (x, 4.2, z), (x + s * 0.396, 4.71, z), 0.036)
        tube("ink", (x + s * 0.396, 4.71, z), (x + s * 0.396, 4.538, z), 0.09, 0.265)
        tube("light", (x + s * 0.396, 4.538, z), (x + s * 0.396, 4.511, z), 0.222)


def north_gate():
    # An old overhead inspection gantry is now the settlement's last working checkpoint.
    for s in [-1,1]:
        with assembly((s*4.342,0,-28.838)):
            box("cement",(0,1.342,0),(1.352,2.987,2.679),.099)
            box("chipped",(0,2.863,0),(1.503,.197,2.909))
            with assembly((0,0,-1.363),yaw=pi):
                box("teal",(0,1.815,.028),(.89,1.431,.113))
                box("ink",(0,2.162,.105),(.639,.321,.092))
                for y in [1.239,1.347,1.451]:
                    box("ink",(0,y,.106),(.534,.064,.056))
                for dx in [-.477,.477]:
                    pipe([(dx,2.738,-.02),(dx,2.617,.162),(dx,.689,.168),(dx*.467,.638,.169),(dx*.467,.503,-.037)],.038,"zinc")
            box("frame",(-s*.606,3.987,-.637),(.391,2.238,.473))
            for y,mat in [(4.31,"redlight"),(3.72,"glass")]:
                tube("ink",(-s*.606,y,-.862),(-s*.606,y,-1.107),.214)
                tube(mat,(-s*.606,y,-1.095),(-s*.606,y,-1.135),.148)
        with assembly((s*6.569,.024,-29.245),yaw=s*.059):
            sandbags(4,4)
        for j in range(4):
            box("iron",(s*(4.126+j*.879),5.123,-27.36),(.138,.151,3.84))
        box("iron",(5.457*s,5.192,-27.407),(3.056,.126,3.824))
        with assembly((s*4.16,5.268,-27.258),yaw=pi*.5):
            veranda(-1.414,1.691,0,0)
    # Two different runs connect the guard room and the apartment loading bay.
    for x in [-5.78,5.94]:
        # The loading stair takes the inside bay of the west gantry.
        inner=-27.587 if x<0 else -26.671
        for z in [inner,-29.139]:
            box("iron",(x,2.597,z),(.137,5.205,.138))
        beam("iron",(x,2.977),(x*.698,5.178),.154,.213,inner)
        if x<0:
            with assembly((x,4.968,inner),yaw=-pi*.5):
                beam("iron",(0,-1.414),(1.852,.044),.121,.166,0.)
    veranda(-6.151,6.097,6.436,-29.659,"iron",1.082)
    veranda(-6.151,5.251,6.436,-28.029,"iron",1.082)
    box("frame",(0,6.411,-28.943),(12.263,.112,1.875))
    with assembly((-5.77,4.983,-28.617),yaw=pi):
        ladder(1.47,.685,"hazard")
    watchtower.gate_stair()
    for x in [-3.354,3.354]:
        box("frame",(x,6.407,-29.874),(.851,.165,1.141))
        tube("iron",(x,6.461,-30.036),(x,6.579,-30.036),.339,n=22)
        for dx in [-.279,.279]:
            tube("iron",(x+dx,5.433,-29.121),(x+dx,6.361,-30.271),.059,n=9)
    cable((-5.862,7.369,-29.641),(6.77,10.927,-22.506),1.023,.028)
    cable((-.16,6.28,-28.738),(4.131,4.73,-29.648),.486,.036)
    cable((-5.804,7.387,-29.652),(-8.99,10.934,-20.314),1.431,.026)
    with assembly((0,7.104,-29.531)):
        razor_wire(4.83)
    # Hinged steel gates parked on either side of the open carriageway.
    for side in [-1,1]:
        with assembly((3.704*side,0,-29.596),yaw=1.502*side):
            box("marine",(1.587*side,1.38,0),(3.23,2.593,.119))
            for x in [.11,1.581,3.086]:
                box("frame",(x*side,1.38,0),(.137,2.63,.236))
            for y in [.13,2.603]:
                box("iron",(1.585*side,y,0),(3.217,.178,.237))
            beam("iron",(.05*side,.119),(3.079*side,2.617),.118,.243,0)
            for j in range(15):
                box("marine",((.133+.204*j)*side,1.385,0),(.088,2.331,.165),0)


def conductor(x, z, xx, zz, dx, h):
    def knot(t):
        return (
            x + (xx - x) * t + dx,
            h - hypot(xx - x, zz - z) * 0.044 * 4 * t * (1 - t),
            z + (zz - z) * t,
        )

    for k in range(12):
        tube("ink", knot(k / 12), knot((k + 1) / 12), 0.022, n=6)


for start, end in pairwise(poles):
    for dx, h in [(-1, 7.69), (1, 7.69), (-1, 6.83)]:
        conductor(*start, *end, dx, h)

# Water tower, south gate
x, z = -16.1, 27.5
for s in [-1, 1]:
    for t in [-1, 1]:
        xx, zz = x + s * 2.07, z + t * 2.07
        tube("slab", (xx, -0.24, zz), (xx, 0.86, zz), 0.39, n=8)
        tube("iron", (xx, 0.6, zz), (xx, 7.41, zz), 0.132, n=12)
        for y in [0.8, 3.96]:
            tube("iron", (xx, y, zz), (x - s * 2.07, y + 3.25, zz), 0.061, n=8)
            tube("iron", (xx, y, zz), (xx, y + 3.25, z - t * 2.07), 0.061, n=8)
    tube(
        "zinc", (x + s * 0.296, 0.25, z + 3.21), (x + s * 0.296, 8.28, z + 3.21), 0.041
    )
for i in range(26):
    tube(
        "zinc",
        (x - 0.296, 0.46 + i * 0.297, z + 3.21),
        (x + 0.296, 0.46 + i * 0.297, z + 3.21),
        0.023,
        n=8,
    )
tube("blue", (x, 7.13, z), (x, 11.12, z), 3.028, n=40)
tube("roof", (x, 11.1, z), (x, 12.88, z), 3.34, 0.199, n=40)
for y in [7.16, 8.22, 9.52, 10.94]:
    tube("iron", (x, y, z), (x, y + 0.138, z), 3.12, n=40)
tube("canvas", (x, 9.12, z), (x, 9.46, z), 3.042, n=40)
# North approach. Keep the full carriageway clear below the inspection gantry.
for x in [-4.326, 4.326]:
    box("slab", (x, 0.391, -28.813), (0.957, 1.179, 1.342))
    for z in [-29.264, -28.362]:
        box("iron", (x, 3.538, z), (0.243, 5.468, 0.197))
        beam("iron", (x, 3.763), (x * 0.706, 5.131), 0.159, 0.151, z)
    for j in range(7):
        box(
            "iron",
            (x, 1.121 + 0.815 * j, -28.813),
            (0.135, 0.091, 1.19),
            tilt=0.714 * (-1) ** j,
        )
    box("ochre", (x, 1.913, -29.399), (0.394, 1.664, 0.067))
    for k in range(5):
        box("ink", (x, 1.251 + 0.322 * k, -29.451), (0.401, 0.139, 0.038), roll=0.235)
for h in [5.154, 6.362]:
    box("iron", (0, h, -28.813), (9.812, 0.158, 1.367))
for x in [-3.322, 3.322]:
    box("light", (x, 5.054, -28.84), (0.966, 0.063, 0.266))
    for j in range(3):
        dx = x - 0.465 + j * 0.52
        box("zinc", (dx, 5.756, -29.102), (0.087, 1.316, 0.103), roll=0.449 * (-1) ** j)
for i in range(8):
    x = -2.42 + 0.61*i
    beam("frame",(x,5.19),(x+0.61,6.313),.093,.16,-28.93)
    beam("frame",(x,6.313),(x+0.61,5.19),.076,.14,-28.75)
north_gate()
save("utilities")

# East pass: tapered radio mast with receiver array and warning beacon.
for i in range(8):
    h = i * 2.7
    a = 1.85 - 0.19 * i
    b = a - 0.19
    for s in [-1, 1]:
        for t in [-1, 1]:
            tube(
                "stripe" if i % 2 else "paper",
                (a * s, h, a * t),
                (b * s, h + 2.7, b * t),
                0.099,
                n=10,
            )
            tube("iron", (a * s, h, a * t), (b * s, h + 2.7, -b * t), 0.037, n=8)
            tube("iron", (a * s, h, a * t), (-b * s, h + 2.7, b * t), 0.037, n=8)
            if i == 0:
                box("slab", (a * s, 0, a * t), (0.982, 1.62, 0.982))
    if i in [3, 6]:
        box("iron", (0, h, 0), (a * 3, 0.146, a * 3))
        for sign_x in [-1, 1]:
            box("paper", (sign_x * a * 1.42, h + 1.14, -a), (0.34, 2.16, 0.276))
tube("iron", (0, 21.3, 0), (0, 24, 0), 0.115, n=12)
tube("light", (0, 24, 0), (0, 24.4, 0), 0.174)
save("relay")
