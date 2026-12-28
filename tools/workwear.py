"""Tailor field gear to the dressed T-pose. All lengths below are metres."""
from math import cos, sin, tau
import numpy as np

from resident_mesh import BONES, unit

# Both the bind pose and the matching tool use this handedness.
WORK_HAND={
    "mary":"L","machinist":"R","hunter":"L","collier":"L","baker":"R",
    "weaver":"L","irrigator":"R","drover":"R","salvor":"L",
}

BRASS="c79452"
IRON="414140"
CANVAS="c1a278"
LEATHER="623a26"
RUSSET="882f1e"
PETROL="20605b"


def weave(size=1024):
    """Tileable, neutral linen with flecks, loose threads and sun bleaching."""
    rng=np.random.default_rng(516)
    def layer(nx,ny):
        x,y=np.arange(size)*nx/size,np.arange(size)*ny/size
        i,j=x.astype(int),y.astype(int)[:,None]
        swatch=rng.standard_normal((ny,nx)).astype("f")
        tx=x-i
        ty=y[:,None]-j
        a=swatch[j,i]*(1-tx)+swatch[j,(i+1)%nx]*tx
        b=swatch[(j+1)%ny,i]*(1-tx)+swatch[(j+1)%ny,(i+1)%nx]*tx
        return (1-ty)*a+ty*b
    grey=197+18*layer(5,5)+9*layer(23,23)+10*layer(52,61)+9*layer(113,96)
    grey+=10*layer(38,409)+12*layer(391,28)+17*layer(512,512)
    grey-=39*np.maximum(0,layer(113,117)-1.43)
    return np.clip(grey,55,255).astype('u1').tobytes()


def connected(corners, mask):
    """Grow a seed out to the seams of its connected garment panels."""
    while True:
        count=mask.sum()
        mask[corners[mask[corners].any(axis=1)]]=True
        if count==mask.sum():return mask


class Tailor:
    def __init__(self,pose,garment,eyes,name):
        self.pose=pose
        self.neck=pose.pos["Neck"][1]
        self.waist=pose.pos["Hips"][1]+.113
        self.chest=pose.pos["Chest"][1]
        self.shoulder=pose.pos["UpperArm.L"][1]
        self.eyes=pose.dress(eyes[2],eyes[5])[0] if eyes else None
        self.wind={}
        self.bolt=[]
        self.color=[]
        self.uv=[]
        self.tris=[]
        self.weights=[]
        v,idx,w=pose.dress(garment[2],garment[5])
        if name=="driver":self.cut_riding_coat(v,garment[4][:,:,0],idx,w)
        keep=((v[:,2]>.012)|(name=="driver"))&(v[:,1]>self.waist-.442)&(abs(v[:,0])<.24)
        self.cloth=v[keep]
        self.mix=np.zeros((len(self.cloth),len(BONES)))
        np.put_along_axis(self.mix,idx[keep],w[keep],axis=1)

    def height(self,x,y):
        # Fit over the front panels, interpolating across plackets and pockets.
        dist=(self.cloth[:,0]-x)**2+(self.cloth[:,1]-y)**2
        top=np.argpartition(dist,6)[:7]
        return np.max(self.cloth[top,2]-np.sqrt(dist[top])*.323)+.018

    def grid(self,colour,points,bone=None):
        m,n=len(points),len(points[0])
        p=np.array(points).reshape(-1,3)
        k=len(self.bolt)
        self.bolt.extend(p)
        self.uv.extend((p[:,:2]+p[:,2:3]*np.array([.474,.762]))*2.372)
        rgb=(np.array(list(bytes.fromhex(colour)))/255.)**2.2
        self.color.extend([np.minimum(1.,rgb*1.39)]*len(p))
        for j in range(m-1):
            for i in range(n-1):
                a=k+j*n+i
                self.tris.extend(((a,a+1,a+n),(a+n,a+1,a+n+1)))
        if bone:
            self.weights.extend([np.eye(len(BONES))[list(BONES).index(bone)]]*len(p))
        else:
            # Copy a blend of neighbouring garment weights to avoid snapping at the ribs.
            for x,y,z in p:
                d=(self.cloth[:,0]-x)**2+(self.cloth[:,1]-y)**2+(self.cloth[:,2]-z)**2
                near=np.argpartition(d,4)[:5]
                self.weights.append(np.average(self.mix[near],axis=0,weights=1/(d[near]+.00048)))

    def strip(self,colour,position,cols=6,rows=12,bone=None):
        self.grid(colour,[[position(i/cols,j/rows) for i in range(cols+1)] for j in range(rows+1)],bone)

    def cord(self,colour,path,radius,bone=None,segments=7):
        pts=np.array(path)
        forward=unit(pts[1]-pts[0])
        axis=np.eye(3)[np.argmin(abs(forward))]
        cross=unit(np.cross(forward,axis))
        piece=[]
        for i,pt in enumerate(pts):
            forward=unit(pts[min(i+1,len(pts)-1)]-pts[max(0,i-1)])
            other=unit(np.cross(forward,cross))
            cross=unit(np.cross(other,forward))
            piece.append([pt+radius*(cos(a)*cross+sin(a)*other) for a in np.linspace(0,tau,segments+1)])
        self.grid(colour,piece,bone)

    def button(self,colour,center,radius,depth=.003,bone=None):
        # Solid circular press stud with a rolled rim.
        rows=[]
        for t,r in [(0.,.01),(0.,.82),(.26,1.),(.77,1.),(.98,.85),(1.,.012)]:
            rows.append([np.array(center)+np.array([r*radius*cos(a),r*radius*sin(a),t*depth]) for a in np.linspace(0,tau,17)])
        self.grid(colour,rows,bone)

    def pocket(self,x,y,w,h,cloth,extra=.0):
        def pocket_pos(u,v,offset=.0):
            px=x+(u-.5)*w*(1-.147*max(0.,1.-v*6.))
            py=y+(v-.5)*h
            return px,py,self.height(px,py)+extra+offset+.009+.007*sin(u*3.14159)
        self.strip(cloth,pocket_pos,10,8)
        self.cord(CANVAS,[pocket_pos(u,.89,.002) for u in np.linspace(.0,1.,13)],.00165)
        for u in [.074,.926]: self.button(BRASS,pocket_pos(u,.937,.001),.003)
        return pocket_pos

    def apron(self,colour,trim):
        # Cut width and hem height from the wearer's hip and shoulder set.
        top=self.shoulder-.082
        bottom=self.waist-.414
        def seam(u,v):
            t=2*u-1
            lower=max(.0,1.-v*1.8)
            width=np.interp(v,[0.,.35,.56,.74,.92,1.],[.217,.201,.177,.139,.113,.112])
            y=bottom+(top-bottom)*v+(.005*sin(t*6.7)+.006*t)*lower
            x=t*width
            z=self.height(x,max(y,self.waist-.15))
            z=max(z,.123+.035*(1-t*t)) if y<self.waist-.08 else z
            z+=.009+.004*sin(t*9.2+y*3.1)+lower*(.027+.009*sin(t*14.2))
            return x,y,z
        self.strip(colour,seam,20,26)
        for u in [.023,.977]:
            self.cord(trim,[seam(u,v) for v in np.linspace(0.,1.,27)],.0036)
            x,y,z=seam(u,1.)
            self.button(BRASS,(x*.96,y-.019,z+.009),.008)
            path=[(x,y,z+.005)]
            for f in np.linspace(.1,.883,9):
                px=x*(1.-f*.172)
                py=y+(self.neck-y)*f
                path.append((px,py,max(.072,self.height(px,py))+.011))
            path.extend([(x*.878,self.neck+.012,.025),(x*.929,self.neck-.007,-.06),(x,self.neck-.156,-.092)])
            self.grid(trim,[[(xx+d,yy,zz) for d in (-.013,.013)] for xx,yy,zz in path],"Chest")
        for v in [.016,.98]:
            self.cord(trim,[seam(u,v) for u in np.linspace(0.,1.,25)],.00267)
        self.pocket(.0,top-.106,.135,.12,trim,.026)
        self.pocket(.04,self.waist-.098,.184,.118,colour,.038)

    def satchel(self,colour,direction,ammo=False):
        left=direction*.135
        bottom=self.waist-.114
        length=self.neck-bottom
        def strap(u,v):
            x=left*(1.14-1.92*v)+.06*(u-.5)
            y=bottom+length*v+.019*(u-.5)*direction
            return x,y,self.height(x,y)+.011
        self.strip(colour,strap,6,26)
        for u in [.11,.89]:
            self.cord(CANVAS,[strap(u,v) for v in np.linspace(.0,.963,28)],.00145)
        if ammo:
            for v in np.linspace(.262,.704,9):
                p=np.array(strap(.047,v))+[0.,0.,.008]
                q=np.array(strap(.939,v))+[0.,0.,.008]
                self.cord(BRASS,[p,q],.009,"Chest")
                self.cord(IRON,[q,q+(q-p)*.17],.006,"Chest")
                self.cord(LEATHER,[p*.63+q*.37,q*.65+p*.35],.0105,"Chest")
        else:
            buckle=strap(.5,.64)
            self.button(BRASS,buckle,.019,.005)
            self.button(IRON,np.array(buckle)+[0,0,.005],.012)
        bag=self.pocket(left*.79,bottom+.044,.175,.154,colour,.03)
        self.strip(LEATHER,lambda u,v:bag(u,.684+.311*v-.129*sin(tau*u*.5),.009),10,4)
        self.button(BRASS,bag(.5,.69,.012),.012)

    def spectacles(self,smoked=False):
        # Fit to the eye spheres of the specific head, including the nose bridge.
        left=self.eyes[self.eyes[:,0]>0]
        x,y,z=(left.min(0)+left.max(0))*.5
        z=left[:,2].max()+.016
        for side in [-1,1]:
            frame=[(x*side+.027*cos(a),y+.021*sin(a),z-.005*cos(a)*side) for a in np.linspace(0,tau,25)]
            self.cord(IRON,frame,.005 if smoked else .0023,"Head")
            self.cord(LEATHER,[((x+.026)*side,y+.003,z-.005),(.071*side,y+.005,z-.056),(.077*side,y+.001,z-.111)],.004,"Head")
            if smoked:self.button("38463f",(x*side,y,z-.007),.023,.006,"Head")
        self.cord(BRASS,[(-.009,y,z+.003),(0,y+.009,z+.009),(.009,y,z+.003)],.0027,"Head")

    def necklace(self,medical=False):
        for side in [-1,1]:
            pts=[]
            for u in np.linspace(0,1,24):
                y=self.neck-.23+.223*u
                x=(.085*sin(u*2.26)+(.005 if medical else .0))*side
                p=(x,y,self.height(x,y)+.019)
                pts.append(p)
                if not medical and u<.9:
                    self.button(BRASS if len(pts)%3 else PETROL,p,.006,.005,"Chest")
            pts.extend([(.07*side,self.neck+.017,.011),(.061*side,self.neck-.008,-.064),(0.,self.neck-.022,-.075)])
            self.cord(IRON if medical else BRASS,pts,.006 if medical else .0028,"Chest")
        if medical:
            y=self.neck-.23
            pts=[(.004,y,self.height(.004,y)+.02),(.052,y-.058,self.height(.052,y-.058)+.014),(.054,y-.129,self.height(.054,y-.129)+.016)]
            self.cord(IRON,pts,.005,"Chest")
            self.button("9a9b92",pts[-1],.026,.011,"Chest")
            self.button(IRON,np.array(pts[-1])+[0,0,.011],.019,.004,"Chest")
        else:
            pt=(0.,self.neck-.23,self.height(0,self.neck-.23)+.022)
            self.button(BRASS,pt,.026,.007,"Chest")
            self.button("318f87",np.array(pt)+[0,0,.007],.017,.008,"Chest")

    def wrap(self,colour,size=1.):
        # Three lapped folds, open under the jaw and gathered behind one shoulder.
        for i in range(3):
            def rim(u,v):
                a=u*tau
                sag=max(0.,sin(a+.32-i*.237))**2
                wrinkle=.0035*cos(a*5+i)+.0025*sin(a*12+v*1.8+i)
                radius=.103-.011*i+.011*sin(3.1416*v)-.008*v+wrinkle
                y=self.neck+size*(-.061+i*.024+.057*v-.072*sag+.012*cos(2*a+v+i)+wrinkle)
                return (size*(radius+.014)*cos(a),y,size*(radius+.011+.045*sag)*sin(a)+.016)
            self.strip(colour,rim,42,7,"Chest")
            self.cord(CANVAS if i==0 else colour,[rim(u,.062) for u in np.linspace(.0,1.,51)],.0029,"Chest")
        def tail(u,v):
            ripple=sin(u*tau*1.8+v*3.)
            return (.1*size+u*.053-.032*v+.012*ripple,self.neck-.019-(.188+.049*u)*v,.064+.087*v+.018*ripple+.006*sin(14*v))
        self.strip(colour,tail,8,18,"Chest")

    def cut_riding_coat(self,xyz,corners,joints,weights):
        # Take in the waist and cuffs, leaving the shoulders full. The legs
        # taper into the boot shafts instead of falling over the heels.
        x,y,z=xyz.T
        waist=np.clip(1.-np.abs(y-1.03)/.337,0.,1.)
        z-=.024*waist
        x*=1.-.121*waist
        shin=np.clip((.428-y)/.159,0.,1.)
        x-=.39*shin*(x-np.sign(x)*.116)
        z*=1.-.383*shin
        cuff=np.clip((np.abs(x)-.486)/.218,0.,1.)
        y-=.228*cuff*(y-1.438)
        z-=.208*cuff*(z-.035)
        # Compressed cloth at the elbows. The diagonal creases are in
        # the bind mesh, so they turn with the sleeve in either camera.
        arm=np.abs(x)
        angle=np.arctan2(y-1.438,z-.021)
        folds=np.sin(98.*arm+2.34*np.sin(angle))+.43*np.cos(76.*arm-2.*angle)
        fullness=.073*folds*np.exp(-((arm-.449)/.128)**2)*np.clip((arm-.258)/.09,0.,1.)
        # On top of the sleeve the cloth is in tension. Under the elbow,
        # a fold bells out above the forearm band and tucks back under it.
        edge=arm-.507-.019*np.cos(angle)
        fullness+=.067*np.exp(-(edge/.031)**2)-.037*np.exp(-((edge-.034)/.021)**2)
        fullness-=.03*np.exp(-((arm-.34)/.098)**2)
        y+=fullness*(y-1.438)
        z+=fullness*(z-.021)
        # The leather insignia strap and bracer cinch the cloth. In each
        # band the cloth follows the same bone, easing back to the sleeve
        # weights before the elbow. Measurements match the fitted kit.
        for bone,mid,half,radius,forward in [
                ("UpperArm.R",.132,.023,.072,.0), ("LowerArm.R",.194,.046,.054,.028)]:
            origin=self.pose.pos[bone]
            along=origin[0]-x
            t=np.clip((half+.043-np.abs(along-mid))/.03,0.,1.)
            t=t*t*(3.-2.*t)
            yy=y-origin[1]
            zz=z-origin[2]-forward
            scale=t*(np.minimum(1.,radius/np.maximum(.001,np.hypot(yy,zz)))-1.)
            y+=scale*yy
            z+=scale*zz
            follows=(joints==list(BONES).index(bone))
            if np.any((t>0.) & ~follows.any(axis=1)):
                raise ValueError("Sleeve binding outside "+bone)
            weights+=(follows-weights)*t[:,None]
        # Tuck the straight jacket hem into the belt. The split tails
        # replace it below the waist; the overlapping trousers stay put.
        pants=connected(corners,y<.56)
        lower=~pants & (y<1.128)
        tuck=(1.128-y[lower])/.24
        y[lower]+=.122*tuck
        x[lower]*=1.-.122*tuck
        z[lower]*=1.-.118*tuck
        return pants

    def cap(self,colour,form):
        left=self.eyes[self.eyes[:,0]>0]
        _,h,_=(left.min(0)+left.max(0))*.5
        back=left[:,2].max()-.098
        # Fit headwear to the eye line, with the band clear of the eyebrows.
        rock=form=="helmet"
        fisherman=form=="watch"
        wide=form=="straw"
        radius=.107 if rock else .101
        base=h+(.051 if wide else .037)
        def crown(a,t):
            s=t*tau*.25
            dr=.002*cos(8*a+sin(t*5))*(0 if rock else 1.)
            r=(radius+dr)*cos(s)**(.717 if rock else .529)
            return (cos(a)*r,base+.107*sin(s)+.004*sin(a*2)+.018*float(fisherman),back+sin(a)*r*1.234)
        self.strip(colour,lambda u,v:crown(u*tau,v),38,14,"Head")
        if not fisherman:
            def brim(a,t):
                # The front of the pressed straw brim curls down slightly.
                f=max(.0,sin(a))
                extra=.083+.011*sin(3*a+1.) if wide else (.014+.031*f**2 if rock else .008+.066*f**3)
                r=radius-.007+extra*t
                ripples=float(wide)*(.018*cos(2*a)+.036*f)+.003*sin(7*a)
                return (r*cos(a),base+.003*sin(2*a)+t*(ripples-.015*f),back+(r+.022)*sin(a))
            self.strip(colour,lambda u,v:brim(u*tau,v),46,8,"Head")
            self.cord(colour,[brim(a,1.) for a in np.linspace(0,tau,51)],.005,"Head")
        band="352f2b" if rock else "984e27" if wide else "25454c"
        def hem(a,t):
            f=.008*sin(12*a)*float(fisherman)
            r=radius+.006+.003*sin(t*tau*.5)+.113*f
            return (r*cos(a),base-.011+t*(.052 if fisherman else .026)+.005*sin(a*2),back+sin(a)*r*1.227)
        self.strip(band,lambda u,v:hem(tau*u,v),52,8,"Head")
        for v in [.0,1.]:
            self.cord(BRASS if wide else band,[hem(a,v) for a in np.linspace(0,tau,57)],.003,"Head")
        if rock:
            peak=base+.047
            self.button(IRON,(0,peak,back+.115),.041,.025,"Head")
            self.button(BRASS,(0,peak,back+.139),.034,.008,"Head")
            self.button("f3ecc6",(0,peak,back+.148),.026,.006,"Head")
            for a in [0.,tau*.25,tau*.5,tau*.75]:
                self.cord(colour,[crown(a,t) for t in np.linspace(.12,.99,15)],.005,"Head")

    def shade(self,colour):
        # A three-turn gauze head wrap. The loose end falls behind the right ear.
        left=self.eyes[self.eyes[:,0]>0]
        h=left[:,1].mean()
        z=left[:,2].max()-.092
        for j in range(5):
            def fold(u,v):
                a=u*tau
                r=.114+.011*sin(v*tau*.5)-.005*j
                if j==4:r*=max(.013,1.-v*v)
                y=h+.019+.016*sin(a)+.024*j+.043*v+.009*cos(3*a+j)
                return (r*cos(a),y,z+r*1.149*sin(a))
            self.strip(colour,fold,44,6,"Head")
            self.cord("d9b072" if j in (0,3) else colour,[fold(u,.097) for u in np.linspace(0,1.,45)],.0029,"Head")
        def loose(u,v):
            a=tau*(.413+u*.217)
            ripple=.014*cos(5.*u+4.7*v)+.008*cos(u*16+v*4.9)
            return ((.127+.031*v+ripple)*cos(a),h+.068-v*(.303+.043*cos(4*u)),z+(.129+.037*v)*sin(a)-.096*v+ripple)
        self.strip(colour,loose,22,24,"Head")

    def overalls(self,tape):
        for s in [-1,1]:
            def web(u,v):
                y=self.waist+(.015+(self.shoulder-self.waist)*v)
                x=s*(.12+.041*(u-.5)+.005*cos(7*v))
                return x,y,self.height(x,y)+.023
            self.strip("4b4035",web,5,33)
            for v in [.56,.81]:
                self.strip(tape,lambda u,t:np.array(web(u,v+.042*t))+[0,0,.003],6,3)
            self.button(BRASS,web(.5,.473),.012,.009)

    def fit(self,name):
        if name=="driver":
            from hunter import outfit
            outfit(self)
        elif name=="smith":
            self.apron("573825","382922")
            self.spectacles(True)
        elif name=="doctor":
            self.necklace(True)
            pocket=self.pocket(-.077,self.chest+.094,.094,.099,"d7d6bf")
            for w,h in [(.16,.573),(.57,.16)]:
                self.strip(PETROL,lambda u,v:pocket(.5+w*(u-.5),.474+h*(v-.5),.004),4,4)
        elif name=="innkeeper":
            self.apron("c9b695","876c47")
        elif name=="broker":
            self.necklace()
            self.wrap("89412a",.861)
        elif name=="mary":
            self.satchel("5b482f",1)
            self.wrap("54756b",.948)
        elif name=="hunter":
            self.satchel("503029",-1,True)
            self.wrap("923c29")
        elif name=="grocer":
            self.apron("646044","473a2a")
        elif name=="cook":
            self.apron("bfac87","8a4b35")
            self.wrap("88472d",.836)
        elif name=="fitter":
            self.spectacles()
            self.satchel("483c2d",1)
        elif name=="profiteer":
            self.spectacles()
            self.satchel("533a22",-1)
        elif name=="machinist":
            patch=self.pocket(-.02,self.chest+.061,.143,.115,"665138",.012)
            for u,c in zip([.19,.32,.71],["ae5428","68675e",IRON]):
                start=patch(u,.93,-.003)
                self.cord(c,[start,np.array(start)+[.003,.073,.001]],.007,"Chest")
        elif name=="collier":
            self.cap("c58928","helmet")
            self.overalls("dc9036")
            self.pocket(0,self.chest+.02,.133,.131,"514b3e",.017)
        elif name=="baker":
            self.apron("d7be8e","936748")
            self.spectacles()
            self.wrap("973b2e",.779)
        elif name=="weaver":
            self.shade("355463")
            self.necklace()
            self.wrap("82422c",.83)
        elif name=="drover":
            self.shade("bc9c76")
            self.wrap("28464d")
            self.satchel("463629",1)
        elif name=="irrigator":
            self.cap("ae8855","straw")
            self.satchel("865a35",-1)
            self.necklace()
        elif name=="salvor":
            self.cap("2d494f","watch")
            self.overalls("dac498")
            self.spectacles()
            self.wrap("483d2e",.862)
        return self.take_mesh()

    def take_mesh(self):
        """Finish one material and start fresh vertex indices for the next."""
        if not self.bolt:return None
        w=np.array(self.weights)
        idx=np.argsort(-w,axis=1)[:,:4]
        values=np.maximum(np.take_along_axis(w,idx,axis=1),0.)
        mesh=(np.array(self.bolt),np.array(self.uv),np.array(self.tris),
              idx,values/values.sum(1,keepdims=True),np.array(self.color))
        for buffer in (self.bolt,self.uv,self.tris,self.weights,self.color):
            buffer.clear()
        return mesh
