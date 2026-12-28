"""Built-in joinery, service pipes and other components shared by the settlements."""

from itertools import pairwise
from math import cos, pi, sin

from mesh_parts import assembly, beam, box, panel, tube


def pipe(nodes, r, mat="frame"):
    for a,b in pairwise(nodes):
        tube(mat,a,b,r,n=10)
    for a,b,c in zip(nodes, nodes[1:], nodes[2:]):
        for p in [a,c]:
            tube(mat,b,tuple(.8*v+.2*u for u,v in zip(p,b)),r*1.15,n=10)


def cable(a,b,dip,r=.018,mat="ink"):
    def knot(t):
        return (a[0]*(1-t)+b[0]*t,a[1]*(1-t)+b[1]*t-4*dip*t*(1-t),a[2]*(1-t)+b[2]*t)
    for j in range(12):
        tube(mat,knot(j/12),knot((j+1)/12),r,n=6)


def transom(x, y, z, w, h, n=3, trim="timber", pane="glass"):
    """A complete inset window. Position at the opening's centre on the exterior face."""
    with assembly((x,y,z)):
        if pane:
            box(pane,(0,0,-.058),(w-.035,h-.055,.024),0)
        for s in [-1,1]:
            box(trim,(s*(w*.5-.033),0,0),(.074,h,.178),.005)
            box(trim,(0,s*(h*.5-.035),0),(w,.074,.18),.005)
            box(trim,(s*(w*.5+.033),0,.061),(.068,h+.115,.056),.004)
        for i in range(1,n):
            box(trim,(w*(i/n-.5),0,-.01),(.037,h,.072),0)
        box(trim,(0,.197*h,.01),(w,.046,.109),0)
        box("zinc",(0,-h*.5-.02,.1),(w+.21,.062,.306),.004,tilt=.082)


def facade(length, height, material, openings, thickness=.31):
    """Full wall with true openings. XY origin at bottom centre, outer face at Z=0."""
    def part(x1,x2,y0,y1):
        if x2>x1+.0001 and y1>y0+.0001:
            box(material,((x1+x2)*.5,(y0+y1)*.5,-thickness*.5),(x2-x1,y1-y0,thickness),.004)
    edge=-.5*length
    for x,w,bottom,top in sorted(openings):
        assert x-w*.5>=edge-.001 and top<=height+.001
        part(edge,x-w*.5,0,height)
        part(x-w*.5,x+w*.5,0,bottom)
        part(x-w*.5,x+w*.5,top,height)
        edge=x+w*.5
    assert edge<=length*.5+.001
    part(edge,length*.5,0,height)


def shutter(x, y, z, w, h, color, angle=0):
    with assembly((x,y,z),yaw=angle):
        box(color,(0,0,0),(w,h,.051))
        for s in [-1,1]:
            box("iron",(s*(w*.5-.029),0,.047),(.058,h,.047),0)
        for k in range(12):
            box(color,(0,(k-5.5)*(h-.09)/12,.057),(w-.113,(h-.074)/13,.06),0,tilt=.37)
        for h0 in [-.38,.38]:
            box("iron",(0,h*h0,.094),(w+.075,.067,.028),0)


def drain(x,top,z,mat="zinc",foot=.08):
    pipe([(x,top,z+.26),(x,top-.18,z+.26),(x,top-.49,z),
          (x,foot+.41,z),(x,foot+.19,z+.165),(x,foot+.121,z+.36)],.083,mat)
    for i in range(round((top-foot)/1.72)):
        y=foot+.45+i*1.72
        tube("frame",(x,y,z),(x,y+.091,z),.106,n=10)
        box("iron",(x,y+.043,z-.11),(.079,.064,.249),0)


def veranda(x0,x1,y,z,material="iron",h=1.01,spacing=1.57):
    n=max(1,round(abs(x1-x0)/spacing))
    for i in range(n+1):
        box(material,(x0+(x1-x0)*i/n,y+h*.5,z),(.082,h,.082),.004)
    for j in range(1,n*6):
        if j%6:
            box(material,(x0+(x1-x0)*j/(n*6),y+h*.5,z),(.029,h-.16,.029),0)
    for p in [h*.141,h*.854,h]:
        box(material,((x0+x1)*.5,y+p,z),(abs(x1-x0)+.102,.052,.092),.004)


def steps(run,rise,w,count,mat="timber"):
    """Exterior stairs, going up along local forward (+X)."""
    for i in range(count):
        x=(i+.5)*run/count
        y=(i+1)*rise/count
        box(mat,(x,y-.032,0),(run/count+.018,.064,w),.004)
        box("frame",(x-run/count*.42,y-.108,0),(.04,rise/count-.03,w-.073),0)
    for s in [-1,1]:
        z=s*(w/2-.055)
        beam("iron",(0,-.122),(run,rise-.125),.201,.097,z)
        beam(mat,(0,.98),(run,rise+.98),.072,.072,z)
        beam("iron",(0,.42),(run,rise+.42),.037,.039,z)
        for i in range(0,count+1,4):
            box("iron",(run*i/count,rise*i/count+.442,z),(.061,1.188,.061),0)


def air_conditioner(x,y,z):
    with assembly((x,y,z)):
        for dx in [-.412,.412]:
            box("iron",(dx,-.371,.267),(.062,.061,.623))
            tube("iron",(dx,-.366,.45),(dx,-.748,0),.021,n=6)
        box("milk",(0,0,.224),(1.183,.703,.423),.04)
        tube("ink",(-.161,0,.439),(-.161,0,.454),.29,n=24)
        for i in range(6):
            a=i*pi/3
            box("zinc",(-.161+.14*cos(a),.14*sin(a),.462),(.18,.084,.023),0,roll=a+.21)
        for k in range(12):
            box("zinc",(-.161,(k-5.5)*.052,.482),(.64,.012,.02),0)
            box("ink",(.365,(k-5.5)*.029+.089,.44),(.23,.011,.014),0)
        pipe([(.574,-.14,.169),(.691,-.19,.169),(.714,-.63,.169),(.879,-.88,.166),(.895,-.93,-.07)],.026,"rubber")


def ladder(height,w=.64,mat="iron"):
    for s in [-1,1]:
        x=s*w*.5
        tube(mat,(x,.16,.316),(x,height+.99,.316),.038,n=8)
        for j in range(1,round(height/1.6)+1):
            box(mat,(x,j*1.6-.39,.146),(.05,.078,.383))
        pipe([(x,height+.99,.316),(x,height+1.08,.215),(x,height+1.08,-.116),(x,height+.89,-.211),(x,height,-.211)],.036,mat)
    for j in range(int(height/.285)):
        tube("zinc",(-w*.5,.26+.285*j,.316),(w*.5,.26+.285*j,.316),.023,n=8)


def gooseneck(x,y,z):
    box("iron",(x,y,z+.04),(.194,.286,.095),.018)
    pipe([(x,y,z),(x,y+.18,z+.156),(x,y+.231,z+.484),(x,y+.128,z+.726),(x,y-.046,z+.742)],.03)
    tube("frame",(x,y-.186,z+.742),(x,y-.035,z+.742),.267,.086,n=16)
    tube("light",(x,y-.216,z+.742),(x,y-.174,z+.742),.143,.215,n=16)


def aerial(height=3.7):
    tube("iron",(0,0,0),(0,height,0),.052,.023,n=8)
    for h in [.22,1.3]:
        box("frame",(0,h,-.17),(.081,.066,.44),0)
    box("zinc",(0,height-.22,0),(1.741,.046,.041),0)
    for i in range(7):
        box("zinc",(i*.251-.753,height-.198,0),(.026,.021,.74+.074*i),0)
    cable((-.33,height-.22,0),(.11,.06,.077),.78,.015)


def iron_door(x,z,width,h,tint="frame"):
    box("ink",(x,h/2,z),(width,h,.105),.01)
    for s in [-1,1]:
        xx=x+s*width*.249
        box(tint,(xx,h/2,z+.065),(width*.49,h-.036,.091),.008)
        for dx in [-1,1]:
            box("iron",(xx+dx*width*.218,h/2,z+.128),(.07,h,.042),0)
        for y in [.19,h-.22]:
            box("iron",(xx,y,z+.134),(width*.486,.099,.034),0)
        for y in [.239,h-.19]:
            tube("zinc",(x+s*(width/2-.03),y-.117,z+.179),(x+s*(width/2-.03),y+.139,z+.179),.04,n=10)
        pipe([(x+.118*s,1.03,z+.107),(x+.118*s,1.03,z+.25),
            (x+.118*s,1.375,z+.25),(x+.118*s,1.375,z+.107)],.022,"zinc")


def hoist(x,y,z,drop):
    with assembly((x,y,z)):
        box("hazard",(0,-.221,0),(.847,.456,.715),.051)
        for side in [-1,1]:
            tube("iron",(side*.18,-.34,0),(side*.18,-drop,0),.021,n=8)
            tube("frame",(0,-drop-.049,0),(0,-drop-.049,side*.158),.199,n=16)
            tube("hazard",(0,-drop-.049,side*.16),(0,-drop-.049,side*.18),.134,n=16)
        path=[(0,-.21),(0,-.39),(-.17,-.57),(-.139,-.76),(.02,-.837),(.186,-.734),(.207,-.55)]
        for a,b in pairwise(path):
            beam("iron",(a[0],a[1]-drop),(b[0],b[1]-drop),.094,.104,0)


def arch(x0,x1,base,height,top,z,depth,wall="clay",stone="sand",slices=15):
    for k in range(slices):
        def edge(t):
            theta=t*pi/slices
            return (.5*(x1+x0)+.5*(x1-x0)*cos(theta),base+height*sin(theta))
        a,b=edge(k),edge(k+1)
        panel(wall,[a,b,(b[0],top),(a[0],top)],z,depth)
        beam(stone,a,b,.249,depth+.13,z)


def sandbags(count,levels):
    """Overlapping canvas courses with sewn ends and compressed shoulders."""
    from math import copysign
    from mesh_parts import loft

    def pressed(v,power):
        return copysign(abs(v)**power,v)

    for level in range(levels):
        width=count-level%2
        for i in range(width):
            x=.784*(i-(width-1)*.5)
            seed=4.357*x+level*1.747+count*.529
            drift=.031*sin(seed)
            with assembly((x,.202*level,drift),yaw=.057*cos(seed),roll=.019*sin(2.3*seed)):
                # A stuffed sack pinches at the closure. Pressure between
                # courses flattens the top and pushes the seam out sideways.
                sections=[]
                hems=[[],[]]
                for u in [-1.,-.96,-.88,-.765,-.54,-.31,-.114,.136,.282,.504,.72,.86,.956,1.]:
                    edge=abs(u)**8
                    crease=.006*sin(21.*u+seed)+.003*sin(44.*u-seed)
                    centre=.103+.008*sin(3.824*u-seed)+.022*edge*sin(7.4*seed)
                    radius=(.227+crease)*(1.-.242*edge)
                    height=(.122+crease*.371)*(1.-.816*edge)
                    ring=[]
                    for k in range(16):
                        t=k*pi/8
                        px=u*.409+.011*sin(2.*t+u+seed)*edge
                        y=centre+height*pressed(sin(t),.622)
                        z=radius*pressed(cos(t),.656)+.008*cos(3.*t+5.5*u+seed)
                        ring.append((px,y,z))
                    sections.append(ring)
                    for h,j in enumerate([0,8]):
                        px,y,z=ring[j]
                        hems[h].append((px,y,z+(.002 if h==0 else -.002)))
                shade=["hessian","burlap","drab","burlap","hessian","hessian","burlap"][(i*3+level+count)%7]
                loft(shade,sections,smooth=True)
                for seam in hems:
                    for a,b in pairwise(seam):
                        tube("curtain",a,b,.0051,n=5)
                for end in [sections[0],sections[-1]]:
                    tube("hessian",end[0],end[8],.009,n=7)


def searchlight(x,y,z):
    with assembly((x,y,z)):
        tube("iron",(0,0,0),(0,.435,0),.156,.086,n=12)
        box("frame",(0,.426,0),(.58,.082,.119))
        for d in [-1,1]:
            box("frame",(d*.27,.564,0),(.053,.38,.095))
        with assembly((0,.691,0),tilt=.35):
            tube("iron",(0,0,-.46),(0,0,.21),.137,.269,n=16)
            tube("frame",(0,0,.19),(0,0,.307),.293,n=16)
            tube("light",(0,0,.297),(0,0,.32),.238,n=16)
            for k in range(-2,3):
                box("ink",(k*.083,0,.329),(.014,.47-.044*abs(k),.016),0)


def razor_wire(span,mat="frame",r=.27):
    loops=round(span/.407)
    prev=(-span/2,0,r)
    for i in range(1,loops*8+1):
        a=pi*.25*i
        x=span*(i/(loops*8)-.5)
        p=(x,r*sin(a),r*cos(a))
        tube(mat,prev,p,.012,n=5)
        if i%5==0:
            box(mat,p,(.126,.057,.017),0,roll=a+.34)
        prev=p
