"""A failed southbound water convoy. Metric, Y up, tractor nose towards +X."""

from math import cos, pi, sin, tau
from random import Random

from architecture import cable, pipe
from mesh_parts import assembly, beam, box, fabric, loft, panel, tube

rng=Random(381726)


def heavy_wheel(x,y,z,side,loose=False):
    with assembly((x,y,z),yaw=pi if side<0 else 0,tilt=.911 if loose else 0):
        sections=[]
        for d,r in [(-.172,.397),(-.142,.541),(-.102,.585),(.104,.585),(.148,.531),(.182,.39)]:
            sections.append([(r*cos(i*tau/28),r*sin(i*tau/28),d) for i in range(28)])
        loft("rubber",sections,smooth=True)
        for m,r,a,b in [("ink",.371,.162,.193),("rust",.34,.194,.237),("frame",.27,.211,.241),("iron",.138,.239,.279),("rust",.087,.27,.334)]:
            tube(m,(0,0,a),(0,0,b),r,n=24,bevel=.004)
        for i in range(10):
            a=i*tau/10
            tube("ink",(.214*cos(a),.214*sin(a),.234),(.214*cos(a),.214*sin(a),.246),.037,n=9)
            tube("zinc",(.11*cos(a),.11*sin(a),.277),(.11*cos(a),.11*sin(a),.309),.016,n=6)
        for i in range(24):
            a=i*tau/24
            with assembly((.573*cos(a),.573*sin(a),0),roll=a):
                for s in [-1,1]:
                    box("rubber",(0,0,.068*s),(.046,.102,.177),0,tilt=-s*.374)


def undercarriage(axles,start,end,dropout=None):
    for side in [-1,1]:
        for y in [.685,.907]:
            box("frame",(.5*(start+end),y,.465*side),(end-start,.066,.213))
        box("iron",(.5*(start+end),.803,.465*side),(end-start,.201,.071))
    for x in axles:
        tube("iron",(x,.562,-1.105),(x,.562,1.105),.093,n=12)
        for s in [-1,1]:
            if (x,s)!=dropout:
                heavy_wheel(x,.582,s*1.039,s)
            for k in range(4):
                box("ink",(x,.405+k*.028,s*.637),(1.12+.061*k,.024,.097),0)
        tube("ink",(x-.181,.569,0),(x+.175,.569,0),.24,n=10)
    box("iron",(end-.073,.846,0),(.138,.173,1.719))


def cab():
    undercarriage([-2.51,-1.18,2.551],-3.217,3.789,(-2.51,-1))
    box("marine",(.589,1.263,0),(2.308,.833,2.278),.108)
    box("oxide",(-.494,2.026,0),(.163,2.121,2.187),.061)
    box("marine",(.294,3.006,0),(1.872,.196,2.337),.088,roll=-.034)
    box("frame",(.294,3.122,0),(1.917,.078,2.378),.027,roll=-.034)
    for side in [-1,1]:
        s=side
        for j in range(3):
            box("timber",(s*.021-.037*j,1.765+.116*j,s*.628),(.691,.14,.661),.028)
        box("ink",(-.207,2.008,s*.579),(.191,.877,.707),.078,roll=.164)
        # One driver's door hangs open, complete with inner seal and mirror.
        with assembly((1.224,0,1.112*s),yaw=1.18 if s==1 else -.076):
            box("marine",(-.852,1.609,0),(1.563,.829,.11),.029)
            box("milk",(-.855,1.904,.064*s),(1.544,.162,.024))
            box("teal",(-.843,1.481,.063*s),(1.39,.401,.033),.019)
            box("ink",(-1.451,1.831,.115*s),(.219,.058,.069))
            beam("frame",(-1.588,1.911),(-1.588,2.997),.077,.099,0)
            beam("frame",(-.097,1.964),(-.356,2.931),.083,.104,0)
            beam("marine",(-1.6,2.912),(-.331,2.913),.086,.13,0)
            if s<0:
                panel("glass",[(-1.56,1.943),(-.135,1.947),(-.348,2.889),(-1.556,2.898)],0,.033)
            pipe([(-.239,1.88,.056*s),(-.18,2.212,.492*s),(-.403,2.669,.498*s),(-.463,2.658,.064*s)],.024,"iron")
            box("frame",(-.241,2.432,.479*s),(.137,.341,.198),.043,roll=.33)
            box("zinc",(-.321,2.439,.487*s),(.031,.299,.142),.014,roll=.198)
        # Steel entry steps, fuel tanks and heat shields.
        for j in range(3):
            box("zinc",(.359,.551+j*.287,(1.206-j*.103)*s),(1.344,.083,.232))
        for dx in [-.177,.931]:
            box("frame",(dx,.847,1.086*s),(.069,.747,.109),.012,tilt=-s*.357)
        tube("teal",(-.784,.721,.736*s),(.724,.721,.736*s),.354,n=18,bevel=.023)
        for xx in [-.622,.533]:
            tube("frame",(xx,.721,.736*s),(xx+.074,.721,.736*s),.363,n=20)
        for y in [.998,1.774,2.877]:
            box("frame",(-.709,y,s*.916),(.322,.105,.086))
        pipe([(-.618,.672,.766*s),(-.83,1.,.929*s),(-.866,3.284,.925*s),(-1.009,3.465,.929*s)],.093,"iron")
        tube("rust",(-.847,1.151,.925*s),(-.857,2.671,.925*s),.162,n=14)
        for j in range(17):
            tube("iron",(-.855,1.263+.074*j,.923*s),(-.855,1.295+.074*j,.923*s),.167,n=12)
    for z in [-1.026,.026,1.026]:
        beam("marine",(1.241,2.039),(.978,2.956),.118,.109,z)
    for s in [-1,1]:
        box("glass",(1.105,2.499,.518*s),(.036,.882,.915),.008,roll=.28)
        tube("ink",(1.242,2.109,.778*s),(1.172,2.317,.218*s),.017,n=7)
        for j in range(3):
            box("iron",(.995,2.551,.349*s+j*.061),(.182,.041,.053),.005)
    # Bonnet and slatted radiator, deliberately buckled at the right corner.
    with assembly((1.426,1.514,0),roll=-.063):
        box("marine",(1.167,.079,0),(2.21,.863,1.461),.111)
        box("teal",(1.227,.489,0),(2.158,.118,1.449),.058)
        box("zinc",(1.29,.539,0),(2.159,.054,.123))
        for s in [-1,1]:
            box("milk",(1.112,.178,.736*s),(2.142,.128,.029),.009)
            for i in range(11):
                box("ink",(.681+i*.098,-.003,.741*s),(.047,.232,.037),.006,roll=-.262)
            box("marine",(1.137,-.211,.982*s),(1.251,.151,.589),.018)
            for d in [-1,1]:
                beam("frame",(1.137+d*.567,-.207),(1.137+d*.966,-.538),.131,.634,.972*s)
            box("oxidized",(1.932,-.147,.909*s),(.415,.428,.582),.059)
            tube("iron",(2.137,-.126,.993*s),(2.221,-.125,.993*s),.187,n=18)
            tube("milk" if s==1 else "ink",(2.217,-.124,.993*s),(2.244,-.124,.993*s),.151,n=20)
        box("ink",(2.286,-.012,0),(.088,1.044,1.238),.032)
        for j in range(13):
            z=.093*(j-6)
            box("zinc",(2.361,-.017,z),(.062,1.016,.032),.004,tilt=sin(j*2.49)*.031)
        for z in [-.601,.601]:
            box("frame",(2.361,-.013,z),(.109,1.088,.117))
        box("iron",(2.316,-.649,0),(.241,.344,2.491),.037,yaw=.043)
        for z in [-.662,.688]:
            tube("frame",(2.388,-.616,z),(2.547,-.617,z),.092)
    for i in range(5):
        box("hazard",(1.011,3.149,(i-2)*.469),(.212,.129,.107),.029)
    tube("iron",(1.004,1.627,.559),(.523,2.186,.559),.045)
    for k in range(16):
        a,b=tau*k/16,tau*(k+1)/16
        tube("ink",(.552+.136*cos(a),2.213+.119*cos(a),.566+.195*sin(a)),(.552+.136*cos(b),2.213+.119*cos(b),.566+.195*sin(b)),.023,n=6)
    tube("frame",(-2.071,.91,0),(-2.071,1.124,0),.741,n=20)


def tanker():
    # Off-axis safety cage, pressed end caps, saddle straps and broken coupling.
    with assembly((.27,-.069,0),tilt=.057,roll=-.035):
        cab()
    with assembly((-2.124,-.103,0),yaw=-.475,tilt=.223,roll=.054):
        undercarriage([-8.37,-7.07,-5.755],-9.39,.13,(-8.37,1))
        sections=[]
        for x,r in [(-9.753,.17),(-9.696,.53),(-9.551,.799),(-9.39,.988),(-9.19,1.),
                    (-.366,1.),(-.158,.978),(.013,.83),(.176,.566),(.245,.091)]:
            sections.append([(x,2.302+1.036*r*cos(a*tau/36),1.178*r*sin(a*tau/36)) for a in range(36)])
        loft("milk",sections,True)
        for i in range(6):
            x=-9.16+i*1.732
            bands=[]
            for dx in [-.063,.063]:
                bands.append([(x+dx,2.302+1.058*cos(a*tau/36),1.195*sin(a*tau/36)) for a in range(36)])
            loft("frame",bands,True)
            for s in [-1,1]:
                box("iron",(x,1.24,s*.645),(.169,.626,.317),.019,tilt=-s*.082)
        for side in [-1,1]:
            s=side
            box("marine",(-4.657,2.276,1.17*s),(8.953,.348,.041),.01)
            for y in [2.039,2.535]:
                box("oxide",(-4.667,y,1.149*s),(8.956,.051,.068))
            pipe([(-9.313,1.197,1.13*s),(-8.86,1.341,1.16*s),(-1.117,1.366,1.154*s),(-.79,1.692,.962*s)],.063,"rust")
            for j in range(3):
                box("frame",(-1.383-j*.423,1.533,1.201*s),(.22,.193,.197),.023)
                tube("iron",(-1.391-j*.423,1.558,1.304*s),(-1.391-j*.423,1.556,1.392*s),.078)
            for j in range(7):
                x=-9.011+j*1.379
                top=4.102-.452*sin(j*.69)**6
                tube("rust",(x,3.176,.457*s),(x,top,.486*s),.028,n=8)
                if j<6:
                    tube("rust",(x,top,.486*s),(x+1.379,4.102-.452*sin((j+1)*.69)**6,.486*s),.041,n=8)
            for xx in [-6.42,-8.718]:
                box("frame",(xx,1.013,.921*s),(.153,.378,.377))
        for x in [-7.83,-5.928,-3.337,-1.497]:
            tube("marine",(x,3.28,0),(x,3.488,0),.358,n=24)
            tube("iron",(x,3.481,0),(x,3.571,0),.397,n=24)
            for i in range(6):
                tube("rust",(x+.33*cos(i*pi/3),3.552,.33*sin(i*pi/3)),(x+.33*cos(i*pi/3),3.621,.33*sin(i*pi/3)),.027,n=6)
        box("rust",(-4.822,3.281,0),(9.562,.126,1.047))
        for s in [-1,1]:
            tube("ink",(-9.899,.513,.319*s),(-9.898,3.561,.319*s),.033,n=8)
            for j in range(3):
                box("frame",(-9.644,1.21+j*.807,.319*s),(.563,.069,.076))
        for j in range(10):
            tube("zinc",(-9.921,.59+.299*j,-.317),(-9.921,.59+.299*j,.317),.021,n=8)
        for j in range(8):
            a,b=j*tau/8,(j+1)*tau/8
            tube("stripe",(-9.875,2.21+.18*sin(a),.763+.18*cos(a)),(-9.875,2.21+.18*sin(b),.763+.18*cos(b)),.026,n=7)
        tube("rust",(-9.891,2.21,.763),(-9.311,2.21,.763),.063)
        cable((-.32,1.489,.756),(.933,.948,1.37),.534,.054,"rubber")
        cable((-2.613,1.354,1.377),(-2.14,.319,2.461),.442,.073,"rubber")
    # Salvage picks, the torn-off drive wheel and a bundle of hose.
    with assembly((-4.354,-.047,2.839),yaw=.414,tilt=-.274):
        heavy_wheel(0,.262,0,1,True)
    for j in range(4):
        x,z=rng.uniform(-6.14,-2.68),rng.uniform(1.72,3.964)
        box("frame",(x,.011,z),(.618,.041,.228),.005,roll=rng.uniform(-.22,.22),yaw=rng.uniform(0,3.14))
    for i in range(27):
        def hose(j):
            a=j*.292
            return (-1.776-.649*cos(a)+a*.457,.054+.013*cos(a*.6),1.94+.359*sin(a)+a*.359)
        tube("ink",hose(i),hose(i+1),.071,n=8)


def crate():
    box("moss",(0,.224,0),(1.118,.439,.546),.029)
    for z in [-.279,.279]:
        for j in range(3):
            box("timber",(0,.084+.134*j,z),(1.086,.128,.034),.006)
        box("moss",(0,.209,z*1.08),(.274,.097,.018))
    for x in [-.407,.407]:
        box("frame",(x,.23,0),(.105,.471,.633),.016)
        box("rust",(x,.349,.326),(.065,.137,.019))
    for j in range(3):
        box("timber",(0,.44,(j-1)*.189),(1.095,.044,.184),.006)


def torn_trailer():
    # The floor and side boards end in sheared ribs. The road wheels and
    # ammunition boxes in the sand are all that remains of the carrier.
    with assembly((.839,-.231,0),yaw=-.116,roll=-.276,tilt=.427):
        undercarriage([-.871,.482],-1.854,2.017,(.482,1))
        for s in [-1,1]:
            beam("frame",(1.693,.841),(3.78,1.719+s*.499),.24,.221,s*.512)
            for j in range(6):
                x=-1.78+.652*j
                box("moss",(x,1.581,s*1.168),(.096,1.156,.104),.008,roll=-.196 if j>3 else 0.)
            for i in range(5):
                if s==1 and i>2:continue
                xx=1.971+rng.uniform(-.694,.518)
                y=1.18+i*.192
                panel("timber",[(-1.858,y-.086),(xx-.193,y-.086),(xx+.172,y+.009),(xx-.473,y+.086),(-1.858,y+.086)],1.094*s,.136)
            for j in range(4):
                box("iron",(-1.869,1.12+j*.17,.637*s),(.157,.14,1.253))
        for i in range(12):
            box("timber",(.107,.991,(i-5.5)*.187),(4.09+.15*sin(i*8.65),.099,.181))
        for x in [-1.012,.14]:
            for i in range(2):
                with assembly((x,1.046,-.733+i*.641)):
                    crate()
        # Torn hoops are still fastened to the two remaining upright ribs.
        pipe([(-1.788,1.936,-1.21),(-1.874,3.027,-1.194),(-1.787,3.264,-.877),(-1.771,3.336,.679),(-1.616,3.108,1.091),(-1.755,1.982,1.143)],.063)
        pipe([(-.476,1.816,-1.171),(-.546,2.936,-1.187),(-.593,3.257,-.873),(-.407,3.494,.421)],.059)
        def torn(u,v):
            return (-1.833+u*(1.154+.191*sin(v*16.))
                    ,3.307-1.821*max(0,v*1.58-.629)+.091*sin(5.37*u)*v, -.179-1.117*min(1.,v*2.77)+.091*sin(u*24.162+.79*v))
        fabric("moss",22,19,torn)
        for j in range(3):
            zz=.153+j*.157
            tube("rust",(-1.867,1.622,zz),(-1.674,2.461-j*.24,zz),.042,n=7)
    for x,z,yaw in [(-1.668,2.628,.172),(-.09,2.09,-.781),(1.607,3.42,-.1),(3.186,-2.149,1.1)]:
        with assembly((x,-.061,z),yaw=yaw,roll=rng.uniform(-.07,.07)):
            crate()
    for j in range(21):
        x=rng.uniform(-2.875,4.63)
        z=rng.uniform(-3.441,3.92)
        box("frame" if j%3==1 else "timber",(x,.016,z),(rng.uniform(.369,1.137),.071,.129),yaw=3.363*rng.random(),tilt=.047*j,roll=-.047*rng.random())
    for j in range(13):
        x,z=rng.uniform(-3.68,-2.11),rng.uniform(1.726,3.191)
        with assembly((x,.056,z),yaw=.477*j):
            tube("gold",(-.311,0,0),(.063,0,0),.072,.066,n=12)
            tube("iron",(.059,0,0),(.236,0,0),.066,.01,n=12)
