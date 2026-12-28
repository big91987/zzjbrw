extends SceneTree

## Build the production geometry without loading a game, opening a viewport
## or starting input/AI. Detect an invisible floor below a decorative slope.
func _initialize()->void:
	check.call_deferred()

func check()->void:
	var world=load("res://scripts/world_builder.gd").new()
	world._build_terrain()
	world._build_distant_mountains()
	var land:Mesh=world.get_node("TerrainMesh").mesh
	var hills:Mesh=world.get_node("DistantMountains").mesh
	var ground:PackedVector3Array=land.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]
	var far_arrays:=hills.surface_get_arrays(0)
	var ridge:PackedVector3Array=far_arrays[Mesh.ARRAY_VERTEX]
	var normals:PackedVector3Array=far_arrays[Mesh.ARRAY_NORMAL]
	var ids:PackedInt32Array=far_arrays[Mesh.ARRAY_INDEX]
	var edge:={}
	var half:=ground[0].abs().x
	var below:=0
	var inverted:=0
	for p in ground:
		if maxf(absf(p.x),absf(p.z))>=half:edge[p]=true
	for i in ridge.size():
		var p:=ridge[i]
		edge.erase(p)
		if maxf(absf(p.x),absf(p.z))<half:below+=1
		if not p.is_finite() or not normals[i].is_normalized() or normals[i].y<=.0:
			inverted+=1
	# Testing triangles too catches a chord cutting across a corner even
	# when the individual vertices lie precisely on the perimeter.
	var folds:=0
	for i in range(0,ids.size(),3):
		var a:=ridge[ids[i]]
		var b:=ridge[ids[i+1]]
		var c:=ridge[ids[i+2]]
		if (b-a).cross(c-a).y>=0. or maxf(absf(a.x+b.x+c.x),absf(a.z+b.z+c.z))<3.*half:
			folds+=1
	print("BORDER edges=",4*world.GRID," gaps=",edge.size()," intrusions=",below,
		" invalid normals=",inverted," folds=",folds)
	var failures:=int(edge.size()+below+inverted+folds)
	failures+=ground_shadow_check(world.get_node("TerrainMesh"))
	# Geometry only. The separate live drive check also tests the body
	# against obstacles and follows the moving patrols.
	var steepest:=.0
	var spot:=Vector2.ZERO
	var samples:=0
	for line in root.get_node("GameData").roads:
		for i in range(1,line.size()):
			var a:Vector2=line[i-1]
			var b:Vector2=line[i]
			var count:=ceili(a.distance_to(b)*2.)
			for j in count+1:
				var p:=a.lerp(b,float(j)/count)
				var angle:=rad_to_deg(acos(clampf(world.normal_at(p.x,p.y).y,0.,1.)))
				if angle>steepest:
					steepest=angle
					spot=p
				samples+=1
	print("ROAD samples=",samples," steepest=",snappedf(steepest,.01)," deg at ",spot)
	if steepest>=18. or samples<2000:failures+=1
	var highway=load("res://scripts/highway.gd")
	var bays:=0
	var clearance:=INF
	var low:=INF
	var high:=-INF
	for span in highway.BARRIERS:
		var path:PackedVector2Array=root.get_node("GameData").roads[span[0]]
		var posts:PackedVector2Array=highway.edge(path,span[1]*highway.SHOULDER,span[2],span[3])
		if posts.size()<2:failures+=1
		for i in posts.size()-1:
			var a:=posts[i]
			var b:=posts[i+1]
			var y1:float=world.height_at(a.x,a.y)
			var y2:float=world.height_at(b.x,b.y)
			if a.distance_to(b)<1. or a.distance_to(b)>3.23:failures+=1
			for j in 11:
				var t:=j*.1
				var p:=a.lerp(b,t)
				var height:float=lerpf(y1,y2,t)+.649-world.height_at(p.x,p.y)
				clearance=minf(clearance,world.road_distance(p.x,p.y))
				low=minf(low,height)
				high=maxf(high,height)
			bays+=1
	print("GUARDRAILS bays=",bays," offset=",clearance," height=",low,"..",high)
	if clearance<3.94 or low<.37 or high>.96:failures+=1
	failures+=grass_check(world.grass_trail)
	failures+=water_check(world)
	world.free()
	print("TERRAIN failures=",failures)
	quit(1 if failures else 0)

# Reassemble all depth tiles. Check winding, normals, shared edges and
# the mine opening against the actual visible surface, not a second grid.
func ground_shadow_check(land:MeshInstance3D)->int:
	var source:=land.mesh.surface_get_arrays(0)
	var vertices:PackedVector3Array=source[Mesh.ARRAY_VERTEX]
	var normals:PackedVector3Array=source[Mesh.ARRAY_NORMAL]
	var faces:PackedInt32Array=source[Mesh.ARRAY_INDEX]
	var lookup:Dictionary[Vector3,int]={}
	for i in vertices.size():lookup[vertices[i]]=i
	var remaining:Dictionary[Vector3i,bool]={}
	for i in range(0,faces.size(),3):
		remaining[Vector3i(faces[i],faces[i+1],faces[i+2])]=true
	var triangles:=remaining.size()
	var patches:=0
	var errors:=int(triangles*3!=faces.size())+int(land.cast_shadow!=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF)
	for tile in land.get_children():
		if not tile is MeshInstance3D:continue
		patches+=1
		if tile.cast_shadow!=GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY or tile.layers!=land.layers or tile.transform!=Transform3D.IDENTITY:errors+=1
		var data:Array=tile.mesh.surface_get_arrays(0)
		var vertex_ids:=PackedInt32Array()
		for i in data[Mesh.ARRAY_VERTEX].size():
			var id:int=lookup.get(data[Mesh.ARRAY_VERTEX][i],-1)
			if id<0 or not normals[id].is_equal_approx(data[Mesh.ARRAY_NORMAL][i]):errors+=1
			vertex_ids.append(id)
		var ids:PackedInt32Array=data[Mesh.ARRAY_INDEX]
		for i in range(0,ids.size(),3):
			if not remaining.erase(Vector3i(vertex_ids[ids[i]],vertex_ids[ids[i+1]],vertex_ids[ids[i+2]])):errors+=1
	print("GROUND SHADOW patches=",patches," faces=",triangles," missing=",remaining.size()," errors=",errors)
	return errors+remaining.size()+int(patches<2)

func grass_check(trail)->int:
	var start:=Vector3(-128.3,4.,19.7)
	var stop:=start+Vector3.FORWARD
	for side in [-1.,1.]:
		var track:Vector3=Vector3.RIGHT*1.332*side
		trail.press(start+track,stop+track,.563,1.)
	var footprint:=Vector2(start.x,start.z-.5)
	var centre:=Vector2i((footprint/trail.CELL).floor())
	var failures:=0
	if trail.map.get_pixelv(centre-trail.corner).b!=.0:failures+=1
	for offset in [-7,7]:
		var band:Color=trail.map.get_pixelv(centre-trail.corner+Vector2i(offset,0))
		if band.b<.99 or band.g>-.92:failures+=1
	trail.advance(.331)
	# Move the backing image across a negative world coordinate. The same
	# patch has to stay under a boot even when it is no longer at the centre.
	trail.press(start+Vector3.RIGHT*10.,stop+Vector3.RIGHT*10.,.238,.628)
	var extent:Vector2=Vector2(trail.corner+Vector2i.ONE*(trail.SIZE>>1))*trail.CELL
	var shift:Vector2=(extent-trail.focus).abs()
	if maxf(shift.x,shift.y)>3.4:failures+=1
	var tyre:=centre+Vector2i(7,0)
	if trail.map.get_pixelv(tyre-trail.corner).b<.99:failures+=1
	trail.press(start+Vector3.RIGHT*1.332,stop+Vector3.RIGHT*1.332,.238,.628)
	if trail.map.get_pixelv(tyre-trail.corner).b<.99:failures+=1
	trail.advance(3.)
	trail.press(stop,start,.268,.89)
	var wheel:Color=trail.map.get_pixelv(centre-trail.corner)
	if wheel.g<.83 or absf(wheel.a/wheel.b-3.331)>.002:failures+=1
	trail.advance(20.01)
	if trail.map.get_pixelv(centre-trail.corner).b!=.0:failures+=1
	trail.press(start+Vector3.RIGHT*4.,stop+Vector3.RIGHT*4.,.238,.628)
	var old:Vector2i=centre+Vector2i(20,0)-trail.corner
	if trail.map.get_pixelv(old).b<.5:failures+=1
	trail.press(start+Vector3.RIGHT*219.,stop+Vector3.RIGHT*219.,.238,.628)
	if trail.map.get_pixelv(old).b!=.0:failures+=1
	print("GRASS failures=",failures," trail=",wheel)
	return failures

func water_check(world)->int:
	var water=load("res://scripts/water_surface.gd").new()
	var env:=Environment.new()
	water.setup(world.water_y,env,world.ground_vertices,world.GRID+1,world.terrain_mat)
	var samples:=0
	var empty:=0
	var largest:=.0
	var deviation:=.0
	for weather in root.get_node("GameData").WEATHERS:
		water.swell_time+=9.387
		water.set_weather(env,weather,.0)
		for sheet:MeshInstance3D in [water.coast,water.lake,water.get_node("FloodedStreet"),water.get_node("PitLake")]:
			# Read the actual triangle indices. Test against the barycentric
			# height of the three displaced vertices, independent of the solver.
			var surface:=sheet.mesh.surface_get_arrays(0)
			var vertices:PackedVector3Array=surface[Mesh.ARRAY_VERTEX]
			var indices:PackedInt32Array=surface[Mesh.ARRAY_INDEX]
			var coast:bool=sheet==water.coast
			for j in 64:
				var face:=((191*j+1373)%floori(indices.size()/3.))*3
				var point:=Vector3.ZERO
				for k in 3:
					var p:=sheet.transform*vertices[indices[face+k]]
					p.y=water._wave(Vector2(p.x,p.z),coast)
					point+=p*[.137,.336,.527][k]
				deviation=maxf(deviation,absf(point.y-water.surface_at(point)))
				var dir:=Vector3(.276*sin(j*.931),2.,.738*cos(j*1.42))
				var hit:Vector3=water.first_contact(point+dir,point-dir)
				if not hit.is_finite():empty+=1
				else:largest=maxf(largest,point.distance_to(hit))
				samples+=1
	var seams:=sea_seams(water)
	var limits:PackedVector4Array=world.terrain_mat.get_shader_parameter("shore_limits")
	var film:bool=limits.size()==4 and is_equal_approx(world.terrain_mat.get_shader_parameter("swell_strength"),water.wind)
	for i in limits.size():
		var box:AABB=water.bounds[i]
		film=film and limits[i].is_equal_approx(Vector4(box.position.x,box.position.z,box.end.x,box.end.z))
	var ferry:=ferry_check(water,env)
	water.free()
	print("WAVES ",samples," misses=",empty," height error=",deviation," hit error=",largest)
	return int(samples!=1280 or empty!=0 or deviation>=.001 or largest>=.001 or seams!=0 or ferry!=0 or not film)

# Run the real sea surface through the hull solver, without a player or
# physics input. Check both ends of the moving ramp, including the two
# outboard rollers where pitch displaces them in opposite directions.
func ferry_check(water,env:Environment)->int:
	var boat=load("res://scripts/ferry.gd").new()
	boat.sync_to_physics=false
	boat.water=water
	boat.gangway=AnimatableBody3D.new()
	boat.gangway.sync_to_physics=false
	boat.gangway.position=boat.PIN
	var data:=root.get_node("GameData")
	var city:Dictionary=data.POI.oldcity
	var portal:Vector3=load("res://scripts/old_city.gd").PORTAL
	var port:=Transform3D(Basis(Vector3.UP,PI*.5),Vector3(city.pos.x,city.height,city.pos.y)+portal)
	var high:=Vector3.ZERO
	var peak:=.0
	var rolling:=.0
	var samples:=0
	var wind_gain:={}
	for climate in data.WEATHERS:
		water.set_weather(env,climate,.0)
		boat.trim=Vector3.ZERO
		boat.rate=Vector3.ZERO
		var energy:=.0
		for i in 720:
			water.swell_time=i/30.
			boat.settle(1./30.,boat.displacement(port))
			energy+=boat.trim.length_squared()
			high=high.max(boat.trim.abs())
			peak=maxf(peak,absf(boat.gangway.rotation.x))
			for side in [-1.,1.]:
				var axle:Vector3=boat.gangway.transform*Vector3(side*.927,-.044,-2.532)
				var contact:Vector3=boat.transform.affine_inverse()*axle
				rolling=maxf(rolling,absf(contact.y-.033))
			samples+=1
		wind_gain[climate]=sqrt(energy/720.)
	var hinge_fixed:bool=boat.gangway.position.is_equal_approx(boat.PIN)
	boat.gangway.free()
	boat.free()
	print("FERRY samples=",samples," max heave/roll/pitch=",high," slope_deg=",rad_to_deg(peak)," roller_gap_m=",rolling," response=",wind_gain)
	return int(not hinge_fixed or rolling>.012 or peak>.112 or high.x<.007 or high.x>.132 or high.y<.001 or high.z<.0002 or wind_gain["薄雾"]>=wind_gain["阴雨"]*.53)

# A vertex without a neighbour on the other side of a seam will move
# independently as a wave crosses it. Test the delivered vertex arrays,
# including the north/south returns and the horizon, without a GPU.
func sea_seams(water)->int:
	var envelope:Rect2
	var panels:Array[MeshInstance3D]=[]
	for sheet:MeshInstance3D in water.sheets:
		if sheet.material_override.get_shader_parameter("ocean")<.5:continue
		var span:Vector2=sheet.mesh.size
		var section:=Rect2(Vector2(sheet.position.x,sheet.position.z)-span*.5,span)
		envelope=section if panels.is_empty() else envelope.merge(section)
		panels.append(sheet)
	var mates:={}
	for sheet in panels:
		var span:Vector2=sheet.mesh.size
		var vertices:PackedVector3Array=sheet.mesh.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]
		for v in vertices:
			if absf(v.x)<span.x*.5-.001 and absf(v.z)<span.y*.5-.001:continue
			var point:=Vector2(v.x+sheet.position.x,v.z+sheet.position.z)
			if not envelope.grow(-.001).has_point(point):continue
			var key:=Vector2i((point*100.).round())
			mates[key]=mates.get(key,0)+1
	var gaps:=mates.values().count(1)
	print("SEA seam vertices=",mates.size()," unmatched=",gaps)
	return gaps if mates.size()>0 else 1
