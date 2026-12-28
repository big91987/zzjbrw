extends RefCounted

## A glacial cut through two basalt flows. Use the channel centre both
## for the ground profile and for keeping random tree trunks off the bed.
# The back road skirts the trestles supporting the eastern cooling cell.
const BACK_ROAD:=[Vector2(-41.,-178.),Vector2(-39.117,-186.441),
	Vector2(-36.863,-195.496),Vector2(-35.761,-203.962),Vector2(-35.132,-210.16),
	Vector2(-37.693,-218.214),Vector2(-43.245,-224.539),Vector2(-49.603,-229.511),
	Vector2(-59.307,-232.263),Vector2(-68.342,-233.71),Vector2(-86.58,-234.95),Vector2(-108.,-235.9)]
const WALLS:=[
	["prisms",-151.48,-13.72,1.261,.822],
	["breakers",-167.27,12.72,.687,1.342],
	["prisms",-181.17,-16.14,.241,.923],
	["organ",-195.62,15.34,1.08,1.046],
	["breakers",-202.49,-9.814,.764,1.174],
	["overhang",-218.08,-12.175,.219,1.081],
	["prisms",-227.36,11.497,.53,1.132],
	["organ",-241.34,-13.562,.071,1.131],
	["overhang",-246.092,12.229,.638,.862],
	["ebb_steps",-255.392,-8.443,-.436,.922]]
# Blocks whose outcrop can be traced back to a broken joint higher up.
# Coordinates are chainage along X, offset from the bed, scale and roll.
const FALLS:=[
	[-143.03,-6.772,1.18,-.773],[-145.724,-7.54,1.527,.141],
	[-149.741,-5.026,.817,.36],[-155.23,-9.469,1.587,-.498],
	[-160.066,7.428,1.178,1.193],[-163.31,5.326,.772,.147],
	[-169.745,7.43,1.267,.649],[-176.54,-7.416,1.616,-.214],
	[-179.77,-6.961,.743,1.021],[-183.774,-9.274,1.476,.407],
	[-184.017,5.434,.842,-.217],[-186.186,6.428,.682,-.522],
	[-194.041,5.644,1.578,-.731],[-198.026,5.342,.812,1.41],
	[-199.94,-5.831,.683,-.874],[-203.99,-6.41,1.259,-.513],
	[-212.473,-6.143,1.218,.341],[-216.557,9.436,1.947,.794],
	[-218.523,7.629,1.251,.427],[-220.652,5.218,.846,.537],
	[-225.62,-7.16,1.214,-.823],[-230.34,6.032,1.673,-.527],
	[-232.334,4.819,.634,1.327],[-235.98,-8.072,1.184,.649],
	[-240.364,-6.392,.781,-.414],[-242.636,6.033,1.176,1.154],
	[-248.692,4.543,.572,.988],[-250.078,-5.732,.884,-.225],
	[-252.664,-6.38,1.632,-.271],[-254.98,6.253,1.097,-.734],
	[-257.531,6.994,1.273,.117],[-260.435,4.694,1.631,.856]]
# Sea stacks stand clear of the swimming lane and the northern channel light.
const STACKS:=[
	["breakers",-267.651,-1.236,-279.117,-1.882,1.047],
	["ebb_steps",-272.49,-1.477,-274.8,-.86,.891],
	["prisms",-265.112,-2.096,-243.547,-2.539,1.132],
	["ebb_steps",-268.531,-1.511,-249.684,2.977,.724],
	["organ",-248.131,7.336,-214.962,-1.781,1.266],
	["breakers",-258.93,1.035,-212.96,-1.241,1.141],
	["overhang",-249.486,5.48,-294.286,-1.417,1.12]]

static func center(x:float)->float:
	return -258.7+.149*(x+260.)+sin((x+238.)*.113)*4.15+sin((x+191.)*.051)*3.834

static func shoulder(x:float)->float:
	return 5.41+1.04*cos(x*.17)+1.783*sin(x*.078+1.427)

static func bed(x:float)->float:
	var beach:=.8+(x+252.)*.177
	var gorge:=5.28+(x+226.)*.043+sin((x+211.)*.103)*.513+.351*sin((x+199.)*.231)
	return lerpf(beach,gorge,smoothstep(-239.,-216.,x))

static func section(x:float,z:float)->Vector2:
	var d:=z-center(x)
	var reach:=smoothstep(-277.,-256.,x)*(1.-smoothstep(-139.,-96.,x))
	return Vector2(-reach*(1.-smoothstep(17.,36.,absf(d))),d)

static func roadbed(x:float,z:float,h:float)->float:
	# The return road crosses the lip of the boiler yard. A narrow bench
	# keeps its outer wheels from dropping into the gully below the wall.
	var p:=Vector2(x,z)
	var nearest:=11.
	for i in range(4,BACK_ROAD.size()-1):
		nearest=minf(nearest,p.distance_to(Geometry2D.get_closest_point_to_segment(p,BACK_ROAD[i],BACK_ROAD[i+1])))
	var ramp:=7.46+.491*smoothstep(-93.,-62.,x)*(1.-smoothstep(-62.,-42.,x))
	ramp+=.556*(1.-smoothstep(-111.,-87.,x))
	var edge:=smoothstep(-114.,-104.,x)*(1.-smoothstep(-221.,-211.,z))
	return lerpf(h,ramp,edge*(1.-smoothstep(3.163,9.713,nearest)))

static func grade(x:float,z:float,h:float,grain:float)->float:
	var uv:=section(x,z)
	if uv.x>=0.:return h
	var froth:=smoothstep(-262.,-243.,x)
	var bank:=absf(uv.y)-shoulder(x)-grain*1.28
	var sides:=smoothstep(-.114,12.693,bank)
	var ridge:=6.218+1.607*sin(.239*x+.167*z)+3.612*grain
	var apron:=bed(x)+absf(uv.y)*.036+.074*sin(z*.973+x*.664)+.118*grain
	apron+=sides*ridge*(.26+.74*froth)
	var cut:=lerpf(apron,maxf(h,apron),smoothstep(8.,17.,bank))
	return lerpf(h,cut,-uv.x)

static func clear(x:float,z:float)->bool:
	return x< -114. and z< -207. and absf(z-center(x))<maxf(4.82,shoulder(x)+.6)

static func build(world:WorldBuilder)->void:
	var field:=Node3D.new()
	field.name="BasaltCove"
	world.add_child(field)
	for ledge in WALLS:
		var x:float=ledge[1]
		var side:float=ledge[2]
		var z:=center(x)+side
		var yaw:=-atan((center(x+7.)-center(x-7.))/14.)
		if side>0.:yaw+=PI
		_outcrop(world,field,ledge[0],Vector3(x,bed(x)+ledge[3],z),yaw,ledge[4])
	for i in FALLS.size():
		var block:Array=FALLS[i]
		var x:float=block[0]
		var z:float=center(x)+block[1]
		var size:float=block[2]
		var n:=world.normal_at(x,z,size*.81)
		var frame:=Node3D.new()
		frame.position=Vector3(x,world.height_at(x,z)-.102*size,z)
		frame.basis=world._align_to_normal(n,block[3]).scaled(Vector3.ONE*size)
		field.add_child(frame)
		world._place_structure(frame,"talus_%d"%(i%3),Vector3.ZERO,0.)
	for cliff in STACKS:
		_outcrop(world,field,cliff[0],Vector3(cliff[1],cliff[2],cliff[3]),cliff[4],cliff[5])

static func _outcrop(world:WorldBuilder,field:Node3D,kind:String,at:Vector3,yaw:float,size:float)->void:
	var frame:=Node3D.new()
	frame.transform=Transform3D(Basis(Vector3.UP,yaw).scaled(Vector3.ONE*size),at)
	field.add_child(frame)
	world._place_structure(frame,kind,Vector3.ZERO,.0)

static func groves(world:WorldBuilder,groups:Array,points:PackedVector2Array,colliders:StaticBody3D)->void:
	# The ash shelf and the windbreak above the sea are too dry for old
	# firs. Young stands spread along seeps at the toes of the bluffs.
	var rng:=RandomNumberGenerator.new()
	rng.seed=719384
	var pillars:Array[Rect2]=[]
	for block in world.get_node("BasaltCove").get_children():
		var shell:MeshInstance3D=block.get_child(0).get_child(0)
		var bounds:=shell.global_transform*shell.get_aabb()
		pillars.append(Rect2(bounds.position.x,bounds.position.z,bounds.size.x,bounds.size.z).grow(.363))
	var count:=0
	for grove in [
			[-105,-250,27,20.,15.],[-130,-248,29,25.,12.],
			[-146,-221,33,24.,18.],[-159,-268,36,22.,14.],[-169,-223,31,17.,9.],
			[-183,-273,34,18.,16.],[-197,-229,33,19.,17.],
			[-218,-284,23,18.,11.],[-230,-224,20,15.,12.],
			[-92,-274,18,16.,8.],[-68,-253,36,31.,14.],
			[-48,-234,25,15.,11.],[4,-227,35,21.,11.],[35,-236,24,18.,11.]]:
		for k in grove[2]:
			var d:=Vector2.from_angle(rng.randf()*TAU)*sqrt(rng.randf())
			var p:=Vector2(grove[0]+grove[3]*d.x,grove[1]+grove[4]*d.y)
			if clear(p.x,p.y) or world._near_town_plaza(p.x,p.y,38.) or world.north.under_wires(p):continue
			if world.road_distance(p.x,p.y)<5.63:continue
			var h:=world.height_at(p.x,p.y)
			if h<world.water_y+1.31 or world.normal_at(p.x,p.y).y<.827:continue
			var obstructed:=false
			for rock in pillars:
				if rock.has_point(p):
					obstructed=true
					break
			if obstructed:continue
			var nearest:=INF
			for q in points:
				nearest=minf(nearest,q.distance_squared_to(p))
				if nearest<5.28:break
			if nearest<5.28:continue
			var type:=rng.randi_range(0,3) if nearest>12.5 else rng.randi_range(1,3)
			var growth:=rng.randf_range(.63,1.246)*(.749 if nearest<9. else 1.)
			var posture:=Basis(Vector3.UP,rng.randf()*TAU).scaled(Vector3.ONE*growth)
			groups[5+type].append(Transform3D(posture,Vector3(p.x,h-.078,p.y)))
			var radius:float=[.241,.172,.263,.134][type]*growth
			world._add_cylinder_collider(colliders,Vector3(p.x,h+1.83,p.y),radius,4.084)
			points.append(p)
			count+=1
	print_verbose("Aspens on the sheltered slopes ",count)
	_litter(world,groups)
	# Timber washed into the bends of the stream. Keep the root balls
	# clear of the mid-channel route used by returning vehicles.
	var timber:=Node3D.new()
	timber.name="Driftwood"
	world.add_child(timber)
	for branch in [[-129.682,-5.378,.328,1.321],[-137.133,5.154,-.245,.92],
			[-156.135,5.632,3.318,1.248],[-165.389,-4.895,2.739,1.053],
			[-181.114,6.132,-.152,.963],[-190.037,-4.917,3.432,1.18],
			[-209.38,5.288,-.243,1.197],[-238.426,4.851,.379,.889],
			[-246.046,-4.736,3.185,.91]]:
		var x:float=branch[0]
		var yaw:float=branch[2]-atan((center(x+2.)-center(x-2.))/4.)
		var scan:="dead_tree_trunk_02" if branch[1]>0. else "dead_tree_trunk"
		world._spawn_model_grounded(scan,x,center(x)+branch[1],yaw,branch[3],timber,-.028,true)

static func _litter(world:WorldBuilder,groups:Array)->void:
	var rng:=RandomNumberGenerator.new()
	rng.seed=67132
	var ground:Array[Transform3D]=[]
	for k in range(5,groups.size()):
		for tree:Transform3D in groups[k]:
			for i in 18:
				var shift:=Vector2.from_angle(rng.randf()*TAU)*rng.randf_range(.34,3.478)
				var x:=tree.origin.x+shift.x
				var z:=tree.origin.z+shift.y
				var h:=world.height_at(x,z)
				var up:=world.normal_at(x,z,.061)
				if h<world.water_y+.04 or up.y<.691:continue
				var pose:=world._align_to_normal(up,rng.randf()*TAU)
				pose=pose.scaled(Vector3.ONE*rng.randf_range(.746,1.233))
				ground.append(Transform3D(pose,Vector3(x,h+.006,z)))
	var material:=ShaderMaterial.new()
	material.shader=preload("res://shaders/falling_leaf.gdshader")
	world.vegetation.append(material)
	var mesh:=preload("res://scripts/trees.gd").fallen_leaf(material)
	world._spawn_chunks("AspenLeaves",mesh,ground,false,51.)

static func scree(world:WorldBuilder,gravel:Array,brush:Array,thorn:Array,meadow:Mesh)->void:
	var rng:=RandomNumberGenerator.new()
	rng.seed=769921
	var tufts:Array[Transform3D]=[]
	# Above the old high-water mark the forks of the dry stream are
	# lined with salt grass. Finer chips have rolled down into the bed.
	for i in 227:
		var x:=rng.randf_range(-258.,-121.)
		var d:=rng.randf_range(2.889,12.294)*(-1. if rng.randf()<.5 else 1.)
		var anchor:=Vector2(x,center(x)+d)
		var flood:=rng.randf()<.391 and x> -245.
		if flood:
			anchor.y=center(x)+signf(d)*(3.936+1.391*sin(x*.257)+.746*cos(x*.72))
		var lush:=rng.randf()<.53
		for j in rng.randi_range(8,26):
			var r:=rng.randf()
			var v:=Vector2.from_angle(rng.randf()*TAU)*sqrt(r)*Vector2(3.314,.941 if flood else 2.518)
			var p:=anchor+v
			var h:=world.height_at(p.x,p.y)
			var n:=world.normal_at(p.x,p.y,.217)
			var gap:=absf(p.y-center(p.x))
			if h<world.water_y-.412 or n.y<.677:continue
			var at:=Vector3(p.x,h,p.y)
			var pose:=world._align_to_normal(n,rng.randf()*TAU)
			if flood and lush and h>world.water_y+.442 and gap>1.511:
				var scale:=rng.randf_range(.56,1.723)*lerpf(1.4,.77,r)
				tufts.append(Transform3D(pose.scaled(Vector3.ONE*scale),at-Vector3.UP*.022))
			elif (j==2 or j==5) and lush and h>world.water_y+.526 and gap>3.27:
				var size:=rng.randf_range(.637,1.769)
				var crown:=world._align_to_normal(n.lerp(Vector3.UP,.663).normalized(),rng.randf()*TAU)
				var plant:=Transform3D(crown.scaled(Vector3.ONE*size),at-Vector3.UP*.053*size)
				if j==2:brush.append(plant)
				else:thorn.append(plant)
			else:
				var diameter:=.049+(.125+.615*smoothstep(2.72,9.364,gap))*(1.-r)*pow(rng.randf(),1.366)
				WorldBuilder.Landforms.scatter(gravel,at,pose,diameter)
	world._spawn_chunks("Grass",meadow,tufts,false,61.)
