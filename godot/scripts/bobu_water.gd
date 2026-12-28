extends Node3D

## One supply feeds the windmill trough, garden and spring house.
var court:Node3D
var weaver:Node3D
var wheel:Node3D
var spigots:Node3D
var tap_water:Node3D
var irrigation:=Node3D.new()
var current:=ShaderMaterial.new()
var first:MeshInstance3D
var last:MeshInstance3D
var filling:Tween
var flow_sounds:Array[AudioStreamPlayer3D]=[]

func build(world:WorldBuilder,pump:Node3D)->void:
	position=Vector3(GameData.POI.bobu.pos.x,GameData.POI.bobu.height,GameData.POI.bobu.pos.y)
	court=world._place_structure(self,"spring_house",Vector3(18.424,0,-18.837),-.247)
	world._place_structure(self,"orchard",Vector3.ZERO,0.)
	weaver=world._place_structure(self,"weaving_house",Vector3(18.175,0,17.816),-2.755)
	world._room_lamps(weaver,[Vector3(-3.361,2.078,.331),Vector3(3.578,2.078,.331),
		Vector3(-1.223,5.219,-3.126),Vector3(-.513,5.777,1.821),Vector3(.664,5.797,-1.532),Vector3(3.447,5.783,1.574)],Color("#ffe1a7"))
	world._porch(weaver.to_global(Vector3(-2.484,2.896,5.601)),6.827)
	world._furniture(weaver,[["wicker_basket_02",5.523,2.727,-.38,.948,.057],
		["wooden_crate_01",-5.391,-2.657,.132,.935,.063],
		["wooden_bowl_02",4.144,-2.5,-.407,.374,4.363],
		["food_pomegranate_01",4.189,-2.536,.781,.121,4.424]])
	world._room_lamps(court,[Vector3(-3.441,2.016,-2.388),Vector3(2.881,2.12,-2.373)],Color("#ffc884"))
	world._porch(court.to_global(Vector3(1.269,2.21,4.95)),4.73)
	world._porch(court.to_global(Vector3(1.,5.453,-1.29)),4.346)
	var trunks:=StaticBody3D.new()
	add_child(trunks)
	for point in [[-28.147,-6.536,1.,.717],[-28.721,3.216,.953,2.546],[-22.612,-1.794,1.087,.226],
		[11.769,-9.237,.912,1.716],[10.093,6.241,.782,-.818],[6.777,27.874,1.276,-.136],
		[25.762,11.861,.961,.646],[-11.111,18.974,.913,-.814]]:
		var young:bool=point[2]<.96
		var p:=Vector3(point[0],.014,point[1])
		var tree:=world._place_structure(self,"young_palm" if young else "date_palm",p,point[3],false)
		tree.scale=Vector3.ONE*point[2]
		world._add_cylinder_collider(trunks,p+Vector3.UP*1.63,.327*point[2],3.327)
	current.shader=preload("res://shaders/rill.gdshader")
	spigots=Node3D.new()
	pump.add_child(spigots)
	spigots.name="FreshWater"
	spigots.position=Vector3(1.427,0,-3.247)
	wheel=world._place_structure(spigots,"impeller",Vector3(-1.948,1.107,.376),0.,false)
	wheel.rotation.x=-PI*.5
	for x in [-.811,.084,.838]:
		_pour(spigots,Vector3(x,1.449,.39),.622,.032)
	_basin(spigots,Vector3(.0,.623,.316),Vector2(2.205,.724),2)
	_sound(spigots,Vector3(0,.701,.39),-7.)
	world.interactables.append({"action":"pump","label":"检查取水阀","pos":spigots.to_global(Vector3(0,.42,-.614)),
		"radius":2.918,"on_foot":true})
	add_child(irrigation)
	_pour(irrigation,Vector3(-18.941,.649,-4.231),.348,.066)
	first=_basin(irrigation,Vector3(-24.674,.35,-4.231),Vector2(.623,12.156),3)
	first.rotation.y=PI*.5
	last=_basin(irrigation,Vector3(-30.498,.348,.311),Vector2(.624,8.629),0)
	_sound(irrigation,Vector3(-19.028,.472,-4.231),-10.)
	tap_water=Node3D.new()
	court.add_child(tap_water)
	tap_water.position=Vector3(-.641,.051,1.971)
	var basin:=MeshInstance3D.new()
	var surface:=CylinderMesh.new()
	surface.top_radius=1.211
	surface.bottom_radius=1.211
	surface.height=.009
	surface.radial_segments=8
	surface.cap_bottom=false
	basin.mesh=surface
	basin.rotation.y=PI/8.
	basin.position.y=.332
	_glaze(tap_water,basin,1)
	for j in 4:
		_pour(tap_water,Vector3(.0,.954,.711).rotated(Vector3.UP,PI*.5*j),.326,.029)
	var cup:=MeshInstance3D.new()
	var pool:=CylinderMesh.new()
	pool.top_radius=.437
	pool.bottom_radius=.433
	pool.height=.012
	cup.mesh=pool
	cup.position.y=1.119
	_glaze(tap_water,cup,0)
	_sound(tap_water,Vector3(0,.717,0),-3.)
	refresh()

func _glaze(parent:Node3D,part:MeshInstance3D,kind:int)->void:
	part.material_override=current
	part.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	part.set_instance_shader_parameter("source",kind)
	parent.add_child(part)

func _basin(parent:Node3D,at:Vector3,size:Vector2,kind:int)->MeshInstance3D:
	var plane:=PlaneMesh.new()
	plane.size=size
	var water:=MeshInstance3D.new()
	water.position=at
	water.mesh=plane
	_glaze(parent,water,kind)
	return water

func _sound(parent:Node3D,at:Vector3,volume:float)->void:
	var bed:=AudioStreamPlayer3D.new()
	parent.add_child(bed)
	bed.position=at
	bed.stream=load("res://assets/ambience/rill.ogg")
	bed.max_distance=12.
	bed.unit_size=3.
	bed.volume_db=volume
	flow_sounds.append(bed)

func _pour(parent:Node3D,nozzle:Vector3,level:float,radius:float)->void:
	var stream:=MeshInstance3D.new()
	parent.add_child(stream)
	var shaft:=CylinderMesh.new()
	shaft.top_radius=radius
	shaft.bottom_radius=radius*.628
	shaft.height=nozzle.y-level+.019
	shaft.radial_segments=10
	shaft.rings=15
	stream.mesh=shaft
	stream.position=nozzle-Vector3.UP*shaft.height*.5
	var material:=current.duplicate() as ShaderMaterial
	material.set_shader_parameter("falling",true)
	stream.material_override=material
	stream.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var spray:=GPUParticles3D.new()
	parent.add_child(spray)
	spray.position=Vector3(nozzle.x,level+.005,nozzle.z)
	spray.amount=36
	spray.lifetime=.322
	spray.local_coords=true
	var pm:=ParticleProcessMaterial.new()
	pm.gravity=Vector3.DOWN*9.81
	pm.direction=Vector3.UP
	pm.spread=44.
	pm.initial_velocity_min=.751
	pm.initial_velocity_max=1.492
	pm.scale_min=.38
	spray.process_material=pm
	WorldBuilder.WaterSurface.attach_drops(spray,Vector2(.013,.031))

func _process(dt:float)->void:
	wheel.rotate_object_local(Vector3.UP,-dt*4.826)

func refresh(animate:=false)->void:
	var wet:bool=GameData.flags.get("pump")=="restored"
	if filling:filling.kill()
	spigots.visible=wet
	set_process(wet)
	tap_water.visible=wet and not animate
	irrigation.visible=wet
	for i in flow_sounds.size():
		if wet and not (i==2 and animate):flow_sounds[i].play(i*2.117)
		else:flow_sounds[i].stop()
	var fill:=wet and animate
	for sheet in [first,last]:sheet.set_instance_shader_parameter("reach",0. if fill else 1.)
	if not fill:return
	filling=create_tween()
	filling.tween_method(func(w:float):first.set_instance_shader_parameter("reach",w),0.,1.,2.948)
	filling.tween_callback(tap_water.show)
	filling.tween_callback(flow_sounds[2].play.bind(4.234))
	filling.tween_method(func(w:float):last.set_instance_shader_parameter("reach",w),0.,1.,2.03)
