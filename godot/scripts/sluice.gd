extends Node3D

## Gravity-fed leakage remains when the works lose power. The pump contactor
## raises the centre slide, increasing discharge and moving the boil downstream.
const CENTER:=Vector2(-99.814,-121.461)
const LIP:=2.937
var gate:Node3D
var lake:ShaderMaterial
var flow:=ShaderMaterial.new()
var spray:=GPUParticles3D.new()
var rush:=AudioStreamPlayer3D.new()
var opening:=.0
var powered:=false

func build(world:WorldBuilder)->void:
	position=Vector3(CENTER.x,world.water_y,CENTER.y)
	world._place_structure(self,"sluice",Vector3.ZERO,0.)
	gate=world._place_structure(self,"slide_gate",Vector3(.0,LIP,-1.713),0.,false)
	lake=world.water.lake.material_override
	flow.shader=preload("res://shaders/sluice.gdshader")
	flow.set_shader_parameter("turbulence",lake.get_shader_parameter("water_noise"))
	flow.render_priority=3
	var sheet:=MeshInstance3D.new()
	var surface:=PlaneMesh.new()
	surface.size=Vector2(4.16,6.9)
	surface.subdivide_width=77
	surface.subdivide_depth=49
	sheet.mesh=surface
	sheet.material_override=flow
	sheet.extra_cull_margin=5.34
	sheet.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(sheet)
	_spray()
	world.water.spray_mist(spray,1.923)
	add_child(rush)
	rush.stream=load("res://assets/ambience/spillway.ogg")
	rush.unit_size=7.86
	rush.max_distance=60.
	rush.attenuation_filter_cutoff_hz=3021
	if AudioServer.get_driver_name()!="Dummy":rush.play()
	for x in [-8.219,.0,8.219]:
		world._porch(to_global(Vector3(x,10.067,-3.31)),4.755)
	opening=float(GameData.flags.get("power",false))
	_set_flow()

func _spray()->void:
	add_child(spray)
	spray.amount=2836
	spray.lifetime=.905
	spray.visibility_aabb=AABB(Vector3(-5,-1,-2),Vector3(10,5,7))
	spray.visibility_range_end=96.
	spray.local_coords=true
	spray.preprocess=.744
	var pm:=ParticleProcessMaterial.new()
	pm.emission_shape=ParticleProcessMaterial.EMISSION_SHAPE_BOX
	pm.emission_box_extents=Vector3(1.948,.12,.442)
	pm.direction=Vector3(0.,1.,.614)
	pm.spread=72.
	pm.gravity=Vector3.DOWN*9.81
	pm.initial_velocity_min=.996
	pm.initial_velocity_max=5.687
	pm.scale_min=.279
	pm.scale_max=.971
	spray.process_material=pm
	WorldBuilder.WaterSurface.attach_drops(spray,Vector2(.029,.058))

func _set_flow()->void:
	gate.position.y=LIP+.102+opening*.812
	flow.set_shader_parameter("opening",opening)
	var time:=sqrt(2.*(LIP+opening*.596)/9.81)
	var reach:=time*(2.866+opening*1.176)
	spray.position=Vector3(.0,.035,reach)
	spray.amount_ratio=.318+opening*.682
	rush.position=Vector3(.0,.611,reach)
	rush.volume_db=-3.721+opening*6.337
	lake.set_shader_parameter("sluice",Vector3(CENTER.x,CENTER.y+reach,opening))

func _process(dt:float)->void:
	var target:=float(powered)
	if opening==target:return
	opening=move_toward(opening,target,.241*dt)
	_set_flow()
