"""Overhead loading booth and a pair of gravity-fed vehicle wash bars."""

from math import cos, pi, sin

from architecture import (
    aerial, cable, facade, pipe, searchlight, steps, transom, veranda,
)
from fittings import anglepoise, bolts, books, pressure_gauge, ring, wheel_valve
from letterpress import frame, page
from mesh_parts import assembly, beam, box, plate, tube
from town_materials import save

BOOTH=(-.226,5.791,2.748)


def catwalk():
    # Slip a steel service flight between the masonry and the dye yard.
    # The top landing bridges the raised roof edge without cutting the gutter.
    with assembly((8.129,0,9.197),yaw=pi/2):
        steps(8.071,5.642,1.668,30,"iron")
        for i in range(30):
            box("hazard",(.26904*i+.023,.1880667*(i+1),0),(.046,.009,1.499),.001)
            box("hazard",(.26904*i-.012,.1880667*(i+1)-.024,0),(.011,.046,1.517),.001)
        for x in [.426,4.843]:
            h=x*5.642/8.071
            z=.94
            box("frame",(x,(h+2.384)*.5,z),(.099,h+2.386,.099))
            box("zinc",(x,h+2.41,z-.167),(.161,.094,.454))
            tube("iron",(x,h+2.44,z-.312),(x,h+2.322,z-.312),.093,.143)
            tube("filament",(x,h+2.329,z-.312),(x,h+2.066,z-.312),.084)
            tube("iron",(x,h+2.063,z-.312),(x,h+2.092,z-.312),.104,n=12)
            for j in range(7):
                a=j*2*pi/7
                x1=x+.099*cos(a)
                z1=z-.312+.099*sin(a)
                tube("iron",(x1,h+2.096,z1),(x1,h+2.323,z1),.007,n=6)
        for x in [2.148,4.298,6.449,8.036]:
            h=x*5.642/8.071-.127
            for s in [-1,1]:
                z=s*.721
                box("chipped",(x,.063,z),(.361,.566,.352),.036)
                box("frame",(x,h*.5,z),(.132,h,.132))
                beam("iron",(x,h-1.024),(x-.561,h-.413),.091,.089,z)
            tube("iron",(x,h-.629,-.727),(x,h-.629,.727),.042)
    box("iron",(6.979,5.55,.227),(4.112,.182,1.85))
    box("iron",(5.654,5.55,2.735),(2.266,.182,3.245))
    box("marine",(4.46,5.577,2.749),(.941,.329,2.218))
    box("hazard",(4.824,5.745,2.748),(.081,.011,1.93),.002)
    veranda(5.033,9.012,5.662,-.622,"hazard")
    with assembly((8.956,5.65,1.157),yaw=pi/2):
        veranda(0,1.804,0,0,"hazard")
    with assembly((6.759,5.65,4.343),yaw=pi/2):
        veranda(0,3.223,0,0,"frame")
    veranda(4.297,6.751,5.648,4.339,"frame")
    for i in range(4):
        box("ink",(8.782,5.62,.909-.449*i),(.44,.071,.195),.005)
    # Small repairs in the guard rail; clear the route to the hinge post.
    for x in [5.23,6.17]:
        for z in [.11,1.702,3.646]:
            box("zinc",(x,5.478,z),(.13,.151,.144))
    for x in [7.391,8.846]:
        box("frame",(x,2.827,-.511),(.198,5.492,.211))
        box("chipped",(x,.109,-.511),(.438,.547,.483),.021)
        beam("frame",(x,4.353),(x-.859,5.421),.15,.132,-.511)
    for z in [-.562,.979]:
        box("frame",(7.465,5.389,z),(3.233,.169,.154))


def booth():
    catwalk()
    with assembly(BOOTH):
        plate("cement",[(-.34,4.426,-1.967,2.044,.489),(0,4.641,-2.129,2.21,.46)],.018)
        for s in [-1,1]:
            with assembly((0,0,2.06*s),yaw=0 if s>0 else pi):
                box("teal",(0,.431,-.086),(8.079,.897,.163))
                box("plank",(0,.871,-.06),(8.099,.073,.311))
                transom(0,1.641,0,8.08,1.516,11,"iron","pane")
                for u in [-2.645,2.645]:
                    box("frame",(u,1.26,.083),(.138,2.628,.147))
                box("milk",(0,.483,.005),(8.017,.201,.02))
                # A riveted kickplate faces the high winds coming off the desert.
                for i in range(9):
                    box("jade",((i-4)*.93,.41,-.178),(.034,.748,.034),.004)
            for t in [-1,1]:
                box("hazard",(s*4.223,1.189,t*1.818),(.712,2.496,.213),yaw=-pi*.25*s*t)
                box("frame",(s*4.399,1.189,t*1.545),(.203,2.484,.197))
        with assembly((-4.414,0,0),yaw=-pi/2):
            box("teal",(0,.421,-.074),(3.207,.912,.15))
            transom(0,1.641,0,3.218,1.521,4,"iron","pane")
            box("milk",(0,.483,.009),(3.114,.203,.028))
        with assembly((4.414,0,0),yaw=pi/2):
            facade(3.205,2.413,"teal",[(0,1.531,-.025,2.22)],.138)
            for s in [-1,1]:
                box("iron",(s*.789,1.117,0),(.089,2.328,.22))
                for i in range(4):
                    box("frame",(s*1.188,.739+.086*i,.028),(.424,.049,.044),tilt=-.29)
                for h in [.37,1.821]:
                    tube("zinc",(s*.777,h,.141),(s*.777,h+.179,.141),.046)
            box("iron",(0,2.241,0),(1.727,.078,.212))
            with assembly((-.773,0,.041),yaw=-1.256):
                box("jade",(.717,.606,0),(1.45,1.165,.083))
                box("frame",(.72,2.143,0),(1.436,.093,.082))
                for t in [.033,1.397]:
                    box("frame",(t,1.481,0),(.083,1.193,.099))
                transom(.717,1.622,0,1.317,.931,2,"iron","pane")
                box("ink",(1.213,.917,0),(.091,.26,.121))
                tube("zinc",(1.093,.963,-.104),(1.279,.963,-.104),.021)
        plate("frame",[(2.399,4.853,-2.44,2.534,.546),(2.613,4.899,-2.488,2.577,.523)],.012)
        plate("roof",[(2.592,4.917,-2.488,2.577,.544),(2.934,3.911,-1.671,1.875,.537)],.019)
        with assembly((-2.476,2.805,.21),yaw=.476):
            aerial(3.26)
        for x in [-2.792,2.887]:
            searchlight(x,2.541,2.139)
        for x in [-3.553,-1.789,.047,1.826,3.57]:
            box("teal",(x,2.331,-.003),(.111,.121,4.017))
        for x in [-2.611,1.047,2.755]:
            box("ink",(x,2.338,0),(.376,.134,1.389))
            for s in [-1,1]:
                tube("light",(x+s*.084,2.257,-.611),(x+s*.084,2.257,.611),.032)
    veranda(-6.569,5.853,5.674,6.032,"frame")
    # Water runs in twin risers, independently of the overhead ammunition drums.
    for side in [-1,1]:
        with assembly((side*4.811,0,.0),yaw=0 if side==1 else pi):
            pipe([(1.423,.151,-.012),(1.093,.382,-.012),(1.096,4.156,-.012),
                  (.67,4.682,-.012),(-1.127,4.682,-.012),(-1.447,4.417,-.012)],.091,"blue")
            tube("blue",(-1.447,4.411,-3.542),(-1.447,4.411,3.542),.121)
            for i in range(7):
                z=(i-3)*1.086
                tube("zinc",(-1.447,4.411,z-.118),(-1.447,4.411,z+.118),.156)
                tube("brass",(-1.489,4.333,z),(-1.634,4.128,z),.078,.055)
                tube("ink",(-1.603,4.172,z),(-1.662,4.091,z),.095,.043)
                if i%2==1:
                    tube("frame",(-1.447,4.523,z),(-1.447,5.432,z),.042)
                if i in [1,5]:
                    box("iron",(-1.423,4.726,z),(.327,.029,.379))


def hydraulic_board():
    # Front faces +Z. A pair of manometers and a schematic of the seven spray
    # heads per rail make it possible to read the machine from the doorway.
    box("iron",(0,.674,0),(2.613,1.283,.503),.048)
    box("teal",(0,1.246,.098),(2.637,.971,.481),.047)
    box("jade",(0,1.731,.116),(2.718,.058,.588),.027)
    for x in [-1.106,1.106]:
        for j in range(7):
            box("frame",(x,.26+j*.057,.274),(.267,.031,.041),.004,tilt=-.297)
        for j in range(3):
            tube("ink",(x,.916+j*.218,.336),(x,.916+j*.218,.374),.078)
            tube(["oxide","hazard","bottle"][j],(x,.916+j*.218,.369),(x,.916+j*.218,.446),.053)
    box("rubber",(0,1.241,.348),(1.017,.792,.047),.017)
    for sign in [-1,1]:
        x=.761*sign
        pressure_gauge(x,1.394,.411,.183,None)
        tube("zinc",(x,.181,.329),(x,1.213,.329),.071)
        for y in [.219,.481,.719,.835,1.089]:
            tube("frame",(x,y,.329),(x,y+.031,.329),.081,n=9)
        wheel_valve(x,.603,.472,.172)
        tube("blue",(x,.946,.387),(sign*.19,.946,.387),.014,n=9)
        tube("blue",(sign*.19,.946,.387),(sign*.19,1.542,.387),.014,n=9)
        for y in range(7):
            tube("brass",(sign*.19,1.071+.077*y,.387),(sign*.119,1.056+.077*y,.387),.014,n=7)
    box("milk",(0,.965,.416),(.374,.049,.04))
    for s in [-1,1]:
        box("hazard",(s*.372,1.243,.381),(.011,.636,.021))
        for k in range(11):
            box("brass",(s*.414,1.559-.059*k,.38),(.048 if k%5 else .08,.006,.009),.001)
    tube("iron",(0,.561,.242),(0,.561,.416),.217)
    tube("brass",(0,.561,.394),(0,.561,.439),.191)
    bolts(0,.561,.446,.144,8,.021,.034)
    for s in [-1,1]:
        for j in range(2):
            x=s*(1.115-.245*j)
            pipe([(x,.155,-.06),(x,.133,-.482),(x,.341,-.51),
                  (x,1.632+.207*j,-.51),(x,1.96+.207*j,-.313),
                  (x,1.971+.207*j,-.185),(x,1.575,-.138)],.048,"brass" if j else "blue")


def desk():
    box("timber",(0,.826,0),(2.256,.081,.856),.019)
    for x in [-.829,.851]:
        box("frame",(x,.42,0),(.432,.763,.727))
        for i in range(3):
            y=.238+.228*i
            box("plank",(x,y,.371),(.409,.214,.073))
            box("brass",(x,y+.049,.421),(.169,.031,.045))
    with assembly((.145,.874,.125),yaw=-.263,tilt=-pi*.5):
        page(13,.471,.387,.017)
    books(-.797,.871,-.141,["jade","frame","book","paper"])
    anglepoise(.874,.873,-.036,"oxide")
    with assembly((-.355,1.073,-.319),yaw=-.13):
        box("timber",(0,-.088,-.046),(.137,.236,.047),.004,tilt=.417)
        frame(7,.208,"frame")
    # Outsize clamp-on headphones, steel cups and coiled cable.
    with assembly((-.53,.931,.168),tilt=-pi/2):
        for j in range(19):
            a,b=(j-9.5)*.215,(j-8.5)*.215
            tube("frame",(.132*sin(a),.116*cos(a),0),(.132*sin(b),.116*cos(b),0),.013,n=6)
        for s in [-1,1]:
            tube("ink",(s*.118,-.047,0),(s*.077,-.047,0),.061)
            tube("zinc",(s*.139,-.047,0),(s*.111,-.047,0),.037)
    cable((-.626,.929,.207),(-.936,.62,.412),.056,.008)


def interior():
    with assembly(BOOTH):
        with assembly((-3.574,0,-.133),yaw=pi/2):
            hydraulic_board()
        with assembly((1.019,0,-1.361)):
            desk()
        # The later shift patched the cab floor with thick, insulating mats.
        for n in range(4):
            x=-3.191+n*1.771
            box("rubber",(x,.016,0),(1.736,.024,1.357),.004)
            for k in range(14):
                box("ink",(x,.031,(k-6.5)*.087),(1.707,.011,.037),.001)
        for x in [-1.887,3.757]:
            tube("ink",(x,.0,-1.517),(x,.723,-1.517),.244)
            tube("stripe",(x,.049,-1.517),(x,.679,-1.517),.247)
            for h in [.144,.516]:
                tube("zinc",(x,h,-1.517),(x,h+.037,-1.517),.264)
        with assembly((1.79,0,1.508),yaw=pi):
            for i in range(4):
                x=i*.548-.863
                box("marine",(x,.427,0),(.532,.811,.563),.019)
                box("iron",(x,.377,.286),(.492,.659,.031))
                for y in [.226,.313,.432,.505]:
                    box("jade",(x,y,.317),(.379,.047,.048))
                box("brass",(x-.151,.616,.336),(.141,.041,.043))
                if i!=0:pressure_gauge(x,.925,.036,.093,(i-2.473)*1.391)
            box("timber",(.0,.833,0),(2.33,.084,.613))
        cable((-3.537,1.923,-1.443),(-1.343,2.257,-1.754),.153,.017)
        for j in range(4):
            z=.769+j*.153
            pipe([(-4.142,1.987,z),(-4.16,2.115,z),(-2.867,2.118,z),
                  (-2.716,2.287,z),(-1.789,2.284,z),(-1.606,2.179,z),
                  (.43,2.171,z),(.783,2.317,z),(2.932,2.318,z)],.047,"blue" if j==1 else "frame")
    save("pump_control")
    ring(0,0,0,.292,.027,"stripe")
    for j in range(6):
        a=j*pi/3
        tube("oxide",(0,0,-.054),(.293*sin(a),.293*cos(a),0),.019,n=8)
    tube("iron",(0,0,-.221),(0,0,.051),.063,n=10)
    tube("brass",(0,0,.041),(0,0,.076),.039,n=6)
    tube("ink",(.0,.287,-.012),(.0,.287,.124),.032,n=10)
    save("wash_valve")
    box("stripe",(0,.047,0),(.014,.165,.014),.002)
    tube("brass",(0,0,-.021),(0,0,.018),.018,n=12)
    save("pressure_hand")
