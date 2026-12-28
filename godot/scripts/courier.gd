extends CharacterBody3D
class_name Courier
const PlayerCamera:=preload("res://scripts/player_camera.gd")

## Air-cooled dispatch motorcycle. The rider shares the foot camera, outfit,
## health, and two-bone solver. The steering axis runs along the fork tubes.
const HOME:=Vector2(-133.282,92.847)
const YAW:=1.32
const FRONT:=Vector3(0,.347,-.755)
const REAR:=Vector3(0,.347,.736)
const HEAD:=Vector3(0,.914,-.493)
const RAKE:=Vector3(0,.914-.347,.755-.493)
const WHEELBASE:=1.491
const RADIUS:=.347
const GRIP:=Vector3(.34,1.099,-.247)
const PARK:=.139
const GEARS:=[0.,6.6,12.2,18.9,25.4,34.]
const CRUISE_SPEED:=32./3.6
const BOOST_SPEED:=32.7
const LAYER:=32
const MIRRORS:=1<<18

var world:WorldBuilder
var rider:FootController
var occupied:=false
var speed:=.0
var gear:=1
var odometer:=0.
var dial:=preload("res://scripts/speed_face.gd").new()
var steering:=.0
var lean:=PARK
var incline:=.0
var exhaust:=preload("res://scripts/exhaust.gd").new()
var travel:=.0
var follow_timer:=.0
var camera_distance:=4.728
var suspension:=.0
var overrun:=.0
var wake_step:=0.
var tread:=preload("res://scripts/tread_marks.gd").new()
var model:Node3D
var bars:MeshInstance3D
var front:MeshInstance3D
var rear:MeshInstance3D
var stand:MeshInstance3D
var sliders:MeshInstance3D
var swing:MeshInstance3D
var needle:MeshInstance3D
var gloves:MeshInstance3D
var sleeves:MeshInstance3D
var dampers:Array[MeshInstance3D]=[]
var finishes:={}
var lamp:=SpotLight3D.new()
var rear_view:=SubViewport.new()
var rear_camera:=Camera3D.new()
var mirror_glass:=ShaderMaterial.new()
var loops:Array[AudioStreamPlayer]=[]
var starter:=AudioStreamPlayer.new()
var impact:=preload("res://scripts/vehicle_impact.gd").new()
var contact:=false
var feet_down:=1.
var mount_time:=0.
var braking:=false
var auto_brake:=false
# Transfer runs from standing (0) to seated (1), in either direction.
var seated:=1.
var leaving:=false
var foot_side:=-1.
var landing:=Vector3.ZERO
var standing_yaw:=.0
var start_pitch:=.0
var start_yaw:=.0
var stand_height:=.0

func setup(ground:WorldBuilder,driver:FootController)->void:
	world=ground
	rider=driver
	rider.bike=self
	collision_layer=LAYER
	collision_mask=1|2|8|16
	floor_max_angle=deg_to_rad(49.)
	floor_snap_length=.436
	floor_constant_speed=true
	# Clear small ridges where two triangles meet under the front wheel.
	safe_margin=.006
	var hull:=ConvexPolygonShape3D.new()
	var pts:=PackedVector3Array()
	for x in [-1.,1.]:
		for z in [-1.,1.]:
			pts.append(Vector3(.083*x,.0,.74*z))
			pts.append(Vector3(.108*x,.32,1.061*z))
			pts.append(Vector3(.126*x,.664,.893*z))
			pts.append(Vector3(.331*x,.341,.53*z))
			pts.append(Vector3(.326*x,1.038,.47*z))
	hull.points=pts
	var collider:=CollisionShape3D.new()
	collider.shape=hull
	add_child(collider)
	model=(load("res://assets/courier.glb") as PackedScene).instantiate()
	add_child(model)
	for part:MeshInstance3D in model.get_children():
		if part.name=="Mirrors":continue
		part.visibility_range_end=116.
		part.visibility_range_end_margin=18.
		for i in part.mesh.get_surface_count():
			var src:StandardMaterial3D=part.mesh.surface_get_material(i)
			var key:=src.resource_name
			if not finishes.has(key):finishes[key]=_finish(key,src.albedo_color)
			part.set_surface_override_material(i,finishes[key])
	dial.install(self,finishes.dial)
	bars=model.get_node("Bars")
	front=model.get_node("Front")
	rear=model.get_node("Rear")
	swing=model.get_node("Swing")
	sliders=model.get_node("Sliders")
	needle=model.get_node("Needle")
	gloves=model.get_node("Gloves")
	sleeves=model.get_node("Sleeves")
	sleeves.layers=FootController.HANDS_LAYER
	stand=model.get_node("Stand")
	dampers=[model.get_node("DamperL"),model.get_node("DamperR")]
	sliders.reparent(bars)
	front.reparent(sliders)
	rear.reparent(swing)
	needle.reparent(bars)
	gloves.reparent(bars)
	sleeves.reparent(bars)
	gloves.hide()
	sleeves.hide()
	add_child(tread)
	tread.setup(world,true,finishes)
	exhaust.setup(model,world,false)
	_setup_mirrors()
	bars.add_child(lamp)
	lamp.position=Vector3(0,.931,-.752)-HEAD
	lamp.rotation.x=-.061
	lamp.spot_angle=29.
	lamp.spot_range=45.
	lamp.spot_angle_attenuation=2.31
	lamp.light_energy=12.92
	lamp.light_color=Color("#ffe0ae")
	lamp.shadow_enabled=true
	lamp.shadow_bias=.033
	set_lamp(false)
	home()
	for track in ["loaf","cruising","road_wind"]:
		var bed:=AudioStreamPlayer.new()
		bed.stream=load("res://assets/ambience/%s.ogg"%track)
		bed.volume_db=-80.
		add_child(bed)
		loops.append(bed)
	starter.stream=load("res://assets/ambience/kickstart.ogg")
	starter.volume_db=-13.
	add_child(starter)

func home()->void:
	position=Vector3(HOME.x,world.height_at(HOME.x,HOME.y)+.041,HOME.y)
	rotation.y=YAW
	model.rotation.z=PARK
	steering=.478
	speed=0.
	velocity=Vector3.ZERO
	contact=false

func _finish(key:String,tint:Color)->ShaderMaterial:
	if key in ["head","tail","turn"]:return TankController.Scout.lamp_lens(key,tint)
	var m:=ShaderMaterial.new()
	if key=="dial":
		m.shader=preload("res://shaders/speed_face.gdshader")
		return m
	m.shader=preload("res://shaders/kit.gdshader")
	var leather:=key in ["bag","leather","edge"]
	var polished:=key in ["nickel","header"]
	var paint:=key in ["enamel","pinstripe","oxide"]
	var metal:=.26 if paint else .01
	var roughness:=.692
	if polished:
		metal=.946
		roughness=.117 if key=="nickel" else .194
	elif key=="brass":
		metal=.871
		roughness=.251
	elif key=="iron" or key=="alloy":
		metal=.731 if key=="iron" else .824
		roughness=.352 if key=="iron" else .294
	elif paint:roughness=.213
	elif leather:roughness=.421
	elif key=="black":roughness=.323
	m.set_shader_parameter("base",tint)
	m.set_shader_parameter("metal",metal)
	m.set_shader_parameter("polish",roughness)
	m.set_shader_parameter("bluing",key=="header")
	m.set_shader_parameter("enamel",.943 if paint else .0)
	m.set_shader_parameter("leather",leather)
	if leather:
		m.set_shader_parameter("hide_relief",load("res://assets/textures/leather_red_02/normal.jpg"))
		m.set_shader_parameter("hide_gloss",load("res://assets/textures/leather_red_02/roughness.jpg"))
	m.set_shader_parameter("scuffs",load("res://assets/textures/rust_coarse_01/roughness.jpg"))
	m.set_shader_parameter("fibers",load("res://assets/textures/leather_red_02/albedo.jpg") if leather else load("res://assets/people/residents/atlas/linen.jpg"))
	return m

func _setup_mirrors()->void:
	var disks:=model.get_node("Mirrors") as MeshInstance3D
	disks.reparent(bars)
	disks.layers=MIRRORS
	disks.material_override=mirror_glass
	mirror_glass.shader=preload("res://shaders/mirrors.gdshader")
	# Neither reflection may sample itself or form a dependency cycle with
	# the water viewport. Only the main camera needs to see these two disks.
	world.water.reflected.cull_mask&=~MIRRORS
	rear_view.name="RoadBehind"
	rear_view.gui_disable_input=true
	rear_view.render_target_update_mode=SubViewport.UPDATE_DISABLED
	rear_view.use_hdr_2d=true
	rear_view.positional_shadow_atlas_size=0
	rear_view.mesh_lod_threshold=4.
	add_child(rear_view)
	rear_camera.fov=49.
	rear_camera.near=.13
	rear_camera.far=166.
	rear_camera.cull_mask&=~(MIRRORS|FootController.HANDS_LAYER)
	rear_view.add_child(rear_camera)
	mirror_glass.set_shader_parameter("panorama",rear_view.get_texture())

func _mirrors()->void:
	var live:=occupied and rider.first_person and not GameData.pad.glance() and DisplayServer.get_name()!="headless"
	var update:=SubViewport.UPDATE_ALWAYS if live else SubViewport.UPDATE_DISABLED
	if update!=rear_view.render_target_update_mode:
		rear_view.render_target_update_mode=update
		mirror_glass.set_shader_parameter("running",live)
	if not live:return
	rear_view.size=Vector2i(656,292) if GameData.prefs.values.detail>=2 else Vector2i(384,172)
	rear_camera.global_position=model.to_global(Vector3(0,1.368,.352))
	rear_camera.global_basis=global_basis*Basis.from_euler(Vector3(-.096-incline*.59,PI+bars.rotation.y*.641,-lean*.287))

func set_lamp(on:bool)->void:
	lamp.visible=on
	finishes.head.set_shader_parameter("glow",3.917 if on else .0)
	_tail()
	finishes.dial.set_shader_parameter("light",.653 if on else .0)
	_instruments()

func reachable()->bool:
	if GameData.in_tank or occupied or rider.position.distance_to(position)>2.51:return false
	var query:=PhysicsRayQueryParameters3D.create(rider.position+Vector3.UP*1.3,position+Vector3.UP*.879,1|2|8|16)
	return get_world_3d().direct_space_state.intersect_ray(query).is_empty()

func mount(restore:=false)->bool:
	if not restore:
		var local:=to_local(rider.position)
		foot_side=-1. if local.x<0. else 1.
		# Don't let a boarding animation pull a character through a wall.
		var spot:=rider.exit_point(self,foot_side)
		if not spot.is_finite() or to_local(spot).x*foot_side<0.:
			GameData.toast("请从车身侧面上车")
			return false
		landing=rider.position
		standing_yaw=rider.yaw
		start_pitch=rider.cam_pitch
		start_yaw=rider.cam_yaw
		stand_height=world.support_height(to_global(Vector3(.427*foot_side,0,.165)))
	seated=1. if restore else .0
	leaving=false
	occupied=true
	gear=1
	mount_time=1. if restore else .0
	rider._play_clip("Idle_Loop")
	rider.capsule.disabled=true
	rider.weapon.stow()
	GameData.weapon_drawn=false
	rider.weapon.set_grip(1.,1.)
	rider.ads_t=0.
	rider.focus=.0
	rider.air=.0
	rider.crouch=.0
	rider.jump_buffer=0.
	rider.torch.hide()
	if restore:
		rider.cam_yaw=rotation.y
		rider.cam_pitch=-.244 if rider.first_person else -.116
	rider.velocity=Vector3.ZERO
	rider.stride=Vector3.ZERO
	rider.last_grounded=Vector3.INF
	gloves.visible=restore
	follow_timer=0.
	if not restore:starter.play()
	for stream in loops:stream.play()
	if restore:exhaust.heat=1.
	if restore:_follow_rider(0.,true)
	GameData.notify_stats()
	return true

func dismount()->bool:
	if leaving or seated<1.:return false
	if absf(speed)>2.21:
		GameData.toast("按住 A 刹车，停稳后再下车" if GameData.pad.using else "按住空格刹车，停稳后再下车")
		return false
	landing=rider.exit_point(self)
	if not landing.is_finite():
		GameData.toast("车旁没有落脚点")
		return false
	foot_side=signf(to_local(landing).x)
	stand_height=world.support_height(to_global(Vector3(.427*foot_side,0,.165)))
	standing_yaw=rotation.y+foot_side*.61
	speed=0.
	velocity=Vector3.ZERO
	leaving=true
	return true

func park()->void:
	if not occupied:return
	occupied=false
	leaving=false
	seated=1.
	_mirrors()
	rider.capsule.disabled=false
	rider.weapon.stow()
	rider.model_root.transform=Transform3D(Basis(Vector3.UP,rider.yaw),Vector3.ZERO)
	rider.set_close_view(rider.first_person)
	rider.speed=.0
	gloves.hide()
	sleeves.hide()
	speed=.0
	velocity=Vector3.ZERO
	stand.rotation.x=0.
	exhaust.step(0.,false,.0,.0)
	starter.stop()
	for stream in loops:stream.stop()
	GameData.notify_stats()

func mouse(delta:Vector2)->void:
	if GameData.pad.glance():return
	var slide:=GameData.prefs.pointer(delta,true,0.)
	rider.cam_yaw-=slide.x*PlayerCamera.TURN_SCALE
	rider.cam_pitch=clampf(rider.cam_pitch-slide.y*PlayerCamera.TURN_SCALE,-.928,.486)
	follow_timer=1.247

func _ride(dt:float)->void:
	var axis:=GameData.pad.movement()
	var throttle:=-axis.y
	if GameData.pad.using:
		throttle=GameData.pad.rt-GameData.pad.lt if GameData.pad.neutral else .0
	var steer:=-axis.x
	braking=GameData.pad.braking() or throttle*speed<-.318
	var boost:=not braking and GameData.pad.sprint() and throttle>0
	var previous:=speed
	var maximum:=BOOST_SPEED if boost else CRUISE_SPEED
	var target:float=(maximum if throttle>0. else -3.89 if throttle<0. else .0)*absf(throttle)
	var rate:=17.82 if braking else ((10.34 if boost else 7.874) if throttle else 4.723)
	# Same grip limit for acceleration, braking and turning. The measured
	# axle incline affects coasting in either gear without rolling a parked bike.
	var grip:=tread.grip
	var slope:=6.41*sin(incline)
	if braking or throttle==.0:
		rate=rate*grip+slope*signf(speed)
	else:
		if boost:target*=lerpf(.23,1.,grip)
		rate=rate*grip-slope*signf(target-speed)
	rate=maxf(1.63,rate)
	if not braking and not boost and throttle>0.:
		rate=minf(rate,maxf(.46,absf(target-speed)*6.))
	speed=move_toward(speed,.0 if braking else target,dt*rate)
	steering=move_toward(steering,steer,(4.98 if steer else 6.13)*dt)
	# Steering geometry at a crawl, traction-limited yaw at road speed.
	var v:=absf(speed)
	var yaw_rate:=steering*signf(speed)*minf(v*tan(.573)/WHEELBASE,minf(1.966,10.61*grip/maxf(.1,v)))
	rotation.y+=dt*yaw_rate
	var course:=-basis.z*signf(speed)
	var safe:=world.safe_speed(position,course,absf(speed),15.72*grip,dt)
	safe=world.residents.make_way(self,course,safe,15.72*grip,dt)
	auto_brake=safe<absf(speed)-.0001
	if auto_brake:
		speed=safe*signf(speed)
		braking=true
		boost=false
	var travel_velocity:=-basis.z*speed
	# Floor snap keeps the tyres seated. A constant push into the ground
	# can overpower the first reverse tick on the bank and wedge the bike.
	velocity=travel_velocity+Vector3.UP*(.0 if is_on_floor() else velocity.y-24.71*dt)
	var before:=position
	var rolling:=is_on_floor()
	move_and_slide()
	var obstructed:=impact.step(self,travel_velocity,dt,rider.combat.effects)
	var dist:float=(position-before).dot(-basis.z)
	if obstructed and absf(dist)<absf(speed*dt)*.91:
		speed=clampf(dist/dt,minf(speed,.0),maxf(speed,.0))
	if position.y<world.height_at(position.x,position.z)-1.:
		position=before
		velocity=Vector3.ZERO
		speed=.0
		rotation.y-=dt*yaw_rate
		dist=0.
	v=absf(speed)
	if is_on_floor():
		# The axle follows the grade, while the yaw basis stays horizontal.
		# Do not count a sideways skid, a landing, or a stationary floor snap.
		var rolled:=dist
		if rolling and absf(dist)>.00001:
			rolled=signf(dist)*Vector2(dist,position.y-before.y).length()
		travel=fposmod(travel-rolled/RADIUS,TAU)
		odometer+=absf(rolled)
		if position.y<world.water_y+.18:
			wake_step+=absf(rolled)
			if wake_step>.94:
				world.water.splash(to_global(Vector3(0,0,.77)),minf(.651,v*.043))
				wake_step=.0
	var tilt:=clampf(atan(yaw_rate*speed/9.81),-.543,.543)
	lean=lerpf(lean,tilt,1.-exp(-dt*8.34))
	overrun=lerpf(overrun,clampf((speed-previous)*.134,-.072,.038),1.-exp(-dt*9.813))
	feet_down=lerpf(feet_down,1.-smoothstep(.3,2.75,v),1.-exp(-dt*11.08))
	stand.rotation.x=move_toward(stand.rotation.x,-1.314,dt*5.146)
	mount_time+=dt
	var power:=throttle
	if throttle>0. and not boost:power*=lerpf(.31,1.,smoothstep(.0,1.7,target-speed))
	_audio(dt,power,boost)

func _audio(dt:float,throttle:float,boost:bool)->void:
	var v:=absf(speed)
	if gear<5 and v>GEARS[gear]:
		gear+=1
		if occupied and throttle>.41:GameData.pad.pulse(.24,.181,.072)
	elif gear>1 and v<GEARS[gear-1]-1.41:gear-=1
	var revs:=clampf(inverse_lerp(GEARS[gear-1],GEARS[gear],v),0.,1.)
	var strain:=absf(throttle) if not braking else 0.
	exhaust.step(dt,true,strain,revs)
	var mix_t:=smoothstep(.0,.76,mount_time)
	var factor:=1.-exp(-dt*9.)
	var pitch:=.737+.384*revs+.156*strain+.12*float(boost)
	loops[0].pitch_scale=lerpf(loops[0].pitch_scale,.931+strain*.23,factor)
	loops[1].pitch_scale=lerpf(loops[1].pitch_scale,pitch,factor)
	var run:=smoothstep(.0,4.6,v)
	var gains:=[(.581-.46*run),(.153+.424*strain+.117*float(boost))*run,.393*smoothstep(5.,32.,v)]
	for i in 3:
		loops[i].volume_linear=lerpf(loops[i].volume_linear,maxf(.0001,gains[i]*mix_t),factor)

func _suspension(dt:float)->void:
	var front_y:=world.support_height(to_global(Vector3(0,0,FRONT.z)))
	var back_y:=world.support_height(to_global(Vector3(0,0,REAR.z)))
	contact=absf((front_y+back_y)*.5-position.y)<.234
	var response:=1.-exp(-dt*19.)
	if contact:incline=lerpf(incline,atan2(front_y-back_y,WHEELBASE),response)
	model.basis=Basis.from_euler(Vector3(incline+overrun+impact.tilt.x,0,lean+impact.tilt.y))
	var heave:=clampf((front_y+back_y)*.5-position.y,-.103,.148)
	suspension=lerpf(suspension,heave-(.03 if occupied else .0),response)
	model.position.y=suspension
	var cut:=clampf(front_y+.347-model.to_global(FRONT).y,-.087,.084)
	var swing_lift:=clampf(back_y+.347-model.to_global(REAR).y,-.079,.091)
	sliders.position=-RAKE+cut*RAKE/RAKE.y
	swing.rotation.x=-asin(swing_lift/.444)
	for shock in dampers:shock.scale.y=clampf(1.-swing_lift/.337,.719,1.21)
	var yaw:=steering*minf(.573,atan(10.61*tread.grip*WHEELBASE/maxf(1.,speed*speed)))
	bars.basis=Basis(RAKE.normalized(),yaw)
	front.rotation.x=travel
	rear.rotation.x=travel
	_instruments()

func _instruments()->void:
	var indicated:=0 if not occupied or absf(speed)<.261 else (-1 if speed<.0 else gear)
	dial.read(odometer,indicated,lamp.visible,occupied and braking)
	var angle:=lerpf(dial.ARC,-dial.ARC,clampf(absf(speed)*3.6/dial.LIMIT,0.,1.))
	needle.basis=Basis(Vector3.RIGHT,-.991)*Basis(Vector3.BACK,angle)*Basis(Vector3.RIGHT,.991)

func step(dt:float)->void:
	tread.advance(dt,model.global_transform,dt*speed,.0,occupied and is_on_floor() and position.y>world.water_y+.022)
	if not occupied or leaving or seated<1.:
		impact.step(self,Vector3.ZERO,dt,rider.combat.effects)
		exhaust.step(dt,occupied and not leaving,.0,.0)
	if occupied and (leaving or seated<1.):
		_transfer(dt)
		return
	if occupied:
		_ride(dt)
	elif not contact or not is_on_floor() or absf(lean-PARK)>.001 or absf(steering-.478)>.001:
		steering=move_toward(steering,.478,dt*1.88)
		lean=move_toward(lean,PARK,dt*.714)
		braking=false
		overrun=0.
		velocity=Vector3.DOWN*2.7
		move_and_slide()
	else:return
	_suspension(dt)
	_tail()
	if occupied:_follow_rider(dt)

func _tail()->void:
	finishes.tail.set_shader_parameter("glow",3.13 if occupied and braking else (.834 if occupied or lamp.visible else .023))

func _transfer(dt:float)->void:
	seated=move_toward(seated,.0 if leaving else 1.,dt/(.675 if leaving else .781))
	var approach:=smoothstep(0.,.393,seated)
	var across:=smoothstep(.396,.839,seated)
	var saddle:=smoothstep(.704,1.,seated)
	var forward:=Vector3(.538*foot_side,.0,.067)
	var start:=to_local(landing)
	var path:=start.lerp(forward,approach)
	# Walk around the rear rack or the front wheel when coming up from
	# behind. Keep the step outside of the saddle until the leg swings.
	path.x=foot_side*maxf(absf(path.x),.548*smoothstep(.0,.5,approach))
	path.y=lerpf(start.y,stand_height-position.y,approach)
	path.x=lerpf(path.x,.0,across)
	path.z=lerpf(path.z,.0,across)
	path.y=lerpf(path.y,suspension,saddle)+sin(PI*across)*.108
	lean=lerpf(PARK,.0,smoothstep(.25,.74,seated))
	steering=lerpf(.478,.0,smoothstep(.22,.98,seated))
	stand.rotation.x=-1.314*smoothstep(.436,.793,seated)
	overrun=.0
	feet_down=1.
	_suspension(dt)
	rider.speed=2.56 if approach<.994 else .0
	rider.reverse=leaving
	rider._play_clip("Walk_Loop" if rider.speed>.0 else "Idle_Loop")
	rider.position=to_global(path)
	rider.yaw=lerp_angle(standing_yaw,rotation.y,approach)
	var upright:=Basis(Vector3.UP,rider.yaw)
	rider.model_root.global_basis=upright.slerp(model.global_basis,across)
	if not leaving and follow_timer<=.0:
		var align:=smoothstep(.073,1.,seated)
		rider.cam_yaw=lerp_angle(start_yaw,rotation.y,align)
		rider.cam_pitch=lerpf(start_pitch,-.244 if rider.first_person else -.116,align)
	gloves.visible=seated>.54
	sleeves.visible=rider.first_person and gloves.visible
	rider.set_close_view(rider.first_person)
	var pivot:=rider.cam_pivot
	pivot.position=rider.position+Vector3.UP*1.62
	if rider.first_person:
		pivot.position=pivot.position.lerp(model.to_global(Vector3(0,1.553,-.064)),across)
	else:
		pivot.position=pivot.position.lerp(position+Vector3.UP*1.491-basis.z*.214,across)
	pivot.rotation=Vector3(rider.cam_pitch+incline*.789*across*float(rider.first_person),rider.cam_yaw,0.)
	rider.camera.fov=lerpf(GameData.prefs.values.foot_fov,ride_fov(),seated)
	rider.camera.frame(.015 if rider.first_person else lerpf(rider.cam_dist,camera_distance,seated),dt)
	mount_time=seated*.781
	_audio(dt,.0,false)
	_mirrors()
	if leaving and seated<=.0:
		var pitch:=rider.cam_pitch
		park()
		rider.activate_at(landing,rider.cam_yaw,true)
		rider.cam_pitch=pitch

func ride_fov()->float:
	# The handlebar view has its own framing for the gauge and both mirrors.
	var base:float=74. if rider.first_person else GameData.prefs.values.drive_fov+4.
	return base+absf(speed)*.319*GameData.prefs.values.motion*.01

func _follow_rider(dt:float,snap:=false)->void:
	_mirrors()
	rider.position=position
	rider.speed=absf(speed)
	rider.yaw=rotation.y
	rider.model_root.global_transform=model.global_transform
	rider.set_close_view(rider.first_person)
	var glance:=GameData.pad.glance()
	sleeves.visible=rider.first_person and not glance
	follow_timer=maxf(0.,follow_timer-dt)
	var center:=GameData.pad.center_view()
	var orbit:=GameData.pad.orbit()
	if GameData.pad.looking_around() or GameData.pad.right_down:follow_timer=maxf(follow_timer,.68)
	var pitch:=-.266 if rider.first_person else -.134
	var follow:bool=not orbit and not center and GameData.prefs.values.follow and follow_timer<=0 and speed>1.6
	var angles:=rider.camera.follow_vehicle(dt,follow,Vector2(rider.cam_yaw,rider.cam_pitch),Vector2(rider.yaw,pitch),Vector2(5.61,1.895))
	rider.cam_yaw=angles.x
	rider.cam_pitch=angles.y
	if not orbit and center:
		rider.cam_yaw=lerp_angle(rider.cam_yaw,rider.yaw,1.-exp(-dt*10.))
		rider.cam_pitch=lerpf(rider.cam_pitch,pitch,1.-exp(-dt*7.))
	var camera:=rider.cam_pivot
	var shoulder:=position+Vector3.UP*1.491-basis.z*.214
	var bank:float=GameData.prefs.values.motion*.01
	if glance:
		follow_timer=maxf(follow_timer,.674)
		var close:=rider.first_person
		camera.position=model.to_global(Vector3(.193,1.58,.051)) if close else shoulder
		camera.rotation=Vector3(-.139 if close else -.198,rider.yaw+PI,-lean*.21*bank)
		rider.camera.fov=ride_fov()
		rider.camera.frame(.014 if close else camera_distance+.28,.0,shoulder)
		return
	if rider.first_person:
		var eye:=Vector3(0,1.553,-.064)
		camera.position=model.to_global(eye)
		if bank<1.:
			var steady:=model.global_position+global_basis*Basis.from_euler(Vector3(incline,0,lean))*eye
			camera.position=steady.lerp(camera.position,bank)
		camera.rotation=Vector3(rider.cam_pitch+incline*.789+(overrun+impact.tilt.x)*.47*bank,rider.cam_yaw,(lean+impact.tilt.y)*.428*bank)
	else:
		camera.position=shoulder if snap else camera.position.lerp(shoulder,1.-exp(-dt*18.))
		camera.rotation=Vector3(rider.cam_pitch+impact.tilt.x*.39*bank,rider.cam_yaw,(lean*.086+impact.tilt.y*.31)*bank)
	rider.camera.fov=ride_fov()
	var anchor:=camera.position if rider.first_person else shoulder
	rider.camera.frame(.014 if rider.first_person else camera_distance+absf(speed)*.028,.0 if snap else dt,anchor)
