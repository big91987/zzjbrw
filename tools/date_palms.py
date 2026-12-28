"""Date palms, with bent trunks, old leaf bases and individually folded leaflets."""
from math import cos,sin,tau,pi
from random import Random

import mesh_parts as parts
from mesh_parts import assembly,loft,tube
from mathutils import Vector


def frond(rng,spread,rise,drop,colour):
    # Frames follow the curve of the rachis. Each pinna starts in the central
    # fold and twists from a stiff petiole to a much softer tip.
    def p(t):
        return Vector((spread*t,t*(rise-drop*t),.197*t*sin(3.475*t)))
    for i in range(10):
        t=(i+.5)/10
        tube(colour,p(i/10),p((i+1)/10),.061-.054*t,.056-.053*t,n=6)
    part=parts.bmesh.new()
    for side in [-1,1]:
        for j in range(33):
            if rng.random()<.049:continue
            t=.122+(j+.46*rng.random())*.0267
            inclination=rng.uniform(.16,.45)
            length=.678*rng.uniform(.799,1.217)*(.344+.73*sin(pi*t))
            width=.066*rng.uniform(.881,1.133)
            crooked=rng.uniform(.061,.283)
            droop=rng.uniform(.149,.577)
            prev=[]
            root=p(t)
            heading=(p(t+.05)-p(t-.05)).normalized()
            up=Vector((-heading.y,heading.x,0))
            reach=Vector((0,0,side))*length
            for i in range(4):
                q=i/3
                center=(root+reach*q+heading*length*q*(.26+1.78*t*t)
                        +up*length*q*inclination-Vector((0,1,0))*droop*length*q*q)
                edge=(heading+up*(crooked+q*side*.47))*width*(.637+1.001*q-1.612*q*q)
                row=[part.verts.new(parts.point(center+edge*s-up*abs(s)*.027*(1-q))) for s in [-.5,0,.5]]
                if prev:
                    for k in [0,1]:
                        face=part.faces.new((prev[k],prev[k+1],row[k+1],row[k]))
                        face.smooth=True
                prev=row
    parts.solid(part,colour,0)


def palm(young=False):
    rng=Random(853 if young else 1625)
    h=6.03 if young else 9.233
    def trunk(t):
        return (.381*sin(t*3.48)+(.94 if young else -.611)*t*t,h*t,.271*sin(t*3.716))
    def radius(t):
        return .211+.092*(1.-t)+.108*max(0,1.-6*t)+.114*max(0,9*t-8)+.018*cos(8.41*t)
    def cross(t):
        x,y,z=trunk(t)
        ring=[]
        for i in range(16):
            a=i*tau/16
            r=radius(t)+.023*sin(i*1.711+11.431*t)
            ring.append((x+r*cos(a),y+.026*sin(i*2.73+t),z+r*sin(a)))
        return ring
    loft("palm",[cross(-.051)]+[cross(k/32) for k in range(33)],True)
    for k in range(132):
        t=1.-(k+.5)/173
        x,y,z=trunk(t)
        r=radius(t)-.022
        with assembly((x,y,z),yaw=k*2.39996):
            extent=rng.uniform(.128,.361)*(.316+.684*t*t)
            tube("palm",(r-.029,0,0),(r+extent*.647,.129+extent*.322,0),.141,.073,n=6)
    for k in range(28 if young else 34):
        layer=k/(27 if young else 33)
        tint="frond" if layer<.488 else "pinna"
        if layer<.173:tint="husk"
        rise=-.44+5.009*layer+rng.uniform(-.54,.66)
        spread=(.891+2.139*sin(pi*(layer+.032)))*rng.uniform(.827,1.249)
        drop=1.536+.701*sin(pi*layer)+rng.uniform(-.271,.386)
        with assembly(trunk(.931+.091*layer),yaw=k*2.399963+rng.uniform(-.173,.173)):
            frond(rng,spread,rise,drop,tint)
    # Pendulous forked clusters reach beyond the skirt.
    for i in range(4 if not young else 2):
        with assembly(trunk(.973),yaw=rng.random()*tau):
            tube("husk",(0,0,0),(.793,.281,0),.052,.026,n=6)
            for j in range(7):
                x=rng.uniform(.763,1.083)
                z=rng.uniform(-.125,.121)
                start=(.78,.266,0)
                stop=(x,rng.uniform(-.54,-.31),z)
                tube("husk",start,stop,.011,n=5)
                for k in range(5):
                    mid=Vector(start).lerp(Vector(stop),.51+k*.121)
                    tube("ochre" if k%2 else "oxide",mid,mid+Vector((.035,-.082,.025)),.048,.039,n=7)
