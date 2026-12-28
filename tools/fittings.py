"""Built-in furniture and salvage from the pre-collapse workshops."""

from math import cos, pi, sin, tau

from architecture import cable, pipe
from mesh_parts import assembly, box, fabric, tube


def ring(x, y, z, radius, gauge=.015, material="ink", turns=1, pitch=0):
    path = [(x+radius*sin(i*tau/28),y+radius*cos(i*tau/28),z+pitch*i/28) for i in range(28*turns+1)]
    for a,b in zip(path,path[1:]):
        tube(material,a,b,gauge,n=7)


def bolts(x,y,z,radius,count,size=.016,depth=.024,phase=0):
    for i in range(count):
        a=phase+tau*i/count
        u=x+radius*cos(a)
        v=y+radius*sin(a)
        tube("zinc",(u,v,z),(u,v,z+depth),size,n=6)


def books(x,y,z,colors):
    for i,mat in enumerate(colors):
        with assembly((x,y+.023+i*.045,z),yaw=sin(x*4+i*2)*.31):
            box("paper",(0,0,0),(.238,.031,.296),.003)
            for dy in [-.018,.018]:
                box(mat,(0,dy,0),(.251,.006,.311),.002)
            box(mat,(-.119,0,0),(.022,.043,.314),.007)
            for t in [-.052,.052]:
                box("brass",(-.125,.0,t),(.018,.044,.013),.002)


def anglepoise(x,y,z,shade="jade"):
    with assembly((x,y,z)):
        tube("iron",(0,0,0),(0,.044,0),.122,.093,n=24,bevel=.007)
        tube("zinc",(0,.03,0),(0,.132,0),.022)
        for sign in [-1,1]:
            points=[(0,.09,.018*sign),(-.17,.428,.018*sign),(.091,.626,.018*sign)]
            for a,b in zip(points,points[1:]):
                tube("ink",a,b,.011,n=8)
            for px,py,_ in points:
                tube("brass",(px,py,.013*sign),(px,py,.034*sign),.026,n=10)
        for i in range(9):
            tube("zinc",(-.005-.014*i,.122+.023*i,.015),(-.007-.014*i,.13+.023*i,.015),.018,n=7)
        tube("iron",(.091,.626,0),(.138,.617,0),.025)
        with assembly((.138,.617,0),roll=.637):
            tube(shade,(0,-.061,0),(0,.016,0),.055,.045,n=18)
            tube(shade,(0,-.16,0),(0,-.054,0),.146,.055,n=20)
            tube("light",(0,-.161,0),(0,-.171,0),.129,n=20)
            tube("brass",(0,-.163,0),(0,-.15,0),.151,n=20)


def racks():
    # Found timber display cases mounted on steel channel rails. All hooks
    # align with the actual receiver/grip coordinate in WeaponRig.stock_rack.
    box("timber",(0,1.786,-3.68),(9.336,3.516,.21))
    for y in [.693,2.781,3.262]:
        box("iron",(0,y,-3.504),(9.242,.115,.099))
    for x in [-3.436,-1.668,0,1.668,3.436]:
        side=abs(x)>3
        width=1.632 if not side else 1.82
        with assembly((x,0,0)):
            box("plank",(0,2.024,-3.444),(width,2.19,.174))
            box("quilt" if not side else "wine",(0,2.04,-3.354),(width-.122,1.941,.018))
            for sign in (-1,1):
                xx=(width/2-.026)*sign
                box("timber",(xx,2.013,-3.324),(.071,2.237,.255))
                box("brass",(xx,2.013,-3.19),(.016,2.138,.018))
                for k in range(3):
                    box("iron",(xx,1.228+k*.804,-3.176),(.081,.127,.022),.003)
                    tube("brass",(xx,1.228+k*.804,-3.18),(xx,1.228+k*.804,-3.151),.019,n=7)
            for y in [.929,3.076]:
                box("timber",(0,y,-3.301),(width+.006,.081,.263))
                box("brass",(0,y,-3.171),(width-.142,.015,.016),.002)
            box("ink",(0,3.006,-3.265),(width-.067,.061,.078))
            box("light",(0,2.968,-3.245),(width-.15,.029,.031))
            for i in range(3):
                y=1.395+i*.504 if side else 1.461+i*.548
                anchors=(-.22,.055) if side else (-.316,.28)
                for dx in anchors:
                    yy=y+.014 if dx>0 else y-.021
                    box("iron",(dx,yy,-3.281),(.034,.026,.199))
                    tube("zinc",(dx,yy,-3.179),(dx,yy+.058,-3.179),.014,n=10)
                    tube("brass",(dx,yy+.058,-3.179),(dx,yy+.069,-3.179),.018,n=10)
                if i<2:
                    box("timber",(0,y+.248,-3.25),(width-.056,.038,.281))
                    box("brass",(.479,y+.247,-3.106),(.229,.072,.014),.004)
                if side:
                    for k in range(6):
                        h=.158 if i==0 else .097
                        z=-3.219
                        xx=-.584+.05*k
                        tube("brass",(xx,y-.229,z),(xx,y-.229+h,z),.018,n=10)
                        tube("ink",(xx,y-.229+h,z),(xx,y-.196+h,z),.017,.005,n=10)
                    box("iron",(-.453,y-.228,-3.219),(.368,.055,.119))
                else:
                    for s in (-1,1):
                        box("iron",(s*.641,y,-3.329),(.017,.152,.027))
                        for k in [-.076,.076]:
                            tube("zinc",(s*.641,y+k,-3.31),(s*.641,y+k,-3.294),.016,n=6)
            for k in range(4):
                for j in range(2):
                    xx=(j-.5)*(width-.038)*.5
                    y=.189+k*.201
                    box("jade" if side else "plank",(xx,y,-3.338),(width*.5-.034,.191,.421))
                    box("brass",(xx,y,-3.113),(.172,.056,.041))
                    box("paper",(xx,y,-3.089),(.133,.028,.013),.002)
    # Gunsmith's tools and a set of brass dies at the till.
    anglepoise(-1.988,1.115,-.983,"wine")
    books(-1.497,1.115,-.701,["book","wine"])
    with assembly((.921,1.115,-.844),yaw=.116):
        box("timber",(0,.027,0),(.66,.052,.319))
        for z in [-.081,0,.081]:
            for j in range(9):
                x=-.218+.054*j
                if z==.081 and j>3:continue
                tube("brass",(x,.047,z),(x,.164,z),.023,n=9)
                tube("oxide",(x,.164,z),(x,.222,z),.019,.004,n=9)
        for s in [-1,1]:
            box("zinc",(s*.296,.064,0),(.026,.051,.343))
    with assembly((-4.848,0,.731),yaw=pi*.5):
        pipe([(-.562,1.362,0),(-.562,2.617,0),(.482,2.617,0),(.482,1.362,0)],.033,"iron")
        for i in range(3):
            x=-.351+.313*i
            cable((x,2.59,0),(x+.186,2.59,0),.268,.016,"cloth")
            tube("jade",(x+.092,2.344,0),(x+.092,1.582,0),.103,n=16)
            for y in [1.605,1.784,2.214]:
                tube("zinc",(x+.092,y,0),(x+.092,y+.061,0),.109,n=16)


def pressure_gauge(x,y,z,r,angle):
    tube("iron",(x,y,z-.144),(x,y,z),r,n=24)
    tube("brass",(x,y,z-.04),(x,y,z+.032),r*1.045,n=24,bevel=.011)
    tube("paper",(x,y,z+.032),(x,y,z+.047),r*.896,n=32)
    for i in range(19):
        a=(i/18-.5)*4.774
        box("ink" if i<15 else "stripe",(x+r*.711*sin(a),y+r*.711*cos(a),z+.052),
            (.011 if i%3==0 else .006,r*(.214 if i%3==0 else .12),.012),.001,roll=-a)
    if angle is not None:
        box("stripe",(x+.246*r*sin(angle),y+.246*r*cos(angle),z+.069),(.016,.772*r,.013),.002,roll=-angle)
    tube("ink",(x,y,z+.063),(x,y,z+.079),r*.104,n=8)


def wheel_valve(x,y,z,r):
    ring(x,y,z,r,.018,"stripe")
    for a in [0.,pi/3.,2*pi/3.]:
        box("oxide",(x,y,z),(.022,r*2,.034),roll=a)
    tube("zinc",(x,y,z-.185),(x,y,z+.049),.042,n=6)


def service_bay():
    # Main breaker board, long banks of tools, an oxy-fuel trolley, two
    # independent high-pressure circuits, and a set of used engine parts.
    wall=-5.826
    with assembly((.155,0,wall)):
        box("ink",(0,1.814,0),(3.595,2.785,.223))
        for i in range(10):
            box("plank",(0,.68+i*.241,.127),(3.396,.229,.065))
        for sign in (-1,1):
            box("zinc",(sign*1.696,1.82,.18),(.061,2.716,.131))
            box("zinc",(0,1.795+sign*1.347,.173),(3.42,.072,.146))
        for n in range(10):
            x=-1.438+n*.144
            h=.632-.028*n
            y=2.744
            tube("zinc",(x,y-h,.204),(x,y,.204),.024,n=8)
            ring(x,y,.208,.043,.015,"zinc")
            tube("ink",(x,y,.116),(x,y,.257),.018,n=8)
            box("zinc",(x,y-h,.204),(.107,.058,.044))
            for dx in [-.038,.038]:
                box("zinc",(x+dx,y-h-.036,.204),(.03,.078,.043),.008,roll=.341)
        for j in range(7):
            x=-1.407+j*.204
            tube("iron",(x,1.389,.214),(x,1.896,.214),.022)
            tube(["stripe","teal","ink"][j%3],(x,1.571,.214),(x,1.36,.214),.044,.037)
        box("frame",(-.799,1.678,.263),(1.527,.046,.13))
        for j in range(2):
            x=.497+j*.76
            ring(x,2.267,.201,.285,.027,"rubber",4,.049)
            tube("brass",(x,2.57,.147),(x,2.57,.434),.046,n=10)
            cable((x,1.995,.319),(x+.268,1.52,.177),.129,.031,"rubber")
        box("iron",(0,1.04,.573),(3.79,.152,1.022))
        for s in [-1,1]:
            for z in [.218,.941]:
                box("teal",(s*1.656,.509,z),(.159,1.02,.158))
            box("teal",(s*1.431,.63,.527),(.703,.689,.786))
            for i in range(3):
                box("blue",(s*1.437,.408+i*.198,.93),(.637,.164,.041))
                box("iron",(s*1.437,.417+i*.198,.957),(.342,.045,.073))
        box("zinc",(-.038,.322,.539),(3.401,.082,.739))
        for i in range(5):
            x=i*.391-.742
            tube("iron",(x,.353,.548),(x,.713,.548),.16,n=18)
            bolts(x,.481,.703,.096,6)
        for x in [-1.306,1.306]:
            anglepoise(x,1.115,.493,"hazard")
        for i in range(3):
            x=-.706+i*.315
            tube("ink",(x,1.119,.617),(x,1.273,.617),.136,n=20)
            tube("iron",(x,1.273,.617),(x,1.354,.617),.106,n=16)
            tube("zinc",(x,1.353,.617),(x,1.36,.617),.089,n=14)
        for s in [-1,1]:
            pipe([(s*1.5,3.206,.148),(s*1.5,3.536,.147),(s*1.5,3.54,.84)],.031,"iron")
        box("ink",(0,3.462,.84),(3.147,.128,.269))
        box("light",(0,3.392,.837),(2.953,.041,.165))
    for s in [-1,1]:
        with assembly((2.714*s,0,-5.647)):
            for x in [-.521,.512]:
                pipe([(x,.092,.061),(x,2.659,.061),(x,2.912,.124),(x,2.912,.27)],.046,"frame")
                for y in [.391,2.743]:
                    tube("zinc",(x,y,.061),(x,y+.074,.061),.073,n=10)
            pressure_gauge(-.172,2.254,.206,.248,-.349*s)
            pressure_gauge(.292,2.263,.192,.159,.953*s)
            for i in range(3):
                x=-.358+.358*i
                tube("zinc",(x,.418,.175),(x,1.857,.175),.052,n=10)
                for y in [.474,1.71]:
                    tube("iron",(x,y,.175),(x,y+.087,.175),.077,n=12)
                wheel_valve(x,1.404-.16*(i%2),.311,.133)
            for y in [.667,1.879,2.723]:
                tube("iron",(-.553,y,.148),(.563,y,.148),.068)
        # Directional hazard chevrons on the central inspection lane.
        for j in range(8):
            x=(2.556+j*.403)*s
            box("hazard",(x,.052,4.774),(.2,.008,1.083),.0,yaw=.373*s)
            box("ink",(x,.052,4.774+.754),(.326,.007,.064),.0)
    with assembly((3.247,.058,-2.17),yaw=-.457):
        box("teal",(0,.096,0),(.931,.157,.733))
        for s in [-1,1]:
            x=s*.209
            tube("ink",(s*.418,.157,.033),(s*.533,.157,.033),.168,n=16)
            tube("zinc",(s*.438,.157,.033),(s*.541,.157,.033),.076,n=10)
            tube("stripe" if s>0 else "marine",(x,.167,0),(x,1.366,0),.172,n=20,bevel=.035)
            tube("iron",(x,1.348,0),(x,1.428,0),.135,.044,n=16)
            tube("brass",(x,1.399,0),(x,1.566,0),.038,n=10)
            pressure_gauge(x,1.484,.128,.081,.56)
            pipe([(s*.414,.161,-.184),(s*.414,1.471,-.226),(s*.048,1.471,-.226)],.022,"frame")
            cable((x,1.477,0),(.49,1.246,.262),.472,.019,"rubber")
        ring(.406,.869,.139,.237,.016,"rubber",5,.03)


def power_unit():
    # A salvaged V block on two welded engine stands; exposed fan, flywheel and headers.
    with assembly((2.809,.049,-1.894),yaw=-.353):
        for s in [-1,1]:
            box("hazard",(s*.429,.163,0),(.113,.159,1.673))
            box("frame",(s*.429,.489,0),(.109,.647,.106))
            box("zinc",(s*.429,.756,0),(.222,.129,.862))
            for z in [-.68,.666]:
                tube("ink",(s*.429-.065,.09,z),(s*.429+.065,.09,z),.087,n=14)
            with assembly((s*.279,1.093,0),roll=-.569*s):
                box("teal",(0,.124,0),(.498,.55,1.192),.049)
                box("iron",(0,.412,0),(.538,.087,1.231),.016)
                box("zinc",(0,.514,0),(.48,.15,1.213),.051)
                for j in range(5):
                    z=-.473+j*.233
                    tube("iron",(.244*s,.189,z),(.399*s,.189,z),.076,n=14)
                    tube("frame",(.399*s,.189,z),(.452*s,-.01,z),.075,n=12)
                    tube("brass",(.109*s,.51,z),(.109*s,.614,z),.037,n=8)
                    cable((.107*s,.599,z),(-s*.23,.414,-.3),-.191,.014,"rubber")
                tube("frame",(.452*s,-.04,-.717),(.452*s,-.04,.514),.088,n=16)
        box("iron",(0,.939,0),(.694,.539,1.214),.082)
        tube("ink",(0,.951,.493),(0,.951,.809),.263,n=26)
        tube("iron",(0,.951,.809),(0,.951,.882),.164,n=21)
        ring(0,.959,.901,.262,.019,"rubber")
        bolts(0,.951,.864,.13,7,.023,.061)
        for j in range(6):
            with assembly((0,1.408,.802),roll=j*pi/3):
                box("zinc",(0,.171,0),(.094,.254,.036),.011,tilt=.148)
        tube("brass",(0,1.408,.729),(0,1.408,.869),.086,n=12)
        tube("ink",(0,1.424,-.072),(0,1.834,-.072),.134,n=12)
        tube("stripe",(0,1.784,-.072),(0,1.942,-.072),.273,n=26,bevel=.021)
        tube("zinc",(0,1.93,-.072),(0,1.968,-.072),.165,n=24)
    books(-1.96,1.115,-.496,["wine","cloth","book"])
    anglepoise(-.62,1.115,-.733,"stripe")


def surgery():
    # Overhead swing arm, lamp reflector and the articulated drip line.
    with assembly((-3.511,0,-2.37)):
        tube("zinc",(0,3.831,0),(0,3.204,0),.047)
        tube("iron",(0,3.823,0),(0,3.714,0),.221,n=16)
        pipe([(0,3.216,0),(.835,3.115,.38),(.812,2.751,.374),(.48,2.701,.711)],.048,"zinc")
        for p in [(0,3.191,0),(.824,2.756,.373),(.823,3.122,.38)]:
            tube("milk",p,(p[0],p[1]+.136,p[2]),.091,n=16,bevel=.012)
        with assembly((.476,2.581,.692),tilt=.56,roll=-.248):
            tube("milk",(0,.123,0),(0,-.012,0),.217,.452,n=28)
            tube("jade",(0,-.012,0),(0,-.114,0),.452,n=24,bevel=.011)
            tube("ink",(0,-.109,0),(0,-.127,0),.397,n=24)
            for j in range(8):
                x,z=.274*cos(j*pi/4),.274*sin(j*pi/4)
                tube("light",(x,-.12,z),(x,-.154,z),.079,n=12)
            tube("zinc",(0,-.119,0),(0,-.277,0),.048)
    cable((-3.615,2.044,-2.922),(-3.042,1.094,-2.578),.58,.009,"cloth")
    # Gathered reusable privacy screen on a short ceiling rail.
    def pleat(u,v):
        edge=.043*sin(12*pi*u)
        return (-4.783+.942*u+.127*sin(pi*v)*(.5-u),.337+2.241*v+edge*.35,
                -.608+.061*cos(24*pi*u)+.054*sin(tau*v+u*4))
    fabric("quilt",87,12,pleat,.009)
    for i in range(12):
        ring(-4.722+i*.075,2.614,-.607,.049,.008,"zinc")
    for side in [-1,1]:
        x=side*.648
        box("timber",(x,.617,-.981),(1.216,.066,.054))
        box("timber",(x,.199,-.981),(1.216,.052,.054))
    # Small enamel instrument basin and disinfectant bottles.
    with assembly((2.872,1.244,-1.268)):
        tube("milk",(0,0,0),(0,.112,0),.193,.238,n=21)
        tube("jade",(0,.101,0),(0,.133,0),.243,n=21)
        tube("ink",(0,.132,0),(0,.137,0),.227,n=21)
        for i in range(4):
            tube("zinc",(-.134,.1,.058-i*.015),(.172,.214,-.156+.097*i),.011,n=8)
    for i in range(5):
        x=.532+.143*i
        z=-1.448+.046*sin(i*6.56)
        h=.166+.041*cos(i*4)
        tube("bottle",(x,1.116,z),(x,1.116+h,z),.063,n=12,bevel=.007)
        tube("paper",(x,1.152,z),(x,1.211,z),.064,n=12)
        tube("jade",(x,1.115+h,z),(x,1.153+h,z),.042,n=10)
    books(-.525,1.115,-1.361,["wine","quilt","book"])
    anglepoise(-1.699,1.115,-1.586)
    # A narrow transom light above the apothecary drawers.
    box("ink",(0,3.224,-3.46),(3.269,.123,.233))
    box("light",(0,3.167,-3.432),(3.048,.052,.11))
    for i in range(3):
        x=(i-1)*1.17
        for j in range(6):
            y=.327+.394*j
            for dx in [-.405,.405]:
                box("brass",(x+dx,y,-3.187),(.15,.087,.018))
                box("paper",(x+dx,y,-3.171),(.121,.059,.014))
                box("ink",(x+dx,y,-3.163),(.081,.009,.008))


def exchange_cases():
    """A wall-hung trunnion cradle with a testing bench underneath.

    Visible stock is mounted at runtime, using the very same meshes as the
    hunter and the vehicle. Keep the actual shelf brackets at those hardpoints.
    """
    from letterpress import notice, page

    # Salvaged timbers backed with faded velvet. Flank lights are masked
    # above the merchandise to keep the actual emitters out of the sight line.
    for x, w in [(-4.156,2.284),(0,5.954),(4.156,2.284)]:
        box("frame",(x,2.197,-4.763),(w,3.135,.141),.039)
        box("quilt" if x else "wine",(x,2.275,-4.645),(w-.117,2.861,.104))
        for s in [-1,1]:
            u=x+s*(w*.5-.044)
            box("timber",(u,2.273,-4.518),(.122,2.962,.272))
            box("brass",(u,2.293,-4.38),(.035,2.834,.028))
            box("frame",(u,3.74,-4.501),(.201,.119,.396))
            for j in range(4):
                tube("brass",(u,1.041+j*.747,-4.384),(u,1.041+j*.747,-4.336),.031,n=6)
        box("boards",(x,3.829,-4.527),(w+.016,.134,.745),.022)
        box("brass",(x,3.724,-4.215),(w+.014,.111,.073))
        box("filament",(x,3.73,-4.314),(w-.427,.036,.107))
        box("timber",(x,.54,-4.581),(w-.056,1.001,.464))
        box("plank",(x,1.067,-4.376),(w,.121,.926),.012)
        count=5 if x==0 else 2
        for j in range(count):
            u=x+w*((j+.5)/count-.5)
            for y in [.323,.768]:
                box("jade",(u,y,-4.263),(w/count-.046,.411,.159),.011)
                box("brass",(u,y+.093,-4.172),(.265,.086,.034))
                pipe([(u-.136,y-.043,-4.183),(u-.124,y-.09,-4.126),(u+.124,y-.09,-4.126),(u+.136,y-.043,-4.183)],.018,"iron")
    # The centrepiece is a salvaged electrical cannon. Half the bench below
    # it is the charging station, with an ammeter and replaceable porcelain insulators.
    for x in [-2.209,1.826]:
        box("iron",(x,2.614,-4.517),(.241,1.196,.223))
        box("iron",(x,2.314,-4.213),(.227,.119,.838))
        for y in [2.159,3.072]:
            tube("zinc",(x,y,-4.411),(x,y,-4.357),.055,n=6)
        for z in [-4.446,-3.857]:
            box("jade",(x,2.501,z),(.201,.361,.108))
    for j in range(4):
        z=-4.369+j*.078
        cable((-2.438,2.526,z),(-1.887,1.795,z),.266,.023,"rubber" if j!=2 else "stripe")
    box("ink",(-1.889,1.458,-4.314),(1.827,.662,.619),.034)
    box("marine",(-1.889,1.442,-3.991),(1.738,.561,.039),.015)
    for i in range(2):
        pressure_gauge(-2.448+i*.426,1.472,-3.919,.164,.566+i*1.056)
    for i in range(3):
        x=-1.674+.209*i
        box("iron",(x,1.391,-3.955),(.137,.23,.093),.017)
        box("stripe" if i==2 else "ochre",(x,1.426,-3.905),(.088,.127,.109),.019,tilt=.343*sin(i))
        tube("light",(x,1.668,-3.981),(x,1.668,-3.944),.042,n=12)
    for i in range(6):
        x=-.639+.267*i
        tube("frame",(x,1.129,-4.294),(x,1.337,-4.294),.115,n=12)
        for j in range(4):
            y=1.322+.093*j
            tube("milk",(x,y,-4.294),(x,y+.089,-4.294),.116,.063,n=16,bevel=.006)
        tube("brass",(x,1.653,-4.294),(x,1.764,-4.294),.049,n=10)
        if i:
            cable((x-.267,1.742,-4.294),(x,1.742,-4.294),.046,.016,"oxide")
    anglepoise(1.113,1.127,-4.412,"stripe")
    books(1.602,1.131,-4.304,["book","wine","paper"])
    with assembly((2.334,1.137,-4.414),yaw=-.33):
        box("timber",(0,.25,0),(.815,.51,.561))
        for s in [-1,1]:
            box("iron",(s*.263,.25,0),(.085,.536,.571))
        box("brass",(0,.261,.301),(.083,.174,.043))
    # Left of the merchant: two ready rifles, a piece of the original plans.
    for y in [1.52,2.21]:
        for x in [-4.469,-3.891]:
            box("brass",(x,y-.116,-4.459),(.066,.055,.337))
            box("brass",(x,y-.072,-4.286),(.065,.113,.038))
    notice(12,-4.753,3.042,-4.577,.728,.041)
    notice(13,-3.792,3.117,-4.575,.607,-.059)
    # A launcher presented obliquely towards the aisle on the right.
    for x in [3.768,4.385]:
        box("frame",(x,1.815,-4.397),(.114,1.361,.396))
        box("iron",(x,2.114,-4.179),(.155,.138,.714))
    for j in range(5):
        x=3.527+j*.274
        for mat,y,r,h,r2 in [("iron",1.128,.105,.053,.105),("oxide",1.181,.087,.374,.087),
            ("brass",1.551,.078,.126,.047),("stripe",1.676,.047,.093,.009)]:
            tube(mat,(x,y,-4.186),(x,y+h,-4.186),r,r2,n=16)
    for y in [3.007,3.263]:
        box("iron",(4.175,y,-4.531),(1.721,.113,.122))
        for i in range(7):
            box("brass",(3.486+.226*i,y,-4.458),(.123,.064,.055))
    with assembly((.362,1.119,-1.154),tilt=-pi*.5,yaw=-.136):
        page(12,.432,.624,.007)
