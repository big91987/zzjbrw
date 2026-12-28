"""Surviving ore haulage system in Lado and its present-day salvage trade."""
from math import atan2, cos, hypot, pi, sin, tau
from random import Random

from mesh_parts import assembly, box, loft, tube
from town_materials import save

rng=Random(14612)


def shoe(mat,r0,r1,a,b,top,bottom=-.048,segments=3,fillet=.003):
    path=[]
    for k in range(segments+1):
        angle=a+(b-a)*k/segments
        path.append([(r*cos(angle),h,r*sin(angle)) for r,h in ((r0,bottom),(r1,bottom),(r1,top),(r0,top))])
    loft(mat,path,bevel=fillet)


def turntable():
    # The pit is filled with ash, except for the rack and a handful of
    # inspection covers. The stove is bolted to the surviving pivot.
    with assembly((0,0,-2.5)):
        for i in range(24):
            a=i*tau/24
            b=a+tau/24
            shoe("ink",2.704,3.121,a,b,.012,fillet=0)
            shoe("frame",2.786,2.911,a+.002,b-.002,.038)
            shoe("iron",3.043,3.161,a+.003,b-.003,.032)
            if i not in [0,5,6,11,12,17,18]:
                shoe("chipped" if i%5 else "spall",3.147,3.725,a+.003,b-.003,rng.uniform(.034,.064),fillet=.011)
            if i%4==2:
                shoe("ochre",3.264,3.487,a+.017,b-.04,.066,bottom=.01)
            for f in [.218,.803]:
                angle=a+(b-a)*f
                x,z=2.851*cos(angle),2.851*sin(angle)
                tube("brass" if i%4==1 else "iron",(x,.034,z),(x,.059,z),.037,n=6)
            if i not in (1,10,16,17):
                for j in range(3):
                    start=a+(b-a)*j/3
                    height=.023+.005*sin(6*start)
                    shoe(("timber","plank","slate","boards")[rng.choice([0,0,1,2,3])],1.433,2.756,start+.003,start+.081,height,segments=1,fillet=.006)
        for i in range(103):
            a=tau*i/103
            if i%14 in [7,8]:continue
            box("oxide" if i%8==0 else "iron",(2.981*cos(a),.024,2.981*sin(a)),(.131,.028,.094),.003,yaw=-a)
        for i in range(7):
            a=i*tau/7+.194
            x,z=3.361*cos(a),3.361*sin(a)
            tube("ink",(x,.031,z),(x,.071,z),.141,n=12)
            tube("iron",(x,.071,z),(x,.091,z),.113,n=12)
            tube("frame",(x,.084,z),(x,.104,z),.057,n=6)
        # Remnants of the last pair of rails welded to the plate.
        for yaw in (0,pi):
            with assembly((0,0,0),yaw=yaw):
                for side in (-1,1):
                    x=.392*side
                    box("frame",(x,.017,2.045),(.167,.034,1.314),.004)
                    box("iron",(x,.041,2.044),(.079,.021,1.326),.003)
                    for z in (1.65,2.484):
                        box("iron",(x+.102*side,.031,z),(.076,.047,.14),.005)


def spur(samples):
    # Horizontal running surface. A shadow groove and an oxidised web
    # underneath the polished rail head remain visible on either side.
    for i,((x,z),(xx,zz)) in enumerate(zip(samples,samples[1:])):
        length=hypot(xx-x,zz-z)
        a=atan2(xx-x,zz-z)
        with assembly(((x+xx)/2,0,(z+zz)/2),yaw=a):
            for side in [-1,1]:
                dx=.392*side
                box("ink",(dx,.0,0),(.191,.027,length+.023),0)
                box("frame",(dx,.019,0),(.128,.037,length-.021),.005)
                box("iron" if i%9!=0 else "oxide",(dx,.04,0),(.068,.031,length-.011),.003)
            for j in range(round(length/.613)):
                pos=length*((j+.5)/round(length/.613)-.5)
                if rng.random()<.146:continue
                y=rng.uniform(-.028,.005)
                if abs(z-1)<3.88:
                    box("plank" if i%2==0 else "asphalt",(0,.005,pos),(1.431,.023,.564),.005)
                else:
                    box(rng.choice(["timber","plank","slate"]), (rng.uniform(-.094,.094),y-.035,pos),(1.423,.094,.196),.009,yaw=rng.uniform(-.088,.088),roll=.012*sin(j))
                for side in [-1,1]:
                    x=.538*side
                    box("frame",(x,.008,pos),(.144,.043,.128),.004)
                    tube("iron",(x,.022,pos),(x,.047,pos),.032,n=6)
    # Flags of broken stone along the old sleeper ends.
    for j in range(len(samples)*9):
        x,z=rng.choice(samples)
        box("spall",(x+rng.choice([-1,1])*rng.uniform(.61,1.33),rng.uniform(-.034,.014),z+rng.uniform(-.77,.77)),(rng.uniform(.03,.173),.056,rng.uniform(.04,.206)),0,yaw=rng.uniform(0,tau),roll=rng.uniform(-.645,.641))


def gutter(x,z,yaw,n):
    with assembly((x,0,z),yaw=yaw):
        for j in range(n):
            p=(j-(n-1)/2)*1.004
            if rng.random()<.094:
                for i in range(4):
                    box("spall",(p+rng.uniform(-.411,.451),.002,rng.uniform(-.26,.26)),(.352,.083,.279),.007,yaw=rng.uniform(0,pi),roll=rng.uniform(-.14,.14))
                continue
            box("chipped" if j%5 else "slate",(p,-.027,.0),(.984,rng.uniform(.146,.204),.31),.016,roll=.014*sin(j))
            box("asphalt",(p,.0,.326),(.986,.028,.324),0)
            if j%5!=2:continue
            box("ink",(p,.004,.333),(.86,.038,.316))
            for k in range(10):
                box("iron",(p-.367+.082*k,.021,.333),(.039,.033,.32),.004)
            for zz in [.206,.456]:
                box("frame",(p,.029,zz),(.841,.024,.038),.004)


def access(x,z,yaw):
    with assembly((x,0,z),yaw=yaw):
        tube("asphalt",(0,-.07,0),(0,.017,0),.722,n=32)
        tube("frame",(0,.016,0),(0,.037,0),.526,n=32)
        tube("rubber",(0,.036,0),(0,.041,0),.471,n=32)
        tube("iron",(0,.041,0),(0,.047,0),.445,n=32)
        for i in range(11):
            a=tau*i/11
            x,z=.313*cos(a),.313*sin(a)
            box("frame",(x,.052,z),(.226,.012,.054),.002,yaw=-a)
        for i in [-1,1]:
            box("ink",(i*.162,.05,.0),(.05,.017,.102),.003)
        tube("brass",(0,.041,0),(0,.071,0),.079,n=8)


turntable()
spur([(0.,.597),(.048,3.76),(.146,5.645),(.348,7.322),(.522,9.22),(.665,11.88),(.667,15.8),(.667,19.78),(.667,23.901),(.667,26.891)])
spur([(-3.11,-2.5),(-5.41,-2.5),(-7.282,-2.39),(-9.649,-2.215),(-12.28,-1.852),(-15.26,-1.343),(-18.633,-.727),(-22.75,-.527),(-26.89,-.562),(-30.244,-.712)])
for data in [(-9.41,-12.511,.072,9),(9.41,-12.893,-.152,10),(-13.015,-8.41,1.28,6),(14.671,-6.907,-1.3,7),(-13.917,8.116,2.301,8),(6.317,17.23,2.692,7),(12.314,13.72,-2.091,6)]:
    gutter(*data)
for data in [(8.46,1.373,.429),(-12.27,-6.11,.151),(2.387,15.849,.816),(10.441,-7.788,1.26),(-14.842,14.862,1.493),(-8.191,3.196,-.711)]:
    access(*data)
save("ore_yard")
