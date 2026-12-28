extends Node3D

## A mechanical sweep samples passing vehicles at their last bearing.
## The map keeps the measured positions until the antenna comes around.
const RANGE:=320.
const PERIOD:=4.6
const DIAL:=Vector3(0,1.301,-1.368)
var aerial:Node3D
var sweep:=.0
var patrol_time:=.0
var posts:Array[Node3D]=[]
var beams:Array[Node3D]=[]
var bulbs:StandardMaterial3D
var screen:=ShaderMaterial.new()
var contacts:=PackedVector2Array()
var last_phase:=PackedFloat32Array()
var radio:=AudioStreamPlayer3D.new()
var combat:CombatSystem

func build(battle:CombatSystem)->void:
	combat=battle
	var world:=battle.world
	var gate:=world.get_node("LadoTown/utilities") as Node3D
	position=Vector3(-2.524,7.648,-1.427)
	rotation.y=PI*1.125-.067
	aerial=world._place_structure(self,"watch_array",Vector3(0,4.391,0),0,false)
	var globe:=SphereMesh.new()
	globe.radius=.319
	globe.height=.638
	globe.radial_segments=56
	globe.rings=24
	screen.shader=preload("res://shaders/watch_face.gdshader")
	globe.material=screen
	var face:=MeshInstance3D.new()
	face.mesh=globe
	face.scale.z=.172
	face.rotation.x=-.316
	face.position=DIAL+face.basis.z.normalized()*.073
	face.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	face.visibility_range_end=35.
	add_child(face)
	world._room_lamps(self,[Vector3(-.581,1.677,-1.251)],Color("#ffdc9b"))
	var lamp:=get_child(-1) as OmniLight3D
	lamp.omni_range=3.12
	lamp.light_energy=1.67
	var glow:=OmniLight3D.new()
	glow.position=DIAL+Vector3(.0,.012,.327)
	glow.light_color=Color("#69ff92")
	glow.omni_range=.983
	glow.light_energy=.473
	add_child(glow)
	radio.position=Vector3(1.514,1.011,.326)
	radio.stream=load("res://assets/ambience/relay.ogg")
	radio.unit_size=1.478
	radio.max_distance=15.
	radio.volume_db=-8.1
	add_child(radio)
	world.interactables.append({"action":"watch","label":"接入北门警戒频段","pos":to_global(Vector3(0,0,-.841)),
		"on_foot":true,"radius":1.931})
	bulbs=world._finishes.filament.duplicate()
	bulbs.emission_enabled=true
	bulbs.emission=Color("#ffeece")
	for x in [-3.354,3.354]:
		var fixture:=world._place_structure(gate,"yard_lamp",Vector3(x,6.578,-30.036),PI,false)
		posts.append(fixture)
		var metal:=fixture.get_child(0) as MeshInstance3D
		for j in metal.mesh.get_surface_count():
			if metal.get_surface_override_material(j)==world._finishes.filament:
				metal.set_surface_override_material(j,bulbs)
		_searchlight(fixture,world)
	contacts.resize(battle.enemies.size())
	contacts.fill(Vector2.INF)
	last_phase.resize(contacts.size())
	last_phase.fill(-1.)

func _searchlight(fixture:Node3D,world:WorldBuilder)->void:
	var axis:=Node3D.new()
	axis.rotation=Vector3(-.296,PI,0)
	axis.position.y=.824
	fixture.add_child(axis)
	beams.append(axis)
	var lamp:=SpotLight3D.new()
	lamp.position.z=-.435
	lamp.spot_range=44.
	lamp.spot_angle=8.13
	lamp.spot_angle_attenuation=1.48
	lamp.spot_attenuation=.923
	lamp.light_energy=39.711
	lamp.light_color=Color("#ffedc6")
	lamp.light_volumetric_fog_energy=.027
	lamp.shadow_enabled=true
	lamp.shadow_bias=.035
	lamp.distance_fade_enabled=true
	lamp.distance_fade_shadow=73.
	lamp.distance_fade_begin=96.
	lamp.distance_fade_length=26.
	axis.add_child(lamp)
	var cone:=MeshInstance3D.new()
	var shape:=BoxMesh.new()
	shape.size=Vector3(14.,14.,44.)
	var mist:=ShaderMaterial.new()
	mist.shader=preload("res://shaders/lantern_beam.gdshader")
	mist.set_shader_parameter("haze",world.water.mats[0].get_shader_parameter("water_noise"))
	mist.set_shader_parameter("spread",.141)
	mist.set_shader_parameter("core",.237)
	mist.set_shader_parameter("extent",44.)
	mist.set_shader_parameter("strength",.841)
	shape.material=mist
	cone.mesh=shape
	cone.position.z=-22.
	cone.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	axis.add_child(cone)

func link(hud:HudController)->void:
	radio.play()
	if GameData.flags.has("watch"):
		GameData.flags.erase("watch")
		hud.show_toast("已断开北门警戒频段")
	else:
		GameData.flags.watch=true
		hud.show_toast("已接入北门警戒频段   ·   N  沿线全图查看回波")

func _process(dt:float)->void:
	if not aerial:return
	patrol_time+=dt
	var intensity:=smoothstep(.063,.57,combat.world.night)
	bulbs.emission_energy_multiplier=11.*intensity
	for j in posts.size():
		var side:float=1. if j==1 else -1.
		posts[j].rotation.y=PI-.237*side+sin(patrol_time*(.409+.077*side)+side)*.431
		beams[j].visible=intensity>.008
		(beams[j].get_child(0) as SpotLight3D).light_energy=39.711*intensity
	var advance:=dt*TAU/PERIOD
	sweep=fposmod(sweep+advance,TAU)
	aerial.global_rotation=Vector3(0,PI-sweep,0)
	var pivot:=Vector2(global_position.x,global_position.z)
	var readings:=PackedVector4Array()
	for i in contacts.size():
		var foe:Dictionary=combat.enemies[i]
		if not foe.alive or foe.kind=="shark" and not foe.node.model.visible or foe.kind=="mane" and not GameData.flags.has("breach"):
			contacts[i]=Vector2.INF
			last_phase[i]=-1.
			continue
		var p:Vector3=foe.node.global_position
		var pos:=Vector2(p.x,p.z)
		var delta:=pos-pivot
		# Test the relative angle so a vehicle moving against the sweep
		# cannot slip between samples, even on a slow frame.
		var phase:=fposmod(sweep-atan2(delta.x,-delta.y),TAU)
		if last_phase[i]<.0 or last_phase[i]-phase>PI:
			contacts[i]=pos if delta.length()<RANGE else Vector2.INF
		last_phase[i]=phase
		if not contacts[i].is_finite() or readings.size()==16:continue
		var point:=(contacts[i]-pivot)/RANGE
		var fade:=.387+.613*exp(-phase*.517)
		readings.append(Vector4(point.x,-point.y,fade,1.42 if foe.cfg.boss else .881))
	screen.set_shader_parameter("echoes",readings.size())
	readings.resize(16)
	screen.set_shader_parameter("returns",readings)
	screen.set_shader_parameter("bearing",sweep)
	screen.set_shader_parameter("linked",GameData.flags.has("watch"))
