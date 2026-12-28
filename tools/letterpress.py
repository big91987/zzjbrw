"""Printed stationery and paper wrappers, with a shared atlas per stock."""

from math import cos, pi, sin

import mesh_parts as parts
from mesh_parts import assembly, box, tube

def sheet(stock,cell,columns,rows,shape,inset=.033):
    """Parameterize an open piece of paper. Backings and lids are separate."""
    nx,ny={"weave":(3,2),"edition":(1,1)}.get(stock,(4,4))
    ix,iy=cell%nx,cell//nx
    def atlas(u,v):
        s=inset+(1.-2*inset)*u
        t=inset+(1.-2*inset)*v
        return (ix+s)/nx,(ny-1-iy+t)/ny
    parts.patch(stock,columns,rows,shape,atlas)


def page(cell,w,h,curl=.009):
    def shape(u,v):
        fold=curl*((u-.2)**2*(1.-v)**3*2.+.18*sin(12*u+3*v)+.04*sin(22*v+14*u))
        return ((u-.5)*w,(v-.5)*h,fold+.004)
    sheet("print",cell,7,9,shape)


def notice(cell,x,y,z,width,angle=0.):
    with assembly((x,y,z),roll=angle):
        h=width*1.413
        box("paper",(0,0,-.006),(width*1.014,h*1.012,.012),.002)
        page(cell,width,h)
        tube("stripe",(0,h*.425,-.018),(0,h*.425,.029),.022,n=9)


def warrant(x,y,z,tilt):
    """The latest dispatch is a contact print held down with photo corners."""
    with assembly((x,y,z),roll=tilt):
        box("paper",(0,0,0),(.861,1.245,.017),.003)
        # Top pin, ink rules and a pasted-in reconnaissance photograph.
        tube("stripe",(.03,.56,-.052),(.03,.56,.034),.029,n=12)
        for dy in (-.521,-.268,.514):
            box("ink",(0,dy,.011),(.796,.009,.004),0.)
        box("bone",(0,.123,.015),(.737,.739,.013),.002)
        parts.patch("warrant",8,8,lambda u,v:((u-.5)*.696,(v-.5)*.696+.123,
            .028+.003*sin(6.2*u)*sin(3.6*v)))
        for s in (-1,1):
            for t in (-1,1):
                box("ink",(s*.329,.123+t*.329,.035),(.134,.035,.008),.001,roll=-s*t*pi/4)
        # Stencilled numerals retain their breaks at the two metal bridges.
        for i,digit in enumerate("12000G"):
            dx=(i-2.5)*.119+(.018 if i==5 else .0)
            strokes={"1":"12","2":"01346","0":"012345","G":"023456"}[digit]
            for code in strokes:
                k=int(code)
                a,b,w,h=[(0,1,.074,.024),(1,.5,.021,.063),(1,-.5,.021,.063),
                         (0,-1,.074,.024),(-1,-.5,.021,.063),(-1,.5,.021,.063),
                         (0,0,.074,.022)][k]
                if digit=="G" and k==6:
                    a,w=.42,.049
                box("wine",(dx+a*.041,-.392+.079*b,.016),(w,h,.006),.001)


def frame(cell,width,trim="timber"):
    h=width*1.413
    box(trim,(0,0,.029),(width+.116,h+.113,.068),.016)
    box("paper",(0,0,.067),(width+.057,h+.056,.014),.004)
    with assembly((0,0,.076)):page(cell,width,h,.001)


def label(cell,x,y,z,r,h,turn=.0,arc=3.491):
    # Each front spans a little over half the can, leaving a plain folded
    # seam at the back, away from the aisle.
    def wrap(u,v):
        a=(u-.5)*arc+turn
        return (x+sin(a)*r,y+h*v,z+cos(a)*r)
    sheet("wrapper",cell,13,1,wrap,.047)


def box_label(cell,x,y,z,w,h,yaw=0.):
    with assembly((x,y,z),yaw=yaw):
        sheet("wrapper",cell,3,3,lambda u,v:((u-.5)*w,(v-.5)*h,0.),.04)

def hanging(cell,w,h,fold=.063):
    """A draped kilim with a weighted lower edge and hand-knotted fringe."""
    def body(u,v):
        free=1-v
        pleat=.685*cos(11.21*u+free*.326)+.47*sin(22.615*u+v*.75)
        return (w*(u-.5)+free*free*.022*cos(5.2*u),
                h*(v-.5)-(.026+.016*free)*sin(pi*u)-free*.024*pleat,
                (1.014-.419*v)*pleat*fold+.015*sin(pi*v*1.471)+.071*free**3)
    sheet("weave",cell,32,9,body,.019)
    for j in range(28):
        x,y,z=body((j+.5)/28,0)
        tube("cloth",(x,y+.011,z),(x+.017*sin(7*j),y-.103+.034*cos(3.17*j),z+.013*sin(2.17*j)),.006,.013,n=6)
    for sign in [-1,1]:
        x=sign*(w*.5-.083)
        box("brass",(x,h*.5,.0),(.059,.128,.116),.007)

def mat(cell,w,d):
    box("curtain",(0,.007,0),(w,.017,d),.005)
    def face(u,v):
        return ((u-.5)*w,.023+.003*sin(v*17.1+1.4*u)+.002*cos(18.*u),d*(.5-v))
    sheet("weave",cell,12,13,face,.017)
    for s in [-1,1]:
        for i in range(34):
            x=(i-16.5)*w/34
            tube("cloth",(x,.01,d*s*.5),(x+.012*sin(i),.007,(d*.5+.073)*s),.007,.011,n=5)
