"""Three families lived above the camera shop, the barber and the oyster bar."""

from math import atan2, cos, pi, sin, tau
from random import Random
from architecture import (arch, cable, drain, facade, pipe, steps, shutter,
                         transom, veranda, aerial, air_conditioner)
from fittings import books, ring, anglepoise, bolts
from letterpress import frame, page, mat, notice, hanging, sheet
from mesh_parts import assembly, beam, box, fabric, loft, panel, plate, tube, turned
from residence import table, camp_bed, cast_iron_bath, trunk
from ruins import broken_floor, concrete, fall, pane

UP=4.232
NEXT=7.928


def leather_seat(x,y,z,w,d,h,color,turn=0.):
    with assembly((x,y,z),tilt=turn):
        end=min(.116,w*.165,d*.271)
        plate(color,[(-h*.5,w*.469,-d*.46,d*.46,end),(-h*.379,w*.491,-d*.484,d*.484,end),
                     (.0,w*.5,-d*.5,d*.5,end),(.377*h,w*.482,-d*.48,d*.48,end),
                     (.502*h,w*.416,-d*.418,d*.418,end*.937)],.006)


def hydraulic_chair(tint):
    tube("ink",(0,0,0),(0,.044,0),.369,.371,n=32,bevel=.013)
    tube("chalk",(0,.042,0),(0,.128,0),.374,.173,n=32,bevel=.022)
    tube("iron",(0,.103,0),(0,.442,0),.162,.146,n=24)
    tube("zinc",(0,.214,0),(0,.46,0),.101,n=20)
    tube("jade",(0,.178,0),(0,.207,0),.175,n=22)
    leather_seat(0,.519,.0,.642,.681,.173,tint)
    leather_seat(0,.854,.384,.654,.834,.179,tint,-1.786)
    leather_seat(0,1.297,.509,.393,.184,.15,tint,-1.817)
    for s in [-1,1]:
        tube("zinc",(s*.098,.86,.49),(s*.098,1.354,.593),.023)
        tube("brass",(s*.313,.564,.27),(s*.394,.564,.27),.09,n=20,bevel=.01)
        pipe([(s*.317,.473,.244),(s*.358,.753,.231),(s*.352,.735,-.189),
              (s*.315,.446,-.257),(s*.265,.263,-.428),(s*.265,.18,-.593)],.036,"zinc")
        leather_seat(s*.355,.797,-.017,.159,.499,.103,"quilt")
        tube("brass",(s*.164,.246,0),(s*.341,.227,.163),.031)
        tube("ink",(s*.322,.233,.161),(s*.322,.227,.279),.042)
    box("ink",(0,.189,-.578),(.56,.066,.223),.021,tilt=.243)
    for k in range(11):
        box("zinc",((k-5)*.047,.219,-.581),(.017,.013,.167),.002,tilt=.243)
    for k in range(4):
        for j in range(2):
            p=((k-1.5)*.139,.727+j*.239,.266+.055*j)
            tube("brass",p,(p[0],p[1],p[2]+.051),.014,n=10)


def pole():
    # Genuine helix around a glazed spindle. Even lying in the gutter, the
    # pole and its brackets identify the craft without a rooftop placard.
    for h in [0.,1.269]:
        tube("zinc",(0,h-.071,0),(0,h+.069,0),.206,n=26,bevel=.023)
        tube("brass",(0,h-.028,0),(0,h+.022,0),.215,n=26)
        tube("frame",(0,h,-.339),(0,h,-.117),.076)
        box("iron",(0,h,-.403),(.243,.236,.093))
    tube("milk",(0,.02,0),(0,1.236,0),.179,n=36)
    for j,color in enumerate(["stripe","blue"]):
        def spiral(u,v):
            phi=u*tau*2.163+j*pi
            return (.181*sin(phi),.059+1.034*u+.124*v,.181*cos(phi))
        fabric(color,66,1,spiral,.004)
    tube("chalk",(0,1.298,0),(0,1.481,0),.181,.104,n=32,bevel=.014)
    tube("ink",(0,1.468,0),(0,1.589,0),.104,.021,n=20)


def basin():
    # Enamel wash bowl with the neck rest cut lower on the near rim.
    profile=[(.071,.021),(.274,.116),(.321,.229),(.317,.253),(.281,.251),(.241,.143),(.108,.068),(.048,.065)]
    for j in range(30):
        rings=[]
        for k in [j,j+1]:
            a=k*tau/30
            rings.append([(r*cos(a),h*(1.-.474*max(sin(a),0.)**21),.725*r*sin(a)) for r,h in profile])
        loft("milk",rings)
    tube("iron",(0,.043,0),(0,.069,0),.059,n=15)
    pipe([(0,0,-.299),(0,.417,-.299),(0,.463,-.259),(0,.461,-.113),(0,.392,-.111)],.021,"zinc")
    for d in [-1,1]:
        tube("zinc",(.128*d,0,-.265),(.128*d,.141,-.265),.039,n=12)
        tube("stripe" if d==1 else "blue",(.128*d,.131,-.265),(.128*d,.153,-.265),.031,n=11)


def barber():
    rng=Random(3047)
    box("mosaic",(-.942,-.069,-.614),(8.587,.382,14.812))
    # Sliding centre door and a folding timber display.
    with assembly((-.947,0,6.728)):
        facade(8.54,4.181,"teal",[(-2.634,2.422,.587,3.529),(.329,2.051,.0,3.529),(2.735,2.144,.587,3.529)],.219)
        with assembly((-2.634,2.059,-.056)):pane(rng,2.422,2.942,"timber",.981)
        transom(2.735,2.059,-.071,2.144,2.942,3,"timber","pane")
        transom(.329,3.06,-.036,2.051,.938,4,"timber","pane")
        for i in range(3):
            box("timber",(-2.667,1.132+i*.634,.112),(2.842,.182,.083),roll=.231-.257*i)
        for d in [-1,1]:
            box("timber",(d*3.982,2.034,.086),(.211,4.162,.367))
        with assembly((1.823,2.193,.433)):pole()
        with assembly((-1.871,1.974,.426),tilt=-1.339,roll=.127):
            tube("rust",(0,0,0),(0,.451,0),.079,n=12)
            tube("teal",(0,.417,0),(0,.508,0),.237,.134,n=20)
    # The mirror silver itself is a camera-clipped surface in the game.
    box("chalk",(-.954,2.109,-2.382),(8.259,4.24,.343))
    box("timber",(-.524,2.021,-2.178),(5.786,2.281,.114))
    for d in [-1,1]:
        box("brass",(-.524,2.021+d*.976,-2.092),(5.609,.056,.097))
        box("brass",(-.524+d*2.746,2.021,-2.092),(.066,2.043,.097))
        box("ink",(-.524+d*2.889,2.087,-2.067),(.195,2.101,.143))
        for j in range(5):
            p=(-.524+d*2.889,1.374+j*.352,-1.972)
            tube("brass",(p[0],p[1],p[2]-.087),p,.081,n=13)
            tube("light" if (d>0 and j in [1,2,4]) or (d<0 and j in [3,4]) else "filament",p,
                 (p[0],p[1],p[2]+.117),.069,.043,n=14,bevel=.017)
    box("tile",(-.524,.879,-1.69),(6.832,.114,.923),.026)
    for j in range(6):
        x=-.524+(j-2.5)*1.105
        box("jade",(x,.432,-1.747),(1.091,.816,.763),.032)
        for k in range(3):
            box("marine",(x,.311+k*.186,-1.326),(1.034,.164,.116),.013)
            tube("brass",(x-.098,.31+k*.186,-1.241),(x+.098,.31+k*.186,-1.241),.019,n=9)
    for s in [-1,1]:
        x=-.524+1.792*s
        with assembly((x,.122,.226),yaw=.237 if s==1 else -.126):
            hydraulic_chair("wine" if s==-1 else "quilt")
        with assembly((x,.94,-1.633)):basin()
        for j in range(7):
            X=x-.638*s-j*.121*s
            z=rng.uniform(-1.738,-1.492)
            h=rng.uniform(.121,.23)
            tube(rng.choice(["bottle","blue","teal","glass","jade"]),(X,.936,z),(X,.935+h,z),.046,n=13,bevel=.008)
            tube("brass",(X,.921+h,z),(X,.976+h,z),.024,n=11)
            tube("paper",(X,.974,z),(X,1.031,z),.047,n=14)
    # A rack for razors, a leather strop and the comb by the rinse cup.
    with assembly((-.51,.941,-1.445),yaw=.372):
        tube("milk",(0,0,0),(0,.168,0),.061,.076,n=18,bevel=.014)
        tube("slate",(0,.144,0),(0,.17,0),.058,n=18)
        for j in range(3):
            box("ink",(-.041+j*.039,.191,.016),(.022,.229,.029),.007,roll=.318-.317*j)
        box("jade",(-.174,.007,.062),(.185,.011,.019),.004)
        for i in range(24):
            box("teal",(-.261+i*.0076,.008,.034),(.003,.009,.054),0)
    with assembly((2.94,1.774,-.323),yaw=-pi*.5):
        box("timber",(0,0,0),(1.35,.169,.188))
        for j in range(4):
            x=(j-1.5)*.293
            tube("brass",(x,0,.04),(x,0,.191),.024)
            ring(x,0,.146,.052,.014,"brass")
            h=.87-.12*(j%3)
            box("wine",(x,-.5*h,.147),(.128,h,.029))
            box("brass",(x,-h,.147),(.136,.073,.049))
    box("plaster",(-.941,2.049,-7.721),(8.529,4.294,.427))
    with assembly((-4.983,.125,2.399),yaw=pi*.5):
        box("jade",(0,.198,.31),(3.497,.393,.534),.018)
        for i in [-1,0,1]:
            leather_seat(i*1.106,.47,.349,1.083,.643,.161,"wine")
            leather_seat(i*1.106,.864,.069,1.068,.763,.129,"wine",1.472)
        with assembly((-.251,1.931,.116)):frame(9,.87)
        with assembly((1.126,2.171,.126)):frame(11,.756,"brass")
    with assembly((2.985,.124,2.693),yaw=-pi*.5):
        table(0,.519,2.567,.813)
        books(.684,.818,.63,["book","cloth","wine"])
        anglepoise(.111,.818,.351)
        with assembly((-.419,.827,.513),tilt=-pi*.5,roll=-.211):page(13,.322,.459)
        with assembly((.01,2.093,.036)):frame(10,.81)
    with assembly((-.347,.13,4.71)):mat(2,2.877,1.687)
    for i in range(4):
        z=.934+i*1.574
        box("timber",(-.934,3.869,z),(8.274,.233,.169))


def gallery_post(height,tint="slate"):
    box("slate",(0,.328,0),(.647,.719,.639),.036)
    box(tint,(0,height*.513,0),(.483,height-.386,.482),.013)
    for y,w in [(.709,.658),(.848,.545),(height-.734,.561),(height-.617,.616),(height-.504,.771)]:
        box("chipped",(0,y,0),(w,.114,w))


def passage():
    # The upper floors extend out over the public walkway. The joint wall
    # on the north opens on to the upstairs landing of the photo studio.
    rng=Random(18096)
    box("paving",(-.957,-.071,8.164),(8.563,.387,3.236))
    box("plank",(-.95,UP-.149,.89),(8.561,.298,17.563))
    with assembly((-5.243,0,.916),yaw=pi*.5):
        facade(17.417,8.431,"plaster",[(5.465,1.836,UP,UP+2.661),(-7.158,3.051,0,3.89)],.287)
    with assembly((3.327,0,.916),yaw=-pi*.5):
        facade(17.417,9.218,"brick",[(7.111,3.166,.0,3.794)],.343)
    with assembly((-.942,UP,9.672)):
        for s in [-1,1]:
            for j in [1,2]:
                x=1.991*j*s if j==2 else 1.332*s
                with assembly((x,-UP,0)):gallery_post(4.151,"slate")
        for j in [-1,0,1]:
            a,b=j*2.66-1.079,j*2.66+1.079
            arch(a,b,-1.394,1.017,-.173,-.092,.329,"slate","chipped")
        for s in [-1,1]:
            beam("timber",(s*4.134,-1.598),(s*3.049,-.252),.286,.218,.096)
        # Two sets of louvred shutters and a small private balcony.
        facade(8.531,3.77,"clay",[(x,w,y,2.937) for x,w,y in [(-2.69,1.593,.751),(.0,2.192,0),(2.69,1.593,.751)]])
        for s in [-1,1]:
            x=2.69*s
            transom(x,1.844,-.114,1.593,2.186,3,"jade","pane")
            shutter(x+s*1.031,1.792,.332,.636,2.197,"teal",s*.639)
            shutter(x-s*.997,1.871,.214,.674,2.2,"jade",-s*1.24)
        transom(.0,2.649,-.07,2.162,.587,5,"timber","pane")
        for s in [-1,1]:
            with assembly((1.057*s,.0,.032),yaw=-1.432*s):
                transom(-.516*s,1.184,0,1.026,2.335,3,"timber","pane")
                box("timber",(-.527*s,.43,0),(1.061,.837,.123))
        box("slate",(0,-.116,.617),(4.556,.232,1.737))
        veranda(-2.104,2.104,.0,1.394,"jade")
        for s in [-1,1]:
            with assembly((2.183*s,.0,.657),yaw=pi*.5):
                veranda(-.693,.693,.0,0,"jade")
                beam("iron",(-1.391,-.19),(.523,-1.291),.133,.187,0)
        for y,h,w,m in [(-.214,.463,.427,"timber"),(.049,.089,.61,"zinc"),(3.416,.262,.579,"chalk"),(3.622,.087,.616,"jade")]:
            box(m,(0,y,.036),(8.643,h,w))
        drain(3.854,4.112,.283,"frame",-4.023)
        air_conditioner(-2.794,3.171,.191)
    with assembly((-.941,UP,-7.911),yaw=pi):
        facade(8.537,3.947,"chalk",[(x,2.614,1.114,3.183) for x in [-2.056,2.056]])
        for x in [-2.056,2.056]:transom(x,2.149,-.21,2.614,2.069,3,"timber","pane")
    # Pegged attic roof, one slope partially stripped. Daylight filters
    # through the rafters at the kitchen end.
    for z in [-7.786,.023,9.543]:
        panel("plaster",[(-5.214,7.717),(3.318,7.717),(-.946,10.117)],z,.276)
        for s in [-1,1]:
            beam("timber",(-.941,10.032),(-.941+s*4.269,7.817),.193,.326,z+.099)
            beam("timber",(-.941,7.871),(-.941+s*1.931,8.925),.143,.263,z+.098)
        box("timber",(-.941,8.875,z+.118),(.196,2.129,.263))
    for j in range(17):
        z=-8.012+1.099*j
        for s in [-1,1]:
            beam("timber",(-.941,9.948),(-.941+4.568*s,7.582),.151,.112,z)
            if s<0 or j not in [2,3,4]:
                with assembly((-.941+s*2.25,8.994,z),roll=-s*.478):
                    box("roof",(0,0,0),(5.176,.133,1.113),.002)
                    box("oxide",(0,.086,.517),(5.218,.093,.081),0)
    for h,w in [(9.784,.261),(7.814,.192)]:
        box("timber",(-.941,h,.815),(w,w,18.863))
    tube("jade",(-.941,10.251,-8.737),(-.941,10.251,10.152),.159,n=12)
    with assembly((1.407,8.339,4.431),roll=.311):aerial(4.177)
    with assembly((-.942,UP,.0)):
        facade(8.239,3.653,"plaster",[(-.893,1.54,0,2.633)],.168)
        # Former tenants had partitioned off a washroom and two beds.
        with assembly((1.648,.0,-3.974),yaw=pi*.5):
            facade(7.521,3.622,"chalk",[(.0,1.394,.0,2.437)],.166)
        with assembly((2.836,.0,-6.857)):cast_iron_bath()
        pipe([(3.427,.537,-6.739),(3.651,.751,-6.838),(3.651,2.101,-7.297),(3.371,2.101,-7.061)],.022,"zinc")
        with assembly((.351,0,-6.418)):camp_bed("wine",True)
        with assembly((-3.174,0,-1.391),yaw=.167):camp_bed("quilt")
        trunk(-3.151,.0,-6.68,"jade")
        with assembly((.144,0,-.193),yaw=pi):frame(9,.778)
        table(2.429,3.916,1.592,2.367)
        anglepoise(3.021,.821,3.165)
        with assembly((2.327,.817,3.81),tilt=-pi*.5):page(4,.329,.454)
        books(2.816,.818,4.752,["jade","wine","book"])
        with assembly((-.916,.004,5.896)):mat(4,2.771,3.229)
        with assembly((-3.482,.0,3.731),yaw=pi*.5):
            leather_seat(0,.415,0,2.163,.786,.336,"quilt")
            leather_seat(0,.706,-.417,2.177,.896,.273,"quilt",1.395)
            for d in [-1,1]:
                box("timber",(1.091*d,.403,0),(.164,.769,.829),.043)
                for z in [-.291,.321]:box("timber",(.853*d,.157,z),(.115,.302,.091))
        fall(rng,2.941,0,-1.168,1.22,1.017,.371,23)
        tube("timber",(-4.079,3.201,9.024),(4.049,3.201,9.024),.041,n=10)
        for s in [-1,1]:
            def drape(u,v):
                return (s*(2.847+(.933-.433*sin(pi*v))*(u*2.-1.)),.281+2.927*v+.118*cos(16*u)*(1.-v),
                        8.943+.149*cos(u*39.473+v*1.273)+.047*sin(u*69.-v*.552))
            fabric("canvas" if s>0 else "cloth",51,13,drape)
            tube("timber",(2.214*s,1.472,8.721),(3.517*s,1.479,8.729),.018,n=9)
            for j in range(8):
                x,y,z=drape(j/7,1.)
                tube("ink",(x,3.214,9.011),(x,y-.072,z),.017,n=8)
        cable((0,3.607,4.761),(-.427,3.018,4.761),.133)
        tube("marine",(-.427,2.834,4.761),(-.427,3.027,4.761),.294,.118,n=18)
        tube("light",(-.427,2.771,4.761),(-.427,2.847,4.761),.088,n=11)


def field_camera():
    # Folding bellows, front standard, ground-glass back and a dark cloth.
    for j in range(3):
        with assembly((0,0,0),yaw=tau*j/3.):
            for d in [-1,1]:
                tube("timber",(d*.031,.019,.638),(d*.075,.967,.086),.027,n=9)
                tube("boards",(d*.061,.796,.187),(d*.073,1.39,.109),.022,n=9)
            for h,z in [(.218,.533),(.851,.176),(1.314,.125)]:
                box("brass",(0,h,z),(.167,.097,.072),tilt=-.377)
            tube("iron",(0,.008,.653),(0,.109,.589),.031,n=9)
            tube("ink",(0,.828,.0),(0,.816,.229),.017,n=9)
    tube("ink",(0,1.314,0),(0,1.403,0),.163,n=18,bevel=.014)
    for side in [-1,1]:
        box("iron",(side*.177,1.4,0),(.031,.11,.157),.009)
        tube("brass",(.174*side,1.414,.0),(.223*side,1.414,.0),.04,n=15)
        tube("ink",(.221*side,1.414,.0),(.243*side,1.414,.0),.022,n=7)
    # The lens tilts down from the yoke towards the sitter's chest.
    with assembly((0,1.414,0),tilt=.152):
        with assembly((0,-1.414,0)):
            camera_head()


def camera_head():
    box("boards",(0,1.418,0),(.528,.057,.649),.017)
    for x in [-.222,.222]:
        box("brass",(x,1.462,0),(.033,.053,.684))
    for i in range(10):
        t=i*.039
        q=.234-.157*t
        loft("wine",[[(-s,1.704-s,z),(s,1.704-s,z),(s,1.704+s,z),(-s,1.704+s,z)]
                for s,z in [(q-.031,t-.2),(q,t-.181),(q-.031,t-.161)]])
    for d in [-1,1]:
        box("timber",(0,1.711,.226*d),(.51,.534,.076),.012)
        for s in [-1,1]:
            box("brass",(s*.248,1.724,.239*d),(.042,.602,.082),.005)
            tube("brass",(s*.248,1.841,.236*d),(s*.318,1.841,.236*d),.056,n=13)
    for m,a,b,r in [("brass",.261,.298,.177),("ink",.288,.417,.12),("brass",.391,.522,.129),("ink",.507,.543,.143),("glass",.538,.549,.111)]:
        tube(m,(0,1.721,a),(0,1.721,b),r,n=26,bevel=.006)
    bolts(0,1.722,.297,.152,8,.009,.009)
    for z in [.41,.438,.476,.494]:
        with assembly((0,1.721,0)):
            turned("brass",[(z,.127),(z,.134),(z+.004,.134),(z+.004,.127)],32)
    for j in range(32):
        a=j*tau/32
        tube("ink",(.128*cos(a),1.721+.128*sin(a),.443),
             (.128*cos(a),1.721+.128*sin(a),.473),.004,n=8)
    tube("brass",(.089,1.721,.337),(.181,1.721,.337),.024,n=14)
    tube("brass",(.183,1.732,.337),(.183,1.614,.337),.017,n=12)
    for j in range(7):
        box("zinc",(.235,1.49,-.309+.046*j),(.021,.012,.008),0)
    box("pane",(0,1.713,-.267),(.36,.38,.018))
    fabric("quilt",22,12,lambda u,v:((u-.5)*(.609+.379*v),
            2.017-1.164*v**2+.057*sin(u*23.74)*v+.057*cos(v*7.31),
            -.093-.462*v-.063*sin(u*25.+v)*v))


def drying_line(x,z,n):
    rng=Random(int(x*1131))
    cable((x,2.852,z),(x+n*.396,2.852,z),.346,.013,"timber")
    for j in range(n):
        f=(j+.5)/n
        h=2.852-1.384*f*(1.-f)
        with assembly((x+f*n*.396,h,z),yaw=rng.uniform(-.094,.132),roll=.147*(f-.5)):
            box("paper",(0,-.211,0),(.311,.444,.012),.001)
            with assembly((0,-.204,.006)):page(rng.choice([4,8,9,10,11]),.297,.413,.006)
            box("boards",(.0,-.009,.022),(.032,.1,.034),0,tilt=.173)


def oriel(rng):
    # A twelve-sided slate bonnet over a tapering photographic lantern.
    for y,r,t,h,m in [(7.931,2.65,2.432,.374,"slate"),(8.304,2.313,2.294,.577,"blue"),
                      (11.331,2.34,2.577,.344,"chipped"),(11.674,2.587,2.551,.209,"jade"),
                      (11.882,2.596,1.599,.797,"teal"),(12.676,1.609,.421,2.105,"marine"),
                      (14.773,.446,.333,.283,"jade"),(15.029,.36,.0,.924,"brass")]:
        tube(m,(0,y,0),(0,y+h,0),r,t,n=12)
    tube("ink",(0,8.866,0),(0,8.894,0),2.073,n=22)
    tube("ink",(0,11.228,0),(0,11.426,0),2.174,n=18)
    for j in range(12):
        a=tau*j/12
        p,q=sin(a),cos(a)
        tube("chipped",(p*2.191,8.721,q*2.191),(p*2.191,11.492,q*2.191),.122,n=8)
        tube("jade",(2.586*p,11.919,2.586*q),(1.638*p,12.703,1.638*q),.056,n=7)
        tube("brass",(1.638*p,12.703,1.638*q),(.426*p,14.816,.426*q),.051,n=7)
        theta=a+pi/12
        with assembly((2.117*sin(theta),10.085,2.117*cos(theta)),yaw=theta):
            pane(rng,1.019,2.403,"timber",.58)
        box("slate",(2.219*p,11.293,2.219*q),(.261,.318,.478),.004,yaw=a)
    # Sliding hatch and discarded photographic glass under the lantern.
    with assembly((-.156,8.926,0),yaw=.346):
        box("timber",(0,0,0),(1.626,.119,.981))
        for j in range(4):box("pane",(.451-j*.276,.081,.091),(.414,.023,.287),0,yaw=j*.241)


def studio():
    rng=Random(7743)
    # Lower room and the protected gallery curl around the same corner.
    box("tile",(-10.069,-.069,-.592),(9.657,.382,14.778))
    box("paving",(-10.116,-.069,8.186),(9.753,.382,3.201))
    with assembly((-10.134,.0,6.792)):
        facade(9.641,4.114,"timber",[(-2.292,4.336,.52,3.392),(.997,1.917,0,3.392),(3.187,2.071,.52,3.392)],.27)
        transom(-2.292,1.956,-.113,4.336,2.872,5,"jade","pane")
        transom(.997,2.973,-.095,1.917,.838,4,"jade","pane")
        with assembly((3.187,1.956,-.113)):pane(rng,2.071,2.852,"jade",.871)
        for s in [-1,1]:
            with assembly((.997+.929*s,.0,.012),yaw=s*1.327):
                transom(-.469*s,1.332,0,.937,2.371,2,"jade","pane")
                box("timber",(-.466*s,.528,.014),(.924,.897,.136))
                tube("brass",(-.811*s,1.126,-.12),(-.811*s,1.126,.173),.046,n=12)
        box("jade",(-2.305,.491,.071),(4.676,.143,.542))
        # The last sittings on display face the street, below eye height.
        for i in range(4):
            with assembly((-3.932+1.093*i,1.231,-.671),tilt=-.171):frame([9,10,8,11][i],.739,"brass")
            box("timber",(-3.932+1.093*i,.337,-.687),(.919,.612,.619))
        for y in [3.521,3.792]:
            box("chipped",(0,y,.132),(9.811,.127,.219),.003)
    with assembly((-14.973,.0,.883),yaw=-pi*.5):
        facade(17.603,4.144,"brick",[(-5.012,3.844,.848,3.467),(.094,4.761,.848,3.467),(7.289,3.025,.0,3.91)],.347)
        for x,w in [(-5.012,3.844),(.094,4.761)]:
            transom(x,2.158,-.136,w,2.619,5,"teal","pane")
            box("chipped",(x,.841,.133),(w+.258,.193,.487))
        for x in [-7.698,-2.673,3.123,5.357]:
            box("chipped",(x,1.988,.114),(.422,4.157,.417))
        with assembly((7.463,0,0)):gallery_post(4.12)
        drain(-7.18,3.777,.157)
    with assembly((-10.154,.0,-7.964),yaw=pi):
        facade(9.691,8.143,"brick",[(.0,7.304,5.121,7.56)],.316)
        transom(0,6.341,-.111,7.304,2.439,10,"ink","pane")
    # Stairs ascend towards the rear to a shared landing serving both flats.
    with assembly((-7.164,.122,3.113),yaw=pi*.5):steps(7.48,4.11,1.83,23,"timber")
    # Four strips around the opening keep a clear stairwell.
    box("boards",(-10.094,UP-.1235,-6.082),(9.72,.247,3.43))
    box("boards",(-5.658,UP-.1235,-.6155),(.848,.247,7.503))
    box("boards",(-11.636,UP-.1235,-.6155),(6.632,.247,7.503))
    box("boards",(-10.103,UP-.1235,6.427),(9.738,.247,6.582))
    with assembly((-8.321,UP,-.579),yaw=pi*.5):veranda(-3.723,3.723,0,0,"timber")
    veranda(-8.371,-5.663,UP,3.231,"timber")
    for x in [-13.122,-10.096,-7.127]:
        with assembly((x,0,9.399)):
            gallery_post(4.053,"chipped")
            beam("timber",(.0,2.79),(-1.02,3.894),.176,.214,0)
            beam("timber",(.0,2.79),(1.106,3.894),.176,.214,0)
    box("timber",(-10.071,3.823,9.431),(9.947,.292,.411))
    for xyz,yaw,width in [((-10.084,UP,9.598),0.,9.725),((-14.967,UP,.779),-pi*.5,17.471)]:
        with assembly(xyz,yaw=yaw):
            number=3 if yaw==0 else 5
            pitch=width/number
            xs=[(j+.5)*pitch-.5*width for j in range(number)]
            facade(width,3.781,"blue",[(x,pitch-.582,.694,3.202) for x in xs],.322)
            for j,x in enumerate(xs):
                if j in [0,2]:
                    with assembly((x,1.934,-.112)):pane(rng,pitch-.584,2.5,"jade",.687)
                else:
                    transom(x,1.938,-.097,pitch-.584,2.508,4,"chalk","pane")
                box("slate",(x,.704,.113),(pitch-.318,.153,.397))
                box("slate",(x-pitch*.5,1.874,.118),(.291,3.791,.347))
            for y,w,h in [(-.12,.616,.303),(.156,.554,.117),(3.31,.662,.14),(3.704,.717,.248)]:
                box("milk",(0,y,.083),(width+.417,h,w))
            drain(width*.5-.213,3.937,.339,"frame",.0)
    box("cement",(-10.119,7.935,.868),(9.817,.284,17.604))
    with assembly((-12.455,0,7.363)):oriel(rng)
    # Hipped covering recedes behind the corner tower.
    loft("roof",[[(-15.274,8.149,-8.286),(-5.317,8.149,-8.286),(-5.317,8.149,5.827),(-15.274,8.149,5.827)],
                 [(-10.413,10.693,-4.447),(-10.098,10.693,-4.447),(-10.098,10.693,2.019),(-10.413,10.693,2.019)]])
    for d in [-1,1]:
        tube("jade",(-10.25,10.713,-1.238+3.19*d),(-15.254,8.214,-1.238+7.056*d),.111,n=13)
        tube("jade",(-10.25,10.713,-1.238+3.19*d),(-5.268,8.214,-1.238+7.056*d),.119,n=14)
    with assembly((-13.843,0,-5.421)):
        box("brick",(0,9.161,0),(.879,3.112,.879))
        box("chipped",(0,10.712,0),(1.125,.24,1.141))
        for x in [-.242,.219]:tube("rust",(x,10.79,0),(x,11.36,0),.188,.163,n=15)


def negative_room():
    with assembly((-11.738,.124,.635),yaw=pi+.0277):field_camera()
    # Pneumatic release. The cable passes the tripod leg on the window
    # side, crossing the edge of the rug before it reaches the pedal.
    pipe([(-11.929,1.682,.33),(-11.939,1.481,.337),(-12.176,.952,.393),
          (-12.34,.137,.437),(-12.646,.136,.238),(-12.819,.135,-.084),
          (-12.752,.138,-.715),(-12.675,.149,-1.317),(-12.747,.153,-2.132),
          (-12.62,.157,-2.554),(-12.393,.174,-2.727)],.009,"rubber")
    with assembly((-12.294,.151,-2.753),yaw=.316):
        box("boards",(0,.018,0),(.241,.041,.314),.012)
        box("brass",(0,.041,.0),(.211,.009,.288),.004)
        for s in [-1,1]:
            tube("iron",(.093*s,.043,.123),(.093*s,.073,.123),.012,n=8)
        with assembly((0,.106,0)):
            turned("rubber",[(-.126+.01575*j,.061*(.071+sin(pi*j/16)**.6))
                              for j in range(17)],18)
        box("iron",(0,.167,.0),(.202,.022,.281),.01,tilt=.31)
        for i in range(6):
            box("rubber",(0,.205-.011*i,-.08+.035*i),(.152,.01,.014),.003,tilt=.31)
    # Rope drive and gradually sagging fabric cyclorama behind the sitter.
    tube("timber",(-14.63,3.471,-4.87),(-8.751,3.471,-4.87),.093,n=17)
    for x in [-14.338,-9.083]:
        tube("ink",(x,3.462,-4.87),(x,4.057,-4.87),.029,n=8)
        tube("ink",(x,2.869,-4.787),(x,3.462,-4.87),.018,n=7)
    def backdrop(u,v):
        fold=(.031+.064*v)*cos(52*u+.97*sin(v*5))+.04*cos(16*u+.67*v)
        sag=sin(u*pi)
        return (-14.418+u*5.247+.043*fold,
                .15+3.339*v-.164*sag*v-.028*sin(u*21.42)*v,
                -4.847+fold+.147*sag*sin(v*2.731)+1.658*(1.-v)**13)
    sheet("print",6,65,28,backdrop,.047)
    for i in range(14):
        u=i/13.
        x,y,z=backdrop(u,1.)
        tube("timber",(x,3.411,-4.864),(x,y-.054,z),.024,n=8)
    for x in [-9.313,-14.237]:
        fabric("wine",19,15,lambda u,v:(x+(.791*u-.385)*(1.-.682*sin(pi*v)),
               .187+3.37*v+.051*sin(15*u),-4.371+.097*sin(u*29+v*.76)+.117*sin(v*4.52)))
        tube("brass",(x-.169,1.722,-4.236),(x+.167,1.698,-4.223),.02,n=9)

    with assembly((-11.843,.128,-3.151)):
        mat(5,3.258,2.321)
        tube("iron",(0,0,0),(0,.494,0),.078,n=17)
        tube("wine",(0,.472,0),(0,.566,0),.29,n=28,bevel=.033)
        tube("ink",(0,.0,0),(0,.081,0),.311,.244,n=21)
    with assembly((-14.227,.122,-.71),yaw=1.157):
        tube("zinc",(0,0,0),(0,2.313,0),.028,n=12)
        for j in range(3):
            tube("iron",(0,.429,0),(.443*sin(j*tau/3),.013,.443*cos(j*tau/3)),.021,n=9)
        for j in range(9):
            a=j*tau/9
            b=(j+1)*tau/9
            loft("cloth",[[(s*cos(p),2.284+s*sin(p),d) for s,d in [(.0,-.207),(.604,.164),(.604,.188),(.0,-.158)]]
                        for p in [a,b]])
            tube("zinc",(0,2.284,-.217),(.603*cos(a),2.284+.603*sin(a),.151),.011,n=7)
        tube("light",(0,2.284,.0),(0,2.284,.157),.071,.053,n=18)
    with assembly((-10.177,.122,-6.749)):
        table(0,0,6.831,1.169,.796)
        for j in [-1,0,1]:
            x=1.44*j
            box("milk",(x,.859,.0),(1.082,.139,.862),.057)
            box("bottle",(x,.929,0),(.953,.013,.748))
            with assembly((x-.061,.942,.0),tilt=-pi*.5,roll=.241*j):page(10+j,.431,.619)
        anglepoise(-2.993,.797,.01)
        for i in range(7):
            x=2.678+.273*cos(i*.778)
            z=.385*sin(i*.878)
            tube("bottle",(x,.796,z),(x,1.178,z),.114,n=13,bevel=.02)
            tube("timber",(x,1.17,z),(x,1.239,z),.051,n=11)
        drying_line(-4.421,.864,22)
        drying_line(-4.421,-.709,22)
    # Upstairs dining table and the improvised print archive. The boxes
    # pack against the gable so the route through the shared door stays clear.
    with assembly((-10.727,UP,1.699)):
        table(0,.0,2.986,1.099)
        for j in range(4):
            x=(j-1.5)*.644
            with assembly((x,.822,.1),tilt=-pi*.5,roll=sin(j*2.14)*.27):
                page(8+j,.482,.643)
        anglepoise(1.157,.819,-.341,"teal")
        books(-1.262,.814,-.264,["ink","wine","book"])
        with assembly((-1.197,0,4.15)):mat(3,3.342,3.109)
        trunk(-2.631,.0,-7.859,"wine")
        with assembly((-2.484,.0,-4.517),yaw=.247):camp_bed("cloth")
        with assembly((.721,.0,5.991),yaw=pi*.471):camp_bed("quilt")
        with assembly((-3.799,1.739,-5.943),yaw=pi*.5):frame(8,.771)
    with assembly((-5.983,UP,6.207),yaw=-pi*.5):
        table(0,0,2.956,1.027,.845,"timber")
        for j in range(4):
            x=-1.211+j*.79
            box("curtain",(x,1.039,0),(.649,.362,.732),.015)
            box("paper",(x,1.051,.374),(.242,.084,.014))
            for i in range(5):
                box("paper" if i%2==0 else "boards",(x,.988+.021*i,.171-i*.097),(.618,.671,.013),0,tilt=.104*i)


def hull_bar():
    # The keel of a grounded lifeboat now forms the foot rail. The upper
    # strakes finish one by one on the stem, below the new serving plank.
    def path(i,side,y):
        f=i/16.
        return (5.46+6.881*f,y,side*(.036+(.188+.396*y)*sin(f*pi)**.63))
    for side in [-1,1]:
        for k in range(6):
            y=.129+.146*k
            for i in range(16):
                def face(t):
                    a=path(t,side,y)
                    b=path(t,side,y+.14)
                    return [a,b,(b[0],b[1],b[2]-.079*side),(a[0],a[1],a[2]-.079*side)]
                loft("oxide" if k<3 else "teal",[face(i),face(i+1)])
        for i in range(2,16,2):
            tube("timber",path(i,side,.144),path(i,side,1.051),.053,n=7)
    for h,m in [(.11,"iron"),(.984,"timber")]:
        box(m,(8.903,h,0),(7.056,.158,.493),.038)
    plate("boards",[(1.041,3.594,-.718,.718,.374),(1.147,3.596,-.719,.719,.373)],.038)
    pipe([(5.76,.227,.212),(6.158,.242,.89),(11.859,.23,.889),(12.11,.203,.177)],.047,"brass")
    for j in range(5):
        with assembly((6.647+1.141*j,.335 if j==3 else 0.,1.458+.114*sin(j)),roll=1.574 if j==3 else 0):
            tube("ink",(0,0,0),(0,.082,0),.317,.179,n=18)
            tube("zinc",(0,.062,0),(0,.651,0),.069,n=18)
            tube("timber",(0,.616,0),(0,.686,0),.322,n=21,bevel=.009)
            tube("wine",(0,.686,0),(0,.783,0),.335,.312,n=24,bevel=.039)
            with assembly((0,.269,0),tilt=pi*.5):ring(0,0,0,.229,.021,"brass")
    with assembly((7.294,1.152,-.334)):
        tube("brass",(0,0,0),(0,.627,0),.084,.063,n=18,bevel=.012)
        tube("brass",(-.446,.546,0),(.446,.546,0),.048,n=14)
        for x in [-.327,.0,.329]:
            pipe([(x,.549,0),(x,.547,.177),(x,.412,.177)],.027,"zinc")
            tube("timber",(x,.573,.122),(x,.785,.084),.029,.046,n=13)
    for i in range(3):
        box("paper",(9.633+.003*i,1.166+.01*i,.353),(.433,.014,.28),.002,yaw=i*.173)
    with assembly((9.615,1.197,.34),yaw=.266,tilt=-pi*.5):page(6,.281,.246)


def liquor(x,y,z,height,tint):
    r=.067*height/.281
    tube(tint,(x,y,z),(x,y+height*.696,z),r,n=12)
    tube(tint,(x,y+height*.696,z),(x,y+height*.8,z),r,r*.414,n=12)
    tube(tint,(x,y+height*.8,z),(x,y+height,z),r*.414,n=10)
    tube("paper",(x,y+.071,z),(x,y+.14,z),r+.002,n=12)
    tube("brass",(x,y+height,z),(x,y+height+.039,z),r*.469,n=12)


def ribs():
    # A dried deep-sea specimen hangs from the rafters in the taproom.
    def spine(t):
        return ((t-.5)*4.82,.254*sin(t*5.41),.24*sin(t*4.52))
    for j in range(24):
        t=j/24.
        a,b=spine(t),spine(t+1/24)
        tube("chalk",a,b,.114-.091*t,n=8)
        tube("sand",a,(a[0]+.043,a[1],a[2]),.149-.108*t,n=9)
        if j>18:continue
        with assembly(a):
            h=.127+.446*sin(t*3.794)
            tube("milk",(0,0,0),(.137,h*.773,0),.03,.008,n=8)
            for s in [-1,1]:
                tube("chalk",(0,0,0),(.091,-h*.441,s*.411*h),.049,.026,n=8)
                tube("chalk",(.091,-h*.441,s*.411*h),(.321,-h*1.226,s*.226*h),.026,.009,n=7)
    with assembly(spine(1.)):
        for s in [-1,1]:
            panel("chalk",[(0,0),(.723,.796*s),(.469,.026*s)],0,.082)
            for n in range(6):beam("sand",(0,0),(.613+n*.023,.111*n*s),.027,.143,0)
    with assembly(spine(0)):
        for s in [-1,1]:
            tube("slate",(-.512,.062,s*.121),(-.49,.053,s*.339),.138,n=16)
            ring(-.478,.031,s*.332,.154,.038,"sand")
            panel("chalk",[(-1.194,-.285),(-.933,.103),(-.674,.162),(-.743,-.156),(-.239,-.286),(0,.217),(.183,-.259),(-.436,-.418)],s*.187,.084)
            tube("sand",(-1.031,-.654,s*.167),(-.121,-.337,s*.158),.063,n=9)
            for j in range(8):
                z=s*.188
                tube("chalk",(-1.073+j*.086,-.29,z),(-1.037+j*.086,-.491+.014*j,z),.035,.004,n=7)
    for t in [.043,.764]:
        a=spine(t)
        tube("frame",a,(a[0],1.128,a[2]),.018,n=7)


def cooperage():
    stages=[(.0,.288),(.126,.337),(.524,.371),(.903,.323),(1.013,.286)]
    for j in range(16):
        a=j*tau/16
        def point(t,h,r):
            return (r*cos(a+t),h,r*sin(a+t))
        loft("timber" if j%3 else "plank",
             [[point(.002,h,r),point(.384,h,r),point(.384,h,r-.038),point(.002,h,r-.038)] for h,r in stages])
    for y,r in [(.09,.341),(.336,.372),(.756,.358),(.941,.326)]:
        tube("iron",(0,y-.032,0),(0,y+.023,0),r,n=16)
    tube("boards",(0,.923,0),(0,.979,0),.273,n=16)
    pipe([(0,.222,.264),(0,.222,.469),(0,.162,.469)],.023,"brass")
    tube("brass",(0,.233,.422),(0,.319,.422),.017,n=10)
    tube("timber",(-.049,.319,.422),(.056,.319,.422),.022,n=10)


def shattered_piers(rng):
    # The front-right bearing failed at street level. Shafts resting on
    # intact piers still support the rear rooms and the broken cantilever.
    for x,z,n in [(7.818,-7.419,3),(7.819,-3.407,3),(6.144,-1.716,3),
                  (6.997,5.819,3),(11.238,-3.402,2),(12.731,-.361,2),(11.182,5.818,2)]:
        for i in range(n):
            y=[0.,UP,NEXT][i]
            y1=[UP,NEXT,11.337][i]
            left=x-(.371 if i else 0.)
            if i>0 and x>10.95 and z>-.5:
                with assembly((x,y,z)):
                    box("slate",(0,.764,0),(.468,1.578,.449),.018,roll=.052)
                    for k in range(6):
                        tube("rebar",(.173*sin(k),1.231,.188*cos(k)),
                             (.38*sin(k)+.517,2.261+rng.uniform(-.441,.619),.309*cos(k)),.024,n=7)
                    with assembly((-.39,2.779,0),roll=.355):
                        box("chipped",(0,.117,0),(.481,1.599,.481))
                continue
            with assembly((left,y,z)):
                box("chipped",(0,.5*(y1-y),0),(.476,y1-y,.476),.014)
                box("slate",(0,y1-y-.426,0),(.657,.424,.642),.009)
                box("timber",(0,y1-y-.274,0),(.316,.299,4.319))
    # An entire window bay lost its lower corner. The remaining glass is
    # still fixed to the iron frame, with a creased steel lintel overhead.
    with assembly((14.72,0,-1.639),yaw=pi*.5):
        for x in [-4.512,-.717,3.706]:
            box("timber",(x,3.594,.019),(3.179,.326,.343))
            box("slate",(x,.623,.019),(3.217,.224,.399))
            box("iron",(x,2.056,.043),(.054,2.766,.148),0)
        for x in [-6.092,-2.619,1.621,5.578]:
            box("hearth",(x,2.017,-.009),(.621,4.119,.408))
        for i in range(6):
            t=i*.866-1.844
            tube("rebar",(t,3.913,.013),(t+.12,4.417+.566*sin(i),.027+cos(i)*.229),.023,n=6)
        for i in range(9):
            box("hearth",(i*.602-5.613,4.217,.054),(.59,.329,.373),.019,yaw=rng.uniform(-.123,.087))
        drain(5.461,3.967,.217)
    # A lintel, started plaster, loose brick chips and the bent ends of
    # the reinforcing cage link the pile to the exposed beam above.
    with assembly((13.119,2.478,7.829),roll=-.951,tilt=.377):
        box("chipped",(0,0,0),(6.142,.599,.468),.026)
        for j in range(3):
            tube("rebar",(-3.062,.049*j,.0),(-3.761,.291*j,j*.093),.024,n=6)
    for j in range(242):
        a,r=rng.uniform(-.33,3.639),rng.random()**.73
        x,z=14.217+3.41*r*cos(a),7.224+4.872*r*sin(a)
        y=1.711*max(.0,1.-r*1.393)**1.742
        scale=rng.uniform(.351,1.179)
        box(rng.choice(["hearth","brick","brick","chalk","slate"]),(x,y+.037,z),
           (.396*scale,.161*scale,.244*scale),.006,roll=rng.uniform(-.216,.712),yaw=rng.random()*tau,
           tilt=rng.uniform(-.418,.361))


def tavern():
    rng=Random(84526)
    box("boards",(8.998,-.064,-.673),(11.412,.366,14.357))
    box("paving",(8.993,-.059,8.073),(11.464,.357,3.618))
    with assembly((8.981,.0,6.474)):
        facade(11.374,4.021,"hearth",[(-3.444,2.874,.84,3.359),(-.026,2.966,0.,3.359),(3.46,2.934,.84,3.359)],.284)
        for x in [-3.444,3.46]:
            with assembly((x,2.084,-.103)):pane(rng,2.864,2.489,"timber",.826)
            box("timber",(x,.811,.063),(3.104,.151,.543))
        transom(-.025,3.057,-.097,2.941,.611,7,"timber","pane")
        # The double doors have brass-framed circular lights.
        for s in [-1,1]:
            with assembly((-.022+s*1.419,.0,.024),yaw=1.369*s):
                x=-.68*s
                box("teal",(x,1.409,.0),(1.416,2.547,.112),.017)
                box("marine",(x,.764,.049),(1.12,.867,.092))
                tube("glass",(x,1.935,-.092),(x,1.935,.083),.411,n=28)
                for z in [-.091,.097]:ring(x,1.935,z,.434,.052,"brass")
                bolts(x,1.935,.112,.441,12,.027)
                tube("brass",(x*1.782,.892,.116),(x*1.782,1.334,.116),.028,n=11)
    with assembly((8.991,.0,9.517)):
        for x in [-5.263,-1.736,1.812]:
            with assembly((x,0,0)):gallery_post(4.126,"hearth")
        for j in range(2):
            x=-3.509+j*3.55
            arch(x-1.529,x+1.529,2.546,1.178,3.978,0,.558,"brick","chalk",17)
        for j in range(11):
            a=.331+j*.144
            box("hearth",(1.875+1.747*(1-cos(a)),2.416+1.313*sin(a),.0),(.309,.421,.669),.003,roll=-a)
    with assembly((8.988,.0,-7.932),yaw=pi):
        facade(11.45,4.218,"slate",[(-2.836,3.317,1.059,3.274),(3.111,3.752,1.059,3.274)],.313)
        for x,w in [(-2.836,3.317),(3.111,3.752)]:transom(x,2.156,-.146,w,2.203,5,"timber","pane")
    with assembly((14.647,.0,-1.639),yaw=pi*.5):
        facade(12.633,4.159,"chipped",[(x,2.711,.614,3.419) for x in [-4.512,-.717,3.706]],.332)
        for x in [-4.512,-.717,3.706]:
            with assembly((x,2.036,-.174)):pane(rng,2.715,2.796,"timber",.84)
    # The end gable came down, leaving a section through both upper floors.
    for k,h in enumerate([UP,NEXT,11.337]):
        edge=[12.792,10.326,7.451][k]
        front=9.756-1.417*k
        broken_floor(rng,3.416,edge,-7.821,front,h,"cement",.296,12-k*3)
        for z in [-7.373,-3.476,.719,5.933]:
            box("iron",((3.412+edge)*.5,h-.232,z),(edge-2.826,.224,.183),.003)
        if k==2:continue
        length=edge-3.562
        with assembly((3.383+.5*length,h,-7.758),yaw=pi):
            facade(length,3.451,"brick",[(.03,length*.514,.926,2.827)],.272)
            transom(.03,1.875,-.111,length*.514,1.907,5,"frame","pane")
        with assembly((3.314,h,front-.206)):
            panel("plaster",[(0,0),(.0,3.532),(3.298,3.532),(2.883,3.079),(3.792,2.848),
                (3.191,2.778),(3.253,1.061),(3.817,.891),(3.246,.461),(4.567,0)],0,.307)
            for j in range(4):box("timber",(j+1.,3.219,-.104),(.113,.448,1.274))
            with assembly((1.587,1.734,.191)):frame(6,1.041,"blue")
        with assembly((6.317,h,-3.847),yaw=rng.uniform(-.23,.23)):
            if k:cast_iron_bath()
            else:camp_bed("cloth",True)
        if not k:
            veranda(7.172,10.912,h,9.573,"iron",.977)
            trunk(6.406,h,1.108,"ink")
            box("plank",(7.671,h+.624,3.744),(3.717,1.251,.332),.009,roll=-.263)
            with assembly((8.127,h+.032,1.412),yaw=.828):mat(0,3.112,1.554)
        fall(rng,edge-1.561,h,.618,1.359,3.699,.612,24)
    shattered_piers(rng)
    fall(rng,14.207,.033,6.712,2.481,4.227,2.621,93)
    for x,z,a in [(4.426,-1.838,.6),(4.439,-2.701,.946),(4.988,-3.149,1.75)]:
        with assembly((x,.124,z),yaw=a):cooperage()
    with assembly((13.204,2.378,7.619),roll=-.938,tilt=.419):
        box("hearth",(0,0,0),(5.783,.414,3.237))
        for j in range(10):
            tube("rebar",(-2.238,.036,j*.294-1.403),(3.243,.041,j*.294-1.612),.028,n=6)
    cable((4.014,10.761,6.749),(14.015,2.778,7.602),3.167,.032)
    with assembly((0,.121,-.764)):hull_bar()
    with assembly((9.481,2.853,1.833),yaw=-.062):ribs()
    for x in [5.567,11.721]:
        tube("ink",(x,3.729,-.212),(x,2.518,-.212),.025,n=9)
        tube("marine",(x,2.319,-.212),(x,2.561,-.212),.317,.107,n=16)
        tube("light",(x,2.263,-.212),(x,2.317,-.212),.102,.143,n=15)
    box("timber",(8.744,1.411,-3.118),(7.436,2.671,.284))
    for y in [.75,1.346,1.938,2.508]:
        box("boards",(8.76,y,-2.837),(7.681,.104,.568))
        for j in range(18):
            if rng.random()>.66:continue
            liquor(5.307+.401*j+rng.uniform(-.081,.116),y+.052,-2.759,rng.uniform(.213,.424),rng.choice(["jade","bottle","glass","brass"]))
    for j in [0,1,2]:liquor(10.947+.397*j,1.278,-.973,.37,"bottle")
    for d in [-1,1]:
        table(8.98+3.751*d,4.106,1.347,1.444,.919)
        liquor(8.806+3.751*d,.92,4.231,.344,"jade")
    with assembly((4.312,2.041,7.223),yaw=-.316):
        ring(0,0,0,.471,.113,"oxide")
        for j in range(4):
            a=pi*.5*j
            box("cloth",(.463*cos(a),.463*sin(a),0),(.264,.199,.243),.052,roll=a)
        cable((0,.417,0),(-.591,1.419,-.129),.207,.019)
