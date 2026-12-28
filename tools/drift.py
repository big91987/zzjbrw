"""Nineteen metres under the town. A disused haulage level and emergency refuge."""
from math import cos, pi, sin, tau
from random import Random

from architecture import cable, facade, pipe, transom
from headworks import girder
from letterpress import frame, label, notice
from mesh_parts import assembly, beam, box, fabric, loft, panel, tube

rng=Random(67420)


def boulder(x,y,z,r,mat="shale"):
    # Overlapping shelves of fractured slate. A preferential fracture axis
    # runs through the whole deposit, including the debris on the floor.
    with assembly((x,y,z),yaw=rng.uniform(-1.63,1.63),tilt=rng.uniform(-.38,.56),roll=rng.uniform(-.53,.373)):
        n=rng.randrange(5,10)
        profile=[(r*cos(i*tau/n)*rng.uniform(.77,1.153),r*sin(i*tau/n)*rng.uniform(.622,1.31)) for i in range(n)]
        layers=[]
        for h,factor in [(-.53,.725),(-.049,1.),(.422,.861),(.673,.361)]:
            layers.append([(a*factor+r*h*.27, r*(h+rng.uniform(-.117,.116)), b*factor) for a,b in profile])
        loft(mat,layers,erosion=.041*r if r>.47 else 0.)


def excavation():
    # A gallery retaining its arches opens into a deep chamber after the
    # first fault. Loft each wall and soffit independently, with overlapped
    # margins so that a steep angle never reveals the outside of the mine.
    sections=[]
    for i in range(39):
        z=-4.17-1.33*i
        span=max(0.,min(1.,(-z-16.)/10.,(z+54.3)/7.2))
        left=-2.871-span*(8.79+1.036*sin(i*.8))
        right=2.912+span*(8.313+1.448*cos(i*.623))
        crown=3.909+span*(6.357+1.511*cos(i*.438))
        if -40.<z<-23.:
            # Cut a bench for the steel refuge and keep the inlet clear.
            left=min(left,-10.813)
            right=max(right,10.64)
        sections.append((z,left,right,crown))
    for side in [-1,1]:
        path=[]
        for z,a,b,h in sections:
            x=a if side<0 else b
            layers=[(x,-1.41,z)]
            for level in [0.,.21,.39,.51,.73,.892,1.]:
                inset=rng.uniform(-.31,.457)+.443*sin(.68*z+level*2.)+.789*max(0.,level-.56)
                layers.append((x+side*inset,h*level,z))
            layers.extend([(x+side*5.5,h+1.18,z),(x+side*5.5,-1.41,z)])
            path.append(layers)
        loft("shale",path,erosion=.318)
    cap=[]
    for z,a,b,h in sections:
        layers=[(a-1.901,h-.941,z)]
        for i in range(15):
            t=i/14
            layers.append((a+(b-a)*t,h-.92+1.26*sin(pi*t)+rng.uniform(-.42,.28),z))
        layers.extend([(b+1.926,h-1.036,z),(b+2.417,h+1.74,z),(a-2.477,h+1.74,z)])
        cap.append(layers)
    loft("shale",cap,erosion=.334)
    box("shale",(0,2.95,-53.443),(15.61,10.73,2.461))
    box("asphalt",(0,-.339,-27.647),(27.861,.656,47.337))
    box("asphalt",(0,-.341,-52.08),(11.3,.653,3.827))
    for z in [-5.67,-9.878,-14.015,-18.37,-22.464]:
        for s in [-1,1]:
            box("timber",(s*1.903,1.422,z),(.232,3.233,.267),.014,roll=s*.113)
            box("frame",(s*1.754,2.621,z),(.294,.666,.325),.005,roll=s*.113)
            beam("plank",(s*1.902,1.815),(s*.915,2.979),.173,.207,z)
            for y in [.22,1.19,2.098]:
                tube("iron",(s*(2.117-.124*y),y,z-.181),(s*(2.117-.124*y),y,z+.185),.044,n=6)
        box("timber",(0,2.981,z),(4.696,.231,.264))
        box("frame",(0,3.139,z),(4.528,.087,.417))
        for x in [-1.16,-.738,.646,1.412]:
            box("plank",(x,3.19,z-2.044),(.244,.103,4.348),.009,yaw=.043*sin(x*z))
        for x in [-1.51,-1.363,1.52]:
            cable((x,2.694,z),(x,2.688,z-4.18),rng.uniform(.144,.437),.026)
    # Pipes from the submerged headings. One has ruptured and kicks out
    # over the drain. Collars, straps and multi-bolt flanges show the scale.
    for x,y,r in [(-1.598,.723,.123),(-1.523,1.016,.075),(1.485,2.113,.078)]:
        tube("frame",(x,y,-4.673),(x,y,-21.58),r,n=16)
        for i in range(11):
            z=-5.793-i*1.473
            tube("rust" if i%3 else "teal",(x,y,z),(x,y,z-.108),r*1.343,n=12)
            box("iron",(x*1.104,y,z-.051),(.251,r*.887,.099))
    for j in range(6):
        z=-7.181-j*2.727
        box("iron",(-1.016,-.031,z),(.312,.076,2.658))
        for i in range(21):
            box("frame",(-1.016,.008,z+.124*i-1.218),(.319,.034,.039),0)
    for i in range(17):
        z=-27.53+rng.uniform(-18.11,3.11)
        side=1 if i%2 else -1
        base=rng.uniform(1.07,2.877)
        x=side*rng.uniform(8.686,10.731)
        if -39.-base < z < -23.+base:
            x=side*max(8.838+base*1.34,abs(x))
        boulder(x,rng.uniform(.042,.53),z,base)
    for i in range(92):
        s=1 if i%2 else -1
        z=rng.uniform(-45.,-24.74)
        x=s*rng.uniform(6.944,10.246)
        if x<0. and -39.11<z<-23.38:continue
        if x>0. and -33.<z<-24.07:continue
        boulder(x,rng.uniform(-.06,.32),z,rng.uniform(.18,1.271))
    # A fall on the far face has folded one production gantry into the waste.
    for i in range(83):
        z=rng.uniform(-51.,-44.717)
        boulder(rng.uniform(-6.723,6.772),max(.052,(-z-44.)*.519)+rng.uniform(-.368,.61),z,rng.uniform(.456,2.567))
    for i in range(239):
        x=rng.choice([-1,1])*rng.uniform(.849,6.32)
        z=rng.uniform(-46.,-5.43)
        if (z>-23.53 and abs(x)>1.8) or (-38.<z<-24. and x< -2.99):continue
        if x>1.596 and -37.031<z<-25.78:continue
        boulder(x,.0,z,rng.uniform(.042,.184),"spall" if i%6==0 else "shale")


def platform():
    # Brick collar overlaps the excavation. Interior floor is flush to within
    # two centimetres even where the tram passes the lift gate.
    box("slab",(0,-.118,-3.67),(7.876,.239,5.073))
    for s in [-1,1]:
        box("brick",(2.217*s,1.713,-3.993),(.462,3.631,5.386))
        for z in [-1.673,-3.819,-5.725]:
            girder(s*1.845,1.777,z,3.554)
        box("chipped",(s*1.784,1.574,-1.372),(1.324,3.692,.293))
        box("frame",(1.213*s,1.332,-1.424),(.124,2.647,.177))
        for i in range(6):
            box("hazard",(1.215*s,.263+.352*i,-1.536),(.127,.164,.032),roll=s*.413)
    for z in [-1.961,-5.09]:
        box("frame",(0,3.147,z),(4.786,.373,.296))
    box("chipped",(0,3.607,-4.293),(5.986,.619,5.967))
    box("iron",(0,2.837,-1.279),(2.612,.878,.246))
    for i in range(13):
        box("frame",((i-6)*.14,2.677,-1.456),(.064,.29,.151),roll=.124)
    for j in range(71):
        z=-1.47-.614*j
        box("timber",(.0,-.022,z),(1.47,.093,.167),.014,yaw=.026*sin(j*.418))
        for s in [-1,1]:
            box("frame",(.392*s,.031,z),(.193,.028,.145),0)
            tube("iron",(.475*s,.033,z),(.475*s,.069,z),.032,n=6)
    for s in [-1,1]:
        for j in range(8):
            z=-3.879-j*5.22
            box("frame",(.392*s,.041,z),(.124,.044,5.201),.005)
            box("zinc",(.392*s,.061,z),(.068,.026,5.197),.003)
        box("frame",(s*.392,.041,-44.091),(.124,.043,2.111),.003)
    # Booms and hoppers spanned the old loading bay.
    for z in [-24.321,-39.696]:
        for side in [-1,1]:
            x=5.573*side
            for sign in [-1,1]:
                girder(x,3.311,z+.46*sign,6.689)
            for i in range(5):
                tube("oxide",(x,i*1.231,z+.51),(x,(i+1)*1.231,z-.51),.071,n=8)
                tube("frame",(x,i*1.231,z-.51),(x,(i+1)*1.231,z+.51),.054,n=8)
            box("slab",(x,.387,z),(1.093,.871,1.964))
        for offset in [-.47,.47]:
            for h in [5.33,6.716]:
                box("frame",(0,h,z+offset),(14.688,.213,.149))
            for k in range(12):
                x=-7.187+1.191*k
                beam("oxide",(x,5.247),(x+1.205,6.827),.134,.092,z+offset)
                beam("iron",(x,6.821),(x+1.205,5.25),.094,.11,z+offset)
        for x in [-3.521,2.179,4.884]:
            cable((x,5.241,z),(x-.96,6.49,z+7.958),1.63,.027)
    # Load station hoist, motor pulley and the hanging hook.
    for x in [-4.74,1.616]:
        box("iron",(x,5.771,-31.988),(.141,.384,16.617))
        box("frame",(x,5.603,-31.988),(.512,.142,16.693))
        for y in [5.71,5.893]:
            cable((x-.416,y,-24.11),(x+.041,y,-39.75),1.736,.027,"ink")
    box("ochre",(-1.499,5.222,-29.618),(7.785,.59,1.076))
    box("teal",(-2.46,4.811,-29.618),(2.094,.71,1.176))
    for x in [-2.78,-2.24]:
        tube("ink",(x,4.647,-29.58),(x,2.683,-29.58),.028,n=8)
    tube("ochre",(-2.51,2.663,-29.416),(-2.51,2.663,-29.852),.346,n=14)
    hook=[(-2.506,2.461),(-2.554,2.112),(-2.746,1.881),(-2.531,1.683),(-2.312,1.733),(-2.22,1.991)]
    pipe([(x,y,-29.624) for x,y in hook],.059)
    for j in range(12):
        x=rng.uniform(-2.8,2.8)
        beam("frame",(x-1.87,rng.uniform(-.3,2.2)),(x+2.53,rng.uniform(1.,3.73)),.189,.168,-45.167+rng.uniform(-1,1))
    for z in [-3.917,-9.973,-18.223]:
        box("ink",(0,2.789,z),(.798,.139,.367))
        box("light",(0,2.697,z),(.621,.069,.214))
    for x,z in [(4.433,-23.518),(-1.877,-38.761)]:
        tube("iron",(x,5.64,z),(x,4.852,z),.039,n=8)
        tube("frame",(x,4.558,z),(x,4.907,z),.517,.139,n=16)
        tube("light",(x,4.531,z),(x,4.594,z),.468,n=20)
