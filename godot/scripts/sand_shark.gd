extends Node3D

## A charge commits to a line before the jaws open. Cover and a lateral
## dodge work even after the head breaks the surface.
enum Phase { BURIED, WAKE, BREACH, RUSH, DIVE }

const CENTRE := Vector2(112.,187.)
const INTERVAL := 2.86
const ENTRY := 1.802
const RISE := 1.135
const DESCENT := .877
const BODY := [
	Vector4(0,.289,-3.315,1.283),Vector4(0,.161,-1.576,1.594),
	Vector4(0,.064,.354,1.644),Vector4(0,.041,2.439,1.386),
	Vector4(0,2.031,.256,.791),
]

var phase:=Phase.BURIED
var timer:=.0
var targetable:=false
var hunts:=0
var world:WorldBuilder
var model:Node3D
var jaw:Node3D
var motor:Node3D
var fluke:Node3D
var visual_time:=.0
var rise_y:float
var pitch:float
var sand:=MeshInstance3D.new()
var surge:=ShaderMaterial.new()
var gravel:=SphereMesh.new()
var spray:Array[GPUParticles3D]=[]
var funnel:GPUParticles3D
var closing:=false

func setup(w:WorldBuilder)->void:
	world=w
	model=(load("res://assets/shark.glb") as PackedScene).instantiate()
	add_child(model)
	var materials:={}
	for part in model.get_children():
		for i in part.mesh.get_surface_count():
			var src:StandardMaterial3D=part.mesh.surface_get_material(i)
			var key:=src.resource_name
			if not materials.has(key):
				var surface:=preload("res://scripts/scout.gd").steel(key,src.albedo_color)
				surface.set_shader_parameter("weathered",true)
				if key=="lamp":surface.set_shader_parameter("glow",6.76)
				materials[key]=surface
			part.set_surface_override_material(i,materials[key])
		part.set_instance_shader_parameter("raised",1.316)
	jaw=model.get_node("Shears")
	motor=model.get_node("Drive")
	fluke=model.get_node("Fluke")
	fluke.reparent(motor)
	model.visible=false
	_build_sand()
	for side in [-1,1]:
		spray.append(_eject(side,false))
		spray.append(_eject(side,true))
	funnel=_eject(0,false)

func _build_sand()->void:
	var size:=WorldBuilder.GRID+1
	var land:=PackedFloat32Array()
	land.resize(size*size)
	for i in land.size():land[i]=world.ground_vertices[i].y
	var heights:=Image.create_from_data(size,size,false,Image.FORMAT_RF,land.to_byte_array())
	surge.shader=preload("res://shaders/sand_surge.gdshader")
	surge.set_shader_parameter("ground",ImageTexture.create_from_image(heights))
	surge.set_shader_parameter("extent",GameData.WORLD_SIZE)
	var ochre:=preload("res://assets/textures/red_sand/albedo.jpg")
	surge.set_shader_parameter("ochre",ochre)
	surge.set_shader_parameter("cracked",world.terrain_mat.get_shader_parameter("tex_clay_alb"))
	surge.set_shader_parameter("noise_tex",world.air.plume_texture)
	var plane:=PlaneMesh.new()
	plane.size=Vector2(13.,17.)
	plane.center_offset=Vector3(0,0,3.01)
	plane.subdivide_width=123
	plane.subdivide_depth=151
	sand.mesh=plane
	sand.material_override=surge
	sand.extra_cull_margin=4.56
	sand.visible=false
	add_child(sand)
	# The two jets throw the same loose aggregate as the wake.
	var stone:=ShaderMaterial.new()
	stone.shader=preload("res://shaders/sand_gravel.gdshader")
	stone.set_shader_parameter("ochre",ochre)
	gravel.radial_segments=7
	gravel.rings=3
	gravel.radius=.026
	gravel.height=.052
	gravel.material=stone

func _eject(side:int,grains:bool)->GPUParticles3D:
	var emitter:=GPUParticles3D.new()
	emitter.emitting=false
	emitter.position=Vector3(side*1.574,.477,-1.716 if side else -2.436)
	emitter.amount=(164 if grains else 77) if side else 53
	emitter.lifetime=(1.146 if grains else 1.18) if side else 2.376
	emitter.one_shot=side==0
	emitter.explosiveness=.872 if not side else .0
	emitter.visibility_aabb=AABB(Vector3(-22,-7,-26),Vector3(44,26,68))
	emitter.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var pm:=ParticleProcessMaterial.new()
	pm.emission_shape=ParticleProcessMaterial.EMISSION_SHAPE_SPHERE
	pm.emission_sphere_radius=1.04 if not side else .529
	pm.direction=Vector3(.81*side,1.,.14)
	pm.spread=34. if side else 54.
	pm.initial_velocity_min=(3.9 if grains else 2.316) if side else 3.7
	pm.initial_velocity_max=(9.761 if grains else 3.846) if side else 8.614
	pm.gravity=Vector3(.71,-15.814 if grains else -2.196,.271)
	pm.scale_min=.276
	pm.scale_max=1.36
	# Bind first. Assigning the draw pass while the process material is
	# empty allocates an implicit particle shader in Godot 4.7.
	emitter.process_material=pm
	if grains:
		pm.angular_velocity_min=-482.
		pm.angular_velocity_max=596.
		emitter.draw_pass_1=gravel
	else:
		emitter.transform_align=GPUParticles3D.TRANSFORM_ALIGN_Z_BILLBOARD
		var quad:=QuadMesh.new()
		quad.size=Vector2(2.318,2.054) if side else Vector2(2.883,2.604)
		var smoke:=ShaderMaterial.new()
		smoke.shader=preload("res://shaders/plume.gdshader")
		smoke.set_shader_parameter("noise_tex",world.air.plume_texture)
		smoke.set_shader_parameter("tint",Color("#ca9768"))
		smoke.set_shader_parameter("opacity",.318 if side else .483)
		quad.material=smoke
		emitter.draw_pass_1=quad
	add_child(emitter)
	return emitter

func _state(next:Phase)->void:
	phase=next
	timer=0.
	if phase==Phase.DIVE:
		rise_y=model.position.y
		pitch=model.rotation.x
	if phase==Phase.BURIED:
		timer=-INTERVAL
		model.visible=false
		sand.visible=false
		targetable=false
		for spout in spray:spout.emitting=false
	if phase==Phase.WAKE:
		model.visible=true
		sand.visible=true
		for spout in spray:spout.emitting=true
		closing=false
		SoundEngine.play_at("breach",position,-1.6,.068)
	if phase==Phase.BREACH:
		funnel.restart()
		funnel.emitting=true

func _emerge(player:Vector3)->void:
	# Successive approaches from different parts of the salt flat. Never
	# surface inside a wreck or the sandstone at the edge of the old road.
	var point:=Vector2(player.x,player.z)
	var initial:=Vector2(.046,1.) if hunts==0 else (CENTRE-point).normalized()
	if initial.length_squared()<.1:initial=Vector2.RIGHT
	for i in 12:
		var angle:=(.941 if hunts%2 else -.941) if hunts>0 else 0.
		var direction:=initial.rotated(angle+float(i)*2.4)
		var start:=point+direction*(42.86-.636*i)
		if start.distance_to(CENTRE)>51.7:continue
		if start.y<153. or start.distance_to(WorldBuilder.TANKER)<13.7 or start.distance_to(WorldBuilder.TRAILER)<11.:continue
		if world.normal_at(start.x,start.y).y<.913:continue
		position=Vector3(start.x,world.height_at(start.x,start.y),start.y)
		rotation.y=atan2(direction.x,direction.y)
		if _obstacle(9.736):continue
		hunts+=1
		_state(Phase.WAKE)
		return
	timer=-.733

func _obstacle(length:float)->bool:
	var space:=get_world_3d().direct_space_state
	for lane in [-1.398,.0,1.398]:
		var a:Vector3=position+basis.x*lane+Vector3.UP*1.167
		var b:=a-basis.z*length
		b.y=world.height_at(b.x,b.z)+.886
		if space.intersect_ray(PhysicsRayQueryParameters3D.create(a,b,1 if GameData.in_tank else 3)):return true
	return false

func step(dt:float,player:Vector3,combat:Node)->void:
	timer+=dt
	var arena_distance:=CENTRE.distance_to(Vector2(player.x,player.z))
	if phase==Phase.BURIED:
		if timer>=0. and arena_distance<(52. if GameData.in_tank else 41.):_emerge(player)
		if phase==Phase.BURIED:return
	visual_time+=dt
	var speed:=0.
	var turn:=0.
	var y:=model.position.y
	var lift:=model.rotation.x
	var openness:=.0
	var force:=1.
	var delta:=player-position
	var dist:=Vector2(delta.x,delta.z).length()
	match phase:
		Phase.WAKE:
			var t:=clampf(timer/ENTRY,0.,1.)
			speed=6.936
			turn=.828
			y=lerpf(-4.429,-2.053,smoothstep(.0,.732,t))
			lift=.033
			force=smoothstep(.0,.309,t)
			if t>=1.:_state(Phase.BREACH)
		Phase.BREACH:
			var t:=clampf(timer/RISE,0.,1.)
			var arc:=smoothstep(0.,.757,t)
			y=lerpf(-2.053,1.309,arc)+.878*sin(PI*t)
			lift=.033+.55*sin(PI*t)
			speed=6.9+4.76*t
			turn=.711 if t<.552 else .0
			openness=smoothstep(.103,.764,t)
			if t>=1.:_state(Phase.RUSH)
		Phase.RUSH:
			speed=lerpf(11.66,float(GameData.ENEMIES.shark.speed),smoothstep(.0,.367,timer))
			y=1.379+.158*cos(timer*10.971)
			lift=.084+.046*sin(timer*9.721)
			openness=1.
			var ahead:=-basis.z.dot(delta)
			var gap:=absf(basis.x.dot(delta))
			var reach:=7.21 if GameData.in_tank else 5.754
			if ahead<reach+.68 and ahead>1. and gap<(3.526 if GameData.in_tank else 2.165) and absf(delta.y-1.2)<2.927:
				var bite:=position-basis.z*2.+Vector3.UP*1.46
				if not get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(bite,player,1 if GameData.in_tank else 3)):
					closing=true
					SoundEngine.play_at("shear",bite,-.89,.06)
					combat._damage_player(GameData.ENEMIES.shark.atk,position-player)
					_state(Phase.DIVE)
			if phase==Phase.RUSH and (timer>2.67 or ahead< -7.123):_state(Phase.DIVE)
		Phase.DIVE:
			var t:=clampf(timer/DESCENT,0.,1.)
			y=lerpf(rise_y,-4.947,smoothstep(.039,1.,t))
			lift=lerpf(pitch,-.421,smoothstep(.0,.628,t))
			openness=1.-smoothstep(.0,.23 if closing else .614,t)
			force=1.-smoothstep(.44,1.,t)
			speed=0. if closing else 3.61
			if t>=1.:
				_state(Phase.BURIED)
				return
	if turn>0. and dist>9.:
		rotation.y=rotate_toward(rotation.y,atan2(-delta.x,-delta.z),dt*turn)
	if phase!=Phase.DIVE and (arena_distance>72. or _obstacle(6.743+dt*speed)):
		speed=0.
		closing=true
		_state(Phase.DIVE)
	var step_length:=0. if closing else speed*dt
	position-=basis.z*step_length
	position.y=world.height_at(position.x,position.z)
	model.position.y=y
	model.rotation.x=lift
	jaw.rotation.x=-.666*openness
	motor.rotation.y=.253*sin(visual_time*6.731)
	fluke.rotation.y=.427*sin(visual_time*6.731-.873)
	model.rotation.z=.094*sin(visual_time*5.629)
	surge.set_shader_parameter("force",force)
	surge.set_shader_parameter("ripple",visual_time)
	targetable=y>-.17

func intersect(a:Vector3,b:Vector3)->Vector3:
	if not targetable:return Vector3.INF
	var best:=Vector3.INF
	for sphere in BODY:
		var origin:=model.to_global(Vector3(sphere.x,sphere.y,sphere.z))
		var hit=Geometry3D.segment_intersects_sphere(a,b,origin,sphere.w)
		if hit and a.distance_squared_to(hit[0])<a.distance_squared_to(best):
			best=hit[0]
	return best
