"""The buckled limestone beds above Bobu, over a wind-scoured dry channel."""
from math import copysign, cos, sin, tau
from pathlib import Path
from random import Random

from mesh_parts import assembly, loft, palette, save_static

palette(marl="e2b685")
rng=Random(934838)
out=Path(__file__).resolve().parents[1]/"godot/assets/lado"
out.mkdir(exist_ok=True)

def bed(x,z,depth,width,crest,bearing=0.,dip=.241,top=.8,scale=1.):
    """Fins lean in the same direction as the local bedding plane.
    Two joint sets persist from the buried toe to the broken crown.
    """
    side=20 if scale>.9 else 12
    s=rng.uniform(.14,.33)
    edges=[rng.uniform(-.038,.053) for _ in range(side)]
    angle=rng.uniform(.0,tau)
    strata=(
        (-.28,1.114),(.073,1.084),(.159,1.),(.23,.978),(.252,.863),
        (.271,.922),(.407,.91),(.428,.956),(.539,.908),(.617,.899),
        (.633,.883),(.689,.831),(.702,.953),(.861,.947),
        (.872,.869),(.919,.923),(.964,.861),(.988,.803),(1.,.634))
    if scale<.9:strata=[strata[i] for i in (0,1,3,6,8,12,13,16,17,18)]
    with assembly((x,0,z),yaw=bearing):
        profile=[]
        for t,h in strata:
            ring=[]
            for i in range(side):
                a=tau*i/side
                px=copysign(abs(cos(a))**.447,cos(a))
                pz=copysign(abs(sin(a))**.541,sin(a))
                tooth=.105*sin(3*a+angle+t)+.06*cos(5*a+angle)+.035*sin(7*a-t)
                wedge=t*dip*crest
                cut=rng.uniform(-.034,.034)+edges[i]
                k=(h+tooth+cut)*(1.+t*(top-.83))
                wx=depth*px*k+wedge+depth*.047*cos(7*t+angle)
                wz=width*(pz*k+px*.246)+width*.061*sin(2.1*t+angle)
                y=t*crest+(-dip*px*depth+.156*wz+s*sin(a*3.4+t)+.44*sin(angle+a))*(.72+.28*t)
                ring.append((wx,y,wz))
            profile.append(ring)
        loft("marl",profile,erosion=min(.397,depth*.112)*scale)

def fan(x,z,w,d,reach,bearing,count):
    with assembly((x,0,z),yaw=bearing):
        for i in range(count):
            r=rng.uniform(.19,1.)**1.54*reach
            u=rng.uniform(-1.,1.)
            v=rng.uniform(-1.,1.)
            height=r*(.52+(.84-.41*abs(u))*rng.random())
            with assembly((w*u,-r*.22,d*v),yaw=rng.uniform(-.69,.76),roll=rng.uniform(-.48,.57)):
                sections=[]
                for y,s in ((-r*.53,1.08),(height*.447,1.),(height*.89,.83),(height,.46)):
                    ring=[]
                    for j in range(8):
                        a=j*tau/8
                        radius=r*(s+rng.uniform(-.137,.043))
                        ring.append((radius*.66*cos(a),y+rng.uniform(-.094,.088)*r,radius*sin(a)))
                    sections.append(ring)
                loft("marl",sections)

# Central ridge faces west. The major thrust fault emerges above the
# saddle and disappears again under a talus apron on the south bank.
for x,z,d,w,h,yaw,tilt in [
    (36,17,8.,17.,39.47,.33,.398),(29,19,5.13,14.2,27.67,.31,.453),
    (25,12,4.17,8.73,20.19,.463,.465),(33,4,4.631,8.372,34.47,.368,.363),
    (32,-1.34,7.467,7.28,23.016,-.235,.18),(39,-7.41,8.672,8.37,26.298,-.28,.223),
    (42,-18,11.16,13.,24.804,-.479,.241),(32,-23,6.93,12.47,17.173,-.467,.186),
    (36,-28,9.176,7.476,20.104,-.422,.26),(24,-24.543,5.85,9.624,12.381,-.86,.203),
    (19,-31.2,4.24,14.,19.174,-1.02,.417),(15,-32.47,6.,10.41,16.938,-.846,.319),
    (7.72,-38.45,8.173,15.412,24.473,-1.188,.209),(2.37,-31.14,4.17,9.38,12.694,-1.273,.431),
    (1.62,-26.88,3.8,6.12,9.637,-1.273,.391),(19,23,3.42,11.07,16.416,.714,.412),
    (14.12,29.48,6.74,10.242,14.876,.912,.309),(5.53,35.79,6.46,11.78,25.131,1.232,.295),
    (-7.49,34.82,5.342,7.47,17.337,1.772,.276),(-14.748,31.912,4.496,6.218,9.05,1.95,.232),
]:
    bed(x,z,d,w,h,yaw,tilt)
save_static("thrust",out)

# The foot of the escarpment is disturbed by collapse, unlike the horizontal
# red beds at the salt pan. Leave the middle dry wash open to a wide truck.
for x,z,d,w,h,yaw in [(18.96,9.,3.614,6.27,9.87,.66),(16.81,16.,3.77,4.61,7.47,.774),
    (10.123,22.72,5.61,5.645,10.114,.731),(-3.98,28.456,3.541,5.143,8.491,1.44),
    (17.472,-19.42,3.735,7.316,10.76,-.811),(-11.107,-24.14,5.385,7.17,9.571,-1.52),
    (-19.76,-21.162,5.3,4.232,9.14,-1.76),(-19.446,-17.111,3.76,3.763,5.47,-1.929),
    (-22.329,25.648,3.062,6.17,6.213,2.3),(-23.491,21.92,1.719,4.193,4.04,2.53)]:
    bed(x,z,d,w,h,yaw,.371,.814,.691)
for x,z,w,d,r,yaw in [
    (-18.,-17.,6.,3.,2.21,-.284),(-12.,-20.,6.,4.,1.391,.58),(17.,-18.,3.,10.,3.27,-.583),
    (22.,-10.,3.56,10.,3.17,-.21),(20.,13.,4.06,8.,3.499,.66),(11.,22.72,5.,4.,2.428,.83),
    (-2.33,29.41,6.,4.,2.683,1.433),(-22.,22.,2.,7.,1.759,2.539)]:
    fan(x,z,w,d,r,yaw,24)
save_static("folds",out)
