"""Grey Valley. Jointed slate walls, a stranded strip-mining dragline and spoil."""

from math import sin, cos, pi, tau, atan2, hypot
from random import Random

from architecture import cable, drain, ladder, pipe, transom, veranda
from fittings import bolts, ring
from mesh_parts import assembly, box, beam, loft, panel, palette, plate, tube
from town_materials import save

palette(shale="827f71")
rand=Random(546175)


def joint(x,z,rx,rz,base,top,lean=.11,twist=.0,sides=8):
    """Shear planes distinguish angular blasting scars from the rounded desert beds."""
    with assembly((x,0,z),yaw=twist):
        height=top-base
        drift=rand.uniform(-.176,.137)
        profile=[]
        for i in range(sides):
            a=(i+rand.uniform(-.23,.21))*tau/sides
            profile.append((cos(a)*rand.uniform(.736,1.16),sin(a)*rand.uniform(.697,1.26)))
        sections=[]
        for h,scale in [(0,1.291),(.26,1.153),(.519,1.053),(.593,.962),(.632,1.),(.874,.926),(.947,.93),(1.,.631)]:
            ring3=[]
            for i,(u,v) in enumerate(profile):
                x=(u*scale+rand.uniform(-.053,.062))*rx+lean*h*height
                z=(v*scale+rand.uniform(-.048,.048))*rz+drift*h*height
                y=base+h*height+.154*x+.052*z+rand.uniform(-.043,.041)*height
                ring3.append((x,y,z))
            sections.append(ring3)
        loft("shale",sections,erosion=min(.579,rx*.093) if height>3 else 0.)


def strata(length,depth,height,base,rows):
    for i in range(rows):
        width=rand.uniform(.11,.218)*length
        count=round(length/width)
        for j in range(count):
            t=(j+.49)/count
            u=rand.uniform(-.37,.37)
            x=(t-.5)*length+u*width*.3
            z=depth*(.74*(i/(rows-1)-.5)+rand.uniform(-.098,.064))
            crown=height*(.47+.37*sin(t*pi)+.187*sin(8*t+u)+rand.uniform(-.123,.156))*(1.-.558*i/(rows-1))
            joint(x,z,width*rand.uniform(.516,.87),depth*.286,base,crown,
                  lean=rand.uniform(-.138,.216),twist=rand.uniform(-.39,.47))
    for i in range(34):
        x=rand.uniform(-length*.562,length*.57)
        z=rand.uniform(.38,.731)*depth
        r=rand.uniform(.336,1.936)
        joint(x,z,r,r*.59,base*.373,r*1.147,rand.uniform(-.596,.842),rand.random()*pi,sides=6)


def tracks():
    for s in [-1,1]:
        z=s*2.41
        # Track shoes follow two semicircles and the level runs between them.
        for side in [-1,1]:
            x0=side*3.718
            for y in [.067,2.21]:
                for i in range(8):
                    x=side*(i+.5)*.4647
                    box("frame",(x,y,z),(.443,.181,1.364),.032)
                    box("rust",(x,y+(.117 if y>1 else -.117),z),(.142,.087,1.389))
            for j in range(7):
                a=(j-3)*pi/7
                with assembly((x0+side*1.071*cos(a),1.139+1.071*sin(a),z),roll=a*side):
                    box("frame",(0,0,0),(.201,.473,1.347),.026)
                    box("rust",(side*.127,0,0),(.095,.147,1.421))
            for r,dep,col in [(1.024,.523,"iron"),(.827,.637,"frame"),(.552,.671,"ink"),(.329,.734,"oxide")]:
                tube(col,(x0,1.137,z-.492*s),(x0,1.137,z+dep*s),r,n=24,bevel=.024)
            bolts(x0,1.137,z+.714*s,.223,9,.042,.067*s)
        for i in range(6):
            x=(i-2.5)*1.07
            tube("iron",(x,.704,z-.552),(x,.704,z+.552),.527,n=18)
            tube("rust",(x,.724,z+.568*s),(x,.724,z+.627*s),.289,n=14)
        box("frame",(0,1.496,z),(6.859,.783,1.164),.124)
    box("iron",(0,1.592,0),(5.939,1.158,4.673),.106)
    for r,y,col in [(2.876,2.231,"frame"),(2.68,2.474,"iron"),(2.84,2.684,"oxide")]:
        tube(col,(0,y,0),(0,y+.239,0),r,n=36)


def boom():
    # Twin tapering lattice sections, a block and tackle at the tip and
    # slack drag chains leading to a half-submerged open bucket.
    foot=(3.731,4.017)
    tip=(23.054,19.492)
    span=hypot(tip[0]-foot[0],tip[1]-foot[1])
    with assembly((foot[0],foot[1],0),roll=atan2(tip[1]-foot[1],tip[0]-foot[0])):
        for s in [-1,1]:
            for j in [-1,1]:
                beam("hazard",(0,j*.81),(span,j*.534),.152,.16,s*.823)
            for i in range(13):
                x1=i*span/13
                x2=(i+1)*span/13
                h=.81-.276*i/13
                flip=(-1)**i
                beam("rust" if i%4 else "oxide",(x1,flip*h),(x2,-flip*(h-.021)),.097,.086,.819*s)
                tube("frame",(x1,h*s,.824*flip),(x2,(h-.021)*s,-.824*flip),.061,n=8)
                if i%3==1:
                    box("oxide",(x1,0,s*.836),(.168,h*2.04,.154))
                    box("frame",(x1,h*s,0),(.142,.174,1.73))
        for x in [0,span]:
            tube("frame",(x,0,-1.063),(x,0,1.063),.579,n=24)
            for d in [-1,1]:
                tube("iron",(x,0,1.049*d),(x,0,1.181*d),.361,n=24)
    for s in [-1,1]:
        beam("oxide",(-4.286,4.14),(-2.091,11.4),.299,.274,s*1.774)
        beam("rust",(-2.091,11.4),(1.968,5.348),.332,.298,s*1.774)
        for j in range(2):
            cable((-2.103,11.461+j*.119,s*1.79),(tip[0],tip[1]+j*.161,s*.834),.336,.053,"ink")
        cable((1.73,5.91,s*1.133),(tip[0]-.24,tip[1]+.511,s*.52),.342,.062,"ink")
        tube("ink",(tip[0]+.531,tip[1],s*.541),(23.433,3.662,s*.379),.054,n=8)
        cable((3.97,3.918,s*.513),(20.785,-.814,s*1.28),1.164,.073,"iron")
    tube("frame",(-2.067,11.466,-2.047),(-2.067,11.466,2.047),.421,n=24)
    with assembly((22.469,-.836,0),roll=.051):
        for s in [-1,1]:
            panel("oxide",[(-1.834,0),(2.174,0),(2.32,1.974),(1.038,2.562),(-1.274,1.478)],s*1.538,.213)
            for x in [-1.111,1.742]:
                tube("frame",(x,1.364,1.533*s),(.866,4.331,.482*s),.114,n=10)
        box("frame",(.319,0,0),(4.346,.271,3.217))
        box("rust",(2.112,.966,0),(.249,1.924,3.141))
        for j in range(7):
            tube("iron",(-1.859,.044,(j-3)*.451),(-2.714,-.041,(j-3)*.451),.162,.031,n=7)
        tube("iron",(.857,4.487,-.664),(.857,4.487,.664),.281,n=16)


def excavator():
    tracks()
    with assembly((0,0,0),yaw=-.261):
        plate("iron",[(2.784,6.263,-4.038,4.022,1.07),(3.461,6.261,-4.119,4.033,1.073)],.077)
        box("frame",(-2.381,4.693,0),(7.311,2.813,6.549),.282)
        box("hazard",(-2.417,6.141,0),(7.436,.407,6.668),.123)
        for s in [-1,1]:
            for x in [-4.926,-2.756,-.577]:
                box("oxide",(x,4.846,s*3.323),(1.969,2.181,.127),.043)
                for k in range(6):
                    box("ink",(x,5.49-k*.164,s*3.394),(1.741,.096,.09),tilt=s*.28)
            veranda(-5.416,5.312,3.464,s*3.917,"hazard",1.083)
            pipe([(-2.741,6.212,s*2.31),(-2.741,7.923,s*2.31),(-3.219,8.447,s*2.31)],.227,"iron")
        with assembly((5.977,3.547,2.373),yaw=pi*.5):
            box("oxide",(0,.572,-1.841),(2.461,1.184,3.616),.079)
            for side in [-1,1]:
                with assembly((side*1.224,2.227,-1.839),yaw=side*pi*.5):
                    transom(0,0,0,3.682,2.173,4,"hazard","glass")
            transom(0,2.237,.0,2.433,2.231,3,"hazard","glass")
            box("frame",(0,3.456,-1.741),(2.858,.287,4.303))
            for k in [-1,1]:
                tube("zinc",(k*.853,.752,0),(k*.853,.752,.171),.242,n=20)
                tube("glasslit",(k*.853,.752,.173),(k*.853,.752,.238),.147,n=16)
        with assembly((-4.617,.522,4.062)):
            ladder(3.836,.637,"frame")
        boom()


strata(37.,16.,13.4,-7.27,3)
save("ironstone")
strata(29.65,13.,9.6,-8.43,4)
save("blasting_scar")
strata(54.73,22.,17.6,-8.6,3)
save("deep_wall")
excavator()
save("dragline")
