extends Node3D

## Original home movie rendered only in the running projector's own world.
const LOT:=Vector2(-179.637,119.811)
const FACING:=PI-.211
var viewport:SubViewport
var train:Node3D
var tripod:Camera3D
var reels:Array[Node3D]=[]
var score:=AudioStreamPlayer3D.new()
var motor:=AudioStreamPlayer3D.new()
var beam:=MeshInstance3D.new()
var screen:=ShaderMaterial.new()
var spill:=OmniLight3D.new()
var house:=OmniLight3D.new()
var switch:Dictionary
var elapsed:=-1.
var frame:=-1

func build(world:WorldBuilder)->void:
	position=Vector3(LOT.x,GameData.POI.lado.height,LOT.y)
	rotation.y=FACING
	world._place_structure(self,"picture_house",Vector3.ZERO,.0)
	var seats:=world._place_structure(self,"stalls",Vector3.ZERO,.0,false)
	seats.get_child(0).visibility_range_end=42.
	# One collision strip per bank leaves all six aisles open, including the front row.
	var banks:=StaticBody3D.new()
	add_child(banks)
	for row in 5:
		for side in [-1,1]:
			var strip:=CollisionShape3D.new()
			var bounds:=BoxShape3D.new()
			var short:bool=row==3 and side==1
			bounds.size=Vector3(3.126 if short else 3.756,1.079,.681)
			strip.shape=bounds
			strip.position=Vector3(side*(2.377 if short else 2.695),.577,-3.977+row*1.289)
			banks.add_child(strip)
	var projector:=world._find_model_scene("filmstrip_projector_8mm").instantiate() as Node3D
	add_child(projector)
	projector.position=Vector3(1.009,1.044,3.821)
	projector.rotation.y=PI
	projector.scale=Vector3.ONE*1.491
	for node in projector.find_children("*","MeshInstance3D",true,false):
		node.visibility_range_end=27.
		if "spool_takeup" in node.name or "spool_feed" in node.name:reels.append(node)
	world._furniture(self,[["bar_chair_round_01",-1.659,4.958,.497,.835],["wooden_bookshelf_worn",5.486,6.535,PI,.986]])
	for i in [-1,0,1]:
		var lamp:=OmniLight3D.new()
		lamp.light_color=Color("#ffd59a")
		lamp.omni_range=6.714
		lamp.light_energy=4.3
		lamp.position=Vector3(3.892*i,3.207,5.735)
		lamp.distance_fade_enabled=true
		lamp.distance_fade_begin=19.
		add_child(lamp)
	for lamp in [spill,house]:
		lamp.omni_range=9.725
		lamp.position=Vector3(0,3.24,-5.17 if lamp==spill else -1.02)
		lamp.light_color=Color("#e4e9ff" if lamp==spill else "#ffd496")
		lamp.distance_fade_enabled=true
		lamp.distance_fade_begin=23.
		add_child(lamp)
	world._porch(to_global(Vector3(-3.843,2.835,9.167)),4.781)
	world._porch(to_global(Vector3(-4.964,8.628,-17.159)),8.314)
	for x in [-2.254,2.254]:
		world._porch(to_global(Vector3(x,5.713,-8.904)),4.927)
	world._porch(to_global(Vector3(7.423,2.866,-.194)),3.674)
	var cloth:=MeshInstance3D.new()
	var surface:=QuadMesh.new()
	surface.size=Vector2(8.616,4.8465)
	cloth.mesh=surface
	cloth.position=Vector3(0,3.433,-7.302)
	screen.shader=preload("res://shaders/silver_screen.gdshader")
	cloth.material_override=screen
	add_child(cloth)
	var volume:=BoxMesh.new()
	volume.size=Vector3(9.267,6.408,10.919)
	beam.mesh=volume
	beam.position=Vector3(0,3.44,-1.887)
	beam.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var cone:=ShaderMaterial.new()
	cone.shader=preload("res://shaders/projector_beam.gdshader")
	beam.material_override=cone
	add_child(beam)
	score.stream=load("res://assets/ambience/viaduct.ogg")
	motor.stream=load("res://assets/ambience/projector.ogg")
	motor.position=projector.position
	score.position=Vector3(0,2.,-5.4)
	motor.max_distance=11.
	score.max_distance=20.
	score.unit_size=12.5
	motor.unit_size=3.
	score.volume_db=-5.
	motor.volume_db=-2.47
	add_child(motor)
	add_child(score)
	switch={"pos":to_global(Vector3(.979,0,4.236)),"radius":1.523,"on_foot":true,
		"action":"cinema","label":"开动放映机","entrance":to_global(Vector3(-3.917,0,9.565))}
	world.interactables.append(switch)
	stop()

func _load_film(world:WorldBuilder)->void:
	viewport=SubViewport.new()
	viewport.size=Vector2i(768,432)
	viewport.own_world_3d=true
	viewport.render_target_update_mode=SubViewport.UPDATE_DISABLED
	viewport.msaa_3d=Viewport.MSAA_2X
	add_child(viewport)
	var valley:=Node3D.new()
	viewport.add_child(valley)
	# Keep the pre-collapse line at the same altitude as the surviving one.
	# The world materials also use this elevation to compute their water line.
	valley.position.y=GameData.POI.terminal.height+world.terminal.RAIL.y
	var env:=Environment.new()
	env.background_mode=Environment.BG_SKY
	env.sky=Sky.new()
	var blue:=ProceduralSkyMaterial.new()
	blue.sky_top_color=Color("#5776a3")
	blue.sky_horizon_color=Color("#fff4d4")
	env.sky.sky_material=blue
	env.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color=Color("#d6e9fa")
	env.ambient_light_energy=.568
	env.fog_enabled=true
	env.fog_density=.00182
	env.fog_light_color=Color("#cfc8bc")
	env.tonemap_mode=Environment.TONE_MAPPER_FILMIC
	tripod=Camera3D.new()
	tripod.environment=env
	tripod.near=.1
	tripod.far=466.
	valley.add_child(tripod)
	tripod.current=true
	var sun:=DirectionalLight3D.new()
	sun.rotation=Vector3(-.58,.683,.0)
	sun.light_energy=2.811
	sun.light_color=Color("#ffdfad")
	sun.shadow_enabled=true
	sun.directional_shadow_max_distance=80.
	valley.add_child(sun)
	for n in range(-8,8):
		world._place_structure(valley,"rail_pier",Vector3(n*24.,0.,0.),0.,false)
		world._place_structure(valley,"rail_deck",Vector3(n*24.,0.,0.),0.,false)
	world._place_structure(valley,"overhead_line",Vector3.ZERO,0.,false)
	world._place_structure(valley,"east_terminal",Vector3(-64,-7.415,19.26),0.,false)
	world._place_structure(valley,"waiting_room",Vector3(-64,-7.415,19.26),0.,false)
	var rng:=RandomNumberGenerator.new()
	rng.seed=1831
	var trees:=world.find_child("Fir",false,false) as MultiMeshInstance3D
	var bank:=MultiMeshInstance3D.new()
	var batch:=MultiMesh.new()
	batch.transform_format=MultiMesh.TRANSFORM_3D
	batch.mesh=trees.multimesh.mesh
	batch.instance_count=65
	for j in batch.instance_count:
		var pine:=Vector3(rng.randf_range(-143,138),-13.15,rng.randf_range(-69,-16))
		batch.set_instance_transform(j,Transform3D(Basis(Vector3.UP,rng.randf()*TAU).scaled(Vector3.ONE*rng.randf_range(.673,1.536)),pine))
	bank.multimesh=batch
	valley.add_child(bank)
	for j in range(16):
		var mesa:=world._place_structure(valley,["watchers","salt_table","split_reef"][j%3],
				Vector3((j-8)*34,-12.76,rng.randf_range(-136,-69)),rng.randf()*TAU,false)
		mesa.scale=Vector3.ONE*rng.randf_range(1.379,3.68)
	var ground:=PlaneMesh.new()
	ground.size=Vector2(718.,594.)
	var soil:=MeshInstance3D.new()
	soil.mesh=ground
	soil.position.y=-12.84
	soil.material_override=world._make_pbr_mat("sparse_grass",Color("#9c9463"),.957,.0,Vector3.ONE*.23)
	valley.add_child(soil)
	train=Node3D.new()
	valley.add_child(train)
	for i in 2:
		var car:=world._place_structure(train,"motorcoach",Vector3(-20.29*i,0.,0.),0. if i==0 else PI,false)
		world._place_structure(car,"sliding_doors",Vector3.ZERO,0.,false)
		world._place_structure(car,"commuter",Vector3.ZERO,0.,false)
	screen.set_shader_parameter("film",viewport.get_texture())

func toggle(world:WorldBuilder)->void:
	if elapsed>=0.:
		stop()
		return
	if viewport==null:_load_film(world)
	switch.label="停下放映机"
	beam.show()
	elapsed=.0
	set_process(true)
	score.play()
	motor.play()

func stop()->void:
	if viewport:viewport.render_target_update_mode=SubViewport.UPDATE_DISABLED
	elapsed=-1.
	frame=-1
	score.stop()
	motor.stop()
	screen.set_shader_parameter("lamp",0.)
	beam.hide()
	house.light_energy=7.593
	spill.light_energy=.0
	switch.label="开动放映机"
	set_process(false)

func _process(dt:float)->void:
	elapsed+=dt
	var spectator:=get_viewport().get_camera_3d()
	if elapsed>=32. or not spectator or global_position.distance_squared_to(spectator.global_position)>25.*25.:
		stop()
		return
	for i in reels.size():reels[i].rotate_object_local(Vector3.RIGHT,dt*(2.241+i*.814))
	var next:=floori(elapsed*18.)
	if next==frame:return
	frame=next
	var t:=frame/18.
	var x:=-78.+t*5.786
	train.position.x=x
	var target:=Vector3(x,2.184,0.)
	if t<7.55:
		tripod.position=Vector3(-27.489,3.391,10.351)
		tripod.fov=31.
		target.x=x+8.45
	elif t<15.12:
		tripod.position=Vector3(x+17.,-2.14+sin(.491*t),15.65)
		tripod.fov=32.
		target.x+=1.94
	elif t<23.341:
		tripod.position=Vector3(44.,9.637+1.26*(t-15.12),45.86)
		tripod.fov=32.
		target+=Vector3(-9.12,-2.19,0)
	else:
		tripod.position=Vector3(41.884,6.47,15.654+(t-23.)*1.043)
		tripod.fov=36.
		target+=Vector3(-15.4,.0,.0)
	tripod.look_at(train.get_parent_node_3d().to_global(target))
	viewport.render_target_update_mode=SubViewport.UPDATE_ONCE
	var fade:=smoothstep(.096,.69,t)*(1.-smoothstep(30.24,31.78,t))
	screen.set_shader_parameter("lamp",fade)
	screen.set_shader_parameter("frame",float(frame))
	beam.material_override.set_shader_parameter("lamp",fade)
	spill.light_energy=fade*(7.3+.714*sin(frame*.455))
	house.light_energy=7.593-6.402*fade
