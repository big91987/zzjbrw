extends Node3D
class_name CombatSystem

## 实时战斗系统：炮弹弹道 / 机枪曳光弹 / S-E 追踪导弹 / 爆炸光效与冲击波 / 荒野敌人和三张通缉令

const GRAVITY := 13.5
const PassTurret:=preload("res://scripts/pass_turret.gd")
const BlackMane:=preload("res://scripts/black_mane.gd")
var mane:BlackMane
const SandShark:=preload("res://scripts/sand_shark.gd")

var world: WorldBuilder
var tank: TankController
var foot: FootController

var projectiles: Array = []
var effects:=preload("res://scripts/combat_effects.gd").new()
var enemies: Array = []
signal hit_confirmed(dead: bool)
signal hurt(from_player_to_threat:Vector3)
signal near_miss(offset:Vector3,amount:float)

var _last_puff:=-1
var _mat_shell: StandardMaterial3D
var _mat_bullet: StandardMaterial3D
var _mat_missile: StandardMaterial3D
var _mat_enemy_shot: StandardMaterial3D
var _patrol_materials := {}
var _weather:=-1

func setup(w: WorldBuilder, t: TankController, f: FootController) -> void:
	world = w
	tank = t
	foot = f
	add_child(effects)
	effects.setup(world)
	_init_materials()
	_spawn_world_enemies()

func _init_materials() -> void:
	_mat_shell = StandardMaterial3D.new()
	_mat_shell.albedo_color = Color("#ffcf68")
	_mat_shell.emission_enabled = true
	_mat_shell.emission = Color("#ffae33")
	_mat_shell.emission_energy_multiplier = 6.0

	_mat_bullet = StandardMaterial3D.new()
	_mat_bullet.albedo_color = Color("#fff0a0")
	_mat_bullet.emission_enabled = true
	_mat_bullet.emission = Color("#ffe066")
	_mat_bullet.emission_energy_multiplier = 5.0

	_mat_missile = StandardMaterial3D.new()
	_mat_missile.albedo_color = Color("#ff7030")
	_mat_missile.emission_enabled = true
	_mat_missile.emission = Color("#ff5020")
	_mat_missile.emission_energy_multiplier = 5.5

	_mat_enemy_shot = StandardMaterial3D.new()
	_mat_enemy_shot.albedo_color = Color("#ff3040")
	_mat_enemy_shot.emission_enabled = true
	_mat_enemy_shot.emission = Color("#ff2233")
	_mat_enemy_shot.emission_energy_multiplier = 6.5

func _spawn_world_enemies() -> void:
	# 沿公路与荒野散布巡逻敌群
	var spawns := [
		["ant", Vector2(-72.0, 42.0)],
		["ant", Vector2(-64.0, 48.0)],
		["drone", Vector2(-27.0, -55.0)],
		["drone", Vector2(48.0, -12.0)],
		["ant", Vector2(-65.0, -45.0)],
		["cannon", GameData.POI["pass"]["pos"]], # 东山口赏金首：巨炮！
	]
	for s in spawns:
		if not GameData.flags.get("boss_"+s[0],false):
			_spawn_enemy(s[0], s[1])
	if not GameData.flags.get("boss_shark",false):
		var shark:=SandShark.new()
		shark.position=Vector3(SandShark.CENTRE.x,0,SandShark.CENTRE.y)
		add_child(shark)
		shark.setup(world)
		var cfg:=GameData.ENEMIES.shark as Dictionary
		enemies.append({"kind":"shark","cfg":cfg,"node":shark,"home_position":shark.position,"hp":cfg.hp,"mhp":cfg.hp,"alive":true,"alert":0.})
	mane=BlackMane.new()
	add_child(mane)
	mane.setup(world)
	if GameData.flags.has("boss_mane"):
		mane.collapse(true)
	else:
		var cfg:=GameData.ENEMIES.mane as Dictionary
		mane.encounter={"kind":"mane","cfg":cfg,"node":mane,"home_position":mane.position,
			"hp":cfg.hp,"mhp":cfg.hp,"alive":true,"alert":.0,"turret":mane.turret,"cd":3.25}
		enemies.append(mane.encounter)
	_motor_patrol(GameData.roads[0].slice(-3),34.,17.,.51)
	_motor_patrol(GameData.roads[1],16.,43.5,.68)

func _spawn_enemy(kind: String, pos2: Vector2) -> void:
	var cfg: Dictionary = GameData.ENEMIES[kind]
	var root := Node3D.new()
	var fly_h: float = float(cfg.get("fly", 0.0))
	var y: float = world.height_at(pos2.x, pos2.y) + fly_h
	root.position = Vector3(pos2.x, y, pos2.y)
	add_child(root)

	var asset: PackedScene = load("res://assets/%s.glb"%kind)
	var model := asset.instantiate() as Node3D
	root.add_child(model)
	var turret_node: Node3D = null
	var moving:Array[Node3D]=[]
	var jaws:Array[Node3D]=[]
	for part in model.get_children():
		if part.name.begins_with("Limb") or part.name.begins_with("Rotor") or part.name.begins_with("Tyre"):
			moving.append(part)
		if part.name.begins_with("Jaw"): jaws.append(part)
		if String(part.name).begins_with("Turret"):
			turret_node = part
			part.position.y = 2.83 if cfg.boss else 1.87
		for i in part.mesh.get_surface_count():
			var src: StandardMaterial3D = part.mesh.surface_get_material(i)
			var key := src.resource_name
			if key=="slab":
				part.set_surface_override_material(i,world._finishes.slab)
				continue
			if kind=="ant" and not _patrol_materials.has(key):
				var carapace:=ShaderMaterial.new()
				carapace.shader=preload("res://shaders/chitin.gdshader")
				carapace.set_shader_parameter("base",src.albedo_color)
				carapace.set_shader_parameter("ivory",key=="horn")
				carapace.set_shader_parameter("facets",key in ["eye","amber"])
				carapace.set_shader_parameter("skin",load("res://assets/textures/leather_red_02/albedo.jpg"))
				carapace.set_shader_parameter("ridges",load("res://assets/textures/leather_red_02/roughness.jpg"))
				carapace.set_shader_parameter("flecks",load("res://assets/textures/pine_bark/roughness.jpg"))
				_patrol_materials[key]=carapace
			if not _patrol_materials.has(key):
				var mat:=preload("res://scripts/scout.gd").steel(key,src.albedo_color)
				if key in ["light","lamp"]:
					mat.set_shader_parameter("glass",true)
					mat.set_shader_parameter("glow",3.81)
				if key in ["stripe","ochre"]:
					mat.set_shader_parameter("enamel",true)
				mat.set_shader_parameter("weathered",true)
				_patrol_materials[key] = mat
			part.set_surface_override_material(i,_patrol_materials[key])
		part.set_instance_shader_parameter("raised",.297 if part.name=="Base" else 1.613)
	var gunner:PassTurret
	if kind=="cannon":
		gunner=PassTurret.new()
		gunner.setup(model)
		var body := StaticBody3D.new()
		body.collision_layer = 8
		root.add_child(body)
		world._add_cylinder_collider(body,Vector3.UP*1.4,5.24,2.86)
	enemies.append({
		"kind": kind,
		"cfg": cfg,
		"node": root,
		"turret": turret_node,
		"gunner":gunner,
		"hp": cfg["hp"],
		"mhp": cfg["hp"],
		"home_position": root.position,
		"moving_parts":moving,
		"jaws":jaws,
		"phase":0.,
		"alert":0.,
		"cd": randf_range(1.2, 2.6),
		"alive": true,
	})

func spawn_shell(origin: Vector3, vel: Vector3, dmg: int, splash: float, from_player: bool, iron:=false) -> void:
	var mi := MeshInstance3D.new()
	var cap := CapsuleMesh.new()
	cap.radius = 0.082 if from_player else 0.143
	cap.height = 0.85 if from_player else 1.25
	effects.tracer_round(origin,vel.normalized(),true)
	mi.mesh = cap
	mi.material_override = _mat_shell if from_player else _mat_enemy_shot
	mi.position = origin
	add_child(mi)
	mi.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_orient(mi,vel)
	projectiles.append({
		"node": mi,
		"vel": vel,
		"dmg": dmg,
		"splash": splash,
		"from_player": from_player,
		"gravity": GRAVITY,
		"iron":iron,
		"homing": false,
		"life": 4.2,
		"is_shell": true,
	})

func spawn_bullet(origin: Vector3, vel: Vector3, dmg: int, from_player: bool) -> void:
	var mi := MeshInstance3D.new()
	var cap := CapsuleMesh.new()
	cap.radius = 0.019
	cap.height = 0.72
	if _last_puff!=Engine.get_physics_frames():
		_last_puff=Engine.get_physics_frames()
		effects.tracer_round(origin,vel.normalized(),false)
	mi.mesh = cap
	mi.material_override = _mat_bullet if from_player else _mat_enemy_shot
	mi.position = origin
	add_child(mi)
	mi.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_orient(mi,vel)
	projectiles.append({
		"node": mi,
		"vel": vel,
		"dmg": dmg,
		"splash": 0.0,
		"from_player": from_player,
		"gravity": 1.5,
		"homing": false,
		"life": 1.8,
		"is_shell": false,
	})

func spawn_missile(origin: Vector3, vel: Vector3, dmg: int, splash: float) -> void:
	var mi := MeshInstance3D.new()
	var cap := CapsuleMesh.new()
	cap.radius = 0.11
	cap.height = 0.95
	var trail:=effects.rocket_trail()
	trail.position=origin
	mi.mesh = cap
	mi.material_override = _mat_missile
	mi.position = origin
	add_child(mi)
	mi.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_orient(mi,vel)
	projectiles.append({
		"node": mi,
		"vel": vel,
		"dmg": dmg,
		"splash": splash,
		"from_player": true,
		"gravity": 0.0,
		"homing": true,
		"trail":trail,
		"life": 5.0,
		"is_shell": true,
	})

func _orient(node:MeshInstance3D,velocity:Vector3)->void:
	var direction:=velocity.normalized()
	if direction.is_zero_approx():return
	node.look_at(node.position+direction,Vector3.RIGHT if absf(direction.y)>.996 else Vector3.UP)
	node.rotate_object_local(Vector3.RIGHT,PI*.5)

func step_combat(dt: float) -> void:
	if _weather!=GameData.weather_index:
		_weather=GameData.weather_index
		mane.weather(world)
		for mat in _patrol_materials.values():
			mat.set_shader_parameter("wetness",world.terrain_mat.get_shader_parameter("wetness"))
	var player_pos:Vector3=tank.position+Vector3.UP*1.2 if GameData.in_tank else foot.position+Vector3.UP*foot.capsule.shape.height*.56
	if not GameData.in_tank and foot.capsule.disabled:
		player_pos=foot.model_root.global_position+Vector3.UP*(1.121 if foot.bike.occupied else .953)
	elif not GameData.in_tank and foot.swim.active:
		# Aim at the exposed head and shoulders. A round that crosses
		# the surface before reaching them is stopped by the water.
		player_pos=foot.model_root.global_position+Vector3.UP*1.457-foot.model_root.global_basis.z*(.111+.328*foot.swim.drive)
	_step_enemies(dt, player_pos)
	_step_projectiles(dt, player_pos)
	effects.advance(dt)

# Lookouts use the highway itself, with turning points outside occupied towns.
func _motor_patrol(path:PackedVector2Array, guard_start:float, guard_end:float, fraction:float)->void:
	var route:=Curve2D.new()
	for point in path:
		route.add_point(point)
	route.bake_interval=.5
	var limit:=route.get_baked_length()-guard_end
	assert(limit>guard_start)
	var along:=lerpf(guard_start,limit,fraction)
	_spawn_enemy("raider",route.sample_baked(along))
	var van:Dictionary=enemies.back()
	van.route=route
	van.along=along
	van.first=guard_start
	van.last=limit
	van.speed=0.
	van.outbound=fraction<.5
	van.ram_delay=0.
	var facing:=route.sample_baked(along+1)-route.sample_baked(along)
	van.node.rotation.y=atan2(-facing.x,-facing.y)
	var chassis:=StaticBody3D.new()
	chassis.collision_layer=16
	var col:=CollisionShape3D.new()
	var box:=BoxShape3D.new()
	box.size=Vector3(2.572,1.784,4.29)
	col.shape=box
	col.position.y=.953
	chassis.add_child(col)
	van.node.add_child(chassis)
	van.body=chassis

func _move_patrol(e:Dictionary,dt:float,player:Vector3,dist:float)->void:
	var road:Curve2D=e.route
	var node:Node3D=e.node
	var limit:float=e.last
	var sign_dir:=1. if e.outbound else -1.
	var gap:float=(limit-e.along) if e.outbound else (e.along-e.first)
	var desired:=sign_dir*minf(4.41,gap*1.65)
	if gap<.38:
		e.outbound=not e.outbound
	if dist<56.:
		var ahead:=clampf(road.get_closest_offset(Vector2(player.x,player.z)),e.first,limit)-float(e.along)
		desired=clampf(ahead,-e.cfg.speed,e.cfg.speed)*smoothstep(14.6,25.,dist)
	# A parked player vehicle remains an obstacle when the driver gets out.
	var side:float=(tank.position-node.position).dot(-node.basis.z)
	var give_way:=tank.position.distance_to(node.position)
	if desired*side>0.:
		desired*=smoothstep(5.8,12.,give_way)
	e.speed=move_toward(e.speed,desired,(6.2 if desired*e.speed>=0. else 10.4)*dt)
	var previous:float=e.along
	e.along=clampf(e.along+e.speed*dt,e.first,limit)
	var p:=road.sample_baked(e.along)
	var vector:=road.sample_baked(minf(e.along+2.,limit))-road.sample_baked(maxf(e.along-2.,0.))
	node.rotation.y=atan2(-vector.x,-vector.y)
	node.position=Vector3(p.x,world.height_at(p.x,p.y),p.y)
	var grade:=world.normal_at(p.x,p.y)
	var model:=node.get_child(0) as Node3D
	model.rotation.x=lerpf(model.rotation.x,grade.dot(node.basis.z),1.-exp(-9.*dt))
	model.rotation.z=lerpf(model.rotation.z,-grade.dot(node.basis.x),1.-exp(-9.*dt))
	for wheel in e.moving_parts:
		wheel.rotate_x((previous-e.along)/.508)
	e.ram_delay=maxf(0.,e.ram_delay-dt)
	if GameData.in_tank and give_way<7. and e.ram_delay<=0. and absf(tank.impact_speed)>5.:
		for i in tank.get_slide_collision_count():
			if tank.get_slide_collision(i).get_collider()==e.body:
				e.ram_delay=.854
				_damage_enemy(e,roundi(absf(tank.impact_speed)*14.))
				tank.add_shake(.194,.23)
				break

func _detect_player(e:Dictionary,dt:float,player:Vector3,dist:float)->bool:
	# Ground scouts sense tracks, footsteps and gunfire. Break pursuit behind cover.
	var radius:=18.5+foot.run_fraction*9.5-foot.crouch*7.3
	if GameData.in_tank:
		radius=28.+minf(absf(tank.speed)*.78,13.)
	if e.kind=="drone":
		radius+=14.5
	e.alert=maxf(0.,e.alert-dt)
	if dist>maxf(radius,48. if e.alert>0. else 0.):
		return e.alert>0. and dist<61.
	var eye:Vector3=e.node.position+Vector3.UP*.71
	var ray:=PhysicsRayQueryParameters3D.create(eye,player,1 if GameData.in_tank else 3)
	if not get_world_3d().direct_space_state.intersect_ray(ray):
		e.alert=3.8
	return e.alert>0.

func _advance_creature(e:Dictionary,dt:float,to:Vector3,dist:float,alert:bool)->void:
	var drone:bool=e.kind=="drone"
	var node:Node3D=e.node
	var visual:=node.get_child(0) as Node3D
	var response:=1.-exp(-11.*dt)
	if drone:
		e.phase+=dt*2.753
		visual.position.y=.109*sin(e.phase)
		visual.rotation.x=lerpf(visual.rotation.x,-.168 if alert and dist>10. else -.012,response)
		visual.rotation.z=.048*sin(e.phase*.673)
		for i in e.moving_parts.size():
			e.moving_parts[i].rotate_y((1. if i%2 else -1.)*dt*63.)
	else:
		var normal:=world.normal_at(node.position.x,node.position.z)
		visual.rotation.x=lerpf(visual.rotation.x,normal.dot(node.basis.z),response)
		visual.rotation.z=lerpf(visual.rotation.z,-normal.dot(node.basis.x),response)
		var strike:float=smoothstep(1.97,2.2,e.cd) if alert and dist<4. else 0.
		var gape:float=(.486 if alert else .096)*(1.-strike)
		visual.position.z=lerpf(visual.position.z,-strike*.395,response)
		for part in e.jaws:
			part.rotation.y=lerpf(part.rotation.y,-signf(part.position.x)*gape,1.-exp(-34.*dt))
	if not alert and node.position.distance_to(e.home_position)<.19: return
	var target:Vector3=to if alert else e.home_position
	var delta:=target-node.position
	delta.y=0.
	var stop:=.14 if not alert else (8.7 if drone else 2.454)
	if not drone and GameData.in_tank:
		if dist<3.47 and absf(tank.speed)>4.68:
			_damage_enemy(e,e.hp)
			return
		if alert: stop=2.981
	if delta.length()<stop: return
	var travel:=delta.normalized()
	var tip:Vector3=node.position+travel*(e.cfg.speed*dt)
	var ground:=world.height_at(tip.x,tip.z)
	if not drone and (ground<world.water_y+.06 or world.normal_at(tip.x,tip.z).y<.71):return
	var high:float=e.cfg.get("fly",0.)
	var origin:=node.position+Vector3.UP*(.0 if drone else .71)
	var reach:=2.131 if drone else 1.684
	var space:=get_world_3d().direct_space_state
	var probe:=PhysicsRayQueryParameters3D.create(origin,origin+travel*reach,9 if GameData.in_tank else 11)
	if space.intersect_ray(probe):
		if drone:
			if node.position.y-ground>16.:return
			probe.to=origin+Vector3.UP*1.47
			if not space.intersect_ray(probe):
				node.position.y+=dt*4.6
		return
	if drone:
		probe.from=tip+Vector3.UP*(node.position.y-tip.y+1.)
		probe.to=Vector3(tip.x,ground,tip.z)
		var roof:=space.intersect_ray(probe)
		if roof: ground=maxf(ground,roof.position.y-2.36)
		node.position=Vector3(tip.x,move_toward(node.position.y,ground+high,5.6*dt),tip.z)
	else:
		node.position=Vector3(tip.x,ground,tip.z)
		e.phase+=dt*14.1
		for i in e.moving_parts.size():
			var leg:Node3D=e.moving_parts[i]
			var phase:float=e.phase+PI*(i%2)
			leg.rotation.y=sin(phase)*.28*(1. if i>=3 else -1.)
			leg.rotation.z=maxf(0.,cos(phase))*.248*(1. if i>=3 else -1.)
		node.get_child(0).position.y=.048*sin(e.phase*2.)

func _step_enemies(dt: float, player_pos: Vector3) -> void:
	for e in enemies:
		if not e.alive: continue
		var node:Node3D=e.node
		if node is BlackMane:
			node.step(e,dt,player_pos,self)
			continue
		if node is SandShark:
			node.step(dt,player_pos,self)
			continue
		var to_p:=player_pos-node.position
		var dist:=to_p.length()
		if e.kind=="cannon":
			e.gunner.step(e,dt,player_pos,self)
			continue
		var in_range:=dist<56.
		if e.kind=="raider":
			_move_patrol(e,dt,player_pos,dist)
		elif e.kind in ["ant","drone"]:
			in_range=_detect_player(e,dt,player_pos,dist)
			_advance_creature(e,dt,player_pos,dist,in_range)
		if not e.alive:continue
		if not in_range:
			if e.kind=="raider":
				e.turret.rotation.y=rotate_toward(e.turret.rotation.y,0.,dt*1.6)
			else:
				var offset:Vector3=e.home_position-node.position
				if offset.length_squared()>.09:
					node.rotation.y=rotate_toward(node.rotation.y,atan2(-offset.x,-offset.z),dt*2.31)
			continue
		var yaw:=atan2(-to_p.x,-to_p.z)
		if e.turret:
			var local:Vector3=e.turret.get_parent().to_local(player_pos)-e.turret.position
			e.turret.rotation.y=rotate_toward(e.turret.rotation.y,atan2(-local.x,-local.z),dt*3.1)
			var incline:=atan2(local.y-.31,Vector2(local.x,local.z).length())
			e.turret.rotation.x=move_toward(e.turret.rotation.x,clampf(incline,-.116,.324),dt*1.68)
		else:
			node.rotation.y=rotate_toward(node.rotation.y,yaw,dt*4.52)
		e.cd-=dt
		if e.cd<=0.:
			e.cd=2.2
			_enemy_fire(e,player_pos)

func _enemy_fire(e: Dictionary, player_pos: Vector3) -> void:
	var mount: Node3D=e.node
	var origin:=mount.position+Vector3.UP*.784
	if e.kind=="raider":
		origin=e.turret.to_global(Vector3(0,.31,0))
	elif e.kind=="drone":
		origin=mount.get_child(0).to_global(Vector3(0,-.187,-.258))
	var offset:=player_pos-origin
	var clearance:=2.38 if e.kind=="raider" else .653
	# Check from the breech so a barrel protruding through cover cannot shoot through it.
	var blocked:=get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(origin,player_pos,1 if GameData.in_tank else 3))
	if blocked:
		e.cd=.21
		return
	if e.kind=="ant":
		if -mount.basis.z.dot(Vector3(offset.x,0,offset.z).normalized())<.867:
			e.cd=.055
			return
		if offset.length()<(3.63 if GameData.in_tank else 2.738):
			_damage_player(e.cfg.atk,-offset)
		else:
			e.cd=.176
		return
	if offset.length()<clearance+.58:
		e.cd=.24
		return
	var dir:=offset.normalized()
	if e.turret and -e.turret.global_basis.z.dot(Vector3(dir.x,0,dir.z).normalized())<.978:
		e.cd=.15
		return
	var start:=origin+dir*clearance
	if e.turret:
		start=e.turret.to_global(Vector3(0,.31,-2.381))
		dir=start.direction_to(player_pos)
	SoundEngine.play_at("mg",start,-5.)
	spawn_bullet(start,dir*48.,e.cfg.atk,false)

const ROTOR_SHAPES:=[Vector4(0,0,0,.763),Vector4(-1.148,.1,.817,.466),Vector4(1.148,.1,.817,.466),Vector4(-1.148,.1,-.817,.466),Vector4(1.148,.1,-.817,.466)]
const ANT_SHAPES:=[Vector4(0,.819,.981,.706),Vector4(0,.677,0,.525),Vector4(0,.782,-.757,.539)]

# Pivots differ: flight models use the rotor plane, vehicles use ground contact.
func aim_point(e:Dictionary)->Vector3:
	if e.kind=="mane":return e.node.turret.global_position+Vector3.UP*.264
	if e.kind=="drone":return e.node.get_child(0).global_position
	if e.kind=="ant":return e.node.get_child(0).to_global(Vector3(0,.774,0))
	return e.node.position+Vector3.UP*(2.3 if e.kind=="cannon" else (1.6 if e.kind=="shark" else 1.))

# Reticle, projectile and sight rays share the same terrain, cover and enemy volumes.
func trace(a: Vector3, b: Vector3, player_shot: bool, player_pos := Vector3.ZERO) -> Dictionary:
	# Hostile rounds intersect the same hull and crouch capsule that
	# keep the player out of walls. A parked tank remains hard cover.
	var mask:=1 if player_shot and GameData.in_tank else 3
	var riding:=not GameData.in_tank and (foot.capsule.disabled or foot.swim.active)
	if not player_shot and not GameData.in_tank and not riding:mask|=4
	var query:=PhysicsRayQueryParameters3D.create(a,b,mask)
	query.hit_from_inside=not player_shot
	var result:=get_world_3d().direct_space_state.intersect_ray(query)
	# Stop at the first solid obstacle. A near wave can intercept even a
	# horizontal round, but a wave behind a pier cannot swallow a hit.
	var water_hit:=world.water.first_contact(a,result.position if result else b)
	if water_hit.is_finite() and world.height_at(water_hit.x,water_hit.z)<water_hit.y:
		result={"position":water_hit,"water":true}
	if not player_shot:
		if result.get("collider")==foot or (GameData.in_tank and result.get("collider")==tank):
			return {"position":result.position,"player":true,"normal":result.normal}
		if riding:
			# Boarding and riding disable the walking capsule. In the water
			# the exposed head and shoulders move separately from the feet.
			var impact=Geometry3D.segment_intersects_sphere(a,b,player_pos,.284 if foot.swim.active else .466)
			if impact and (not result or a.distance_squared_to(impact[0])<a.distance_squared_to(result.position)):
				return {"position":impact[0],"player":true}
		return result
	for e in enemies:
		if not e.alive:
			continue
		if e.kind=="shark":
			var tooth:Vector3=e.node.intersect(a,b)
			if tooth.is_finite() and (not result or a.distance_squared_to(tooth)<a.distance_squared_to(result.position)):
				result={"position":tooth,"enemy":e}
			continue
		var center:=aim_point(e)
		var shot:=Geometry3D.get_closest_point_to_segment(center,a,b)
		if center.distance_squared_to(shot)>25.:continue
		if e.kind=="mane":
			if not GameData.flags.has("breach"):continue
			var steel:Vector3=e.node.intersect(a,b)
			if steel.is_finite() and (not result or a.distance_squared_to(steel)<a.distance_squared_to(result.position)):
				result={"position":steel,"enemy":e}
			continue
		if e.kind=="raider":
			var hull:=e.node.get_child(0) as Node3D
			var pa:=hull.to_local(a)
			var pb:=hull.to_local(b)
			for box:AABB in [AABB(Vector3(-1.207,.173,-2.211),Vector3(2.414,1.177,4.53)),AABB(Vector3(-.808,1.33,-.752),Vector3(1.616,.577,1.929)),AABB(Vector3(-.492,1.901,-.492),Vector3(.984,.532,.984))]:
				var point=box.intersects_segment(pa,pb)
				if point!=null and (not result or pa.distance_squared_to(point)<a.distance_squared_to(result.position)):
					result={"position":hull.to_global(point),"enemy":e}
			continue
		if e.kind=="cannon":
			var hit=Geometry3D.segment_intersects_sphere(a,b,center,e.cfg.radius)
			if hit and (not result or a.distance_squared_to(hit[0])<a.distance_squared_to(result.position)):
				result={"position":hit[0],"enemy":e}
			continue
		var visual:=e.node.get_child(0) as Node3D
		for v:Vector4 in (ROTOR_SHAPES if e.kind=="drone" else ANT_SHAPES):
			var hit=Geometry3D.segment_intersects_sphere(a,b,visual.to_global(Vector3(v.x,v.y,v.z)),v.w)
			if hit and (not result or a.distance_squared_to(hit[0])<a.distance_squared_to(result.position)):
				result={"position":hit[0],"enemy":e}
	return result

func sight(cam: Camera3D) -> Vector3:
	var end := cam.global_position - cam.global_basis.z*320.0
	return trace(cam.global_position,end,true).get("position",end)

func predict_impact(origin: Vector3, velocity: Vector3) -> Dictionary:
	var prev := origin
	for i in range(1,29):
		var t := i * 0.15
		var next := origin + velocity*t - Vector3.UP*0.5*GRAVITY*t*t
		var hit := trace(prev,next,true)
		if hit:
			return hit
		prev = next
	return {"position":prev}

func _passby(round_data:Dictionary,a:Vector3,b:Vector3,at:Vector3)->void:
	# Only the segment spanning closest approach can produce a pressure
	# snap. Its endpoint has already been clipped to the first impact.
	var flight:=b-a
	var along:=(at-a).dot(flight)
	if along<=.0 or along>flight.length_squared():return
	var offset:=a+flight*(along/flight.length_squared())-at
	var radius:=5.31 if round_data.is_shell else 2.46
	var range_m:=offset.length()
	if range_m>radius or range_m<.06:return
	var query:=PhysicsRayQueryParameters3D.create(at,at+offset,1 if GameData.in_tank else 3)
	if get_world_3d().direct_space_state.intersect_ray(query):return
	round_data.passed=true
	var amount:=1.-smoothstep(.39,radius,range_m)
	SoundEngine.play_at("overflight" if round_data.is_shell else "flyby",at+offset,lerpf(-24.,-9.,amount),.11)
	near_miss.emit(offset,amount)

func _step_projectiles(dt: float, player_pos: Vector3) -> void:
	for i in range(projectiles.size() - 1, -1, -1):
		var p: Dictionary = projectiles[i]
		var node: MeshInstance3D = p["node"]
		p["life"] -= dt
		if p["life"] <= 0.0:
			if p.homing:effects.finish_trail(p.trail)
			node.queue_free()
			projectiles.remove_at(i)
			continue

		var vel: Vector3 = p["vel"]
		if p["homing"]:
			var best_e = _nearest_enemy(node.position, 130.0)
			if best_e != null:
				var aim := (aim_point(best_e) - node.position).normalized()
				vel = vel.normalized().slerp(aim, clampf(dt * 5.5, 0.0, 1.0)) * 42.0
		else:
			vel.y -= p["gravity"] * dt
		p["vel"] = vel

		var next_pos := node.position + vel * dt + Vector3.UP * (0.5 * float(p.gravity) * dt * dt)
		var hit := trace(node.position,next_pos,p.from_player,player_pos)
		if hit:
			next_pos = hit.position
		if not p.from_player and not hit.has("player") and not p.has("passed"):
			var ear:=player_pos
			if GameData.in_tank:ear.y+=.837
			elif not foot.swim.active and not foot.capsule.disabled:ear.y=foot.eye_height
			_passby(p,node.position,next_pos,ear)
		_orient(node,vel)
		node.position = next_pos
		if p.homing:p.trail.position=next_pos

		if hit.has("player"):
			_damage_player(p.dmg,-vel)
		if hit.has("enemy") and p.splash <= 0.1:
			_damage_enemy(hit.enemy,p.dmg,hit.position)

		if hit:
			if hit.has("collider"):
				effects.scars.stamp(hit,p.splash)
				if p.from_player and p.is_shell and not p.homing and world.fort.is_gate(hit.collider):
					world.fort.hit_gate(p.iron)
			if hit.has("water"):
				world.water.splash(next_pos,1.68 if p.is_shell else .396)
			elif not p.is_shell:
				var normal:Vector3=hit.get("normal",-vel.normalized())
				var surface:=world.contact_material(hit)
				if hit.has("player") and not GameData.in_tank:surface=&"earth"
				effects.impact(next_pos+normal*.021,normal,surface)
			elif p["is_shell"]:
				_spawn_explosion(next_pos, maxf(1.8, p["splash"] * 0.45))
				if p["from_player"] and p["splash"] > 0.1:
					for e in enemies:
						if not e.alive or (e.kind=="shark" and not e.node.targetable):
							continue
						if hit.has("enemy") and hit.enemy.node==e.node:
							_damage_enemy(e,p.dmg,hit.position)
							continue
						var ep := aim_point(e)
						var d := next_pos.distance_to(ep)
						if d <= p["splash"] + e["cfg"]["radius"] and not get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(next_pos+hit.get("normal",Vector3.ZERO)*0.04,ep,1)):
							var falloff := clampf(1.0 - d / (p["splash"] + e["cfg"]["radius"] + 2.0), 0.35, 1.0)
							_damage_enemy(e, roundi(p["dmg"] * falloff))
			if p.homing:effects.finish_trail(p.trail)
			node.queue_free()
			projectiles.remove_at(i)

func _damage_enemy(e: Dictionary, dmg: int, contact:=Vector3.INF) -> void:
	if e.kind=="mane":
		if not GameData.flags.has("breach") or not e.alive:return
		if contact.is_finite():
			var ratio:=mane.armour(contact)
			dmg=maxi(1,roundi(dmg*ratio))
			if ratio>1.7 and mane.repairing>.0:
				mane.repairing=.0
				mane.smoke.emitting=false
				e.cd=2.034
				GameData.toast("油箱中弹，黑鬃的抢修被打断了。")
	if not e.alive or (e.kind=="shark" and not e.node.targetable):return
	e["hp"] = max(0, e["hp"] - dmg)
	e.alert=6.7
	var cfg: Dictionary = e["cfg"]
	hit_confirmed.emit(e.hp<=0)
	SoundEngine.play_sfx("hit", -5.0, 0.10)

	if e["hp"] <= 0:
		e["alive"] = false
		_spawn_explosion(aim_point(e), 5.5 if cfg["boss"] else 2.6)
		SoundEngine.play_sfx("chime", -4.0, 0.02)
		if e.kind=="cannon":
			e.gunner.collapse(e.node)
		elif e.kind=="mane":
			GameData.flags.boss_mane=true
			mane.collapse(false)
			world.fort.release()
		else:
			(e.node as Node3D).queue_free()
		GameData.kills += 1
		GameData.gold += cfg["gold"]
		GameData.add_exp(cfg["exp"])
		if e.kind=="mane":
			GameData.banner_requested.emit("黑鬃  ·  赏金 %d G"%cfg.gold,"「晚了三天，红狼……老大带她往东去了。」  北边的牢门开了。",Color("#ffc071"))
		elif e.kind=="shark":
			GameData.flags["boss_shark"]=true
			GameData.banner_requested.emit("沙鲨  ·  赏金 %d G"%cfg.gold,"从沙鲨腹中的运弹车取出铁头弹。去灰谷东站以北，轰开粮仓大门。",Color("#ffca71"))
		elif e.kind=="cannon":
			GameData.flags["boss_cannon"] = true
			if not GameData.inventory.gun.has("howitzer"):
				GameData.acquire("gun","howitzer")
			GameData.emit_signal("banner_requested", "赏 金 首 击 破 ！", "击毁「巨炮」· 获得 %d G 与 150mm 巨炮榴弹！" % cfg["gold"], Color("#ffb838"))
		else:
			GameData.toast("击破 %s！获得 %d G / %d EXP" % [cfg["name"], cfg["gold"], cfg["exp"]])
		GameData.notify_stats()

func _damage_player(dmg: int, threat:Vector3) -> void:
	hurt.emit(threat)
	GameData.pad.pulse(.24,lerpf(.237,.853,smoothstep(5.,67.,dmg)),.164)
	SoundEngine.play_sfx("hit",-11. if GameData.in_tank else -17.)
	if GameData.in_tank and GameData.tank_sp > 0:
		GameData.tank_sp = max(0, GameData.tank_sp - dmg)
		tank.add_shake(0.25, 0.2)
	else:
		GameData.hero_hp = max(0, GameData.hero_hp - dmg)
	GameData.notify_stats()

	if GameData.hero_hp <= 0:
		foot.boarding.cancel()
		foot.bike.park()
		world.mine.dock(false)
		if world.ropeway.riding:world.ropeway.dock(world.ropeway.at_top)
		if world.city.garden.riding:world.city.garden.dock()
		GameData.resupply_full()
		tank.position = world.recovery_bay()
		tank.speed = 0
		tank.velocity = Vector3.ZERO
		tank.steering = 0
		tank.yaw=0.
		tank.rotation.y=0.
		tank.hull.transform=Transform3D.IDENTITY
		tank.park_tracks()
		tank.cam_yaw=0.
		tank.cam_pitch=-.127
		tank.turret.rotation.y=0.
		tank.turret_yaw=0.
		tank.cam_pivot.position = tank.position+Vector3.UP*3.04
		tank.cam_pivot.rotation=Vector3(tank.cam_pitch,tank.cam_yaw,.0)
		tank.camera.frame(tank.cam_dist if tank.view==TankController.View.CHASE else .001)
		tank.active_cam=false
		if not GameData.in_tank and not foot.leave_vehicle(tank,tank.cam_yaw):
			GameData.in_tank=true
			foot.deactivate()
			tank.camera.current=true
		GameData.notify_stats()
		GameData.emit_signal("banner_requested", "明奇博士电击复活！", "哇哈哈哈！你的战车我也顺手修好了，下次小心点！", Color("#60d8ff"))

func _spawn_explosion(pos: Vector3, rad: float) -> void:
	SoundEngine.play_at("explosion",pos,-2.5 if rad > 3.5 else -5.5)
	effects.explosion(pos,rad)

func _nearest_enemy(pos: Vector3, max_d: float):
	var best = null
	var bd := max_d
	for e in enemies:
		if not e.alive or (e.kind=="shark" and not e.node.targetable):
			continue
		if e.kind=="mane" and not GameData.flags.has("breach"):continue
		var d := pos.distance_to((e["node"] as Node3D).position)
		if d < bd:
			bd = d
			best = e
	return best

