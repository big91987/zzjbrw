extends RefCounted

## Emergent vegetation and former high-water lines. Follow the actual bed,
## leaving the launch ramp, spill channel and intake approach clear.
var rng:=RandomNumberGenerator.new()
var mesh:=SurfaceTool.new()
var afloat:=false

func _v(pos:Vector3,pigment:Color,u:float,v:float)->void:
	mesh.set_color(pigment)
	mesh.set_uv(Vector2(u,v))
	mesh.set_uv2(Vector2(float(afloat),maxf(.0,pos.y)))
	mesh.add_vertex(pos)

func _strip(a:Vector3,b:Vector3,c:Vector3,d:Vector3,base:Color,tip:Color,v:float,w:float)->void:
	_v(a,base,.0,v)
	_v(b,base,1.,v)
	_v(c,tip,.0,w)
	_v(c,tip,.0,w)
	_v(b,base,1.,v)
	_v(d,tip,1.,w)

func _stalk(origin:Vector3,lean:Vector3,h:float)->void:
	var stem:=Color("#999243").srgb_to_linear()
	var husk:=Color("#703d20").srgb_to_linear()
	var bottom:=origin
	var radius:=.0162
	var previous:=stem.darkened(.58)
	var shape:=[[.0,.016],[.438,.012],[.784,.0082],[.791,.027],[.941,.027],[.953,.006],[1.,.003]]
	for i in range(1,shape.size()):
		var row:Array=shape[i]
		var pigment:Color=stem if i<3 or i==6 else husk.lerp(Color("#c8894a").srgb_to_linear(),.361 if i==5 else .06)
		var top:=origin+Vector3.UP*float(row[0])*h+lean*pow(row[0],2.)
		for n in 6:
			var u:=Vector3.RIGHT.rotated(Vector3.UP,n*TAU/6.)
			var v:=Vector3.RIGHT.rotated(Vector3.UP,(n+1)*TAU/6.)
			_strip(bottom+radius*u,bottom+radius*v,top+u*float(row[1]),top+v*float(row[1]),previous,pigment,.0,1.)
		previous=pigment
		radius=row[1]
		bottom=top

func _sedge(tall:bool)->void:
	var shoot:=Color("#8da844").srgb_to_linear()
	for j in (6 if tall else 9):
		var local:=Vector3(rng.randf_range(-.35,.35),-.088,rng.randf_range(-.318,.318))
		var h:=rng.randf_range(1.128,1.624) if tall else rng.randf_range(.424,.912)
		if tall and j%2==0:
			_stalk(local,Vector3.RIGHT.rotated(Vector3.UP,rng.randf()*TAU)*.158,h)
		for i in 7:
			var phi:=rng.randf()*TAU
			var out:=Vector3.FORWARD.rotated(Vector3.UP,phi)
			var width:=rng.randf_range(.014,.033)
			var tip:=rng.randf_range(.634,.988)*h
			var curve:=rng.randf_range(.116,.593)
			var fold:=.916 if i==0 else rng.randf_range(.062,.459)
			var hue:=Color("#c59246").srgb_to_linear() if i==0 or i==4 else shoot.lerp(Color("#465635").srgb_to_linear(),rng.randf())
			var prev:=local
			var spine:=out.cross(Vector3.UP)*width
			var first:=hue.darkened(.724)
			for k in range(1,6):
				var t:=float(k)*.2
				var next:=local+out*(curve*tip*t*t)+Vector3.UP*tip*t*(1.201-fold*t*t)
				var end:=out.cross(Vector3.UP).rotated(Vector3.UP,t*t*.68)*width*(1.001-t*t)
				var last:=hue*(.34+.74*t)
				_strip(prev-spine,prev+spine,next-end,next+end,first,last,t-.2,t)
				prev=next
				spine=end
				first=last

func _lilies(flower:bool)->void:
	for j in 5:
		var a0:=j*TAU*.2+rng.randf_range(-.216,.216)
		var centre:=Vector3.RIGHT.rotated(Vector3.UP,a0)*rng.randf_range(.192,.304)
		var r:=rng.randf_range(.103,.184)
		var pigment:=Color("#6f9038").srgb_to_linear().lerp(Color("#39572d").srgb_to_linear(),rng.randf())
		var start:=rng.randf()*TAU
		centre.y=.011+j*.0024
		for k in 14:
			var a:=start+k*.431
			var b:=a+.431
			var u:=Vector3.RIGHT.rotated(Vector3.UP,a)*r
			var v:=Vector3.RIGHT.rotated(Vector3.UP,b)*r
			u.y=.009*cos(3.*a)+.017
			v.y=.009*cos(3.*b)+.017
			var rim:=pigment.lerp(Color("#999032").srgb_to_linear(),rng.randf()*.32)
			_v(centre,pigment.darkened(.151),.5,.0)
			_v(centre+u,rim,.0,1.)
			_v(centre+v,rim,1.,1.)
	if not flower:return
	for j in 19:
		var a:=j*2.401
		var h:=float(j)/18.
		var petal:=Vector3.RIGHT.rotated(Vector3.UP,a)
		var w:=petal.cross(Vector3.UP)
		var reach:=lerpf(.134,.038,h)
		var t:=lerpf(.049,.126,h)
		var base:=Vector3(.0,.018,.0)
		var prev:=Vector3.ZERO
		var pigment:=Color("#dda128").srgb_to_linear()
		var white:=Color("#fff8e6").srgb_to_linear() if j>=6 else Color("#f9c1a2").srgb_to_linear()
		for n in range(1,6):
			var q:=n*.2
			var tip:=petal*reach*q+Vector3.UP*(.018+t*q*q)
			var end:=w*.034*sin(q*PI)
			var col:=white.lerp(pigment,(1.-q)*.317)
			_strip(base-prev,base+prev,tip-end,tip+end,pigment,col,q-.2,q)
			base=tip
			prev=end
			pigment=col

func plant(world:WorldBuilder,stone:Mesh)->void:
	rng.seed=21463
	var groups:=[[],[],[],[]]
	var riprap:Array[Transform3D]=[]
	var gravel:Array[Transform3D]=[]
	# Find the intersection of each transect with the triangulated terrain,
	# then use the bank gradient and fetch to separate shingle from rushes.
	for i in 136:
		var a:float=(i+rng.randf())*TAU/136.
		var radius:=GameData.WATER_RADIUS*Vector2.from_angle(a)
		var lo:=.75
		var hi:=1.32
		var bank:=Vector2.ZERO
		for m in 8:
			var mid:float=(lo+hi)*.5
			bank=GameData.WATER_CENTER+radius*mid
			if world.height_at(bank.x,bank.y)>world.water_y:hi=mid
			else:lo=mid
		if bank.x> -56. and absf(bank.y+60.)<6.7:continue
		if bank.y< -106. and bank.x> -110. and bank.x< -86.:continue
		if bank.y> -45. and absf(bank.x+116.)<6.11:continue
		var land:=radius.normalized()
		var along:=land.orthogonal()
		var shelter:=.331*sin(9.*a)+.421*cos(5.*a)+.248*sin(18.*a)
		var dumped:=bank.y< -106. and bank.x> -134.
		if shelter<.048 or dumped:
			for j in (38 if dumped else 17):
				var p:=bank+along*rng.randf_range(-2.411,2.411)+land*rng.randfn(1.24,3.43)
				var y:=world.height_at(p.x,p.y)
				var size:=rng.randf_range(.17,.91) if dumped else rng.randf_range(.084,.383)
				if y<world.water_y-size*.47 or y>world.water_y+2.61:continue
				var basis:=world._align_to_normal(world.normal_at(p.x,p.y),rng.randf()*TAU)
				basis=basis.scaled_local(Vector3(size,size*.632,size*rng.randf_range(.877,1.818)))
				riprap.append(Transform3D(basis,Vector3(p.x,y-.083*size,p.y)))
		for j in 17:
			var p:=bank+along*rng.randf_range(-1.924,1.924)+land*rng.randfn(-.109,2.7)
			var y:=world.height_at(p.x,p.y)
			if y<world.water_y-.586:continue
			var s:=rng.randf_range(.027,.124)
			var basis:=Basis(Vector3.UP,rng.randf()*TAU).scaled_local(Vector3(s,s*.51,s*1.6))
			gravel.append(Transform3D(basis,Vector3(p.x,y-.009,p.y)))
		if shelter< -.16 or dumped:continue
		for j in (7 if shelter>.21 else 3):
			var p:=bank+along*rng.randfn(0.,1.22)+land*rng.randfn(.0,1.59)
			var y:=world.height_at(p.x,p.y)
			if y<world.water_y-.509 or y>world.water_y+.962:continue
			var s:=rng.randf_range(.549,1.182)
			var t:=Transform3D(Basis(Vector3.UP,rng.randf()*TAU).scaled(Vector3.ONE*s),Vector3(p.x,y,p.y))
			groups[int(y<.894 and rng.randf()>.313)].append(t)
		if shelter>.251 and rng.randf()>.45:
			for j in rng.randi_range(4,10):
				var p:=bank+along*rng.randfn(.0,1.212)-land*rng.randf_range(1.36,4.576)
				if world.height_at(p.x,p.y)>world.water_y-.134:continue
				var s:=rng.randf_range(.573,1.126)
				var basis:=Basis(Vector3.UP,rng.randf()*TAU).scaled_local(Vector3(s,1.,s))
				groups[3 if j==0 else 2].append(Transform3D(basis,Vector3(p.x,world.water_y,p.y)))
	for i in 4:
		afloat=i>=2
		mesh.begin(Mesh.PRIMITIVE_TRIANGLES)
		if afloat:_lilies(i==3)
		else:_sedge(i==1)
		mesh.generate_normals()
		mesh.index()
		mesh.set_material(world.water.marsh)
		world._spawn_chunks(["Sedge","Cattail","Floating","Blossom"][i],mesh.commit(),groups[i],true,65. if afloat else 123.)
	world._spawn_chunks("Riprap",stone,riprap,true,137.)
	world._spawn_chunks("Talus",stone,gravel,false,48.)
