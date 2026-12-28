"""A 19 m single electric car. Positive X faces the broken viaduct."""

from math import pi, cos, sin, tau

from architecture import cable, facade, pipe, transom
from fittings import ring, bolts
from letterpress import notice, page, frame
from mesh_parts import assembly, box, beam, loft, tube, panel
from residence import trunk

FLOOR=1.227

def truck():
    # Axle boxes and coil springs flank two flanged wheels.
    for x in [-1.09,1.09]:
        tube("iron",(x,.414,-1.21),(x,.414,1.21),.115,n=16)
        for s in [-1,1]:
            for z,w,r,m in [(.704,.036,.456,"frame"),(.732,.118,.414,"zinc"),
                               (.824,.039,.362,"iron"),(.84,.264,.133,"rust")]:
                tube(m,(x,.414,s*(z-.028)),(x,.414,s*(z+w)),r,n=24,bevel=.011)
            box("frame",(x,.462,s*1.078),(.357,.426,.274),.037)
            tube("iron",(x,.414,s*1.197),(x,.414,s*1.287),.128,n=8)
            for t in [-1,1]:
                for j in range(5):
                    tube("iron",(x+.267*t,.531+.055*j,.99*s),
                         (x+.267*t,.531+.055*j,1.158*s),.038,n=8)
    for s in [-1,1]:
        box("ink",(0,.829,1.027*s),(3.09,.27,.218),.041)
        box("frame",(0,.677,1.107*s),(.748,.376,.295),.075)
        for x in [-.5,.5]:
            for k in range(6):
                tube("iron",(x,.361+.087*k,1.122*s),(x,.408+.087*k,1.122*s),.169,n=12)
        box("iron",(0,.327,1.126*s),(1.424,.12,.244),.021)
        cable((-1.221,.899,s*1.118),(1.345,.974,s*1.266),.776,.036)


def car_body():
    # The floor and sill create a real step-free doorway opposite the stairs.
    box("iron",(0,1.036,0),(18.44,.239,2.762),.069)
    box("boards",(0,1.164,0),(18.361,.126,2.802),.012)
    for x in [-6.536,6.536]:
        with assembly((x,0,0)): truck()
    for x,w in [(-3.2,2.228),(-.862,2.115),(1.463,2.21),(3.661,1.705)]:
        box("iron",(x,.604,0),(w,.667,2.21),.068)
        for s in [-1,1]:
            box("frame",(x,.634,s*1.136),(w*.898,.558,.103),.034)
            for k in range(5):
                box("ink",(x,.502+k*.064,s*1.196),(w*.628,.031,.038),0)
    for s in [-1,1]:
        # Both halves of the passenger door have slid into the adjacent pockets.
        with assembly((0,0,1.431*s),yaw=0 if s>0 else pi):
            windows=[(x,1.289,2.141,3.229) for x in [-8.072,-6.461,-4.857,-3.256,-1.623,1.623,3.256,4.857,6.461,8.072]]
            open_side=s==1
            if open_side:windows.append((0,1.572,1.172,3.431))
            with assembly((0,1.181,0)):
                apertures=[(x,w,max(0.,b-1.181),t-1.181) for x,w,b,t in windows]
                if not open_side: apertures.append((0,1.489,.96,2.048))
                facade(18.139,2.432,"milk",apertures,.139)
            for x,w,b,t in windows:
                if b<2:continue
                transom(x,(b+t)*.5,0,w,t-b,2,"iron","pane")
            if not open_side:transom(0,2.685,0,1.489,1.088,2,"iron","pane")
            for side in [-1,1]:
                for y,h,m in [(1.537,.704,"marine"),(1.928,.097,"brass"),(2.037,.049,"oxide")]:
                    box(m,(side*4.926,y,.019),(8.267,h,.044),.006)
                for j in range(3):
                    box("zinc",(side*4.925,1.426+.114*j,.049),(8.27,.022,.035),0)
                if open_side:
                    box("jade",(.801*side,2.306,.013),(.107,2.177,.209))
                    pipe([(.962*side,1.599,.021),(.928*side,1.643,.116),(.928*side,2.703,.116),(.962*side,2.741,.021)],.027,"zinc")
            if not open_side:
                box("marine",(0,1.552,.013),(1.661,.692,.047),.006)
                box("brass",(0,1.929,.013),(1.648,.097,.047),.005)
            box("teal",(0,3.467,.046),(18.156,.226,.129),.022)
            if open_side:
                box("zinc",(0,1.161,.024),(1.772,.123,.241))
                box("hazard",(0,1.232,.047),(1.574,.013,.093))
    # Corrugated arched roof with ducting and ventilator cowls.
    profile=[(-1.517,3.528),(-1.46,3.728),(-1.17,3.881),(-.613,3.987),
        (0,4.046),(.613,3.987),(1.17,3.881),(1.46,3.728),(1.517,3.528)]
    loft("roof",[[(x,y,z) for z,y in profile] for x in [-9.232,9.163]],True)
    for z,y in profile[1:-1]:
        tube("iron",(-9.2,y,z),(9.151,y,z),.044,n=8)
    for i in range(4):
        x=-7.812+i*4.313
        box("frame",(x,4.112,0),(1.742,.408,1.427),.079)
        for j in range(9):
            box("iron",(x+(j-4)*.178,4.298,0),(.112,.113,1.233),.012,roll=.127)
    box("frame",(-9.18,2.369,0),(.26,2.471,2.895),.065)
    box("rubber",(-9.334,2.366,0),(.224,2.212,1.533),.096)
    box("teal",(-9.462,2.351,0),(.109,2.124,1.306),.029)
    with assembly((-9.531,2.733,0),yaw=-pi*.5):
        transom(0,0,0,.847,.944,2,"ink","glass")
    nose()


def nose():
    # Curved cab, swept brow, headlamp corona and coupled air hoses.
    def bowed(x,y,z):
        return [(x-.481*abs(s)**3,y,z*s) for s in [-1.,-.88,-.73,-.48,-.25,0,.25,.48,.73,.88,1.]]
    for lo,hi,x,x1,m in [(1.026,1.821,9.524,9.636,"marine"),(1.821,1.943,9.649,9.671,"brass"),
        (1.943,2.113,9.697,9.699,"milk"),(3.291,3.538,9.492,9.402,"teal"),(3.538,3.812,9.471,9.26,"roof")]:
        def outline(y,u):return bowed(u,y,1.451)+[(8.937,y,1.429),(8.937,y,-1.429)]
        loft(m,[outline(lo,x),outline(hi,x1)],True)
    for s in [-1,1]:
        with assembly((9.496,2.691,s*.586),yaw=pi*.5-.174*s,tilt=-.171):
            transom(0,0,0,1.178,1.234,1,"iron","pane")
            tube("ink",(s*.379,-.603,.103),(s*.073,-.127,.103),.018,n=8)
            beam("ink",(-.321,-.342),(.31,.122),.034,.023,.115)
        tube("iron",(9.249,2.052,s*1.363),(9.07,3.325,s*1.297),.181,n=12)
        tube("ink",(9.662,2.081,0),(9.481,3.495,0),.081,n=10)
        for i in range(2):
            z=s*(.871+.337*i)
            for start,end,r,m in [(9.173,9.631,.177,"iron"),(9.624,9.668,.132,"zinc"),
                        (9.66,9.687,.103,"glasslit" if i==0 else "stripe")]:
                tube(m,(start,1.586,z),(end,1.586,z),r,n=18)
        pipe([(9.253,1.03,s*.617),(9.547,.66,s*.753),(9.701,.431,s*.627),(9.922,.554,s*.498)],.043,"rubber")
        beam("oxide",(9.143,.319),(9.663,1.09),.097,.102,s*.974)
    box("ink",(9.146,.925,0),(.879,.356,2.716),.061)
    box("frame",(9.642,.894,0),(.799,.289,.412),.038)
    box("iron",(10.027,.956,0),(.213,.472,.497),.064)
    tube("zinc",(9.13,3.564,0),(9.626,3.564,0),.217,n=24)
    tube("glasslit",(9.621,3.564,0),(9.648,3.564,0),.169,n=24)


def coach():
    car_body()
    # Pantograph stops just shy of the wire at 4.84 m.
    with assembly((3.641,4.054,0)):
        for s in [-1,1]:
            z=s*.456
            for x in [-1,.772]:
                tube("milk",(x,0,z),(x,.189,z),.067,n=9)
            beam("frame",(-1,.154),(.872,.154),.067,.094,z)
            beam("ink",(.787,.165),(-.867,.483),.047,.048,z)
            beam("ink",(-.867,.483),(.393,.729),.053,.047,z)
        tube("iron",(.396,.731,-1.146),(.396,.731,1.146),.051,n=9)

def couch(side,face):
    # Leaves a 1.04-m gangway down the middle of the two padded benches.
    with assembly((0,0,0),yaw=face*pi*.5):
        box("iron",(0,.246,0),(.613,.486,.433),.058)
        box("timber",(0,.384,.013),(.732,.136,.569),.041)
        box("quilt",(0,.469,.047),(.753,.149,.582),.068)
        with assembly((0,.768,-.239),tilt=-.114):
            box("timber",(0,.037,-.086),(.773,.728,.068),.031)
            box("quilt",(0,.057,.006),(.763,.719,.148),.075)
            box("cloth",(0,.292,.064),(.658,.18,.096),.034)
            for i in [-1,0,1]:
                tube("brass",(i*.192,.016,.032),(i*.192,.016,.092),.014,n=8)
            pipe([(-.259,.337,-.093),(-.247,.43,-.127),(.246,.43,-.127),(.251,.339,-.096)],.019,"zinc")
        box("timber",(-side*face*.379,.653,.022),(.067,.083,.519),.025)
        box("frame",(-side*face*.378,.48,.217),(.048,.269,.061))


def passenger_cabin():
    with assembly((0,FLOOR,0)):
        for s in [-1,1]:
            for j,x in enumerate([-7.132,-5.46,-3.792,-2.06,1.937,3.471,5.145,6.609]):
                with assembly((x,0,s*.901)):
                    couch(s,(-1)**j)
            # Mesh racks, grab poles and strip lighting under the low roof.
            for sign in [-1,1]:
                with assembly((sign*4.499,0,s*.99)):
                    for dz in [-.21,-.099,.02,.127,.25]:
                        tube("zinc",(-3.331,1.971,dz),(3.331,1.971,dz),.018,n=8)
                    for k in range(5):
                        x=-3.266+k*1.611
                        pipe([(x,1.518,.323*s),(x,1.967,-.199*s),(x,2.393,-.258*s)],.022,"brass")
                    box("iron",(0,2.279,-.472*s),(6.521,.085,.161))
                    box("filament",(0,2.214,-.468*s),(6.328,.043,.115),.009)
                x=sign*1.116
                tube("brass",(x,.028,s*.944),(x,2.325,s*.944),.031,n=12)
                for y in [.031,2.264]:
                    tube("iron",(x,y,s*.944),(x,y+.083,s*.944),.085,n=12)
            pipe([(-8.737,.144,1.252*s),(-8.461,.207,1.229*s),(7.423,.207,1.229*s),(7.773,.249,1.261*s)],.043,"frame")
            box("teal",(7.417,1.142,.973*s),(.139,2.294,.839),.021)
            box("timber",(-8.715,1.173,.94*s),(.188,2.34,.802))
        for x,z,m in [(-5.44,.99,"marine"),(-4.526,.979,"wine"),(2.981,-.99,"oxide"),(6.311,.942,"book")]:
            trunk(x,1.995,z,m)
        trunk(-8.067,.006,-.789,"wine")
        trunk(-.886,.029,-.978,"marine")
        for x,z in [(-1.948,.919),(5.361,-.89),(-6.137,-.678)]:
            with assembly((x,.554,z),yaw=1.77*x,tilt=-.5*pi):page(14,.146,.206)
        with assembly((-8.599,1.518,0),yaw=pi*.5):frame(6,.728,"brass")
        with assembly((7.343,1.614,-.963),yaw=-pi*.5):notice(5,0,0,0,.411,-.048)
        with assembly((7.336,1.316,.964),yaw=-pi*.5):notice(11,0,0,0,.451,.035)
        # Motorman's desk faces the broken approach. The sprung whistle lever
        # is a separate object with its pivot on the left-hand console.
        with assembly((8.864,.0,0),yaw=-pi*.5):
            box("jade",(0,.457,.0),(2.47,.914,.697),.056)
            box("timber",(0,.872,.047),(2.555,.092,.771),.027)
            with assembly((-.205,1.03,-.155),tilt=-.24):
                box("ink",(0,0,0),(1.425,.322,.224),.036)
                for j in range(4):
                    x=-.554+j*.355
                    radius=.104 if j<2 else .082
                    tube("zinc",(x,0,.093),(x,0,.149),radius+.019,n=28)
                    tube("paper",(x,0,.139),(x,0,.159),radius,n=26)
                    for k in range(14):
                        a=-.526+k*.323
                        beam("ink",(x+radius*.696*cos(a),radius*.696*sin(a)),
                              (x+radius*.957*cos(a),radius*.957*sin(a)),.006,.009,.163)
                    a=.33+j*1.136
                    beam("stripe",(x,0),(x+radius*.779*cos(a),radius*.779*sin(a)),.009,.009,.17)
                    tube("ink",(x,0,.142),(x,0,.176),.013,n=8)
                for s in [-1,1]:
                    for k in [-1,1]:
                        tube("brass",(s*.665,k*.119,.11),(s*.665,k*.119,.129),.016,n=6)
            for k in range(6):
                x=-.36+k*.108
                box("iron",(x,.941,.326),(.078,.042,.144),.009)
                box("stripe" if k in [0,5] else "milk",(x,.97,.31),(.058,.052,.126),tilt=.317*(-1)**k)
            tube("frame",(-.983,.91,.171),(-.983,.99,.171),.158,n=24)
            tube("brass",(-.983,.987,.171),(-.983,1.067,.171),.056,n=16)
            tube("iron",(.863,.85,.071),(.863,1.076,.071),.222,n=24)
            pipe([(.863,1.071,.071),(.863,1.122,.071),(.994,1.16,.226),(.994,1.24,.226)],.037,"brass")
            tube("timber",(.994,1.208,.226),(.994,1.338,.226),.058,n=12,bevel=.021)
            with assembly((.428,.936,.229),yaw=-.261,tilt=-.5*pi):
                box("book",(0,0,0),(.252,.337,.035))
                with assembly((0,0,.025)):page(13,.226,.312,.002)
            pipe([(-.661,.619,.382),(-.522,.229,.518),(.034,.161,.622),(.349,.621,.386)],.032,"rubber")


def whistle():
    tube("brass",(0,-.032,0),(0,.226,0),.026,.018,n=16)
    tube("stripe",(-.117,.217,0),(.117,.217,0),.049,n=18,bevel=.014)
    for s in [-1,1]:
        tube("brass",(s*.093,.217,0),(s*.113,.217,0),.052,n=16)


def in_service():
    """Closed sliding doors and half of the flexible connection to the second car."""
    for s in [-1,1]:
        with assembly((s*.373,0,1.374)):
            box("marine",(0,1.579,0),(.753,.754,.091),.012)
            box("brass",(0,1.94,.043),(.742,.102,.046),.006)
            box("milk",(0,2.065,0),(.752,.154,.086))
            box("milk",(0,3.282,0),(.745,.186,.088))
            for b in [-1,1]:
                box("zinc",(b*.333,2.664,0),(.082,1.112,.103),.006)
            transom(0,2.663,.014,.635,1.106,1,"ink","pane")
            box("rubber",(-s*.366,2.264,.021),(.024,2.163,.111))
    for i in range(5):
        box("rubber" if i%2 else "ink",(-9.537-.117*i,2.348,0),(.133,2.105+.143*(i%2),1.543+.238*(i%2)),.047)
    tube("iron",(-9.13,.91,0),(-10.161,.91,0),.165,n=12)
    for s in [-1,1]:
        tube("iron",(-9.127,1.043,.922*s),(-10.145,1.043,.922*s),.102,n=14)
        tube("ink",(-10.071,1.043,.922*s),(-10.146,1.043,.922*s),.202,n=14)
    tube("light",(9.648,3.564,0),(9.672,3.564,0),.154,n=24)
