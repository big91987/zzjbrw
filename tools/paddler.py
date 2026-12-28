"""The short-sea packet boat. Deck at y=0, forward +X and boarding on +Z."""
from math import tau, sin, cos, pi, atan2, hypot
from random import Random

from architecture import facade, transom, cable, ladder, pipe, steps
from fittings import ring, bolts, wheel_valve
from harbour import cable_rail
from landing import bollard, life_ring
from letterpress import frame, page, notice
from mesh_parts import assembly, beam, box, panel, loft, tube
from residence import trunk
from terminal import station_bench

# Lines plan in metres: frame, half beam just under the rubbing strake.
STATIONS=[(-16.482,.21),(-16.28,1.338),(-15.852,2.202),(-14.633,3.253),(-13.071,3.734),
    (-10.231,3.94),(-6.238,3.94),(-3.115,3.94),(.0,3.94),(3.794,3.94),(6.632,3.94),
    (8.191,3.932),(10.429,3.729),(12.452,3.286),(14.413,2.63),(16.228,1.719),
    (17.504,.884),(18.61,.074)]


def band(stock,bottom,top,ridge=.0):
    def line(y,sign):
        flare=.987+.013*(y+1) if y> -1.251 else .984-.598*((-y-1.251)/2.562)**2
        return [(x*(.998+.002*y),y,sign*(ridge+w*flare)) for x,w in STATIONS]
    loft(stock,[line(h,1)+line(h,-1)[::-1] for h in (bottom,top)])


def wheel(starboard):
    # Feathering paddle wheels, with annular rims, diagonal stays, axle
    # bearings and a half-missing slatted sponson on the weather side.
    tube("ink",(0,0,-1.319),(0,0,1.499),.306,n=23,bevel=.03)
    for d in [-1,1]:
        z=d*.826
        for r in [2.21,1.736,.588]:
            ring(0,0,z,r,.061,"frame" if r>1. else "brass")
        for j in range(14):
            angle=tau*j/14
            with assembly((0,0,z),roll=angle):
                box("oxide",(1.232,0,0),(2.144,.114,.142))
                beam("frame",(.436,.123),(1.732,.732),.088,.076,.036)
                box("iron",(1.788,0,.036),(.282,.255,.21),.017)
                tube("zinc",(1.788,0,.116),(1.788,0,.186),.076,n=6)
                if d==1 and (not starboard or j not in (3,4,7,12)):
                    for k in [-1,1]:
                        box("timber" if (k+j)%3 else "rust",(2.164+k*.213,0,-z),(.409,.089,1.61),.012,roll=.137)
                    box("ink",(1.981,-.06,-z),(.083,.081,1.834))
        tube("rust",(0,0,z-.169),(0,0,z+.173),.462,n=24,bevel=.024)
        bolts(0,0,z+.177,.367,12,.034,.048)
    for i in range(37):
        a=(i+.5)*pi/37
        if starboard and (12<i<20 or i==21):continue
        with assembly((0,0,0),roll=a):
            box("marine" if i%5 else "teal",(2.607,0,0),(.118,.232,2.292),.009)
            for z in [-.926,1.076]:
                box("chalk",(2.657,0,z),(.129,.233,.189),.001)
            if not starboard and i%3==1:
                box("milk",(1.882,0,1.117),(1.423,.129,.114),.01)
    for radius in [2.634,1.166]:
        ring(0,0,1.15,radius,.067,"teal")
    if not starboard:
        # Fine semicircular grille and a rising sun in repurposed brass.
        tube("marine",(0,.013,1.124),(0,.013,1.216),1.188,n=39)
        tube("brass",(0,.019,1.217),(0,.019,1.255),.669,n=30,bevel=.017)
        for y in [-.276,-.097,.082]:
            box("teal",(0,y,1.283),(1.711,.069,.086),.012)
        for j in range(14):
            a=(.5+j)*pi/14
            with assembly((0,0,0),roll=a):
                box("brass",(.872,0,1.294),(.267,.048,.061))
    for i in [-1,1]:
        beam("frame",(i*2.787,.051),(i*1.429,1.914),.151,.152,-1.021)
        box("milk",(i*2.866,-.188,-.699),(.364,.732,1.493))
        box("frame",(i*2.91,.39,-.781),(.441,.458,1.342))
    box("ink",(0,0,1.413),(5.876,.228,.214))
    for a in [-1,1]:
        tube("rust",(2.863*a,.029,1.413),(2.863*a,.33,-1.362),.126,n=10)


def hull():
    for x,z,u,v in [(12.647,2.307,11.52,3.536),(-13.887,2.558,-12.33,3.777)]:
        for i in range(3):
            with assembly((x,.172+i*.068,z),tilt=pi*.5):ring(0,0,0,.193,.039,"sand")
        box("ink",(u,.592,v),(.538,.217,.316),.021)
        for d in [-1,1]:
            tube("iron",(u+d*.16,.634,v),(u+d*.16,.93,v),.07,n=10)
        pipe([(x,.297,z),(x-.117,.346,z+.19),(u,.813,v-.224),(u,.807,v+.111)],.044,"sand")
    for stock,y0,y1 in [("oxide",-3.719,-1.419),("ink",-1.419,-.31),("teal",-.31,-.121),("boards",-.121,-.003)]:
        band(stock,y0,y1)
    band("iron",-.356,-.223,.137)
    band("rust",-1.416,-1.378,.031)
    band("brass",-.711,-.664,.034)
    for d in [-1,1]:
        with assembly((-2.891,.065,4.966*d),yaw=pi if d<0 else 0):
            wheel(d<0)
        # Raked bow, flat fender line and riveted port lights.
        for i in range(1,len(STATIONS)):
            x0,w0=STATIONS[i-1]
            x1,w1=STATIONS[i]
            c=(x0+x1)/2
            if -7<c<2 or (3.71<c<6.72 and d==1):continue
            length=hypot(x1-x0,w1-w0)
            with assembly((c,0,d*(w0+w1)*.5),yaw=-d*atan2(w1-w0,x1-x0)+(pi if d<0 else 0.)):
                high=.428+max(.0,abs(c)-11.)*.124
                box("milk",(0,high*.5-.04,-.086),(length+.031,high+.087,.174),.012)
                box("teal",(0,high+.021,-.078),(length+.021,.09,.226))
                if high<.87:
                    for y in [.662,.946]:
                        box("iron" if y<.8 else "timber",(0,y,-.121),(length+.074,.059,.082),0)
                    for x in [-length*.442,.07]:
                        tube("marine",(x,high,-.117),(x,.946,-.117),.038,n=10)
                if length>1.1:
                    tube("brass",(0,-.924,-.073),(0,-.924,.137),.201,n=14)
                    tube("glass",(0,-.924,.138),(0,-.924,.156),.156,n=16)
                    for x in [-.343,.368]:
                        tube("zinc",(x,-.758,-.143),(x,-.758,.043),.036,n=6)
        for x,z in [(12.647,2.307),(15.725,1.074),(-13.887,2.558)]:
            with assembly((x,0,d*z),yaw=pi if d<0 else 0):bollard()
        # Springs, fairleads and a cable drum at the forward end.
        tube("teal",(11.534,.16,1.817*d),(11.534,.4,1.817*d),.26,n=14)
        for j in range(7):
            with assembly((11.534,.086+j*.048,1.817*d),tilt=pi*.5):
                ring(0,0,0,.304+.013*sin(j*3.),.028,"sand")
    for x in [-11.463,-8.913,8.53]:
        tube("frame",(x,.121,3.968),(x,-.893,4.12),.032,n=9)
        for r in [.317,.398]:
            ring(x,-.776,4.171,r,.109,"rubber")
    for j in range(3):
        with assembly((12.351,.0,(j-1)*1.191)):
            box("frame",(0,.241,0),(.644,.482,.654))
            tube("teal",(0,.429,0),(0,.62,0),.252,.174,n=12,bevel=.012)
            tube("zinc",(0,.612,0),(0,.641,0),.113,n=8)
    with assembly((14.47,0,0)):
        tube("iron",(0,.409,-.872),(0,.409,.843),.184,n=16)
        for d in [-1,1]:
            box("marine",(0,.251,d*.613),(.497,.617,.17))
            for z in [.129,.541]:
                tube("rust",(0,.408,d*z),(0,.408,d*(z+.072)),.389,n=16)
            for j in range(6):
                ring(.0,.41,d*(.216+.058*j),.262,.03,"frame")
    for d in [-1,1]:
        nodes=[(13.331,.036,.044*d),(14.012,.231,.461*d),(14.548,.635,.313*d),
               (15.28,.131,.496*d),(16.69,.154,.437*d),(17.178,.181,.382*d)]
        pipe(nodes,.066,"iron")
        for j in range(11):
            with assembly((15.342+.149*j,.153,.447*d),yaw=pi*.5,roll=pi*.5*(j%2)):
                tube("rust",(-.063,0.,.071),(-.053,.0,-.083),.023,n=7)
                tube("rust",(.063,0.,.071),(.053,.0,-.083),.023,n=7)
    # Hand line and flag staff above the bow.
    tube("timber",(17.469,.25,0),(17.129,3.301,0),.082,.041,n=13)
    tube("brass",(17.131,3.217,0),(17.117,3.327,0),.082,n=12)
    cable((17.131,3.217,0),(16.393,.858,.298),.147,.016)


def bulkhead(start,end,width,height,wall,both,front,rear,outer=None):
    for s in [-1,1]:
        with assembly(((start+end)*.5,0,s*width*.5),yaw=pi if s==-1 else 0):
            cuts=[(s*(x-(start+end)*.5),w,b,t) for x,w,b,t in (outer if s<0 and outer else both)]
            facade(end-start,height,wall,cuts,.152)
            for x,w,low,high in cuts:
                if low>0:
                    transom(x,(low+high)*.5,.046,w,high-low,2,"timber","pane")
                    box("teal",(x,low-.064,.053),(w+.199,.146,.231))
                else:
                    for d in [-1,1]:
                        box("brass",(x+d*w*.5,high*.5,.063),(.072,high,.12))
                    box("timber",(x,high,.063),(w+.21,.14,.169))
            for y in [height-.437,height-.176]:
                box("teal",(.0,y,.03),(end-start,.069,.077))
    for x,cut,yaw in [(start,rear,-pi*.5),(end,front,pi*.5)]:
        with assembly((x,0,0),yaw=yaw):
            facade(width-.292,height,wall,cut,.162)
            for u,w,b,t in cut:
                if b:transom(u,(b+t)*.5,.051,w,t-b,2,"timber","pane")


def passengers():
    seats=[(1.63,1.14,.93,2.184),(3.027,1.104,.93,2.184),(4.924,1.963,0.,2.294),
           (6.888,1.261,.934,2.184),(8.548,1.377,.93,2.184)]
    bulkhead(.583,9.879,4.286,2.894,"milk",seats,
             [(-1.339,.911,.972,2.098),(0,1.365,.0,2.153),(1.339,.911,.972,2.098)],
             [(1.235,1.4,0.,2.217)],
             outer=[(1.606,1.567,0.,2.263),(3.193,1.193,.93,2.184),(4.974,1.564,1.067,2.184),*seats[3:]])
    bulkhead(-12.716,-6.355,4.286,2.894,"marine",
        [(-11.683,1.286,1.031,2.182),(-10.11,1.193,1.031,2.182),(-8.094,1.628,.0,2.168)],
        [(-1.234,1.422,.0,2.189)],[(.0,1.721,.0,2.193)])
    # The old dining room still has paired inward-facing seats. Evacuees
    # slept in the stern. Openings on both sides line up with the boat stair.
    for x in [2.115,7.845]:
        for s in [-1,1]:
            if x<3 and s<0:
                with assembly((3.502,.003,-1.616)):station_bench(1.512)
                continue
            with assembly((x,.003,1.623*s),yaw=pi if s>0 else 0):
                station_bench(2.034)
                if x>7:
                    box("teal",(0,.237,.613),(.234,.57,.192))
                    box("plank",(0,.696,.591),(1.017,.092,.431),.029)
                    with assembly((.231,.758,.571),tilt=-pi*.5,roll=.24):
                        page(14,.174,.141)
                else:
                    trunk(-.473,.522,.052,"quilt" if s>0 else "wine")
    for x in [2.133,7.681,-8.776,-11.028]:
        tube("ink",(x,2.91,0),(x,2.636,0),.036,n=10)
        tube("brass",(x,2.639,0),(x,2.531,0),.091,.268,n=21)
        tube("light" if x<0 or x>3 else "filament",(x,2.541,0),(x,2.437,0),.194,.129,n=18)
    with assembly((.779,1.667,.937),yaw=pi*.5):frame(11,.973)
    with assembly((9.692,1.643,-.659),yaw=-pi*.5):frame(4,.312)
    for z in [-1.361,1.36]:
        for x in [-11.794,-9.966]:
            for y in [.468,1.228]:
                box("frame",(x,y,z),(1.821,.111,.853))
                box("cloth",(x,y+.129,z),(1.773,.159,.843),.05)
                box("milk",(x+.623,y+.278,z),(.381,.133,.582),.048)
                box("quilt",(x-.278,y+.269,z),(.998,.121,.889),.036)
            for d in [-1,1]:
                for s in [-1,1]:
                    tube("iron",(x+d*.858,.0,z+s*.391),(x+d*.858,1.811,z+s*.391),.037,n=9)
    trunk(-7.123,.012,-1.472,"wine")
    trunk(-7.065,.325,-1.497,"timber")
    # The machinery is open amidships, past the end of the long saloon.
    box("slab",(-2.861,.067,-.392),(6.616,.134,2.161))
    box("teal",(-2.861,.286,-.388),(5.82,.37,1.691),.017)
    tube("iron",(-2.891,.32,-3.928),(-2.891,.32,3.968),.169,n=18)
    for s in [-1,1]:
        box("frame",(-2.891,.173,2.647*s),(.737,.34,2.481))
        tube("teal",(-2.891,.321,2.073*s),(-2.891,.299,3.812*s),.319,n=16)
        tube("frame",(-2.891,.331,2.011*s),(-2.891,.329,2.285*s),.389,n=14)
        for y in [.771,1.099]:
            box("brass",(-2.917,y,s*1.033-.377),(6.879,.038,.041),0)
        for k in range(8):
            tube("ink",(-6.215+.943*k,0,s*1.033-.377),(-6.215+.943*k,1.111,s*1.033-.377),.033,n=10)
    for i,x in enumerate([-4.793,-3.551,-2.176,-.878]):
        r=.301+.053*i
        for s in [-1,1]:
            beam("frame",(x+s*.464,.41),(x+s*.303,1.751),.158,1.046,-.342)
        for y,h,w,m in [(1.661,.6,r,"teal"),(1.549,.162,r+.112,"iron"),(2.198,.159,r+.079,"frame"),
                        (2.296,.358,r*.463,"brass")]:
            tube(m,(x,y,-.271),(x,y+h,-.271),w,n=18,bevel=.016)
        tube("zinc",(x,.68,-.271),(x,1.677,-.271),.085)
        delta=sin(i*2.94+.917)*.209
        tube("iron",(x+delta,.712,-.432),(x+delta,.712,-.071),.227,n=13)
        beam("brass",(x,1.531),(x+delta,.745),.074,.148,-.012)
        pipe([(x,2.468,-.246),(x,2.542,.226),(x-.141,2.546,.531),(x+.14,2.514,.534)],.067,"brass")
        if i%2==0:wheel_valve(x,1.896,.329,.181)
    # Main promenade and the stairwell cut into its outboard edge.
    box("marine",(-1.137,2.889,.0),(23.631,.253,4.419))
    box("boards",(-1.137,3.024,0.),(23.613,.096,4.384))
    for x,w,z,d in [(-1.137,23.633,3.023,1.69),(-5.476,14.956,-3.023,1.683),(9.15,3.051,-3.023,1.683)]:
        box("teal",(x,2.931,z),(w,.281,d))
    for side in [-1,1]:
        intervals=[(-12.778,10.421)] if side>0 else [(-12.782,1.935),(7.762,10.433)]
        for left,right in intervals:
            n=round((right-left)/1.333)
            cable_rail([(left+(right-left)*i/n,3.045,side*3.627) for i in range(n+1)],"milk")
            for j in range(n+1):
                x=left+(right-left)*j/n
                if (side<0 and abs(x-1.244)>.47) or (side>0 and abs(x-4.92)>1.1):
                    tube("teal",(x,.0,side*3.604),(x,2.906,side*3.604),.047,n=9)
                    beam("frame",(x,2.116),(x-.453,2.834),.053,.061,side*3.604)
            box("milk",((left+right)/2,2.91,side*3.842),(right-left,.286,.108))
            box("plank",((left+right)/2,4.113,side*3.627),(right-left,.067,.09))
        with assembly((-2.891,0,side*4.961)):
            box("teal",(0,2.841,0),(6.793,.181,2.637))
            box("boards",(0,2.966,0),(6.748,.083,2.627))
            cable_rail([(-3.276+i*1.309,3.021,side*1.202) for i in range(6)],"teal")
            for d in [-1,1]:
                cable_rail([(d*3.281,3.03,side*1.222),(d*3.281,3.031,side*-1.176)],"teal")
    for x in [-12.889,10.586]:
        cable_rail([(x,3.054,-3.714+i*1.219) for i in range(7)],"milk")
        box("timber",(x,4.117,0),(.093,.079,7.521))
    for x in [-6.782,1.016]:
        with assembly((x,3.576,3.643)):life_ring()
    with assembly((2.009,0,-3.031)):
        steps(5.638,3.073,1.532,18,"timber")
    cable_rail([(1.925+i*1.145,3.047,-2.208) for i in range(6)],"iron")
    cable_rail([(1.902,3.057,-3.671),(1.902,3.047,-2.177)],"iron")


def helm():
    # This faces -X towards the operator.
    box("timber",(0,.507,-.34),(.407,1.014,.343),.048)
    box("brass",(0,1.004,-.362),(.541,.133,.387),.032)
    tube("iron",(0,1.,-.343),(0,1.,.017),.107,n=15)
    tube("brass",(0,1.,-.042),(0,1.,.079),.153,n=16,bevel=.019)
    for i in range(10):
        with assembly((0.,1.,0.),roll=i*tau/10):
            tube("plank",(.101,0.,0.),(.467,0.,0.),.044,.025,n=12)
            tube("brass",(.417,0.,0.),(.518,0.,0.),.039,n=11)
            tube("timber",(.519,.0,0.),(.637,.0,0.),.031,.051,n=12)
            tube("timber",(.633,.0,0.),(.674,.0,0.),.051,.021,n=12)
    ring(0.,1.,.0,.453,.048,"timber")
    ring(0.,1.,.041,.455,.012,"brass")
    bolts(.0,1.,.062,.094,6,.019,.027)
    # The compass bowl, telephone and brass engine-order telegraph.
    for x in [-.964,.943]:
        tube("teal",(x,0.,-.124),(x,.128,-.124),.274,.212,n=15,bevel=.01)
        tube("brass",(x,.104,-.124),(x,.998,-.124),.132,.091,n=16)
        tube("brass",(x,1.196,-.241),(x,1.196,-.022),.308,n=24,bevel=.022)
        tube("ink",(x,1.196,-.022),(x,1.196,-.008),.256,n=28)
        for j in range(23):
            a=pi*(.0+j/22)
            with assembly((x,1.196,.001),roll=a):
                box("chalk" if j<19 else "stripe",(.219,0.,0.),(.042 if j%3 else .077,.014,.014),.0)
        with assembly((x,1.196,.037),roll=.352 if x<0 else 1.853):
            box("oxide",(.079,.0,.0),(.371,.039,.028))
            tube("timber",(-.055,.0,.001),(-.055,.0,.134),.034,.055,n=12)
    box("ink",(.0,1.134,-.423),(.377,.135,.397))
    tube("brass",(0,1.16,-.416),(0,1.267,-.416),.164,.194,n=20)
    tube("filament",(0,1.266,-.416),(0,1.281,-.416),.143,n=24)
    box("stripe",(.04,1.291,-.461),(.024,.012,.163),.0,yaw=-.524)


def top_deck():
    with assembly((0,3.072,0)):
        for x in [-3.61,.027]:
            with assembly((x,0,0),roll=.101 if x<0 else .119):
                # Raked riveted funnels with smoke hoods and steam pipes.
                for mat,y,h,r,t in [("ink",-.391,1.639,1.377,1.086),("rust",.916,6.051,.876,.819),
                         ("milk",4.116,1.056,.873,.854),("teal",5.14,.374,.861,.843),
                         ("ink",5.495,1.291,.851,.932),("frame",6.741,.196,1.004,1.044)]:
                    tube(mat,(0,y,0),(0,y+h,0),r,t,n=32,bevel=.016)
                for i in range(8):
                    h=1.216+i*.733
                    tube("frame",(0,h,0),(0,h+.064,0),.925-.008*h,n=28)
                for i in range(10):
                    a=tau*i/10
                    tube("iron",(.955*cos(a),6.789,.955*sin(a)),(.651*cos(a),7.534,.651*sin(a)),.036,n=9)
                tube("ink",(0,7.533,0),(0,7.646,0),.809,.702,n=26)
                tube("teal",(-1.,.0,.0),(-1.,7.373,.0),.081,n=11)
                tube("brass",(-1.,7.314,.0),(-1.,7.513,.0),.161,n=12)
                for s in [-1,1]:
                    cable((.0,5.744,.761*s),(1.199,.189,3.248*s),.078,.024,"frame")
                    cable((-.459,5.747,.674*s),(-1.472,.196,2.92*s),.172,.022,"iron")
        for d in [-1,1]:
            for x in [-9.161,-7.369]:
                with assembly((x,0,1.202*d),yaw=-pi*.5):
                    pipe([(.0,.0,.0),(.0,1.391,.0),(.0,1.656,.123),(.0,1.797,.342)],.349,"milk")
                    tube("milk",(.0,1.799,.231),(.0,1.799,.746),.352,.523,n=20)
                    tube("oxide",(.0,1.799,.747),(.0,1.799,.774),.473,n=21)
                    tube("ink",(.0,1.799,.774),(.0,1.799,.791),.357,n=20)
                    ring(0,1.799,.759,.52,.038,"chalk")
            with assembly((-8.929,.0,2.988*d),yaw=pi if d>0 else 0):station_bench(4.96)
        # Chart house with five front lights and a shaded observation wing.
        bulkhead(5.329,10.291,4.138,2.629,"timber",[(6.305,1.361,1.012,2.231),
            (8.148,1.456,.0,2.214),(9.549,.757,1.012,2.231)],
            [(u*.735,.649,1.031,2.261) for u in range(-2,3)],
            [(-1.284,.959,.962,2.194),(.0,1.31,.0,2.19),(1.284,.959,.962,2.194)])
        box("milk",(7.889,2.639,0),(5.642,.181,5.173),.021)
        box("teal",(7.889,2.751,0),(5.764,.087,5.283),.011)
        box("marine",(7.897,2.874,0),(3.452,.201,2.016),.015)
        for z in [-2.53,2.53]:box("marine",(7.873,2.575,z),(5.684,.232,.096))
        for x in [5.121,10.621]:box("marine",(x,2.547,0),(.124,.251,5.193))
        for k in range(11):
            box("brass",(6.559+.261*k,2.992,0),(.108,.043,1.847),.005)
        with assembly((9.566,.0,-.211),yaw=-pi*.5):helm()
        with assembly((6.225,0,-1.376)):
            box("frame",(0,.41,0),(1.367,.814,.72))
            box("timber",(0,.841,0),(1.465,.137,.791))
            for j in range(3):
                box("plank",(0,.175+j*.252,.378),(1.284,.229,.042))
                box("brass",(0,.175+j*.252,.427),(.342,.043,.071))
            with assembly((.213,.927,.02),tilt=-pi*.5,roll=.061):page(13,.497,.451)
            with assembly((-.217,.934,.042),tilt=-pi*.5,roll=-.169):page(14,.234,.261)
        with assembly((6.163,1.861,1.836),yaw=pi):frame(6,.807)
        box("iron",(8.178,2.477,0),(.678,.089,.283))
        box("light",(8.178,2.417,0),(.586,.056,.182))
        for d in [-1,1]:
            with assembly((6.001,.376,2.319*d),yaw=pi if d<0 else 0.):life_ring()
            tube("iron",(9.774,2.722,2.171*d),(9.774,3.127,2.171*d),.16,n=15)
            tube("redlight" if d==1 else "jade",(9.774,3.117,2.171*d),(9.774,3.319,2.171*d),.139,n=16)
            tube("brass",(9.774,3.31,2.171*d),(9.774,3.374,2.171*d),.172,.116,n=15)
        # Bell hanger is integral with a window post. Its shell swings.
        box("brass",(9.984,2.062,1.487),(.261,.546,.199))
        beam("frame",(9.856,1.861),(9.366,2.154),.062,.083,1.486)
        box("brass",(9.611,2.183,1.489),(.891,.109,.152))
        for s in [-1,1]:
            box("ink",(9.302,2.086,1.487+s*.184),(.137,.263,.063))
        tube("zinc",(9.302,2.034,1.188),(9.302,2.034,1.786),.037,n=10)
        for x,h in [(-11.986,6.827),(3.712,9.656)]:
            tube("plank",(x,.0,0),(x,h,0),.171,.063,n=15)
            for s in [-1,1]:
                cable((x,h-.49,0),(x-.747,.13,s*2.668),.162,.018)
                tube("timber",(x,h-1.574,0),(x,h-1.657,1.806*s),.073,.042,n=11)
                cable((x,h-.167,0),(x,h-1.655,1.804*s),.083,.022)
                cable((x,h-1.644,1.799*s),(x,.381,.432*s),.233,.016)
            tube("brass",(x,h-.123,0),(x,h+.104,0),.116,n=15)
        # Aerials run outboard of the funnels.
        for d in [-1,1]:
            cable((-11.986,5.181,d*1.802),(3.712,8.008,d*1.802),.404,.021)


def bell():
    tube("ink",(0,-.156,0),(0,.066,0),.089,n=15,bevel=.009)
    for a,b,r,t in [(-.118,-.161,.071,.163),(-.161,-.308,.162,.201),
                    (-.308,-.384,.2,.271),(-.382,-.411,.277,.282)]:
        tube("brass",(0,a,0),(0,b,0),r,t,n=27,bevel=.006)
    tube("ink",(0,-.386,0),(0,-.414,0),.244,n=24)
    tube("zinc",(0,-.351,0),(0,-.527,0),.034,n=11)
    tube("frame",(0,-.466,0),(0,-.553,0),.063,.041,n=12)
    for j in range(16):
        tube("sand",(.0,-.547-.018*j,.0),(.0,-.571-.018*j,0),.024,.02,n=10)
    ring(0.,-.929,.0,.091,.017,"sand")


def mooring():
    # An eye splice and three laid strands, neutral length six metres.
    for strand in range(3):
        def centre(t):
            a=t*tau*17+strand*tau/3
            return (.021*cos(a),-.35*4*t*(1-t)+.021*sin(a),-6*t)
        for i in range(184):
            tube("timber" if strand==2 else "sand",centre(i/184),centre((i+1)/184),.025,n=7)
    for z in [-.21,-5.628]:
        for i in range(11):
            u=z-i*.017
            tube("frame" if i in [1,9] else "plank",(0,-.231*abs(u if u>-1 else 6+u),u),
                 (0,-.231*abs(u if u>-1 else 6+u),u-.019),.052,n=10)
