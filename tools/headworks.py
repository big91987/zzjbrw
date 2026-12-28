"""Cable winding plant, loading deck and working cages of the Lado shaft.
Coordinates relative to the centre of the hoist, -Z faces the town."""
from math import cos, pi, sin, tau
from random import Random

from architecture import cable, drain, facade, gooseneck, pipe, transom, veranda
from letterpress import frame, page
from mesh_parts import assembly, beam, box, loft, panel, tube

rng=Random(80435)


def striker(x,y,z,r=.107):
    tube("ink",(x,y,z),(x,y,z-.083),r,n=20)
    tube("ochre",(x,y,z-.083),(x,y,z-.096),r*.831,n=16)
    tube("redlight",(x,y,z-.092),(x,y,z-.128),r*.582,n=16)


def girder(x,y,z,h,paint="frame"):
    for face in [-1,1]:
        box(paint,(x,y,z+.087*face),(.177,h,.024),.003)
    box(paint,(x,y,z),(.029,h,.173),.003)
    for end in [-1,1]:
        box(paint,(x,y+end*(h*.5-.116),z),(.207,.239,.224),.006)
        for dx in [-.061,.061]:
            tube("iron",(x+dx,y+end*(h*.5-.103),z-.129),(x+dx,y+end*(h*.5-.103),z+.129),.025,n=6)


def loading_deck():
    # The real ground aperture spans 2 by 2 terrain cells. These shoulders
    # overlap the edge and leave 2.5 m clear for the moving cage.
    for s in [-1,1]:
        box("slab",(s*2.721,-.282,-.557),(2.92,.609,6.168),.019)
        box("chipped",(0,-.282,s*2.517), (2.57,.601,2.519),.011)
        for z in [-1.629,1.694]:
            girder(s*1.441,2.643,z,5.36)
        for j in range(9):
            box("frame",(s*1.324, .018,-2.627+.555*j),(.141,.047,.551),.003)
        box("iron",(s*1.41,.038,-.051),(.046,.076,2.422),.008)
        for j in range(6):
            box("ochre",(s*1.411,.077,-1.144+.411*j),(.064,.008,.196),.001)
        # Woven guard panels flanking the landing.
        for axis in [-.9,.841]:
            for i in range(12):
                box("iron",(s*1.463,1.432,axis-.665+i*.121),(.029,2.738,.027),0)
            for y in [.227,1.329,2.617]:
                box("marine",(s*1.471,y,axis),(.109,.071,1.794))
        box("frame",(s*1.452,.422,-3.168),(.321,.842,1.728))
        box("ink",(s*1.452,.861,-3.168),(.354,.061,1.749))
        for j in range(4):
            box("ochre",(s*1.458,.453,-4.051),(.314,.091,.036),.002,roll=s*.341)
        # Signal annunciator and interlocked limits.
        girder(2.13*s,1.994,-4.223,4.152,"iron")
        box("zinc",(2.13*s,2.023,-4.342),(.598,1.114,.342))
        box("ink",(2.13*s,2.023,-4.523),(.462,.991,.041))
        for y,paint in [(1.718,"marine"),(2.023,"ochre"),(2.342,"redlight")]:
            tube("iron",(2.13*s,y,-4.537),(2.13*s,y,-4.694),.151,n=14)
            tube(paint,(2.13*s,y,-4.69),(2.13*s,y,-4.757),.101,.085,n=12)
        for z in [-1.667,-4.214]:
            beam("frame",(2.145*s,3.071),(1.357*s,3.998),.172,.127,z)
        box("frame",(1.59*s,3.776,-2.866),(.209,.219,3.332))
        box("roof",(1.546*s,4.05,-2.917),(2.9,.194,3.446),tilt=.11)
    box("brick",(0,1.735,1.971),(3.897,3.771,.347))
    for z in [-4.223,-1.627,1.463]:
        box("frame",(0,3.832,z),(4.947,.276,.251))
        box("iron",(0,4.497,z),(5.621,.198,.209))
        for i in range(9):
            x=-2.323+.525*i
            beam("iron",(x,3.951),(x+.573,4.404),.112,.128,z)
            beam("frame",(x+.573,3.951),(x,4.404),.059,.087,z)
    box("roof",(0,4.233,-2.914),(2.863,.137,3.732),tilt=.069)
    for x in [-.957,.957]:
        box("zinc",(x,3.621,-4.224),(.786,.174,.334))
        box("light",(x,3.527,-4.224),(.688,.039,.278))
    # Worn diamond chevrons instead of text over the entrance.
    for j in range(13):
        box("ochre" if j%2==0 else "ink",((j-6)*.302,3.824,-4.372),(.264,.238,.024),0,roll=.18)
    with assembly((.0,0,-4.245)):
        for s in [-1,1]:
            for x in [2.194,3.578]:
                box("teal",(x*s,1.353,.132),(.166,2.722,.14))
            for i in range(11):
                box("iron",((2.22+.132*i)*s,1.343,.176),(.067,2.377,.064),.004)
            beam("teal",(2.294*s,.228),(3.531*s,2.491),.137,.126,.088)
            for h in [.126,2.594]:
                box("teal",(2.87*s,h,.117),(1.523,.173,.198))


def skip(ore=True):
    for z in [-.651,.651]:
        tube("iron",(-.641,.268,z),(.641,.268,z),.066,n=12)
        for s in [-1,1]:
            tube("iron",(.307*s,.26,z),(.349*s,.26,z),.246,n=16)
            tube("frame",(.342*s,.26,z),(.458*s,.26,z),.209,n=18,bevel=.012)
            tube("rust",(.453*s,.26,z),(.481*s,.26,z),.153,n=16)
            tube("zinc",(.471*s,.26,z),(.533*s,.26,z),.069,n=8)
            box("frame",(.566*s,.402,z),(.103,.32,.173))
    for s in [-1,1]:
        box("frame",(.523*s,.537,0),(.269,.189,2.302))
        box("iron",(0,.539,1.046*s),(1.29,.183,.218))
        box("ink",(0,.449,1.218*s),(.286,.172,.163),.04)
        # Trunnion bearings on A-frames.
        for direction in [-1,1]:
            beam("iron",(.493*direction,.534),(.147*direction,1.372),.124,.074,s*.786)
            beam("frame",(.194*direction,.613),(.747*direction,1.514),.044,.037,s*.711)
        tube("frame",(0,1.229,s*.656),(0,1.229,s*.846),.15,n=14)
        tube("brass",(0,1.229,s*.841),(0,1.229,s*.908),.075,n=8)
        for x in [-.431,.431]:
            tube("iron",(x,.561,1.142*s),(x,.561,1.195*s),.044,n=6)
    with assembly((0,1.231,0),roll=-.06 if ore else .732):
        lip=[(-.714,.328),(-.306,-.498),(-.152,-.566),(.152,-.566),(.306,-.498),(.714,.328)]
        for s in [-1,1]:
            panel("rust" if ore else "marine",lip,.691*s,.041)
            box("frame",(0,.348,s*.693),(1.539,.072,.099))
            box("frame",(.716*s,.341,0),(.088,.099,1.476))
        for i,(a,b) in enumerate(zip(lip,lip[1:])):
            beam("oxide" if ore else "teal",a,b,.041,1.38,0)
            for z in [-.445,.445]:
                beam("frame",a,b,.083,.078,z)
        if ore:
            box("asphalt",(0,.16,0),(1.12,.215,1.319))
            for k in range(87):
                x=rng.uniform(-.545,.545)
                z=rng.uniform(-.603,.603)
                y=.434-.34*(x*x+z*z)
                size=rng.uniform(.084,.223)
                box("iron" if k%7==0 else "ink",(x,y,z),(size,size*.797,size*.744),size*.14,tilt=rng.random(),yaw=rng.random()*pi,roll=rng.random())


def shaft():
    for i in range(8):
        y=-2.4*(i+.5)
        for s in [-1,1]:
            box("cement" if i%3 else "brick",(1.533*s,y,0),(.411,2.415,3.384))
            box("frame",(s*1.265,y,.129),(.089,2.409,.172))
            box("iron",(s*1.201,y,.129),(.067,2.409,.041))
            for z in [-1.2,1.17]:
                girder(1.306*s,y,z,2.398)
                beam("frame",(s*1.251,y-1.018),(-s*1.251,y+1.128),.118,.143,1.406)
        box("brick",(0,y,1.589),(3.053,2.412,.424))
        if i<7:
            box("chipped",(0,y,-1.571),(3.112,2.41,.418))
            box("teal",(0,y+.917,-1.319),(2.431,.243,.132))
            for x in [-.946,-.739,-.53]:
                tube("rust" if x==-.946 else "iron",(x,y-1.21,-1.269),(x,y+1.21,-1.269),.069,n=10)
                tube("zinc",(x,y-.518,-1.269),(x,y-.413,-1.269),.093,n=10)
            for j in range(8):
                tube("ochre" if j%5==0 else "zinc",(.423,y-.97+.303*j,-1.247),(1.03,y-.97+.303*j,-1.247),.026,n=7)
            for x in [.456,1.008]:
                box("iron",(x,y,-1.217),(.047,2.411,.053))
            if i%2==0:
                box("ink",(0,y-.476,-1.286),(.338,.707,.186))
                box("light",(0,y-.471,-1.178),(.209,.54,.086))
    box("asphalt",(0,-19.591,0),(3.932,.272,4.018))


def cage():
    box("iron",(0,-.103,0),(2.219,.203,2.261))
    for j in range(11):
        box("asphalt",((j-5)*.206,-.006,0),(.193,.042,2.206),.002)
    for s in [-1,1]:
        for z in [-1.024,1.024]:
            girder(1.026*s,1.367,z,2.732,"ochre")
        for z in [-.987,.96]:
            tube("frame",(1.046*s,2.69,z),(.718*s,3.472,.077),.067,n=8)
        tube("frame",(.341*s,2.692,0),(.89*s,3.472,0),.081,n=10)
        box("teal",(s*1.027,.447,0),(.094,.889,2.123))
        for y in [.661,1.343,2.291,2.581]:
            box("frame",(1.013*s,y,0),(.093,.103,2.09))
            if s==1:box("teal",(0,y,1.035),(2.016,.108,.099))
        for j in range(11):
            box("zinc",(1.017*s,1.598,-.87+j*.175),(.027,1.59,.031),.002)
        box("iron",(.392*s,.024,0),(.108,.019,2.161),.001)
    box("iron",(0,2.663,0),(2.238,.184,2.259))
    box("ink",(.0,2.532,0),(1.143,.132,.526))
    box("light",(.0,2.448,0),(.936,.056,.355))
    box("teal",(0,.541,1.036),(2.024,1.082,.081))
    for j in range(13):
        box("iron",((j-6)*.145,1.743,1.036),(.025,1.548,.024),0)
    # Control box is reachable from inside and visible from the doorway.
    box("frame",(.517,1.467,.898),(.421,.844,.199))
    box("jade",(.517,1.467,.776),(.363,.819,.036))
    for y in [1.305,1.621]:
        striker(.517,y,.753,.119)
    box("iron",(0,3.498,0),(2.046,.188,.188))
    for x in [-.695,.695]:
        tube("frame",(x,3.48,0),(x,3.784,0),.123,n=8)


def shutter():
    for x in [-.91,.91]:
        box("iron",(x,1.147,-1.045),(.054,2.315,.044))
    for y in [.094,.322,1.327,2.243]:
        box("ochre" if y in [.322,1.327] else "iron",(0,y,-1.053),(1.91,.109,.077))
    for i in range(12):
        x=(i-5.5)*.147
        box("iron",(x,1.138,-1.064),(.032,2.148,.035),0)
        if i%2:
            box("ink",(x,1.326,-1.099),(.092,.111,.022),.003,roll=.415)


def drum():
    tube("iron",(-2.891,0,0),(2.777,0,0),.135,n=18)
    for s in [-1,1]:
        core=s*1.377
        tube("oxide",(core-.638,0,0),(core+.638,0,0),.667,n=38)
        for j in range(23):
            x=core+(j-11)*.052
            tube("iron" if j%5 else "zinc",(x-.023,0,0),(x+.023,0,0),.692,n=28,bevel=.006)
        for x in [core-.668,core+.668]:
            tube("frame",(x-.052,0,0),(x+.052,0,0),.931,n=32,bevel=.011)
            tube("rust",(x-.079,0,0),(x+.079,0,0),.294,n=22)
            for j in range(12):
                ang=j*tau/12
                with assembly((x,0,0),tilt=ang):
                    box("oxide",(0,.562,0),(.166,.642,.082),.006)
                    tube("iron",(-.093,.847,0),(.093,.847,0),.041,n=6)
    tube("marine",(-.211,0,0),(.211,0,0),.568,n=32)
    for j in range(29):
        with assembly((0,0,0),tilt=tau*j/29):
            box("iron",(0,.562,0),(.391,.143,.088),.006)


def head_house():
    # Side door, two high openings for the ropes and tall lighting windows.
    with assembly((0,0,9.737)):
        box("brick",(0,-.42,0),(9.737,.755,6.683))
        box("asphalt",(0,-.026,0),(9.602,.126,6.441))
        with assembly((0,0,-3.177),yaw=pi):
            facade(9.563,4.54,"brick",[(0,3.798,2.812,4.437),(-3.353,1.55,0,2.64),(3.442,1.423,.84,2.779)])
            transom(3.442,1.807,.018,1.41,1.91,3,"marine","pane")
            for xx in [-4.129,-2.566]:
                box("ochre",(xx,1.327,.052),(.146,2.724,.151))
            with assembly((-4.096,1.297,.8),yaw=1.482):
                box("marine",(0,0,0),(1.492,2.601,.104))
                for j in range(6):
                    box("iron",(0,-.906+j*.063,-.062),(.811,.023,.054),.003,tilt=.436)
                tube("brass",(.509,-.321,-.13),(.509,-.321,.13),.046,n=10)
        for side in [-1,1]:
            with assembly((4.789*side,0,.044),yaw=side*pi*.5):
                facade(6.437,4.537,"brick",[(x,1.394,1.381,3.949) for x in [-1.817,0,1.817]])
                for x in [-1.817,0,1.817]:
                    transom(x,2.665,.019,1.396,2.567,3,"frame","pane")
            for z in [-3.18,.0,3.19]:
                girder(4.853*side,2.328,z,4.795,"frame")
            drain(3.968*side,4.739,3.488)
            box("frame",(2.517*side,4.607,0),(5.172,.137,7.209),roll=-side*.081)
            for i in range(18):
                x=side*(i+.5)*.279
                box("roof" if i%8 else "frame",(x,4.906-.081*abs(x),0),(.29,.128,7.352),.004,roll=-side*.081)
            for end in [-3.168,3.165]:
                box("frame",(0,4.374,end),(9.886,.173,.189))
                beam("frame",(side*3.326,4.387),(4.611*side,2.845),.16,.217,end)
        box("brick",(0,2.239,3.114),(9.44,4.533,.342))
        box("timber",(0,4.788,0),(.229,.297,7.61))
        # Cast-iron pedestals and the bearings on the main hoist spindle.
        for x in [-2.434,-.49,.49,2.434]:
            box("chipped",(x,.336,0),(.511,.638,1.785))
            box("teal",(x,.957,0),(.411,.784,1.169))
            tube("iron",(x-.239,1.362,0),(x+.239,1.362,0),.346,n=20)
            for z in [-.497,.497]:
                box("marine",(x,1.273,z),(.448,.169,.396))
                tube("brass",(x,1.31,z),(x,1.405,z),.073,n=6)
        with assembly((-.267,.118,1.837)):
            box("slab",(0,0,0),(2.48,.198,1.46))
            tube("marine",(-.717,.613,0),(.835,.613,0),.519,n=26)
            for k in range(16):
                x=-.681+k*.089
                tube("teal",(x,.613,0),(x+.047,.613,0),.574,n=28)
            tube("iron",(.833,.613,0),(1.18,.613,0),.129,n=10)
        for x in [-3.77,-2.582,-1.397]:
            box("iron",(x,1.28,2.594),(1.17,2.49,.596))
            box("marine",(x,1.272,2.271),(1.054,2.303,.066))
            for y in [1.778,2.034]:
                box("ink",(x,y,2.222),(.718,.206,.044))
                for j in range(5):
                    box("ochre" if j==3 else "milk",(x-.236+.121*j,y,2.184),(.078,.114,.029),0)
            for j in range(12):
                box("iron",(x,.347+j*.057,2.213),(.722,.02,.036),.001)
        with assembly((2.793,1.771,2.886),yaw=pi):
            frame(12,.917)
        with assembly((3.821,1.761,2.912),yaw=pi):
            frame(4,.591)
        for z in [-2.314,2.159]:
            box("iron",(0,4.11,z),(9.577,.171,.147))
            box("light",(.409,3.977,z),(1.837,.133,.372))
        for x in [-2.276,-1.281,.962,2.39]:
            cable((x,4.02,-2.369),(x+.166,4.083,2.301),.374,.016)
        for i in range(3):
            x=-4.285+i*.173
            pipe([(x,0,1.66),(x,3.924,1.66),(x,4.061,1.527),(x,4.061,-3.26),(x,3.772,-3.469),(x,.0,-3.469)],.066,"rust" if i==2 else "frame")
    veranda(-2.067,1.741,.0,5.931,"frame")
    with assembly((2.64,0,5.643),yaw=pi*.5):
        veranda(.0,3.372,.0,.0,"iron")
