"""Fit the CC0 MakeHuman garments to each adult and retarget the game weights.

The source model is in decimetres, facing +Z, in an asymmetric resting pose.
Joint markers and the original animation bind axes are measured, never eyeballed.
"""
from functools import lru_cache
import gzip
import json
from pathlib import Path
from posixpath import normpath
import struct

import numpy as np


PEOPLE=Path(__file__).resolve().parents[1]/"godot/assets/people"
BONES={
    "Root":"Root","Hips":"pelvis","Abdomen":"spine_01","Torso":"spine_02",
    "Chest":"spine_03","Neck":"neck_01","Head":"head"
}
for suffix in ("l","r"):
    for ual,mh in [("Shoulder","clavicle"),("UpperArm","upperarm"),("LowerArm","lowerarm"),
                ("Hand","hand"),("UpperLeg","thigh"),("LowerLeg","calf"),("Foot","foot")]:
        BONES[ual+"."+suffix.upper()]=mh+"_"+suffix


def read_obj(text):
    """Keep texture splits, polygon groups and joint markers from the OBJ."""
    vertices=[]
    tex=[]
    triangles=[]
    groups={}
    current="body"
    for row in text.splitlines():
        if row.startswith("v "):
            vertices.append(row.split()[1:4])
        elif row.startswith("vt "):
            tex.append(row.split()[1:3])
        elif row.startswith("g "):
            current=row.split()[1]
        elif row.startswith("f "):
            face=[tuple(int(v)-1 for v in part.split("/")[:2]) for part in row.split()[1:]]
            if current=="body":
                for i in range(2,len(face)):
                    triangles.append((face[0],face[i-1],face[i]))
            elif current.startswith("joint-"):
                groups.setdefault(current,set()).update(p[0] for p in face)
    uv=np.array(tex,dtype=float)
    uv[:,1]=1-uv[:,1]
    return np.array(vertices,dtype=float),uv,np.array(triangles,dtype=int),groups


def unit(p):
    return p/max(np.linalg.norm(p),1e-9)


def align(a,b):
    v=np.cross(unit(a),unit(b))
    x,y,z=v
    k=np.array([[0,-z,y],[z,0,-x],[-y,x,0]])
    return np.eye(3)+k+(k@k)/(1.+unit(a)@unit(b))


def rotation(q):
    x,y,z,w=unit(q)
    return np.array([[1-2*y*y-2*z*z,2*x*y-2*z*w,2*x*z+2*y*w],
                     [2*x*y+2*z*w,1-2*x*x-2*z*z,2*y*z-2*x*w],
                     [2*x*z-2*y*w,2*y*z+2*x*w,1-2*x*x-2*y*y]])


@lru_cache(None)
def reference(female):
    # Only the armature axes are needed. Keep the measured lengths of each new body.
    ref=PEOPLE/("modular_women_Casual.glb" if female else "modular_men_Casual2.glb")
    with ref.open("rb") as f:
        length=struct.unpack_from("<I",f.read(20),12)[0]
        raw=json.loads(f.read(length))["nodes"]
    groups={}
    def add(index,parent,absolute):
        n=raw[index]
        name=n["name"]
        if name not in BONES: return
        quat=n["rotation"] if parent else [0.,0.,0.,1.]
        mat=absolute@rotation(quat)
        groups[name]=(parent,quat,mat)
        for i in n.get("children",[]):
            add(i,name,mat)
    add(next(i for i,n in enumerate(raw) if n["name"]=="Root"),None,np.eye(3))
    assert set(groups)==set(BONES)
    return groups


class Wardrobe:
    def __init__(self,root,assets):
        self.root=root
        self.assets=assets
        self.mean,self.uv,self.tri,self.markers=read_obj((root/"base.obj").read_text())
        self.rig=json.loads((root/"rig.game_engine.json").read_text())
        weights=json.loads((root/"weights.game_engine.json").read_text())["weights"]
        self.weights=np.zeros((len(self.mean),len(BONES)))
        self.fingers={}
        for bone,pairs in weights.items():
            if not pairs: continue
            group=bone
            if group not in BONES.values():
                group=("foot_" if "ball" in bone else "hand_")+bone[-1]
            idx=list(BONES.values()).index(group)
            samples=np.array(pairs)
            if group.startswith("hand_") and group!=bone:self.fingers[bone]=samples
            self.weights[samples[:,0].astype(int),idx]+=samples[:,1]

    @lru_cache(None)
    def morph(self,key):
        t=np.loadtxt(gzip.open(self.root/(key+".target.gz")))
        offset=np.zeros_like(self.mean)
        offset[t[:,0].astype(int)]=t[:,1:]
        return offset

    def model(self,gender,heritage,age):
        assert abs(sum(heritage)-1)<1e-4
        xyz=self.mean.copy()
        for kind,t in zip(["african","asian","caucasian"],heritage):
            for v,weight in [("young",1-age),("old",age)]:
                if weight and t: xyz+=self.morph(kind+"-"+gender+"-"+v)*weight*t
        return xyz

    @lru_cache(None)
    def read_part(self,asset):
        folder=asset.rsplit("/",1)[0]
        record=self.assets.read(asset+".mhclo").decode("utf-8-sig")
        flags={}
        ids=[]
        uvw=[]
        offsets=[]
        hidden=[]
        active=False
        for row in record.splitlines():
            parts=row.split()
            if not parts or row.startswith("#"):continue
            if parts[0]=="delete_verts":
                active=False
                break
            if parts[0]=="verts": active=True
            elif active and parts[0].isdigit():
                if len(parts)==1:
                    ids.append([int(parts[0])]*3)
                    uvw.append([1.,0.,0.])
                    offsets.append([0.,0.,0.])
                else:
                    ids.append(list(map(int,parts[:3])))
                    uvw.append(list(map(float,parts[3:6])))
                    offsets.append(list(map(float,parts[6:9])))
            else:
                flags[parts[0]]=parts[1:]
        if "delete_verts" in record:
            entries=record.split("delete_verts",1)[1].split()
            run=False
            for item in entries:
                if item=="-":
                    run=True
                elif item.isdigit():
                    if run: hidden.extend(range(hidden[-1]+1,int(item)+1))
                    else: hidden.append(int(item))
                    run=False
                else:break
        scale=[flags[k+"_scale"] for k in "xyz"]
        obj=normpath(folder+"/"+flags["obj_file"][0])
        material=normpath(folder+"/"+flags["material"][0])
        rest,uv,tri,_=read_obj(self.assets.read(obj).decode("utf-8-sig"))
        assert len(rest)==len(ids),asset
        return (np.array(ids),np.array(uvw),np.array(offsets),scale,uv,tri,hidden,material)

    def part(self,model,category,name):
        asset=category+"/"+name+"/"+name
        ids,uvw,offsets,scale,uv,tri,hidden,material=self.read_part(asset)
        scales=[abs(model[int(i),axis]-model[int(j),axis])/float(ref) for axis,(i,j,ref) in enumerate(scale)]
        v=np.einsum("ij,ijk->ik",uvw,model[ids])+offsets*scales
        weights=np.einsum("ij,ijk->ik",uvw,self.weights[ids])
        if category in ["eyebrows","eyelashes","eyes","teeth","hair"] or name.startswith("fedora"):
            weights.fill(0.)
            weights[:,list(BONES).index("Head")]=1
        return (category,material,v,uv,tri,weights),hidden


class BindPose:
    def __init__(self,wardrobe,model,female,height,floor):
        self.reference=reference(female)
        marker={key:model[list(sorted(v))].mean(axis=0) for key,v in wardrobe.markers.items()}
        joints={key:marker[wardrobe.rig[name]["head"]["cube_name"]] for key,name in BONES.items()}
        goal={name:v.copy() for name,v in joints.items()}
        rot={name:np.eye(3) for name in joints}
        for s in ("L","R"):
            key="joint-"+s.lower()+"-finger-"
            for segment,end in [("UpperArm","LowerArm"),("LowerArm","Hand"),("UpperLeg","LowerLeg"),("LowerLeg","Foot")]:
                name=segment+"."+s
                child=end+"."+s
                d=joints[child]-joints[name]
                aim=self.reference[name][2][:,1]
                # The T bind has a straight horizontal forearm and a slight knee bend.
                rot[name]=align(d,aim)
                goal[child]=goal[name]+rot[name]@d
            hand="Hand."+s
            middle=marker[key+"3-1"]-joints[hand]
            index=marker[key+"2-1"]-marker[key+"4-1"]
            x=unit(middle)
            z=unit(index-x*(x@index))
            y=np.cross(z,x)
            dest=self.reference[hand][2][:,1]
            dorsal=unit(np.cross([0.,0.,1.],dest))
            rot[hand]=np.stack((dest,dorsal,np.cross(dest,dorsal)),axis=1)@np.stack((x,y,z))
        foot=goal['Foot.L']-joints['Foot.L']
        self.ground=np.array([0.,floor+foot[1],goal['Hips'][2]])
        self.factor=height/(model[wardrobe.tri[:,:,0],1].max()-self.ground[1])
        self.pos={k:(v-self.ground)*self.factor for k,v in goal.items()}
        self.pos['Root']=np.zeros(3)
        self.rot=np.array([rot[k] for k in BONES])
        self.offset=np.array([goal[k]-rot[k]@joints[k]-self.ground for k in BONES])

    def relax(self,wardrobe,xyz,grip=""):
        # The shared clips have palm joints only. Bake a loose curl using the
        # individual phalanx weights before collapsing them into the palm.
        adjusted=xyz.copy()
        for side,direction in [("l",1),("r",-1)]:
            closed=side.upper() in grip
            hand=list(BONES).index("Hand."+side.upper())
            axes=self.rot[hand]
            knuckles = ("index","middle","ring","pinky","thumb")
            for j,finger in enumerate(knuckles):
                bend_angles = (.596, .894, .685) if closed else (.079, .229, .154)
                if finger=="thumb":
                    if not closed:continue
                    bend_angles = (.081, .136, .259)
                rotation=np.eye(3)
                translation=np.zeros(3)
                for k,amount in enumerate(bend_angles,1):
                    name=f"{finger}_0{k}_{side}"
                    cube=wardrobe.rig[name]["head"]["cube_name"]
                    joint=xyz[sorted(wardrobe.markers[cube])].mean(0)
                    t=-direction*amount*(1.+(.056 if closed else .24)*j)
                    ct,st=np.cos(t),np.sin(t)
                    bend=axes.T@np.array([[ct,-st,0],[st,ct,0],[0,0,1]])@axes
                    translation+=rotation@(joint-bend@joint)
                    rotation=rotation@bend
                    samples=wardrobe.fingers[name]
                    ids=samples[:,0].astype(int)
                    adjusted[ids]+=samples[:,1:2]*(xyz[ids]@rotation.T+translation-xyz[ids])
        return adjusted

    def dress(self,xyz,w):
        # Normalize the four strongest influences before baking the T pose.
        idx=np.argsort(-w,axis=1,kind="stable")[:,:4]
        value=np.maximum(np.take_along_axis(w,idx,axis=1),0)
        total=value.sum(axis=1)
        if np.any(total<1.e-8):
            raise ValueError("Asset references unweighted vertices")
        value/=total[:,None]
        full=np.einsum("ijkl,il->ijk",self.rot[idx],xyz)+self.offset[idx]
        result=np.einsum("ij,ijk->ik",value,full)*self.factor
        return result,idx,value
