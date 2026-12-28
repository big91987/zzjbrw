"""Rework the supplied Shiba mesh, keeping its skin, gait and animation clips.

Distances in the construction functions are millimetres in the animal's rest
pose. X runs left, -Y toward the nose and Z up. The old FBX armature has a
scale of 100 at its root, the dog's in-game size is 0.22 times that.
"""
import json
import struct
from pathlib import Path
import numpy as np

root=Path(__file__).resolve().parents[1]/"godot/assets/people"
source=(root/"animals_pack_ShibaInu.glb").read_bytes()
size,=struct.unpack_from("<I",source,12)
scene=json.loads(source[20:20+size])
blob=bytearray(source[28+size:])
skin=scene["skins"][0]
bones=[scene["nodes"][j]["name"] for j in skin["joints"]]
rng=np.random.default_rng(26287)
scale=22000.
types={5126:"<f4",5125:"<u4",5123:"<u2",5121:"u1"}
parts=[]
materials=[]

def read(idx):
    src=scene['accessors'][idx]
    offset=scene['bufferViews'][src['bufferView']].get('byteOffset',0)+src.get('byteOffset',0)
    n=src['count']
    width={'SCALAR':1,'VEC3':3,'VEC4':4,'MAT4':16}[src['type']]
    return np.frombuffer(blob,dtype=types[src['componentType']],count=n*width,offset=offset).reshape(n,width).copy()

def add(data,ctype,attr,bounds=False):
    blob.extend(b'\x00'*(-len(blob)%4))
    start=len(blob)
    blob.extend(np.ascontiguousarray(data,dtype=types[ctype]).tobytes())
    item=dict(bufferView=len(scene["bufferViews"]),componentType=ctype,count=len(data),type=attr)
    if bounds:item.update(min=data.min(0).tolist(),max=data.max(0).tolist())
    scene['bufferViews'].append(dict(buffer=0,byteOffset=start,byteLength=len(blob)-start))
    scene['accessors'].append(item)
    return len(scene['accessors'])-1

def unit(a):
    return a/np.maximum(np.linalg.norm(a,axis=-1,keepdims=True),1.e-10)

def normals(v,f):
    a,b,c=v[f].transpose(1,0,2)
    fac=unit(np.cross(b-a,c-a))
    n=np.zeros_like(v)
    for i in f.T:np.add.at(n,i,fac)
    return unit(n)

def surface(name,v,f,w,c,n=None,gloss=.85,metal=.0,double=False):
    if n is None:n=normals(v,f)
    n[np.linalg.norm(n,axis=1)<.01]=[0.,0.,1.]
    best=np.argsort(-w,axis=1)[:,:4]
    weights=np.take_along_axis(w,best,axis=1)
    weights/=weights.sum(1)[:,None]
    assert np.isfinite(weights).all() and np.isfinite(n).all()
    idx=dict(POSITION=add(v/scale,5126,"VEC3",True),NORMAL=add(n,5126,"VEC3"),
             COLOR_0=add(np.maximum(.0004,c),5126,'VEC3'),JOINTS_0=add(best,5121,"VEC4"),WEIGHTS_0=add(weights,5126,"VEC4"))
    parts.append(dict(attributes=idx,mode=4,indices=add(f.ravel(),5123 if len(v)<65535 else 5125,'SCALAR'),material=len(materials)))
    materials.append(dict(name=name,doubleSided=double,pbrMetallicRoughness=dict(metallicFactor=metal,roughnessFactor=gloss)))
    print(name,len(v),len(f))

def subdivide(points,faces):
    # Smooth along the original skin across UV and material boundaries.
    ids,rev=np.unique(np.sort(np.vstack((faces[:,[0,1]],faces[:,[1,2]],faces[:,[2,0]])),axis=1),axis=0,return_inverse=True)
    a,b,c=faces.T
    ab,bc,ac=rev.reshape(3,-1)+len(points)
    new_faces=np.vstack([np.stack(tr,1) for tr in [(a,ab,ac),(ab,b,bc),(ac,bc,c),(ab,bc,ac)]])
    sums=np.zeros_like(points)
    for i,j in [ids.T,ids.T[::-1]]:np.add.at(sums,i,points[j])
    count=np.maximum(1,np.bincount(ids.ravel(),minlength=len(points)))[:,None]
    fillet=points*.652+sums*.348/count
    mid=points[ids].mean(1)
    return np.vstack((fillet,mid)),new_faces

def skin_mesh():
    vertices=[];faces=[];weights=[];tones=[]
    for p in scene["meshes"][0]["primitives"]:
        m=p['material']
        src=p['attributes']
        v=read(src['POSITION']).astype(float)*scale
        faces.append(read(p['indices']).astype(int).reshape(-1,3)+sum(map(len,vertices)))
        vertices.append(v)
        bw=np.zeros((len(v),len(bones)))
        np.add.at(bw,(np.arange(len(v))[:,None],read(src['JOINTS_0'])),read(src['WEIGHTS_0']))
        weights.append(bw)
        tones.append(np.full(len(v),1 if m==1 else .0))
    v,idx=np.unique(np.vstack(vertices).round(2),axis=0,return_inverse=True)
    f=idx[np.vstack(faces)]
    w=np.zeros((len(v),len(bones)+1))
    np.add.at(w,idx,np.column_stack([np.vstack(weights),np.concatenate(tones)]))
    w/=w[:,:-1].sum(1)[:,None]
    packed=np.hstack((v,w))
    for _ in range(2):packed,f=subdivide(packed,f)
    v=packed[:,:3]
    weights=packed[:,3:-1]
    x,y,z=v.T
    # A thicker chest, pricked ears and longer cheek fur characteristic of a
    # winter coat, with the original surfaces retained around the eye sockets.
    x*=1.+.075*np.exp(-(((y+357)/100.)**2+((z-515)/77.)**2))
    e=np.clip((np.abs(x)-29)/32,0,1)*np.clip((z-640.)/40,0,1)
    z+=22.*e
    y-=4.*e
    n=normals(v,f)
    f=f[np.linalg.norm(np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]),axis=1)>.001]
    cream=np.clip(packed[:,-1],0.,1.)
    shell=np.exp(-((np.abs(x)-49)/12)**2-((z-616)/6.)**2-((y+449)/27)**2)
    underpaint=np.array([.389,.112,.032])+np.clip((z-264)/276,0,1)[:,None]*[.065,.045,.012]
    saddle=np.exp(-((y-16.)/275.)**2-((z-487.)/73.)**2)
    underpaint*=1.-.516*saddle[:,None]
    ivory=np.array([.574,.471,.368])
    white=np.clip(cream+.92*shell,0,1)[:,None]
    coat=underpaint*(1-white)+white*ivory
    dark=np.exp(-((np.abs(x)-49)/22)**2-((z-595)/15.)**2-((y+448)/23)**2)
    nose=np.exp(-(x/28.)**2-((y+533.)/20.)**2-((z-564)/18.)**2)
    coat*=np.maximum(.025,1.-1.85*dark-1.68*nose)[:,None]
    coat*=np.clip(.91+.233*n[:,2]+.071*np.sin(.235*x-.064*y+.128*z),.45,1.04)[:,None]
    surface('Undercoat',v,f,weights,coat*.75,n)
    guard_hair(v,n,f,weights,coat)

def guard_hair(v,n,f,bw,coat):
    tri=v[f]
    area=np.linalg.norm(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]),axis=1)
    k=rng.choice(len(f),size=30600,p=area/area.sum())
    i=f[k]
    b=rng.exponential(size=(len(i),3))
    b/=b.sum(1)[:,None]
    def sample(a):return np.einsum('ij,ijk->ik',b,a[i])
    p=sample(v)
    x,y,z=p.T
    keep=(z>11.)&((y>-504.)|(z<536.))&(((np.abs(x)-49)**2+((z-595)*1.377)**2>20.**2)|(y>-410.))
    p=p[keep]
    norm=unit(sample(n)[keep])
    x,y,z=p.T
    flow=norm*0.
    flow[:,1]=.864
    flow[:,2]=-.891
    face=y<-377.
    flow[face,0]=.28*np.sign(x[face])
    flow[face,2]=np.clip((z[face]-583.)/34.,-.6,.7)
    flow[z<236.]=[0.,0.,-1.]
    flow[z>644.]=[0.,.17,1.]
    flow[y>241.,2]=.745
    flow+=rng.normal(.0,.179,p.shape)
    tangent=unit(flow-(norm*flow).sum(1)[:,None]*norm)
    side=unit(np.cross(norm,tangent)+rng.normal(.0,.141,p.shape))
    length=np.where(z<255.,6.,14.2)
    length[face]=np.where(z[face]>622.,6.1,4.36)
    length[y>243.]=24.
    length*=rng.uniform(.63,1.51,len(p))
    l=length[:,None]
    tip=p+(norm*.533+tangent*.922)*l
    base=p-norm*.89
    width=side*(.079*l+.24)
    xyz=np.vstack([base+width,base-width,tip])
    ids=np.arange(len(p))
    f=np.stack([ids,ids+len(p),ids+len(p)*2],1)
    hair=sample(coat)[keep]*rng.uniform(.69,1.242,(len(p),1))
    normals=unit(norm-.254*tangent+side*rng.normal(.0,.233,(len(p),1)))
    surface('Ginger guard hairs',xyz,f,np.tile(sample(bw)[keep],(3,1)),np.vstack([hair*.705,hair*.744,hair*1.172]),np.tile(normals,(3,1)),.926,double=True)

class Fittings:
    def __init__(self):
        self.v=[];self.c=[];self.f=[];self.w=[]
        self.bone="Head"

    def grid(self,position,colour,cols=26,rows=14):
        start=len(self.v)
        for j in range(rows+1):
            for i in range(cols):
                a,t=i*np.pi*2/cols,j/rows
                p=position(a,t)
                self.v.append(p)
                self.c.append(colour(a,t) if callable(colour) else colour)
                self.w.append(bones.index(self.bone))
                if not j:continue
                c=start+(j-1)*cols+i
                d=start+(j-1)*cols+(i+1)%cols
                self.f.extend([[c,d,c+cols],[d,d+cols,c+cols]])

    def oval(self,o,r,col,angle=.0,n=22):
        ca,sa=np.cos(angle),np.sin(angle)
        basis=np.array([[ca,-sa,0.],[sa,ca,0.],[0.,0.,1.]])
        def vertex(a,t):
            s=(t-.5)*np.pi*.998
            return o+basis@(np.array([np.cos(a)*np.cos(s),np.sin(a)*np.cos(s),np.sin(s)])*r)
        self.grid(vertex,col,n,max(6,int(n*.54)))

    def line(self,points,r,c):
        q=np.asarray(points,float)
        along=unit(np.gradient(q,axis=0))
        up=np.eye(3)[np.argmin(np.abs(along[0]))]
        ax=unit(np.cross(along,up))
        other=unit(np.cross(along,ax))
        def vertex(a,t):
            idx=round(t*(len(q)-1))
            rad=r(t) if callable(r) else r
            return q[idx]+(ax[idx]*np.cos(a)+other[idx]*np.sin(a))*rad
        self.grid(vertex,c,8,len(q)-1)

    def finish(self,name,roughness,metal=0.):
        w=np.eye(len(bones))[self.w]
        surface(name,np.asarray(self.v,float),np.asarray(self.f),w,np.asarray(self.c),gloss=roughness,metal=metal,double=True)

def features():
    hide=Fittings()
    glossy=Fittings()
    white=Fittings()
    umber=[.024,.011,.009]
    ink=[.0048,.00384,.00451]
    for d in [-1.,1.]:
        # Ears are skinned to the same articulated ear as the coat.
        hide.bone="Ear2."+("L" if d>0 else "R")
        def lobe(a,t):
            width=20.6*(1.-t**1.41)**.733
            return [d*(66.+t*11.4)+width*np.cos(a),-423.-12.2*t+np.sin(a)*9.6,645.+t*45.]
        hide.grid(lobe,lambda a,t:np.array([.29,.111,.079])*(.56+.55*t+.223*abs(np.cos(a))))
        for i in range(55):
            t=rng.uniform(.01,.786)
            a=rng.uniform(3.213,6.19)
            p=np.array(lobe(a,t))
            hide.line([p,p+[.0,-1.4,3.9],p+[rng.uniform(-1.6,1.6),-1.2,rng.uniform(4.4,10.)]],lambda z:.559-.5*z,[.6,.393,.254] if i%3 else [.116,.069,.039])
        hide.bone='Head' 
        eye=np.array([d*48.4,-443.7,595.3])
        face=np.array([d*.473,-.881,0.])
        hide.oval(eye,(17.43,9.58,10.82),umber,d*.518)
        glossy.oval(eye+face*4.11,(13.9,7.33,8.82),[.065,.023,.008],d*.518)
        glossy.oval(eye+face*9.03+[-d*1.17,.0,.314],(7.16,2.68,7.29),ink,d*.414)
        white.oval(eye+face*11.55+[-3.,-.623,3.95],(1.944,1.392,1.897),[.93,.953,.984],d*.331,n=12)
        white.oval(eye+face*11.834+[2.661,-.76,2.387],(.788,.714,.694),[.892,.919,.918],n=8)
        edge=[]
        for a in np.linspace(-1.33,1.55,13):
            edge.append(eye+np.array([d*17.*np.sin(a),-6.4+9.5*np.sin(a),8.35*np.cos(a)+3.71*np.sin(a)]))
        hide.line(edge,2.27,umber)
        hide.line([[0.,-527.,543.],[d*12.,-524.,539.],[d*23.7,-508.,539.],[d*30.,-491.,540.],[d*36.,-477.,545.],[d*40.5,-470.,549.]],1.713,umber)
        for j in range(11):
            x,y,z=24.5+rng.normal(0.,2.01),-503.+rng.normal(0.,7.1),552.+rng.normal(0.,4.27)
            hide.oval([x*d,y,z],(1.63,1.71,1.44),[.114,.071,.039],n=8)
            if j%2==0:
                hide.line([[d*x,y,z],[d*(x+22.),y-7.,z+4.],[d*(x+43.+j*1.118),y-4.,z-3.+rng.uniform(-11.,9.)]],lambda t:.496-.417*t,umber)
        glossy.oval([d*11.1,-538.2,566.44],(5.79,4.214,3.78),ink,d*.421)
    hide.oval([0.,-528.79,566.091],(24.95,11.85,14.571),[.019,.017,.02],n=32)
    hide.line([[0.,-539.3,567.],[0.,-539.7,560.],[0.,-528.,550.],[0.,-527.,543.]],1.08,ink)
    glossy.finish("Brown irises",.271)
    white.finish("Catchlights",.152)
    hide.finish("Ears and muzzle",.632)
    collar=Fittings()
    buckle=Fittings()
    collar.bone=buckle.bone="Neck2"
    def band(a,t,lift=0.):
        u=np.cos(a)*(93.-7.*t+lift)
        h=np.sin(a)*(123.-9.*t+lift)+6.
        k=t*35.-18.
        return np.array([u,-314.+.76*h-.65*k,470.+.65*h+.76*k])
    collar.grid(lambda a,t:band(a,t),lambda a,t:np.array([.338,.033,.023])*(.713+.21*np.sin(12.*t)+.07*np.cos(4.*a)),56,12)
    for t in [.082,.918]:
        collar.line([band(a,t,1.) for a in np.linspace(0.,np.pi*2,61)],1.37,[.063,.018,.008])
        for a in np.arange(.0,np.pi*2,.112):
            collar.line([band(a,t,2.34),band(a+.063,t,2.34)],.643,[.735,.538,.262])
    bronze=[.56,.365,.073]
    for a in np.arange(.0,np.pi*2,.427):
        buckle.oval(band(a,.5,1.),(4.43,4.24,4.24),bronze,n=12)
    a=4.7124
    hub=band(a,.29,4.)
    buckle.line([hub+[12.*np.cos(u),-1.,12.*np.sin(u)] for u in np.linspace(0.,np.pi*2,26)],2.02,bronze)
    buckle.oval(hub+[.0,-1.,-32.],(19.,4.,21.),bronze,n=32)
    collar.oval(hub+[.0,-4.,-32.],(15.,2.,16.),[.054,.047,.037])
    for d in [-1,1]:
        buckle.line([hub+[6.*d,-6.,-29.],hub+[.0,-6.,-38.]],1.859,bronze)
    buckle.line([hub+[.0,-6.,-38.],hub+[.0,-6.,-23.]],1.859,bronze)
    collar.finish("Saddle-stitched leather",.623)
    buckle.finish("Brass tag",.353,.796)

def save():
    scene['meshes'][0]['primitives']=parts
    scene['materials']=materials
    blob.extend(b'\x00'*(-len(blob)%4))
    scene['buffers'][0]['byteLength']=len(blob)
    payload=json.dumps(scene,separators=(',',':')).encode()
    payload+=b' '*(-len(payload)%4)
    out=struct.pack('<4s4I',b'glTF',2,28+len(payload)+len(blob),len(payload),0x4e4f534a)+payload+struct.pack('<II',len(blob),0x004e4942)+blob
    (root/"watchdog.glb").write_bytes(out)

if __name__=="__main__":
    skin_mesh()
    features()
    save()
