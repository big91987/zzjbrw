extends Node3D

## A bridge clears the turret when parked. Only lower the torch onto the
## actual right skirt when the tracks are still and the tank is in the bay.
const PARK:=Vector3(3.237,4.39,-2.21)
const DROP:=.904
const TIP:=Vector3(-.318,-.455,.0)
const TRAVEL:=1.291
const DOWN:=2.238
const UP:=3.956
var fan:Node3D
var bridge:Node3D
var carriage:Node3D
var ram:Array[Node3D]=[]
var torch:Node3D
var clock:=.0
var stroke:=.0
var head:=PARK
var vehicle:TankController
var at_rest:=Transform3D.IDENTITY
var spark:=GPUParticles3D.new()
var arc:=OmniLight3D.new()
var glow:=MeshInstance3D.new()
var noise:=AudioStreamPlayer3D.new()
var returning:=false
var travel_back:=.0

func build(world:WorldBuilder)->void:
	fan=world._place_structure(self,"extractor",Vector3(0,5.16,6.338),0.,false)
	var room:=world._place_structure(self,"motor_tools",Vector3.ZERO,.0)
	room.get_child(0).visibility_range_end=61.
	world._furniture(self,[["painted_wooden_chair_01",9.442,1.999,-2.82,.938,3.315]])
	world._room_lamps(self,[Vector3(8.603,2.562,1.342),Vector3(8.639,2.52,-3.558)],Color("#ffeece"))
	world._room_lamps(self,[Vector3(8.646,5.577,-3.14),Vector3(8.737,5.577,1.446)],Color("#ffdbac"))
	for i in GameData.COATS.size():
		var tag:=world._place_structure(self,"coat_sample",Vector3(8.691+(i-2.5)*.339,4.751,-5.003),0.,false)
		tag.rotation.x=-.213
		var enamel:=TankController.Scout.steel("paint",Color.WHITE)
		TankController.Scout.enamel(enamel,GameData.COATS.keys()[i])
		enamel.set_shader_parameter("sample_scale",3.67)
		var coupon:=tag.get_child(0) as MeshInstance3D
		coupon.material_override=enamel
		coupon.set_instance_shader_parameter("raised",1.62)
	world.interactables.append({"action":"paint","pos":to_global(Vector3(8.691,3.307,-4.034)),
			"radius":1.94,"on_foot":true,"label":"调配战车涂装"})
	bridge=world._place_structure(self,"welding_bridge",Vector3(.0,PARK.y,PARK.z),0,false)
	carriage=world._place_structure(bridge,"welding_carriage",Vector3(PARK.x,0,0),0,false)
	for i in 4:
		var piston:=world._place_structure(carriage,"welding_ram",Vector3.DOWN*DROP,0,false)
		var r:=1.-.138*i
		piston.scale=Vector3(r,1.,r)
		ram.append(piston)
	torch=world._place_structure(carriage,"welding_torch",Vector3.DOWN*DROP,0,false)
	_fit_torch()

func _fit_torch()->void:
	var wand:=Node3D.new()
	wand.position=TIP
	torch.add_child(wand)
	wand.add_child(noise)
	noise.stream=load("res://assets/ambience/arc_weld.ogg")
	noise.volume_db=-6.1
	noise.max_distance=32.
	noise.unit_size=4.4
	wand.add_child(arc)
	arc.omni_range=4.187
	arc.light_color=Color("#9ad9ff")
	arc.light_size=.063
	arc.position=Vector3(.071,.124,.0)
	arc.hide()
	var plane:=QuadMesh.new()
	plane.size=Vector2.ONE*1.117
	var plasma:=ShaderMaterial.new()
	plasma.shader=preload("res://shaders/weld.gdshader")
	plane.material=plasma
	glow.mesh=plane
	glow.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	glow.position=Vector3(.016,.02,.0)
	wand.add_child(glow)
	glow.hide()
	spark.emitting=false
	spark.amount=146
	spark.lifetime=.462
	spark.visibility_aabb=AABB(-Vector3.ONE*3.,Vector3.ONE*6.)
	spark.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	spark.transform_align=GPUParticles3D.TRANSFORM_ALIGN_Z_BILLBOARD_Y_TO_VELOCITY
	var pm:=ParticleProcessMaterial.new()
	pm.direction=Vector3(.82,.556,.0)
	pm.spread=71.
	pm.initial_velocity_min=1.87
	pm.initial_velocity_max=5.826
	pm.gravity=Vector3.DOWN*12.643
	pm.scale_min=.322
	pm.scale_max=1.182
	spark.process_material=pm
	var metal:=QuadMesh.new()
	metal.size=Vector2(.014,.133)
	var glow_mat:=ShaderMaterial.new()
	glow_mat.shader=preload("res://shaders/cinders.gdshader")
	metal.material=glow_mat
	spark.draw_pass_1=metal
	wand.add_child(spark)

func service(tank:TankController)->void:
	GameData.resupply_full()
	if vehicle or absf(tank.speed)>.39:return
	var p:=_seam(tank,.0)
	if absf(p.x-TIP.x)>3.638 or absf(p.z)>4.664 or p.y<1.12 or p.y>1.61:return
	vehicle=tank
	at_rest=tank.global_transform
	clock=.0
	returning=false
	travel_back=.0

func _seam(tank:TankController,offset:float)->Vector3:
	return to_local(tank.hull.to_global(Vector3(1.711,1.262,.428+offset)))

func _process(dt:float)->void:
	if fan:fan.rotate_z(dt*2.053)
	if not vehicle:return
	clock+=dt
	if not returning and (clock>=UP or absf(vehicle.speed)>.643 or at_rest.origin.distance_to(vehicle.position)>.178 or at_rest.basis.z.dot(vehicle.basis.z)<.993):
		returning=true
		if clock<UP-.04:noise.stop()
	if returning:
		stroke=move_toward(stroke,.0,dt*3.27)
		if stroke<=.0:
			travel_back+=dt
			head=head.lerp(PARK,1.-exp(-dt*(5.78+travel_back*6.)))
			if travel_back>.806:
				head=PARK
				vehicle=null
	else:
		var pt:=_seam(vehicle,lerpf(-.192,.192,smoothstep(DOWN,UP,clock)))
		var target:=Vector3(pt.x-TIP.x,PARK.y,pt.z)
		head=PARK.lerp(target,smoothstep(.0,TRAVEL,clock))
		stroke=(PARK.y-DROP+TIP.y-pt.y)*smoothstep(TRAVEL,DOWN,clock)
		if clock>=DOWN-.403 and clock-dt<DOWN-.403:noise.play()
	bridge.position.z=head.z
	carriage.position.x=head.x
	for i in ram.size():
		ram[i].position.y=-DROP-stroke*(i+1)*.25
	torch.position.y=-DROP-stroke
	var active:=clock>=DOWN and not returning
	arc.visible=active
	glow.visible=active
	spark.emitting=active
	if active:arc.light_energy=4.473+.738*sin(clock*51.4)+.383*sin(clock*77.1)
