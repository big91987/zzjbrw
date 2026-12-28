"""Stowage and interchangeable running gear for the original tracked vehicle.

Barrels share the trunnion as origin. Breeches travel with the gun, cradles
stay pinned to the turret. -Z is the line of fire. Dimensions in metres.
"""

from math import cos, pi, sin, tau

from coachwork import lamp_glass
from mesh_parts import assembly, box, finish, loft, panel, tube, turned


def pipe(points, radius, material="steel", n=9):
    for a, b in zip(points, points[1:]):
        tube(material, a, b, radius, n=n)


def recovery_kit():
    # Three strands of hawser coiled around two reinforced front deck cleats.
    with assembly((0, 1.349, -2.22), tilt=-.255):
        for side in (-1, 1):
            x = side * 1.064
            box("oxide", (x, .022, 0), (.226, .057, .364), .015)
            for z, r in [(0, .061), (.068, .097)]:
                tube("iron", (x, z, 0), (x, z+.093, 0), r, n=16, bevel=.009)
            for i in range(2):
                arc = [(x + .128*side*cos(a*pi/16), .058 + i*.032, .128*sin(a*pi/16)) for a in range(-8, 9)]
                pipe(arc, .018)
                pipe([(x, .058+i*.032, side*.128), (.33*side, .07+i*.032, side*.204), (-x, .06+i*.032, side*.128)], .018)
            for z in [-.262,.263]:
                tube("steel", (side*.87,0,z),(side*.87,.032,z),.039,n=6)
        for x in [-.6,.537]:
            box("oxide", (x,.093,0),(.059,.033,.445))
            for z in (-.213,.213):
                tube("steel",(x,-.02,z),(x,.115,z),.024,n=6)
        # Spare shoes just under the driver's port.
        for i in range(-3,4):
            x = i * .164
            box("iron", (x, .045, .398), (.155, .074, .436))
            box("rubber", (x, .086, .398), (.111, .048, .355))
            tube("steel",(x-.073,.061,.166),(x-.073,.061,.628),.026,n=9)
        for s in (-1,1):
            with assembly((s*.803,.041,.465),tilt=.25):
                box("paint",(0,.055,0),(.37,.13,.258),.023)
                box("iron",(0,.07,-.14),(.288,.089,.041))
                box("lens",(0,.07,-.164),(.255,.057,.014),.002)
                box("steel",(0,.12,-.15),(.301,.021,.068))

    # Pioneer's spade in spring clips and a saw sleeve along the two mudguards.
    with assembly((-1.493, 1.591, -.697),yaw=pi/2):
        tube("wood",(-.784,0,0),(.495,0,0),.032,n=16)
        tube("iron",(.371,0,0),(.683,0,0),.04,.058)
        with assembly((0,-.012,0),tilt=-pi/2):
            panel("steel",[(.528,.094),(.607,.14),(.858,.126),(.987,0),(.858,-.126),(.607,-.14),(.528,-.094)],0,.022)
            for s in [-1,1]:
                tube("iron",(-.643,0,0),(-.816,s*.091,0),.019)
                tube("steel",(.52,.101*s,0),(.853,.119*s,0),.016,n=7)
            tube("wood",(-.816,-.105,0),(-.816,.105,0),.024)
        for x in (-.338,.259):
            box("iron",(x,0,0),(.057,.124,.126))
            box("steel",(x,.069,0),(.093,.026,.133))
    for side in (-1,1):
        x=side*1.35
        for i in range(5):
            y=1.328+i*.084
            box("steel",(x,y,2.445),(.196,.009,.012),.002)
        tube("oxide",(x,1.534,2.43),(x,1.534,2.457),.189,n=28,bevel=.012)
        tube("iron",(x,1.534,2.458),(x,1.534,2.471),.138,n=28)
        tube("olive",(x,1.534,2.471),(x,1.534,2.48),.12,n=28)
        tube("steel",(x+.084,1.614,2.47),(x+.084,1.614,2.501),.026,n=6)
        pipe([(x,1.743,1.49),(x,1.817,1.49),(x,1.84,1.63),(x,1.795,1.86)],.024,"rubber")
        # Tail end tiedowns and free-hanging D rings.
        for y in [.559,1.282]:
            with assembly((.798*side,y,2.687),tilt=.16):
                ring=[(.073*cos(i*tau/18),-.086+.091*sin(i*tau/18),.079) for i in range(19)]
                pipe(ring,.019,"iron")
                tube("steel",(0,.02,-.168),(0,.02,.094),.032)
        for i in range(8):
            a=tau*i/8
            p=(side*.785+.137*cos(a),.946+.137*sin(a),2.679)
            tube("steel",p,(p[0],p[1],2.72),.018,n=6)
        for i in range(4):
            box("steel",(.939*side,1.093+i*.064,2.654),(.116,.028,.065),.003,.34)
    # Jack with telescopic thread, cage and valve handle, parallel to deck.
    with assembly((1.468,1.598,.348)):
        box("oxide",(0,.032,-.652),(.217,.226,.062))
        tube("iron",(0,0,-.637),(0,0,.49),.079,n=12)
        for i in range(9):
            z=.346+i*.037
            tube("steel",(0,0,z),(0,0,z+.021),.089,n=12)
        tube("iron",(0,0,.53),(0,0,.685),.073,n=16)
        box("iron",(0,.034,.691),(.172,.182,.018))
        for z in [-.417,.255]:
            box("oxide",(0,0,z),(.224,.181,.036))
            box("steel",(0,.104,z),(.225,.034,.052))


def smoke_bank(side):
    """The open cups and the cable duct share a bolted cradle on each cheek."""
    with assembly((side * 1.181, .409, -.407),roll=side*.448):
        box("oxide",(0,0,0),(.123,.173,.691),.019)
        box("iron",(side*.064,0,0),(.032,.136,.659),.009)
        for end in (-1,1):
            for y in (-.048,.048):
                tube("steel",(.072*side,y,end*.301),(.093*side,y,end*.301),.015,n=6)
    for i in range(3):
        z=-.578+i*.212
        with assembly((side*1.137,.338,z),yaw=side*(2.189-.099*i),tilt=-.704+.034*i):
            tube("bore",(0,0,.064),(0,0,.162),.061,n=28)
            turned("iron",[(.041,.077),(.093,.087),(.462,.087),(.475,.078),(.475,.065),(.041,.065)],32)
            turned("steel",[(.406,.086),(.406,.094),(.459,.094),(.475,.084),
                             (.483,.079),(.483,.068),(.474,.063),(.445,.062),(.445,.086)],32)
            turned("bore",[(.16,.067),(.16,.061),(.46,.061),(.46,.066)],32)
            for k in [.199,.372]:
                turned("oxide",[(k,.086),(k,.092),(k+.018,.092),(k+.018,.086)],28)
            for k in (-1,1):
                tube("steel",(k*.085,0,.211),(k*.099,0,.211),.012,n=6)
            box("iron",(0,-.085,.289),(.033,.019,.118),.007)
            tube("copper",(0,-.094,.263),(0,-.094,.291),.008,n=12)
        pipe([(side*1.321,.433,z-.103),(side*1.328,.334,z-.09),
              (side*1.314,.288,z-.067),(side*1.169,.271,z-.056)],.008,"rubber")
    pipe([(side*1.203,.251,-.726),(side*1.255,.273,-.201),
          (side*1.212,.282,-.086)],.014,"rubber")


def objective(radius,depth):
    # The lip and outer protective rim stand proud of the optical surface.
    r=radius
    turned("steel",[(0,r),(-.68*depth,r),(-depth,.935*r),
           (-depth,.866*r),(-.92*depth,.778*r),(0,.778*r)],36)
    turned("iron",[(-.358*depth,.793*r),(-.913*depth,.793*r),
           (-.913*depth,.697*r),(-.358*depth,.697*r)],36)
    turned("bore",[(-.56*depth,.733*r),(-.853*depth,.733*r),
           (-.853*depth,.66*r),(-.56*depth,.66*r)],36)
    lamp_glass("lens",(0,0,-.635*depth),.691*r,.13*depth,pi,12)
    for i in range(6):
        a=tau*i/6
        x,y=.883*r*cos(a),.883*r*sin(a)
        tube("bore",(x,y,-depth),(x,y,-depth-.002),.033*r,n=6)


def turretrack():
    # A roll of tightly secured tarpaulin with a scalloped edge, uneven
    # compression at the three belts and the spiral visible on both ends.
    def fold(u,a):
        x=-.819+u*1.591
        squeeze=sum(max(0,1-abs(x-k)/.128) for k in [-.627,-.098,.514])
        r=.164-.026*squeeze+.009*sin(a*4+u*8)+.006*cos(a*13+u*5)+.006*sin(x*53)
        return (x,.841+r*cos(a),1.328+r*sin(a))
    loft("sand",[[fold(i/40,tau*j/32) for j in range(32)] for i in range(41)],True)
    for x in [-.821,.776]:
        pts=[]
        for i in range(61):
            r=.02+.128*i/60
            pts.append((x,.841+r*cos(.355*i),1.328+r*sin(.355*i)))
        pipe(pts,.008,"webbing",7)
    for x in [-.627,-.098,.514]:
        tube("webbing",(x-.038,.841,1.328),(x+.038,.841,1.328),.155,n=24)
        box("iron",(x,.856,1.482),(.096,.096,.02))
        box("steel",(x,.854,1.495),(.073,.063,.014))
        box("webbing",(x,.841,1.511),(.042,.048,.021))
        box("webbing",(x,.648,1.493),(.063,.318,.012),.003,-.07)
    for x in (-.633,.015,.624):
        box("steel",(x,.555,1.558),(.137,.092,.016))
        box("iron",(x,.565,1.579),(.089,.128,.025))
        box("steel",(x,.576,1.592),(.074,.082,.018))
    # Flexible radio feed, service pipes, armoured optical rangefinder.
    pipe([(-.853,.934,.784),(-.702,.939,.675),(-.66,.857,.62),(-.28,.863,.62),(-.216,.86,.31)],.015,"rubber")
    for side in (-1,1):
        for i in range(7):
            x=(i*.189-.565)
            tube("steel",(x,.822,.89*side),(x,.859,.89*side),.028,n=6)
        with assembly((side*.614,.622,-1.094)):
            box("oxide",(0,0,0),(.356,.252,.467),.028)
            box("iron",(0,0,-.244),(.306,.208,.061))
            with assembly((0,0,-.274)):
                objective(.086,.069)
            for y in (-.075,.075):
                for x in (-.121,.121):
                    tube("steel",(x,y,-.269),(x,y,-.289),.011,n=6)
            box("steel",(0,.114,-.224),(.345,.04,.228))
    with assembly((-.035,.888,-.652)):
        box("iron",(0,0,0),(.5,.192,.338),.027)
        for i in [-1,1]:
            tube("steel",(i*.113,0,-.114),(i*.113,0,-.215),.09,n=20)
            with assembly((i*.113,0,-.214)):
                objective(.092,.064)
        box("paint",(0,.093,-.067),(.551,.042,.473))
    # Shared fixed mantlet and rocket cradles.
    box("oxide",(0,.414,-1.335),(.798,.504,.617),.09)
    for s in (-1,1):
        tube("iron",(s*.357,.414,-1.357),(s*.453,.414,-1.357),.224,n=24,bevel=.017)
        for i in range(8):
            a=tau*i/8
            tube("steel",(s*.443,.414+.149*sin(a),-1.357+.149*cos(a)),(s*.469,.414+.149*sin(a),-1.357+.149*cos(a)),.022,n=6)
    box("iron",(1.221,.654,.284),(.349,.362,.576),.038)
    box("oxide",(1.374,.632,.264),(.118,.633,.868),.032)
    tube("iron",(-.712,.4,-1.171),(-.712,.4,-1.446),.131,n=20,bevel=.012)


def sleeve(z0,z1,r,mat,r2=None):
    tube(mat,(0,0,-z0),(0,0,-z1),r,r2,n=32,bevel=min(.008,(z1-z0)*.2))


def nuts(z,radius,size,count,at=0):
    for i in range(count):
        a=at+i*tau/count
        x,y=radius*cos(a),radius*sin(a)
        tube("steel",(x,y,-z-.64*size),(x,y,-z+.45*size),size,n=6,bevel=.13*size)


def nose(z,radius,length,opening,mat="iron",sides=44):
    """Turn the exterior lip back into the dark mouth. The ribbed chamfer
    catches light even when the sun is directly behind the vehicle."""
    with assembly((0,0,-z)):
        r=radius
        o=opening
        turned(mat,[(length,r*.872),(length*.86,r),(.13*length,r),(.032*length,r*.93),
                     (0,r*.872),(0,o*1.089),(.041*length,o),(.72*length,o),
                     (length,o*1.117)],sides)
        turned("steel",[(length*.292,r*.998),(length*.292,r*1.016),
                (length*.341,r*1.016),(length*.341,r*.997)],sides)
        turned("bore",[(.075*length,o*1.01),(.118*length,o*.967),(.82*length,o*.967),
                (.82*length,o*1.05)],sides)
        tube("bore",(0,0,length*.72),(0,0,length*.79),o*1.063,n=sides)


def clamp(z,r,w,mat,eyes=False):
    sleeve(z,z+w,r,mat)
    for s in [-1,1]:
        box("iron",(s*r*.973,0,-z-.5*w),(.224*r,.346*r,w*1.024),.008)
        for j in [-1,1]:
            tube("steel",(s*r*1.013,j*.131*r,-z-w*.5),
                 (s*r*1.013,j*.217*r,-z-w*.5),.115*r,n=6,bevel=.0021)
    if eyes:
        for side in [-1,1]:
            with assembly((side*r*.805,r*.598,-z-w*.5),roll=-side*.966):
                box("iron",(0,.007,0),(r*.45,r*.12,w),.004)
                with assembly((0,r*.187,0),yaw=pi*.5):
                    turned("steel",[(-w*.17,r*.181),(-w*.17,r*.105),(w*.17,r*.105),
                          (w*.17,r*.181)],18,.0017)


def brake(z,length,r,count):
    """Open sided brake, individual forged ribs and machined lips."""
    sleeve(z-.034,z+length*.87,.449*r,"bore")
    for i in range(count):
        k=z+length*i/count
        sleeve(k-.024,k+.037,r,"iron")
        sleeve(k+.022,k+.04,r*.952,"steel")
    for sign in [-1,1]:
        box("steel",(0,sign*r*.798,-z-length*.5),(r*1.294,r*.386,length+.021),.02)
        for j in range(count):
            box("iron",(0,sign*r*.903,-z-(j+.5)*length/count),(.114,r*.234,length*.68/count),.014)
        for s in [-1,1]:
            for k in range(count):
                tube("iron",(s*.41*r,.89*sign*r,-z-k*length/count),
                      (s*.41*r,1.038*sign*r,-z-k*length/count),.068*r,n=6,bevel=.0018)
    nose(z+length+.073,r,.114,r*.459)
    nuts(z+length+.002,.86*r,.076*r,12,pi/12)


def trunnion():
    # Collapsible boot and split retaining ring.
    sleeve(-.044,.676,.252,"iron",.227)
    sleeve(.349,.55,.244,"oxide")
    sleeve(.59,.747,.239,"steel")
    for z,r in [(.303,.256),(.552,.253),(.706,.246)]:
        clamp(z,r,.037,"iron")
    nuts(.75,.219,.0167,12)
    for k in range(6):
        z=.745+k*.064
        r=.212-.008*k
        sleeve(z-.009,z+.019,r*.925,"rubber",r*1.061)
        sleeve(z+.018,z+.041,r*1.061,"rubber",r*1.061)
        sleeve(z+.041,z+.067,r*1.061,"rubber",r*.925)
    sleeve(.765,1.242,.167,"iron")


def scout_cannon():
    trunnion()
    sleeve(.734,3.71,.095,"steel")
    sleeve(.975,1.872,.139,"oxide")
    for z in [1.128,1.503,1.758]:
        clamp(z,.158,.047,"iron",z==1.128)
    for s in [-1,1]:
        for sign in [-1,1]:
            box("paint",(.106*s,.093*sign,-1.464),(.017,.077,.645),.004,roll=s*sign*.73)
            pipe([(.116*s,sign*.106,-1.817),(.132*s,.115*sign,-1.913),
                (.133*s,.115*sign,-2.268),(.116*s,.106*sign,-2.382)],.013,"iron")
    sleeve(1.826,1.909,.14,"steel",.17)
    sleeve(1.907,2.368,.17,"iron")
    sleeve(2.348,2.435,.171,"steel",.111)
    for z in (1.912,2.326):clamp(z,.178,.044,"oxide")
    sleeve(2.424,3.588,.111,"paint")
    sleeve(2.427,2.721,.122,"oxide",.116)
    for z in [2.456,2.702,3.218,3.596]:clamp(z,.126,.036,"iron")
    for z in [3.28,3.45]:sleeve(z,z+.043,.113,"trim")
    for side in [-1,1]:
        pipe([(.087*side,-.047,-2.414),(.113*side,-.054,-2.532),
              (.107*side,-.047,-3.238)],.008,"steel")
        box("iron",(side*.133,0,-3.821),(.037,.132,.331),.014)
        for k in range(3):
            box("bore",(side*.15,0,-3.719-k*.096),(.013,.079,.067),.006,tilt=.277)
    sleeve(3.611,3.862,.143,"iron")
    clamp(3.651,.155,.047,"steel")
    nose(4.024,.15,.192,.059)
    nuts(3.698,.135,.011,12,pi/12)
    finish("g88")


def rail_mount():
    sleeve(.964,1.718,.193,"iron")
    clamp(1.188,.21,.109,"steel",True)
    for s in [-1,1]:
        with assembly((.151*s,0,0)):
            box("iron",(0,0,-3.162),(.149,.307,3.418),.026)
            box("coil",(-.066*s,0,-3.411),(.031,.059,3.336),.004)
            for sign in [-1,1]:
                box("steel",(-.061*s,sign*.136,-3.241),(.065,.054,3.294),.007)
                box("rubber",(.031*s,sign*.167,-3.245),(.096,.063,3.423),.018)
            for k in range(7):
                z=-1.823-k*.318
                box("rubber",(.058*s,0,z),(.146,.424,.286),.033)
                for j in range(6):
                    box("copper",(.071*s,0,z-.091+j*.036),(.139,.447,.029),.009)
                for j in [-1,1]:
                    box("steel",(.067*s,0,z+j*.127),(.167,.455,.024),.01)
                    box("iron",(.123*s,.033,z+j*.146),(.067,.253,.054),.011)
                    for y in [-.081,.078]:
                        tube("steel",(.14*s,y,z+j*.146),(.168*s,y,z+j*.146),.018,n=6,bevel=.003)
                box("bore",(.145*s,.011,z),(.019,.087,.121),.009)
                box("coil",(.153*s,.011,z),(.012,.02,.084),.003)
            for j in [-1,1]:
                tube("iron",(.14*s,.184*j,-1.542),(.14*s,.184*j,-4.203),.024,n=12)
                for k in range(4):
                    z=-1.667-k*.636
                    box("steel",(.136*s,j*.184,z),(.101,.095,.085),.013)
                cable=[(.14,1.316),(.18,1.651),(.206,2.328),(.203,2.584),(.139,2.826)]
                pipe([(x*s,j*.128,-z) for x,z in cable],.018,"rubber",12)
            # Long split fork, cross-vented ceramic armour and bolted end plates.
            box("iron",(0,0,-4.786),(.161,.332,.804),.024)
            for j in [-1,1]:
                box("steel",(.044*s,.15*j,-4.667),(.114,.065,.911),.011)
                box("trim",(.061*s,.159*j,-4.948),(.114,.062,.075),.006)
            box("paint",(.083*s,0,-4.397),(.068,.264,.736),.024)
            for k in range(8):
                box("bore",(.115*s,.016,-4.16-k*.064),(.012,.137,.038),.004,tilt=.361)
            for k in range(3):
                z=-4.794-k*.087
                box("steel",(.086*s,0,z),(.028,.264,.053),.004,tilt=-.13)
            box("steel",(0,0,-5.14),(.195,.376,.17),.034)
            box("bore",(0,0,-5.215),(.146,.32,.041),.011)
            for j in [-1,1]:
                box("copper",(-.043*s,.081*j,-5.237),(.036,.104,.022),.005)
                tube("steel",(.025*s,.117*j,-5.238),(.025*s,.117*j,-5.247),.019,n=6)
            box("coil",(-.043*s,0,-5.242),(.036,.072,.014),.006)
    for z in (1.451,2.624,3.895):
        box("oxide",(0,0,-z),(.624,.482,.117),.029)
        for side in [-1,1]:
            for sy in [-1,1]:
                box("paint",(.211*side,.212*sy,-z),(.235,.089,.169),.016)
                for x in [.144,.269]:
                    tube("steel",(x*side,.251*sy,-z),(x*side,.277*sy,-z),.019,n=6)
        box("iron",(0,.253,-z),(.212,.045,.102),.009)
        box("coil",(0,.275,-z),(.142,.013,.025),.004)
    for s in [-1,1]:
        with assembly((s*.184,.0,0)):
            sleeve(.921,1.657,.114,"paint")
            for z in [1.023,1.319,1.491]:clamp(z,.122,.054,"iron")
            for j in range(5):sleeve(1.101+.041*j,1.119+.041*j,.12,"steel")
            pipe([(s*.01,.01,-.746),(s*.128,.017,-.883),(s*.133,.028,-1.104)],.034,"rubber")


def heavy_guns():
    scout_cannon()
    for name in ["g105","g125","howitzer","rail_t"]:
        trunnion()
        if name=="g105":
            sleeve(.737,4.05,.151,"steel",.093)
            sleeve(1.136,2.117,.166,"oxide")
            for i in range(10):
                a=tau*i/10
                box("paint",(.17*sin(a),.17*cos(a),-1.615),(.075,.03,.946),.009,roll=-a)
            for z in (1.12,1.278,1.97,2.083):
                clamp(z,.191,.065,"iron",z==1.278)
            sleeve(2.267,2.859,.168,"paint")
            sleeve(2.786,2.921,.169,"iron",.118)
            for s in [-1,1]:
                box("oxide",(s*.163,0,-2.531),(.054,.111,.421),.012)
                for j in range(7):
                    box("iron",(s*.19,0,-2.374-.052*j),(.018,.072,.024),.006,tilt=.279)
            for z in [2.279,2.679]:clamp(z,.18,.059,"steel")
            sleeve(2.916,4.021,.124,"oxide",.104)
            for z in [3.636,3.747,3.859]:
                sleeve(z,z+.048,.114,"trim")
            clamp(3.981,.126,.074,"steel")
            brake(4.019,.533,.148,3)
        elif name=="g125":
            sleeve(.821,5.186,.161,"steel",.097)
            for z in [1.153,1.938,2.736,4.179]:
                r=.177 if z<3 else .139
                sleeve(z,z+.657,r,"paint" if z<3 else "iron")
                clamp(z-.02,r+.014,.069,"iron" if z<3 else "trim",z==1.153)
                clamp(z+.631,r+.01,.054,"steel")
                for s in [-1,1]:
                    box("oxide",(s*r*.81,-.57*r,-z-.34),(.03,.067,.564),.008,roll=-.612*s)
                    for j in [-1,1]:
                        tube("steel",(s*r*.81,-.57*r,-z-.34+.236*j),
                             (s*r*.943,-.671*r,-z-.34+.236*j),.017,n=6,bevel=.002)
            sleeve(3.487,3.729,.159,"iron",.204)
            sleeve(3.704,4.073,.204,"oxide")
            for i in range(10):
                a=tau*i/10
                box("iron",(.203*sin(a),.203*cos(a),-3.914),(.081,.023,.329),.009,roll=-a)
            sleeve(4.073,4.174,.204,"iron",.134)
            sleeve(4.931,5.284,.127,"steel")
            clamp(5.023,.136,.037,"iron")
            nose(5.414,.134,.183,.068)
            box("iron",(0,.156,-5.217),(.101,.115,.209))
            box("lens",(0,.162,-5.106),(.076,.043,.017))
            box("steel",(0,.213,-5.214),(.136,.019,.255),.003)
            for s in [-1,1]:
                box("iron",(s*.062,.165,-5.21),(.018,.106,.222),.004)
                tube("steel",(s*.064,.165,-5.217),(s*.083,.165,-5.217),.024,n=6)
        elif name=="howitzer":
            sleeve(.881,2.52,.21,"oxide",.18)
            for z in [1.18,1.271,1.362,1.793,1.91,2.192]:
                clamp(z,.221,.067,"steel" if z<1.5 else "iron",z in [1.362,2.192])
            for s in [-1,1]:
                with assembly((s*.216,-.114,0)):
                    sleeve(.169,1.475,.092,"paint")
                    sleeve(1.408,1.778,.057,"steel")
                    for z in [.526,.711,1.29,1.427]:clamp(z,.104,.046,"iron")
                    for j in range(15):
                        sleeve(.779+.031*j,.797+.031*j,.096,"oxide")
                    box("iron",(0,.038,-1.787),(.174,.166,.086))
                    pipe([(.028*s,.022,-.639),(.116*s,.016,-.717),(.126*s,-.036,-1.103),(.113*s,-.029,-1.29),
                            (.039*s,0,-1.326)],.014,"copper")
                    tube("steel",(s*.067,.039,-1.782),(s*.106,.039,-1.782),.043,n=6,bevel=.004)
            for i in range(6):
                a=tau*i/6
                box("iron",(.194*sin(a),.194*cos(a),-2.077),(.091,.024,.239),.005,roll=-a)
            brake(2.324,.715,.28,2)
        else:
            rail_mount()
        finish(name)


def coax_receiver(r,w,length,mat):
    for z in [-.055,.018,.193]:
        sleeve(z,z+.023,r,"iron")
    sleeve(-.027,.097,r*.942,"steel")
    sleeve(.042,length,r*.81,"rubber")
    # Faceted castings, the latch and ventilated feed cover.
    cut=.029
    h=r*.839
    outline=[(-w+cut,h),(w-cut,h),(w,h-cut),(w,-h+cut),(w-cut,-h),(-w+cut,-h),(-w,-h+cut),(-w,h-cut)]
    panel("iron",outline,-(.084+length)*.5,length-.084)
    for s in [-1,1]:
        box(mat,(s*(w-.004),0,-.5*(.08+length)),(.029,h*1.239,length-.11),.009)
        for i in range(4):
            z=-.164-(length-.236)*i/3
            box("bore",((w+.009)*s,0,z),(.006,.062,.021),.004,tilt=.24)
            box("steel",((w+.011)*s,0,z-.009),(.006,.061,.006),.0017,tilt=.24)
        for y in [-.045,.045]:
            for z in [-.123,-length+.046]:
                tube("steel",(s*(w+.009),y,z),(s*(w+.023),y,z),.0092,n=6,bevel=.0013)
        box("steel",(s*(w-.018),-.065,-.5*(.08+length)),(.027,.022,length-.085),.005)
        tube("iron",(s*w*.867,h,-.096),(s*w*.867,h,-.142),.015,n=12,bevel=.0015)
    box(mat,(0,h+.002,-.5*(.088+length)),(2*w-.053,.026,length-.081),.009)
    box("iron",(0,h+.016,-.5*(.066+length)),(w,.009,length-.18),.003)
    for i in [-1,1]:
        tube("steel",(i*w*.776,h+.007,-.137),(i*w*.776,h+.007,-length+.051),.011,n=10)
    pipe([(-w*.62,h+.012,-.19),(-w*.42,h+.052,-.198),(w*.42,h+.052,-.198),
         (w*.62,h+.012,-.19)],.008,"iron")


def secondary():
    coax_receiver(.123,.102,.328,"olive")
    sleeve(.219,.821,.034,"iron")
    sleeve(.328,.64,.051,"steel")
    clamp(.341,.068,.034,"iron")
    for side in [-1,1]:
        for t in [-1,1]:
            for k in range(5):
                box("bore",(side*.036,t*.036,-.398-.049*k),(.006,.023,.033),.002,roll=side*t*.785)
    for k in range(9):
        z=.601+k*.017
        sleeve(z,z+.009,.048-k*.0009,"iron")
    sleeve(.769,.84,.046,"iron")
    nose(.91,.054,.104,.019,"iron",22)
    for k in range(6):
        with assembly((0,0,0),roll=tau*k/6):
            box("bore",(.05,0,-.851),(.006,.019,.045),.003)
    finish("m77")

    coax_receiver(.146,.156,.394,"paint")
    for s in (-1,1):
        with assembly((s*.073,0,0)):
            sleeve(.314,1.154,.043,"steel")
            sleeve(.384,.448,.071,"iron")
            nuts(.451,.056,.008,8)
            for k in range(10):
                sleeve(.468+k*.026,.48+k*.026,.06,"iron")
            sleeve(.741,.942,.054,"oxide")
            clamp(.74,.064,.027,"iron")
            sleeve(.914,.966,.063,"steel")
            sleeve(.966,1.149,.041,"bore")
            for j in range(3):
                z=.951+j*.061
                sleeve(z,z+.019,.067,"iron")
            for d in [-1,1]:
                box("steel",(0,.056*d,-1.052),(.068,.023,.227),.008)
                tube("steel",(.052*s,.019*d,-.442),(.04*s,.019*d,-.786),.009,n=10)
            nose(1.219,.068,.089,.032,"iron",26)
    for z in [-.81,-.463]:
        box("iron",(0,-.052,z),(.232,.038,.027),.006)
        box("steel",(0,-.022,z),(.032,.082,.033),.009)
    finish("twin")

    # Entire drum turns. No off-axis receiver details can swing into the mantlet.
    sleeve(.0,.461,.136,"iron")
    sleeve(.052,.189,.141,"oxide")
    sleeve(.182,.202,.145,"trim")
    for j in range(10):
        z=.243+.018*j
        sleeve(z,z+.01,.148,"steel" if j in [1,8] else "iron")
    sleeve(.415,.476,.15,"iron")
    nuts(.476,.128,.009,18)
    for k in range(6):
        with assembly((0,0,0),roll=k*tau/6):
            box("iron",(0,.14,-.133),(.039,.021,.124),.006)
            with assembly((0,.082,0)):
                sleeve(.41,1.344,.027,"steel")
                sleeve(.443,.629,.034,"iron")
                sleeve(.607,.637,.036,"steel")
                for j in range(6):
                    z=.648+j*.039
                    sleeve(z,z+.017,.033,"iron")
                nose(1.389,.038,.09,.017,"iron",18)
            tube("iron",(.049,.082,-.538),(.049,.082,-1.265),.0078,n=9)
    for z in [.539,.883,1.232]:
        sleeve(z,z+.063,.126,"iron")
        sleeve(z+.031,z+.044,.127,"oxide")
        nuts(z+.063,.095,.009,6,pi/3)
    finish("vulcan")
    for name in ["rocket","swarm","nuke"]:
        count={"rocket":3,"swarm":5,"nuke":1}[name]
        if count==1:canister()
        else:rack(count)
        finish(name)


def canister():
    # Salvaged heavy canister with a bolted end dome, analogue inspection
    # port and chipped olive shell. The latches follow the cylindrical wall.
    sleeve(-.307,.829,.265,"olive")
    sleeve(-.314,-.27,.249,"iron",.279)
    sleeve(-.363,-.31,.197,"steel",.241)
    sleeve(-.387,-.362,.143,"iron",.197)
    for z in [-.253,.377,.629,.873]:
        clamp(z,.283,.076,"iron",z in [-.253,.629])
    sleeve(.512,.569,.267,"trim")
    sleeve(.711,.762,.271,"trim")
    sleeve(.713,.728,.273,"oxide")
    sleeve(.773,.931,.264,"paint")
    nuts(-.32,.224,.018,16)
    nose(1.076,.279,.221,.231,"oxide",48)
    sleeve(.983,1.049,.171,"bore")
    sleeve(1.032,1.112,.168,"iron",.129)
    sleeve(1.101,1.159,.131,"steel",.064)
    sleeve(1.142,1.18,.07,"bore",.026)
    for k in range(8):
        with assembly((0,0,0),roll=k*tau/8):
            box("iron",(0,.264,-.114),(.047,.021,.542),.007)
            for z in [-.144,-.022,.244,.353]:
                tube("steel",(0,.267,-z),(0,.286,-z),.014,n=6)
            tube("iron",(0,.255,-.976),(0,.272,-.865),.017,n=9)
    for s in (-1,1):
        box("steel",(s*.272,-.078,-.371),(.043,.055,1.301),.009)
        with assembly((s*.267,.033,-.137),yaw=s*pi*.5):
            tube("iron",(0,0,-.03),(0,0,.015),.122,n=36,bevel=.01)
            tube("sand",(0,0,.015),(0,0,.022),.099,n=32)
            for i in range(3):
                a=2*pi*i/3
                panel("bore",[(.026*cos(a),.026*sin(a)),(.026*cos(a+.938),.026*sin(a+.938)),
                         (.081*cos(a+.938),.081*sin(a+.938)),(.086*cos(a+.469),.086*sin(a+.469)),
                         (.081*cos(a),.081*sin(a))],.024,.005)
            tube("bore",(0,0,.018),(0,0,.026),.017,n=20)
        pipe([(s*.175,.133,.332),(s*.242,.161,.221),(s*.237,.154,-.048),
              (s*.202,.221,-.267),(s*.159,.217,-.354)],.015,"rubber")
        for z in [.092,-.315]:
            with assembly((s*.184,.196,z),roll=-s*.786):
                box("oxide",(0,.013,0),(.087,.048,.104),.008)
                box("steel",(0,.041,0),(.037,.024,.072),.005)
    box("iron",(0,.267,-.201),(.134,.047,.783),.012)
    box("olive",(0,.296,-.209),(.123,.023,.49),.011)
    for k in range(5):box("bore",(0,.31,-.101-.047*k),(.077,.012,.023),.005)


def rack(count):
    for i in range(count):
        a=i*tau/count
        x,y=(.179*sin(a),.179*cos(a)) if count==5 else (0,(i-1)*.222)
        with assembly((x,y,0)):
            sleeve(-.294,.687,.096,"oxide" if count==3 else "olive")
            for z in [-.306,-.127,.407,.617]:
                sleeve(z,z+.052,.104,"iron")
                sleeve(z+.034,z+.043,.107,"steel")
            sleeve(.317,.337,.099,"trim")
            sleeve(.268,.282,.099,"trim")
            sleeve(-.339,-.289,.076,"iron",.091)
            nose(.778,.104,.142,.081,"iron",24)
            sleeve(.712,.789,.063,"bore")
            sleeve(.775,.854,.06,"steel",.045)
            sleeve(.853,.891,.045,"oxide",.021)
            sleeve(.884,.899,.028,"trim",.013)
            for d in [-1,1]:
                box("steel",(d*.096,0,-.164),(.014,.031,.478),.004)
                for z in [-.039,.364]:
                    tube("iron",(d*.093,0,-z),(d*.113,0,-z),.013,n=6)
    if count==5:
        sleeve(-.225,.56,.071,"iron")
        sleeve(.557,.648,.066,"lens")
    # Angled cheek plates around the nest, latch pins and exposed loom.
    hx=.293 if count==5 else .124
    hy=.337 if count==3 else .311
    for z in [-.457,.174]:
        for s in [-1,1]:
            box("iron",(s*(hx-.008),0,z),(.035,hy*1.712,.089),.008)
            box("steel",(0,s*hy,z),(1.56*hx,.026,.076),.008)
            for t in [-1,1]:
                box("iron",(s*(hx-.029),t*(hy-.031),z),(.026,.097,.079),.007,roll=-s*t*.688)
                tube("steel",(s*(hx-.007),t*(hy-.09),z),(s*(hx+.023),t*(hy-.09),z),.023,n=6)
            box("oxide",(s*hx,0,z),(.042,.116,.117),.014)
            tube("iron",(s*hx,0,z),(s*(hx+.036),0,z),.036,n=16)
    for s in [-1,1]:
        pipe([(s*(hx-.068),.139,.307),(s*(hx+.018),.121,.216),
              (s*(hx+.026),.103,-.037),(s*(hx+.019),.116,-.414),
              (s*(hx-.072),.116,-.536)],.019,"rubber",12)
        box("iron",(s*hx,-.119,-.146),(.041,.101,.573),.009)
        for j in range(4):
            box("steel",(s*(hx+.018),-.12,.069-.132*j),(.026,.073,.085),.008)
            tube("iron",(s*(hx+.027),-.12,.069-.132*j),
                        (s*(hx+.041),-.12,.069-.132*j),.017,n=6)
        for z in [.131,-.392]:
            box("steel",(s*hx,.114,z),(.072,.093,.034),.007)


def crew_steps():
    # Serrated steps bolt to the skirts. A second handhold sits above the
    # fender so that a short crew member can climb without stepping on a belt.
    for side in [-1,1]:
        with assembly((1.74*side,0,-.146),yaw=side*pi*.5):
            for height in [.449,1.036]:
                for d in [-1,1]:
                    x=d*.464
                    box("iron",(x,.948,.009),(.136,.319,.087))
                    tube("steel",(x,1.022,.039),(x,1.022,.093),.034,n=6)
                    pipe([(x,.903,.028),(x,height+.086,.167),(x,height,.161),(x*.841,height,.177)],.036)
                    tube("iron",(x,1.04,.039),(x,1.04,.144),.073,n=10)
                box("oxide",(0,height,.143),(.921,.056,.193))
                for i in range(15):
                    box("steel",((i-7)*.058,height+.033,.146),(.026,.027,.174),.003)
            for d in [-1,1]:
                x=.42*d
                pipe([(x,1.229,-.209),(x,1.47,-.106),(x,1.594,-.072),
                      (x*.85,1.661,-.041),(x*.31,1.661,-.041),(x*.18,1.522,-.063)],.025,"iron")
                tube("rubber",(x*.842,1.661,-.041),(x*.34,1.661,-.041),.033,n=12)


def turret_steps():
    # The loader climbs the diagonal cheek ahead of the launcher. The other
    # boarding iron sits behind the smoke tubes, clear of the coaxial gun.
    for x,z,a in [(1.079,-1.197,.75*pi),(-1.242,.214,-.5*pi)]:
        with assembly((x,.398,z),yaw=a):
            for side in [-1.,1.]:
                u=side*.216
                tube("steel",(u,-.066,-.257),(u,.0,.106),.036,n=8)
                tube("iron",(u,.0,-.154),(u,.294,-.297),.033,n=9)
                tube("iron",(u,-.005,.035),(u,.077,-.138),.023,n=8)
                tube("oxide",(u,-.069,-.176),(u,-.069,-.094),.057,n=6)
            box("iron",(0,.025,.02),(.543,.042,.216))
            for j in range(12):
                box("steel",((j-5.5)*.041,.054,.018),(.018,.024,.193),.005)
            pipe([(-.236,.23,-.289),(-.236,.361,-.192),(.236,.361,-.192),(.236,.23,-.289)],.024,"steel")
    for z in [.507,.879]:
        tube("iron",(.924,.359,z),(1.431,.554,z),.086,n=8)
        box("iron",(1.314,.637,z),(.207,.212,.129))
        tube("steel",(1.071,.411,z),(1.107,.411,z),.124,n=12)


def cut_roof():
    # Bore through the sloped roof plate, leaving an unbroken bevel round
    # the outer cheek. Work on the empty turret before any fittings are added.
    import mesh_parts as parts
    from mesh_parts import bpy
    mesh=bpy.data.meshes.new("Roof")
    for mat in parts.mats.values():mesh.materials.append(mat)
    parts.mesh.to_mesh(mesh)
    roof=bpy.data.objects.new("Casting",mesh)
    bpy.context.collection.objects.link(roof)
    for side in [-1,1]:
        bpy.ops.mesh.primitive_cylinder_add(vertices=48,radius=.348,depth=.813,location=(side*.529,-.136,.856))
        cut=bpy.context.object
        mod=roof.modifiers.new("Opening","BOOLEAN")
        mod.operation="DIFFERENCE"
        mod.solver="EXACT"
        mod.object=cut
        bpy.context.view_layer.objects.active=roof
        bpy.ops.object.modifier_apply(modifier=mod.name)
        bpy.data.objects.remove(cut,do_unlink=True)
    parts.mesh.clear()
    parts.mesh.from_mesh(roof.data)
    bpy.data.objects.remove(roof,do_unlink=True)


def cupola(side):
    x=side*.529
    top=1.102 if side<0 else .965
    with assembly((x,.0,.136)):
        for j in range(48):
            a=tau*j/48
            with assembly((0,0,0),yaw=a):
                box("bore",(0,.686,.346),(.048,2*(top-.686),.014),.0)
                box("iron",(0,.877,.381),(.053,.114,.077),.0)
                box("oxide",(0,.471+top*.5,.373),(.052,top-.912,.062),.0)
                box("steel",(0,top,.369),(.051,.029,.057),0)
                if j%4==0:
                    tube("steel",(0,.903,.408),(0,.952,.408),.019,n=6)
                    if side<0:
                        box("iron",(0,1.013,.409),(.169,.106,.039),.01)
                        box("bore",(0,1.013,.428),(.145,.081,.009),.002)
                        box("lens",(0,1.013,.434),(.129,.069,.009),.002,tilt=.057)
                        box("oxide",(0,1.069,.439),(.175,.014,.071),.004,tilt=.116)
                        for k in (-1,1):
                            tube("steel",(.078*k,1.013,.426),(.078*k,1.013,.437),.0052,n=8)
        tube("bore",(0,.43,0),(0,.48,0),.353,n=32)
        for d in [-1,1]:
            box("iron",(d*.184,top,.362),(.127,.136,.191),.013)
            tube("steel",(d*.124,top+.031,.406),(d*.263,top+.031,.406),.063,n=14)
            pipe([(d*.374,.828,.198),(d*.416,.954,.114),(d*.425,.987,-.137),(d*.371,.834,-.187)],.018,"iron")
            for j in range(3):
                box("steel",(d*.261,top-.167-j*.149,.0),(.039,.021,.253),.003)


def hatch(side):
    x=side*.529
    y=1.102 if side<0 else .965
    with assembly((x,y,.136)):
        tube("paint",(0,.011,0),(0,.089,0),.411,n=40,bevel=.012)
        tube("iron",(0,-.013,0),(0,.018,0),.337,n=33,bevel=.007)
        tube("oxide",(0,.078,0),(0,.103,0),.309,n=32,bevel=.01)
        tube("iron",(-.129,.031,.406),(.129,.031,.406),.064,n=16)
        box("paint",(0,.054,.348),(.19,.088,.219))
        for d in [-1,1]:
            tube("steel",(d*.124,.097,-.089),(d*.124,.169,-.089),.019,n=10)
            box("steel",(d*.245,-.025,0),(.158,.039,.077))
        tube("iron",(-.124,.169,-.089),(.124,.169,-.089),.022,n=14)
        for i in range(12):
            a=tau*i/12
            if i!=0:
                tube("steel",(.357*sin(a),.079,.357*cos(a)),(.357*sin(a),.103,.357*cos(a)),.017,n=6)
        for k in range(22):
            def handle(a):
                return (.137*sin(a*tau/22),-.084,.137*cos(a*tau/22))
            tube("paint",handle(k),handle(k+1),.015,n=9)
        tube("iron",(0,.02,0),(0,-.1,0),.046,n=9)
        for j in range(4):
            with assembly((0,0,0),yaw=pi*.5*j):
                box("steel",(0,-.083,.073),(.021,.031,.147))
    finish("Commander" if side<0 else "Loader",(x,y+.031,.542))
