extends Node3D

## The gravity-fed bars share the restored well. Each nozzle hits the first
## vehicle or the drain, so a truck leaving mid-cycle takes its wet coat away.
const DURATION:=8.2
const VALVE:=Vector3(-3.188,6.352,2.615)
var handwheel:Node3D
var hands:Array[Node3D]=[]
var targets:Dictionary={}
var jets:Array[MeshInstance3D]=[]
var splash:Array[GPUParticles3D]=[]
var flow:=ShaderMaterial.new()
var sound:=AudioStreamPlayer3D.new()
var runoff:Decal
var clock:=.0
var pressure:=.0
var wet:=.0

func build(world:WorldBuilder)->void:
	world._place_structure(self,"pump_control",Vector3.ZERO,0.)
	world._room_lamps(self,[Vector3(-2.829,7.612,.876),Vector3(.843,7.487,2.476),Vector3(3.172,7.678,3.058)],Color("#e9f5ff"))
	world._furniture(self,[["metal_stool_02",.327,2.627,.226,.633,5.792]])
	world._room_lamps(self,[Vector3(8.232,2.224,8.784),Vector3(8.119,5.163,4.305)],Color("#ffdaa3"))
	for side in [-1.,1.]:
		var spindle:=Vector3(-3.317,7.185,2.615-side*.761)
		hands.append(world._place_structure(self,"pressure_hand",spindle,PI*.5,false))
	_read_pressure()
	handwheel=world._place_structure(self,"wash_valve",VALVE,PI*.5,false)
	world.interactables.append({"action":"wash","on_foot":true,"radius":1.88,
		"label":"开启冲洗阀","pos":to_global(Vector3(VALVE.x,5.791,VALVE.z))})
	sound.stream=load("res://assets/ambience/flushing.ogg")
	sound.position=Vector3(0,3.8,.0)
	sound.unit_size=5.42
	sound.max_distance=39.
	sound.volume_db=-2.
	add_child(sound)
	flow.shader=preload("res://shaders/wash.gdshader")
	flow.set_shader_parameter("turbulence",world.water.lake.material_override.get_shader_parameter("water_noise"))
	set_physics_process(false)

func _fit_bars()->void:
	var stream:=CylinderMesh.new()
	stream.bottom_radius=.121
	stream.top_radius=.019
	stream.radial_segments=13
	stream.rings=17
	stream.height=1.
	stream.cap_top=false
	stream.cap_bottom=false
	stream.material=flow
	var pm:=ParticleProcessMaterial.new()
	pm.spread=58.
	pm.direction=Vector3.UP
	pm.gravity=Vector3(.0,-13.,0.)
	pm.initial_velocity_min=.96
	pm.initial_velocity_max=3.29
	pm.scale_min=.56
	pm.scale_max=1.41
	pm.emission_shape=ParticleProcessMaterial.EMISSION_SHAPE_SPHERE
	pm.emission_sphere_radius=.157
	var mist:=QuadMesh.new()
	mist.size=Vector2.ONE*.523
	var haze:=ShaderMaterial.new()
	haze.shader=preload("res://shaders/ground_spray.gdshader")
	haze.set_shader_parameter("noise_tex",flow.get_shader_parameter("turbulence"))
	haze.set_shader_parameter("density",.043)
	haze.set_shader_parameter("pigment",Color("#d5e4ec"))
	mist.material=haze
	for i in 14:
		var jet:=MeshInstance3D.new()
		jet.mesh=stream
		jet.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(jet)
		jets.append(jet)
		var spray:=GPUParticles3D.new()
		spray.emitting=false
		spray.amount=97
		spray.lifetime=.441
		spray.visibility_aabb=AABB(Vector3(-2.,-2.,-2.),Vector3(4.,4.,4.))
		spray.process_material=pm
		spray.draw_passes=2
		WorldBuilder.WaterSurface.attach_drops(spray,Vector2(.021,.041))
		spray.draw_pass_2=mist
		add_child(spray)
		splash.append(spray)
	var puddle:=Image.create(128,192,false,Image.FORMAT_RGBA8)
	var noise:=FastNoiseLite.new()
	noise.frequency=.074
	noise.seed=381
	for y in puddle.get_height():
		for x in puddle.get_width():
			var at:=Vector2(x/64.-1.,y/96.-1.).abs()
			var d:=maxf(at.x,at.y)+.21*noise.get_noise_2d(x,y)
			puddle.set_pixel(x,y,Color(.297,.258,.216,.624*(1.-smoothstep(.579,.944,d))))
	puddle.generate_mipmaps()
	runoff=Decal.new()
	runoff.texture_albedo=ImageTexture.create_from_image(puddle)
	puddle.fill(Color(1.,.097,.0))
	puddle.generate_mipmaps()
	runoff.texture_orm=ImageTexture.create_from_image(puddle)
	runoff.position=Vector3(0,.047,0)
	runoff.size=Vector3(7.72,.22,12.467)
	runoff.cull_mask=1<<12
	runoff.upper_fade=.0
	runoff.lower_fade=.0
	runoff.modulate.a=.0
	add_child(runoff)

func _read_pressure()->void:
	for i in hands.size():
		var pulse:=.033*sin(clock*34.+i*3.49)
		var angle:=2.267-pressure*(3.185+.438*i+pulse)
		hands[i].basis=Basis(Vector3.UP,PI*.5)*Basis(Vector3.BACK,angle)

# Trace the actual articulated meshes. Chassis collision includes clearance for
# climbing and steering and is noticeably too wide above the skirts.
func _contact(parts:Array,source:Vector3,ground:Vector3)->Vector3:
	var closest:=ground
	for part:MeshInstance3D in parts:
		if not part.visible or not part.mesh:continue
		var inv:=part.global_transform.affine_inverse()
		var a:=inv*source
		var b:=inv*closest
		if not part.get_aabb().intersects_segment(a,b):continue
		var triangle:=part.mesh.generate_triangle_mesh()
		if not triangle:continue
		var hit:=triangle.intersect_segment(a,b)
		if hit:closest=part.to_global(hit.position)
	return closest

func start(tank:TankController,bike:Courier)->bool:
	if clock>0. or GameData.flags.get("pump")!="restored":return false
	if jets.is_empty():_fit_bars()
	targets[tank]=tank.hull.find_children("*","MeshInstance3D",true,false)
	targets[bike]=bike.model.find_children("*","MeshInstance3D",true,false)
	clock=DURATION
	set_physics_process(true)
	sound.play()
	return true

func _physics_process(dt:float)->void:
	clock=maxf(.0,clock-dt)
	pressure=smoothstep(.068,.504,DURATION-clock)*smoothstep(.104,.607,clock)
	_read_pressure()
	handwheel.basis=Basis(Vector3.UP,PI*.5)*Basis(Vector3.BACK,-pressure*4.773)
	flow.set_shader_parameter("pressure",pressure)
	wet=move_toward(wet,1. if pressure>0 else 0.,dt*(.416 if pressure>0. else .022))
	runoff.modulate.a=wet
	if pressure<=0.:
		if jets[0].visible:
			for i in jets.size():
				jets[i].hide()
				splash[i].emitting=false
		if clock<=0.:
			targets.clear()
			if wet<=0.:set_physics_process(false)
		return
	var touched:Dictionary={}
	for i in jets.size():
		var side:=1. if i<7 else -1.
		var start_pt:=Vector3(side*3.149,4.088,((i%7)-3)*1.086)
		var end_pt:=Vector3(side*lerpf(2.46,.061,pressure),.05,start_pt.z+.048*sin(i+clock*14.))
		var source:=to_global(start_pt)
		var closest:=to_global(end_pt)
		var vehicle
		for body in targets:
			if body.global_position.distance_squared_to(source)>125.:continue
			var point:=_contact(targets[body],source,closest)
			if point!=closest:
				closest=point
				vehicle=body
		if vehicle and not touched.has(vehicle):
			vehicle.tread.rinse(dt*pressure)
			touched[vehicle]=true
		end_pt=to_local(closest)
		var length:=start_pt.distance_to(end_pt)
		var up:=end_pt.direction_to(start_pt)
		var across:=up.cross(Vector3.BACK).normalized()
		var flare:=clampf(length*.193,.315,1.)
		jets[i].transform=Transform3D(Basis(across*flare,up*length,across.cross(up)*flare),start_pt.lerp(end_pt,.5))
		jets[i].show()
		splash[i].position=end_pt+Vector3.UP*.037
		splash[i].amount_ratio=pressure
		if not splash[i].emitting:splash[i].emitting=true
