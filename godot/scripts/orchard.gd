extends Node3D

## Measurements of the three dry stone banks above the west road.
const ORIGIN:=Vector3(-212.5,6.245,112.5)
const RISE:=2.538
const BAY:=7.5
const STAIR:=[5.495,-3.716,-10.269]

static func contains(x:float,z:float)->bool:
	return x< -209. and x> -237. and absf(z-ORIGIN.z)<18.

static func shape(x:float,z:float,h:float,road:float)->float:
	var run:=ORIGIN.x-x
	var amount:=smoothstep(-7.5,-2.5,run)*(1.-smoothstep(22.5,32.5,run))
	amount*=(1.-smoothstep(17.5,32.5,absf(z-ORIGIN.z)))*smoothstep(5.45,7.624,road)
	# Each rise occupies exactly one 2.5 m terrain cell. The retaining
	# course fills its wedge, leaving the tread geometry accessible.
	return lerpf(h,ORIGIN.y+clampf(ceilf(run/BAY),0.,3.)*RISE,amount)

const TAP:=Vector3(7.753,3*RISE+1.103,-17.941)
const HEADS:=[-10.718,-5.607,.012,5.61,10.723]
const CYCLE:=26.
var wheel:Node3D
var dial:Node3D
var rotors:Array[Node3D]=[]
var sprinklers:Array[GPUParticles3D]=[]
var streams:Array[MeshInstance3D]=[]
var jet_water:=ShaderMaterial.new()
var soil:ShaderMaterial
var flow:=.0
var timer:=.0
var water:=.0
var pipes:Array[AudioStreamPlayer3D]=[]

func plant(world,grass_mesh:Mesh)->void:
	position=ORIGIN
	rotation.y=PI*.5
	soil=world.terrain_mat
	var terraces:Node3D=world._place_structure(self,"orchard_steps",Vector3.ZERO,0.)
	world._place_structure(self,"orchard_feed",Vector3.ZERO,.0)
	world._place_structure(self,"hives",Vector3.ZERO,.0)
	var cart:Node3D=world._place_structure(self,"harvest_cart",Vector3(-2.019,.0,1.461),.097)
	world._produce(cart,[["food_apple_01",-.629,.039,7],["food_apple_01",.211,.039,7]],.86)
	# Leave the carry lane between flights clear. Store picking gear
	# together on the outer terrace, away from the irrigation pipes.
	world._furniture(self,[["wooden_ladder_02",-1.426,-1.823,-.391,2.647,RISE],
		["wooden_crate_01",-3.138,-1.661,-.641,.968,RISE],
		["wicker_basket_02",-2.338,-2.621,.668,.739,RISE],
		["wooden_crate_01",2.611,.729,.198,1.041,.007],
		["wicker_basket_02",2.164,1.622,.242,.861,.009]])
	wheel=world._place_structure(self,"orchard_tap",TAP,0.,false)
	dial=world._place_structure(self,"header_pointer",Vector3(7.336,3*RISE+1.374,-18.141),0.,false)
	dial.rotation.z=2.11
	world.interactables.append({"pos":to_global(Vector3(TAP.x,3*RISE,TAP.z+.387)),
		"label":"开启果园喷灌","action":"irrigate","radius":1.945,"on_foot":true})
	for level in 3:
		for x in HEADS:
			if level==2 and x==5.61:continue
			var head:=Vector3(x,(level+1)*RISE+.637,-level*BAY-4.913)
			var rotor:Node3D=world._place_structure(self,"sprinkler",head,.931*x+1.276*level,false)
			rotors.append(rotor)
	set_process(false)
	terraces.get_child(0).set_instance_shader_parameter("terrace_cap",true)
	var trunks:=StaticBody3D.new()
	world.add_child(trunks)
	var bark:Material=world._make_pbr_mat("pine_bark",Color("#a49b84"),.914,.0,Vector3.ONE*.654)
	var canopy:=ShaderMaterial.new()
	canopy.shader=preload("res://shaders/foliage.gdshader")
	canopy.set_shader_parameter("branches",load("res://assets/textures/foliage/apple.jpg"))
	canopy.set_shader_parameter("opacity",load("res://assets/textures/foliage/apple_alpha.png"))
	world.vegetation.append(canopy)
	var branches:Array[Mesh]=[]
	var fruit:=[PackedVector3Array(),PackedVector3Array(),PackedVector3Array(),PackedVector3Array()]
	for style in 4:
		var mesh:=preload("res://scripts/trees.gd").new().apple(style,bark,canopy,fruit[style])
		branches.append(mesh)
	var scan:Node3D=world._find_model_scene("food_apple_01").instantiate()
	var apple:Mesh=scan.find_children("*","MeshInstance3D",true,false)[0].mesh
	var bounds:=apple.get_aabb()
	var stem:=Vector3(bounds.get_center().x,bounds.end.y-.008,bounds.get_center().z)
	var grass:Array[Transform3D]=[]
	var flowers:Array[Transform3D]=[]
	var rng:=RandomNumberGenerator.new()
	rng.seed=6389467
	for level in 3:
		var apples:Array[Transform3D]=[]
		var y:float=(level+1)*RISE
		for col in 6:
			if [level,col] in [[0,2],[2,4]]:continue
			var x:float=-13.124+5.235*col+rng.randf_range(-.393,.336)
			var z:float=-BAY*level-rng.randf_range(3.589,4.719)
			if level<2 and x>STAIR[level+1] and x<STAIR[level]:
				z-=1.035+level*.617
			var kind:int=[[3,0,0,2,0,1],[2,0,1,2,1,3],[0,2,3,1,2,1]][level][col]
			var pos:=Vector3(x,y,z)
			var size:=rng.randf_range(.849,1.139)
			var tree:=MeshInstance3D.new()
			tree.mesh=branches[kind]
			tree.transform=Transform3D(Basis(Vector3.UP,rng.randf()*TAU).scaled(Vector3.ONE*size),pos)
			tree.visibility_range_end=246.
			tree.visibility_range_end_margin=14.
			terraces.add_child(tree)
			world._add_cylinder_collider(trunks,tree.global_position+Vector3.UP*.916,.208*size,1.844)
			for tip:Vector3 in fruit[kind]:
				if rng.randf()<.196:continue
				var axis:=Basis(Vector3.UP,rng.randf()*TAU)*Basis(Vector3.RIGHT,rng.randf_range(-.442,.442))
				axis=axis.scaled(Vector3.ONE*rng.randf_range(.827,1.215))
				apples.append(Transform3D(axis,tree.to_global(tip)-axis*stem))
			for j in rng.randi_range(2,9):
				var p:=tree.global_position+Vector3.FORWARD.rotated(Vector3.UP,rng.randf()*TAU)*rng.randf_range(.354,1.452)
				var axis:=Basis(Vector3.UP,rng.randf()*TAU)*Basis(Vector3.RIGHT,rng.randf_range(.992,2.88))
				apples.append(Transform3D(axis,p+Vector3.UP*.042-axis*bounds.get_center()))
			for i in 97:
				var p:=pos+Vector3.FORWARD.rotated(Vector3.UP,rng.randf()*TAU)*rng.randf_range(.223,1.843)
				if -p.z-level*BAY<2.667:continue
				var axis:=Basis(Vector3.UP,rng.randf()*TAU)
				var xf:=Transform3D(axis.scaled(Vector3.ONE*rng.randf_range(.479,1.283)),terraces.to_global(p))
				if i%37==0:flowers.append(xf)
				else:grass.append(xf)
		world._spawn_mm("OrchardFruit",apple,apples,true,38.)
	scan.free()
	for i in 860:
		var level:=rng.randi_range(0,2)
		var x:=rng.randf_range(-15.32,15.47)
		var z:=rng.randf_range(.298,1.14)-level*BAY
		if absf(x-STAIR[level])<1.213:continue
		if level==0 and (x> -4. and x<3.6 or x>8.39 and x<11.922 or x< -9.175):continue
		var orientation:=Basis(Vector3.UP,rng.randf()*TAU)
		var size:=rng.randf_range(.388,1.509)
		var at:=to_global(Vector3(x,RISE*level,z))
		grass.append(Transform3D(orientation.scaled(Vector3.ONE*size),at))
	world._spawn_chunks("Grass",grass_mesh,grass,false,62.)
	world._spawn_model_mm("flower_gazania",flowers,false,63.)

func _spin(i:int)->float:
	return 2.989+.281*(i%4)

func _attach_jets()->void:
	# Share the short water column. It breaks up into world-space drops
	# that keep travelling after the valve shuts and the arm stops.
	var column:=CylinderMesh.new()
	column.top_radius=1.
	column.bottom_radius=1.
	column.height=1.
	column.cap_top=false
	column.cap_bottom=false
	column.rings=18
	column.radial_segments=8
	jet_water.shader=preload("res://shaders/sprinkler.gdshader")
	jet_water.render_priority=3
	column.material=jet_water
	var jet:=ParticleProcessMaterial.new()
	jet.direction=Vector3(1.,.446,-.151)
	jet.spread=5.3
	jet.gravity=Vector3.DOWN*9.81
	jet.scale_min=.492
	jet.scale_max=1.179
	for i in rotors.size():
		var rotor:=rotors[i]
		for side in [-1.,1.]:
			var core:=MeshInstance3D.new()
			core.mesh=column
			core.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			core.visibility_range_end=39.
			core.extra_cull_margin=.54
			core.layers=WorldBuilder.WaterSurface.WATER_LAYER
			core.visible=false
			core.rotation.y=PI if side<0 else 0.
			rotor.add_child(core)
			core.set_instance_shader_parameter("spin",_spin(i))
			streams.append(core)
			var emitter:=GPUParticles3D.new()
			emitter.emitting=false
			emitter.amount=409
			emitter.lifetime=.684
			emitter.visibility_aabb=AABB(Vector3(-3.7,-1.4,-3.7),Vector3(7.4,2.5,7.4))
			emitter.process_material=jet
			WorldBuilder.WaterSurface.attach_drops(emitter,Vector2(.012,.041))
			rotor.add_child(emitter)
			emitter.position=Vector3(.181*side,.029,0.)
			emitter.rotation.y=core.rotation.y
			sprinklers.append(emitter)
		if absf(rotor.position.x)<.1 or absf(rotor.position.x)>10.:
			var hiss:=AudioStreamPlayer3D.new()
			hiss.stream=load("res://assets/ambience/rill.ogg")
			hiss.max_distance=13.
			hiss.unit_size=3.36
			rotor.add_child(hiss)
			pipes.append(hiss)

func toggle()->void:
	if sprinklers.is_empty():_attach_jets()
	timer=CYCLE if timer<=0. else .0
	set_process(true)

func _process(dt:float)->void:
	timer=maxf(timer-dt,0.)
	var before:=flow
	flow=move_toward(flow,1. if timer>0. else 0.,dt*1.21)
	if flow!=before:
		wheel.rotation.z=flow*8.092
		dial.rotation.z=2.11-flow*3.678
		var jet:=sprinklers[0].process_material as ParticleProcessMaterial
		jet.initial_velocity_min=3.672*flow
		jet.initial_velocity_max=5.351*flow
		jet_water.set_shader_parameter("pressure",flow)
		if (flow>.076)!=(before>.076):
			for stream in streams:stream.visible=flow>.076
			for emitter in sprinklers:emitter.emitting=flow>.076
		for i in pipes.size():
			var hiss:=pipes[i]
			hiss.volume_db=linear_to_db(.398*maxf(.001,flow))
			if flow==0.:hiss.stop()
			elif before==0.:hiss.play(.336*i)
	if flow>0.:
		for i in rotors.size():
			rotors[i].rotate_y(dt*flow*_spin(i))
	water=move_toward(water,1. if flow>.18 else 0.,dt*(.167 if flow>.18 else .021))
	soil.set_shader_parameter("irrigation",water)
	if is_zero_approx(water) and is_zero_approx(flow) and timer==0.:set_process(false)


func fringe(world,gravel:Array,scrub:Array,verge:Array,petals:Array)->void:
	# Stones tumble off both ends of each bench. The lane in front of
	# the weighing cart and the stair plinths are kept clear by traffic.
	var rng:=RandomNumberGenerator.new()
	rng.seed=827622
	for i in 212:
		var point:=Vector3(rng.randf_range(-16.,16.),0.,rng.randf_range(.3,3.362))
		if i<142:
			point.x=rng.randf_range(15.669,28.296)*(-1 if i%2 else 1)
			point.z=rng.randf_range(-25.43,3.91)
		elif i<180:
			point.z=rng.randf_range(-28.32,-21.138)
			if absf(point.x-7.648)<1.74:continue
		elif point.x> -4.201 and point.x<7.15:continue
		var site:=to_global(point)
		var size:=rng.randf_range(.347,1.271)
		for j in rng.randi_range(5,19):
			var at:=site+Vector3.RIGHT.rotated(Vector3.UP,rng.randf()*TAU)*rng.randf_range(.093,2.154)
			var local:=to_local(at)
			if local.z<.4 and absf(local.x)<15.806 and local.z> -21.6:continue
			if local.z>=.4 and absf(local.x)<15.591:
				if local.x> -4.252 and local.x<7.026:continue
				if local.z<2.43 and (local.x< -9.08 or local.x>8.317):continue
			if world.road_distance(at.x,at.z)<3.493:continue
			at.y=world.height_at(at.x,at.z)
			var up:Vector3=world.normal_at(at.x,at.z,.181)
			if up.y<.631:continue
			var stance:Basis=world._align_to_normal(up,rng.randf()*TAU)
			if j%4!=1:
				var width:=rng.randf_range(.068,.597)*size*(.476 if local.z>.0 else 1.)
				world.Landforms.scatter(gravel,at,stance,width)
				continue
			var scale_by:=size*rng.randf_range(.478,1.74)
			var plant_at:=Transform3D(stance.scaled(Vector3.ONE*scale_by),at-Vector3.UP*.058)
			if i%7==3:petals.append(plant_at)
			elif i%3==2:scrub.append(plant_at)
			else:verge.append(plant_at)
