"""The mail biplane suspended over the relief line in Grey Harbour."""
from math import sin, cos, pi, tau
from mesh_parts import assembly, box, loft, tube, fabric, panel
from architecture import pipe
from fittings import ring, bolts

def section(r,y,z):
    return [(r*cos(a*tau/16),y+.99*r*sin(a*tau/16),z) for a in range(16)]

def wing(stretch,chord,tint,ribs=True):
    # Camber measured off the leading edge, taper and slight dihedral.
    def taper(s):
        return max(.24,1.-abs(s)**12*.84)
    def point(s,t,side):
        c=taper(s)*chord
        foil=.139*c*sin(pi*t**.71)**.724
        return (s*stretch,s*s*.136+foil*side*.49+.037*c*sin(t*pi),(t-.5)*c+.154*s*s)
    def curve(s):
        return [point(s,i/12.,1) for i in range(13)]+[point(s,i/12.,-1) for i in range(11,0,-1)]
    loft(tint,[curve(i/18) for i in range(-18,19)],smooth=True)
    if ribs:
        for d in [-1,1]:
            for j in range(12):
                s=d*(.043+j*.082)
                for q in range(8):
                    tube("canvas",point(s,q/8,-1),point(s,(q+1)/8,-1),.008,n=6)
            for q in range(4,17):
                tube("brass",point(d*q/18.,.148,-1),point(d*(q+1)/18.,.148,-1),.019,n=6)
        for s in [-.893,-.728,.728,.893]:
            loft("stripe",[[ (x,y*1.093-.009,z) for x,y,z in curve(s+w)] for w in [-.023,.023]],smooth=True)

def mailplane():
    # Axes in the flying frame. The starboard flying wires are severed.
    sizes=[(.572,.02,1.927),(.619,.03,1.383),(.596,.018,.912),(.493,.063,.133),(.387,.103,-.968),(.286,.152,-2.057),(.143,.18,-3.45),(.049,.206,-3.837)]
    loft("oxide",[section(r,y,z) for r,y,z in sizes],smooth=True)
    for r,y,z in sizes[:-1]:
        ring(0,y,z,r+.004,.021,"brass")
    for side in [-1,1]:
        for (r,y,z),(u,v,t) in zip(sizes,sizes[1:]):
            tube("milk",(r*side,y-.046,z),(u*side,v-.046,t),.046,.039,n=10)
        for zz in [-.355,.522]:
            tube("frame",(side*.323,.133,.0),(side*1.166,1.222,.32+zz),.039,n=9)
        for x1,x2 in [(2.661,2.917),(3.49,3.63)]:
            for z in [-.285,.785]:
                tube("timber",(x1*side,-.318,z),(x2*side,1.288,.093+z),.044,n=9)
                tube("zinc",(x2*side,1.236,.093+z),(1.17*side,-.412,.078+z),.011,n=7)
            tube("ink",(x1*side,-.317,.778),(x2*side,1.277,-.181),.013,n=6)
            tube("ink",(x1*side,-.317,-.281),(x2*side,1.277,.878),.013,n=6)
    with assembly((0,-.386,.225)):wing(4.281,1.518,"milk")
    with assembly((0,1.214,.346)):wing(4.411,1.631,"milk")
    with assembly((0,.153,-2.937)):wing(1.623,1.095,"stripe",False)
    with assembly((0,.374,-3.116),roll=1.57):wing(.941,1.047,"milk",False)
    # Radial engine, pushrods, external exhaust manifold.
    ring(0,.027,1.951,.55,.112,"iron")
    for j in range(7):
        with assembly((0,.02,2.127),roll=j*tau/7):
            tube("ink",(.181,0,0),(.53,0,0),.093,.134,n=10)
            for k in range(7):
                x=.264+k*.043
                tube("zinc",(x,0,0),(x+.013,0,0),.153,n=10)
            tube("iron",(.548,0,0),(.607,0,0),.137,.126,n=10)
            for s in [-1,1]:
                tube("brass",(.158,s*.041,.148),(.591,s*.077,.118),.017,n=8)
            pipe([(.537,.091,-.031),(.602,.113,-.211),(.617,.139,-.437)],.046,"frame")
    for z,r,d,m in [(2.013,.254,.345,"frame"),(2.335,.227,.093,"zinc"),(2.393,.105,.133,"brass")]:
        tube(m,(0,.021,z),(0,.021,z+d),r,n=22,bevel=.012)
    for i in range(2):
        with assembly((0,.026,2.529),roll=.411+i*pi):
            profile=[]
            for x,r,u in [(.071,.068,1.381),(.339,.088,1.142),(.713,.147,.639),(1.137,.126,.439),(1.246,.067,.279),(1.259,.014,.063)]:
                row=[]
                for j in range(10):
                    a=tau*j/10
                    y,z=sin(a)*r,cos(a)*.033
                    row.append((x,y*cos(u)-z*sin(u),z*cos(u)+y*sin(u)))
                profile.append(row)
            loft("timber",profile,smooth=True)
    tube("brass",(0,.026,2.518),(0,.026,2.682),.14,.037,n=24)
    for s in [-1,1]:
        x=s*.928
        for z in [-.34,.921]:
            tube("iron",(x,-1.122,.664),(.41*s,-.273,z),.039,n=9)
        for d,r,w,m in [(-.077,.343,.151,"rubber"),(-.091,.217,.191,"jade"),(-.111,.11,.243,"zinc")]:
            tube(m,(x+d,-1.132,.664),(x+d+w,-1.132,.664),r,n=26,bevel=.034)
    tube("frame",(-1.065,-1.13,.664),(1.065,-1.13,.664),.051,n=10)
    tube("rust",(.0,.134,-2.921),(.0,-.326,-3.636),.043)
    box("wine",(0,.568,-.833),(.52,.439,.179),.077,tilt=-.23)
    box("ink",(0,.443,-.469),(.612,.168,1.094),.09)
    box("pane",(0,.688,.027),(.547,.34,.068),.031,tilt=-.459)
