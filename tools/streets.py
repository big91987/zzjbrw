"""Street furniture, ground works and the two settlements' working yards."""

from math import cos, pi, sin, tau
from random import Random

from architecture import cable, drain, pipe, razor_wire, sandbags, transom, veranda
from mesh_parts import assembly, beam, box, panel, tube

rng = Random(18733)


def pavement(w,front,depth,n,mat="slab"):
    # These steps and storm gullies belong to the building, not to the ground grid.
    with assembly((0,0,front)):
        for i in range(n):
            x=(i-(n-1)/2)*w/n
            height=rng.uniform(.021,.049)
            box(mat,(x,height-.119,depth*.5),(w/n-.019,.238,depth),.015,roll=.005*sin(i*2.8))
            if abs(x)>w*.29 and i%3:
                box("chipped",(x,.012,depth+.139),(w/n-.022,.184,.241),.016,roll=.012*sin(4.239*i))
                if i%2:
                    box("hazard",(x,.113,depth+.15),(w/n-.153,.012,.151),0)
                for j in range(6):
                    box("spall",(x+.481*sin(j*1.64),.018,depth+.4+.151*sin(j*3.88)),(.041+.083*rng.random(),.096*rng.random()+.012,.177),0,yaw=rng.random()*pi,roll=.314*sin(j))
            if i%3==0:
                box("ink",(x,.009,depth+.466),(w/n-.12,.026,.316))
                for j in range(10):
                    xx=x+(j-4.5)*(w/n-.13)/10
                    box("iron",(xx,.027,depth+.48),(.037,.037,.344),0)
        for k in range(2):
            x=w*[-.432,.396][k]
            z=depth*.38
            tube("frame",(x,.018,z),(x,.057,z),.374,n=20)
            tube("iron",(x,.057,z),(x,.069,z),.306,n=20)
            for j in range(6):
                box("ink",(x,.071,z+(j-2.5)*.079),(.424,.009,.034),0)


def rim(x,y,z,r,mat="frame"):
    # Open wheel with a hollow hub, grease nipples and a toothed outer rim.
    with assembly((x,y,z)):
        tube("iron",(0,0,-.158),(0,0,.183),r*.328,n=14)
        for i in range(18):
            a,b=tau*i/18,tau*(i+1)/18
            beam(mat,(r*cos(a),r*sin(a)),(r*cos(b),r*sin(b)),.112*r,.194,0)
            if i%2==0:
                beam("frame",(0,0),(r*cos(a),r*sin(a)),.079*r,.083,0)
                tube("zinc",(.228*r*cos(a),.228*r*sin(a),.169),(.228*r*cos(a),.228*r*sin(a),.211),.028,n=6)
        tube(mat,(0,0,.199),(0,0,.248),.17*r,n=14)


def tread_wreck():
    # Reclaimed crawler hull. The empty turret ring exposes the cross members
    # while the chain on the damaged side runs off the idler and into the dirt.
    box("frame",(0,.993,0),(5.822,.469,1.843),.122)
    for x in [-2.261,-1.566,-.471,.391,1.376,2.337]:
        box("iron",(x,1.312,0),(.147,.274,2.223))
    for s in [-1,1]:
        for j in range(6):
            x=-2.341+j*.927
            y=.64+.041*cos(4.378*j)
            if s==1 and j==1:continue
            z=s*1.221
            for mat,r,d in [("rubber",.51,.18),("oxide",.438,.204),("iron",.371,.246),("frame",.201,.291)]:
                tube(mat,(x,y,z-.148*s),(x,y,z+d*s),r,n=20)
            for k in range(8):
                a=k*pi/4
                tube("zinc",(x+.28*cos(a),y+.28*sin(a),z+s*.213),(x+.28*cos(a),y+.28*sin(a),z+s*.266),.027,n=6)
        for j in range(22):
            x=-2.413+.231*j
            box("frame",(x,.084,1.291*s),(.204,.13,.676),0)
            if s==1 and x<-.61:continue
            y=1.189+.061*cos(x*2.671)
            box("rust",(x,y,s*1.291),(.208,.115,.669),0,roll=-.13*sin(2.671*x))
        for d in [-1,1]:
            if s==1 and d==-1: continue
            for j in range(8):
                a=pi*j/7
                box("frame",(d*(2.391+.557*sin(a)),.64+.556*cos(a),1.285*s),(.199,.125,.687),0,roll=-a*d)
        panel("oxide",[(-2.974,1.196),(2.977,1.172),(2.566,1.939),(-1.884,1.909)],.913*s,.115)
        for i in range(7):
            if s>0 and i in [1,2,3]: continue
            box("marine",(-2.453+i*.834,1.351,1.384*s),(.782,.464,.117),.017,tilt=-.309*s,roll=.17*sin(2.382*i))
    for k in range(24):
        a,b=k*pi/12,(k+1)*pi/12
        tube("frame",(.214+1.215*cos(a),1.954,1.174*sin(a)),(.214+1.215*cos(b),1.954,1.174*sin(b)),.101,n=9)
    box("oxide",(2.153,1.892,0),(1.481,.136,1.968))
    for i in range(9):
        box("ink",(1.719+.129*i,1.981,0),(.071,.066,1.536),0)
    for j in range(16):
        box("frame",(-.633-.168*j,max(.049,1.206-.194*j),1.296+.066*j),(.206,.109,.615),0,roll=.738 if j<6 else .057*sin(j))
    with assembly((-2.132,.042,2.192),yaw=.52,tilt=-.43):
        rim(0,.562,0,.581)
    pipe([(1.619,1.884,-.802),(1.768,2.764,-.863),(2.838,3.486,-.37)],.116,"rust")
    for d in [-1,1]:
        box("frame",(-2.347,1.586,d*.506),(1.547,.143,.929),.014,roll=.546)


def cookfire():
    # A stove in a municipal fire ring. The gaps face the thoroughfare.
    with assembly((0,0,-2.5)):
        tube("asphalt",(0,-.077,0),(0,.026,0),1.417,n=32)
        for i in range(16):
            a=i*pi/8
            if i in [2,6,10]:continue
            box("brick" if i%3 else "slate",(1.268*cos(a),.109,1.268*sin(a)),(.201,.206,.457),.023,yaw=-a+(.027*i)%0.045,roll=.042*sin(a*3))
        # A dismantled brake drum supports a small open wood fire.
        for i in range(16):
            a,b=tau*i/16,tau*(i+1)/16
            box("frame",(.467*cos(a),.227,.467*sin(a)),(.083,.429 if i%3 else .266,.192),yaw=-a)
            tube("iron",(.472*cos(a),.44,.472*sin(a)),(.472*cos(b),.44,.472*sin(b)),.026,n=8)
        for i in range(7):
            a=tau*i/7
            tube("timber",(.426*cos(a),.271,.426*sin(a)),(-.189*cos(a),.459,-.189*sin(a)),.083,.062,n=8)
            tube("redlight",(.351*cos(a),.383,.351*sin(a)),(.193*cos(a),.38,.193*sin(a)),.045,n=7)
        for x in [-.839,.84]:
            for z in [-.517,.521]:
                tube("iron",(x,.036,z),(x,2.173,0),.031,n=8)
        tube("iron",(-1.067,2.118,0),(1.072,2.118,0),.043,n=8)
        tube("ink",(0,2.145,0),(0,1.679,0),.019,n=8)
        for i in [-1,1]:
            tube("iron",(0,1.679,0),(i*.359,1.429,0),.022,n=6)
        tube("iron",(0,1.083,0),(0,1.426,0),.279,.389,n=24)
        tube("zinc",(0,1.429,0),(0,1.447,0),.408,n=24)
        tube("ink",(0,1.449,0),(0,1.492,0),.099,n=12)
        for i in range(10):
            z=.124*i-.643
            tube("timber",(.34,.111+.211*(i%2),z),(1.2,.122+.214*(i%2),z),.081,n=7)
        for x,z,angle in [(2.238,.24,-1.081),(-1.466,-1.219,.78)]:
            with assembly((x,0,z),yaw=angle):
                box("timber",(0,.468,0),(1.986,.13,.411))
                for dx in [-.75,.75]:
                    box("frame",(dx,.209,0),(.137,.424,.378))


def rail_shield(x,z,w,yaw,high=2.2):
    with assembly((x,0,z),yaw=yaw):
        for i in range(w):
            x=i*1.794
            box("chipped",(x,.375,0),(1.818,1.079,.499),.032)
            box("iron",(x-.78,high*.46,0),(.132,high+.371,.164))
            h=high-.212+.273*sin(i*4.399)
            box(["marine","roof","frame","roof","oxide"][i%5],(x,.51*h+.329,.053),(1.844,h,.126),.009,roll=.058*sin(i*1.399))
            for j in range(8):
                box("zinc" if i%7==0 else "frame",(x+(j-3.5)*.23,.5*h+.306,.127),(.047,h,.056),0)
        for y in [.577,high-.179]:
            box("frame",((w-1)*.897,y,-.091),(w*1.798,.112,.103),0)
        if high>2.428:
            with assembly(((w-1)*.897,high+.394,0)):
                razor_wire(w*1.767)


def street_hydrant(x,z,yaw):
    with assembly((x,0,z),yaw=yaw):
        for y,h,r,mat in [(0,.724,.147,"oxide"),(.08,.1,.204,"iron"),(.641,.119,.19,"frame"),(.753,.171,.148,"oxide"),(.893,.105,.061,"zinc")]:
            tube(mat,(0,y,0),(0,y+h,0),r,n=12)
        for d in [-1,1]:
            tube("oxide",(0,.488,0),(.319*d,.488,0),.096,n=10)
            tube("iron",(.247*d,.488,0),(.299*d,.488,0),.127,n=10)


def lado_streets():
    cookfire()
    for x,z,yaw in [(-13.36,-12.878,.3),(11.278,16.233,1.043),(-4.739,-31.472,0)]:
        street_hydrant(x,z,yaw)
    # Fences follow the alleys, not a perimeter painted onto the ground.
    for p in [(-26.27,-24.374,6,.17,1.76),(-5.36,-28.881,6,3.002,1.38),
              (6.81,-30.146,6,.016,2.08),(17.648,-29.817,6,-.691,2.979),
              (24.877,-18.51,6,.361,2.157),(-30.131,12.143,6,-.828,1.61),
              (32.267,5.051,6,-1.472,2.39),(24.21,29.319,6,2.748,1.19),
              (-12.716,33.383,5,2.941,1.371)]:
        rail_shield(*p)
    # South salvage row. Half of a tracked vehicle, flayed running gear, hoist and scrap.
    with assembly((-6.886,0,21.132),yaw=-2.742,tilt=-.011):
        tread_wreck()
    with assembly((-4.661,.161,17.911),yaw=.177,tilt=.074):
        rim(0,.476,0,.699,"oxide")
    for j in range(8):
        with assembly((-7.581+j*.541,.214+.13*(j%3),18.82+.65*sin(j)),yaw=j*.314,tilt=.261*j):
            box("frame",(0,0,0),(.822,.24,1.176),.029)
            box("chipped",(.181,0,0),(.121,.317,1.219))
    with assembly((25.25,-.005,-27.90),yaw=-.833):
        sandbags(6,3)


def winding_house():
    # South pithead. The municipal workshop buys its last coal by the sack.
    for side in [-1,1]:
        x=1.917*side
        for z in [-1.618,1.633]:
            box("cement",(x,.421,z),(.911,1.336,.927))
            tube("frame",(x,.847,z),(x*.488,12.16,z*.635),.186,n=8)
            for k in range(4):
                t=k/4
                top=(k+1)/4
                a=(x*(1-.512*t),.847+11.26*t,z*(1-.365*t))
                b=(x*(1-.512*top),.847+11.26*top,z*(1-.365*top))
                tube("iron",a,(b[0],b[1],-b[2]),.071,n=8)
                if k or z<0:
                    tube("rust",a,(-b[0],b[1],b[2]),.066,n=8)
                    if side==1:tube("frame",a,(-a[0],a[1],a[2]),.109,n=8)
        tube("frame",(x,0,-8.926),(x*.474,11.97,-.772),.237,n=10)
        for k in range(5):
            y=2.12+k*1.775
            z=-8.926+y*.671
            tube("iron",(x*(1-.043*y),y,z),(x*(1-.043*y),y-1.82,-1.634+.053*y),.066,n=8)
        box("frame",(x,2.443,0),(.406,4.918,.317))
    box("timber",(0,11.761,0),(5.031,.226,4.438))
    for z in [-2.013,2.016]:
        veranda(-2.466,2.466,11.884,z,"iron")
    for side in [-1,1]:
        with assembly((1.253*side,12.927,-.074),yaw=pi*.5):
            rim(0,0,0,1.846,"oxide")
        cable((1.253*side,14.797,-.088),(1.743*side,2.239,-10.171),.416,.057)
        tube("iron",(side*1.231,12.95,1.768),(side*1.231,.544,1.768),.047,n=8)
    tube("zinc",(-1.877,12.924,0),(1.879,12.924,0),.242,n=12)
    for x in [-1.626,1.627]:
        box("teal",(x,12.429,0),(.323,1.277,.873))
    # Leave the sill on the tram centreline clear for loaded skips.
    rail_shield(-7.762,4.329,3,.0,2.549)
    rail_shield(3.15,4.329,3,.0,2.549)


def pump_fan():
    # Narrow sheet-metal vanes, two broken tips and a curved brake lever.
    tube("rust",(0,0,-.327),(0,0,.209),.431,n=16)
    tube("hazard",(0,0,.201),(0,0,.516),.358,.178,n=16)
    for j in range(18):
        a=tau*j/18
        r=2.986 if j not in (2,15) else (1.643 if j==15 else 2.241)
        with assembly((0,0,0),roll=a):
            beam("frame",(.334,0),(r,0),.064,.069,0)
            with assembly((0,0,0),tilt=.331+.077*sin(j)):
                panel("milk" if j%6 else "oxide",[(1.022,.018),(r,-r*.078),(r-.156,r*.195),(1.065,.117)],0,.053)
                if j%6 and r>2.6:
                    panel("rust",[(r-.376,-r*.064),(r,-r*.076),(r-.16,r*.194),(r-.506,r*.179)],.032,.022)
            for r0 in [1.09,2.67]:
                tube("iron",(r0,0,-.16),(r0*cos(tau/18),r0*sin(tau/18),-.16),.034,n=7)


def pump_station():
    # Solar stills, sealed cistern and the railcar pump shelter in the lower town.
    for s in [-1,1]:
        for t in [-1,1]:
            x,z=s*1.855,t*1.855
            box("chipped",(x,.47,z),(.736,1.089,.763))
            tube("rust",(x,.83,z),(s*.412,10.673,t*.39),.131,n=8)
            for j in range(4):
                y=.788+j*2.48
                a=1.858-.363*j
                b=a-.363
                tube("iron",(a*s,y,a*t),(-b*s,y+2.477,b*t),.061,n=7)
                tube("iron",(a*s,y,a*t),(b*s,y+2.469,-b*t),.062,n=7)
    box("frame",(0,10.742,0),(1.386,.216,1.429))
    box("teal",(0,11.184,0),(1.195,.822,1.311))
    tube("iron",(0,11.272,.084),(0,11.272,1.509),.145,n=12)
    pipe([(0,11.321,-.28),(.357,11.594,-2.384),(.629,11.827,-4.121)],.104,"frame")
    with assembly((.487,11.471,-2.717),yaw=1.36):
        panel("oxide",[(0,.667),(1.997,.861),(2.178,-.843),(0,-.368)],0,.119)
    tube("iron",(0,11.107,0),(0,.581,0),.081)
    tube("sand",(0,0,0),(0,1.019,0),1.552,n=24)
    tube("jade",(0,.934,0),(0,1.216,0),1.627,n=24)
    for j in range(3):
        x=-.645+j*.796
        z=4.954
        tube("cement",(x,0,z),(x,.338,z),.415,n=14)
        tube("marine",(x,.271,z),(x,2.032,z),.355,n=16)
        pipe([(x,1.813,z),(x,2.663,z),(x,2.663,.664),(x,1.099,.664)],.053,"zinc")
        for y in [.48,1.905]:
            tube("iron",(x,y,z),(x,y+.077,z),.377,n=14)
    # Salvaged overhead pipe returning water to buckets at the communal tap.
    with assembly((1.427,0,-3.247)):
        # Hollow masonry trough with enamel tiles, sloping drip lip and a
        # strainer recessed below the waterline.
        box("slate",(0,.094,.32),(2.563,.368,1.165),.038)
        box("mosaic",(0,.276,.32),(2.339,.07,.909))
        for side in [-1,1]:
            box("sand",(1.194*side,.466,.32),(.187,.486,1.13),.027)
            box("chalk",(1.199*side,.752,.32),(.221,.097,1.17),.021)
            box("teal",(1.109*side,.501,.316),(.027,.433,.754))
            box("slate",(0,.46,.317+side*.474),(2.289,.496,.187),.019)
            box("teal",(0,.501,.317+side*.373),(2.207,.433,.029))
            for k in range(7):
                x=(k-3)*.312
                box("chalk" if k%3 else "jade",(x,.73,.317+side*.475),(.301,.094,.227),.013,tilt=side*.069)
            for k in range(14):
                box("jade" if k%2 else "sand",(-1.069+k*.164,.521,.318+side*.569),(.158,.067,.028),.005)
        tube("zinc",(-.871,.303,.392),(-.871,.328,.392),.118,n=18)
        for k in range(6):
            a=k*tau/6
            x=-.871+.077*sin(a)
            z=.392+.077*cos(a)
            tube("ink",(x,.325,z),(x,.332,z),.019,n=9)
        for x in [-.811,.084,.838]:
            pipe([(x,0,.851),(x,1.479,.851),(x,1.596,.678),(x,1.596,.451),(x,1.423,.39)],.061,"zinc")
            tube("brass",(x,1.546,.644),(x,1.637,.644),.098,.083,n=12)
            tube("ink",(x,1.628,.644),(x,1.721,.644),.035,n=10)
            tube("brass",(x,1.407,.39),(x,1.479,.39),.081,n=12)
            tube("rubber",(x,1.396,.39),(x,1.414,.39),.045,n=14)
            for k in range(12):
                a=k*tau/12
                b=(k+1)*tau/12
                u=(x+.151*sin(a),1.731,.644+.151*cos(a))
                v=(x+.151*sin(b),1.731,.644+.151*cos(b))
                tube("oxide",u,v,.022,n=7)
                if k%3==0:tube("oxide",u,(x,1.731,.644),.016,n=6)
            tube("brass",(x,1.698,.644),(x,1.763,.644),.051,n=6)
        # The salvaged 880 mm wheel seats on the shaft to the right of
        # the trough. Bolt holes on the flange remain exposed when it is dry.
        with assembly((-1.948,1.107,.424)):
            box("slate",(0,-.853,.351),(1.276,.632,1.086),.042)
            box("iron",(0,-.541,.335),(.974,.071,.945))
            for x in [-.376,.376]:
                box("frame",(x,-.239,.342),(.116,.634,.591))
            tube("jade",(0,0,.082),(0,0,.735),.496,.321,n=36)
            tube("iron",(0,0,-.012),(0,0,.123),.602,n=42,bevel=.019)
            tube("ink",(0,0,-.033),(0,0,-.007),.484,n=44)
            tube("zinc",(0,0,-.133),(0,0,.017),.071,n=16)
            for k in range(16):
                a=k*tau/16
                x=.531*cos(a)
                y=.531*sin(a)
                tube("zinc",(x,y,-.022),(x,y,.022),.052,n=12)
                tube("frame",(x,y,-.057),(x,y,.008),.034,n=6)
            pipe([(0,.014,.641),(0,.766,.641),(.144,.925,.641),(.611,.925,.641),
                  (.966,.806,.641),(1.114,.543,.641)],.094,"jade")
            tube("brass",(0,.627,.641),(0,.717,.641),.137,n=12)
            pipe([(-.418,.089,.422),(-.772,.089,.422),(-.902,-.043,.422),(-.902,-1.112,.422)],.097,"rust")
        for s in [-1,1]:
            box("timber",(s*1.31,1.472,.818),(.131,3.056,.138))
            box("plank",(s*1.319,2.841,.313),(.139,.133,2.441),tilt=-.174)
            pipe([(s*1.31,1.994,.79),(s*1.31,2.772,.033)],.052,"timber")
        box("roof",(0,2.991,.382),(3.246,.078,2.584),tilt=-.174)
        for x in [-1.42,0,1.42]:
            box("jade",(x,3.031,.388),(.046,.089,2.608),.005,tilt=-.174)
        box("jade",(0,2.766,-.918),(3.341,.136,.121))
        for i in range(7):
            box("sand" if i%2 else "jade",((i-3)*.466,2.689,-.918),(.45,.109,.097))
    with assembly((-5.281,0,1.747),yaw=pi/2):
        box("clay",(0,1.658,0),(7.834,3.53,4.116),.112)
        box("sand",(0,3.469,0),(8.224,.251,4.45))
        for x in [-2.711,2.711]:
            transom(x,1.826,2.139,1.677,1.618,3,"timber")
            box("timber",(x,2.744,2.423),(2.141,.161,1.053),tilt=.296)
        for s in [-1,1]:
            box("plank",(s*.579,1.228,2.111),(1.146,2.413,.153))
            box("teal",(s*.587,1.673,2.186),(1.041,.271,.073))
        for j in range(3):
            box("blue",(-2.417+j*2.391,4.156,.242),(2.281,.119,2.882),tilt=.249)
            for x in [-.761,.767]:
                box("iron",(-2.411+j*2.391+x,4.00,-.479),(.105,1.054,.094))
    cable((-6.483,3.509,.576),(-1.781,4.383,1.624),.673)
