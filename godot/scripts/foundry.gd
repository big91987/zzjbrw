extends Node3D

## One order per mould. No money changes hands until a cooled plate is taken.
const AXLE:=Vector3(-4.949,2.632,-9.622)
const PAN:=Vector3(-2.925,.991,-9.622)
const LIP:=Vector3(1.404,.779,0)
const PRICE:int=GameData.OFFERS.foundry.armor
const FIRST:=1.629
const LAST:=4.785
const DONE:=8.884
var ladle:Node3D
var plate:Node3D
var jet:=MeshInstance3D.new()
var channel:=MeshInstance3D.new()
var stream:ShaderMaterial
var liquid:ShaderMaterial
var cast:ShaderMaterial
var age:=-1.
var console:Dictionary
var flare:=OmniLight3D.new()
var heat:=OmniLight3D.new()
var sparks:=GPUParticles3D.new()
var steam:GPUParticles3D
var sound:=AudioStreamPlayer3D.new()

func build(world:WorldBuilder)->void:
	world._place_structure(self,"foundry_works",Vector3.ZERO,.0)
	ladle=world._place_structure(self,"ladle",AXLE,.0,false)
	plate=world._place_structure(self,"cast_armour",PAN,.0,false)
	cast=_metal(0)
	plate.get_child(0).material_override=cast
	var pool:=MeshInstance3D.new()
	var disc:=CylinderMesh.new()
	disc.height=.038
	disc.top_radius=.754
	disc.bottom_radius=.754
	disc.radial_segments=42
	pool.mesh=disc
	liquid=_metal(1)
	pool.material_override=liquid
	pool.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	ladle.add_child(pool)
	# The skin across the pouring lip has to meet both the level pool and
	# the falling stream, including when the mouth is seen from the side.
	var lip:=BoxMesh.new()
	lip.size=Vector3(.762,.059,.234)
	channel.mesh=lip
	channel.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	channel.position=Vector3(1.049,.842,.0)
	channel.rotation.z=-.157
	channel.material_override=_metal(3)
	ladle.add_child(channel)
	var path:=CylinderMesh.new()
	path.radial_segments=13
	path.rings=33
	path.top_radius=1.
	path.bottom_radius=1.
	path.height=1.
	jet.mesh=path
	jet.extra_cull_margin=3.
	jet.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	stream=_metal(2)
	jet.material_override=stream
	add_child(jet)
	world._room_lamps(self,[Vector3(-3.37,5.158,-7.061),Vector3(2.964,5.158,-12.612),
			Vector3(2.964,5.148,-6.738),Vector3(-3.791,2.986,3.417)],Color("#ffdfb1"))
	for lamp in [flare,heat]:
		add_child(lamp)
		lamp.light_color=Color("#ff7423")
		lamp.light_size=.179
		lamp.omni_range=5.1 if lamp==flare else 7.16
		lamp.distance_fade_enabled=true
		lamp.distance_fade_begin=24.
		lamp.distance_fade_length=16.
	heat.position=PAN+Vector3.UP*.346
	add_child(sound)
	sound.position=PAN+Vector3.UP*.346
	sound.max_distance=28.
	sound.unit_size=5.1
	sound.stream=load("res://assets/ambience/iron_pour.ogg")
	add_child(sparks)
	_splash()
	console={"action":"foundry","pos":to_global(Vector3(-.896,.191,-9.993)),"radius":2.327,
		"label":"","on_foot":true}
	world.interactables.append(console)
	# A pour in progress finishes while the hunter is away. There is still
	# exactly one piece in the tray and the buyer can come back with the fee.
	_rest(GameData.flags.get("casting",false))

func _metal(part:int)->ShaderMaterial:
	var finish:=ShaderMaterial.new()
	finish.shader=preload("res://shaders/molten.gdshader")
	finish.set_shader_parameter("part",part)
	finish.set_shader_parameter("scale_map",load("res://assets/textures/rust_coarse_01/roughness.jpg"))
	return finish

func _splash()->void:
	sparks.emitting=false
	sparks.amount=223
	sparks.lifetime=.526
	sparks.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	sparks.visibility_aabb=AABB(-Vector3.ONE*3.,Vector3.ONE*6.)
	sparks.transform_align=GPUParticles3D.TRANSFORM_ALIGN_Z_BILLBOARD_Y_TO_VELOCITY
	var pm:=ParticleProcessMaterial.new()
	pm.direction=Vector3(.361,1.,.0)
	pm.spread=75.
	pm.initial_velocity_min=1.59
	pm.initial_velocity_max=6.617
	pm.gravity=Vector3.DOWN*15.721
	pm.scale_min=.269
	pm.scale_max=1.09
	sparks.process_material=pm
	var dots:=QuadMesh.new()
	dots.size=Vector2(.017,.164)
	var mat:=ShaderMaterial.new()
	mat.shader=preload("res://shaders/cinders.gdshader")
	dots.material=mat
	sparks.draw_pass_1=dots

func _rest(ready_to_lift:bool)->void:
	age=-1.
	ladle.rotation.z=.0
	liquid.set_shader_parameter("tilt",.0)
	liquid.set_shader_parameter("level",.487)
	cast.set_shader_parameter("heat",.0)
	plate.position=PAN+Vector3.UP*.039
	plate.visible=ready_to_lift
	jet.hide()
	channel.hide()
	sparks.emitting=false
	if steam:steam.emitting=false
	heat.hide()
	flare.position=AXLE+Vector3.UP*.954
	flare.light_energy=2.108
	set_process(false)
	update_prompt()

func update_prompt()->void:
	if age>=.0:return
	var cooled:bool=GameData.flags.get("casting",false)
	if GameData.flags.get("ore")=="carried":
		console.label="交精矿，取装甲片" if cooled else "浇铸装甲片  ·  可用精矿抵付"
	else:
		console.label=("取装甲片  ·  %d G" if cooled else "浇铸装甲片  ·  取件付 %d G")%PRICE

func use(hud:HudController)->void:
	if age>=.0:return
	if GameData.flags.get("casting",false):
		if not GameData.pay_at_counter("foundry","armor"):
			hud.show_toast("还差 %d G，装甲片留在模台上"%(PRICE-GameData.gold))
			return
		GameData.flags.erase("casting")
		_rest(false)
		hud.show_toast("装甲片  +1    ·    现有 %d 包"%GameData.armor_packs)
		SoundEngine.play_sfx("click",-7.)
		return
	GameData.flags.casting=true
	sound.play()
	age=.0
	console.label=""
	set_process(true)

func _process(dt:float)->void:
	age+=dt
	if age>=DONE:
		_rest(true)
		return
	var filling:=smoothstep(FIRST+.217,LAST+.247,age)
	var angle:=(.441*smoothstep(.267,FIRST,age)+.375*smoothstep(FIRST,LAST,age))*(1.-smoothstep(LAST,6.69,age))
	ladle.rotation.z=-angle
	liquid.set_shader_parameter("tilt",angle)
	liquid.set_shader_parameter("level",minf(.487,.821-.751*tan(angle)))
	var start:=ladle.transform*LIP
	flare.position=start+Vector3(-.213,.217,.0)
	flare.light_energy=2.3+.291*sin(age*12.6)
	var fall:=PAN+Vector3(-.19+.211*filling,-.117+.156*filling,.0)-start
	var depth:=smoothstep(FIRST,FIRST+.424,age)
	var pressure:=smoothstep(FIRST,FIRST+.311,age)*(1.-smoothstep(LAST-.293,LAST,age))
	jet.visible=pressure>.001
	jet.position=start
	channel.visible=jet.visible
	channel.scale.z=pressure+.001
	stream.set_shader_parameter("fall",fall*Vector3(depth,depth*depth,depth))
	stream.set_shader_parameter("width",(.103+.017*sin(age*17.7))*pressure)
	var warmth:=1.-smoothstep(LAST+.08,DONE-.366,age)
	plate.visible=age>FIRST+.366
	plate.position.y=PAN.y-.117+.156*filling
	cast.set_shader_parameter("heat",warmth)
	heat.visible=age>FIRST
	heat.light_energy=(3.512+.483*cos(age*37.13))*warmth*maxf(pressure,filling)
	sparks.position=start+fall+Vector3.UP*.024
	sparks.emitting=age>FIRST+.39 and age<LAST+.143
	steam.emitting=age>4.488 and age<7.037
