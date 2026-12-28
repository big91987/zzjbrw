"""Build clothed, skinned townspeople using CC0 MPFB / MakeHuman system art.

Run offline after fetching the pinned packs with --fetch. Game startup needs
only the checked-in glTFs, texture atlases and animations.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
from posixpath import normpath
import subprocess
from zipfile import ZipFile

import numpy as np

from resident_mesh import BONES, PEOPLE, BindPose, Wardrobe
from workwear import Tailor, WORK_HAND, connected, weave

OUT=PEOPLE/"residents"
PACK="asset_packs/makehuman_system_assets/makehuman_system_assets_cc0.zip"
PACK_HASH="b542127a8e25547c7c29c19f2d1d2adb9a664c80396ecd694095dbc8028a0107"
MPFB="https://raw.githubusercontent.com/makehumancommunity/mpfb2/30c159e4632ce72a6c0c6ec9650987cf432608cc/"
# Named by job/location. Build parameters are the stature, head blend, age,
# diffuse atlas, garment, haircut, shoes, eyebrows, eye colour and fabric tint.
PEOPLE_DATA={
  "driver":("male",1.812,(.111,.517,.372),.265,"young_asian_male","male_casualsuit05","short02",1,2,"brownlight",(.163,.151,.142)),
  "cook":("male",1.784,(.12,.48,.4),.674,"middleage_asian_male","male_worksuit01","short03",2,8,"brown",(.862,.696,.522)),
  "innkeeper":("female",1.65,(.21,.21,.58),.516,"middleage_caucasian_female","female_elegantsuit01","long01",3,1,"green",(.84,.91,.867)),
  "machinist":("male",1.842,(.75,.06,.19),.554,"middleage_african_male","male_worksuit01","afro01",1,5,"brown",(.729,.827,.76)),
  "doctor":("female",1.704,(.025,.789,.186),.303,"young_asian_female","female_elegantsuit01","ponytail01",4,6,"brown",(.756,.917,.986)),
  "smith":("male",1.778,(.08,.247,.673),.51,"middleage_caucasian_male","male_casualsuit05","short02",1,1,"grey",(.727,.691,.579)),
  "profiteer":("male",1.69,(.275,.36,.365),.825,"old_asian_male","male_casualsuit03","short04",4,3,"brownlight",(.774,.818,.687)),
  "broker":("female",1.683,(.795,.06,.145),.25,"middleage_african_female","female_elegantsuit01","braid01",1,4,"brown",(.779,.712,.461)),
  "grocer":("male",1.746,(.327,.185,.488),.283,"young_caucasian_male","male_casualsuit01","short04",2,3,"bluegreen",(.861,.726,.572)),
  "fitter":("male",1.691,(.016,.628,.356),.293,"young_asian_male","male_worksuit01","short01",1,2,"brown",(.592,.706,.774)),
  "mary":("female",1.627,(.136,.312,.552),.246,"young_caucasian_female","female_casualsuit01","long01",1,3,"green",(.848,.862,.646)),
  "hunter":("male",1.867,(.207,.297,.496),.308,"young_caucasian_male","male_casualsuit05","short04",2,2,"grey",(.491,.546,.459)),
  "collier":("male",1.754,(.104,.612,.284),.691,"middleage_asian_male","male_worksuit01","short01",1,7,"brown",(.777,.651,.473)),
  "baker":("female",1.624,(.214,.314,.472),.764,"old_caucasian_female","female_casualsuit01","braid01",3,2,"grey",(.894,.851,.613)),
  "weaver":("female",1.672,(.458,.476,.066),.646,"middleage_african_female","female_casualsuit02","short03",3,6,"brownlight",(.757,.841,.822)),
  "drover":("male",1.819,(.433,.189,.378),.399,"middleage_african_male","male_casualsuit04","short01",1,1,"brown",(.882,.714,.412)),
  "irrigator":("female",1.751,(.076,.861,.063),.287,"young_asian_female","female_casualsuit01","ponytail01",4,5,"brown",(.837,.756,.567)),
  "salvor":("male",1.863,(.184,.147,.669),.812,"old_caucasian_male","male_worksuit01","short01",1,6,"bluegreen",(.662,.742,.769)),
}


def fetch(root):
    assets=root/"humans"
    assets.mkdir(parents=True,exist_ok=True)
    def download(url,path,digest=None):
        if path.is_file() and (not digest or sha256(path.read_bytes()).hexdigest()==digest): return
        tmp=path.with_suffix(path.suffix+".part")
        subprocess.run(["curl","-fsSL","--retry","3","--connect-timeout","14",url,"-o",str(tmp)],check=True)
        if digest and sha256(tmp.read_bytes()).hexdigest()!=digest:raise ValueError("Unexpected asset pack checksum")
        tmp.replace(path)
    def load(name):
        file=Path(name)
        dest=(file.parent.name+"-"+file.name if "/expression/" in name else file.name)
        download(MPFB+name,assets/dest)
    names=["LICENSE.ASSETS.md","src/mpfb/data/3dobjs/base.obj","src/mpfb/data/rigs/standard/rig.game_engine.json","src/mpfb/data/rigs/standard/weights.game_engine.json"]
    for ancestry in ["african","asian","caucasian"]:
        for sex in ["female","male"]:
            for age in ["young","old"]:
                names.append("src/mpfb/data/targets/macrodetails/"+ancestry+"-"+sex+"-"+age+".target.gz")
    for family in ["african","asian","caucasian"]:
        for unit in ["eye-left-closure","eye-right-closure","mouth-open","mouth-corner-puller","eyebrows-left-up","eyebrows-right-up"]:
            names.append("src/mpfb/data/targets/expression/units/"+family+"/"+unit+".target.gz")
    with ThreadPoolExecutor(4) as pool: list(pool.map(load,names))
    for host in ["files","files2"]:
        try:
            download("https://"+host+".makehumancommunity.org/"+PACK,root/"mh.zip",PACK_HASH)
            break
        except subprocess.CalledProcessError:
            if host=="files2":raise


@lru_cache(None)
def texture(pack,source,res,alpha):
    name=source.replace("/","_").rsplit(".",1)[0]
    filename=Path("atlas")/(name+(".png" if alpha else ".jpg"))
    # Transcode once, even when several residents share work clothes.
    cmd=["ffmpeg","-nostdin","-v","error","-y","-i","pipe:0",
         "-vf",f"scale={res}:{res}:force_original_aspect_ratio=decrease:flags=lanczos",
         "-frames:v","1"]
    if not alpha:cmd+=["-q:v","2","-pix_fmt","yuvj444p"]
    subprocess.run(cmd+[str(OUT/filename)],input=pack.read(source),check=True)
    return filename.as_posix()


def joint_node(name,pose,index):
    parent,q,_=pose.reference[name]
    translation=pose.pos[name]
    if parent:
        translation=pose.reference[parent][2].T@(translation-pose.pos[parent])
    children=[index[k] for k,(p,_,_) in pose.reference.items() if p==name]
    node=dict(name=name,translation=translation.tolist(),rotation=q)
    if children:node["children"]=children
    return node


@lru_cache(None)
def linen():
    name=Path("atlas/linen.jpg")
    subprocess.run(["ffmpeg","-v","error","-nostdin","-y","-f","rawvideo","-s","1024x1024","-pix_fmt","gray","-i","pipe:0","-frames:v","1","-q:v","2",str(OUT/name)],input=weave(),check=True)
    return name.as_posix()


def normal_at(xyz,corners):
    fn=np.cross(xyz[corners[:,1]]-xyz[corners[:,0]],xyz[corners[:,2]]-xyz[corners[:,0]])
    normal=np.zeros_like(xyz)
    for k in range(3):np.add.at(normal,corners[:,k],fn)
    normal/=np.maximum(1e-9,np.linalg.norm(normal,axis=1))[:,None]
    return normal


def contact_light(xyz,normal,corners):
    # Bake small-scale occlusion at the ears, nostrils, knuckles and brow.
    # Sky visibility is evaluated in the fitted rest pose before UV seams split.
    import bpy  # noqa: F401
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    tree=BVHTree.FromPolygons(xyz.tolist(),corners.tolist(),all_triangles=True)
    samples=[]
    for t in range(52):
        h=(t+.5)/26.-1.
        a=t*2.39996323
        samples.append(Vector(((1.-h*h)**.5*np.cos(a),h,(1.-h*h)**.5*np.sin(a))))
    ao=[]
    for origin,n in zip(xyz,normal):
        direction=Vector(n)
        start=Vector(origin)+direction*.00053
        blocked=0.
        for ray in samples:
            incidence=direction.dot(ray)
            if incidence<.04:continue
            distance=tree.ray_cast(start,ray,.073)[3]
            if distance is not None:blocked+=incidence*(1.-distance/.073)
        ao.append(max(.22,1.-blocked*.092))
    return np.repeat(np.array(ao)[:,None],3,axis=1)


def dye(name,xyz,corners,waist,pants):
    # Preserve grain and seam normals. Dye the yarn, then apply soil along the hem.
    tones={
       "mary":("a94b29","3b4647"), "doctor":("c2dcce","276361"),
       "innkeeper":("496350","424436"), "broker":("284655","8b4a2b"),
       "cook":("82725a","504a37"),"fitter":("575442","485245"),
       "machinist":("9f7859","39505a"),
       "collier":("6c5b45","373c43"), "salvor":("b38335","354343"),
       "baker":("4c565a","714732"), "irrigator":("3c7471","594334"),
       "weaver":("a14c34","493344"),
    }
    x,y,z=xyz.T
    if name=="driver":
        # Smoke-tanned coat with lighter sleeves, dark petrol riding trousers.
        sleeve=np.clip((np.abs(x)-.145)*13.,0.,1.)*np.clip((y-1.258)*10.,0.,1.)
        # Follow the connected trouser panels through the overlap at the
        # hips. A height cutoff bleeds coat dye down between the thighs.
        shell=connected(corners,np.abs(x)>.39)
        coat=(~pants)[:,None]
        upper=np.array([.235,.141,.106])+sleeve[:,None]*np.array([.287,.239,.177])
        # Light catches the outside of each sleeve. Keep a worn, shaded
        # stripe under the arm and a pressure line where the cuff bites.
        arm=np.abs(x)
        cuff=np.exp(-((arm-.548)/.021)**2)
        under=np.clip((1.445-y)*13.,0.,1.)
        upper*=1.-(sleeve*(.238*cuff+.35*under))[:,None]
        colours=np.array([.025,.069,.08])*(1.-coat)+upper*coat
        colours[~shell & ~pants]=[.063,.022,.016]
        wear=np.clip((np.abs(x)-.58)*8.,0.,1.)+.6*np.exp(-((y-waist+.236)/.033)**2)
        colours*=1.-wear[:,None]*np.array([.14,.235,.31])
    elif name in tones:
        a,b=[(np.array(list(bytes.fromhex(c)))/255)**2.2 for c in tones[name]]
        split=waist-.053
        if name in ("cook","machinist","fitter","collier","salvor"):split=waist+.282
        t=np.clip((y-split+.01)*50.,0.,1.)[:,None]
        colours=np.minimum(1.,1.43*(a*t+b*(1.-t)))
    else:colours=np.ones_like(xyz)
    soil=np.sin(x*97.+z*111.)*.037+np.sin(z*72.-y*24.)*.043
    dirt=np.clip(.571-y*1.2+soil,0.,.653)[:,None]
    return np.clip(colours*(.942+soil[:,None])*(1.-dirt*np.array([.53,.718,.824])),.01,1.)


def subdivide_coat(v,uv,tri,w):
    # Split each edge once before cutting the elbow folds. Adjacent faces
    # share positions and weights across a UV seam, but not UV coordinates.
    def split(values,faces):
        edge=np.stack((faces,np.roll(faces,-1,1)),-1).reshape(-1,2)
        ends,key=np.unique(np.sort(edge,axis=1),axis=0,return_inverse=True)
        a,b,c=faces.T
        ab,bc,ca=(key.reshape(-1,3)+len(values)).T
        refined=np.asarray([[a,ab,ca],[ab,b,bc],[ca,bc,c],[ab,bc,ca]]).transpose(2,0,1)
        return np.vstack((values,values[ends].mean(axis=1))),refined.reshape(-1,3),ends
    v,faces,ends=split(v,tri[:,:,0])
    uv,tex,_=split(uv,tri[:,:,1])
    return v,uv,np.stack((faces,tex),axis=-1),np.vstack((w,w[ends].mean(axis=1)))


def export(name,pose,parts,pack,cloth_tint,expressions):
    ids={k:i for i,k in enumerate(BONES)}
    gltf=dict(asset={"version":"2.0","generator":"Red Wolf / Wardrobe"},scene=0,
               scenes=[dict(nodes=[0,len(ids)])],buffers=[],bufferViews=[],accessors=[],materials=[],
               textures=[],images=[],nodes=[joint_node(k,pose,ids) for k in BONES],skins=[],meshes=[])
    data=bytearray()
    def attribute(values,dtype,shape,bounds=False):
        values=np.ascontiguousarray(values,dtype=dtype)
        index=len(gltf["bufferViews"])
        info=dict(bufferView=index,componentType=5126 if dtype=="<f4" else 5123,
                  count=len(values),type=shape)
        if bounds:info.update(min=values.min(axis=0).tolist(),max=values.max(axis=0).tolist())
        gltf["bufferViews"].append(dict(buffer=0,byteOffset=len(data),byteLength=values.nbytes))
        gltf["accessors"].append(info)
        data.extend(values.tobytes())
        data.extend(bytes((-len(data))%4))
        return index
    matrices=[]
    for joint in BONES:
        m=np.eye(4)
        m[:3,:3]=pose.reference[joint][2]
        m[:3,3]=pose.pos[joint]
        matrices.append(np.linalg.inv(m).T)
    gltf["skins"].append(dict(skeleton=0,joints=list(ids.values()),
                           inverseBindMatrices=attribute(matrices,"<f4","MAT4")))
    gltf["nodes"].append(dict(name="Outfit",mesh=0,skin=0))
    prim=[]
    first_person={"Jacket":[], "Collar":[], "Boots":[]} if name=="driver" else {}
    def image(path):
        for i,img in enumerate(gltf["images"]):
            if img["uri"]==path:return dict(index=i)
        n=len(gltf["textures"])
        gltf["images"].append(dict(uri=path))
        gltf["textures"].append(dict(source=n))
        return dict(index=n)
    # A glTF primitive must list every shape even when only the face moves.
    # Share the empty deltas for its unrelated shapes in the binary buffer.
    empty_targets = {}
    def target(offset):
        if np.any(offset):
            return dict(POSITION=attribute(offset,"<f4","VEC3",True))
        if len(offset) not in empty_targets:
            empty_targets[len(offset)] = attribute(offset,"<f4","VEC3",True)
        return dict(POSITION=empty_targets[len(offset)])

    def emit(surface,positions,normal,texcoords,indices,ids_local,weights,colour=None,category=None,ids_v=None,morphs=None):
        assert len(positions)<65536
        gltf["materials"].append(surface)
        def attributes(index):
            values=dict(POSITION=attribute(positions[index],"<f4","VEC3",True),
                        NORMAL=attribute(normal[index],"<f4","VEC3"),
                        TEXCOORD_0=attribute(texcoords[index],"<f4","VEC2"),
                        JOINTS_0=attribute(ids_local[index],"<u2","VEC4"),
                        WEIGHTS_0=attribute(weights[index],"<f4","VEC4"))
            if colour is not None:
                values["COLOR_0"]=attribute(colour[index],"<f4","VEC3")
            return values
        attr=attributes(slice(None))
        targets=[]
        curls=[]
        for key,deformations in expressions.items():
            if morphs is not None:
                offset=morphs.get(key,np.zeros_like(positions))
            else:
                delta=deformations.get(category)
                offset=delta[ids_v]*pose.factor if delta is not None else np.zeros_like(positions)
            if key.startswith("Grip.") and category=="skin":
                # The gun hand takes the grip before the support hand arrives.
                # Replace only the palm that is already touching the weapon.
                side=key[-1]
                pivot=pose.pos["Hand."+side]
                t=np.clip(((positions[:,0]-pivot[0])*np.sign(pivot[0])+.019)/.054,0.,1.)
                offset+=(pivot-positions)*t[:,None]*.921
            if key.startswith("Curl."):curls.append(offset)
            targets.append(target(offset))
        primitive=dict(material=len(prim),mode=4,indices=attribute(indices.ravel(),"<u2","SCALAR"),attributes=attr)
        if targets:primitive.update(targets=targets)
        prim.append(primitive)
        if first_person and category!="portrait":
            # Split at the waist, using the same triangle boundary and skin
            # weights on both sides. A weapon supplies its own sleeves.
            triangles=indices.reshape(-1,3)
            torso=positions[:,1]<pose.pos["Neck"][1]+.022
            # Camera sits between the eyes. A cross-section through the
            # back of the neck is not a visible part of the two sleeves.
            if category=="skin":torso&=np.abs(positions[:,0])>.41
            lower=positions[:,1]<pose.pos["Abdomen"][1]+.011
            body=torso[triangles].all(axis=1)
            belt=lower[triangles].all(axis=1)
            # The chin moves back while the palms hold a ladder. Split
            # the collar from the arms along real triangle edges so that
            # the wearer can still look down past their fingers.
            bib=((positions[:,1]>pose.pos["Chest"][1]-.066) &
                 (np.abs(positions[:,0])<.189))[triangles].any(axis=1)
            for piece,mask in [("Jacket",body & ~belt & ~bib),("Collar",body & ~belt & bib),("Boots",belt)]:
                kept=triangles[mask]
                if not kept.size:continue
                used,small=np.unique(kept.ravel(),return_inverse=True)
                section=dict(material=primitive["material"],mode=4,
                    indices=attribute(small,"<u2","SCALAR"),attributes=attributes(used))
                if piece=="Jacket":
                    section["targets"]=[dict(POSITION=attribute(curl[used],"<f4","VEC3",True)) for curl in curls]
                first_person[piece].append(section)
    tailor=Tailor(pose,parts[1],parts[3] if name!="driver" else None,name)
    extras=tailor.fit(name)
    for category,material,v,uv,tri,w in parts:
        coat=name=="driver" and category=="clothes" and "shoes" not in material
        if coat:v,uv,tri,w=subdivide_coat(v,uv,tri,w)
        if name=="driver" and category=="skin":
            # The garment leaves only the hands and head visible. Keep the
            # glove islands, replacing the whole neck and face as one sculpt.
            hand=np.abs(pose.dress(v,w)[0][:,0])>.41
            tri=tri[hand[tri[:,:,0]].all(axis=1)]
        pairs,indices=np.unique(tri.reshape(-1,2),axis=0,return_inverse=True)
        ids_v,ids_uv=pairs.T
        unique,remap=np.unique(ids_v,return_inverse=True)
        xyz,joints,weights=pose.dress(v[unique],w[unique])
        corners=remap[indices.reshape(-1,3)]
        pants=None
        if coat:
            pants=tailor.cut_riding_coat(xyz,corners,joints,weights)
        if "shoes" in material:
            if name=="driver":
                from hunter import boots
                xyz,shoe_uv,sole,joints,weights,tint=boots(tailor)
            # The cloth transfer lets the shin bend the outsole. Keep each
            # tread rigid, allowing the boot shaft to flex at the ankle.
            left = xyz[:, 0] > 0
            levels = np.where(left, pose.pos["Foot.L"][1], pose.pos["Foot.R"][1])
            cuffs = np.clip((xyz[:, 1] - levels * .67) / (levels * 1.09), 0, 1)
            cuffs = cuffs * cuffs * (3 - 2 * cuffs)
            joints.fill(0)
            joints[:, 0] = np.where(left, ids["Foot.L"], ids["Foot.R"])
            joints[:, 1] = np.where(left, ids["LowerLeg.L"], ids["LowerLeg.R"])
            weights.fill(0)
            weights[:, 0] = 1 - cuffs
            weights[:, 1] = cuffs
            if name=="driver":
                surface=dict(name="shoes_riding",pbrMetallicRoughness=dict(metallicFactor=.015,roughnessFactor=.71),doubleSided=True)
                emit(surface,xyz,normal_at(xyz,sole),shoe_uv,sole,joints,weights,tint,"clothes",morphs={})
                continue
        normal=normal_at(xyz,corners)
        flags={}
        for row in pack.read(material).decode("utf-8-sig").splitlines():
            tokens=row.strip().split()
            if len(tokens)>=2:flags[tokens[0]]=tokens[1]
        def tex(key,size,alpha=False):
            img=normpath(str(Path(material).parent)+"/"+flags[key])
            return image(texture(pack,img,size,alpha))
        cutout=category in ("eyelashes","eyebrows","hair","eyes")
        size=2048 if category=="skin" else 1024 if category=="clothes" or category=="hair" else 512
        if "shoes" in material:size=512
        colour=(1.,1.,1.)
        colours=None
        dyed=category=="clothes" and (any(match in material for match in ["female_","worksuit"]) or (name=="driver" and "shoes" not in material))
        if category=="skin":
            colour=(.92,.811,.746) if "african" in material else (.548,.413,.346)
            colours=contact_light(xyz,normal,corners)[remap]
        elif category=="clothes":
            if not dyed:colour=cloth_tint
            if "shoes" not in material:colours=dye(name,xyz,corners,tailor.waist,pants)[remap]
        elif category=="hair":colour=(.64,.566,.465)
        elif category=="eyes":colour=(.565,.531,.482)
        roughness=.35 if category=="eyes" else .799
        if name=="driver":
            if category=="skin":
                x,y,z=(xyz[remap]-pose.pos["Head"]).T
                # Worn red fingerless gauntlets.
                glove=np.clip((np.abs(x)-pose.pos["Hand.L"][0]+.027)*154.,0.,1.)
                glove*=np.clip((pose.pos["Hand.L"][0]+.097-np.abs(x))*181.,0.,1.)
                colours*=(1.-glove[:,None]*np.array([.719,.956,.933]))
                colour=(.576,.402,.304)
            elif category=="clothes":
                roughness=.683
        pbr=dict(metallicFactor=0.,roughnessFactor=roughness,
                 baseColorFactor=[*colour,1.],baseColorTexture=image(linen()) if dyed else tex("diffuseTexture",size,cutout))
        surface=dict(name=Path(material).stem,pbrMetallicRoughness=pbr,doubleSided=category!="skin")
        if name=="driver" and category=="skin":surface["name"]="hunter_male"
        if cutout:surface.update(alphaMode="MASK",alphaCutoff=.342)
        if "normalmapTexture" in flags and category=="clothes":
            surface.update(normalTexture={**tex("normalmapTexture",size),"scale":.734})
        if "aomapTexture" in flags and category=="clothes":
            surface.update(occlusionTexture={**tex("aomapTexture",512),"strength":.8})
        if coat:
            # Bake the wool and outer panels together, including the
            # narrow pocket of shade under the lapel and the collar.
            panel,_,faces,_,_,dyes=extras
            joined=np.vstack((xyz,panel))
            seams=np.vstack((corners,faces+len(xyz)))
            shade=.353+.647*contact_light(joined,normal_at(joined,seams),seams)
            colours*=shade[remap]
            dyes*=shade[len(xyz):]
        emit(surface,xyz[remap],normal[remap],uv[ids_uv],indices,joints[remap],weights[remap],colours,category,ids_v)
    if name=="driver":
        from hunter_face import face_normals, portrait
        surfaces=list(portrait(pose.pos["Head"],ids))
        surfaces.append(("Hunter hair",tailor.locks))
        for label,(p,t,f,bones,weights,rgb,morphs) in surfaces:
            surface=dict(name=label,pbrMetallicRoughness=dict(metallicFactor=0.,roughnessFactor=.76),
                         doubleSided=True)
            normal=normal_at(p,f)
            if label in ("Hunter skin","Hunter ink"):
                face_normals(normal,p-pose.pos["Head"])
            if label=="Hunter hair":
                rgb=rgb*(.25+.75*contact_light(p,normal,f))
            emit(surface,p,normal,t,f,bones,weights,rgb,"portrait",morphs=morphs)
    if extras is not None:
        xyz,uv,tri,idx,w,colours=extras
        pbr=dict(metallicFactor=.055,roughnessFactor=.74,baseColorTexture=image(linen()))
        surface=dict(name="Field wear",pbrMetallicRoughness=pbr,doubleSided=True)
        emit(surface,xyz,normal_at(xyz,tri),uv,tri,idx,w,colours,"accessories",morphs=tailor.wind)
    mesh=dict(name=name,primitives=prim)
    if expressions:mesh.update(weights=[0.]*len(expressions),extras={"targetNames":list(expressions)})
    gltf["meshes"].append(mesh)
    for label,surfaces in first_person.items():
        gltf["scenes"][0]["nodes"].append(len(gltf["nodes"]))
        gltf["nodes"].append(dict(name=label,mesh=len(gltf["meshes"]),skin=0))
        piece=dict(name=label,primitives=surfaces)
        if label=="Jacket":piece.update(weights=[.0,.0],extras={"targetNames":["Curl.L","Curl.R"]})
        gltf["meshes"].append(piece)
    # Equal-length skinning changes only touch the external buffer. Record
    # its digest in the document that Godot actually watches for reimport.
    gltf["buffers"].append(dict(uri=name+".bin",byteLength=len(data),
                                extras={"sha256":sha256(data).hexdigest()}))
    (OUT/(name+".bin")).write_bytes(data)
    (OUT/(name+".gltf")).write_text(json.dumps(gltf,separators=(",",":"),allow_nan=False)+"\n")
    print(name,len(data),flush=True)


def build(wardrobe,name):
    gender,height,head,age,texture_name,garment,hair,shoes,brows,eyes,tint=PEOPLE_DATA[name]
    xyz=wardrobe.model(gender,head,age)
    parts=[]
    covered=np.zeros(len(xyz),bool)
    for category,identifier in [("clothes",garment),("clothes",f"shoes{shoes:02}"),("eyes","high-poly"),
                       ("eyebrows",f"eyebrow{brows:03}"),("eyelashes","eyelashes02"),("hair",hair)]:
        if name=="driver" and category!="clothes":continue
        part,hidden=wardrobe.part(xyz,category,identifier)
        if category=="eyes":part=(category,"eyes/materials/"+eyes+".mhmat",*part[2:])
        parts.append(part)
        if hidden:covered[hidden]=True
    skin=wardrobe.tri[~covered[wardrobe.tri[:,:,0]].any(axis=1)]
    parts.insert(0,("skin","skins/"+texture_name+"/"+texture_name+".mhmat",xyz,wardrobe.uv,skin,wardrobe.weights))
    pose=BindPose(wardrobe,xyz,gender=="female",height,parts[2][2][:,1].min())
    parts[0]=(*parts[0][:2],pose.relax(wardrobe,xyz,WORK_HAND.get(name,"")),*parts[0][3:])
    expressions={}
    if name=="driver":
        expressions.update({"Blink":{},"Squint":{},"Knit":{},"BrowUp":{},
                            "Smile":{},"Press":{},"JawOpen":{},"Grip.L":{},"Grip.R":{}})
        # Finger deltas, unlike facial expressions, need to follow the wrist
        # from the source A-pose into the shared T-pose of the fitted suit.
        clench=pose.relax(wardrobe,xyz,"LR")
        flexed=pose.dress(clench,wardrobe.weights)[0]
        loose=pose.dress(parts[0][2],wardrobe.weights)[0]
        # Each hand opens independently as it leaves the steel ladder.
        for side,sign in [("L",1.),("R",-1.)]:
            delta=(flexed-loose)/pose.factor
            delta[loose[:,0]*sign<.0]=.0
            expressions["Curl."+side]={"skin":delta}
        expressions.update(Trail={},Gust={})
    else:
        for title,actions in [("Blink",["eye-left-closure","eye-right-closure"]),
                ("Speak",["mouth-open"]),("Welcome",["mouth-corner-puller","eyebrows-left-up","eyebrows-right-up"])]:
            shift=sum(wardrobe.morph(group+"-"+unit)*fraction
                      for group,fraction in zip(["african","asian","caucasian"],head)
                      for unit in actions)
            expressions[title]={"skin":shift}
            if title!="Speak":
                group,model=(("eyelashes","eyelashes02") if title=="Blink" else ("eyebrows",f"eyebrow{brows:03}"))
                part,_=wardrobe.part(xyz+shift,group,model)
                neutral=next(p for p in parts if p[0]==group)
                expressions[title][group]=part[2]-neutral[2]
    export(name,pose,parts,wardrobe.assets,tint,expressions)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache",type=Path,default=Path.home()/".cache"/"red-wolf")
    parser.add_argument("--fetch",action="store_true")
    parser.add_argument("names",nargs="*")
    args=parser.parse_args()
    if args.fetch:fetch(args.cache)
    pack=args.cache/"mh.zip"
    if sha256(pack.read_bytes()).hexdigest()!=PACK_HASH:raise SystemExit("Check the system pack version with --fetch.")
    (OUT/"atlas").mkdir(exist_ok=True,parents=True)
    with ZipFile(pack) as library:
        wardrobe=Wardrobe(args.cache/"humans",library)
        for profile in args.names or PEOPLE_DATA:build(wardrobe,profile)
