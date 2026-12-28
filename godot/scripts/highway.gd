extends RefCounted

## Reconstruction of the old road edges. Measure stations along the very
## same centreline the terrain uses; the shoulders need not be level.
const SHOULDER:=4.095
const BAY:=2.2
const BARRIERS:=[
	# Road index, side, start and end in metres. Leave the orchard pull-in,
	# the projection house stairs and the hotel forecourt open.
	[8,-1,29.73,73.12],
	[8,-1,80.76,88.37],
	[8,1,48.179,53.824],
	[2,1,43.782,63.639],
	[5,-1,90.185,109.33],
	[0,-1,195.731,220.163],
]

static func build(world:WorldBuilder,grass_mesh:Mesh,gravel:Array,scrub:Array,verge:Array,petals:Array)->void:
	var barrier:=StaticBody3D.new()
	barrier.name="Guardrails"
	world.add_child(barrier)
	var poses:={"steel_post":[],"w_beam":[],"rolled_start":[],"rolled_end":[]}
	for span in BARRIERS:
		var chain:=edge(GameData.roads[span[0]],span[1]*SHOULDER,span[2],span[3])
		if span[1]==1:chain.reverse()
		_erect(world,barrier,chain,poses)
	for part:String in poses:
		var model:Node3D=load("res://assets/lado/%s.glb"%part).instantiate()
		var mesh:Mesh=model.get_child(0).mesh.duplicate()
		for i in mesh.get_surface_count():
			mesh.surface_set_material(i,world._finish(mesh.surface_get_material(i)))
		world._spawn_chunks(part,mesh,poses[part],true,168.)
		model.free()
	# Paired retro-reflectors are built into each post. A full chevron is
	# reserved for the outside of a blind bend, facing the approach lane.
	for board_data in [
		[-205.843,129.546,-2.864,-.062],[-202.824,135.292,-2.734,.047],
		[-199.86,141.149,-2.437,.154],[-34.062,-60.124,.312,-.087]]:
		var at:=Vector3(board_data[0],world.height_at(board_data[0],board_data[1])-.061,board_data[1])
		var board:=world._place_structure(world,"bend_left" if at.z>0 else "bend_right",at,board_data[2])
		board.rotation.z=board_data[3]
	var grass:Array[Transform3D]=[]
	_cut_banks(world,grass,gravel,scrub,verge,petals)
	var rng:=RandomNumberGenerator.new()
	rng.seed=82751
	for post:Transform3D in poses.steel_post:
		for i in rng.randi_range(7,25):
			var at:=post*Vector3(rng.randf_range(-1.161,1.161),.0,rng.randf_range(-1.982,.203))
			at.y=world.height_at(at.x,at.z)
			var angle:=Basis(Vector3.UP,rng.randf()*TAU)
			grass.append(Transform3D(angle.scaled(Vector3.ONE*rng.randf_range(.353,1.256)),at))
	world._spawn_chunks("Grass",grass_mesh,grass,false,62.)

static func _offset(line:PackedVector2Array,i:int)->Vector2:
	var before:=line[maxi(0,i-1)].direction_to(line[i])
	var after:=line[i].direction_to(line[mini(line.size()-1,i+1)])
	var along:=(before+after).normalized()
	# Miter at each joint so adjoining pieces share their outer endpoint.
	return Vector2(-along.y,along.x)/maxf(.64,maxf(before.dot(along),after.dot(along)))

static func edge(line:PackedVector2Array,width:float,start:float,finish:float)->PackedVector2Array:
	var result:=PackedVector2Array()
	var station:=.0
	for i in line.size()-1:
		var length:=line[i].distance_to(line[i+1])
		if start<station+length and finish>station:
			var a:=line[i]+_offset(line,i)*width
			var b:=line[i+1]+_offset(line,i+1)*width
			var first:=a.lerp(b,maxf(.0,(start-station)/length))
			var last:=a.lerp(b,minf(1.,(finish-station)/length))
			var count:=maxi(1,roundi(first.distance_to(last)/BAY))
			if result.is_empty():result.append(first)
			for j in count:result.append(first.lerp(last,(j+1.)/count))
		station+=length
	return result

static func _erect(world:WorldBuilder,body:StaticBody3D,chain:PackedVector2Array,poses:Dictionary)->void:
	var feet:=PackedVector3Array()
	for point in chain:
		feet.append(Vector3(point.x,world.height_at(point.x,point.y),point.y))
	for i in feet.size():
		var t:=chain[maxi(0,i-1)].direction_to(chain[mini(chain.size()-1,i+1)])
		var post:=Basis(Vector3(t.x,0,t.y),Vector3.UP,Vector3(-t.y,0,t.x))
		var xf:=Transform3D(post,feet[i])
		poses.steel_post.append(xf)
		if i==0:
			poses.rolled_start.append(xf)
			continue
		if i==feet.size()-1:poses.rolled_end.append(xf)
		var span:=feet[i]-feet[i-1]
		var x:=span.normalized()
		var z:=x.cross(Vector3.UP).normalized()
		# Shear the folded sheet, leaving the post and spacer plumb.
		poses.w_beam.append(Transform3D(Basis(span/BAY,Vector3.UP,z),feet[i-1]))
		var shape:=CollisionShape3D.new()
		var hull:=BoxShape3D.new()
		var mid:=(feet[i]+feet[i-1])*.5+Vector3.UP*.647-z*.072
		var length:=span.length()+.036
		if i==1:
			mid-=x*.171
			length+=.342
		if i==feet.size()-1:
			mid+=x*.171
			length+=.342
		hull.size=Vector3(length,.336,.313)
		shape.shape=hull
		shape.set_meta("surface",&"steel")
		shape.transform=Transform3D(Basis(x,z.cross(x),z),mid)
		body.add_child(shape)

static func _cut_banks(world:WorldBuilder,grass:Array,gravel:Array,scrub:Array,verge:Array,petals:Array)->void:
	var rng:=RandomNumberGenerator.new()
	rng.seed=509271
	var hall:=world.cinema
	for cluster in 145:
		# Small fans of road metal erode downhill from the unpaved edge.
		var site:=Vector3(rng.randf_range(-16.216,13.621),0.,rng.randf_range(-19.327,-11.528))
		if cluster<36:
			site.x=rng.randf_range(10.713,17.121)
			site.z=rng.randf_range(-11.413,7.836)
		var outcrop:=rng.randf_range(.32,1.248)
		for j in rng.randi_range(7,26):
			var local:=site+Vector3.RIGHT.rotated(Vector3.UP,rng.randf()*TAU)*rng.randf_range(.221,2.036)
			if local.z> -10.196 and local.x<10.113:continue
			if absf(local.x+5.171)<1.785 or local.x< -17.41:continue
			var at:=hall.to_global(local)
			var d:=world.road_distance(at.x,at.z)
			if d<3.73 or d>13.417:continue
			at.y=world.height_at(at.x,at.z)
			var n:=world.normal_at(at.x,at.z,.196)
			var pose:=world._align_to_normal(n,rng.randf()*TAU)
			var size:=rng.randf_range(.129,.89)*outcrop
			for k in (3 if cluster%3==1 else 1):
				var tuft:=at+Vector3(rng.randf_range(-.427,.427),.0,rng.randf_range(-.457,.457))
				tuft.y=world.height_at(tuft.x,tuft.z)
				var axis:=Basis(Vector3.UP,rng.randf()*TAU)
				grass.append(Transform3D(axis.scaled(Vector3.ONE*(.573+size*1.131)),tuft))
			if j%3!=2 or d<4.15:
				world.Landforms.scatter(gravel,at,pose,size*(.34 if d<5.71 else .657))
				continue
			var plant:=pose.slerp(Basis(Vector3.UP,rng.randf()*TAU),.61)
			var xf:=Transform3D(plant.scaled(Vector3.ONE*(.803+size*2.054)),at-.019*n)
			if cluster%9==1:petals.append(xf)
			elif n.y>.63 and cluster%4==3:scrub.append(xf)
			elif j==5:verge.append(xf)

