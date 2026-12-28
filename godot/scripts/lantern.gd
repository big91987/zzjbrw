extends Node3D

## Position the rotating two-panel optic relative to its fixed bearing.
## The lens motors depend on the generator, not the automatic street lights.
var cab:Node3D
var drum:Node3D
var filament:StandardMaterial3D
var beams:=Node3D.new()
var scatter:=ShaderMaterial.new()
var spin:=0.
var live:=false
var source:=OmniLight3D.new()
var drive:=AudioStreamPlayer3D.new()
var bearings:=AudioStreamPlayer3D.new()

func build(world:WorldBuilder)->void:
	cab=world._place_structure(self,"intake",Vector3(world.INTAKE.x,world.water_y,world.INTAKE.y),world.INTAKE_YAW)
	world._place_structure(cab,"aqueduct",Vector3.ZERO,0.)
	var inside:=world._place_structure(cab,"keeper",Vector3.ZERO,0.)
	inside.get_child(0).visibility_range_end=79.
	world._furniture(cab,[["painted_wooden_chair_01",-1.214,-.327,PI*.53,.938,7.397],
		["vintage_electric_kettle",.625,2.302,-.438,.372,8.239]])
	drum=world._place_structure(cab,"fresnel",Vector3(0,13.276,0),0.,false)
	var metal:=drum.get_child(0) as MeshInstance3D
	filament=world._finishes.filament.duplicate()
	filament.emission_enabled=true
	filament.emission=Color("#ffe2a1")
	for j in metal.mesh.get_surface_count():
		if metal.get_surface_override_material(j)==world._finishes.filament:
			metal.set_surface_override_material(j,filament)
	drum.add_child(beams)
	drum.add_child(source)
	source.light_color=Color("#ffde9b")
	source.omni_range=5.831
	source.distance_fade_enabled=true
	source.distance_fade_begin=81.
	source.distance_fade_length=37.
	source.light_size=.317
	scatter.shader=preload("res://shaders/lantern_beam.gdshader")
	scatter.set_shader_parameter("haze",world.water.mats[0].get_shader_parameter("water_noise"))
	var volume:=BoxMesh.new()
	volume.size=Vector3(20.,20.,143.)
	volume.material=scatter
	for yaw:float in [0.,PI]:
		var arm:=Node3D.new()
		beams.add_child(arm)
		arm.rotation=Vector3(-.148,yaw,0.)
		var beam:=MeshInstance3D.new()
		arm.add_child(beam)
		beam.mesh=volume
		beam.position.z=-volume.size.z*.5
		beam.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		var spot:=SpotLight3D.new()
		arm.add_child(spot)
		spot.position.z=-2.615
		spot.spot_range=139.
		spot.spot_angle=5.37
		spot.spot_angle_attenuation=1.587
		spot.spot_attenuation=.866
		spot.light_color=Color("#ffdfa7")
		spot.light_energy=80.5
		spot.light_volumetric_fog_energy=.007
		spot.shadow_enabled=true
		spot.shadow_bias=.038
		spot.shadow_normal_bias=1.246
		spot.distance_fade_enabled=true
		spot.distance_fade_begin=179.
		spot.distance_fade_length=34.
		spot.distance_fade_shadow=159.
	drum.add_child(bearings)
	bearings.stream=load("res://assets/ambience/clockwork.ogg")
	bearings.max_distance=21.
	bearings.unit_size=3.654
	bearings.volume_db=-5.15
	cab.add_child(drive)
	drive.position=Vector3(.046,12.626,1.581)
	drive.stream=load("res://assets/ambience/relay.ogg")
	drive.unit_size=2.872
	drive.max_distance=16.
	drive.volume_db=-4.12
	world.interactables.append({"action":"lantern","label":"检查航标灯开关",
		"pos":cab.to_global(Vector3(.025,11.584,1.291)),"radius":2.049,"on_foot":true})
	world._porch(cab.to_global(Vector3(12.712,7.143,2.028)),4.33)
	world._porch(cab.to_global(Vector3(32.341,7.147,2.028)),5.21)
	world._porch(cab.to_global(Vector3(3.981,10.1,0)),4.361)
	world._porch(cab.to_global(Vector3(34.064,7.176,2.231)),3.814)
	world._porch(cab.to_global(Vector3(41.046,4.206,-1.143)),3.421)
	power(GameData.flags.has("beacon"))

func power(enabled:bool)->void:
	live=enabled
	beams.visible=enabled
	source.visible=enabled
	source.light_energy=4.614
	filament.emission_energy_multiplier=13.614 if enabled else .0

func toggle(hud:HudController)->void:
	if AudioServer.get_driver_name()!="Dummy":drive.play()
	if not GameData.flags.get("power",false):
		hud.show_banner("指针没动","电缆通往北岸。两座冷却塔旁边的变电所里，有一把总闸。",Color("#f2d393"))
		return
	power(not live)
	if live:
		GameData.flags.beacon=true
		hud.show_banner("航标灯重新点亮","每隔七秒，一束光扫过断桥。",Color("#f2d393"))
	else:
		GameData.flags.erase("beacon")
		hud.show_toast("航标灯已关闭")

func _process(dt:float)->void:
	spin=move_toward(spin,PI/7. if live else 0.,dt*(.491 if live else .27))
	if spin>0.:
		drum.rotate_y(dt*spin)
		bearings.pitch_scale=.42+.58*spin*7./PI
		if not bearings.playing and AudioServer.get_driver_name()!="Dummy":bearings.play()
	elif bearings.playing:bearings.stop()
