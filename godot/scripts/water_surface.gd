extends Node3D

## A single reflected view serves all water at the same elevation.
## Thin ground cover, the game HUD and the surface itself never enter this view.
const WATER_LAYER := 1 << 17
const PAD := 1.12
var height: float
var mirror: SubViewport
var reflected: Camera3D
var marsh:=ShaderMaterial.new()
var bank:ShaderMaterial
var mats: Array[ShaderMaterial] = []
var coast: MeshInstance3D
var lake: MeshInstance3D
var bounds: Array[AABB] = []
var sheets:Array[MeshInstance3D]=[]
var reaches:Array[Array]=[]
var enabled := true
var resolution:=.62
var contact_map:=Image.create(4096,4096,false,Image.FORMAT_R8)
var fade_out:=.0
var swell_time:=.0
var wind:=1.
var sea:=PackedVector4Array()
var reservoir:=PackedVector4Array()

func _spectrum(ocean:float)->PackedVector4Array:
	var waves:=PackedVector4Array([
		Vector4(.949,.316,13.6,.018+.104*ocean),
		Vector4(.87,-.493,7.1,.010+.059*ocean),
		Vector4(-.399,.917,4.54,.007+.026*ocean),
		Vector4(.147,.989,10.13,.047*ocean),
		Vector4(.645,.764,3.92,.023*ocean),
		Vector4(.992,-.128,2.31,.009*ocean),
		Vector4(.726,.688,1.64,.008*ocean),
		Vector4(.998,.063,5.57,.061*ocean)])
	for i in waves.size():
		var w:=waves[i]
		var k:=TAU/w.z
		waves[i]=Vector4(k*w.x,k*w.y,w.w,sqrt(9.81*k))
	return waves

func _wave(at:Vector2,ocean:bool)->float:
	var p:=at
	if ocean:
		p+=Vector2(1.15*sin(at.dot(Vector2(.156,-.081))+swell_time*.208),
			1.4*cos(at.dot(Vector2(.08,.165))-.19*swell_time))
	var waves:=sea if ocean else reservoir
	var offset:=.0
	for i in (8 if ocean else 3):
		var w:=waves[i]
		var amplitude:=w.z
		if i==7:amplitude*=smoothstep(-293.,-259.,at.x)
		offset+=amplitude*sin(p.x*w.x+p.y*w.y-swell_time*w.w)
	return height+offset*wind

func _on_triangle(at:Vector2,corner:Vector2,cell:Vector2,ocean:bool)->float:
	# Match the exact diagonal of PlaneMesh. A continuous sinusoid alone
	# would place foam, bullets and the swimmer above a short rendered crest.
	var grid:=(at-corner)/cell
	var fraction:=grid-grid.floor()
	var low:=corner+grid.floor()*cell
	if fraction.x+fraction.y>1.:
		low+=cell
		cell=-cell
		fraction=Vector2.ONE-fraction
	return (_wave(low,ocean)*(1.-fraction.x-fraction.y)
		+_wave(low+Vector2(cell.x,0.),ocean)*fraction.x
		+_wave(low+Vector2(0.,cell.y),ocean)*fraction.y)

func surface_at(pos:Vector3)->float:
	var at:=Vector2(pos.x,pos.z)
	for i in bounds.size():
		if not bounds[i].has_point(Vector3(pos.x,height,pos.z)):continue
		var sheet:=sheets[i]
		var mesh:=sheet.mesh as PlaneMesh
		var corner:=Vector2(sheet.position.x,sheet.position.z)-mesh.size*.5
		var cell:=mesh.size/Vector2(mesh.subdivide_width+1,mesh.subdivide_depth+1)
		return _on_triangle(at,corner,cell,sheet==coast)
	return height

func first_contact(a:Vector3,b:Vector3)->Vector3:
	# Clip against the vertical wave envelope first. The common cases of
	# rounds above the lake and land hits need no wave evaluations at all.
	var pad:=.373*wind
	if minf(a.y,b.y)>height+pad or maxf(a.y,b.y)<height-pad:return Vector3.INF
	var nearest:=Vector3.INF
	for sheet in sheets:
		var mesh:=sheet.mesh as PlaneMesh
		var sea_sheet:bool=sheet.material_override.get_shader_parameter("ocean")>.5
		var amplitude:=pad if sea_sheet else .036*wind
		var half:=Vector3(mesh.size.x*.5,amplitude,mesh.size.y*.5)
		var box:=AABB(sheet.position-half,half*2.)
		var enter=box.intersects_segment(a,b)
		if enter==null:continue
		var leave=box.intersects_segment(b,a)
		if leave==null:continue
		var cell:=mesh.size/Vector2(mesh.subdivide_width+1,mesh.subdivide_depth+1)
		var hit:=_crossing(enter,leave,Vector2(box.position.x,box.position.z),cell,sea_sheet)
		if a.distance_squared_to(hit)<a.distance_squared_to(nearest):nearest=hit
	return nearest

func _crossing(a:Vector3,b:Vector3,corner:Vector2,cell:Vector2,ocean:bool)->Vector3:
	# Each grid edge or diagonal marks a change of slope. Between two
	# crossings the height difference is linear, even for a grazing ray.
	var start:=(Vector2(a.x,a.z)-corner)/cell
	var path:=Vector2(b.x-a.x,b.z-a.z)/cell
	var axes:=Vector3(start.x,start.y,start.x+start.y)
	var step:=Vector3(path.x,path.y,path.x+path.y)
	var next:=Vector3.INF
	var stride:=Vector3.INF
	for i in 3:
		if absf(step[i])<1.e-7:continue
		var edge:=floorf(axes[i])+1. if step[i]>.0 else ceilf(axes[i])-1.
		next[i]=(edge-axes[i])/step[i]
		stride[i]=absf(1./step[i])
	var last:=a
	var previous:=a.y-_on_triangle(Vector2(a.x,a.z),corner,cell,ocean)
	var t:=.0
	while t<1.:
		var i:=next.min_axis_index()
		t=minf(1.,next[i])
		next[i]+=stride[i]
		var p:=a.lerp(b,t)
		var gap:=p.y-_on_triangle(Vector2(p.x,p.z),corner,cell,ocean)
		if gap<=.0 and previous>.0:
			return last.lerp(p,previous/(previous-gap))
		previous=gap
		last=p
	return Vector3.INF

func setup(level: float, environment: Environment, ground:PackedVector3Array, stride:int, terrain:ShaderMaterial) -> void:
	bank=terrain
	sea=_spectrum(1.)
	reservoir=_spectrum(.0)
	marsh.shader=preload("res://shaders/marsh.gdshader")
	marsh.set_shader_parameter("spectrum",reservoir)
	height = level
	mirror = SubViewport.new()
	mirror.name = "ShoreReflection"
	mirror.disable_3d = false
	mirror.gui_disable_input = true
	mirror.use_hdr_2d = true
	# Its virtual lens often lies below the ground behind the shore.
	mirror.use_occlusion_culling=false
	mirror.mesh_lod_threshold = 3.2
	mirror.positional_shadow_atlas_size = 0
	mirror.render_target_update_mode = SubViewport.UPDATE_DISABLED
	add_child(mirror)
	reflected = Camera3D.new()
	reflected.cull_mask = 0xfffff ^ WATER_LAYER
	reflected.environment = environment.duplicate()
	var env := reflected.environment
	env.tonemap_mode = Environment.TONE_MAPPER_LINEAR
	env.tonemap_exposure = 1
	env.adjustment_enabled = false
	env.glow_enabled = false
	env.ssil_enabled = false
	env.ssao_enabled = false
	env.ssr_enabled = false
	env.volumetric_fog_enabled = false
	env.fog_enabled = true
	mirror.add_child(reflected)
	var noise := FastNoiseLite.new()
	noise.seed = 9724
	noise.noise_type = FastNoiseLite.TYPE_SIMPLEX_SMOOTH
	noise.frequency = 0.087
	noise.fractal_octaves = 3
	var image := noise.get_seamless_image(256,256)
	image.generate_mipmaps()
	var ripples := ImageTexture.create_from_image(image)
	lake = _sheet("Reservoir",GameData.WATER_CENTER,GameData.WATER_RADIUS*2.96,Vector2i(191,141),0.0,ripples)
	var coast_grid:=Vector2i(183,449)
	coast = _sheet("WestSea",Vector2(-327,0),Vector2(221,712),coast_grid,1.0,ripples)
	_sheet("PitLake",GameData.QUARRY,Vector2(101,142),Vector2i(111,154),.0,ripples)
	_sheet("FloodedStreet",GameData.COLLAPSE,Vector2(36,26),Vector2i(68,49),.0,ripples)
	# Supply the same extents, amplitudes and clock to the receding film.
	var limits:=PackedVector4Array()
	for box in bounds:
		limits.append(Vector4(box.position.x,box.position.z,box.end.x,box.end.z))
	bank.set_shader_parameter("shore_limits",limits)
	bank.set_shader_parameter("spectrum",sea)
	bank.set_shader_parameter("pond_modes",reservoir.slice(0,3))
	# Keep identical vertices on both sides of every moving edge. Only
	# reduce resolution perpendicular to the joins with the near sea.
	var far_grid:=Vector2i(94,77)
	_sheet("OuterSea",Vector2(-1197.5,0),Vector2(1520,712),Vector2i(far_grid.x,coast_grid.y),1.,ripples)
	for side in [-1,1]:
		_sheet("OuterBay",Vector2(-327,side*978),Vector2(221,1244),Vector2i(coast_grid.x,far_grid.y),1.,ripples)
		_sheet("Horizon",Vector2(-1197.5,side*978),Vector2(1520,1244),far_grid,1.,ripples)

	# The same grid supplies collision, mesh vertices and the submerged bed.
	var elevations:=PackedFloat32Array()
	elevations.resize(ground.size())
	for i in ground.size():
		elevations[i]=ground[i].y
	var bed:=Image.create_from_data(stride,stride,false,Image.FORMAT_RF,elevations.to_byte_array())
	var bathymetry:=ImageTexture.create_from_image(bed)
	_mark_reaches(ground,stride)
	for mat in mats:
		mat.set_shader_parameter("bed_height",bathymetry)
		mat.set_shader_parameter("terrain_size",GameData.WORLD_SIZE)

# Test the wet parts of the bed against the main camera's occlusion buffer.
# The large rectangular planes extend well under the hills. A single AABB
# around each plane keeps the reflection pass running inside the towns.
func _mark_reaches(ground:PackedVector3Array,stride:int)->void:
	var groups:={}
	for region in bounds:
		reaches.append([])
	var spacing:=GameData.WORLD_SIZE/float(stride-1)
	for p in ground:
		if p.y>height+.23:continue
		var at:=Vector3(p.x,height,p.z)
		for i in bounds.size():
			if not bounds[i].has_point(at):continue
			var key:=Vector3i(floori(p.x/17.5),i,floori(p.z/17.5))
			if groups.has(key):groups[key]=groups[key].expand(at)
			else:groups[key]=AABB(at,Vector3.ZERO)
	for key in groups:
		var section:=VisibleOnScreenNotifier3D.new()
		section.layers=WATER_LAYER
		var box:AABB=groups[key]
		var pad:=Vector3(spacing,.77,spacing)
		section.aabb=AABB(box.position-pad,box.size+2.*pad)
		add_child(section)
		reaches[key.y].append(section)

func _sheet(label: String, center: Vector2, size: Vector2, divs: Vector2i, swell: float, noise: Texture2D) -> MeshInstance3D:
	var mat := ShaderMaterial.new()
	mat.shader = preload("res://shaders/water.gdshader")
	mat.set_shader_parameter("reflection_tex",mirror.get_texture())
	mat.set_shader_parameter("water_noise",noise)
	mat.set_shader_parameter("ocean",swell)
	mat.set_shader_parameter("spectrum",sea if swell>.5 else reservoir)
	mat.set_shader_parameter("overscan",PAD)
	mats.append(mat)
	var plane := PlaneMesh.new()
	plane.size = size
	plane.subdivide_width = divs.x
	plane.subdivide_depth = divs.y
	var mesh := MeshInstance3D.new()
	mesh.name = label
	mesh.layers = WATER_LAYER
	mesh.mesh = plane
	mesh.material_override = mat
	mesh.position = Vector3(center.x,height,center.y)
	mesh.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mesh.extra_cull_margin = 0.8
	add_child(mesh)
	sheets.append(mesh)
	if label in ["Reservoir","WestSea","PitLake","FloodedStreet"]:
		bounds.append((mesh.transform*mesh.get_aabb()).grow(1.2))
	return mesh

# Slice the load-bearing meshes once at mean water level. The bathymetry
# alone misses hollow hulls, the upper part of a bridge pier and side piles.
func trace_waterline(shell:MeshInstance3D,body:StaticBody3D)->void:
	if not contact_map:return
	var bounds_3d:=shell.global_transform*shell.get_aabb()
	if bounds_3d.position.y>height or bounds_3d.end.y<height:return
	preload("res://scripts/horizontal_slice.gd").draw(contact_map,body,height)

func finish_waterline()->void:
	contact_map.generate_mipmaps()
	var foam:=ImageTexture.create_from_image(contact_map)
	for mat in mats:mat.set_shader_parameter("waterline",foam)
	contact_map=null

func set_weather(environment: Environment, weather: String,night:float) -> void:
	var env := reflected.environment
	env.fog_density = environment.fog_density*1.4
	env.fog_light_color = environment.fog_light_color
	env.ambient_light_energy = environment.ambient_light_energy
	env.ambient_light_color = environment.ambient_light_color
	wind = {"阴雨":1.36,"沙暴":1.82,"薄雾":0.56,"金色落霞":0.76}.get(weather,1.0)
	marsh.set_shader_parameter("wind",wind)
	bank.set_shader_parameter("swell_strength",wind)
	for mat in mats:
		mat.set_shader_parameter("wind",wind)
		mat.set_shader_parameter("night",night)
		mat.set_shader_parameter("rain",1.0 if weather=="阴雨" else 0.0)
		mat.set_shader_parameter("haze_tint",environment.fog_light_color)

func _intersects(planes: Array[Plane], box: AABB) -> bool:
	for plane in planes:
		if plane.distance_to(box.get_center()) > plane.normal.abs().dot(box.size)*0.5:
			return false
	return true

# A glass pane stops the player but not a sightline. The importer already
# excludes panes from the opaque triangles used for occlusion. Reuse those
# triangles in local space, including on the rotating ferry.
func _clear_path(space:PhysicsDirectSpaceState3D,eye:Vector3,point:Vector3)->bool:
	var ray:=PhysicsRayQueryParameters3D.create(eye,point,1)
	var passed:Array[RID]=[]
	while true:
		var hit:=space.intersect_ray(ray)
		if not hit:return true
		var structure:=hit.collider.get_parent() as Node3D
		if not structure or not structure.has_meta("walls"):return false
		if not structure.has_meta("opaque"):
			var triangles:=TriangleMesh.new()
			var geometry:Array=structure.get_meta("walls")
			# The importer emits triangle soup with sequential indices.
			triangles.create_from_faces(geometry[0])
			structure.set_meta("opaque",triangles)
		var walls:TriangleMesh=structure.get_meta("opaque")
		if walls.intersect_segment(structure.to_local(eye),structure.to_local(point)):return false
		# Continue past a pane. A hill can still screen the sea behind it.
		passed.append(hit.rid)
		ray.exclude=passed
	return false

func _seen(index:int,planes:Array[Plane],eye:Vector3)->bool:
	if not _intersects(planes,bounds[index]):return false
	var space:=get_world_3d().direct_space_state
	for area:VisibleOnScreenNotifier3D in reaches[index]:
		if not area.is_on_screen():continue
		var tile:=area.aabb
		if not _intersects(planes,tile):continue
		if tile.get_center().distance_squared_to(eye)<23.*23.:return true
		# At shallow angles an entire tile can fit into one row of the
		# occlusion buffer. Also test the crest sightlines over the banks.
		var top:=tile.get_center()
		top.y=tile.end.y
		for point:Vector3 in [top,tile.get_endpoint(2),tile.get_endpoint(3),tile.get_endpoint(6),tile.end]:
			if _clear_path(space,eye,point):return true
	return false

func _process(dt: float) -> void:
	swell_time+=dt*(.83+.17*wind)
	for mat in mats:mat.set_shader_parameter("swell_time",swell_time)
	marsh.set_shader_parameter("swell_time",swell_time)
	bank.set_shader_parameter("swell_time",swell_time)
	_advance_impacts(dt)
	var cam := get_viewport().get_camera_3d()
	if not cam or not enabled or DisplayServer.get_name()=="headless":
		mirror.render_target_update_mode = SubViewport.UPDATE_DISABLED
		return
	var pos := cam.global_position
	var planes := cam.get_frustum()
	var visible_lake := bounds[0].get_center().distance_to(pos)<199 and _seen(0,planes,pos)
	var visible_sea := pos.x < -173 and _seen(1,planes,pos)
	var pit_visible:=pos.x>134. and pos.z<69. and _seen(2,planes,pos)
	var flooded:=pos.distance_squared_to(bounds[3].get_center())<51.*51. and _seen(3,planes,pos)
	var active := (visible_lake or visible_sea or pit_visible or flooded) and pos.y>.74
	# A culled tile can lag a fast turn by one frame. Keep the previous
	# reflection alive briefly so adjacent tiles hand off without a flash.
	fade_out=.133 if active else maxf(.0,fade_out-dt)
	active=fade_out>.0 and pos.y>.74
	var mode := SubViewport.UPDATE_ALWAYS if active else SubViewport.UPDATE_DISABLED
	if mirror.render_target_update_mode != mode:
		mirror.render_target_update_mode = mode
		for mat in mats:
			mat.set_shader_parameter("reflect_scene",active)
	if not active:
		return
	var size := get_viewport().get_visible_rect().size
	var dims := Vector2i((size*minf(resolution,(1920. if resolution>.7 else 1260.)/size.x)).round())
	if mirror.size!=dims:
		mirror.size = dims
	# Match the active lens, including zoom. A proper rotation requires flipping
	# one screen axis as well as reflecting the camera across the water.
	var xf := cam.get_camera_transform()
	var flipped := Basis(xf.basis.x.bounce(Vector3.UP),-xf.basis.y.bounce(Vector3.UP),xf.basis.z.bounce(Vector3.UP))
	reflected.global_transform = Transform3D(flipped,Vector3(xf.origin.x,2.0*height-xf.origin.y,xf.origin.z))
	reflected.fov = rad_to_deg(2.0*atan(tan(deg_to_rad(cam.fov)*0.5)*PAD))
	reflected.near = cam.near
	reflected.far = cam.far

# x, z, seconds since contact, intensity. Keep the newest eight wave trains.
var impacts := PackedVector4Array()

func wake(at:Vector3,motion:Vector3)->void:
	var track:=Vector4(at.x,at.z,motion.x,motion.z)
	for mat in mats:mat.set_shader_parameter("swimmer",track)

static func attach_drops(emitter:GPUParticles3D,size:Vector2)->void:
	var card:=QuadMesh.new()
	card.size=size
	card.material=preload("res://shaders/droplet.tres")
	emitter.draw_pass_1=card
	emitter.transform_align=GPUParticles3D.TRANSFORM_ALIGN_Y_TO_VELOCITY
	emitter.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	emitter.layers=WATER_LAYER
	emitter.fixed_fps=60

# The plume starts at the same impact as the ballistic drops, but hangs
# in the air instead of following them back under the surface.
func spray_mist(impact:GPUParticles3D,width:float)->void:
	var veil:=GPUParticles3D.new()
	veil.position.y=.118
	veil.amount=roundi(42.+width*29.)
	veil.lifetime=1.246
	veil.preprocess=.957
	veil.layers=WATER_LAYER
	veil.visibility_range_end=54.
	veil.visibility_range_end_margin=5.
	veil.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	veil.visibility_aabb=AABB(Vector3(-width-2.,-1.,-2.),Vector3(2.*width+4.,4.,5.))
	var pm:=ParticleProcessMaterial.new()
	pm.emission_shape=ParticleProcessMaterial.EMISSION_SHAPE_BOX
	pm.emission_box_extents=Vector3(width,.138,.291)
	pm.gravity=Vector3(.392,-.41,.087)
	pm.direction=Vector3(.081,1.,.591)
	pm.initial_velocity_min=.458
	pm.initial_velocity_max=1.196
	pm.spread=57.
	pm.scale_min=.615
	pm.scale_max=1.249
	veil.process_material=pm
	var card:=QuadMesh.new()
	card.size=Vector2(1.135,.879)
	var vapor:=ShaderMaterial.new()
	vapor.shader=preload("res://shaders/ground_spray.gdshader")
	vapor.set_shader_parameter("noise_tex",mats[0].get_shader_parameter("water_noise"))
	vapor.set_shader_parameter("density",.087)
	vapor.set_shader_parameter("pigment",Color("#e6eff3"))
	vapor.render_priority=5
	card.material=vapor
	veil.draw_pass_1=card
	impact.add_child(veil)

func splash(at: Vector3, strength: float) -> void:
	if impacts.size()>=8:
		impacts.remove_at(0)
	impacts.append(Vector4(at.x,at.z,0.,strength))
	if strength<.32 or DisplayServer.get_name()=="headless":
		return
	if strength>.71:
		var column:=MeshInstance3D.new()
		var ring:=CylinderMesh.new()
		ring.cap_top=false
		ring.cap_bottom=false
		ring.height=1.
		ring.top_radius=1.
		ring.bottom_radius=1.
		ring.radial_segments=79
		ring.rings=14
		var column_mat:=ShaderMaterial.new()
		column_mat.shader=preload("res://shaders/water_column.gdshader")
		column_mat.set_shader_parameter("size",strength)
		column_mat.set_shader_parameter("foam",mats[0].get_shader_parameter("water_noise"))
		ring.material=column_mat
		column.position=Vector3(at.x,surface_at(at),at.z)
		column.mesh=ring
		column.extra_cull_margin=4.
		column.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(column)
		var timer:=column.create_tween()
		timer.tween_method(func(t:float):
			column.position.y=surface_at(column.position)
			column_mat.set_shader_parameter("age",t),.0,1.,.791)
		timer.tween_callback(column.queue_free)
	var beads:=GPUParticles3D.new()
	beads.position=Vector3(at.x,surface_at(at)+.021,at.z)
	beads.one_shot=true
	beads.emitting=false
	beads.explosiveness=.936
	beads.amount=int(61+strength*141)
	beads.lifetime=.67+strength*.39
	beads.visibility_aabb=AABB(Vector3(-9,-5,-9),Vector3(18,19,18))
	var process:=ParticleProcessMaterial.new()
	process.direction=Vector3.UP
	process.gravity=Vector3.DOWN*12.
	process.initial_velocity_min=1.96*strength
	process.initial_velocity_max=3.02+3.71*strength
	process.spread=25.
	process.scale_min=.37
	process.scale_max=1.5
	beads.process_material=process
	attach_drops(beads,Vector2(.016,.048)*strength)
	add_child(beads)
	beads.finished.connect(beads.queue_free)
	beads.emitting=true

func _advance_impacts(dt: float) -> void:
	if impacts.is_empty(): return
	for i in range(impacts.size()-1,-1,-1):
		impacts[i].z+=dt
		if impacts[i].z>2.25: impacts.remove_at(i)
	var slots:=impacts.duplicate()
	slots.resize(8)
	for mat in mats:
		mat.set_shader_parameter("impact_count",impacts.size())
		mat.set_shader_parameter("impacts",slots)
