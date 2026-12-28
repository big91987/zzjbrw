extends Node3D

## The western service lane leads from the salt pan to the roller door.
## The eastern row stands on the dune, beyond the control room windows.
const MirrorView:=preload("res://scripts/mirror_view.gd")
const YAW:=-1.811
const CONTROL:=4.326
const SWITCH:=Vector3(-.222,CONTROL+1.263,4.07)
const CROWN:=Vector3(0.,39.671,-1.137)
const VENT:=Vector3(1.614,45.971,-1.137)
const FRAME:=Vector2(5.372,3.228)
const FACE:=Vector3(0,0,.352)
const WORKING:=[
	Vector2(202.31,225.64),Vector2(211.36,220.51),Vector2(221.81,219.9),Vector2(232.61,224.83),
	Vector2(238.46,235.48),Vector2(237.39,246.92),Vector2(229.54,257.72),Vector2(218.32,260.67),
	Vector2(197.91,244.37),Vector2(190.76,215.46),Vector2(201.82,207.62),Vector2(215.55,204.11),
	Vector2(240.37,210.16),Vector2(251.63,223.21),Vector2(254.74,238.63),Vector2(250.92,254.43),
	Vector2(241.64,268.31),Vector2(227.79,276.76),Vector2(192.69,265.21),Vector2(183.37,240.94),
	Vector2(191.71,194.84),Vector2(207.68,188.96),Vector2(253.82,198.65),Vector2(268.78,216.24),
	Vector2(272.64,232.6),Vector2(264.37,267.65),Vector2(248.24,283.45),Vector2(180.37,279.61)]
# Position in the field, height of the hub, swivel, tilt, rolled foundation, surviving glass.
const BROKEN:=[
	[Vector2(187.67,230.19),1.576,-1.651,.219,.571,"spalled"],
	[Vector2(209.12,256.13),.964,-.357,-.543,-1.083,"scorched"],
	[Vector2(226.62,203.262),3.181,-.422,-.614,-.271,"spalled"],
	[Vector2(211.86,276.393),1.178,-1.038,-.636,-1.154,"scorched"],
	[Vector2(185.76,254.718),2.941,-.943,-.743,.316,"spalled"],
	[Vector2(175.68,205.14),1.712,1.423,-1.151,-.541,"scorched"],
	[Vector2(273.37,251.61),.698,-1.491,.168,.683,"spalled"],
	[Vector2(229.192,291.78),2.33,2.315,-.75,.782,"spalled"]]

var world:WorldBuilder
var drives:Array[AnimatableBody3D]=[]
var panes:Array[Node3D]=[]
var control:Node3D
var lever:Node3D
var needle:Node3D
var pilots:=StandardMaterial3D.new()
var absorber:=ShaderMaterial.new()
var flux:=PackedFloat32Array()
var lenses:=StandardMaterial3D.new()
var hoods:Array[SpotLight3D]=[]
var dusk_light:=.0
var last_level:=-1.
var view:=MirrorView.new()
var glass:=ShaderMaterial.new()
var live:ShaderMaterial
var selected:Node3D
var vent:GPUParticles3D
var sunlight:=Vector3.UP
var irradiance:=.0
var aligned:=0
var power:=.0
var slewing:=false
var recheck:=.0
var previous:=Vector3.ZERO

static func trail(point:Vector2)->Vector2:
	var sample:=Vector2(INF,.0)
	for i in range(1,GameData.salt_track.size()):
		var start:=GameData.salt_track[i-1]
		var run:=GameData.salt_track[i]-start
		var t:=clampf((point-start).dot(run)/run.length_squared(),.0,1.)
		var d:=point.distance_squared_to(start+t*run)
		if d<sample.x:
			sample=Vector2(d,lerpf(GameData.SALT_TRAIL[i-1].y,GameData.SALT_TRAIL[i].y,t))
	sample.x=sqrt(sample.x)
	return sample

static func grade(x:float,z:float,h:float)->float:
	var point:=Vector2(x,z)
	# A ragged ridge of trapped sand trails each collapsed rack.
	for wreck in BROKEN:
		var d:Vector2=point-wreck[0]
		if d.length_squared()>128.:continue
		d=d.rotated(.494)
		h+=1.506*exp(-pow((d.x-2.651)/4.181,2.)-pow(d.y/2.951,2.))
	if x<225. and z<251.:
		var track:=trail(point)
		var cut:=smoothstep(124.,141.,x)*(1.-smoothstep(2.946,8.631,track.x))
		h=lerpf(h,track.y-.039*track.x,cut)
	var lot:Vector2=(point-GameData.POI.solar.pos).rotated(YAW)
	var apron:=maxf(absf(lot.x)-8.87,absf(lot.y-1.81)-10.35)
	if apron<8.1:h=lerpf(GameData.POI.solar.height,h,smoothstep(.0,8.1,apron))
	return h

func build(land:WorldBuilder)->void:
	name="Sunworks"
	world=land
	var at:Vector2=GameData.POI.solar.pos
	position=Vector3(at.x,GameData.POI.solar.height,at.y)
	rotation.y=YAW
	control=world._place_structure(self,"salt_house",Vector3.ZERO,.0)
	var tower:=world._place_structure(self,"collector",Vector3.ZERO,.0)
	lever=world._place_structure(self,"isolator",SWITCH,PI,false)
	needle=world._place_structure(self,"power_needle",Vector3(.724,CONTROL+1.34,4.075),PI,false)
	pilots.albedo_color=Color("#395653")
	pilots.emission_enabled=true
	pilots.emission=Color("#6bffaa")
	world.assign_finish(control,"pilot",pilots)
	absorber.shader=preload("res://shaders/heat_tubes.gdshader")
	absorber.set_shader_parameter("scale",world._find_tex("rust_coarse_01","roughness"))
	flux.resize(12)
	absorber.set_shader_parameter("flux",flux)
	world.assign_finish(tower,"receiver_tube",absorber)
	world._room_lamps(control,[Vector3(-.792,3.641,2.136),Vector3(-.792,3.641,-.811),
		Vector3(-.792,3.641,-4.45),Vector3(-.568,7.789,3.02),Vector3(3.481,7.789,3.02)],Color("#f6e7c4"))
	world.interactables.append({"action":"solar","on_foot":true,"pos":to_global(Vector3(-.222,CONTROL+.035,3.599)),
		"radius":1.92,"label":"合上定日镜总闸"})
	view.name="MirrorField"
	add_child(view)
	view.install(world)
	glass.shader=preload("res://shaders/heliostat.gdshader")
	glass.set_shader_parameter("grime",world._find_tex("rust_coarse_01","roughness"))
	glass.set_shader_parameter("panorama",world._hdri_day)
	glass.set_shader_parameter("sunset",world._hdri_sunset)
	glass.set_shader_parameter("bed_height",world.water.mats[0].get_shader_parameter("bed_height"))
	glass.set_shader_parameter("terrain_size",GameData.WORLD_SIZE)
	glass.set_shader_parameter("sand",world._find_tex("red_sand","albedo"))
	live=glass.duplicate()
	live.set_shader_parameter("mirror",view.get_texture())
	for p:Vector2 in WORKING:
		# Keep the moving lower edge clear over the steep sides of the dunes.
		var height:=world.height_at(p.x,p.y)+4.983
		for j in 14:
			var q:=p+Vector2.from_angle(j*TAU/14.)*3.24
			height=maxf(height,world.height_at(q.x,q.y)+4.824)
		var base:=_base(p,height,-1.347+.137*sin(p.y),.0)
		var drive:=world.moving_structure(base,"heliostat",Vector3.ZERO)
		drive.rotation.x=.224
		drives.append(drive)
		panes.append(drive.get_child(0))
	for rack in BROKEN:
		var p:Vector2=rack[0]
		var base:=_base(p,world.height_at(p.x,p.y)+rack[1],rack[2],rack[4])
		var hinge:=Node3D.new()
		base.add_child(hinge)
		hinge.rotation.x=rack[3]
		panes.append(world._place_structure(hinge,rack[5],Vector3.ZERO,.0))
	for part in panes:
		world.assign_finish(part,"silverplate",glass)
	_lane()
	_indicate(1.)
	set_process(DisplayServer.get_name()!="headless")

func _base(p:Vector2,height:float,yaw:float,roll:float)->Node3D:
	var pile:=Node3D.new()
	add_child(pile)
	pile.global_transform=Transform3D(Basis.from_euler(Vector3(0,yaw,roll)),Vector3(p.x,height,p.y))
	world._place_structure(pile,"solar_pile",Vector3.ZERO,.0)
	var ring:=world._place_structure(pile,"slew_ring",Vector3.ZERO,.0,false)
	return ring

func _lane()->void:
	# Chainage along the same curve that grades the maintenance track.
	var stations:=[-33.,46.,61.,-78.,-91.,100.,-108.,116.,-122.]
	lenses.albedo_color=Color("#b77931")
	lenses.emission_enabled=true
	lenses.emission=Color("#ffad42")
	var progress:=.0
	for i in range(1,GameData.salt_track.size()):
		var start:=GameData.salt_track[i-1]
		var end:=GameData.salt_track[i]
		var direction:=start.direction_to(end)
		var span:=start.distance_to(end)
		for station:float in stations:
			var along:=absf(station)-progress
			if along<.0 or along>=span:continue
			var accent:=direction.orthogonal()*signf(station)
			var shoulder:=start+along*direction+accent*4.216
			var at:=Vector3(shoulder.x,world.height_at(shoulder.x,shoulder.y)-.063,shoulder.y)
			var post:=world._place_structure(self,"way_light",to_local(at),atan2(-accent.x,-accent.y)-YAW)
			world.assign_finish(post,"signal_lens",lenses)
			var beam:=world._downlight(post,Vector3(.0,1.892,.597),Color("#ffbc71"),.0,Vector3(.0,-.51,1.))
			beam.spot_angle=55.
			beam.spot_angle_attenuation=1.425
			beam.spot_range=8.41
			beam.distance_fade_shadow=21.
			beam.distance_fade_begin=54.
			beam.distance_fade_length=14.
			hoods.append(beam)
		progress+=span
	for spare in [["windbreak",158.573,210.479,-2.168],["windbreak",204.183,232.343,1.217],
			["cable_drum",165.693,203.793,1.143],["cable_drum",209.125,244.713,2.17]]:
		var at:=Vector3(spare[1],world.height_at(spare[1],spare[2])-.062,spare[2])
		world._place_structure(self,spare[0],to_local(at),spare[3]-YAW)

func light_field(sun:Vector3,clouds:float,dusk:float)->void:
	dusk_light=maxf(smoothstep(.78,1.,dusk),smoothstep(.684,.941,clouds)*.911)
	sunlight=sun
	irradiance=(1.-smoothstep(.051,.45,world.night))*(1.-smoothstep(.72,.934,clouds))
	for mat:ShaderMaterial in [glass,live]:
		mat.set_shader_parameter("to_sun",sun)
		mat.set_shader_parameter("night",world.night)
		mat.set_shader_parameter("cloud",clouds)
		mat.set_shader_parameter("dusk",dusk)

func switch(hud:HudController)->void:
	SoundEngine.play_sfx("click",-4.)
	if GameData.flags.has("solar"):
		GameData.flags.erase("solar")
		hud.show_toast("镜场已断电，镜架正在归位。")
	else:
		GameData.flags.solar=true
		var note:="西窗外的镜子动了。表针指着照到塔顶的镜面比例。天黑后，沿黄灯走能回盐滩。"
		if irradiance<=.01:note="检修道上的黄灯亮了。等天晴，镜架会自己转起来。"
		hud.show_banner("赤沙镜场",note,Color("#edbc6e"))
	recheck=.0

func _indicate(dt:float)->void:
	var on:=GameData.flags.has("solar")
	var output:=float(aligned)/float(drives.size())*irradiance if on else .0
	power=move_toward(power,output,dt*.731)
	lever.rotation.x=move_toward(lever.rotation.x,-.701 if on else .732,dt*6.29)
	needle.rotation.z=lerpf(2.143,-2.143,power)
	pilots.emission_energy_multiplier=.41+power*3.46 if on else .0
	if vent:vent.emitting=power>.317
	# The stored-energy line keeps the way lamps on when the heliostats
	# are stowed in a dust storm or after dark.
	var level:=dusk_light if on else .0
	if last_level!=level:
		last_level=level
		lenses.emission_energy_multiplier=level*5.733
		for beam in hoods:
			beam.visible=level>.01
			beam.light_energy=level*23.62

# The normal bisects the directions to the sun and to the absorber.
# A seized or shadowed mirror contributes no heat. Stop the second ray
# at the outer radius of the tube bank before it enters the receiver.
func align(dt:float)->void:
	var track:=GameData.flags.has("solar") and irradiance>.01
	var target:=to_global(CROWN)
	var space:=world.get_world_3d().direct_space_state
	slewing=false
	aligned=0
	flux.fill(.0)
	for drive in drives:
		var ring:=drive.get_parent_node_3d()
		var to_bank:=drive.global_position.direction_to(target)
		var normal:=(sunlight+to_bank).normalized()
		var yaw:=atan2(normal.x,normal.z)-ring.get_parent_node_3d().global_rotation.y if track else .0
		var pitch:=-asin(clampf(normal.y,-1.,1.)) if track else .224
		ring.rotation.y=rotate_toward(ring.rotation.y,yaw,dt*.778)
		drive.rotation.x=move_toward(drive.rotation.x,pitch,dt*.492)
		if absf(angle_difference(ring.rotation.y,yaw))>.0001 or absf(drive.rotation.x-pitch)>.0001:slewing=true
		if not track:continue
		var origin:=drive.to_global(FACE)
		var ray:=(-sunlight).bounce(drive.global_basis.z)
		var travel:=origin.direction_to(target)
		var offset:=(target-origin).dot(ray)
		if offset<.0 or (origin+offset*ray).distance_squared_to(target)>2.396*2.396:continue
		var last:=target-travel*(2.938/Vector2(travel.x,travel.z).length())
		var query:=PhysicsRayQueryParameters3D.create(origin+sunlight*.13,origin+sunlight*146.,1,[drive.get_rid()])
		if space.intersect_ray(query):continue
		query.from=origin+travel*.13
		query.to=last
		if space.intersect_ray(query):continue
		aligned+=1
		# Nearby tube banks share the reflected image. The side facing away
		# from every functioning row remains dark even at full output.
		var local:=to_local(origin)-CROWN
		var angle:=atan2(local.x,local.z)
		var strength:=irradiance*absf(sunlight.dot(drive.global_basis.z))
		for i in flux.size():
			var incidence:=maxf(cos(angle-TAU*i/flux.size()),.0)
			flux[i]+=strength*pow(incidence,14.)
	absorber.set_shader_parameter("flux",flux)

func _physics_process(dt:float)->void:
	var aim:=sunlight if GameData.flags.has("solar") and irradiance>.01 else Vector3.ZERO
	# Retrack at the sky clock cadence when steady. The clutch and pointer
	# continue to move at physics rate while the motors slew or park.
	recheck-=dt
	if slewing or aim!=previous or (aim!=Vector3.ZERO and recheck<=.0):
		previous=aim
		recheck=.614
		align(dt)
	_indicate(dt)

func _select(part:Node3D)->void:
	if selected==part:return
	if selected:
		world.assign_finish(selected,"silverplate",glass)
		selected.get_child(0).layers=1|(1<<12)
	selected=part
	if selected:
		world.assign_finish(selected,"silverplate",live)
		selected.get_child(0).layers=Courier.MIRRORS
	else:
		view.render_target_update_mode=SubViewport.UPDATE_DISABLED

# Reserve one reflection pass for the mirror which occupies the most
# screen area. Avoid feedback through the sea, bike or barbershop cameras.
func _process(_dt:float)->void:
	var camera:=get_viewport().get_camera_3d()
	if not camera:return
	var eye:=camera.get_camera_transform().origin
	if eye.distance_squared_to(global_position)>104.*104.:
		_select(null)
		return
	var frustum:=camera.get_frustum()
	var choice:Node3D
	var best:=.0
	var pane:=Transform3D.IDENTITY
	for part in panes:
		var delta:=eye-part.global_position
		var depth:=delta.dot(part.global_basis.z)-FACE.z
		if depth<.119 or delta.length_squared()>24.*24.:continue
		var influence:=depth/pow(maxf(delta.length_squared(),.5),1.5)
		if part==selected:influence*=1.26
		if influence<best:continue
		var plane:=part.global_transform.translated_local(FACE)
		if not MirrorView.in_frame(frustum,plane,FRAME):continue
		best=influence
		choice=part
		pane=plane
	_select(choice)
	if not selected:return
	var meters:=eye.distance_to(pane.origin)
	var pixels:int=[144,216,336,432][GameData.prefs.values.detail]
	if meters>10.:pixels=maxi(108,pixels>>1)
	view.reflect_in(pane,eye,FRAME,pixels)
	live.set_shader_parameter("weight",1.-smoothstep(12.,23.5,meters))
