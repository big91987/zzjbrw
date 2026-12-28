"""Wind-cut outcrops along the dry trade route. One mesh per formation."""

from math import copysign, cos, sin, tau
from pathlib import Path
from random import Random

from mesh_parts import assembly, loft, palette, save_static

rng = Random(38144)
out = Path(__file__).resolve().parents[1] / "godot/assets/lado"
out.mkdir(exist_ok=True)
palette(sandstone="bf8554")


def eroded(x, z, rx, rz, h, *, y=-4., cut=.42, angle=0., jagged=.057, levels=12, sides=22):
    """Concentric sedimentary beds, undercut along selected soft seams."""
    phi=rng.random()*tau
    drift=rng.uniform(-.11,.105)
    scale=rng.uniform(.586,.87)
    fissures=[rng.uniform(-jagged,jagged) for _ in range(sides)]
    exponent=rng.uniform(.648,.907)
    bands=[(0.,1.094)]
    for j in range(1,levels):
        t=(j+rng.uniform(-.42,.38))/levels
        seam=(1-cut*t)*rng.uniform(.959,1.039)
        if j%4==2:
            bands.extend([(t-.021,seam),(t-.008,seam-.091),(t+.006,seam-.068),(t+.015,seam+.029)])
        else:
            bands.append((t,seam))
    bands.extend([(.977,1-cut),(1.,(1-cut)*.829),(1.013,(1-cut)*.565)])
    with assembly((x,y,z),yaw=angle):
        sections=[]
        for t,radius in sorted(bands):
            ring=[]
            for j in range(sides):
                a=tau*j/sides
                ripple=.115*cos(3*a+phi)+.071*sin(5*a+phi*2)+.043*sin(7*a+phi*.5+4*t)
                drift_x=rx*(drift*t+.092*sin(4.67*t+phi))
                drift_z=rz*(.079*cos(3.7*t+phi))
                groove=.86*abs(sin(6.5*a+phi+.364*t))
                r=radius*(.962+ripple+fissures[j]+.084*groove+rng.uniform(-.022,.021))
                crown=.263*sin(3*a+phi)+.432*scale*cos(a-phi)+.181*cos(a*7.37+phi+t)
                height=t*(h-y)+min((h-y)*.068,1.21)*crown
                px=rx*copysign(abs(cos(a))**exponent,cos(a))*r
                pz=rz*copysign(abs(sin(a))**exponent,sin(a))*r
                ring.append((px+drift_x,height,pz+drift_z))
            sections.append(ring)
        loft("sandstone",sections,erosion=min(rx,6.)*.071 if levels>3 else 0)


def colluvium(x,z,w,d,r,n):
    for _ in range(n):
        a=rng.random()*tau
        size=r*rng.uniform(.21,1.)**1.49
        eroded(x+w*sin(a),z+d*cos(a),size,size*rng.uniform(.52,1.31),size*rng.uniform(.38,1.28),
               y=-size*.721,angle=rng.uniform(-.81,.81),levels=2,sides=8)


def bridge():
    # The upper sandstone spans a cleft in a softer band below.
    sections=[]
    for j in range(41):
        t=j/20-1.
        underside=11.2-6.66*abs(t)**2.41+sin(j*1.532)*.513+sin(j*.561)*.54
        ridge=16.31+sin(.75*j)*.353+sin(.482*j)*.734+abs(t)*1.93
        mid=(underside+ridge)*.5
        ring=[]
        for i in range(18):
            a=tau*i/18
            width=3.84+2.36*abs(t)+.912*sin(j*.426)
            height=(ridge-underside)*.5
            z=width*copysign(abs(cos(a))**.73,cos(a))
            y=height*copysign(abs(sin(a))**.81,sin(a))
            ring.append((t*14.27+.39*sin(j*2.537+a),mid+y*(1+.088*cos(a*4.41+j)),z+.42*sin(j*.354+a*3.87)+.389*cos(a*7.482)))
        sections.append(ring)
    loft("sandstone",sections,erosion=.196)
    for side in [-1,1]:
        eroded(14.677*side,.82*side,7.61,6.97,19.88+side*1.19,cut=.267)
        eroded(10.188*side,2.71*side,4.31,4.97,13.37+side,cut=.439)
        eroded(17.92*side,6.114,5.47,8.596,15.61,cut=.461)
        eroded(22.38*side,2.8,8.51,7.329,18.51,cut=.45)
        eroded(24.176*side,-7.66,9.1,8.923,23.48 if side==1 else 14.466,angle=.823)
        eroded(15.77*side,-6.45,4.15,4.66,11.72)
        colluvium(15.3*side,.1,8.74,10.189,2.69,34)
    eroded(-19.34,-12.778,4.86,5.94,13.07)
    eroded(-24.528,-20.2,5.227,5.12,22.489,cut=.307)
    eroded(24.129,11.528,6.228,8.793,24.883,cut=.572)
    eroded(11.871,8.604,4.627,6.762,6.553,angle=-.739)
    eroded(-6.885,1.338,4.436,2.392,17.82,y=14.987)
    eroded(1.084,-.741,7.73,2.948,16.751,y=13.707)
    eroded(12.464,-1.34,4.613,2.374,18.641,y=15.757)


bridge()
save_static("wind_gate",out)

# The old river curved around an isolated, flat-topped eastern butte.
eroded(0,0,15.98,9.621,25.537,y=-6,cut=.241,levels=19,sides=37)
eroded(2.719,-.379,12.085,7.27,27.114,y=21.07,cut=.07,levels=5)
for i in range(19):
    a=i*tau/19
    x,z=16*cos(a),10.02*sin(a)
    eroded(x,z,rng.uniform(2.7,6.2),rng.uniform(2.35,6.74),rng.uniform(6.274,24.11),angle=.348*a)
eroded(26,4.5,5.87,4.216,16.71)
eroded(24.76,5.13,3.84,3.92,18.14,y=14.572,levels=4,cut=.014)
colluvium(0.,0.,21.71,14.51,3.86,77)
save_static("salt_table",out)

# Sun-split blades downstream of the old aquifer.
for i,(x,z,h) in enumerate([(-19,4,8.),(-11,7,14.45),(0,0,33.35),(9,2,21.31),(17,5,13.9),(23,-1,9.1)]):
    s=7.391 if i==2 else 4.51
    eroded(x,z,s,11.417,h,angle=-.58,cut=.7)
    eroded(x-1.113,z+5.106,s*.48,5.84,h*.68,angle=-.61,cut=.454)
    eroded(x+.689,z-9.161,s*.92,4.347,h*.44,angle=.419,cut=.693)
    colluvium(x,z,6.8,12.87,2.93,19)
save_static("split_reef",out)

# The western ridge is cleft into a family of hoodoos with resistant caps.
for j,(x,z,h,r) in enumerate([(-16,2,11.7,5.039),(-7,-3,18.9,6.562),(2,7,7.34,4.561),
                             (6,-2,25.681,7.84),(15,10,16.116,4.17),(23,1,10.274,4.78)]):
    eroded(x,z,r,r*.893,h,cut=.64,levels=15)
    eroded(x+.38,z-.12,r*.608,r*.529,h+r*.326,y=h-r*.167,cut=.078,levels=5)
    colluvium(x,z,r,r*1.315,2.914,17)
save_static("watchers",out)

# Hand-sized slabs broken from the outcrop and scattered by the world builder.
for i in range(3):
    eroded(0,0,1,.91-i*.157,.633-i*.082,y=-.487,cut=.39,levels=3,sides=10)
    save_static(f"shale_{i}",out)
