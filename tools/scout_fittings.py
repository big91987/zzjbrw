"""Heavy fittings on the tracked scout, in chassis and turret local space."""

from math import atan, cos, pi, sin, tau

from coachwork import emboss
from mesh_parts import Vector, assembly, box, loft, panel, tube, turned
from tank_equipment import pipe


def weld(start, end, width=.012, mat="oxide"):
    """A rippled seam following the edge where two plates meet."""
    start,end=Vector(start),Vector(end)
    axis=(end-start).normalized()
    u=axis.orthogonal().normalized()
    v=axis.cross(u)
    rings=[]
    count=max(3,round((end-start).length/(width*1.22)))
    for i in range(count+1):
        c=start.lerp(end,i/count)+width*.1*(u*cos(i*1.71)+v*sin(i*1.09))
        r=width*(.983+.116*cos(i*2.914)+.061*sin(.857*i))
        rings.append([tuple(c+r*(u*cos(k*tau/8)+v*sin(k*tau/8))) for k in range(8)])
    loft(mat,rings,True)


def turret_seams():
    # Each of the two side recognition bars lies on the sloped cheek,
    # below the boarding rail. They must travel with the steel plate.
    slope=atan(.253/.494)
    for side in (-1,1):
        with assembly((side*1.118,.564,.257),roll=side*slope):
            for z in (-.075,.075):
                box("trim",(side*.003,0,z),(.005,.432,.078),.001)
        weld((side*1.24,.204,-.823),(side*1.24,.204,.61),.012)
        weld((side*1.23,.349,-.851),(side*1.23,.349,.634),.014,"paint")
        weld((side*1.198,.377,-.857),(side*.965,.815,-.546),.013)
        weld((side*.713,.363,-1.364),(side*.613,.795,-.922),.0115)
        weld((side*.957,.828,-.499),(side*.957,.828,.619),.012)
        weld((side*1.203,.367,.655),(side*.969,.814,.65),.011)
        # A bolted access panel for the rotating ring and two forged eyes.
        for k in range(7):
            a=side*(.614+k*.286)
            with assembly((0,0,0),yaw=a):
                tube("steel",(0,-.031,-1.052),(0,-.031,-1.077),.021,n=6)
        with assembly((side*.815,.832,-.445),yaw=side*.462):
            box("iron",(0,.007,.0),(.098,.023,.162),.006)
            with assembly((0,.079,0),yaw=pi*.5):
                turned("oxide",[(-.032,.076),(-.032,.043),(.032,.043),(.032,.076)],22,.004)
            for k in (-1,1):
                weld((k*.032,.017,-.058),(k*.032,.017,.058),.009,"steel")
        # A replaceable cover over the signal cable. It sits behind the optic.
        with assembly((side*.627,.852,.707),yaw=side*.237):
            box("oxide",(0,.0,0),(.282,.038,.191),.012)
            box("iron",(0,.018,0),(.226,.009,.132),.004)
            for i in range(5):
                box("steel",(-.081+i*.041,.028,0),(.022,.016,.114),.004,roll=-.257)
            for x in (-.124,.124):
                for z in (-.077,.077):
                    tube("steel",(x,.016,z),(x,.03,z),.009,n=6)


def locker(side,z):
    """Separate lid, compressed gasket, keeper, safety wire and corner guards."""
    with assembly((side*1.425,1.363,z),yaw=side*pi/2):
        box("oxide",(0,0,0),(.632,.28,.36),.013)
        box("rubber",(0,.129,0),(.638,.017,.371),.005)
        box("paint",(0,.159,0),(.657,.052,.384),.011)
        for x in (-.266,.266):
            box("iron",(x,.084,.182),(.036,.089,.015),.004)
            for y in (.058,.11):
                tube("steel",(x,y,.184),(x,y,.197),.008,n=6)
        box("iron",(0,.068,.191),(.093,.134,.027),.005)
        box("steel",(0,.065,.211),(.067,.091,.023),.005,tilt=-.1)
        box("iron",(0,.059,.224),(.044,.05,.009),.004)
        for y in (.039,.108,.145):
            tube("steel",(-.046,y,.214),(.046,y,.214),.012,n=14)
        for x in (-.031,.031):
            tube("steel",(x,.103,.207),(x,.151,.214),.006,n=10)
        tube("bore",(0,.055,.223),(0,.055,.235),.014,n=14)
        with assembly((0,.052,.237),tilt=-.163):
            turned("steel",[(-.003,.021),(-.003,.015),(.003,.015),(.003,.021)],14)
        for x in (-.16,.16):
            box("oxide",(x,.072,.183),(.094,.033,.013),.006)
            box("paint",(x,.189,-.017),(.024,.011,.27),.004)
        for x in (-.211,.211):
            tube("iron",(x-.061,.144,-.193),(x+.061,.144,-.193),.014,n=14)


def skirt_fasteners(side,z):
    with assembly((side*1.738,.994,z),yaw=side*pi/2):
        for sign in (-1,1):
            x=sign*.31
            turned_at=(x,.111,.0002)
            with assembly(turned_at):
                turned("iron",[(0,.044),(0,.027),(.007,.027),(.007,.044)],20)
                tube("steel",(0,0,.005),(0,0,.024),.031,n=6,bevel=.002)
                tube("iron",(0,0,.023),(0,0,.03),.013,n=12,bevel=.002)
            tube("iron",(x,-.146,-.008),(x,-.146,.007),.023,n=16)
            tube("steel",(x,-.146,.005),(x,-.146,.017),.016,n=6)
        for k in (-1,1):
            x=k*.16
            box("oxide",(x,.178,.005),(.093,.062,.016),.006)
            tube("iron",(x-.051,.205,.016),(x+.051,.205,.016),.023,n=16)
            weld((x-.038,.152,.008),(x+.038,.152,.008),.007,"steel")
        tube("steel",(-.251,.205,.016),(.251,.205,.016),.01,n=12)


def reservoir(side):
    """Rolled seams, retaining straps, filler neck and return hose."""
    x=side*1.35
    with assembly((x,1.534,1.27)):
        tube("olive",(0,0,0),(0,0,1.165),.231,n=44,bevel=.01)
        for z in (.019,.228,.968,1.143):
            turned("olive",[(z-.009,.229),(z-.009,.235),(z,.238),(z+.009,.235),(z+.009,.229)],44)
        for z in (.095,.301,.885,1.109):
            turned("rubber",[(z-.03,.229),(z-.03,.235),(z+.03,.235),(z+.03,.229)],44)
            turned("iron",[(z-.021,.232),(z-.021,.242),(z+.021,.242),(z+.021,.232)],44)
            for k in (-1,1):
                with assembly((k*.219,-.091,z),roll=-.11*k):
                    box("iron",(0,-.056,0),(.03,.172,.059),.006)
                    box("oxide",(0,.039,0),(.048,.026,.073),.004)
                    tube("steel",(0,-.033,0),(0,.07,0),.012,n=12)
                    tube("steel",(0,.05,0),(0,.064,0),.019,n=6)
        with assembly((0,.221,.594),tilt=-pi/2):
            tube("oxide",(0,0,-.026),(0,0,.024),.083,n=28,bevel=.005)
            tube("rubber",(0,0,.023),(0,0,.031),.066,n=28)
            tube("steel",(0,0,.029),(0,0,.048),.071,n=32,bevel=.006)
            tube("olive",(0,0,.046),(0,0,.055),.057,n=32)
            box("iron",(0,0,.059),(.084,.021,.019),.004,roll=.343)
            for i in range(10):
                a=tau*i/10
                x1,y1=.069*cos(a),.069*sin(a)
                tube("iron",(x1,y1,.029),(x1,y1,.048),.0064,n=10)
        for z in (.333,.804):
            with assembly((side*.178,.143,z),roll=-side*.918):
                tube("iron",(0,-.018,0),(0,.033,0),.032,n=14)
                tube("steel",(0,.021,0),(0,.041,0),.036,n=6)
        pipe([(side*.209,.169,.333),(side*.237,.188,.392),
              (side*.24,.197,.482),(side*.233,.193,.739),
              (side*.195,.166,.804)],.011,"copper",12)
        for i in range(10):
            a=i*.134
            with assembly((side*(.072+.144*sin(a)),.239-.15*(1-cos(a)),.611-.008*sin(i*.6)),
                          yaw=side*pi*.5 if i%2 else 0.,roll=-side*a):
                turned("steel",[(-.003,.013),(-.003,.008),(.003,.008),(.003,.013)],12)


def cooling_deck(side):
    with assembly((side*.521,1.558,1.871)):
        box("rubber",(0,.012,0),(.97,.034,.897),.006)
        for k in range(13):
            box("steel",(0,.043,-.388+k*.064),(.903,.021,.067),.004,tilt=.47)
        for sign in (-1,1):
            x=.462*sign
            box("paint",(x,.057,.0),(.043,.083,.91),.006)
            box("oxide",(0,.063,.433*sign),(.921,.067,.046),.006)
            box("iron",(.289*sign,.071,0),(.026,.031,.874),.003)
            for i in range(5):
                z=-.392+i*.196
                tube("steel",(x,.091,z),(x,.109,z),.011,n=6)
            for z in (-.218,.21):
                tube("steel",(x-.021,.07,z),(x+.024,.07,z),.016,n=10)
        # A removable expanded-metal screen covers the fan opening.
        for i in range(27):
            x=-.419+.0322*i
            tube("iron",(x,.076,-.423),(x,.076,.423),.0038,n=5)
        for j in range(14):
            z=-.397+j*.061
            tube("iron",(-.451,.08,z),(.451,.08,z),.0038,n=5)
        for sign in (-1,1):
            x=.256*sign
            pipe([(x-.072,.076,.427),(x-.072,.12,.427),
                  (x+.072,.12,.427),(x+.072,.076,.427)],.009,"steel",10)
        for sign in (-1,1):
            tube("iron",(.461*sign,.083,-.246),(.461*sign,.083,-.139),.024,n=12)


def stern():
    # The deck overhang sits on the two diagonal back braces.
    for s in (-1,1):
        x=.785*s
        with assembly((x,.946,2.642)):
            tube("oxide",(0,0,-.048),(0,0,.058),.164,n=32,bevel=.006)
            turned("steel",[(.049,.14),(.123,.14),(.141,.134),(.145,.117),(.14,.102),(.049,.106)],36)
            turned("bore",[(.061,.109),(.133,.106),(.133,.097),(.061,.097)],32)
            tube("bore",(0,0,.058),(0,0,.062),.109,n=32)
            for x0 in (-.04,.04):
                tube("iron",(x0,-.09,.088),(x0,.09,.088),.009,n=8)
        weld((s*.068,1.187,2.646),(s*.546,1.187,2.646),.009,"iron")
        for i in range(4):
            tube("steel",(s*.592,.766+.105*i,2.64),(s*.592,.766+.105*i,2.684),.012,n=6)
    with assembly((0,1.296,2.591),tilt=-.56):
        box("iron",(0,0,0),(.536,.131,.036),.011)
        box("bore",(0,0,.016),(.493,.102,.011),.004)
        emboss("trim",(0,0,.024),"RW  008",.074,.387,.004)
        for s in (-1,1):
            tube("steel",(.218*s,0,.02),(.218*s,0,.033),.012,n=6)

