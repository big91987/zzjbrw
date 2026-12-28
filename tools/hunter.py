"""Fitted coat and swept locks for the playable hunter. Coordinates in metres."""
from math import cos, pi, sin, tau
import numpy as np

from resident_mesh import BONES, unit
from hunter_face import scalp


def hair(body):
    # Cubic centre lines and tapered, ridged cross-sections. Work in cm
    # relative to the skull pivot, with +Z pointing towards the face.
    origin=body.pose.pos["Head"]

    def lock(path,width,thick,colour,across=(1.,0.,0.),*,parted=False):
        a,b,c,d=np.array(path)*.01
        first=len(body.bolt)
        rings=[]
        shades=[]
        for v in np.linspace(0.,1.,16):
            t=1.-v
            p=a*t**3+3*b*t*t*v+3*c*t*v*v+d*v**3
            tangent=unit((b-a)*t*t+2*(c-b)*t*v+(d-c)*v*v)
            n=unit(np.cross(tangent,across))
            wide=unit(np.cross(n,tangent))
            r=.01*(.65+.46*sin(v*pi))*(1.-v**1.98)+.00006
            # Taper the root at the part or bury it in the scalp.
            if parted:
                r*=.19+.81*sin(min(v*3.12,1.)*pi*.5)
            else:
                ease=max(0.,1.-v*4.8)**2
                p-=ease*(p-[0.,.046,0.])*.41
                r*=1.-.98*ease
            row=[]
            for a0 in np.linspace(0,tau,13):
                k=a0+.335*v
                ridge=1.+.057*sin(5.*k+.69*v)
                q=p+ridge*r*(width*cos(k)*wide+thick*sin(k)*n)
                row.append(origin+q)
                shades.append((.53+.48*sin(v*2.57))*(.92+.146*sin(a0*3.)+.082*cos(a0)))
            rings.append(row)
        body.grid(colour,rings,"Head")
        # Index the strand across its ridges and from root to tip.
        body.uv[first:]=[(j/12.,v) for v in np.linspace(0.,1.,16) for j in range(13)]
        body.color[first:]=np.minimum(1.,np.array(body.color[first:])*np.array(shades)[:,None]*[.713,.615,1.11])

    # The crest rises from the part over the right temple. A few broad
    # overlapping locks carry the silhouette, even from the chase camera.
    body.grid("73141a",origin+scalp(),"Head")
    roots=len(body.bolt)
    for i in range(-2,3):
        x=i*2.89
        lock([(x*.52,9.,6.),(x-1.76,18.,7.9),(x+1.23,18.94,-6.72),
              (x*1.24+3.45,17.1-1.08*abs(i),-10.1+.33*abs(x))],
             4.12,3.22,["ac1b16","d72516","e4311a","c5231a","d22016"][i+2])
    # The nape is a close underlayer, covered by two swept planes from
    # the crown. Keep the roots underneath each other on the chase side.
    for i in range(-2,3):
        x=i*2.86
        end=[-4.68,-2.88,-4.51,-1.78,-3.39][i+2]
        lock([(x*.74,6.,-3.92),(x*1.2+1.27,4.27,-11.6),
              (x-.97,-2.57,-11.1),(x*1.14+.83+.53*sin(i),-5.28+.85*sin(2.81*i+.36),-8.53)],
             2.72,1.75,"8e1715")
        lock([(x*.72,11.42,-4.82),(x*1.19-2.44,8.71,-12.27),
              (x*1.43-1.76,1.19,-13.72),(x*1.21+1.19+1.29*sin(i*2.),end,-10.59+.54*i)],
             3.49,2.37,["aa1b13","ab1a14","b61c13","ad1911","a31a16"][i+2])
    crown=(-5.52,13.61,-7.05)
    lock([crown,(-4.36,18.66,-9.6),(3.83,17.18,-10.3),(6.9,19.95,-3.92)],
         2.96,2.12,"cc2114",(0.,1.,.0),parted=True)
    lock([crown,(-.97,19.34,-11.71),(8.38,13.17,-10.92),(11.77,16.88,-7.68)],
         3.34,2.22,"de2716",(0.,1.,.0),parted=True)
    lock([crown,(-8.89,12.22,-8.72),(-10.7,5.21,-7.8),(-13.42,7.53,-3.74)],
         2.72,1.81,"a21c12",(0.,1.,.2),parted=True)
    lock([crown,(-.14,17.97,-14.8),(6.18,9.19,-14.57),(13.,11.61,-11.52)],
         3.71,2.37,"c51f16",(0.,1.,.13),parted=True)
    lock([crown,(1.42,15.76,-12.99),(5.51,3.78,-16.52),(11.87,4.34,-12.83)],
         3.95,2.31,"cc2317",(.85,.85,.0),parted=True)
    lock([crown,(-2.44,12.86,-15.99),(-1.37,4.57,-15.79),(4.71,1.78,-14.46)],
         3.81,2.09,"bd2014",(1.,.41,.0),parted=True)
    lock([crown,(-8.58,9.63,-10.12),(-6.23,3.27,-15.44),(.12,1.7,-14.34)],
         2.96,1.91,"ac1b12",(1.,.15,.0),parted=True)
    lock([crown,(-.74,16.29,-14.02),(2.99,11.41,-16.54),(1.5,6.17,-17.1)],
         2.9,1.71,"dd2715",(1.,1.,.08),parted=True)
    lock([crown,(-7.96,11.97,-12.58),(-5.24,9.47,-16.6),(-.74,8.14,-16.21)],
         2.31,1.71,"da2514",(1.,1.,.0),parted=True)
    for side in (-1.,1.):
        # Fan outward into upward-facing hooks. Keep an exposed ear and
        # a pointed sideburn in front of the hinges of the brow plate.
        sweep=1.134 if side>0. else .978
        for j,(y,dx,dy,dz,width,hue) in enumerate([
            (12.72,13.4,18.3,-8.2,4.13,"e12613"),
            (10.71,14.7,14.35,-11.9,4.11,"c92015"),
            (7.51,13.65,9.73,-14.51,3.79,"d82917"),
            (5.16,12.36,6.05,-13.3,3.01,"b31a13"),
            (2.41,10.49,2.53,-12.95,2.27,"95161a"),
            (.13,8.63,-1.75,-10.2,2.39,"951417")]):
            x=side*(5.95-.16*j)
            tip=side*dx*sweep
            lock([(x,y-1.6,6.27-1.64*j),(x*1.52,y+2.31,6.04-1.82*j),
                  (tip*.82,y-3.65,dz*.72),(tip,dy+side*.34,dz)],
                 width,2.13-.064*j,hue,(0.,1.,.46))
            if j==2:
                lock([(x,y-.97,5.61),(x*1.55,y+2.15,4.58),
                      (tip*.89,y-1.45,dz*.51),(tip*.918,dy+.32,dz*.82)],
                     1.13,.77,"ee3522",(0.,1.,.45))
        lock([(5.93*side,8.33,1.6),(9.34*side,5.81,-4.2),(8.17*side,1.44,-8.7),
              (10.21*side,2.97,-12.12)],2.09,1.43,"a71919",(0.,1.,.16))
        # A short temple tuft hugs the ear. The longer crescent follows
        # the cheek in front of it and peels away under the earlobe.
        lock([(6.02*side,9.45,4.4),(8.46*side,7.81,5.44),(8.44*side,3.6,4.57),
              (7.11*side,.97,3.74)],1.79,1.29,"9e1916",(0.,0.,1.))
        lock([(5.37*side,10.36,8.34),(7.39*side,5.31,7.16),
              (12.48*side,2.4,4.1),(9.27*side,-2.13+side*.4,2.97)],1.41,1.03,"cf2317")
        lock([(4.06*side,8.2,-1.9),(7.86*side,5.46,-8.6),(7.02*side,-2.17,-7.94),
              (8.58*side,-3.86,-6.03)],2.28,1.31,"a41a12")
        lock([(5.55*side,3.17,-1.69),(7.31*side,1.28,-2.23),(6.05*side,-3.52,-1.83),
              (7.57*side,-5.81,-.71)],1.48,.88,"a01b11")
    # A single swept fringe crosses the guard outside the centre crest.
    # Keep the metal and the tattoo visible between the two front locks.
    part=(-3.16,11.09,10.87)
    lock([part,(-7.93,16.88,13.14),(-3.87,22.47,7.6),(1.79,24.78,1.8)],3.67,2.16,"e12a16",parted=True)
    lock([part,(-8.71,14.37,11.37),(-10.33,16.62,7.4),(-8.42,19.92,6.)],2.16,1.52,"b42118",parted=True)
    lock([part,(-2.68,18.61,11.47),(3.98,17.75,8.3),(8.47,22.52,-.71)],3.56,2.39,"e32e17",(0.,1.,.21),parted=True)
    lock([part,(1.96,19.73,13.87),(8.57,12.38,7.2),(14.41,18.25,-3.36)],3.48,2.37,"dd2115",(0.,1.,0.),parted=True)
    lock([part,(2.88,16.63,13.31),(7.63,9.17,5.35),(11.14,13.51,-1.61)],2.48,1.63,"af1714",(0.,1.,.37),parted=True)
    lock([part,(.82,18.56,14.21),(6.36,7.41,11.3),(12.98,8.32,4.77)],2.46,1.57,"ce2416",(0.,1.,-.24),parted=True)
    lock([part,(1.04,16.32,13.58),(6.72,8.68,9.51),(8.46,3.15,6.94)],1.79,1.09,"bf2116",parted=True)
    lock([part,(-1.73,16.25,13.86),(.98,6.63,13.68),(5.9,5.69,9.28)],1.44,.88,"f53720",parted=True)
    lock([part,(-8.22,15.97,13.62),(-9.03,7.52,9.38),(-5.74,2.99,8.23)],1.77,1.18,"d12116",parted=True)
    lock([(1.8,9.3,5.68),(9.46,11.7,8.31),(10.34,9.53,3.72),(14.21,13.11,-4.01)],3.13,1.87,"c01b12",(0.,1.,.19))
    lock([(-5.6,10.57,9.16),(-10.76,12.76,8.47),(-11.8,11.49,3.62),(-13.3,14.48,-1.23)],2.21,1.54,"d92219")
    lock([(-6.4,8.51,4.55),(-10.42,10.97,6.79),(-11.48,5.38,2.58),(-14.12,8.65,-1.43)],2.46,1.43,"b91a11",(0.,1.,.13))
    # Use the same wind sample as the hem. The scalp and lock roots
    # remain anchored. Long tips lift on a run, the fringe stays clear
    # of the eyes and forehead guard.
    mesh=body.take_mesh()
    x,y,z=(mesh[0]-origin).T
    weight=mesh[1][:,1]**2.8
    weight[:roots]=0.
    weight*=np.clip((.126-z)*8.4,.13,1.)
    swing=np.sin(33.*x+43.*y)
    trail=np.column_stack((.004*swing,.007+.004*np.cos(37.*z),-.017+.002*swing))
    gust=np.column_stack((.006*np.cos(27.*y),.006*swing,.003*np.sin(43.*z)))
    return (*mesh,{"Trail":trail*weight[:,None],"Gust":gust*weight[:,None]})


def coat(body):
    # All dimensions are in the bind pose. The collar follows the ribcage
    # independently of the jaw, the split below the belt follows the hip.
    seam="462b25"

    def front(x,y):
        return .17+.006*cos(9.*(y-1.25))-.063*((y-1.28)/.298)**2-.057*(x/.195)**2

    def chest(u,v):
        x=(u-.5)*(.144+.049*v)
        y=1.044+v*(.422+.053*abs(2*u-1.))
        return x,y,front(x,y)+.021-.014*v**7

    def back(x,y):
        depth=np.interp(y,[1.,1.2,1.28,1.4,1.44,1.48,1.52],[.164,.164,.15,.145,.134,.117,.099])
        return -depth-.004+(.074-.032*np.clip((y-1.22)/.13,0.,1.))*(x/.175)**3

    def anchor_front(start):
        # The placket, lapels and piping meet a chest-bound facing.
        # Borrowing upper sleeve weights at that seam opens a gap as
        # soon as an arm moves. Preserve the drape below the ribs.
        y=np.asarray(body.bolt[start:])[:,1]
        t=np.clip((y-1.29)/.16,0.,1.)
        t=t*t*(3.-2.*t)
        weights=np.asarray(body.weights[start:])*(1.-t[:,None])
        weights[:,list(BONES).index("Chest")]+=t
        body.weights[start:]=weights

    first=len(body.bolt)
    body.strip("381e20",chest,18,26)
    anchor_front(first)
    # Fit a continuous dark lining from the upper chest to the neck.
    # The shoulder seam and the turn of the lapel can pull apart when
    # the wearer reaches forward. There must still be cloth underneath.
    def mantle(u,v):
        a=tau*(.5-u)
        return ((.164-.098*v)*sin(a),1.414+.144*v-.037*v*max(.0,cos(a)),
                .002+(.14-.066*v)*cos(a))
    body.strip("462925",mantle,44,10,"Chest")
    # Leather harness across the ribbed undershirt. Recess each end beneath
    # the lapels so the straps stay attached while the shoulders rotate.
    for s in (-1,1):
        def strap(u,v):
            x=s*(-.067+.145*v)
            y=1.178+.131*v+.039*u+(.094 if s<0 else .0)
            return x,y,front(x,y)+.026+.006*sin(pi*u)+.008*(s>0)
        body.strip("60372d" if s>0 else "502a25",strap,7,19)
        for u in [0.,1.]:
            body.cord("281718",[strap(u,t) for t in np.linspace(.0,1.,21)],.0028)
        for v in [.433,.538]:
            body.cord("ad8762" if s>0 else "321815",
                      [np.array(strap(u,v))+[.0,.0,.002] for u in np.linspace(.0,1.,9)],.0032)

    def rear(u,v):
        x=.145*(2.*u-1.)
        y=1.011+.405*v
        return x,y,back(abs(x),y)-.002*cos(14.*u)*sin(pi*v)
    body.strip("8c6247",lambda u,v:rear(1.-u,v),36,29)
    body.cord("5c3d31",[rear(.5,v) for v in np.linspace(.0,1.,28)],.0026)

    for i in [-1,1]:
        def panel(dye,fn,n,m,bone=None,back=False):
            body.strip(dye,lambda u,v:fn(1.-u if (i<0)!=back else u,v),n,m,bone)

        # The inner stand wraps the nape. Above the break line both
        # layers fold out into a point, with a lower notch at the throat.
        def collar(u,v,inset=.0):
            a=2.537*u-.966
            point=max(.0,1.-abs(u-.294)*3.4)
            fold=max(.0,(v-.59)/.41)
            throat=max(0.,1.-u/.241)
            # Carry the thickness around the turned edge. An inward-only
            # offset at the wing tip would put the lining below the wool.
            turn=2.*fold*point
            r=.086+(.023+.016*throat)*v+.011*sin(pi*u)+(.023*v+.033*fold)*point-inset*cos(turn)
            y=1.437+(.135+.054*point+.011*sin(tau*u)+.031*sin(pi*u)-.041*throat)*v-.056*point*fold**2+inset*sin(turn)
            return i*r*cos(a),y,-.006-r*sin(a)
        for start,end,dye in [(0.,.59,"ad886f"),(.59,1.,"e4cba8")]:
            panel(dye,lambda u,v:collar(u,start+(end-start)*v),35,8,"Chest")
            panel("432224",lambda u,v:collar(u,start+(end-start)*v,.004),35,8,"Chest",True)
        body.cord("372420",[collar(t,1.,.0015) for t in np.linspace(.0,1.,52)],.0032,"Chest")
        body.cord("6a4131",[collar(t,.59,-.001) for t in np.linspace(.0,1.,52)],.0017,"Chest")
        body.cord("40271c",[collar(.0,t,.002) for t in np.linspace(0.,1.,16)],.0033,"Chest")

        def lapel(u,v):
            y=1.107+.407*v-.053*u*v
            reach=np.interp(v,[.0,.38,.71,.768,.79,.94,1.],[.005,.065,.109,.084,.099,.059,.045])
            x=(.026+.04*v+.013*sin(4.*v)+.02*v**2+u*reach)*i
            z=front(x,y)+.036+.021*sin(pi*u)+.005*cos(10*v)+.008*v**4
            return x,y,z
        first=len(body.bolt)
        panel("cdb89e",lapel,14,42)
        for u in [0.,1.]:
            path=[lapel(u,v) for v in np.linspace(0.,1.,43)]
            body.cord(seam,path,.0036)
            body.cord("dfbd89",np.array(path)+[-.004*i*u,0.,.003],.00155)
        anchor_front(first)
        for v in [.202,.328,.474]:
            body.button("b98c62",np.array(chest(.5+i*.295,v))+[0.,0.,.006],.0046)

        def facing(u,v):
            a=np.array(lapel(u,1.))
            b=np.array(collar(.236*u,.771-.172*u))
            return (1.-v)*a+v*b+[.0,.006*sin(v*pi),.012*sin(v*pi)]
        panel("b69879",facing,14,12,"Chest")
        for u in [0.,1.]:
            body.cord(seam,[facing(u,v) for v in np.linspace(0.,1.,15)],.0034,"Chest")
        def gusset(u,v):
            shoulder=np.array(collar(.54-.31*u,.094+.464*u))
            edge=np.array(facing(1.,u))
            return (1.-v)*shoulder+v*edge+np.array([.011*i,.012,.012])*sin(v*pi)
        panel("89634b",gusset,12,9,"Chest")

        def yoke(u,v):
            x=.176*u
            y=1.372-.042*(1.-abs(u*2.-1.))
            y+=(1.493-.035*u-y)*v
            return i*x,y,back(x,y)-.013+.021*u**8+.027*v**11
        panel("b1845f",yoke,26,15,back=True)
        for v in [.0,.072]:
            body.cord(seam if v==.0 else "d3aa77",[yoke(u,v) for u in np.linspace(0.,1.,27)],.0038 if v==.0 else .0018)
        stud=np.array(yoke(.741,.24))
        body.button("473025",stud,.009,-.004)
        body.button("c69a5b",stud-[0.,0.,.004],.006,-.003)
        body.cord("573927",[rear(.5+i*(.336-.079*sin(t*pi)),t) for t in np.linspace(.0,.816,21)],.0027)

        def skirt(u,v,inset=.0):
            # A true centre vent, rather than a line painted down a cone.
            gap=.007+.215*max(.0,(v-.193)/.807)**1.27
            a=-pi*.5+gap+(2.61-gap)*u
            r=.193+.045*v+.007*cos(14*u+2*v)*v-inset
            y=1.066-v*(.324-.143*u-.019*sin(2.*pi*u))
            return i*r*cos(a),y,r*.856*sin(a)-.038*v+.009*cos(19*u)*v
        panel("996c4d",skirt,36,17,"Hips")
        panel("553028",lambda u,v:skirt(u,v,.004),36,17,"Hips",True)
        for edge in [0.,1.]:
            body.cord("42281f",[skirt(edge,v,.002) for v in np.linspace(0.,1.,18)],.0044,"Hips")
        body.cord("503328",[skirt(u,1.,.002) for u in np.linspace(0.,1.,37)],.0048,"Hips")
        body.cord("c49465",[skirt(u,.962) for u in np.linspace(0.,1.,37)],.0019,"Hips")
        body.cord("764738",[skirt(.341+.031*v,v) for v in np.linspace(0.,1.,18)],.0024,"Hips")

        # Flared rolled cuffs sit above the gauntlet, not over the hand.
        x0=.602 if i>0 else .529
        bone="LowerArm.L" if i>0 else "LowerArm.R"
        def cuff(u,v):
            a=tau*u*i
            x=x0+v*(.065+.008*cos(a))
            r=.071+.002*v+.002*sin(pi*v)
            return i*x,1.437+r*cos(a),.026+r*sin(a)
        body.strip("ab8461",cuff,32,7,bone)
        for v in (.0,.96):
            body.cord("593328",[cuff(u,v) for u in np.linspace(.0,1.,33)],.003,bone)
        body.cord("d4b284",[cuff(u,.863) for u in np.linspace(.0,1.,33)],.0014,bone)

    for k in range(15):
        x=-.061+.0087*k
        y=1.347+.014*(x/.062)**2
        z=front(x,y)+.038
        path=[(x+.0056*cos(t),y+.003*sin(t)*(k%2),z+.003*sin(t)*(1-k%2)) for t in np.linspace(0.,tau,12)]
        body.cord("a68d71",path,.00134,segments=5)


def boots(body):
    # Cross-sections of a riding boot in millimetres. The ball of the foot
    # is broader than the heel. The arch clears the ground between them.
    for side in (-1.,1.):
        bone="Foot.L" if side>0. else "Foot.R"
        center=body.pose.pos[bone][0]
        def ring(y,half,rear,toe,roundness=.78):
            points=[]
            for a in np.linspace(.0,-tau,41):
                s,c=sin(a),cos(a)
                z=(rear+toe)*.5+(toe-rear)*.5*np.copysign(abs(s)**roundness,s)
                x=half*np.copysign(abs(c)**roundness,c)
                x*=1.-.122*max(.0,-s)*max(.0,1.-y/95.)
                turn=max(0.,(z-126.)/86.)**2
                arch=max(.0,1.-abs(z-48.)/43.)**1.55
                lift=13.*turn + max(.0,1.-y/35.)*14.*arch
                points.append([center+.001*x,.001*(y+lift),.001*z])
            return np.asarray(points)
        def leather(tint,sections):
            body.grid(tint,[ring(*section) for section in sections],bone)

        # Rounded outsole, heel, welt, toe and a soft flex zone at the ankle.
        leather("211c1d",[(.001,1,-9.,-7.),(0.,55,-64,210),(3,60,-67,215),
                         (15,60,-67,215),(19,58,-66,213),(22,56,-65,211)])
        leather("452b20",[(18,57,-65,212),(20,61,-68,215),(27,60,-67,214),(30,56,-65,210)])
        body.cord("946946",ring(24,60,-68,214),.00135,bone)
        leather("57332a",[(26,56,-64,211),(34,57,-64,210),(52,54,-61,201),
                          (64,52,-58,184),(72,51,-57,151),(89,49,-56,106),
                          (111,51,-54,80),(132,56,-54,74),(149,53,-53,68),
                          (161,55,-57,72),(172,53,-54,69),(215,58,-59,73),
                          (277,65,-64,79),(322,69,-69,83),(367,73,-71,86)])
        # Curved cap with a separate leather piping line and two backstays.
        cap=[ring(*row)[24:37] for row in [(28,58,-66,213),(36,58,-65,211),
              (52,55,-61,204),(65,53,-58,187),(74,52,-57,159)]]
        body.grid("48332c",cap,bone)
        body.cord("271e1b",cap[-1],.0024,bone)
        for edge in [0,-1]:
            body.cord("38251e",[row[edge] for row in cap],.0021,bone)
        for col in [7,13]:
            body.cord("33201c",[ring(*row)[col] for row in [
                (30,58,-66,209),(75,53,-60,143),(119,54,-56,76),(159,56,-58,72),
                (219,60,-62,74),(278,66,-66,78),(367,74,-73,86)]],.0021,bone)

        for y,w,rear,toe in [(108,54,-57,88),(262,65,-66,78),(326,71,-72,84)]:
            leather("30201e",[(y-18,w-2,rear+1,toe),(y-13,w+5,rear-6,toe+6),
                               (y+12,w+6,rear-7,toe+5),(y+16,w+1,rear,toe)])
            leather("754833",[(y-11,w+6,rear-7,toe+7),(y+10,w+7,rear-8,toe+6)])
            # A rectangular keeper follows the curvature of the calf.
            def buckle(u,v):
                a=(1.11+u*.296)*side
                return np.array([center+(w+9)*.001*cos(a),
                                 (y+v*14.)*.001, .001*(toe+9)*abs(sin(a))])
            path=[buckle(u,v) for u,v in [(-1.,-1.),(.0,-1.),(1.,-1.),(1.,1.),(.0,1.),(-1.,1.),(-1.,-1.)]]
            body.cord("b69b77",path,.0036,bone)
            body.cord("977453",[buckle(-.9,.0),buckle(.37,.0)],.0023,bone)
        leather("351e1a",[(351,72,-72,85),(357,77,-76,89),(372,77,-76,89),
                          (377,74,-74,87),(377,64,-62,72)])
    return body.take_mesh()


def outfit(body):
    body.locks=hair(body)
    coat(body)
    # Only the lower coat catches air. Keep the belt and lapels fixed.
    p=np.array(body.bolt)
    t=np.clip((1.061-p[:,1])/.36,0.,1.)
    x=p[:,0]
    back=np.clip((.16-p[:,2])/.171,0.,1.)
    body.wind["Trail"]=np.column_stack((x*.124,t*.062*back,-.143*t*back))*t[:,None]
    body.wind["Gust"]=np.column_stack((.022*np.sin(36*x),.016*np.cos(22*x),.023*np.sin(39*x)))*(t*t)[:,None]
