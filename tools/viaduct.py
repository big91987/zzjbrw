"""The abandoned single-track approach. X follows the track, rail head at Y=0."""

from math import pi, sin, cos
from random import Random

from architecture import cable,pipe
from mesh_parts import assembly,beam,box,loft,panel,tube

TOP=7.415
WAY=-19.26
SPAN=24
PILLARS=(-136,-112,-88,-64,-40,-16,8,32,80,104)
rng=Random(12425)


def pier():
    # Concrete hammerhead with recessed flutes, a headstock and separate bearings.
    with assembly((0,0,0),yaw=pi*.5):
        for i in [-1,1]:
            panel("cement",[(i*.271,-15.6),(i*1.81,-15.6),(i*1.37,-5.27),
                   (i*3.158,-3.497),(i*3.201,-2.384),(i*.262,-2.384)],0,2.543)
            for f in [-1,1]:
                box("chipped",(i*.668,-9.362,f*1.276),(.721,12.716,.221),.059)
            box("oxide",(i*1.855,-2.995,0),(.237,1.167,2.624))
            box("rubber",(i*1.628,-2.211,0),(1.024,.428,2.173))
            for y in [-2.341,-2.109]:
                box("rust",(i*1.628,y,0),(1.091,.061,2.381))
        box("slab",(0,-8.762,0),(1.43,13.53,2.342))
        box("chipped",(0,-2.861,0),(6.638,.878,2.93),.101)
        for s in [-1,1]:
            pipe([(s*2.788,-.63,-.639),(s*3.47,-1.267,-.639),(s*3.47,-3.397,-.639),
                  (s*1.759,-5.346,-.639),(s*1.933,-13.57,-.639)],.121,"rust")


def sleepers(x0,x1):
    length=x1-x0
    for i in range(round(length/.631)):
        x=x0+(i+.5)*length/round(length/.631)
        box("timber",(x,-.269,0),(.248,.191,2.784),.014)
        for s in [-1,1]:
            box("frame",(x,-.169,s*.751),(.247,.045,.315),.004)
    for s in [-1,1]:
        for y,w,h,mat in [(-.136,.179,.042,"rust"),(-.071,.036,.132,"frame"),(-.026,.082,.052,"zinc")]:
            box(mat,((x1+x0)*.5,y,.751*s),(length,h,w),.005)


def deck(span=SPAN,broken=False):
    # Span starts just above a bearing at X=0. Leave a thermal expansion gap.
    w=span-.038
    x=w*.5+.019
    box("chipped",(x,-.772,0),(w,.836,6.574),.056)
    for s in [-1,1]:
        box("slab",(x,-1.542,s*1.628),(w,1.04,.957),.057)
        box("cement",(x,-1.224,s*1.645),(w,.479,1.792),.069)
        box("cement",(x,-.457,s*3.076),(w,.398,.512),.037)
        for y in [-.189,.097]:
            box("frame",(x,y,s*3.032),(w,.087,.078),.007)
        for k in range(int(span/2)):
            box("oxide",(.99+k*2,-.12,s*3.039),(.103,.612,.122))
        if broken:
            # Fractured end exposes the stirrups and stringers.
            for k in range(10):
                y=-.397-.039*k
                z=s*(.618+k*.278)
                length=rng.uniform(.342,2.98)
                tube("rebar",(w-.316,y,z),(w+length,y-.087*length,z-.138),.031,n=7)
            for k in range(4):
                tube("rebar",(w-.414,-1.793,s*(1.26+k*.262)),
                     (w+rng.uniform(.831,2.291),-1.86-.324*k,s*(1.31+k*.241)),.053,n=8)
            for k in range(9):
                z=.143+.389*k
                r=rng.uniform(.29,.57)
                loft("spall",[[(w+rng.uniform(.161,.785),-.427-k2*r,s*(z+dz*r)) for dz,k2 in [(0,.13),(.537,.17),(.781,.872),(.14,1.327),(-.32,.79)]],
                               [(w-.631,-.461-k2*r,s*(z+dz*r)) for dz,k2 in [(0,.13),(.537,.17),(.781,.872),(.14,1.327),(-.32,.79)]]])
            pipe([(w-.18,-.091,s*3.032),(w+2.713,-.63,s*3.631),(w+4.226,-2.621,s*3.282)],.047,"rust")
    for k in range(int(span/4)):
        box("cement",(2.+k*4,-1.541,0),(.334,1.013,3.22),.021)
    sleepers(0,span)


def electrification(intact=False):
    # Masts and the contact/catenary pair. The two sides of the break have
    # different residual tension. One pole lies across the fallen deck.
    for j,x in enumerate(range(-192,193,SPAN) if intact else PILLARS):
        with assembly((x,0,-2.63)):
            box("chipped",(0,-.093,0),(.926,.943,.817),.067)
            for z in [-.168,.168]:
                box("teal",(0,3.17,z),(.283,6.297,.072))
            box("frame",(0,3.227,0),(.082,6.482,.363))
            for i in range(3):
                box("ochre" if i!=1 else "ink",(0,.671+.233*i,0),(.304,.231,.439))
            for y in [3.995,5.844]:
                tube("frame",(0,y,.193),(0,y,.694),.045)
                for k in range(5):
                    tube("milk",(0,y,.23+.076*k),(0,y,.26+.076*k),.109,n=9)
            contact=2.631+.168*(-1)**j
            tube("zinc",(0,5.844,.667),(0,5.669,contact+.42),.047)
            tube("zinc",(0,3.995,.667),(0,5.669,contact),.051)
            pipe([(0,4.37,1.17),(0,4.845,contact-.211),(0,4.845,contact)],.028,"iron")
        if j==0:continue
        if not intact and x==80:
            cable((32,5.68,.11),(47.041,-1.43,-.524),3.1,.028)
            cable((32,4.84,.11),(51.18,-9.32,1.77),2.7,.026)
            cable((80,5.69,-.069),(67.4,-6.527,-2.73),2.531,.029)
            continue
        cable((x-SPAN,5.668,0),(x,5.668,0),.487,.028,"frame")
        tube("rust",(x-SPAN,4.842,-.168*(-1)**j),(x,4.842,.168*(-1)**j),.021,n=7)
        for k in range(1,6):
            f=k/6.
            u=x-(1.-f)*SPAN
            tube("ink",(u,5.658-1.948*f*(1-f),0),(u,4.853,(2*f-1)*.168*(-1)**j),.013,n=6)


def collapse():
    with assembly((32,0,0)):
        with assembly((0,0,0),roll=-.128,tilt=.037):
            deck(12.612,True)
            for s in [-1,1]:
                pipe([(12.51,-.161,s*.751),(15.134,-.361,s*.753),(18.943,-2.1,s*.925)],.091,"rust")
        with assembly((21.162,-9.467,2.353),roll=.222,tilt=-.287,yaw=-.174):
            deck(16.1,True)
            box("oxide",(2,2,.064),(.078,.169,6.735),tilt=.537)
        with assembly((23.1,-8.91,-2.733),roll=.576,tilt=-.782):
            pier()
        with assembly((48,0,0),yaw=pi,roll=-.489):
            deck(10.271,True)
        for i in range(32):
            x=rng.uniform(11.23,40.)
            z=rng.uniform(-5.176,7.498)
            r=rng.uniform(.516,2.516)
            with assembly((x,-10.749+rng.uniform(-1.04,.451),z),yaw=rng.random()*pi,tilt=rng.uniform(-.43,.58),roll=rng.uniform(-1.22,.93)):
                box("spall" if i%2 else "chipped",(0,0,0),(r,r*.792,r*1.32),.12)
                if i%3==1:
                    pipe([(0,.1,0),(r*.66,r*.683,.06),(r*.718,r*1.12,0)],.034,"rebar")
