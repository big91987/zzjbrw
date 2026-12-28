"""A belly-landed freighter. Dimensions include the sunken keel and the sill."""
from math import atan2, cos, hypot, pi, sin, sqrt, tau
from random import Random

from architecture import pipe, cable
from fittings import ring, bolts
from mesh_parts import assembly, box, beam, loft, panel, tube

DECK=.784
BRIDGE=1.531
Y=2.412
R=2.824
NOSE=-8.171
SILL=7.466


def sector(material,start,end,z1,z2,inner,outer,segments=12):
    sections=[]
    for j in range(segments+1):
        a=start+(end-start)*j/segments
        sections.append([(r*cos(a),Y+r*sin(a),z) for r,z in
                        [(outer,z1),(outer,z2),(inner,z2),(inner,z1)]])
    loft(material,sections)


def fuselage():
    """Skin, rings, hatch jambs and the frames around the broken portholes."""
    rng=Random(97982)
    # Main cargo hold. Manufacturing bands divide the skin at a real seam,
    # so the paint never floats on a second mesh at a grazing angle.
    for side in [-1,1]:
        def skin(mat,a,b,z1=NOSE,z2=SILL,ri=R-.089,ro=R,n=8):
            if side<0:a,b=pi-b,pi-a
            sector(mat,a,b,z1,z2,ri,ro,n)
        for a,b,mat in [(-pi/2,-.533,"zinc"),(-.533,-.437,"ink"),(-.437,-.207,"marine"),
                        (-.207,-.166,"ochre"),(-.166,.058,"milk"),(.058,.075,"oxide"),
                        (.346,.396,"oxide"),(.396,.803,"milk"),(.803,1.36,"zinc"),(1.36,pi/2,"milk")]:
            skin(mat,a,b,n=max(2,round((b-a)*18)))
        pitch=(SILL-NOSE)/8
        for i in range(8):
            z=NOSE+(i+.5)*pitch
            skin("milk",.075,.346,z-pitch*.5,z-.356,n=5)
            skin("milk",.075,.346,z+.356,z+pitch*.5,n=5)
            rr=R-.048
            with assembly((side*rr*cos(.21),Y+rr*sin(.21),z),yaw=pi*.5*side,tilt=-.21):
                # Formed corner plates blend the round rim into the stringers.
                for sx in [-1,1]:
                    for sy in [-1,1]:
                        points=[(sx*.364,sy*.391),(sx*.364,0.)]
                        points.extend((sx*.325*cos(j*pi/16),sy*.325*sin(j*pi/16)) for j in range(9))
                        points.append((0,sy*.391))
                        panel("zinc",points,0,.112)
                ring(0,0,.067,.349,.044,"iron")
                ring(0,0,.084,.314,.017,"zinc")
                ring(0,0,-.068,.324,.023,"ink")
                bolts(0,0,.088,.361,12,.014,.016)
                if (i,side) not in [(0,-1),(3,1),(6,-1)]:
                    tube("pane",(0,0,-.009),(0,0,.009),.312,n=26)
            for angle in [-.483,-.19,.366,.815,1.351]:
                a=pi-angle if side<0 else angle
                tube("iron",(R*cos(a),Y+R*sin(a),z-pitch*.5),(R*cos(a),Y+R*sin(a),z+pitch*.5),.013,n=6)
        # Fairings over the belly wheels and the bent gear doors.
        with assembly((side*2.48,.617,-.348)):
            shell=[]
            for z,k in [(-5.392,.11),(-4.814,.75),(-3.276,1.03),(2.31,.965),(3.736,.857),(4.6,.108)]:
                shell.append([(.816*k*cos(tau*j/24),.723*k*sin(tau*j/24),z) for j in range(24)])
            loft("marine",shell,True)
            for j in range(9):
                box("ink",(side*.803,.05,-2.148+j*.13),(.04,.391,.062),.009,tilt=.32)
            with assembly((side*.749,-.125,1.76),roll=.343*side):
                box("iron",(0,0,0),(.067,.689,1.83),.024)
                box("zinc",(side*.041,-.05,-.033),(.056,.536,1.773),.021)
                for z in [-.748,.69]:
                    tube("brass",(side*.075,-.25,z),(side*.075,.247,z),.031)
        # Overhead cable bundles and the orange rails beside the cargo.
        for j in range(5):
            a=.624+.079*j
            x=side*2.466*cos(a)
            y=Y+2.466*sin(a)
            tube(["oxide","zinc","brass","ink","iron"][j],(x,y,NOSE),(x,y,SILL+.62),.042 if j!=2 else .059,n=10)
        for z in [-6.431,-1.582,2.484,6.93]:
            tube("frame",(side*2.418,2.823,z),(side*2.418,3.2,z),.045)
            tube("frame",(side*2.433,3.03,z),(side*2.66,3.07,z),.036)
        for j in range(12):
            a=-.439+.063*j
            for z in [NOSE+.196,4.891,6.724]:
                tube("zinc",(side*R*cos(a),Y+R*sin(a),z),(side*(R+.024)*cos(a),Y+(R+.024)*sin(a),z),.017,n=7)
    for i in range(9):
        z=NOSE+(SILL-NOSE)*i/8.
        sector("ink",-.673,pi+.673,z-.021,z+.021,R-.015,R+.012,58)
        sector("zinc",-.671,pi+.671,z-.05,z+.05,R-.236,R-.069,48)
        sector("jade",-.678,pi+.678,z-.113,z+.113,R-.248,R-.208,48)
    for i in range(17):
        z=NOSE+(SILL-NOSE)*i/16.
        if i%2==1:sector("zinc",1.11,pi-1.11,z-.064,z+.064,R-.166,R-.076,10)
        box("iron",(0,4.936,z),(.072,.095,.084),.012)
    for j in [-1,1]:
        box("frame",(.459*j,4.926,-.31),(.076,.102,15.781),.014)
    # A torn crown and the broken ends of stringers above the open ramp.
    for i in range(21):
        a=-.307+i*(pi+.614)/21.
        b=-.307+(i+1)*(pi+.614)/21.
        end=SILL+rng.uniform(.22,1.78)+.68*sin(a)
        sector("zinc" if i%4 else "milk",a,b,SILL,end,R-.063,R,3)
        sector("frame",a-.006,a+.005,SILL,end+rng.uniform(.02,.48),R-.129,R+.014,1)
        if i%4==1:
            p=(R*cos(a),Y+R*sin(a),end)
            u=(p[0]-.291,p[1]-.436,end+.691)
            cable(p,u,.29,.019,"rubber")
            tube("ink",u,(u[0]-.13,u[1]+.056,u[2]+.091),.042)
    cable((-2.36,3.31,8.75),(.371,4.989,8.32),.457,.027)
    cable((1.88,4.331,9.348),(.311,5.011,8.788),.362,.022,"oxide")
    # Directional VHF aerials and a loop DF antenna.
    for z in [-6.242,4.331]:
        tube("iron",(0,5.104,z),(0,5.396,z),.153,.083)
        tube("ink",(0,5.396,z),(.016,6.34,z+.231),.041,.013)
    cable((0,6.305,-6.011),(.016,6.318,4.554),.165,.008)
    tube("zinc",(0,5.213,-7.38),(0,5.437,-7.38),.19,.138)
    ring(0,5.624,-7.38,.278,.032,"iron")


def ramp():
    # The deck and ramp meet on one continuous hinge. Roller channels are
    # recessed, with a clear aisle from the sand up to the cockpit.
    box("iron",(0,DECK-.092,(NOSE+SILL)*.5),(4.512,.184,SILL-NOSE+.064),.016)
    for x in [-1.854,-.684,.684,1.854]:
        box("ink",(x,DECK+.009,-.333),(.181,.024,15.537),.004)
        for i in range(56):
            z=SILL-.23-i*.274
            tube("zinc",(x-.079,DECK-.013,z),(x+.079,DECK-.013,z),.045,n=8)
    for side in [-1,1]:
        for i in range(12):
            z=-7.11+i*1.267
            tube("zinc",(side*1.547,DECK,z),(side*1.547,DECK+.016,z),.117,n=12)
            tube("ink",(side*1.547,DECK+.016,z),(side*1.547,DECK+.019,z),.089,n=12)
    angle=atan2(DECK+.122,5.186)
    length=hypot(DECK+.122,5.186)
    with assembly((0,DECK,SILL),tilt=angle):
        box("zinc",(0,-.083,length*.5),(4.134,.166,length),.026)
        for side in [-1,1]:
            x=side*1.117
            box("iron",(x,.008,length*.5),(.951,.022,length-.073),.004)
            for i in range(29):
                box("frame",(x,.019,.121+i*.169),(.847,.043,.071),.008)
            box("ochre",(1.957*side,.006,length*.5),(.127,.039,length),.004)
            box("ink",(2.046*side,-.093,length*.5),(.194,.327,length),.024)
            for z in [.24,2.18,4.578]:
                tube("frame",(side*2.,.0,z),(side*2.,.149,z),.113)
        box("frame",(0,-.021,.152),(3.891,.117,.244),.014)
    for side in [-1,1]:
        a=(2.604*side,1.889,7.47)
        b=(2.019*side,.513,9.682)
        mid=tuple(.36*x+.64*y for x,y in zip(a,b))
        tube("zinc",a,b,.069)
        tube("ochre",a,mid,.126,.106,bevel=.012)
        for p in [a,b]:
            tube("ink",(p[0]-.134,p[1],p[2]),(p[0]+.134,p[1],p[2]),.161)
        cable((2.565*side,2.113,7.531),(side*2.002,.079,12.019),.338,.021,"iron")


def flight_deck():
    """The radome narrows under a forward-raked, six pane cockpit."""
    def shell(z,x,bottom,top,camber):
        # A flattened arch with the top open for the glasshouse.
        return [(x*.836,top,z),(x,top-camber,z),(x,.966*bottom+.28,z),
                (x*.719,bottom+.062,z),(.0,bottom,z),(-x*.719,bottom+.062,z),
                (-x,.966*bottom+.28,z),(-x,top-camber,z),(-x*.836,top,z)]
    belly=[(NOSE,2.782,-.258,1.518,.291),(-10.582,2.393,-.026,1.522,.223),
           (-12.852,1.96,.325,1.523,.26),(-14.788,1.34,.865,2.464,.311),(-15.476,.557,1.25,2.241,.253),(-15.691,.097,1.605,1.964,.146)]
    loft("zinc",[shell(*row) for row in belly],True)
    # Cabin sidewalls, glass and roof are separate volumes, allowing a real
    # view from the pilots' seats. No painted opaque windscreen.
    path=[(2.786,NOSE),(2.612,-10.336),(2.167,-12.174),(1.519,-13.262),(.0,-13.885)]
    upper=[(2.526,NOSE),(2.317,-10.152),(1.93,-11.628),(1.272,-12.331),(.0,-12.626)]
    sills=[2.718,2.629,2.541,2.529,2.58]
    for side in [-1,1]:
        def outline(j,v,inside=.0):
            x,z=path[j]
            u,w=upper[j]
            if v<0.:y=1.319
            else:y=sills[j]+(3.764-sills[j])*v
            k=max(v,.0)
            return ((x+(u-x)*k)*side*(1.-inside*.036),y,z+(w-z)*k+(.109*inside*j/4))
        def interpolate(a,b,t):
            return tuple(x+(y-x)*t for x,y in zip(a,b))
        for j in range(4):
            for mat,low,high in [("milk",-1.,.0),("pane",.0,1.)]:
                loft(mat,[[outline(q,low),outline(q,high),outline(q,high,1.),outline(q,low,1.)] for q in (j,j+1)])
            for k in (.0,1.):
                a,b=outline(j,k),outline(j+1,k)
                tube("ink",a,b,.081,bevel=.008)
                tube("zinc",(a[0],a[1]+.067,a[2]),(b[0],b[1]+.067,b[2]),.047)
            if j in (0,1,3):
                tube("iron",interpolate(outline(j,0.),outline(j+1,0.),.45),
                     interpolate(outline(j,1.),outline(j+1,1.),.45),.051)
            tube("ink",outline(j,0.),outline(j,1.),.089)
            tube("marine",interpolate(outline(j,-1.),outline(j,0.),.28),interpolate(outline(j+1,-1.),outline(j+1,0.),.28),.156)
            tube("ochre",interpolate(outline(j,-1.),outline(j,0.),.476),interpolate(outline(j+1,-1.),outline(j+1,0.),.476),.049)
        # Wipers are attached to the central post, bent against the glass.
        tube("ink",(.151*side,2.619,-13.88),(.859*side,2.962,-13.286),.024)
        tube("iron",(.87*side,2.765,-13.454),(.866*side,3.292,-12.884),.033)
    tube("iron",(.0,2.574,-13.869),(.0,3.781,-12.651),.084)
    roof=[]
    for j,(x,z) in enumerate(upper):
        w=max(.069,x)
        rise=[1.492,1.182,.853,.531,.133][j]
        roof.append([(w*cos(i*pi/24),3.728+rise*sin(i*pi/24),z) for i in range(25)])
    loft("milk",roof,True)
    for j in (1,2):
        pipe(roof[j],.03,"ink")
    radome=[]
    for z,w,h,y in [(-13.427,1.683,.646,1.863),(-14.319,1.423,.713,1.861),(-15.316,.918,.573,1.885),
                    (-15.831,.351,.283,1.872),(-15.924,.041,.048,1.821)]:
        radome.append([(w*cos(i*tau/28),y+h*sin(i*tau/28),z) for i in range(28)])
    loft("ink",radome,True)
    box("ink",(0,BRIDGE-.073,-10.971),(3.77,.146,4.441),.011)
    for j in range(5):
        y=DECK+(BRIDGE-DECK)*(j+1)/5
        z=-7.318-.33*j
        box("iron",(0,y-.075,z),(1.449,.15,.339),.006)
        box("ochre",(0,y-.006,z+.141),(1.441,.015,.046),.003)
    for side in (-1,1):
        box("jade",(1.347*side,1.058,-8.137),(1.249,.901,1.239),.054)
        box("jade",(side*1.677,2.796,-8.214),(1.883,2.689,.158),.024)
        box("ink",(side*.802,2.799,-8.138),(.092,2.653,.213),.022)
        tube("iron",(.716*side,1.611,-7.171),(.716*side,2.41,-8.977),.041)
        for z,y in [(-7.17,1.611),(-8.977,2.41)]:
            tube("zinc",(.716*side,y,z),(.716*side,y-.868,z),.034)
    box("jade",(0,4.422,-8.214),(3.414,.671,.161),.024)
    box("jade",(0,4.944,-8.206),(1.884,.377,.155),.012)
    # Fit the triangular wedges where the round pressure hull meets the canopy.
    for side in [-1,1]:
        for s in [-1,1]:
            rim=[(side*2.804*cos(j*pi/32),Y+2.804*sin(j*pi/32)) for j in range(-5,8)]
            panel("jade" if s==1 else "iron",[(side*1.84,1.082)]+rim+[(side*1.685,4.155)],NOSE+s*.06,.086)
