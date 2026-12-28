extends Node3D

## Render and expire the flash, rolling fire and debris independently of
## the shot that caused them. All positions are world-space metres.
var cloud:=SphereMesh.new()
var soot:=QuadMesh.new()
var sparks:=QuadMesh.new()
var chips:=BoxMesh.new()
var shards:=BoxMesh.new()
var next_impact:=0
var contrail:=QuadMesh.new()
var scars:=preload("res://scripts/impact_marks.gd").new()
var spent:=preload("res://scripts/spent_cases.gd").new()
var flashes:Array[Dictionary]=[]
var bursts:Array[Dictionary]=[]

func setup(world:WorldBuilder)->void:
	spent.world=world
	add_child(spent)
	add_child(scars)
	var noise:=FastNoiseLite.new()
	noise.seed=19136
	noise.frequency=.084
	noise.noise_type=FastNoiseLite.TYPE_SIMPLEX_SMOOTH
	noise.fractal_octaves=4
	var volume:=NoiseTexture3D.new()
	volume.width=64
	volume.height=64
	volume.depth=64
	volume.noise=noise
	volume.seamless=true
	var fire:=ShaderMaterial.new()
	fire.shader=preload("res://shaders/blast.gdshader")
	fire.set_shader_parameter("turbulence",volume)
	cloud.material=fire
	cloud.radius=1.
	cloud.height=2.
	cloud.radial_segments=24
	cloud.rings=12
	sparks.size=Vector2(.023,.491)
	var hot:=ShaderMaterial.new()
	hot.shader=preload("res://shaders/cinders.gdshader")
	sparks.material=hot
	chips.size=Vector3(.042,.057,.028)
	shards.size=Vector3(.018,.119,.012)
	var fleck:=StandardMaterial3D.new()
	fleck.vertex_color_use_as_albedo=true
	fleck.cull_mode=BaseMaterial3D.CULL_DISABLED
	chips.material=fleck
	shards.material=fleck
	soot.size=Vector2(1.36,1.296)
	contrail.size=Vector2(.708,.664)
	for quad in [soot,contrail]:
		var smoke:=ShaderMaterial.new()
		smoke.shader=preload("res://shaders/plume.gdshader")
		smoke.set_shader_parameter("noise_tex",world.air.plume_texture)
		smoke.set_shader_parameter("tint",Color("#75675c") if quad==soot else Color("#c7c0b1"))
		smoke.set_shader_parameter("opacity",.423 if quad==soot else .389)
		quad.material=smoke

func _particles(quad:Mesh,count:int,life:float,dir:Vector3,spread:float,speed:float,size:float)->GPUParticles3D:
	var emitter:=GPUParticles3D.new()
	emitter.emitting=false
	emitter.amount=count
	emitter.lifetime=life
	emitter.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	if quad is QuadMesh:
		emitter.transform_align=GPUParticles3D.TRANSFORM_ALIGN_Z_BILLBOARD_Y_TO_VELOCITY if quad==sparks else GPUParticles3D.TRANSFORM_ALIGN_Z_BILLBOARD
	var reach:=speed*life+5.
	emitter.visibility_aabb=AABB(-Vector3.ONE*reach,Vector3.ONE*reach*2.)
	var pm:=ParticleProcessMaterial.new()
	pm.direction=dir
	pm.spread=spread
	pm.gravity=Vector3(0,-17.123,0) if quad==sparks else Vector3(.527,1.073,.071)
	pm.initial_velocity_min=speed*.247
	pm.initial_velocity_max=speed
	pm.scale_min=.429*size
	pm.scale_max=1.391*size
	pm.damping_min=.38
	pm.damping_max=1.341
	if quad is BoxMesh:
		pm.gravity=Vector3.DOWN*12.39
		pm.particle_flag_rotate_y=true
		pm.angular_velocity_min=-847.
		pm.angular_velocity_max=798.
		pm.angle_min=.0
		pm.angle_max=360.
		pm.color=Color("#ac7748") if quad==shards else Color("#b1a38e")
	emitter.process_material=pm
	emitter.draw_pass_1=quad
	return emitter

func _pulse(at:Vector3,emitter:GPUParticles3D)->void:
	emitter.position=at
	emitter.one_shot=true
	emitter.explosiveness=.924
	emitter.finished.connect(emitter.queue_free)
	add_child(emitter)
	emitter.emitting=true

func tracer_round(at:Vector3,direction:Vector3,large:bool)->void:
	if large:
		_pulse(at,_particles(contrail,18,.814,direction,37.,5.891,1.782))
		_pulse(at,_particles(sparks,13,.249,direction,22.,17.47,1.153))
		_flash(at,.162,12.64,6.616)
	else:
		_pulse(at,_particles(contrail,4,.312,direction,24.,3.371,.569))

func rocket_trail()->GPUParticles3D:
	var trail:=_particles(contrail,62,.766,Vector3.UP,89.,.449,1.199)
	trail.visibility_aabb=AABB(Vector3.ONE*-42.,Vector3.ONE*84.)
	add_child(trail)
	trail.emitting=true
	return trail

func finish_trail(trail:GPUParticles3D)->void:
	trail.emitting=false
	var timer:=trail.create_tween()
	timer.tween_interval(trail.lifetime)
	timer.tween_callback(trail.queue_free)

func impact(at:Vector3,normal:Vector3,surface:StringName)->void:
	var sound:=""
	if surface==&"steel":
		_pulse(at,_particles(sparks,12,.392,normal,57.,9.91,1.044))
		sound="ricochet"
	else:
		var strength:=.414 if surface==&"boards" else .677
		_pulse(at,_particles(soot,7,.646,normal,44.,2.981,strength))
		if surface in [&"boards",&"stone"]:
			var wood:=surface==&"boards"
			_pulse(at,_particles(shards if wood else chips,6,.384,normal,77.,5.46,.81))
			sound="splinter" if wood else "flake"
	# One close cluster of impacts should not play nine copies in phase.
	if not sound.is_empty() and Time.get_ticks_msec()>=next_impact:
		next_impact=Time.get_ticks_msec()+71
		SoundEngine.play_at(sound,at,-13.6,.167)

func _flash(at:Vector3,life:float,power:float,reach:float)->void:
	var lamp:=OmniLight3D.new()
	lamp.position=at
	lamp.light_energy=power
	lamp.omni_range=reach
	lamp.light_color=Color("#ff9a3a")
	add_child(lamp)
	flashes.append({"light":lamp,"age":.0,"life":life,"power":power})

func explosion(at:Vector3,r:float)->void:
	var body:=MeshInstance3D.new()
	body.mesh=cloud
	body.position=at
	body.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	body.layers=1<<17
	add_child(body)
	body.set_instance_shader_parameter("offset",randf())
	body.scale=Vector3.ONE*.06
	bursts.append({"node":body,"at":at,"radius":r,"age":.0,"life":1.456+.193*r})
	_flash(at+Vector3.UP*.331,.413,32.,r*6.641)
	_pulse(at,_particles(sparks,clampi(roundi(r*23),23,133),1.103,Vector3.UP,114.,15.816+1.366*r,1.058+r*.153))
	_pulse(at,_particles(soot,31,1.912+.34*r,Vector3.UP,91.,1.676+.546*r,.937+.532*r))
	_pulse(at,_particles(contrail,24,.783,Vector3.UP,92.,5.371+1.366*r,1.053+.62*r))

func advance(dt:float)->void:
	spent.advance(dt)
	scars.advance(dt)
	for i in range(flashes.size()-1,-1,-1):
		var effect:=flashes[i]
		effect.age+=dt
		if effect.age>effect.life:
			effect.light.queue_free()
			flashes.remove_at(i)
		else:
			effect.light.light_energy=effect.power*exp(-5.616*effect.age/effect.life)
	for i in range(bursts.size()-1,-1,-1):
		var burst:=bursts[i]
		burst.age+=dt
		var t:float=burst.age/burst.life
		var node:MeshInstance3D=burst.node
		if t>=1.:
			node.queue_free()
			bursts.remove_at(i)
			continue
		var radius:float=burst.radius
		node.set_instance_shader_parameter("age",t)
		node.scale=Vector3.ONE*radius*(.089+1.22*(1.-exp(-19.2*t))+.638*sqrt(t))
		node.position=burst.at+Vector3(.686*t,(.081+.326*sqrt(t)+1.643*t)*radius,.218*t)
