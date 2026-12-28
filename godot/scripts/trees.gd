extends RefCounted

## One indexed tree per growth habit. The crown is built on woody limbs.
## Distances are metres. Local +Y is up. The fourth tree is a burned snag.
var rng:=RandomNumberGenerator.new()
var wood:=SurfaceTool.new()
var leaves:=SurfaceTool.new()
var wood_count:=0
var leaf_count:=0
var branch_lod:=PackedInt32Array()
var leaf_lod:=PackedInt32Array()
var height:=15.
var lean:=Vector3.ZERO
var twist:=.0

func fir(species:int,bark:Material,needles:Material)->ArrayMesh:
	rng.seed=412381+species*1687
	height=[16.7,13.2,19.1,11.34,7.78][species]
	lean=[Vector3(.561,0,.231),Vector3(-.382,0,1.126),Vector3(.131,0,-.442),Vector3(1.36,0,.713),Vector3(-.221,0,.266)][species]
	twist=rng.randf_range(.72,3.31)
	var radius:float=[.421,.368,.391,.354,.189][species]
	var crown:float=[.179,.132,.315,.239,.091][species]
	var size:float=[4.915,4.352,4.766,2.806,2.329][species]
	wood.begin(Mesh.PRIMITIVE_TRIANGLES)
	leaves.begin(Mesh.PRIMITIVE_TRIANGLES)
	var points:PackedVector3Array=[]
	var radii:PackedFloat32Array=[]
	for h in [-.032,0.,.026,.061,.12,.21,.3,.387,.469,.562,.676,.743,.812,.883,.936,.979,1.]:
		points.append(_spine(h))
		var k:=pow(1.-maxf(h,.0),.76)
		var width:=radius*(.925*k+.057+.551*(1.-smoothstep(.0,.074,h)))
		if species==3:width+=.071*h
		radii.append(width)
	_limb(points,radii,14,1.37,true)
	for j in 8:
		var a:=j*TAU/8.+rng.randf_range(-.172,.194)
		var d:=Vector3(cos(a),.0,sin(a))
		var e:=d.cross(Vector3.UP)
		var length_scale:=radius*rng.randf_range(2.6,5.2)
		var toe:=e*rng.randf_range(-.44,.44)
		_limb([d*radius*.32+Vector3.UP*(radius*2.19),d*radius*.757+Vector3.UP*radius,
			d*length_scale*.576+toe*.348+Vector3.UP*.196,d*length_scale+toe-Vector3.UP*.277],
			[radius*.624,radius*.691,radius*.528,.036],7,.953)
	var count:int=[63,52,57,33,39][species]
	for j in count:
		var t:=clampf((j+rng.randf_range(-.41,.44))/count,0.,1.)
		var q:=lerpf(crown,.99,t)
		var a:=j*2.39996+rng.randf_range(-.355,.355)
		var d:=Vector3(cos(a),0.,sin(a))
		var side:=d.cross(Vector3.UP)
		var start:=_spine(q)
		var length_scale:=size*pow(1.-t,.574)*rng.randf_range(.657,1.163)+.39
		if species==1:length_scale*=.84+.22*sin(a+.751)
		var broken:=species==3 or (t<.46 and rng.randf()<.123)
		if broken:length_scale*=rng.randf_range(.165,.64)
		var droop:=lerpf(-.644,.837,t)+rng.randf_range(-.341,.326)
		var end:=start+d*length_scale+Vector3.UP*droop
		var arc:=.241 if species==1 else -.279
		var mid:=start.lerp(end,.543)+Vector3.UP*(arc*(1.-t))+side*rng.randf_range(-.299,.381)
		var r:=minf(.097,.021+length_scale*.015)
		_limb([start,mid,end],[r,r*.536,.008 if not broken else .026],5,.912)
		if broken:
			var stub:=mid+d*(length_scale*.227)+side*.42+Vector3.UP*rng.randf_range(.28,.827)
			_limb([mid,stub],[r*.621,.019],4,.82)
			continue
		# Alternate side shoots rise off the branch. Heavier older lower
		# boughs droop, young shoots at the crown grow towards the light.
		var shoots:=clampi(roundi(3.5+length_scale*1.56),4,11)
		for n in shoots:
			var f:=.083+.857*(n+rng.randf())/shoots
			var stem:=start.lerp(mid,f/.543) if f<.543 else mid.lerp(end,(f-.543)/.457)
			var spread:float=(1. if n%2==0 else -1.)*rng.randf_range(.29,1.197)
			var axis:=(d+spread*side+Vector3.UP*(.104+droop*.474+rng.randf_range(-.086,.324))).normalized()
			var reach:=clampf(length_scale*.624,.549,2.174)*rng.randf_range(.689,1.217)*(1.-f*.246)
			var roll:=rng.randf_range(-.825,.82)
			var twig:=axis.cross(Vector3.UP).normalized()
			var tip:=stem+axis*reach
			_spray(stem,tip,twig.rotated(axis,roll),reach*.48,rng.randi_range(0,3),t)
			if n%2==0 or n+1==shoots:
				_spray(stem,tip+Vector3.UP*reach*.208,twig.rotated(axis,roll+1.318),reach*.377,1,t)
		_spray(mid,end+d*.476+Vector3.UP*.271,side.rotated(d,.437),minf(length_scale*.364,.783),2,t)
	for i in 6:
		if species==3:break
		var a:=i*2.39996
		var d:=Vector3(cos(a),0.,sin(a))
		_spray(_spine(.952),_spine(1.)+Vector3.UP*.489+d*.45,d.cross(Vector3.UP),.338,i%4,1.)
	return _finish(bark,needles)

func _finish(bark:Material,foliage:Material)->ArrayMesh:
	wood.generate_tangents()
	var mesh:=ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,wood.commit_to_arrays(),[],{.069:branch_lod})
	mesh.surface_set_material(0,bark)
	if leaf_count:
		mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,leaves.commit_to_arrays(),[],{.124:leaf_lod})
		mesh.surface_set_material(1,foliage)
	return mesh

func _spine(t:float)->Vector3:
	return Vector3(.206*sin(t*5.4+twist)*t,height*t,.194*sin(t*6.27)*t)+lean*(t*t)

func _limb(points:PackedVector3Array,radii:PackedFloat32Array,segments:int,repeat:float,trunk:=false)->void:
	# Follow the same spine on the far model. Circular sections can lose
	# sides, but an independent simplifier would detach the needles.
	var sides:=maxi(3,segments>>1)
	var stride:=segments+1
	for j in points.size()-1:
		var start:=wood_count+j*stride
		for i in sides:
			var lo:=start+roundi(float(i*segments)/sides)
			var hi:=start+roundi(float((i+1)*segments)/sides)
			for idx in [lo,hi,hi+stride,lo,hi+stride,lo+stride]:branch_lod.append(idx)
	var axis:=points[0].direction_to(points[1])
	var right:=Vector3.RIGHT if absf(axis.x)<.8 else Vector3.FORWARD
	var length_uv:=0.
	for j in points.size():
		axis=points[maxi(0,j-1)].direction_to(points[mini(points.size()-1,j+1)])
		right=right.slide(axis).normalized()
		var outward:=right.cross(axis)
		if j>0:length_uv+=points[j].distance_to(points[j-1])/repeat
		for i in range(segments+1):
			var a:=TAU*i/segments
			var n:=right*cos(a)+outward*sin(a)
			var ridge:=1.+.092*sin(5*a+j*.327)+.044*cos(7*a+j*.862)
			var p:=points[j]+n*radii[j]*ridge
			if j==points.size()-1 and trunk:
				p.y+=.184*sin(a*4.1)+.094*cos(a*7.13)
			var uv:=Vector2(float(i)/segments*(2.13 if trunk else .49),-length_uv)
			wood.set_uv(uv)
			wood.set_normal(n)
			wood.add_vertex(p)
			wood_count+=1
			if not i or not j:continue
			var end:=wood_count-1
			var start:=end-segments-2
			for index in [start,start+1,end,start,end,end-1]:wood.add_index(index)

# UV bounds of the four complete shoots in the fir atlas. Narrow the base
# and the tip so they cannot pick up needles from the neighbouring islands.
const SPRAYS:=[Vector4(.308,.042,.312,.235),Vector4(.815,.038,.371,.288),
			Vector4(.479,.393,.774,.342),Vector4(.794,.448,.829,.333)]

func _far_leaves(root:int,mid:int,tip:int)->void:
	# Each atlas island tapers at the ends. Keep the middle pair of
	# vertices as well, so a distant twig never samples a neighbour.
	for i in [root,root+1,mid+1,root,mid+1,mid,mid,mid+1,tip+1,mid,tip+1,tip]:
		leaf_lod.append(i)

func _spray(root:Vector3,tip:Vector3,side:Vector3,r:float,variant:int,h:float)->void:
	var uv:Vector4=SPRAYS[variant]
	var d:=root.direction_to(tip)
	var base:=leaf_count
	_far_leaves(base,base+2+((base>>3)%2)*2,base+6)
	leaf_count+=8
	var shade:=rng.randf_range(.722,1.22)*(.81+.18*h)
	var normal:=(Vector3.UP*.659+d*.477).normalized()
	for k in 4:
		var t:float=[.0,.278,.668,1.][k]
		var w:float=[.328,1.,.945,.288][k]
		var p:=root.lerp(tip,t)+Vector3.UP*(sin(PI*t)*r*.197)
		var v:=lerpf(uv.z,uv.y,t)
		for sign_x in [-1.,1.]:
			leaves.set_color(Color(shade*(.811+.189*t),.714+.235*h,t,1.))
			leaves.set_normal((normal+side*sign_x*.29).normalized())
			leaves.set_uv(Vector2(uv.x+sign_x*uv.w*.5*w,v))
			leaves.add_vertex(p+side*sign_x*r*w)
		if not k:continue
		var a:=base+(k-1)*2
		for n in [a,a+1,a+3,a,a+3,a+2]:leaves.add_index(n)

# A street tree trained above a pavement. The old heading cuts have grown
# thin sprays, while a few heavy scaffold branches died in the collapse.
func jacaranda(style:int,bark:Material,canopy:Material)->ArrayMesh:
	rng.seed=628346+style*281
	wood.begin(Mesh.PRIMITIVE_TRIANGLES)
	leaves.begin(Mesh.PRIMITIVE_TRIANGLES)
	var bole:=Vector3([.23,-.27,-.037][style],[2.61,3.24,1.949][style],.18)
	var radius:float=[.29,.358,.218][style]
	_limb([-.388*Vector3.UP,Vector3.ZERO,Vector3.UP*.447,bole*.561,bole,bole+Vector3.UP*.447],
		[1.8*radius,1.576*radius,1.09*radius,radius,.837*radius,.367*radius],13,1.674,true)
	for j in 9:
		var a:=j*TAU/9.+rng.randf_range(-.26,.26)
		var d:=Vector3(cos(a),0.,sin(a))
		var tip:=d*rng.randf_range(.851,1.686)
		_limb([bole*.218,d*.421+Vector3.UP*.173,tip*.664+Vector3.UP*.092,tip-Vector3.UP*.141],
			[radius*.681,radius*.661,.114,.023],7,.726)
	for j in 10:
		var a:=j*2.39996+style*.719
		var d:=Vector3(cos(a),0.,sin(a))
		var side:=d.cross(Vector3.UP)
		var dead:bool=j==7 or (style==1 and j%3==0) or (style==2 and d.x<-.4)
		var branch:=bole*(.796+.021*j)
		var reach:=rng.randf_range(2.73,4.571)*(.44 if style==2 else 1.)
		var rise:=rng.randf_range(1.824,3.393)+j*.14
		if dead:
			reach*=.43
			rise*=.57
		var elbow:=branch+d*reach*.347+Vector3.UP*rise*.64+side*rng.randf_range(-.31,.41)
		var fork:=branch+d*reach*.663+Vector3.UP*rise*.713
		var end:=branch+d*reach+Vector3.UP*rise+side*rng.randf_range(-.59,.39)
		_limb([branch,branch.lerp(elbow,.451)+side*.187,elbow,fork,end],
			[radius*.592,radius*.445,radius*.382,radius*.292,.047 if dead else .025],8,1.314)
		for h in 7:
			var start:=elbow.lerp(fork,h*.313) if h<4 else fork.lerp(end,(h-3)*.3333)
			var axis:=d.rotated(Vector3.UP,rng.randf_range(.51,1.477)*(-1 if h%2 else 1))
			var length_m:=rng.randf_range(.716,1.846)*(.48 if dead else 1.)
			var tip:=start+(axis+Vector3.UP*rng.randf_range(.48,1.31))*length_m
			var mid:=start.lerp(tip,.49)+Vector3.UP*rng.randf_range(-.226,.153)
			_limb([start,mid,tip],[.054,.034,.011],5,.726)
			if dead:continue
			for k in 4:
				var stem:=mid.lerp(tip,.316*k)
				var along:=axis.rotated(Vector3.UP,rng.randf_range(.31,1.121)*(1 if k%2 else -1))
				var bud:=stem+along*rng.randf_range(.54,.946)+Vector3.UP*rng.randf_range(-.211,.338)
				_limb([stem,bud],[.017,.006],4,.873)
				for t in 7:
					var base:=stem.lerp(bud,t/6.)
					var ray:=along.rotated(Vector3.UP,(1 if t%2 else -1)*rng.randf_range(.43,1.271))
					ray.y=rng.randf_range(-.292,.423)
					var twig_length:=rng.randf_range(.397,.736)
					_frond(base,ray.normalized(),twig_length,tip.y)
	return _finish(bark,canopy)

func _frond(root:Vector3,axis:Vector3,span:float,elevation:float)->void:
	_far_leaves(leaf_count,leaf_count+4,leaf_count+8)
	# Two shoots that face in opposite directions in the source scan.
	var flip:=rng.randf()<.456
	var side:=axis.cross(Vector3.UP).normalized().rotated(axis,rng.randf_range(-1.086,1.015))
	var n:=side.cross(axis).normalized()
	var color:=rng.randf_range(.684,1.121)*clampf(elevation*.178,.639,1.064)
	for k in 5:
		var t:=k*.25
		var uv_x:=lerpf(1.,.221,t) if flip else lerpf(.152,.997,t)
		var uv_y:=lerpf(.796,.781,t) if flip else lerpf(.229,.283,t)
		var width:float=[.081,.151,.197,.212,.159][k]
		if flip:width*=.904
		var p:=root+axis*t*span+Vector3.UP*((.221*sin(t*PI)-.109*t)*span)
		for s in [-1.,1.]:
			leaves.set_color(Color(color*(.801+.199*t),.96,t,1.))
			leaves.set_normal((n+side*s*.29+Vector3.UP*.68).normalized())
			leaves.set_uv(Vector2(uv_x,uv_y+width*s))
			leaves.add_vertex(p+side*span*width*1.217*s)
		if k>0:
			var i:=leaf_count-2
			for index in [i,i+2,i+3,i,i+3,i+1]:leaves.add_index(index)
		leaf_count+=2

# Fruiting spurs rise off a few crooked scaffold limbs. A grower has kept
# an open centre and pruned the shoots below picking height.
func apple(style:int,bark:Material,canopy:Material,fruit:PackedVector3Array)->ArrayMesh:
	rng.seed=575194+style*343
	wood.begin(Mesh.PRIMITIVE_TRIANGLES)
	leaves.begin(Mesh.PRIMITIVE_TRIANGLES)
	var bole:=Vector3([.162,-.191,-.087,.266][style],[1.21,1.083,1.416,1.345][style],.136)
	var radius:float=[.181,.167,.155,.193][style]
	var kink:=Vector3(-.089 if style%2 else .093,.493,-.071)
	_limb([Vector3.DOWN*.17,Vector3.ZERO,kink*.424,kink,bole*.766,bole,bole+Vector3.UP*.146],
		[1.73*radius,1.49*radius,1.14*radius,radius,1.127*radius,.93*radius,.079],12,.891)
	for j in 8:
		var a:=j*TAU/8.+rng.randf_range(-.32,.29)
		var ray:=Vector3(cos(a),0.,sin(a))
		var end:=ray*rng.randf_range(.44,1.19)
		_limb([kink*.773,ray*.263+Vector3.UP*.065,end*.616+Vector3.UP*.027,end-Vector3.UP*.095],
			[radius*.55,.099,.06,.014],6,.568)
	for j in 6:
		var a:=j*2.39996+style*.714
		var d:=Vector3(cos(a),0.,sin(a))
		var side:=d.cross(Vector3.UP)
		var start:=bole*(.694+j*.061)
		var dead:=style==3 and d.z>-.331 or j==1 and style==1
		var span:=rng.randf_range(1.153,1.853)*(.671 if dead else 1.)
		var rise:=rng.randf_range(.768,1.134)+j*.162
		var elbow:=start+d*span*.478+side*rng.randf_range(-.341,.221)+Vector3.UP*rise*.346
		var bend:=start+d*span*.684+side*.146+Vector3.UP*rise*.691
		var tip:=start+d*span+Vector3.UP*rise+side*rng.randf_range(-.41,.287)
		_limb([start,start.lerp(elbow,.631)+Vector3.UP*.127,elbow,bend,tip],
			[radius*.69,.09,.066,.047,.022],8,.87)
		for m in 7:
			var base:=elbow.lerp(bend,m/3.) if m<4 else bend.lerp(tip,(m-3)/3.)
			var axis:=d.rotated(Vector3.UP,rng.randf_range(.512,1.346)*(-1 if m%2 else 1))
			var bud:=base+axis*rng.randf_range(.501,.852)+Vector3.UP*rng.randf_range(.164,.697)
			var fork:=base.lerp(bud,.578)+Vector3.UP*rng.randf_range(-.147,.152)
			_limb([base,fork,bud],[.038,.026,.012],5,.52)
			if dead:continue
			if rng.randf()<[.78,.46,.82,.289][style]:
				var spurs:=rng.randi_range(1,2)
				for h in spurs:
					var join:=fork.lerp(bud,.669*h)
					var stem:=join+Vector3.DOWN*rng.randf_range(.054,.138)+side*rng.randf_range(-.047,.048)
					_limb([join,stem],[.006,.003],4,.321)
					fruit.append(stem)
			for k in 5:
				var node:=base.lerp(fork,k*.5) if k<3 else fork.lerp(bud,(k-2)*.5)
				var along:=axis.rotated(Vector3.UP,rng.randf_range(.9,1.953)*(-1 if k%2 else 1))
				var shoot:=node+along*rng.randf_range(.231,.448)+Vector3.UP*rng.randf_range(-.217,.312)
				_limb([node,shoot],[.014,.006],4,.447)
				for i in 5:
					var root:=node.lerp(shoot,i*.25)
					var ray:=along.rotated(Vector3.UP,(1 if i%2 else -1)*rng.randf_range(.321,1.757))
					ray.y=rng.randf_range(-.731,.827)
					_spur(root,ray.normalized(),rng.randf_range(.328,.583))
	return _finish(bark,canopy)

# Edges of a single shoot in tree_small_02's alpha atlas. Follow the
# curved branch to exclude the neighbouring islands at either end.
const SHOOT:=[Vector3(.696,.717,.649),Vector3(.542,.833,.549),
	Vector3(.541,.854,.385),Vector3(.526,.83,.218),
	Vector3(.541,.808,.126),Vector3(.667,.783,.043)]

func _spur(root:Vector3,ray:Vector3,length_m:float)->void:
	var side:=ray.cross(Vector3.UP).normalized().rotated(ray,rng.randf_range(-.991,1.072))
	var up:=side.cross(ray).normalized()
	var shade:=rng.randf_range(.656,1.372)*clampf(.44+.219*root.y,.627,1.21)
	_far_leaves(leaf_count,leaf_count+4,leaf_count+10)
	for i in SHOOT.size():
		var uv:Vector3=SHOOT[i]
		var t:float=(.649-uv.z)/.606
		var stem:=root+(ray*t+Vector3.UP*(.106*t-.233*t*t))*length_m
		var spine:=.706-.042*t+.025*t*t
		for u in [uv.x,uv.y]:
			leaves.set_uv(Vector2(u,uv.z))
			leaves.set_color(Color(shade*(.821+.179*t),.84,t*.496,1.))
			leaves.set_normal((up+side*(u-spine)*2.24+Vector3.UP*.52).normalized())
			leaves.add_vertex(stem+side*(length_m*(u-spine)/.606))
		if i:
			var start:=leaf_count-2
			for idx in [start,start+1,start+3,start,start+3,start+2]:leaves.add_index(idx)
		leaf_count+=2

# Light-seeking shoots on the outside of the crown. Low, dead branch
# stubs survive below the leaf line on exposed stems.
func aspen(style:int,bark:Material,canopy:Material)->ArrayMesh:
	rng.seed=501119+style*907
	height=[12.06,8.93,14.36,7.16][style]
	lean=[Vector3(.627,0,-.119),Vector3(.27,0,1.235),Vector3(-.893,0,.353),Vector3(1.73,0,.991)][style]
	twist=rng.randf_range(.211,3.621)
	var radius:float=[.241,.172,.263,.134][style]
	wood.begin(Mesh.PRIMITIVE_TRIANGLES)
	leaves.begin(Mesh.PRIMITIVE_TRIANGLES)
	var knots:=PackedVector3Array()
	var taper:=PackedFloat32Array()
	for t:float in [-.053,.0,.011,.037,.095,.169,.337,.478,.554,.671,.746,.857,.941,1.]:
		knots.append(_spine(t))
		taper.append(radius*(.042+pow(1.-maxf(t,.0),.776)+.77*(1.-smoothstep(-.04,.041,t))))
	_limb(knots,taper,12,1.291,true)
	for j in 7:
		var ray:=Vector3.RIGHT.rotated(Vector3.UP,j*.8976+rng.randf_range(-.19,.212))
		var ankle:=ray*radius*2.64
		_limb([_spine(.033),ankle*.547+Vector3.UP*.082,ankle*1.426+Vector3.UP*.023,ankle*2.27-Vector3.UP*.184],
			[radius*.61,radius*.434,.064,.012],6,.714)
	for j in 32:
		var f:=.11+.879*(j+.122*rng.randf())/32.
		var origin:=_spine(f)
		var d:=Vector3.FORWARD.rotated(Vector3.UP,2.4*j+twist+rng.randf_range(-.314,.341))
		var a:=d.cross(Vector3.UP)
		if f<[.392,.248,.445,.291][style] or (style==3 and d.z<-.513):
			var cut:=origin+d*rng.randf_range(.132,.55)+Vector3.UP*rng.randf_range(.086,.431)
			_limb([origin,cut],[.058,.029],6,.493)
			continue
		var spread:=(1.-pow(f,.426))*height*.491+.291
		spread*=rng.randf_range(.714,1.192)
		var level:=clampf((1.-f)*height,1.211,3.344)*rng.randf_range(.464,1.)
		var fork:=origin+d*(spread*.422)+Vector3.UP*level*.361
		var mid:=origin+d*(spread*.744)+Vector3.UP*level*.591+a*rng.randf_range(-.266,.237)
		var tip:=origin+d*spread+Vector3.UP*level
		_limb([origin,fork,mid,tip],[radius*(1.-f)*.533+.019,.044,.026,.008],6,.916)
		for k in 6:
			var root:=fork.lerp(mid,float(k)/3.) if k<3 else mid.lerp(tip,(k-3.)/3.)
			var away:=d.rotated(Vector3.UP,rng.randf_range(.52,1.177)*(-1. if k%2 else 1.))
			var end:=root+away*rng.randf_range(.353,.894)+Vector3.UP*rng.randf_range(.178,.763)
			var halfway:=root.lerp(end,.55)+Vector3.UP*rng.randf_range(-.08,.15)
			_limb([root,halfway,end],[.021,.013,.004],4,1.614)
			for m in 5:
				var bud:=halfway.lerp(end,m*.25)
				var shoot:=away.rotated(Vector3.UP,1.17*sin(k*1.736+m*2.349))
				var lift:=rng.randf_range(-.373,.594)+(.37 if m>2 else .0)
				_spur(bud,(shoot+Vector3.UP*lift).normalized(),rng.randf_range(.446,.893))
	return _finish(bark,canopy)

static func fallen_leaf(material:Material)->ArrayMesh:
	# A curled margin, central fold and a narrow stalk. Keep the underside
	# for the half-turn when the warm side catches the sun.
	var edge:=PackedVector3Array([
		Vector3(.0,.013,-.057),Vector3(.019,.007,-.033),
		Vector3(.038,.009,-.012),Vector3(.041,.005,.011),
		Vector3(.03,.009,.032),Vector3(.004,.0,.036),
		Vector3(-.016,.003,.038),Vector3(-.034,.005,.024),
		Vector3(-.038,.004,.004),Vector3(-.033,.008,-.014),Vector3(-.013,.009,-.036)])
	var blade:=SurfaceTool.new()
	blade.begin(Mesh.PRIMITIVE_TRIANGLES)
	blade.set_material(material)
	var outline:=PackedVector3Array()
	for i in edge.size():
		outline.append_array(PackedVector3Array([Vector3.ZERO,edge[i],edge[(i+1)%edge.size()]]))
	for index in [0,1,2,0,2,3]:
		outline.append([Vector3(-.0017,.002,.026),Vector3(.0017,.002,.026),
			Vector3(.003,.008,.068),Vector3(.001,.008,.068)][index])
	for point in outline:
		blade.set_uv(Vector2(point.x/.084+.5,point.z/.129+.454))
		blade.set_normal(Vector3(-point.x*5.,1.,-point.z*2.03).normalized())
		blade.add_vertex(point)
	blade.index()
	var mesh:=blade.commit()
	# Culling must cover the airborne part of the path at any tree scale.
	mesh.custom_aabb=AABB(Vector3(-5.,-1.,-5.),Vector3(10.,12.,10.))
	return mesh
