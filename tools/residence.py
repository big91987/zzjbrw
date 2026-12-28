"""The damaged turbine workers' apartments beyond the north embankment.

Y is up, the courtyard is on +Z. Clear stair widths and thresholds are
built to the actual movement capsule. Each landing has a different tenant.
"""

from math import cos, pi, sin, tau
from random import Random

from architecture import aerial, air_conditioner, cable, facade, pipe, steps, transom
from fittings import books, ring, wheel_valve
from letterpress import frame, notice, page
from lodging import curtain
from mesh_parts import assembly, beam, box, fabric, loft, panel, tube

FLOOR = .112
STOREY = 3.34
rng = Random(854634)


def fracture(points, steps=7, amount=.135):
    """Jitter a crack across multiple edges. The endpoints stay at their joints."""
    result = [points[0]]
    for (ax,ay),(bx,by) in zip(points, points[1:]):
        dx,dy = bx-ax,by-ay
        length = max(.01,(dx*dx+dy*dy)**.5)
        for i in range(1,steps):
            d = rng.uniform(-amount,amount)/length
            result.append((ax+dx*i/steps+dy*d,ay+dy*i/steps-dx*d))
        result.append((bx,by))
    return result


def rubble(x,y,z,radius,amount):
    for _ in range(amount):
        a=rng.random()*tau
        r=rng.random()
        u,v=radius*r*cos(a),radius*r*sin(a)
        scale=.064+(1.-r)*rng.uniform(.176,.829)
        mat=rng.choice(["cement","spall","rust","slate","brick","chipped"])
        h=scale*rng.uniform(.427,.907)
        with assembly((x+u,y+h*.218,z+v),yaw=a+1.306,tilt=rng.uniform(-.75,.632),roll=rng.uniform(-.361,.38)):
            section=[]
            for j in range(6):
                s=scale*rng.uniform(.319,.627)
                section.append((s*sin(j*pi/3),s*cos(j*pi/3)))
            loft(mat,[[(a*factor,y0,b*factor) for a,b in section] for y0,factor in [(-.43*h,.919),(.192*h,1.),(.421*h,.577)]])


def ledge(x,y,z,w,warped=False):
    for k in range(2):
        h=[.214,.963][k]
        box("frame",(x,y+h,z),(w,.068,.073),.006,roll=.017 if warped else 0)
    divisions=int(w/.234)+1
    for j in range(divisions+1):
        if warped and j in [5,6,12]:continue
        u=w*(j/divisions-.5)
        box("teal",(x+u,y+.553,z),(.034,.934,.047),.004,roll=.25*sin(j*8) if warped else 0)
    for s in [-1,1]:
        box("cement",(x+s*w*.5,y+.51,z),(.133,1.13,.137))


def rail_entrance():
    # Recessed letterboxes and the tenants' old pram under the stairs.
    for i in range(2):
        with assembly(((-1 if i==0 else 1)*1.972,FLOOR,4.705),yaw=(.5 if i==0 else -.5)*pi):
            box("teal",(0,1.311,0),(1.589,1.133,.216))
            for j in range(4):
                for k in range(3):
                    x=(j-1.5)*.367
                    y=1.316+(k-1)*.348
                    angle=.472 if (i,j,k) in [(0,2,1),(1,0,0)] else 0.
                    with assembly((x-.166,y,.11),yaw=-angle):
                        box("marine",(.166,0,0),(.341,.322,.041))
                        box("ink",(.166,.069,.023),(.253,.036,.011))
                        box("paper",(.149,-.042,.024),(.119,.054,.014))
                        tube("brass",(.272,-.096,.014),(.272,-.096,.037),.024,n=9)
            tube("ink",(-.784,1.942,0),(.784,1.942,0),.019,n=9)
    with assembly((.981,FLOOR,-.213),yaw=-.262):
        for z in [-.287,.287]:
            for x in [-.457,.457]:
                ring(x,.246,z,.226,.024,"rubber")
                tube("zinc",(x,.246,-.323),(x,.246,.321),.023,n=8)
                for j in range(5):
                    box("iron",(x,.246,z),(.424,.014,.014),.002,roll=j*pi/5)
                tube("frame",(x,.236,z),(-x,.815,z),.025)
            pipe([(-.267,.719,z),(.43,.719,z),(.83,1.076,z)],.027,"zinc")
        tube("rubber",(.829,1.076,-.31),(.829,1.076,.311),.034)
        box("wine",(0,.736,0),(1.286,.256,.679),.072)
        box("curtain",(0,.85,0),(1.122,.064,.563))
        for x in [-.591,.591]:
            box("wine",(x,.913,0),(.114,.337,.687),.046)

        def hood(u,v):
            a=u*1.76
            return (-.238-.373*cos(a),.972+.52*sin(a)+.042*cos(a*14),v*.683-.342)
        fabric("curtain",32,5,hood)


def stairwell():
    # A dog-leg flight between half-landings. Both corridors stay continuous.
    box("tile",(0,FLOOR-.187,0),(4.641,.374,12.674))
    for level in range(3):
        y=FLOOR+level*STOREY
        with assembly((0,y,0)):
            for side in [-1,1]:
                with assembly((2.307*side,0,-.233),yaw=-pi*.5):
                    facade(12.089,STOREY,"plaster",[(3.883,1.584,0,2.437)],.187)
                    for x in [3.08,4.687]:
                        box("jade",(x,1.231,-.11),(.117,2.468,.315))
                    box("jade",(3.88,2.394,-.097),(1.69,.127,.307))
                    for p,q in [(-6.037,2.987),(4.751,6.011)]:
                        box("teal",((p+q)/2,.612,-.093),(q-p,1.178,.231),.004)
            with assembly((-.973,0,2.142),yaw=pi*.5):
                steps(3.438,STOREY*.5,1.868,10,"slab")
            with assembly((.973,STOREY*.5,-1.296),yaw=-pi*.5):
                steps(3.438,STOREY*.5,1.868,10,"slab")
            box("tile",(0,STOREY*.5-.119,-3.721),(4.416,.238,4.868))
            box("tile",(0,STOREY-.124,3.962),(4.411,.248,3.667))
            with assembly((0,0,-6.274),yaw=pi):
                facade(4.658,STOREY,"brick",[(0.,2.584,.192,3.033)])
                transom(0,1.608,0,2.615,2.852,5,"teal","pane")
            # Stair front has tall panes that survived the collapse on the west.
            with assembly((0,0,5.843)):
                facade(4.496,STOREY,"cement",[(0.,2.847,0 if not level else .447,2.968)])
                if level:
                    transom(0,1.707,.037,2.86,2.558,5,"teal","pane" if level==1 else None)
                    for i in [-1,1]:
                        beam("timber",(-1.447*i,.926),(1.47*i,2.541),.124,.087,.099)
                else:
                    transom(0,2.685,.027,2.836,.581,6,"marine","pane")
                    for s in [-1,1]:
                        with assembly((s*1.378,0,0),yaw=s*1.283):
                            x=-s*.611
                            transom(x,1.183,0,1.246,2.347,2,"marine",None)
                            box("jade",(x,.475,-.044),(1.13,.84,.056))
                            tube("brass",(x*1.8,.96,.043),(x*1.8,1.45,.043),.022,n=9)
                box("teal",(0,3.153,.132),(4.601,.183,.443))
            tube("frame",(-2.01,0,-5.527),(-2.01,STOREY,-5.527),.068,n=10)
            tube("jade",(1.912,0,-5.59),(1.912,STOREY,-5.59),.117,n=12)
            for h in [.412,2.33]:
                tube("iron",(1.912,h,-5.59),(1.912,h+.127,-5.59),.131,n=10)
            if level==1:wheel_valve(1.829,2.604,-5.389,.204)
            box("iron",(0,3.051,4.122),(1.83,.086,.347))
            box("filament",(0,3.004,4.122),(1.71,.023,.216))
    for x in [-2.219,2.219]:
        for z in [-5.812,1.97,5.622]:
            box("chipped",(x,5.391,z),(.292,10.913,.349))
    ledge(0,10.137,-3.286,4.241)
    box("chipped",(0,10.024,-4.777),(4.256,.226,3.019))
    with assembly((0,FLOOR+STOREY*3,0)):
        for s in [-1,1]:
            with assembly((s*2.173,0,-.47),yaw=pi*.5):ledge(0,0,0,5.59)
        ledge(0,0,5.679,4.365)
        # Opening at the foot of the last stairs on the roof, left ladder bay only.
    for s in [-1,1]:
        box("frame",(s*1.717,1.529,7.871),(.143,3.353,.169))
        box("cement",(s*1.717,.242,7.871),(.449,.69,.457))
    box("cement",(0,3.167,6.959),(4.611,.216,2.935))
    box("jade",(0,3.175,8.441),(4.647,.356,.139))
    box("cement",(0,.005,7.681),(4.619,.211,4.214))
    for x in [-1.539,1.539]:
        tube("iron",(x,2.955,6.934),(x,3.14,6.934),.167,n=16)
        tube("filament",(x,2.918,6.934),(x,2.966,6.934),.132,n=16)
    rail_entrance()


def west_floor(level):
    y=FLOOR+STOREY*level
    with assembly((-8.446,y,0)):
        # Separate bedrooms off a common kitchen and sitting room.
        finish=["tile","boards","slab"][level]
        box(finish,(0,-.124,-.191),(12.67,.247,12.084))
        shell=["brick","plaster","chipped"][level]
        with assembly((0,0,-6.251),yaw=pi):
            slots=[(-3.061,2.15,.954,2.562),(2.841,2.508,.915,2.577)]
            facade(12.691,STOREY,shell,slots)
            for x,w,y0,y1 in slots:transom(x,(y0+y1)*.5,0,w,y1-y0,3,"frame","pane" if level<2 else None)
        with assembly((-6.336,0,-.183),yaw=-pi*.5):
            facade(12.149,STOREY,shell,[(-3.064,2.681,.975,2.546),(2.676,2.683,.922,2.683)])
            for x in [-3.064,2.676]:
                transom(x,1.775,.0,2.692,1.65,4,"marine","pane" if level!=2 else None)
            pipe([(-5.248,-.056,.112),(-5.248,STOREY+.094,.112)],.066)
            if level:air_conditioner(-.89,1.427,.097)
        box("plaster",(0,1.603,-2.991),(.187,3.187,5.937))
        with assembly((0,0,-.017)):
            facade(12.639,3.123,"plaster",[(-2.485,1.445,0,2.281),(2.414,1.391,0,2.317)],.157)
            for x in [-2.485,2.414]:
                for s in [-1,1]:
                    box("timber",(x+.72*s,1.115,-.072),(.091,2.29,.181))
                box("timber",(x,2.269,-.039),(1.622,.094,.224))
        with assembly((0,0,5.828)):
            front=[(-4.016,2.837,.92,2.681),(-.529,1.78,0,2.688),(2.746,3.197,.916,2.678)]
            facade(12.692,STOREY,shell,front,.277)
            for i,(x,w,y0,y1) in enumerate(front):
                if i==1:continue
                transom(x,(y0+y1)*.5,-.034,w,y1-y0,4,"teal","pane" if (i+level)%3 else None)
                if level==1 and i==2:curtain(x,2.756,-.412,w,"curtain",.32)
                if level==2 or (level==0 and i==0):
                    for j in range(2):
                        beam("timber",(x-w*.533,1.124+.515*j),(x+w*.536,1.56+.719*j),.173,.088,.017)
            box("cement",(0,3.207,.066),(12.96,.299,.338))
            if level:
                box("chipped",(-.096,-.109,.927),(12.376,.218,1.995))
                for s in [-1,1]:
                    with assembly((-.076+s*6.04,0,.933),yaw=pi*.5):ledge(0,0,0,1.892)
                ledge(-.087,0,1.844,12.127,level==2)
                for x in [-5.5,-1.739,2.416,5.51]:
                    for k in [-.06,.06]:
                        tube("frame",(x+k,-.073,1.819),(x+k,-1.316,0),.049,n=8)
                if level==2:
                    box("rust",(-3.914,.071,1.496),(2.291,.146,.343))
                    for j in range(9):
                        x=-4.868+.25*j
                        for k in [-1,1]:
                            tube("timber",(x,.097,1.494),(x+.176*k,.238+.282*rng.random(),1.499),.019,.009,n=6)
        for x in [-6.126,-1.898,5.987]:
            box("cement",(x,1.592,5.817),(.31,3.641,.497))
        for z in [-5.752,.549,5.446]:
            box("timber",(0,3.042,z),(12.566,.141,.154))
        tube("frame",(-5.497,0,.379),(-5.497,STOREY,.379),.069)
        tube("oxide",(-5.295,0,.379),(-5.295,STOREY,.379),.049)
        for x in [-3.6,2.53]:
            for side in [-1,1]:
                tube("timber",(x+.254*side,2.749,2.621),(x+.254*side,3.193,2.621),.014,n=8)
            box("iron",(x,2.743,2.621),(1.114,.108,.317))
            box("filament",(x,2.673,2.621),(1.025,.033,.177))
    if level==2:
        with assembly((-8.446,y+STOREY,0)):
            box("chipped",(0,-.116,-.161),(12.832,.232,12.109))
            for z in [-6.078,5.649]:
                box("chipped",(0,.247,z),(12.574,.541,.226))
                box("teal",(0,.551,z),(12.574,.066,.29))
            box("cement",(-6.237,.254,-.15),(.228,.512,11.897))


def table(x,z,w,d,h=.815,top="timber",frame="ink"):
    with assembly((x,0,z)):
        box(top,(0,h-.041,0),(w,.082,d),.019)
        for a in [-1,1]:
            for b in [-1,1]:
                u,v=(w*.5-.081)*a,(d*.5-.079)*b
                box(frame,(u,h*.5-.041,v),(.075,h-.067,.074))
            box(frame,(0,h-.094,(d*.5-.089)*a),(w-.191,.136,.046),.004)


def camp_bed(tint="quilt", double=False):
    width=1.634 if double else 1.025
    for s in [-1,1]:
        x=s*width*.5
        for z in [-1.041,1.041]:
            tube("iron",(x,0,z),(x,.792 if z<0 else .575,z),.028,n=10)
        tube("iron",(x,.369,-1.041),(x,.369,1.041),.022,n=10)
        tube("brass",(-x,.752,-1.041),(x,.752,-1.041),.028,n=10)
        box("timber",(0,.381,s), (width,.105,.071))
    box("cloth",(0,.442,0),(width-.038,.168,1.984),.078)
    # Tucked sheet and a single fallen corner. Each tenant's bed ages differently.
    phase=rng.random()*tau
    def sheet(u,v):
        edge=max(abs(u*2-1)-.791,0)/.209
        side=u-.5
        sag=edge*(.224+.069*cos(v*4.37))
        tuck=(.047+.009*sin(13*v))*edge
        return (min(width*.513,max(-width*.513,width*1.293*side))+tuck*(1 if side>0 else -1),
                .581+.012*sin(58*u+7*v)+.019*sin(19*u+12*v+phase)-sag,
                -.583+1.591*v+.027*cos(19*u+phase))
    fabric(tint,25,16,sheet,.021)
    for i in range(2 if double else 1):
        box("cloth",((i-.5)*.812 if double else 0,.619,-.758),(.692,.189,.41),.093,tilt=.139,yaw=.11)


def trunk(x,y,z,color):
    with assembly((x,y,z),yaw=rng.uniform(-.41,.22)):
        box(color,(0,.15,0),(.793,.305,.448),.042)
        for u in [-.253,.253]:
            box("brass",(u,.158,0),(.052,.317,.466),.009)
            box("frame",(u,.208,.234),(.071,.094,.017))
        pipe([(-.107,.173,.234),(-.107,.171,.296),(.107,.171,.296),(.107,.176,.234)],.019,"ink")


def family_room():
    # The bus in the photograph ran to the works. Its ticket is still tucked
    # into the notebook by the recorder. A holiday postcard hangs beside it.
    with assembly((-3.927,2.145,.067)):
        frame(4,.779)
    with assembly((-2.909,1.854,.069),roll=.045):
        frame(9,.394,"frame")
    with assembly((-7.411,1.659,.064),roll=-.035):
        frame(5,.947,"jade")
    with assembly((-8.326,1.683,-2.346),yaw=pi*.5):
        notice(10,.211,.1,0,.72,.084)
        notice(11,-.565,.263,0,.538,-.063)
    with assembly((-8.551,1.679,-3.321),yaw=-pi*.5):
        frame(15,.913,"teal")
    # Low timber radio cabinet. A twin spool recorder on an open suitcase lid.
    with assembly((-3.774,0,.688)):
        table(0.,0.,2.153,.906)
        for s in [-1,1]:
            box("timber",(.835*s,.349,0),(.529,.535,.743),.024)
            box("plank",(.835*s,.356,.366),(.47,.454,.056))
            tube("brass",(.837*s,.372,.39),(.837*s,.372,.441),.035,n=9)
        with assembly((0,.819,.093),tilt=-.113):
            box("timber",(0,.254,0),(1.125,.561,.367),.039)
            box("teal",(0,.292,.196),(1.076,.442,.029))
            for s in [-1,1]:
                x=.241*s
                tube("ink",(x,.321,.237),(x,.321,.298),.152 if s==1 else .128,n=26)
                tube("zinc",(x,.321,.221),(x,.321,.238),.192,n=28)
                tube("ink",(x,.149,.258),(.121*s,.055,.258),.007,n=6)
                tube("rubber",(.473*s,.326,.213),(.473*s,.326,.251),.044,n=13)
            box("zinc",(0,.101,.223),(1.001,.122,.129))
            for i in range(7):
                box("stripe" if i==5 else "ink",((i-3)*.112,.129,.342),(.096,.069,.126),.011)
            box("filament",(-.43,.109,.29),(.079,.038,.017))
            pipe([(.32,.514,0),(.44,.681,0),(.689,1.15,-.038)],.008,"zinc")
        books(-.823,.819,.115,["paper","jade","book","wine"])
        cable((.486,1.142,-.167),(1.257,.368,-.559),.346,.017,"rubber")
        for k in range(2):
            box("paper",(.806+k*.06,.822+k*.006,.166),(.316,.008,.411),0,yaw=.143-k*.297)
        with assembly((.876,.843,.191),tilt=-pi*.5,yaw=-.241):
            page(14,.186,.265,.003)
        box("curtain",(0,.028,2.384),(3.16,.032,2.192))
        for s in [-1,1]:
            for t in [0,.065]:
                box("wine",(s*(1.441+t),.048,2.374),(.034,.009,2.021),0)
                box("wine",(0,.048,2.374+s*(.946+t)),(2.952,.009,.028),0)
    # The step through the soiled front room is clear all the way to the balcony.
    with assembly((-5.618,0,4.734),yaw=pi-.083):
        for x in [-1.,1.]:
            for z in [-.332,.332]:box("frame",(x,.139,z),(.108,.284,.094))
            box("wine",(1.14*x,.478,0),(.255,.551,.966),.091)
        box("wine",(0,.309,0),(2.411,.246,.982),.065)
        box("wine",(0,.734,-.398),(2.268,.831,.269),.126,tilt=-.156)
        for i in range(3):
            box("wine",((i-1)*.674,.483,.116),(.665,.192,.748),.093)
            for j in [-.157,.157]:
                tube("ink",((i-1)*.677+j,.838,-.29),((i-1)*.677+j,.838,-.257),.022,n=8)
        box("quilt",(.679,.707,.089),(.512,.519,.178),.084,roll=.313,yaw=-.391,tilt=-.411)
    # 1950s enamel range, drop down oven and a round-shouldered icebox.
    with assembly((-13.751,0,2.835),yaw=pi*.5):
        box("milk",(1.633,1.017,0),(1.071,1.948,1.033),.154)
        for y,h in [(.809,1.41),(1.746,.438)]:
            box("teal",(1.626,y,.504),(1.027,h,.19),.092)
            tube("zinc",(1.977,y-.129,.646),(1.977,y+.147,.646),.026)
            for v in [-.127,.143]:tube("zinc",(1.977,y+v,.549),(1.977,y+v,.647),.026)
        box("milk",(.207,.468,0),(1.379,.899,.941),.048)
        box("ink",(.205,.932,0),(1.402,.069,.978))
        box("ink",(.208,.422,.472),(1.263,.625,.039))
        box("glass",(.206,.418,.492),(1.108,.47,.038))
        pipe([(-.318,.758,.471),(-.318,.758,.581),(.739,.758,.581),(.739,.758,.471)],.026,"zinc")
        for i in range(4):
            x=i*.318-.266
            tube("ink",(x,.845,.474),(x,.845,.53),.049,n=13)
            u,v=i%2*.638-.114,i//2*.472-.228
            tube("iron",(u,.964,v),(u,.984,v),.178,n=16)
            for a in range(3):
                box("zinc",(u,.996,v),(.419,.027,.026),.004,yaw=a*pi/3)
        tube("jade",(-.119,1.019,.226),(-.119,1.223,.226),.182,.198,n=22)
        tube("ink",(-.119,1.221,.226),(-.119,1.254,.226),.2,.123,n=22)
        tube("brass",(-.119,1.248,.226),(-.119,1.289,.226),.035,n=11)
        for s in [-1,1]:
            box("timber",(-.119+s*.226,1.177,.226),(.127,.042,.08))
        box("timber",(-1.361,.427,0),(1.547,.867,.946))
        box("tile",(-1.356,.889,0),(1.574,.082,1.024))
        for i in range(3):
            box("plank",(-1.35+(i-1)*.496,.437,.471),(.471,.716,.035))
            box("zinc",(-1.231+(i-1)*.496,.598,.519),(.026,.156,.069))
            tube("milk",(-1.63+i*.233,.939,.148),(-1.63+i*.233,1.126,.148),.083,.092,n=13)
            tube("ink",(-1.63+i*.233,1.123,.148),(-1.63+i*.233,1.128,.148),.081,n=13)
    table(-11.366,2.839,1.678,1.126)
    for i in [-1,1]:
        tube("milk",(-11.366+i*.494,.819,2.872),(-11.366+i*.494,.853,2.872),.113,.201,n=23)
        tube("paper",(-11.366+i*.494,.852,2.872),(-11.366+i*.494,.856,2.872),.171,n=22)
        for z in [2.58,2.61]:
            tube("timber",(-11.18+i*.511,.833,z),(-11.524+i*.511,.833,z+.027),.008,n=6)
    # Two bedrooms. The curtain in the smaller room is still tied back.
    with assembly((-11.607,0,-4.578)):camp_bed(double=True)
    table(-13.419,-4.882,.836,.825,.736,"plank","timber")
    books(-13.413,.739,-4.945,["book","wine","quilt"])
    trunk(-10.238,0,-3.641,"wine")
    trunk(-10.266,.317,-3.664,"timber")
    with assembly((-5.792,0,-4.725),yaw=-.086):camp_bed("blue")
    curtain(-5.393,2.873,-5.661,2.437,"cloth",.49)
    table(-7.558,-2.072,1.392,.961,.765,"plank")
    books(-7.854,.773,-2.104,["book","milk","stripe","ink","frame"])
    for i in range(8):
        box("stripe" if i%2 else "timber",(-7.193+.054*sin(i*7),.801,-2.066+.2*cos(i)),(.167,.067,.084),.014,yaw=i*.496)
        box("book",(-6.663,.047,-2.351-.112*i),(.241,.073,.109),.012,yaw=1.314*i)


def laundry():
    with assembly((-12.838,1.921,.067)):
        frame(11,.679,"marine")
    notice(13,-2.932,1.847,.083,.491,-.074)
    # Front-load wash house. A single door is hanging open.
    for j in range(4):
        with assembly((-13.827,0,.929+1.17*j),yaw=.5*pi):
            box("milk",(0,.64,0),(1.144,1.26,.974),.067)
            box("jade",(0,1.084,.485),(1.079,.213,.037))
            for k in range(2):
                tube("ink",(.231+.172*k,1.084,.497),(.231+.172*k,1.084,.542),.061,n=16)
            for k in range(7):box("iron",(-.283,.274+k*.033,.493),(.32,.014,.019),.002)
            tube("ink",(0,.634,.475),(0,.634,.511),.372,n=24)
            with assembly((-.351,.634,.507),yaw=-1.453 if j==0 else 0):
                tube("zinc",(.351,0,0),(.351,0,.041),.343,.332,n=28)
                tube("glass",(.351,0,.034),(.351,0,.061),.277,.26,n=28)
                box("rubber",(.631,0,.061),(.046,.153,.034))
            pipe([(.347,1.237,-.362),(.347,1.407,-.362),(.361,1.604,-.593),(.36,2.937,-.593)],.042,"frame")
            wheel_valve(.35,1.674,-.429,.119)
    table(-11.07,2.617,1.441,2.418)
    for j in range(9):
        box("quilt" if j%3==0 else "cloth",(-11.174+.086*cos(j),.873+j*.067,3.087),(.923,.068,.574),.029,yaw=.162*sin(j))
    for i in range(3):
        with assembly((-5.972,0,1.73+i*1.565)):
            pipe([(-1.346,0,0),(-1.346,2.073,0),(1.346,2.073,0),(1.346,.004,0)],.029,"frame")
            for x in [-1.33,1.33]:box("iron",(x,.041,0),(.097,.079,.752))
            for j in range(3):
                if i==1 and j==2:continue
                def towel(u,v):
                    return (-1.198+.867*j+.721*u,2.104-v*(1.113+.252*sin(i+j)),.034*cos(19*u+v)+.059*cos(v*5+j))
                fabric(["quilt","cloth","curtain"][(i+j)%3],16,9,towel)
    for x in [-10.765,-5.39]:
        for i in range(4):
            box("plank",(x,.273+i*.591,-5.33),(4.481,.077,.975))
            for s in [-1,1]:box("iron",(x+2.154*s,.526+i*.597,-5.735),(.079,.636,.074))
        for j in range(9):
            if j%4==0:continue
            box("paper",(x-1.671+.963*(j%4),.501+(j//4)*.591,-5.332),(.741,.387,.658),.019,yaw=.128*sin(j))


def refuge():
    # Makeshift evacuee quarters. A game of draughts left unfinished.
    for x in [-13.26,-9.614,-6.951,-3.536]:
        with assembly((x,0,-4.223),yaw=.139*sin(x)):
            camp_bed(rng.choice(["cloth","curtain","quilt"]))
            trunk(.093,0,1.512,"frame")
    for i in range(3):
        trunk(-13.981,.31*i,4.973,"jade" if i%2 else "ink")
    table(-11.944,2.592,1.328,1.246,.682,"plank","timber")
    for i in range(8):
        for j in range(8):
            x=-11.944+(i-3.5)*.096
            z=2.592+(j-3.5)*.096
            box("timber" if (i+j)%2 else "paper",(x,.698,z),(.096,.022,.096),0)
            if (i+j)%2 and (i in [0,1,6,7] or (i,j) in [(3,4),(4,1),(2,5)]):
                tube("ink" if i<4 else "stripe",(x,.711,z),(x,.736,z),.039,n=12)
    for x in [-6.575,-3.971]:
        with assembly((x,0,4.781),yaw=.5*pi+.009*x):camp_bed("curtain")
    # Tied, sagging dust barrier.
    cable((-8.373,2.933,.141),(-8.387,2.997,4.84),.177,.011,"frame")
    def sheet(u,v):
        return (-8.386+.182*sin(u*37)+.063*cos(7*v+2.41*u),2.949-2.419*v-.7*u*(1.-u),.253+u*2.288)
    fabric("cloth",33,12,sheet)


def apartments():
    for level,builder in enumerate([laundry,family_room,refuge]):
        with assembly((0,FLOOR+level*STOREY,0)):
            builder()


def cast_iron_bath():
    # Rolled lip, shadowed bowl and four feet still attached to the pipe riser.
    path=[]
    for y,w,d in [(.176,.799,.262),(.594,.916,.424),(.639,.966,.445),
                  (.675,.961,.438),(.668,.871,.359),(.236,.724,.218)]:
        path.append([(w*cos(j*tau/24),y,d*sin(j*tau/24)) for j in range(24)])
    loft("milk",path,smooth=True)
    for s in [-1,1]:
        for t in [-1,1]:
            tube("iron",(.63*s,0,.157*t),(.53*s,.274,.149*t),.056,.034,n=9)
    for z in [-.138,.138]:
        tube("brass",(-.969,.0,z),(-.969,.834,z),.023,n=10)
        tube("frame",(-.974,.863,z-.064),(-.974,.863,z+.064),.031,n=8)
    pipe([(-.972,.796,-.14),(-.971,.795,.14)],.035,"iron")
    pipe([(-.968,.792,0),(-.718,.792,0),(-.718,.724,0)],.031,"zinc")


def broken_wing():
    # Each remaining slab steps back farther than the one below it.
    edges=[
        [(14.825,5.816)],
        [(14.68,-1.802),(12.1,-1.329),(11.79,1.376),(9.532,2.821),(9.741,5.692)],
        [(14.66,-4.817),(10.763,-4.424),(10.221,-3.029),(7.275,-2.782),(6.899,1.745),(5.465,3.324),(5.587,5.681)],
        [(8.721,-6.187),(8.669,-4.317),(5.285,-3.939),(5.117,.146),(3.781,.473),(3.613,5.691)]
    ]
    for level,edge in enumerate(edges):
        y=FLOOR+STOREY*level
        crack=fracture(edge,8,.19)
        with assembly((0,y-.122,0),tilt=pi*.5):
            outline=[(2.146,-6.187)]
            if level<3:outline.append((14.825,-6.187))
            panel("chipped",outline+crack+[(2.145,5.84)],0,.244)
        if level:
            for j in range(1,len(crack),2):
                x,z=crack[j]
                a=rng.uniform(0.,.97)
                mid=(x+.267*cos(a),y-.117,z+.267*sin(a))
                pipe([(x-.247*cos(a),y-.127,z-.247*sin(a)),mid,
                      (x+.816*cos(a),y-rng.uniform(.126,.784),z+.821*sin(a))],.021,"rebar")
        if level==3:break
        with assembly((0,y,0)):
            with assembly((5.293,0,-6.18),yaw=pi):
                facade(6.53,STOREY,"brick",[(.11,2.745,.967,2.629)])
                transom(.11,1.801,.029,2.812,1.711,4,"teal",None)
            for x in [2.343,8.25]:
                box("cement",(x,1.621,-5.891),(.356,3.403,.472))
            if level<2:
                with assembly((11.439,0,-6.203),yaw=pi):
                    facade(6.382,STOREY,"cement",[(.023,2.456,.79,2.628)])
                    transom(.022,1.726,.027,2.54,1.923,3,"frame",None)
                with assembly((3.611,0,-.921)):
                    box("tile",(.082,1.094,-.077),(2.833,2.218,.193))
                    box("zinc",(-.936,1.574,.039),(.579,.813,.083))
                    box("glass",(-.936,1.574,.087),(.477,.712,.029))
                    with assembly((.089,0,.644)):cast_iron_bath()
                box("brick",(3.313,1.613,5.696),(2.247,3.392,.289))
                tube("teal",(4.52,.873,5.691),(6.046,.812,5.691),.04)
                box("iron",(5.091,1.573,5.693),(.048,1.524,.113),roll=.038+level*.23)
            else:
                panel("brick",[(2.21,0),(3.956,0)]+fracture([(4.865,.318),(3.988,1.621),(3.588,3.224)] )+[(2.21,3.218)],5.638,.336)
                panel("chipped",[(8.517,0),(12.817,0)]+fracture([(12.996,.216),(10.423,.781),(9.196,1.007),(8.598,3.317)])+[(8.441,3.317)],-6.021,.351)
            for s in [-1,1]:
                tube("frame",(2.739+s*.112,0,-1.482),(2.739+s*.112,STOREY,-1.482),.068,n=10)
                tube("ink",(2.739+s*.112,1.124,-1.482),(2.739+s*.112,1.261,-1.482),.093,n=10)
            for j in range(2):
                tube("iron",(3.674+j*.083,0,-5.414),(3.674+j*.083,STOREY,-5.414),.034,n=10)
            if level:
                rubble(5.016,.013,-3.466,.981,16)
    with assembly((0,FLOOR,0)):
        with assembly((14.531,0,-4.113),yaw=pi*.5):
            panel("cement",[(-2.369,0),(5.823,0)]+fracture([(5.941,.524),(3.239,.761),(2.966,1.772),(2.304,1.582),(1.716,3.834),(1.476,4.149),(-2.236,5.472)]),0,.345)
        with assembly((9.242,0,-3.086),roll=-.374):
            box("timber",(0,.516,0),(5.132,.127,1.263))
            box("timber",(-1.213,-.092,0),(.159,1.244,1.022))
        # Two large slabs lie against the remaining beams in the courtyard.
        with assembly((12.851,1.736,3.267),yaw=-.266,tilt=.773,roll=-.13):
            with assembly((0,0,0),tilt=.5*pi):
                panel("chipped",[(-3.728,-2.561),(2.474,-2.531)]+fracture([(2.62,2.877),(1.561,2.825),(-1.082,1.897),(-1.647,2.74),(-3.639,2.532)]),0,.223)
            for x in [.176,1.217,1.678,-2.11]:
                tube("rebar",(x,0,2.033),(x-.175,-.234,3.351),.029)
        with assembly((7.061,1.583,6.41),yaw=-.467,tilt=.142,roll=-.781):
            box("cement",(0,0,0),(5.85,.293,3.147))
            ledge(.05,0,1.413,5.733,True)
        rubble(11.856,0,2.961,5.177,119)
        rubble(7.659,0,6.468,4.17,91)
        rubble(16.02,-.096,2.986,4.583,46)
        pipe([(12.28,6.56,-5.794),(12.267,5.53,-5.779),(12.159,5.33,-5.124),(12.41,4.591,-5.081)],.097,"oxide")
        cable((2.678,7.166,-5.881),(12.521,6.441,-5.711),1.826,.031)
        cable((3.56,10.053,5.732),(7.263,4.389,5.641),1.851,.023)


def roof():
    with assembly((-10.381,3*STOREY+FLOOR,-2.374)):
        # Gravity tank above the laundry, on a braced angle iron frame.
        for s in [-1,1]:
            for t in [-1,1]:
                box("frame",(1.242*s,1.002,1.241*t),(.18,2.024,.182))
                box("cement",(1.242*s,.128,1.241*t),(.497,.325,.484))
                beam("iron",(-1.223*s,.224),(1.223*s,1.863),.084,.059,1.247*t)
            box("teal",(0,1.963,1.24*s),(3.314,.173,.266))
            box("frame",(1.243*s,1.987,0),(.171,.161,3.121))
        tube("rust",(0,2,0),(0,2.49,0),1.019,1.794,n=32)
        tube("marine",(0,2.491,0),(0,5.28,0),1.792,n=36)
        for i in range(4):
            h=2.502+i*.917
            tube("frame",(0,h,0),(0,h+.071,0),1.829,n=36)
        tube("iron",(0,5.286,0),(0,5.842,0),1.884,.202,n=32)
        tube("frame",(0,5.75,0),(0,6.22,0),.206,n=13)
        pipe([(0,2.091,0),(0,1.513,0),(-1.876,1.537,0),(-2.224,1.296,-.012),(-2.209,0,-.008)],.106,"jade")
        wheel_valve(-2.218,.964,.221,.249)
        for x in [-.246,.246]:
            tube("iron",(x,.019,1.966),(x,5.503,1.966),.035)
        for j in range(17):
            tube("iron",(-.253,.211+.316*j,1.972),(.253,.211+.316*j,1.972),.023,n=8)
    with assembly((-9.768,FLOOR+3*STOREY,3.554),yaw=-.624,roll=.126):aerial(5.221)
    for x in [-6.116,-4.989,-4.079]:
        tube("iron",(x,FLOOR+3*STOREY,-4.996),(x,11.901,-4.996),.186,n=14)
        tube("marine",(x,11.885,-4.996),(x,12.076,-4.996),.314,.137,n=14)
        tube("ink",(x,10.133,-4.996),(x,10.263,-4.996),.289,n=13)


def residence():
    stairwell()
    for i in range(3):west_floor(i)
    broken_wing()
    roof()

def spool():
    tube("zinc",(0,0,-.017),(0,0,0),.192,n=28,bevel=.004)
    tube("brass",(0,0,0),(0,0,.034),.033,n=8)
    for j in range(3):
        a=j*tau/3
        tube("ink",(.11*cos(a),.11*sin(a),-.002),(.11*cos(a),.11*sin(a),.004),.041,n=13)


def feed_lines():
    # Two concrete distribution poles between the switch room and laundry wall,
    # with service drops and cracked ceramic spools. Points relative to the flats.
    for x,z in [(-31.143,11.682),(-20.143,15.929)]:
        tube("cement",(x,-.294,z),(x,8.716,z),.217,.131,n=11)
        for y in [.811,2.369,6.973]:
            tube("ink",(x,y,z),(x,y+.113,z),.228 if y<3 else .186,n=10)
        box("timber",(x,8.157,z),(.171,.164,2.866))
        for s in [-1,1]:tube("iron",(x,7.369,z),(x,8.134,z+.938*s),.048,n=7)
        for j in [-1,0,1]:
            tube("milk",(x,8.194,z+j*1.114),(x,8.479,z+j*1.114),.091,n=10)
    for j in [-1,0,1]:
        a=(-31.143,8.45,11.682+j*1.114)
        b=(-20.143,8.45,15.929+j*1.114)
        c=(-14.87,8.813,4.26+j*.464)
        cable((-36.119,5.683,14.6+j*.633),a,.489,.027)
        cable(a,b,1.044,.019)
        cable(b,c,1.428,.016)
        tube("ink",(-14.695,8.82,c[2]),(-14.934,8.82,c[2]),.089,n=8)
