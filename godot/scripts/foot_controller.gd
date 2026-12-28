extends CharacterBody3D
class_name FootController

## 徒步移动、乘降和视角。骨骼装备使用模型导入后的实际比例。

const BODY_LAYER:=1<<14
const HANDS_LAYER:=1<<13
const PITCH_LIMIT:=1.39626
const WALK_SPEED:=1.76

var world: WorldBuilder
var bike:Courier
var combat: Node
var model_root: Node3D
var jacket:MeshInstance3D
var collar:MeshInstance3D
var boots:MeshInstance3D
var lower_kit:Array[MeshInstance3D]=[]
var silhouette:MeshInstance3D
var weapon:=preload("res://scripts/weapon_rig.gd").new()
var boarding:=preload("res://scripts/boarding.gd").new()
var ladder:=preload("res://scripts/ladder.gd").new()
var swim:=preload("res://scripts/swimming.gd").new()
var vault:=preload("res://scripts/vault.gd").new()
var pose:=preload("res://scripts/driver_pose.gd").new()
var cam_pivot: Node3D
const PlayerCamera:=preload("res://scripts/player_camera.gd")
var camera:PlayerCamera
var torch:SpotLight3D

var shoulder := 1.0
var first_person := false
var feet:=preload("res://scripts/footwork.gd").new()
var eye_height := 0.0
var stride := Vector3.ZERO
const STEP_UP := 0.285
var capsule:CollisionShape3D
var crouch:=0.
var air:=0.
var land:=0.
var run_fraction:=0.
var shoulder_blend:=1.
var gait:float:
	get:return feet.phase*TAU
var sway:=0.
var strafe:=0.
var jump_buffer:=0.
var ground_time:=0.
var foot_heights:=[.0,.0]
var reverse:=false
var yaw: float = 0.0
var cam_yaw: float = 0.0
var cam_pitch: float = -0.16
var cam_dist: float = 3.35
var speed: float = 0.0
var ads_t: float = 0.0
var focus:=.0
var anim_player: AnimationPlayer
var current_clip: String = ""
var last_grounded:=Vector3.INF

func setup(w: WorldBuilder, c: Node) -> void:
	world = w
	world.add_child(feet.trail)
	combat = c
	visible = false
	collision_layer = 4
	collision_mask = 11 | 16 | Courier.LAYER
	floor_max_angle = deg_to_rad(52.0)
	floor_snap_length = STEP_UP
	floor_constant_speed = true

	capsule=CollisionShape3D.new()
	var cap:=CapsuleShape3D.new()
	cap.radius=.343
	cap.height=1.806
	capsule.shape=cap
	capsule.position.y=.908
	add_child(capsule)
	_fit_driver()
	world.water.reflected.cull_mask&=~HANDS_LAYER

	cam_pivot = Node3D.new()
	cam_pivot.top_level = true
	add_child(cam_pivot)

	camera=PlayerCamera.new(11 | 16)
	camera.attributes=world.eyes
	camera.fov = 56.0
	camera.near = .041
	camera.far = 2600.0
	cam_pivot.add_child(camera)
	camera.position.z=cam_dist
	torch=SpotLight3D.new()
	torch.name="Headlamp"
	torch.visible=false
	torch.spot_angle=32.
	torch.spot_range=31.
	torch.spot_angle_attenuation=1.48
	torch.spot_attenuation=1.016
	torch.light_color=Color("#fff0cc")
	torch.light_energy=12.387
	torch.light_volumetric_fog_energy=.448
	torch.light_size=.032
	torch.shadow_enabled=true
	torch.shadow_bias=.038
	torch.shadow_normal_bias=.744
	var beam:=GradientTexture2D.new()
	beam.width=128
	beam.height=128
	beam.fill=GradientTexture2D.FILL_RADIAL
	beam.fill_from=Vector2(.5,.5)
	beam.fill_to=Vector2(1.,.5)
	beam.gradient=Gradient.new()
	beam.gradient.offsets=PackedFloat32Array([0.,.29,.38,.431,.661,.83,.96,1.])
	beam.gradient.colors=PackedColorArray([Color.WHITE,Color("#efeada"),Color("#cfcabc"),Color("#dad0be"),
		Color("#a6a292"),Color("#a9a596"),Color("#4e4c45"),Color.BLACK])
	torch.light_projector=beam
	add_child(torch)

func _fit_driver()->void:
	model_root=Node3D.new()
	add_child(model_root)
	var driver:=(load("res://assets/people/residents/driver.gltf") as PackedScene).instantiate()
	driver.rotation.y=PI
	model_root.add_child(driver)
	anim_player=CharAnimator.attach_animations(driver,false)
	current_clip="Idle_Loop"
	var skel:=CharAnimator._find_skeleton(driver)
	var mesh:=driver.find_child("Outfit",true,false) as MeshInstance3D
	if not mesh:
		mesh=driver.find_children("*","MeshInstance3D",true,false)[0]
	add_child(weapon)
	weapon.setup(self,skel,mesh)
	jacket=driver.find_child("Jacket",true,false)
	collar=driver.find_child("Collar",true,false)
	boots=driver.find_child("Boots",true,false)
	feet.fit(boots.mesh,skel.get_bone_global_rest(skel.find_bone("Foot.L")).origin)
	for part:MeshInstance3D in model_root.find_children("*","MeshInstance3D",true,false):
		if part in [jacket,collar,boots]:continue
		part.layers=BODY_LAYER
		if part.name in ["Knee","Belt"] or part.get_parent()==weapon.holster:
			lower_kit.append(part)
		else:
			var caster:=body_shadow(part)
			if part==mesh:silhouette=caster
	for part in [jacket,collar,boots]:
		part.layers=HANDS_LAYER
		part.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		part.hide()
	swim.cloth=CharAnimator.dress([mesh,jacket,collar,boots],true)
	skel.add_child(pose)
	pose.setup(self,mesh)

func leave_vehicle(parked:Node3D,heading:float)->bool:
	var at:=exit_point(parked)
	if not at.is_finite():return false
	activate_at(at,heading,true)
	return true

func exit_point(parked:Node3D,side:=-1.)->Vector3:
	# A dock or a raised garage floor may sit well above the terrain height.
	# Probe the floor as well as the full standing capsule, even after boarding
	# from a crouch. Reject any exit which crosses a wall, cliff or deep water.
	var check:=PhysicsShapeQueryParameters3D.new()
	var standing:=CapsuleShape3D.new()
	standing.radius=capsule.shape.radius
	standing.height=1.806
	check.shape=standing
	check.collision_mask=collision_mask
	var space:=get_world_3d().direct_space_state
	var exits:=[Vector3.RIGHT*2.85,Vector3.LEFT*2.85,Vector3.BACK*3.9,Vector3.FORWARD*4.]
	if parked==bike:
		# A motorcycle has to be straddled from the side. Move along the
		# saddle before trying to put a boot down over the mudguard.
		exits=[]
		for z in [.0,.463,-.428]:
			for x in [side,-side]:exits.append(Vector3(x*1.079,0,z))
	for delta in exits:
		var at:Vector3=parked.global_transform*delta
		var ground:=space.intersect_ray(PhysicsRayQueryParameters3D.create(at+Vector3.UP*.63,at-Vector3.UP*1.24,1))
		if not ground or ground.normal.y<cos(floor_max_angle) or ground.position.y<world.water_y-.03:continue
		at=ground.position
		if maxf(absf(at.x),absf(at.z))>GameData.TRAVEL_LIMIT:continue
		check.transform=Transform3D(Basis.IDENTITY,at+Vector3.UP*1.047)
		if not space.intersect_shape(check,1).is_empty():continue
		var crossing:=PhysicsRayQueryParameters3D.create(parked.position+Vector3.UP*1.24,at+Vector3.UP*1.24,collision_mask,[parked.get_rid()])
		if space.intersect_ray(crossing):continue
		if parked==bike:
			# Sweep the rider's width between seat and destination as well.
			check.exclude=[parked.get_rid(),get_rid()]
			check.motion=(parked.position-at)*Vector3(1.,0.,1.)
			var safe:float=space.cast_motion(check)[0]
			check.motion=Vector3.ZERO
			if safe<.995:continue
		return at
	return Vector3.INF

func activate_at(pos: Vector3, start_yaw: float, floor_checked:=false) -> void:
	position = Vector3(pos.x,(pos.y if floor_checked else world.height_at(pos.x,pos.z))+.05,pos.z)
	last_grounded=Vector3.INF
	swim.reset(self)
	if position.y<world.water_y:swim.measure(self,.0,true)
	feet.reset()
	foot_heights.fill(.0)
	ladder.active=false
	vault.phase=-1.
	velocity = Vector3.ZERO
	stride = Vector3.ZERO
	eye_height=position.y+1.632
	crouch=0.
	strafe=0.
	ground_time=0.
	jump_buffer=0.
	run_fraction=0.
	air=.0
	land=.0
	speed=.0
	reverse=false
	weapon.stow()
	capsule.shape.height=1.806
	capsule.position.y=.908
	yaw = start_yaw
	model_root.rotation.y = yaw
	cam_yaw = start_yaw
	cam_pitch = -0.1
	ads_t = 0.0
	focus=.0
	camera.fov = GameData.prefs.values.foot_fov
	set_close_view(first_person)
	cam_pivot.rotation = Vector3(cam_pitch,cam_yaw,0)
	visible = true
	cam_pivot.position = position + Vector3(0.0, 1.62, 0.0)
	camera.frame(.017 if first_person else cam_dist)
	_play_clip("Idle_Loop")

func deactivate() -> void:
	ladder.active=false
	vault.phase=-1.
	swim.reset(self)
	visible = false
	GameData.weapon_drawn = false
	weapon.stow()

func handle_mouse_motion(rel: Vector2) -> void:
	if bike and bike.occupied:
		bike.mouse(rel)
		return
	rel=GameData.prefs.pointer(rel,false,ads_t)
	if GameData.weapon_drawn:weapon.motion(rel)
	var wide:float=GameData.prefs.values.foot_fov
	var sens:=PlayerCamera.turn_scale(wide,view_angle(first_person,false))
	cam_yaw-=rel.x*sens
	cam_pitch=clampf(cam_pitch-rel.y*sens,-PITCH_LIMIT,PITCH_LIMIT)

# Shadow passes honour the camera cull mask. Keep one full silhouette on
# the world layer even when the user only sees the lower part of the uniform.
func body_shadow(source:MeshInstance3D)->MeshInstance3D:
	var caster:=MeshInstance3D.new()
	caster.name="BodyShadow"
	caster.mesh=source.mesh
	caster.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
	source.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	source.add_child(caster)
	if source.skin:
		caster.skin=source.skin
		caster.skeleton=caster.get_path_to(source.get_node(source.skeleton))
	return caster

func set_close_view(close:bool)->void:
	# Retain the full figure in mirrors and the water.
	if close:camera.cull_mask&=~BODY_LAYER
	else:camera.cull_mask|=BODY_LAYER
	# The rig has only one physical pose. Keep headgear out of the near
	# plane but leave the wearer's feet and unarmed hands in the shot.
	var walking:=close and first_person and not boarding.active and not (bike and bike.occupied)
	# A retracted third-person boom must hide the knee guards and belt
	# with the rest of the body, while keeping an equipped gun visible.
	if boots.visible!=walking:
		for item in lower_kit:item.layers=BODY_LAYER | (HANDS_LAYER if walking else 0)
		boots.visible=walking
	jacket.visible=walking and (vault.active or (not GameData.weapon_drawn and not weapon.visible))
	collar.visible=jacket.visible and not ladder.active and not vault.active

func close_view()->bool:
	return (camera.cull_mask & BODY_LAYER)==0

func handle_zoom(delta: float) -> void:
	if first_person:return
	if bike and bike.occupied:
		bike.camera_distance=clampf(bike.camera_distance+delta*.81,2.71,8.21)
		return
	cam_dist = clampf(cam_dist + delta * 0.5, 2.2, 7.2)

func _climb_step(motion: Vector3) -> void:
	# Test the obstacle, headroom, and a tread beyond its lip with the same
	# collision mask as movement. A wall or a low ceiling must still block us.
	if not is_on_floor() or motion.length_squared()<0.000001:
		return
	var hit := KinematicCollision3D.new()
	if not test_move(global_transform,motion,hit):
		return
	var normal := hit.get_normal()
	if normal.y >= .967 or normal.y < -0.01:
		return
	var edge := hit.get_position()
	var rise := edge.y - global_position.y
	if rise<0.018 or rise>STEP_UP:
		return
	var forward := motion.normalized()
	var top := edge+forward*.047
	var query := PhysicsRayQueryParameters3D.create(top+Vector3.UP*.062,top-Vector3.UP*.069,1)
	var tread := get_world_3d().direct_space_state.intersect_ray(query)
	if not tread or tread.normal.y<cos(floor_max_angle):
		return
	var offset := Vector3.UP*(rise+.006)
	if test_move(global_transform,offset) or test_move(global_transform.translated(offset),motion):
		return
	global_position += offset

func enter_lift()->void:
	weapon.stow()
	GameData.weapon_drawn=false
	focus=.0
	ads_t=.0
	stride=Vector3.ZERO
	velocity=Vector3.ZERO
	jump_buffer=.0
	last_grounded=Vector3.INF

func ride_to(at:Vector3,dt:float,inside:=false)->void:
	position=at
	speed=.0
	_crouch(dt,false)
	_play_clip("Idle_Loop")
	_camera(dt,Vector3(cos(cam_yaw),0,-sin(cam_yaw)),inside)

func leave_lift()->void:
	var pitch:=cam_pitch
	activate_at(position,cam_yaw,true)
	cam_pitch=pitch

func jump()->void:
	jump_buffer=.157

func _crouch(dt:float,down:bool)->void:
	var next:=move_toward(crouch,float(down),dt*5.416)
	if next==crouch:return
	# The upward sweep of the current capsule covers the entire extra height.
	if next<crouch and test_move(global_transform,Vector3.UP*(crouch-next)*.505):
		return
	crouch=next
	var height:=1.806-.505*crouch
	capsule.shape.height=height
	capsule.position.y=.005+height*.5

func _foot_contact(dt:float)->void:
	for i in 2:
		var foot:=position+model_root.global_basis*Vector3(-.146 if i==0 else .146,.277,0.)
		var hit:=get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(foot,foot-Vector3.UP*.642,1|8))
		var target:=clampf(hit.position.y-position.y,-.181,.225) if hit and is_on_floor() else .0
		foot_heights[i]=lerpf(foot_heights[i],target,1.-exp(-dt*17.5))

func _plant_foot(db:float)->void:
	var foot:=position+model_root.global_basis*Vector3(.117 if int(gait/PI)%2 else -.117,.213,.0)
	var floor_hit:=get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(foot,foot-Vector3.UP*.693,1|8))
	var surface:=world.contact_material(floor_hit)
	if surface==&"water":world.water.splash(floor_hit.position,.218+.138*run_fraction)
	SoundEngine.footstep(surface,db)

func step_foot(dt:float,active:bool)->void:
	if not active:return
	var right:=Vector3(cos(cam_yaw),0.,-sin(cam_yaw))
	if ladder.active:
		ladder.step(self,dt)
		_camera(dt,Vector3(cos(cam_yaw),.0,-sin(cam_yaw)))
		return
	if vault.active:
		vault.step(self,dt)
		_camera(dt,right)
		return
	var move_in:=GameData.pad.movement()
	swim.measure(self,dt)
	var armed_ok:=swim.free_hands()
	var aim_button:=armed_ok and GameData.pad.aim()
	if armed_ok and GameData.pad.draw_requested():GameData.weapon_drawn=true
	var aiming:=aim_button and GameData.weapon_drawn and weapon.reload_left<=0.
	_crouch(dt,swim.depth<.402 and (Input.is_key_pressed(KEY_CTRL) or Input.is_key_pressed(KEY_C) or GameData.pad.held(JOY_BUTTON_B)))
	var sprint:=GameData.pad.sprint() and (swim.active or (not aim_button and crouch<.15 and not GameData.pad.fire()))
	var pace:=lerpf(WALK_SPEED,3.9,smoothstep(.31,.87,weapon.drawn))
	var move_spd:=lerpf(2.45 if aiming else (7.1 if sprint else pace),1.681,crouch)
	if swim.active:move_spd=swim.pace(sprint)
	else:move_spd=lerpf(move_spd,1.63,smoothstep(.064,1.12,swim.depth))
	var course:=GameData.pad.walking_course(cam_yaw,move_in!=Vector2.ZERO,first_person)
	var wish:=Vector3(move_in.x,.0,move_in.y).rotated(Vector3.UP,course).normalized()
	if jump_buffer>0. and is_on_floor() and sprint and move_in.y<0. and weapon.reload_left<=0. and vault.plan(self,wish):
		vault.begin(self)
		vault.step(self,dt)
		_camera(dt,right)
		return
	var accel:=25. if wish else 34.
	if swim.active:
		ground_time=.0
		accel=5.18 if wish else 2.89
	elif is_on_floor():
		ground_time=.116
	else:
		ground_time=maxf(0.,ground_time-dt)
		accel*=.326
	stride=stride.move_toward(wish*move_spd*minf(1.,move_in.length()),accel*dt)
	stride=WorldBuilder.shore_motion(position,stride)
	var movement:=stride
	velocity.x=movement.x
	velocity.z=movement.z
	if GameData.weapon_drawn or first_person:
		yaw=lerp_angle(yaw,course,1.-exp(-20.*dt))
	elif wish:
		yaw=lerp_angle(yaw,atan2(-wish.x,-wish.z),1.-exp(-16.*dt))
	if swim.active:
		velocity.y=clampf((world.water_y-swim.DRAFT-position.y)*8.62,-1.641,4.2)
		_climb_step(movement*dt)
	elif jump_buffer>0. and ground_time>0. and crouch<.116:
		velocity.y=6.73
		jump_buffer=.0
		ground_time=.0
		_plant_foot(-15.)
	elif not is_on_floor():
		velocity.y-=20.87*dt
	else:
		velocity.y=-1.6
		_climb_step(movement*dt)
	jump_buffer=maxf(.0,jump_buffer-dt)
	var falling:=velocity.y
	move_and_slide()
	if position.y<world.height_at(position.x,position.z)-.914 and not WorldBuilder.Mine.on_level(position):
		if last_grounded!=Vector3.INF:
			position=last_grounded+Vector3.UP*.082
			velocity=Vector3.ZERO
			stride=Vector3.ZERO
			eye_height=position.y+1.632
		else:
			leave_vehicle(combat.tank,cam_yaw)
	elif is_on_floor():
		last_grounded=position
	if is_on_floor() and falling< -3.56 and not swim.active:
		land=clampf(-falling/9.,.0,1.)
		_plant_foot(-12.+land*4.)
		feet.reset()
	land=move_toward(land,.0,dt*4.7)
	air=move_toward(air,float(not is_on_floor() and not swim.active),dt*6.7)
	speed=Vector2(get_real_velocity().x,get_real_velocity().z).length()
	run_fraction=lerpf(run_fraction,float(sprint and speed>4.2),1.-exp(-12.*dt))
	model_root.rotation.y=yaw
	reverse=(GameData.weapon_drawn or first_person) and move_in.y>.01
	var run_angle:=atan2(-move_in.x,-move_in.y if move_in.y!=0. else .0001)
	strafe=clampf(wrapf(run_angle+(PI if reverse else .0),-PI,PI),-1.26,1.26) if wish else .0
	sway=lerpf(sway,-move_in.x*.067*float(GameData.weapon_drawn),1.-exp(-9.*dt))
	if swim.active:
		swim.stroke(self,dt,sprint)
	else:
		feet.sample(self,dt,sprint)
		if feet.blend<1.:_foot_contact(dt)
	ads_t=lerpf(ads_t,float(aiming),1.-exp(-16.7*dt))
	focus=lerpf(focus,float(aim_button and not GameData.weapon_drawn),1.-exp(-16.7*dt))
	_camera(dt,right)
	weapon.step(dt,sprint and speed>3.3)
	if swim.active:_play_clip("Idle_Loop")
	elif speed>5.8:_play_clip("Sprint_Loop")
	elif speed>.5:_play_clip("Jog_Fwd_Loop" if speed>2.6 else "Walk_Loop")
	elif GameData.weapon_drawn and weapon.drawn>.46:_play_clip("Pistol_Idle_Loop")
	else:_play_clip("Idle_Loop")

func view_angle(inside:bool,with_motion:=true)->float:
	var bonus:float=(7.*run_fraction+speed*.39)*GameData.prefs.values.motion*.01 if with_motion else .0
	var wide:float=GameData.prefs.values.foot_fov+bonus
	var field:=lerpf(wide,40. if inside else 38.,ads_t)-focus*.224*wide
	return lerpf(field,74.,ladder.amount()) if inside and ladder.active else field

func _camera(dt:float,right:Vector3,cabin:=false)->void:
	var inside:=cabin or first_person
	shoulder_blend=lerpf(shoulder_blend,shoulder,1.-exp(-11.*dt))
	var offset:=right*shoulder_blend*lerpf(.423,.552,ads_t) if not inside else Vector3.ZERO
	var target:=position.y+1.632-.494*crouch
	if swim.blend>.0:
		var rise:=swim.pull()*.071*float(GameData.prefs.values.motion)*.01
		target=lerpf(target,world.water_y+model_root.position.y+(.227+rise if inside else .576+rise),swim.blend)
	if ladder.active:
		target-=ladder.amount()*(.163 if inside else .276)
		if not inside:offset*=.51
	if vault.active:target-=(1.008 if inside else .718)*vault.fold()
	eye_height=lerpf(clampf(eye_height,target-.268,target+.268),target,1.-exp(-20.*dt))
	var motion:=float(GameData.prefs.values.motion)*.01
	var sway_size:=smoothstep(.34,5.8,speed)*(1.-ads_t*.78)*(1.-air)*motion*(1.-swim.blend)
	var eye:=Vector3(position.x,eye_height-land*.094*motion,position.z)
	if inside:
		# Lean over the belt when looking down. The same wall probe as the
		# shoulder camera keeps the near plane out of shelves and door frames.
		if not cabin:
			var reach:=.241+smoothstep(.43,1.274,-cam_pitch)*(.141+crouch*.063)
			if swim.blend>.0:reach=lerpf(reach,.31+.231*swim.drive,swim.blend)
			if ladder.active:reach=lerpf(reach,.103+.108*smoothstep(.328,.981,-cam_pitch),ladder.amount())
			if vault.active:
				# The eyes stay behind the wrists until the palms bear weight.
				# Lean forward as the shoulders clear the cap, not on take-off.
				var lean:=smoothstep(.307,.581,vault.phase)
				var over:=lerpf(.208,.465+.12*smoothstep(.762,1.37,-cam_pitch),lean)
				reach=lerpf(reach,over,vault.fold())
			offset+=Vector3(-sin(yaw),.0,-cos(yaw))*reach
		eye+=right*.016*sin(gait)*sway_size
		eye.y+=.013*cos(gait*2.)*sway_size
	var at_water:=(swim.depth>.0 or ladder.active) and not cabin
	if at_water:
		eye.y=maxf(eye.y,world.water.surface_at(eye+offset)+.165)
	cam_pivot.position=eye+offset
	var pitch:=cam_pitch+weapon.recoil_pitch-.024*land*motion
	if vault.active and inside:
		var glance:=.137+.073*smoothstep(.216,.58,-cam_pitch)
		pitch-=glance*motion*vault.fold()*(1.-smoothstep(.787,1.332,-cam_pitch))
	var length_m:=.017 if inside else lerpf(cam_dist,1.405,ads_t)-.136*cam_dist*focus
	if not inside and at_water:
		# Collapse the boom gradually for a view up from the water, without
		# popping behind the back faces of the surface at the near plane.
		var behind:=Vector3(sin(cam_yaw),.0,cos(cam_yaw))
		for f in [.333,.667,1.]:
			var arm:float=length_m*f
			var sample_at:=cam_pivot.position+behind*arm*cos(pitch)
			var margin:=cam_pivot.position.y-world.water.surface_at(sample_at)-.142
			if margin<sin(pitch)*arm:
				if pitch>.016:length_m=clampf(margin/sin(pitch),.017,length_m)
				else:cam_pivot.position.y+=sin(pitch)*arm-margin
	cam_pivot.rotation=Vector3(pitch,cam_yaw,.0055*sin(gait)*sway_size)
	camera.fov=view_angle(inside)
	camera.frame(length_m,dt,eye)
	set_close_view(inside or camera.position.z<(.753 if close_view() else .638))
	if inside and (eye.distance_to(camera.global_position)<(.076 if ladder.active else .172) or absf(angle_difference(cam_yaw,yaw))>1.119):
		jacket.hide()
		collar.hide()
	if torch.visible:
		# Keep the emitter near the headband, inside the movement capsule. A
		# shoulder swap or a wall behind the camera cannot shine through cover.
		var f:=cam_pivot.global_basis
		var tip:=eye+f*Vector3(.133*shoulder_blend,.078,-.238)
		var probe:=PhysicsRayQueryParameters3D.create(eye,tip-f.z*6.,11|16)
		var hit:=get_world_3d().direct_space_state.intersect_ray(probe)
		var reach:=eye.distance_to(hit.position) if hit else 6.
		torch.global_position=eye.lerp(tip,smoothstep(.112,.361,reach))
		torch.global_basis=f*Basis.from_euler(Vector3(-.017+.007*sin(gait*2.)*sway_size,.014*shoulder_blend,0.))
		var energy:=lerpf(1.266,15.674,smoothstep(.15,3.724,reach))
		torch.light_energy=lerpf(torch.light_energy,energy,1.-exp(-12.*dt))

func _play_clip(clip:String)->void:
	if not anim_player or not anim_player.has_animation(clip):return
	var motion:=clip in ["Walk_Loop","Jog_Fwd_Loop","Sprint_Loop"]
	var pace:=1.
	var synced:=motion and feet.blend>.0 and not boarding.active and not (bike and bike.occupied)
	if synced:
		pace=anim_player.get_animation(clip).length*speed/(2.*feet.span)*(-1. if reverse else 1.)
	elif motion:
		pace=clampf(speed/4.03,.57,1.53)*(-1. if reverse else 1.)
	anim_player.speed_scale=pace
	if current_clip!=clip:
		current_clip=clip
		anim_player.play(clip,.156)
		if synced:anim_player.seek(anim_player.current_animation_length*feet.clip_position(clip,reverse))
