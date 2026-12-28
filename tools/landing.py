"""Pier head, boat stair and freight hoist. Modelled in the tramway frame."""
from math import cos, pi, sin, tau
from random import Random

from architecture import cable, pipe, steps
from fittings import bolts, ring
from harbour import cable_rail
from mesh_parts import assembly, beam, box, tube
from residence import trunk
from terminal import station_bench


def life_ring():
    for j in range(36):
        def rim(k):
            return (.405*sin(tau*k/36),.405*cos(tau*k/36),0)
        tube("chalk" if (j+1)%9<3 else "oxide",rim(j),rim(j+1),.087,n=10)
    ring(0.,0.,-.013,.525,.016,"sand")
    for s in [-1,1]:
        box("teal",(s*.213,-.377,-.106),(.063,.143,.291))
        box("iron",(s*.213,-.301,.066),(.07,.152,.063))


def bollard():
    box("ink",(0,.037,0),(.524,.074,.577),.021)
    for a,b,r in [(.054,.137,.233),(.129,.414,.163),(.401,.476,.201)]:
        tube("iron",(0,a,0),(0,b,0),r,n=14,bevel=.01)
    tube("hazard",(0,.369,-.085),(0,.376,.451),.096,n=13)
    for i in range(6):
        a=i*pi/3
        tube("zinc",(.24*cos(a),.046,.24*sin(a)),(.24*cos(a),.112,.24*sin(a)),.023,n=6)


def pulley(x,y,z,r):
    tube("frame",(x,y,z-.109),(x,y,z+.114),r*.337,n=16)
    for d in [-1,1]:
        ring(x,y,z+d*.077,r,.041,"rust")
        for i in range(6):
            u=i*pi/3
            tube("iron",(x,y,z+d*.066),(x+r*cos(u),y+r*sin(u),z+d*.066),.031,n=7)
    tube("zinc",(x,y,z-.303),(x,y,z+.301),.087,n=14)
    bolts(x,y,z+.288,.121,6,.022,.053)


def lift():
    # A braced hammerhead derrick once swung mail and freight from the
    # tram onto the boat. Its hook now hangs over the missing outer berth.
    box("chipped",(0,.203,0),(2.371,.406,2.371),.015)
    for k in range(4):
        with assembly((0,0,0),yaw=k*pi*.5):
            for i in range(5):
                lo,hi=1.084-.139*i,1.084-.139*(i+1)
                y=.321+1.408*i
                tube("frame",(-lo,y,lo),(-hi,y+1.408,hi),.127,n=9)
                box("teal",(0,y,lo),(2*lo,.137,.148))
                tube("oxide",(-lo,y,lo),(hi,y+1.408,hi),.053,n=8)
                tube("rust",(lo,y,lo),(-hi,y+1.408,hi),.053,n=8)
            tube("ink",(-1.01,.281,.998),(-1.01,.714,.998),.226,n=8)
    for a,h,r,m in [(7.222,.246,.674,"iron"),(7.421,.171,.874,"rust"),(7.573,.217,1.059,"teal")]:
        tube(m,(0,a,0),(0,a+h,0),r,n=21,bevel=.017)
    with assembly((0,7.799,0),yaw=1.26):
        box("frame",(-1.73,.464,0),(5.621,.83,1.264),.026)
        for j in range(5):
            box("chipped",(-3.793,.98+j*.27,0),(1.879,.26,2.257),.031)
        for s in [-1,1]:
            z=s*.513
            beam("rust",(-1.116,.478),(.29,5.647),.224,.187,z)
            beam("iron",(1.706,.427),(.33,5.63),.237,.171,z)
            cable((.3,5.544,z),(-4.561,2.341,s*.842),.16,.042)
            cable((.3,5.43,z),(10.371,2.221,s*.423),.23,.039)
            with assembly((.0,.289,z),roll=.121):
                for y in [0.,1.069]:
                    box("teal",(5.226,y,0),(10.758,.142,.119))
                for i in range(10):
                    beam("frame",(1.044*i,0),(1.044*i+.522,1.058),.102,.089,0)
                    beam("frame",(1.044*i+.522,1.058),(1.044*(i+1),0),.097,.085,0)
                    box("teal",(1.044*i,0,-z),(.136,.189,1.173))
        tube("ink",(.286,5.489,-.729),(.286,5.489,.729),.126,n=13)
        pulley(.293,5.631,.0,.391)
        pulley(10.413,2.139,.0,.504)
        cable((.369,6.022,.0),(10.691,2.584,.0),.079,.043)
        for s in [-1,1]:
            tube("iron",(10.421+s*.493,2.17,.0),(10.442+s*.223,-9.471,0),.039,n=8)
        pulley(10.442,-9.498,.0,.214)
        for z in [-.172,.172]:box("hazard",(10.431,-9.547,z),(.453,.737,.129),.02)
        pipe([(10.433,-9.848,0),(10.441,-10.119,0),(10.238,-10.38,0),(10.24,-10.613,0),
              (10.44,-10.748,0),(10.632,-10.738,0),(10.791,-10.537,0),(10.831,-10.336,0)],.094,"iron")


def landing():
    rng=Random(501)
    for d in [-1,1]:
        box("slab",(d*5.571,-.346,-59.343),(4.45,.768,11.242))
        box("paving",(d*5.499,.041,-59.508),(4.258,.151,10.995))
        box("chipped",(d*5.643,-.726,-53.938),(4.538,1.671,.473))
        for k in range(14):
            box("hazard" if k%2 else "ink",(d*3.266,.149,-54.212-k*.773),(.258,.045,.762),0)
        for z in [-54.129,-64.843]:
            with assembly((d*6.926,.134,z)):bollard()
        for x,z in [(d*3.671,-53.732),(d*7.672,-53.732),(d*7.69,-64.77)]:
            box("slate",(x,.624,z),(.36,.992,.361),.009)
        cable_rail([(d*(3.7+j*1.29),.101,-53.73) for j in range(4)],"frame")
        cable_rail([(d*7.634,.131,-53.79-1.824*j) for j in range(7)],"frame")
        # Edged platform and pile caps, strengthened with rusting diagonal ties.
        box("teal",(d*7.337,-.494,-59.371),(.368,1.289,11.401))
        for z in [-54.21,-59.088,-64.773]:
            tube("timber",(d*7.333,-13.2,z),(d*7.333,-.193,z),.36,n=14)
            for y in [-8.716,-7.09,-2.39]:
                tube("ink",(d*7.333,y,z),(d*7.333,y+.277,z),.393,n=12)
            if z< -55:
                for s in [-1,1]:
                    tube("frame",(d*7.42,-4.53+2.72*s,z),(d*7.42,-4.53-2.72*s,z+4.871),.113,n=8)
    box("chipped",(0,-.275,-64.791),(15.557,.622,.416))
    cable_rail([(-7.574+j*1.346,.126,-64.87) for j in range(9)],"frame")
    cable_rail([(6.377,.126,-64.87),(7.543,.126,-64.87)],"frame")
    with assembly((-5.774,.119,-62.516)):lift()
    # Umbrella trusses on either side of the stop. The lee canopy retains
    # the last sections of pressed tin. The windward end is torn open.
    for d in [-1,1]:
        x=6.831*d
        for z in [-54.876,-60.756]:
            box("teal",(x,2.251,z),(.224,4.24,.27))
            box("frame",(x,.446,z),(.402,.768,.423),.02)
            beam("frame",(x,3.184),(x-1.372*d,4.493),.133,.152,z)
            beam("marine",(x+.804*d,4.103),(x-4.265*d,4.753),.245,.209,z)
            tube("iron",(x-1.599*d,4.49,z),(x-1.599*d,4.027,z),.037)
            tube("teal",(x-1.599*d,3.831,z),(x-1.599*d,4.053,z),.337,.129,n=16)
            tube("light" if d>0 else "filament",(x-1.599*d,3.767,z),(x-1.599*d,3.854,z),.224,n=17)
        for j in range(4):
            box("iron",(x-d*(j*1.44-.47),4.269+j*.181,-57.901),(.084,.162,8.552))
        for j in range(19):
            if d<0 and (j>13 or rng.random()<.424):continue
            z=-53.881-.442*j
            with assembly((x-1.865*d,4.664,z),roll=-d*.123,tilt=rng.uniform(-.138,.071)):
                box("marine" if j%5 else "rust",(0,0,0),(5.226,.071,.451),.003)
                box("teal",(.0,.052,.191),(5.233,.057,.049),0)
        with assembly((d*6.913,.117,-57.726),yaw=-d*pi*.5):
            station_bench(3.968)
            trunk(.473,.521,.017,"wine" if d==1 else "quilt")
    # Catenary stop and cut-out switch.
    box("frame",(0,5.742,-61.676),(14.026,.274,.289))
    for d in [-1,1]:
        box("teal",(6.841*d,4.974,-61.703),(.183,1.581,.213))
        beam("frame",(6.841*d,4.238),(4.337*d,5.784),.179,.18,-61.703)
        beam("teal",(6.84*d,4.41),(6.84*d,4.063),.21,.213,-61.701)
        box("frame",(d*6.835,4.273,-61.017),(.23,.312,1.962))
    tube("zinc",(0,5.08,-61.712),(0,5.832,-61.712),.074,n=11)
    box("ink",(.0,5.212,-61.703),(.396,.186,.166))
    for x in [3.08,-2.736]:
        with assembly((x,1.032,-64.782)):life_ring()
    # Boarding stair. Both runs have precisely the same risers as the rail station.
    for base,h in [(-71.123,-3.083),(-78.636,-6.282)]:
        with assembly((4.923,h,base),yaw=-pi*.5):
            steps(6.121,3.199,2.731,18,"teal")
    box("slate",(4.923,-3.204,-71.821),(2.731,.242,1.413))
    for s in [-1,1]:
        x=4.923+s*1.296
        cable_rail([(x,-3.094,-71.079),(x,-3.094,-72.57)],"teal")
        for z in [-65.225,-71.914,-78.671]:
            tube("timber",(x,-13.651,z),(x,(-.05 if z> -66. else -3.127 if z> -77. else -6.431),z),.192,n=14)
        tube("rust",(x,-.751,-65.015),(x,-7.818,-71.91),.121,n=11)
        tube("frame",(x,-3.177,-71.94),(x,-8.344,-78.692),.123,n=11)
    box("frame",(0,-6.571,-79.986),(16.625,.441,2.773),.016)
    for i in range(58):
        box("plank" if i%5 else "timber",((i-28.5)*.286,-6.344,-79.986),(.279,.124,2.834),.004)
    cable_rail([(-8.17+j*1.463,-6.283,-78.646) for j in range(9)],"iron")
    for d in [-1,1]:
        for z in [-78.74,-81.186]:
            tube("timber",(d*7.951,-12.683,z),(d*7.951,-5.665,z),.224,n=12)
            tube("teal",(d*7.951,-5.787,z),(d*7.951,-5.613,z),.257,n=12)
        for i in range(4):
            with assembly((d*(1.902+i*1.352),-6.923,-81.428)):
                ring(0.,0.,0.,.361,.137,"rubber")
                cable((-.196,.297,0),(.0,.674,.369),.1,.036,"frame")
        cable_rail([(d*8.236,-6.268,-81.26),(d*8.236,-6.268,-78.72)],"iron")
        with assembly((d*7.056,-6.282,-80.77)):bollard()
    # Pier-side cheeks hold a pin on the top edge of the boarding ramp.
    for side in (-1, 1):
        x = 4.924 + side * 1.205
        box("iron", (x, -6.272, -81.307), (.093, .216, .243), .014)
        tube("rust", (x - .078, -6.205, -81.307), (x + .078, -6.205, -81.307), .074, n=16)
        tube("brass", (x, -6.205, -81.307), (x + side * .109, -6.205, -81.307), .047, n=6)


def gangway():
    """Boarding bridge in the hinge frame, with the deck rollers at -Z."""
    span = 2.532
    z = -span / 2
    # One uninterrupted walking surface. The anti-slip ribs and fasteners
    # are too small to need collision shapes of their own.
    box("teal", (0, -.031, z), (2.253, .062, span), .005)
    for end in (-.062, -span + .062):
        box("hazard", (0, .002, end), (2.096, .004, .112), .001)
        for i in range(-6, 7):
            box("ink", (i * .156, .005, end), (.076, .003, .086), .001, yaw=.343)
    for i in range(19):
        edge = -.194 - i * .119
        box("zinc" if i % 5 else "rust", (0, .004, edge), (2.106, .009, .027), .002)
        for x in (-.98, .98):
            tube("iron", (x, .007, edge), (x, .016, edge), .013, n=6)
    for side in (-1, 1):
        x = side * 1.103
        box("ink", (x, .013, z), (.057, .161, span), .006)
        box("teal", (x, 1.087, z), (.071, .068, span - .14), .021)
        box("zinc", (x, .474, z), (.042, .069, span - .14), .011)
        for edge in (-.101, z, -span + .101):
            tube("marine", (x, .056, edge), (x, 1.087, edge), .035, n=12)
            tube("brass", (x, .083, edge), (x, .202, edge), .052, n=12, bevel=.005)
            for h in (.474, 1.087):
                tube("ink", (x, h, edge - .053), (x, h, edge + .053), .05, n=12)
        for edge in (-.638, -1.894):
            box("hazard", (x, 1.088, edge), (.073, .07, .228), .02)
        # A caged work light at each end, on opposing stanchions. The
        # old rubber cable follows the outside face of the handrail.
        edge = -.101 if side < 0 else -span + .101
        with assembly((x, 1.087, edge)):
            tube("ink", (0, 0, 0), (0, .176, 0), .039, n=16)
            tube("brass", (0, .119, 0), (0, .189, 0), .066, .088, n=16, bevel=.005)
            tube("light", (0, .19, 0), (0, .344, 0), .067, .057, n=20)
            for i in range(6):
                a = i * tau / 6
                dx, dz = cos(a), sin(a)
                tube("iron", (.084*dx,.175,.084*dz), (.078*dx,.35,.078*dz), .006, n=6)
            for h in (.19, .266, .336):
                tube("bronze", (0,h-.006,0), (0,h+.006,0), .083, n=20)
            tube("jade", (0,.343,0), (0,.369,0), .129, .091, n=20, bevel=.003)
            tube("teal", (0,.369,0), (0,.408,0), .09, .044, n=20, bevel=.002)
            tube("brass", (0,.407,0), (0,.424,0), .023, n=6)
            cable((side*.042, .159, 0), (side*.039, -.823, .038), .035, .009, "rubber")
        # End roller radius 36 mm, axle 44 mm below the walking surface.
        # At neutral trim the roller rests on the ship's planking at y=-3 mm.
        tube("zinc", (x, -.044, -span), (x - side * .32, -.044, -span), .019, n=12)
        tube("rubber", (x - side * .061, -.044, -span), (x - side * .291, -.044, -span), .036, n=20)
        tube("frame", (x - side * .172, -.016, 0), (x + side * .066, -.016, 0), .048, n=16)
