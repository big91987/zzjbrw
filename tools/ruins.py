"""Fractured pre-war construction shared by the street and the buildings."""
from math import sin,cos,pi,tau
from mesh_parts import assembly,box,tube,loft,panel

def concrete(stock,polygon,top,depth=.237):
    """Slab with a horizontal walkable face, shaped to the break line."""
    loft(stock,[[(x,h,z) for x,z in polygon] for h in (top-depth,top)])

def broken_floor(rng,left,end,back,front,y,stock="chipped",depth=.284,irons=5):
    # A snapped edge: both the bottom of the slab and the aggregate protrude
    # past the plaster, with reinforcement pulled in the direction of shear.
    count=max(5,int((front-back)/.656))
    side=[]
    for j in range(count+1):
        f=j/count
        split=sin(f*11.7+y*.39)*.35+rng.uniform(-.438,.444)
        side.append((end+split,back+f*(front-back)))
    concrete(stock,[(left,back),*side,(left,front)],y,depth)
    for n in range(irons):
        x,z=rng.choice(side)
        x-=.286
        h=y-rng.uniform(.073,.193)
        span=rng.uniform(.562,1.529)
        down=rng.uniform(-.874,.18)
        tube("rebar",(x,h,z),(x+span*.54,h+down*.18,z+.06),.022,n=6)
        tube("rebar",(x+span*.54,h+down*.18,z+.06),(x+span,h+down,z+.089),.021,n=6)
        box("spall",(x+.108,h-.107,z),(.513,.156,.29),0,roll=.173,yaw=rng.uniform(-.534,.21))

def pane(rng,w,h,trim="zinc",shatter=.47,*,clear=False):
    """A mullion bay retaining pieces of glass in the two rebates."""
    for s in [-1,1]:
        box(trim,(0,s*h*.5,0),(w,.063,.126),0)
        box(trim,(s*w*.5,0,0),(.062,h,.108),0)
    box(trim,(0,.231*h,.016),(w,.047,.092),0)
    if rng.random()>shatter:
        # Preserve the sequence of broken and intact panes when restoring one shop.
        silvered=rng.random()>.187
        box("glass" if silvered and not clear else "pane",(0,0,-.036),(w-.058,h-.058,.024),0)
    elif rng.random()>.201:
        for sign in [1,-1]:
            with assembly((0,h*(.365 if sign==1 else -.5),-.04),roll=pi if sign==1 else 0):
                drop=h*(.197 if sign==1 else rng.uniform(.156,.463))
                shape=[(-w*.5,0),(w*.5,0)]
                for i in range(7):
                    shape.append((w*(.5-i/6),drop*(rng.uniform(.311,.944) if i%2==0 else rng.uniform(.029,.346))))
                panel("pane",shape,0,.017)
    if w>1.59:box(trim,(w*.077,-.126*h,.013),(.042,.724*h,.097),0)

def fall(rng,x,y,z,w,d,height,count):
    # A field of skewed stones settles into the toe of the larger pile.
    for i in range(count):
        a,r=rng.random()*tau,rng.random()**.64
        lx,lz=x+w*r*cos(a),z+d*r*sin(a)
        uplift=(1.-r**1.27)*height
        s=rng.uniform(.177,.792)*(.49+1.23*(1.-r))
        if i%5==0 or height<.421:
            box(rng.choice(["hearth","rust","spall","slab","brick","timber"]),
                (lx,y+max(.018,uplift*.419),lz),
                (s*1.44,max(.066,s*.419),s*.83),0,
                yaw=rng.random()*pi,roll=rng.uniform(-.554,.662),tilt=rng.uniform(-.167,.246))
        else:
            contour=[]
            for j in range(6):
                phi=j*tau/6
                x0=cos(phi)*s*rng.uniform(.627,1.109)
                z0=sin(phi)*s*rng.uniform(.513,1.184)
                contour.append((x0,z0))
            h=rng.uniform(.364,1.038)*(uplift+.061)
            # Keep the same footprint and random stream so existing passages
            # stay clear. The eroded fragments lean into the centre of the fall.
            stock=rng.choice(["chipped","spall","spall","asphalt","slab"])
            phi=.52+.16*sin(i*2.15)
            loft(stock,
                 [[(lx+x0*.812,y-.116,lz+z0*.731) for x0,z0 in contour],
                  [(lx+x0,y+h*.146-.03,lz+z0) for x0,z0 in contour],
                  [(lx+.824*x0-.073*cos(a),y+h*phi*(1.+x0*.12+z0*.217),lz+.62*z0-.041*sin(a)) for x0,z0 in contour],
                  [(lx+.436*x0-.129*cos(a),y+h*(.92+x0*.21+z0*.277),lz+.342*z0-.071*sin(a)) for x0,z0 in contour]])
