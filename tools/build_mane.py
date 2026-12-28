"""Black Mane. A converted quarry tractor with a salvage yard's worth of armour.

Negative Z is the nose. The trunnions, autocannon sleeves and recoil slide are
modelled about their own axes. One wheel and a shoe supply the two running belts.
"""

from math import atan, cos, pi, sin, tau
from pathlib import Path

from mesh_parts import (
    assembly, bake_rubbing, beam, box, bpy, finish, loft, palette, panel,
    plate, tube, turned,
)
from tank_equipment import brake, clamp, nose, nuts, pipe, sleeve

palette(
    paint="252c33", oxide="762c29", iron="292829", steel="74787a", bore="110f0d",
    trim="d6c6a2", signal="ec3222", copper="af6832", olive="585640", lamp="ffd386",
    rubber="19191b", lens="58787c", tail="ff3611", canvas="7d6951", wire="707574",
    hazard="e5a435", soot="383635", stripes="b63128", markings="ad5541",
)


def rolling_gear():
    for x,d,r,mat in [
        (0,.452,.442,"iron"),(.148,.133,.455,"rubber"),(-.154,.131,.455,"rubber"),
        (.224,.055,.41,"steel"),(.251,.039,.358,"bore"),(.266,.044,.31,"paint"),
        (.293,.083,.18,"oxide"),(.351,.041,.113,"steel"),
    ]:
        tube(mat,(x-d*.5,0,0),(x+d*.5,0,0),r,n=32,bevel=.006)
    with assembly((.308,0,0),yaw=-pi/2):
        nuts(.041,.138,.023,8)
        nuts(.066,.067,.015,5)
        for i in range(12):
            a=i*tau/12
            tube("iron",(.245*cos(a),.245*sin(a),.038),(.245*cos(a),.245*sin(a),.009),.045,n=10)
            box("steel",(.333*cos(a+.174),.333*sin(a+.174),.041),(.123,.042,.046),.006,roll=a+.174)
    finish("Wheel")
    box("iron",(0,0,0),(.726,.101,.169),.011)
    for s in (-1,1):
        box("steel",(s*.183,-.061,0),(.353,.052,.059),.006,yaw=-s*.193)
        box("rubber",(s*.217,-.047,-.037),(.171,.038,.069),.004)
        tube("iron",(s*.317,.002,-.083),(s*.406,.002,-.083),.047,n=10)
        tube("steel",(s*.405,.002,-.083),(s*.416,.002,-.083),.031,n=7)
    finish("Shoe")


def tow_chain(span, sag, count):
    """Each second link threads through its neighbour on the return plane."""
    for s in (-1,1):
        x=s*span*.5
        box("iron",(x,0,.064),(.217,.249,.104),.021)
        for dx in (-.067,.067):
            box("steel",(x+dx,0,.156),(.041,.149,.164),.018)
        tube("iron",(x-.121,.007,.189),(x+.121,.007,.189),.035,n=10)
        for dx in (-.112,.112):
            tube("steel",(x+dx,0,.189),(x+dx*1.119,0,.189),.045,n=6)
    # Sample at equal arc length so the ends do not separate on steep runs.
    def y(u):
        return sag*(4*u*u-1)
    length=0
    samples=[(0,-.5)]
    for i in range(1,161):
        u=i/160-.5
        length+=((span/160)**2+(y(u)-y(u-1/160))**2)**.5
        samples.append((length,u))
    pitch=length/(count-1)
    r=pitch*.695
    wire=r*.212
    for j in range(count):
        t=j*pitch
        u=next(u for d,u in samples if d+1e-6>=t)
        with assembly((span*u,y(u),.214),roll=atan(8*sag*u/span)):
            with assembly((0,0,0),tilt=(pi/2 if j%2==0 else 0)+.19*sin(4.32*j)):
                turned("steel" if j%4 else "iron",
                    [(wire*sin(a*tau/6),r+wire*cos(a*tau/6)) for a in range(6)],12)


def apron():
    # A field-repaired plough. Pivot pins, replaceable cutting edges,
    # and a central break give the vehicle its blunt triangular prow.
    for s in (-1,1):
        with assembly((.969*s,.0,-3.521),yaw=-s*.182):
            for x in (-.453,.452):
                tube("iron",(x,.819,.927),(x,.892,.051),.113,n=14)
                tube("steel",(x,.876,.414),(x,.901,.093),.082,n=14)
                tube("iron",(x-.218,.911,.114),(x+.218,.911,.114),.127,n=16)
            panel("paint",[(-.977,.252),(.982,.252),(1.013,1.187),
                (.749,1.359),(-.759,1.359),(-1.01,1.218)],0,.207)
            box("steel",(0,.299,-.109),(1.967,.216,.173),.021,tilt=-.144)
            box("oxide",(0,.679,-.119),(1.958,.394,.108),.019)
            for i in range(5):
                x=(i-2)*.379
                tip=.188+sin(i+1.172*s)*.044
                panel("iron",[(x-.193,.457),(x+.191,.457),(x+.152,tip),(x-.123,tip)],-.212,.163)
                tube("steel",(x,.324,-.202),(x,.324,-.309),.057,n=6)
                box("paint",(x,.982,-.116),(.129,.741,.119),.017)
                for y in (.744,1.231):
                    tube("steel",(x,y,-.159),(x,y,-.202),.044,n=6)
            # The old diagonal marks survive only along unpatched sections.
            for j in (-1,0,1):
                x=j*.397-.133
                panel("markings",[(x-.087,.875),(x+.076,.875),(x+.221,.483),
                    (x+.174,.511),(x+.179,.585),(x+.114,.487),(x+.077,.487)],-.176,.006)
            for j in range(4):
                x=(j-1.5)*.379
                box("iron",(x,1.249,-.141),(.224,.047,.123),.009)
            with assembly((0,1.163,-.166),yaw=pi):
                tow_chain(1.517,.373 if s==1 else .286,17)
    tube("iron",(0,.181,-3.712),(0,1.249,-3.712),.127,.102,n=18)
    for i in range(5):
        tube("steel",(0,.29+i*.196,-3.712),(0,.383+i*.196,-3.712),.141,n=20)


def side_skirt(s):
    x=s*1.781
    box("iron",(x,1.302,.056),(.781,.162,6.613),.034)
    for i in range(8):
        z=(i-3.5)*.807
        with assembly((2.063*s,1.131,z),yaw=s*pi/2,tilt=-.146):
            bottom=-.712+.187*sin(i*1.515+s)
            if s==1 and i==5:
                bottom=-.186
            corners=[(-.385,bottom+.031),(-.287,bottom-.062),(.331,bottom-.011),
                (.389,bottom+.224),(.384,.251),(.349,.367),(-.282,.366),(-.396,.236)]
            panel("paint",corners,.021,.136)
            box("soot",(0,.229,.103),(.433,.267,.057),.032)
            tube("iron",(-.319,.298,.142),(.319,.298,.142),.053,n=12)
            for j in (-1,1):
                box("steel",(j*.179,.286,.146),(.092,.188,.079),.014)
                for y in (bottom+.135,.079):
                    tube("steel",(j*.244,y,.064),(j*.244,y,.124),.037,n=6)
            if i<7:
                # Worn waterline stripe over the plates, interrupted at welds.
                panel("stripes",[(-.383,-.071),(-.283,-.062),(-.201,-.071),(.371,-.067),
                    (.368,-.01),(.214,-.013),(.133,-.031),(.116,-.011),(-.361,.003)],.096,.006)
            if bottom<-.36:
                box("iron",(0,bottom+.077,.106),(.581,.068,.063),.009)
                for j in (-1,1):
                    box("soot",(.309*j,(bottom+.146)*.5,.099),(.042,.112-bottom,.046),.006)
                if i in (1,2,6):
                    # A spare section of the running belt, held on with two pins.
                    for j in (-1,0,1):
                        with assembly((j*.185,bottom*.5,.144),roll=.076):
                            h=-min(-.346,bottom+.271)
                            box("iron",(0,0,0),(.167,h,.109),.022)
                            for k in (-1,1):
                                box("steel",(0,k*h*.287,.067),(.046,.378*h,.051),.009,roll=-.233*k)
                                tube("iron",(-.104,k*h*.449,.023),(.104,k*h*.449,.023),.033,n=8)
                            tube("steel",(0,0,.046),(0,0,.084),.038,n=6)
                elif i==4:
                    panel("oxide",[(-.347,-.152),(-.201,-.112),(.329,-.313),(.336,-.371),(.231,-.398)],.139,.031)
                    for dx,dy in [(-.225,-.159),(.229,-.334)]:
                        tube("steel",(dx,dy,.151),(dx,dy,.169),.026,n=6)
        for j in (-1,1):
            box("steel",(x+.362*s,1.383,z+.214*j),(.301,.098,.114),.018)
    for z in (-2.024,-.848,.354):
        box("paint",(s*1.618,1.583,z),(.758,.419,1.106),.023)
        box("iron",(s*1.618,1.812,z),(.791,.077,1.132),.021)
        for dz in (-.296,.296):
            box("steel",(s*1.621,1.661,z+dz),(.79,.382,.06),.006)
            tube("iron",(s*1.993,1.633,z+dz),(s*2.062,1.633,z+dz),.04,n=6)
        for j in range(5):
            box("iron",(s*1.621,1.853,z+(j-2)*.191),(.669,.045,.081),.005)


def diesel(s):
    # Dissimilar strapping on the two cylindrical rear tanks. The amber seam
    # is exposed between armour plates, directly over the final-drive housing.
    x=s*.936
    with assembly((x,1.413,3.432),yaw=pi*.5):
        turned("oxide",[(-.857,.234),(-.789,.421),(-.671,.449),(.672,.449),(.78,.428),(.851,.302)],32)
        for j in (-1,1):
            z=.446*j
            tube("iron",(0,0,z-.078),(0,0,z+.059),.482,n=27)
            box("steel",(.41,-.138,z),(.374,.147,.177),.011)
            box("iron",(.418,.147,z),(.493,.091,.173),.011)
        tube("hazard",(0,0,-.102),(0,0,.107),.457,n=32)
        tube("iron",(0,0,-.832),(0,0,.833),.373,n=32)
        for j in (-1,1):
            tube("steel",(0,0,.832*j),(0,0,.87*j),.133,n=12)
            tube("iron",(0,0,.876*j),(0,0,.899*j),.081,n=6)
    pipe([(x,.931,3.41),(x*.791,.794,3.182),(x*.473,.726,3.066)],.046,"rubber")
    for k in range(2):
        z=1.829+k*.693
        p=1.724*s
        h=2.516+k*.49
        tube("iron",(p,1.116,z),(p,h,z),.264,n=22)
        tube("steel",(p,1.602,z),(p,2.208,z),.298,n=19)
        for j in range(8):
            tube("iron",(p,1.627+.071*j,z),(p,1.669+.071*j,z),.308,n=20)
        for y in (1.613,2.019):
            box("steel",(p*.856,y,z),(.529,.064,.104))
        pipe([(p,1.521,z),(1.302*s,1.726,z),(1.218*s,1.918,z)],.121,"iron",12)
        with assembly((p,h-.033,z),tilt=-pi/2+.373):
            turned("steel",[(-.07,.227),(.029,.261),(.288,.254),(.288,.196),(-.069,.168)],28)
            tube("bore",(0,0,.115),(0,0,.212),.213,n=21)
    box("tail",(s*1.724,1.364,3.141),(.328,.111,.136),.027)


def hull():
    plate("iron",[(.293,1.276,-2.827,2.842,.271),(.973,1.392,-3.431,3.272,.18),
         (1.263,1.431,-3.24,3.28,.176)],.043)
    plate("paint",[(1.226,1.932,-3.377,3.158,.376),(1.407,1.975,-3.334,3.093,.301),
                   (1.882,1.454,-1.978,2.984,.377)],.042)
    plate("iron",[(1.857,1.36,-1.917,2.812,.247),(1.97,1.343,-1.743,2.818,.329)],.016)
    tube("steel",(0,1.882,-.27),(0,2.132,-.27),1.336,n=48,bevel=.018)
    for j in range(36):
        a=tau*j/36
        x,z=1.284*sin(a),-.27+1.284*cos(a)
        tube("iron",(x,2.113,z),(x,2.166,z),.034,n=6)
    for s in (-1,1):
        side_skirt(s)
        diesel(s)
        with assembly((s*1.564,1.636,-2.891),yaw=-s*.042):
            box("iron",(0,0,0),(.743,.386,.313),.037)
            for t in (-1,1):
                tube("steel",(t*.165,0,.066),(t*.165,0,-.173),.153,n=22)
                tube("lamp",(t*.165,0,-.171),(t*.165,0,-.191),.117,n=24)
                for k in range(3):
                    box("iron",(t*.165,(k-1)*.076,-.206),(.287,.018,.026),.003)
            for t in (-1,1):
                pipe([(t*.338,-.195,-.074),(t*.338,-.17,-.237),
                      (t*.338,.171,-.226),(t*.338,.231,.22)],.025)
        with assembly((s*.553,1.671,-2.686),tilt=-.341):
            for i in range(4):
                for j in range(2):
                    x=(i-1.5)*.261
                    z=(j-.5)*.493
                    box("paint",(x,.0,z),(.246,.179,.482),.023)
                    box("soot",(x,.096,z),(.219,.054,.431),.008)
                    box("stripes",(x,.127,z),(.211,.027,.091),.004)
                    for dz in (-.161,.168):
                        tube("steel",(x,.119,z+dz),(x,.149,z+dz),.026,n=6)
        box("iron",(s*.573,2.014,2.135),(1.119,.172,1.491))
        for i in range(13):
            box("steel",(s*.572,2.128,1.429+i*.118),(1.003,.071,.068),.004,tilt=.174)
        tube("iron",(s*.586,2.082,2.266),(s*.586,2.182,2.266),.435,n=28)
        for i in range(13):
            a=tau*i/13
            box("steel",(s*.586+.252*cos(a),2.201,2.266+.252*sin(a)),(.327,.036,.096),.004,yaw=-a+.33)
        x=.586*s
        tube("iron",(x,2.194,2.266),(x,2.225,2.266),.107,n=18)
        for i in range(3):
            box("iron",(x+.19*(i-1),2.252,2.266),(.023,.031,.849))
    for i in range(3):
        box("steel",(0,.519+i*.139,3.217),(2.878,.051,.164))
    apron()
    finish("Chassis")


def gang_badge():
    # Punched, riveted scrap in the shape of the insignia from the old sprite.
    panel("markings",[(-.186,.053),(-.166,.119),(-.133,.158),(-.092,.182),
          (-.048,.19),(-.029,.147),(-.032,.195),(.037,.198),(.113,.172),
          (.159,.127),(.182,.064),(.166,-.012),(.142,-.036),(.159,-.059),
          (.119,-.09),(.089,-.078),(.087,-.122),(.069,-.187),(.043,-.191),
          (.047,-.142),(.031,-.179),(.018,-.182),(.012,-.141),(.008,-.191),
          (-.012,-.196),(-.019,-.135),(-.026,-.182),(-.068,-.177),
          (-.089,-.085),(-.126,-.096),(-.164,-.072),(-.149,-.036)],0,.012)
    for s in (-1,1):
        panel("bore",[(s*x,y) for x,y in [(.029,.017),(.121,.067),(.133,.051),
            (.124,-.012),(.102,-.028),(.051,-.023),(.031,-.012)]],.008,.008)
        panel("bore",[(s*.004,-.039),(s*.033,-.091),(s*.003,-.088)],.008,.009)
        tube("iron",(s*.119,.117,0),(s*.119,.117,.014),.012,n=8)
        box("oxide",(s*.274,.01,.0),(.021,.364,.015),.003,roll=-.294*s)


def optics():
    with assembly((.523,1.157,.416)):
        tube("iron",(0,-.114,0),(0,.132,0),.583,n=32)
        tube("paint",(0,.102,0),(0,.273,0),.507,n=33)
        tube("steel",(0,.251,0),(0,.287,0),.488,n=32)
        tube("oxide",(0,.286,0),(0,.392,0),.459,n=32,bevel=.014)
        for j in range(11):
            a=tau*j/11
            with assembly((.517*sin(a),.161,.517*cos(a)),yaw=a):
                box("paint",(0,0,0),(.196,.159,.137))
                box("lens",(0,.004,.077),(.141,.067,.023))
                box("steel",(0,.078,.091),(.217,.029,.137))
        pipe([(-.121,.381,.018),(-.121,.493,.018),(.147,.493,.018),(.147,.381,.018)],.029)
        box("iron",(0,.332,.451),(.507,.154,.132),.018)
        for dx in (-.14,.14):
            box("steel",(dx,.394,.492),(.139,.112,.104),.019)
    with assembly((-.632,1.264,-.147)):
        box("paint",(0,0,0),(.748,.472,.891),.033)
        box("iron",(0,.133,-.244),(.667,.292,.522),.024,tilt=.217)
        tube("steel",(0,-.02,-.426),(0,-.02,-.586),.213,n=20)
        tube("bore",(0,-.02,-.571),(0,-.02,-.639),.188,n=24)
        tube("signal",(0,-.02,-.625),(0,-.02,-.644),.146,n=26)
        for k in range(5):
            box("soot",(0,(k-2)*.061-.017,-.657),(.31,.019,.024),.002)
        for j in (-1,1):
            box("steel",(.366*j,.093,-.361),(.087,.241,.752),.012,tilt=-.076)
        box("oxide",(0,.286,-.378),(.886,.081,.842),.015,tilt=.166)
    for s in (-1,1):
        x=.961*s
        h=3.132 if s==1 else 2.016
        tube("iron",(x,.982,1.128),(x,1.571,1.128),.074,n=12)
        for i in range(6):
            tube("steel",(x,1.318+.04*i,1.128),(x,1.344+.04*i,1.128),.087,n=14)
        tube("wire",(x,1.551,1.128),(x*1.286,h,1.427),.019,.011,n=8)
        tube("tail",(x*1.285,h-.033,1.426),(x*1.289,h+.058,1.426),.025,n=8)


def bustle():
    for s in (-1,1):
        with assembly((s*.776,.493,1.616)):
            box("iron",(0,0,0),(1.37,.793,.729),.061)
            box("oxide",(0,.344,0),(1.397,.169,.76),.039)
            for j in range(7):
                x=(j-3)*.174
                box("steel",(x,-.034,.387),(.091,.601,.058),.014)
            for x in (-.43,.43):
                box("paint",(x,0,.419),(.178,.756,.183),.014)
                box("copper",(x,.23,.523),(.137,.213,.072),.009)
            box("stripes",(0,-.031,.431),(1.324,.141,.054))
            with assembly((0,.424,-.043)):
                for j in (-1,1):
                    box("olive",(j*.299,.162,0),(.581,.32,.581),.079)
                    box("canvas",(j*.299,.309,0),(.582,.104,.581),.039)
                    for dx in (-.198,.198):
                        box("iron",(j*.299+dx,.172,0),(.049,.387,.599),.011)
        pipe([(s*.149,.088,1.967),(s*.149,1.381,1.967),(s*1.463,1.381,1.967),
              (s*1.478,1.382,1.174),(s*1.279,.994,.905)],.034)
        for j in range(3):
            y=.269+j*.379
            pipe([(s*.071,y,2.204),(s*1.551,y,2.204),(s*1.551,y,1.083)],.027,"iron")
        pipe([(s*1.552,.064,2.204),(s*1.552,1.094,2.204)],.027)
    tube("iron",(-1.551,.107,2.122),(1.551,.107,2.122),.041,n=9)


def turret():
    plate("iron",[(0,1.483,-1.749,1.427,.483),(.214,1.673,-1.901,1.519,.411)],.039)
    plate("paint",[(.144,1.648,-1.901,1.49,.402),(.347,1.749,-1.924,1.489,.467),
                   (1.043,1.367,-1.322,1.246,.321),(1.172,1.143,-1.156,1.103,.216)],.043)
    for s in (-1,1):
        for i in range(9):
            # A rack of irregular sacrificial plates along each cheek.
            z=-1.227+.296*i
            height=.692+.049*i+.078*cos(i*1.454)
            with assembly((s*1.647,.278,z),yaw=s*pi/2,tilt=-.292,roll=s*.324):
                box("paint" if i%3 else "iron",(0,height*.454,0),(.256,height,.229),.022)
                box("oxide",(0,height*.854,.051),(.256,.109,.178),.013)
                for y in (.037,.211):
                    tube("steel",(0,y,.103),(0,y,.171),.046,n=6)
                box("steel",(0,height*.95,0),(.234,.047,.231),.006)
        with assembly((s*1.796,.689,.351),yaw=s*pi/2,tilt=-.18):
            box("paint",(0,0,0),(.928,.623,.114),.029)
            with assembly((0,.021,.066)):
                gang_badge()
            for j in (-1,1):
                box("stripes",(.383*j,0,.067),(.076,.534,.032),.006)
                for t in (-1,1):
                    tube("steel",(.346*j,.238*t,.056),(.346*j,.238*t,.097),.023,n=6)
        with assembly((s*.753,.763,-1.648),tilt=-.522):
            for dx in (-.186,.186):
                for j in range(3):
                    box("steel",(dx,.23*j-.113,-.024),(.341,.204,.332),.015)
                    box("paint",(dx,.23*j-.113,-.177),(.296,.174,.106),.012)
                    box("stripes",(dx,.23*j-.113,-.243),(.282,.062,.021),.002)
        pipe([(s*1.36,.827,-1.147),(s*1.428,1.121,-1.314),
              (s*1.229,1.249,-.217),(s*1.122,1.04,.099)],.043)
        tube("iron",(s*.386,.577,-1.866),(s*.668,.577,-1.866),.341,n=20)
        tube("steel",(s*.642,.577,-1.866),(s*.742,.577,-1.866),.236,n=18)
        tube("paint",(s*.716,.577,-1.866),(s*.767,.577,-1.866),.156,n=12)
        for j in range(3):
            with assembly((1.383*s,.577,-1.359+.224*j),yaw=-.393*s,tilt=.398):
                tube("iron",(0,0,0),(.295*s,.364,-.331),.081,n=12)
                tube("steel",(.226*s,.282,-.263),(.314*s,.389,-.356),.102,n=12)
    optics()
    bustle()
    finish("Turret")


def cannon():
    # Bellows and recoil pistons surround an independently moving sleeve.
    for s in (-1,1):
        box("paint",(s*.376,.0,-.351),(.121,.528,1.01),.024)
        tube("iron",(s*.372,0,-.623),(s*.372,0,-1.293),.077,n=18)
        tube("steel",(s*.371,0,-.811),(s*.371,0,-1.491),.057,n=16)
    sleeve(-.244,.511,.438,"oxide",.326)
    for j in range(6):
        sleeve(.339+.085*j,.406+.085*j,.401-j*.021,"rubber")
    sleeve(.781,1.494,.271,"paint",.224)
    sleeve(1.468,2.948,.204,"steel",.159)
    sleeve(2.893,4.073,.157,"iron",.139)
    sleeve(1.72,2.246,.249,"paint")
    for z in (.891,1.436,1.804,2.197,2.68,3.722,3.812):
        clamp(z,.318 if z<1.45 else (.274 if z<2.28 else (.207 if z<3 else .173)),.099,
              "oxide" if z>2.648 else "iron",z in (1.436,2.197))
    for z in (3.152,3.257):
        sleeve(z,z+.061,.163,"trim")
    for s in (-1,1):
        pipe([(s*.324,0,-1.161),(s*.252,.242,-1.408),(s*.141,.215,-2.277),
              (s*.184,.089,-2.626)],.022,"iron")
    brake(3.937,.793,.263,4)
    finish("Main")
    # Both auxiliary guns share the same mesh, with one barrel per side.
    sleeve(-.384,.141,.186,"paint")
    sleeve(.108,1.475,.079,"steel",.064)
    for j in range(7):
        sleeve(.24+j*.109,.297+j*.109,.108,"iron")
    sleeve(1.394,1.651,.088,"oxide")
    nose(1.69,.102,.113,.036,"iron")
    finish("Auto")


rolling_gear()
hull()
turret()
cannon()
bake_rubbing(.372)
out=Path(__file__).resolve().parents[1]/"godot/assets/mane.glb"
bpy.ops.export_scene.gltf(
    filepath=str(out),export_format="GLB",export_animations=False,
    export_yup=True,export_vertex_color="ACTIVE",export_cameras=False,
)

