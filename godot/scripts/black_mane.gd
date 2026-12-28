extends CharacterBody3D

## The steel mill's tractor. The gun, hull and running gear have separate
## pivots. Only exposed side plates and rear tanks lack the plough's armour.
const Tracks:=preload("res://scripts/tracked_drive.gd")
const Scout:=preload("res://scripts/scout.gd")
const LOWER:=AABB(Vector3(-2.089,.166,-3.17),Vector3(4.178,1.462,6.395))
const DECK:=AABB(Vector3(-1.615,1.59,-2.758),Vector3(3.23,.471,5.843))
const BLADE:=AABB(Vector3(-1.967,.173,-3.864),Vector3(3.934,1.227,.725))
const BUSTLE:=AABB(Vector3(-1.512,.074,1.26),Vector3(3.024,1.163,.814))
const CHEEKS:=AABB(Vector3(-1.693,.031,-1.762),Vector3(3.386,1.077,3.149))
const CUPOLA:=AABB(Vector3(-1.021,1.098,-.782),Vector3(2.142,.458,1.611))
const TANKS:=AABB(Vector3(-1.756,.982,3.142),Vector3(3.512,.893,.734))
const HOME:=Vector3(1.643,.015,-13.445)
const TRUNNION:=Vector3(0,.577,-1.866)
const INITIAL:=PI-.084
var tracks:Tracks
var hull:Node3D
var turret:Node3D
var cradle:=Node3D.new()
var barrel:MeshInstance3D
var coax:Array[MeshInstance3D]=[]
var barrel_length:float
var materials:={}
var lamp:=OmniLight3D.new()
var flash:=OmniLight3D.new()
var smoke:GPUParticles3D
var stacks:Array[GPUParticles3D]=[]
var rumble:=AudioStreamPlayer3D.new()
var yard:WorldBuilder.Fort
var encounter:Dictionary={}

func setup(world:WorldBuilder)->void:
	name="BlackMane"
	yard=world.fort
	position=yard.to_global(HOME)
	rotation.y=INITIAL
	collision_layer=8
	collision_mask=1|2|4|16|Courier.LAYER
	floor_snap_length=.18
	var base:=CollisionShape3D.new()
	var block:=BoxShape3D.new()
	block.size=Vector3(4.159,2.029,6.978)
	base.shape=block
	base.position=Vector3(0,1.0145,0)
	add_child(base)
	var upper:=CollisionShape3D.new()
	var cap:=CylinderShape3D.new()
	cap.radius=1.78
	cap.height=1.262
	upper.position=Vector3(0,2.564,-.27)
	upper.shape=cap
	add_child(upper)
	hull=(load("res://assets/mane.glb") as PackedScene).instantiate()
	add_child(hull)
	for part:MeshInstance3D in hull.get_children():
		var mesh:=part.mesh.duplicate() as Mesh
		part.mesh=mesh
		for i in mesh.get_surface_count():
			var src:=mesh.surface_get_material(i) as StandardMaterial3D
			var key:=src.resource_name
			if not materials.has(key):
				var surface:=Scout.steel(key,src.albedo_color)
				surface.set_shader_parameter("weathered",key in ["oxide","markings","stripes"])
				surface.set_shader_parameter("road_dirt",.088 if key=="paint" else .154)
				if key in ["paint","iron"]:
					surface.set_shader_parameter("gunmetal",true)
					surface.set_shader_parameter("enamel",false)
					surface.set_shader_parameter("metal",.624 if key=="paint" else .735)
				if key=="lamp":surface.set_shader_parameter("glow",2.166)
				if key=="signal":
					surface.set_shader_parameter("glass",true)
					surface.set_shader_parameter("glow",1.46)
				materials[key]=surface
			mesh.surface_set_material(i,materials[key])
	tracks=Tracks.new(hull,5.61,1.659,.502,.455,.087,84,7)
	turret=hull.get_node("Turret")
	turret.position=Vector3(0,2.115,-.27)
	turret.add_child(cradle)
	cradle.position=TRUNNION
	barrel=hull.get_node("Main")
	barrel.reparent(cradle,false)
	barrel_length=-barrel.mesh.get_aabb().position.z+.058
	var first:=hull.get_node("Auto") as MeshInstance3D
	first.reparent(turret,false)
	var second:=MeshInstance3D.new()
	turret.add_child(second)
	second.mesh=first.mesh
	first.position=Vector3(-1.19,.437,-1.773)
	second.position=Vector3(1.19,.437,-1.773)
	coax.assign([first,second])
	for part in [turret,barrel,first,second]:part.set_instance_shader_parameter("raised",2.115)
	turret.add_child(lamp)
	lamp.position=Vector3(-.632,1.297,-.948)
	lamp.light_color=Color("#ff3a12")
	lamp.light_energy=.0
	lamp.omni_range=5.63
	add_child(flash)
	flash.light_color=Color("#ffbc55")
	flash.omni_range=9.179
	flash.light_energy=.0
	add_child(rumble)
	rumble.max_distance=76.
	rumble.unit_size=13.
	rumble.volume_db=-34.
	rumble.stream=load("res://assets/ambience/under_load.ogg")
	smoke=world.air._plume(Vector3.ZERO,2.239,3.717,1.177,Color("#423b38"),.637,false,false)
	smoke.reparent(hull,false)
	smoke.position=Vector3(.277,2.18,2.127)
	for s in [-1,1]:
		var exhaust:=world.air._plume(Vector3.ZERO,.578,1.392,1.896,Color("#6c6252"),.286,false,false)
		exhaust.reparent(hull,false)
		exhaust.position=Vector3(s*1.724,3.159,2.662)
		stacks.append(exhaust)
	weather(world)

func weather(world:WorldBuilder)->void:
	for mat in materials.values():
		mat.set_shader_parameter("wetness",world.terrain_mat.get_shader_parameter("wetness"))

func intersect(a:Vector3,b:Vector3)->Vector3:
	var impact:=Vector3.INF
	var p:=hull.to_local(a)
	var q:=hull.to_local(b)
	for bounds:AABB in [LOWER,DECK,BLADE,TANKS]:
		var hit=bounds.intersects_segment(p,q)
		if hit!=null and a.distance_squared_to(impact)>p.distance_squared_to(hit):impact=hull.to_global(hit)
	p=turret.to_local(a)
	q=turret.to_local(b)
	for bounds:AABB in [CHEEKS,CUPOLA,BUSTLE]:
		var hit=bounds.intersects_segment(p,q)
		if hit!=null and a.distance_squared_to(impact)>p.distance_squared_to(hit):impact=turret.to_global(hit)
	return impact

func armour(at:Vector3)->float:
	var p:=hull.to_local(at)
	if TANKS.grow(.015).has_point(p):return 1.81
	if p.z>2.98:return 1.375
	if p.z< -3.125:return .47
	if p.y>2.11:
		var q:=turret.to_local(at)
		if q.z< -1.519:return .812
		if q.y>1.094:return 1.24
	return 1.


const PATROL:=[Vector2(-5.74,-10.212),Vector2(-2.611,3.573),Vector2(2.013,13.838),
	Vector2(3.173,-1.121),Vector2(5.68,-15.911),Vector2(-1.576,-18.812)]
const SPEED:=57.8
const WARNING:=1.63
const COMMIT:=.667
var station:=0
var speed:=.0
var hesitation:=.0
var kick:=.0
var warning:=.0
var rounds:=0
var automatic:=false
var overdrive:=false
var repair_used:=false
var repairing:=.0
var active:=false

func _lamp(value:float)->void:
	lamp.light_energy=value
	materials.signal.set_shader_parameter("glow",1.113+value*.823)

func _engine(on:bool)->void:
	if active==on:return
	active=on
	for exhaust in stacks:exhaust.emitting=on
	if on and AudioServer.get_driver_name()!="Dummy":
		rumble.play()
	else:
		rumble.stop()

func record()->Dictionary:
	var at:=yard.to_local(position)
	return {"x":at.x,"z":at.z,"yaw":rotation.y,"turret":turret.rotation.y,
		"hp":encounter.get("hp",0),"repair_used":repair_used,"repairing":repairing}

func restore(state:Dictionary)->void:
	position=yard.to_global(Vector3(state.x,HOME.y,state.z))
	rotation.y=state.yaw
	turret.rotation.y=state.turret
	repair_used=state.repair_used
	if encounter.is_empty():return
	encounter.hp=state.hp
	repairing=state.repairing
	smoke.emitting=repairing>0.
	overdrive=encounter.hp*2<encounter.mhp
	# Reload at rest and telegraph the next shot again.

func collapse(saved:bool)->void:
	_engine(false)
	repairing=.0
	collision_layer=1
	var duration:=1.367
	turret.rotation.y+=.186
	if saved:
		cradle.rotation.x=-.316
		hull.position.y=-.235
		hull.rotation.z=.071
	else:
		var settle:=create_tween().set_parallel(true)
		settle.tween_property(cradle,"rotation:x",-.316,duration).set_trans(Tween.TRANS_BOUNCE).set_ease(Tween.EASE_OUT)
		settle.tween_property(hull,"position:y",-.235,duration*.691)
		settle.tween_property(hull,"rotation:z",.071,duration*.67)
	barrel.position.z=.544
	flash.light_energy=.0
	lamp.light_energy=.0
	for mat:ShaderMaterial in materials.values():
		mat.set_shader_parameter("glow",.0)
		var tint:Color=mat.get_shader_parameter("base")
		mat.set_shader_parameter("base",tint.darkened(.481))
		mat.set_shader_parameter("road_dirt",.729)
	smoke.emitting=not saved

func _drive(dt:float,pace:float)->void:
	var here:=yard.to_local(position)
	var point:Vector2=PATROL[station]
	var offset:=point-Vector2(here.x,here.z)
	if offset.length()<1.186 or hesitation>1.3:
		station=(station+1)%PATROL.size()
		hesitation=.0
		offset=PATROL[station]-Vector2(here.x,here.z)
	var bearing:=atan2(-offset.x,-offset.y)
	var before:=rotation.y
	var backwards:=absf(angle_difference(before,bearing))>1.819
	if backwards:bearing+=PI
	var steer:=1.221 if overdrive else .853
	var turn:=.0 if warning>0. or repairing>0. else clampf(angle_difference(before,bearing),-dt*steer,dt*steer)
	rotation.y=before+turn
	var misaligned:=absf(angle_difference(rotation.y,bearing))
	var goal:=pace*(1.-smoothstep(.49,1.383,misaligned))*(-.78 if backwards else 1.)
	if warning>0. or repairing>0. or rounds>0:goal=.0
	speed=move_toward(speed,goal,dt*(9.41 if absf(goal)<absf(speed) else 3.417))
	var old:=position
	var front:=-basis.z
	velocity=front*speed+Vector3.DOWN*1.9
	move_and_slide()
	var advanced:=(position-old).dot(front)
	if absf(advanced)<absf(speed*dt)*.37 and absf(speed)>1.281:
		hesitation+=dt
	else:
		hesitation=maxf(.0,hesitation-dt*.43)
	if absf(advanced)+absf(turn)>1e-5:tracks.advance(advanced,turn)
	rumble.volume_db=lerpf(-10.,-1.5,clampf(absf(speed)*.113,.0,1.))
	rumble.pitch_scale=.713+.049*absf(speed)+(.156 if overdrive else .0)

func _fire_pair(target:Vector3,e:Dictionary,combat:Node)->void:
	for gun in coax:
		var from:Vector3=gun.to_global(Vector3(0,0,-1.717))
		var aim:=from.direction_to(target)
		if -gun.global_basis.z.dot(aim)<.929:continue
		if _blocked(turret.global_position+Vector3.UP*.399,from) or _blocked(from,target):continue
		combat.spawn_bullet(from,aim*74.,roundi(e.cfg.atk*(.178 if overdrive else .133)),false)
		SoundEngine.play_at("mg",from,-7.)
		gun.position.z+=.13
		flash.global_position=from
		flash.light_energy=4.35

func _blocked(a:Vector3,b:Vector3)->bool:
	var q:=PhysicsRayQueryParameters3D.create(a,b,1 if GameData.in_tank else 3)
	return not get_world_3d().direct_space_state.intersect_ray(q).is_empty()

func step(e:Dictionary,dt:float,target:Vector3,combat:Node)->void:
	if not GameData.flags.has("breach"):return
	var dist:=position.distance_to(target)
	var at:=yard.to_local(target)
	if dist>82. or absf(at.x)>36.2 or at.z< -39.:
		if active:
			warning=.0
			rounds=0
			speed=.0
			_engine(false)
			_lamp(.0)
			flash.light_energy=.0
			e.cd=2.5
		return
	_engine(true)
	var hp:=float(e.hp)/float(e.mhp)
	if not overdrive and hp<.5:
		overdrive=true
		e.cd=maxf(e.cd,1.68)
		warning=.0
		rounds=0
		GameData.toast("黑鬃的引擎开始过载，留意两侧机炮。")
	if not repair_used and hp<.3:
		repair_used=true
		repairing=2.361
		warning=.0
		rounds=0
		smoke.emitting=true
		GameData.toast("黑鬃在抢修。击中车尾油箱可以打断。")
	_drive(dt,float(e.cfg.speed)*(1.185 if overdrive else .718))
	flash.light_energy=move_toward(flash.light_energy,.0,dt*136.)
	kick=move_toward(kick,.0,dt*.837)
	barrel.position.z=kick
	for gun in coax:gun.position.z=move_toward(gun.position.z,-1.773,dt*.765)
	if repairing>0:
		repairing=maxf(.0,repairing-dt)
		_lamp(.0)
		if repairing<=.0:
			e.hp=mini(e.mhp,e.hp+300)
			e.cd=1.481
			smoke.emitting=false
			GameData.toast("黑鬃完成了应急修复，装甲恢复 300。")
		return
	var origin:=turret.global_position+Vector3.UP*.577
	var delta:=target-origin
	var bearing:=atan2(-delta.x,-delta.z)
	var clear:=not _blocked(origin,target)
	var angular:=1.177 if overdrive else .823
	var frozen:=warning>.0 and warning<COMMIT and not automatic
	if not frozen:
		turret.global_rotation.y=rotate_toward(turret.global_rotation.y,bearing,dt*angular)
	var aim:=target-cradle.global_position
	var horizontal:=Vector2(aim.x,aim.z).length()
	var rise:=aim.y
	for i in 3:
		var flight:=maxf(.0,Vector2(horizontal,rise).length()-barrel_length)/SPEED
		rise=aim.y+.5*combat.GRAVITY*flight*flight
	var pitch:=atan2(rise,horizontal)
	if not frozen:cradle.rotation.x=rotate_toward(cradle.rotation.x,clampf(pitch,-.211,.488),dt*.941)
	for gun in coax:
		var local:=turret.to_local(target)-gun.position
		gun.rotation.y=rotate_toward(gun.rotation.y,clampf(atan2(-local.x,-local.z),-.293,.293),dt*1.853)
		gun.rotation.x=rotate_toward(gun.rotation.x,clampf(atan2(local.y,local.length()),-.269,.497),dt*1.267)
	e.cd-=dt
	if rounds>0:
		if e.cd<=0:
			if clear:_fire_pair(target,e,combat)
			rounds-=1
			e.cd=.282 if rounds else (1.412 if overdrive else 2.263)
			if not rounds:automatic=false
		return
	var bore:=-cradle.global_basis.z
	var muzzle:=cradle.global_position+bore*barrel_length
	var blocked:=_blocked(origin,muzzle)
	if not clear or dist<5.631 or (not automatic and blocked):
		warning=.0
		_lamp(.0)
		e.cd=maxf(e.cd,.253)
		return
	if e.cd>0.:return
	if warning<=.0:
		if absf(angle_difference(turret.global_rotation.y,bearing))>.091:return
		if dist<10.11:automatic=true
		if not automatic and absf(pitch-cradle.rotation.x)>.049:return
		SoundEngine.play_at("rangefinder",origin,-6.7)
		warning=.84 if automatic else WARNING
	warning=maxf(.0,warning-dt)
	_lamp(6.417+5.661*sin(warning*29.))
	if warning>0:return
	_lamp(.0)
	if automatic:
		rounds=2
		e.cd=.0
	else:
		flash.global_position=muzzle
		flash.light_energy=16.87
		SoundEngine.play_at("cannon",muzzle,.0,.079)
		combat.spawn_shell(muzzle,bore*SPEED,roundi(float(e.cfg.atk)*(1.3 if overdrive else 1.)),6.,false)
		kick=.691
		e.cd=1.694 if overdrive else 2.476
		automatic=true

