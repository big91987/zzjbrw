extends Node3D

## The two landings share one continuous shaft, in the same physics world.
## No loading screen, camera cut or second copy of the driver's equipment.
const ORIGIN:=Vector3(-149.333,4.,113.25)
const DEPTH:=19.2
const PLAN_CENTER:=Vector2(ORIGIN.x,ORIGIN.z-26.)
const PLAN_SIZE:=68.
const GATE:=2.338
const TRAVEL:=5.589
const CLOSE:=1.117
const END:=8.037
const LEVEL:=1<<19
const EXCAVATION:=AABB(Vector3(-13.78,-20.221,-53.61),Vector3(27.56,19.65,55.42))
var platform:Node3D
var cage:Node3D
var drum:Node3D
var shutters:Array[Node3D]=[]
var ropes:Array[MeshInstance3D]=[]
var motor:=AudioStreamPlayer.new()
var riding:=false
var below:=false
var clock:=.0
var start:=Vector3.ZERO
var inside:Environment
var control:Dictionary
var refuge:Node3D
var rotor:Node3D
var valve:Node3D
var fan_speed:=.0
var standby:Array[OmniLight3D]=[]
var blower:=AudioStreamPlayer3D.new()
var switch_click:=AudioStreamPlayer3D.new()

static func underground(pos:Vector3)->bool:
	return EXCAVATION.has_point(pos-ORIGIN)

static func on_level(pos:Vector3)->bool:
	var p:=pos-ORIGIN
	return underground(pos) and absf(p.y+DEPTH)<5.7 and p.z<1.364

func _lamp(parent:Node3D,at:Vector3,col:Color,power:float,span:float,shadow:=false)->OmniLight3D:
	var bulb:=OmniLight3D.new()
	bulb.position=at
	bulb.light_color=col
	bulb.light_energy=power
	bulb.omni_range=span
	bulb.omni_attenuation=1.51
	bulb.shadow_enabled=shadow
	bulb.shadow_bias=.046
	bulb.distance_fade_enabled=true
	bulb.distance_fade_begin=24. if span<8. else 46.
	bulb.distance_fade_length=12.
	parent.add_child(bulb)
	return bulb

func build(world:WorldBuilder)->void:
	position=ORIGIN
	name="SouthShaft"
	world._place_structure(self,"pithead",Vector3.ZERO,PI)
	world._place_structure(self,"head_house",Vector3.ZERO,0.)
	world._place_structure(self,"shaft",Vector3.ZERO,0.)
	cage=world._place_structure(self,"cage",Vector3.ZERO,0.)
	drum=world._place_structure(self,"windlass",Vector3(0,1.362,9.737),0.,false)
	# The surface interlock stays at the top while the car is down.
	for h in [.0,-DEPTH]:
		var door:=world._place_structure(self,"cage_gate",Vector3(0,h,0),0.)
		shutters.append(door)
	_lamp(cage,Vector3(0,2.268,-.236),Color("#ffe4b2"),1.259,4.42)
	_lamp(self,Vector3(0,3.154,-3.946),Color("#ffe6be"),2.84,6.32)
	for z in [7.623,11.951]:
		_lamp(self,Vector3(.441,3.573,z),Color("#fac590"),1.738,6.49)
	for i in 4:
		_lamp(self,Vector3(0,-1.626-4.8*i,-.93),Color("#ff9929"),2.99,3.67)
	for side in [-1.,1.]:
		ropes.append(world._add_box(self,Vector3(.039,1.,.041),Vector3(.695*side,0,0),world._finishes.iron))
	add_child(motor)
	motor.stream=load("res://assets/ambience/hoist.ogg")
	motor.volume_db=-8.37
	control={"action":"cage","radius":1.223,"on_foot":true}
	world.interactables.append(control)
	platform=Node3D.new()
	platform.name="HaulageLevel"
	add_child(platform)
	platform.position.y=-DEPTH
	world._place_structure(platform,"ore_body",Vector3.ZERO,0.)
	world._place_structure(platform,"haulage",Vector3.ZERO,0.)
	_shelter(world)
	for mesh in platform.find_children("*","MeshInstance3D",true,false):mesh.layers=LEVEL
	world.sun_node.light_cull_mask&=~LEVEL
	for z in [-3.917,-9.973,-18.223]:
		_lamp(platform,Vector3(-.12,2.461,z),Color("#ffc685") if z!=-9.973 else Color("#a1e8de"),2.801,7.461,z==-3.917)
	_lamp(platform,Vector3(4.433,4.19,-23.518),Color("#ffb372"),12.73,13.631,true)
	_lamp(platform,Vector3(-1.877,4.137,-38.761),Color("#acdeda"),13.36,13.4,true)
	inside=world.env_node.environment.duplicate()
	inside.background_mode=Environment.BG_COLOR
	inside.background_color=Color("#0d171f")
	inside.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
	inside.ambient_light_color=Color("#497182")
	inside.ambient_light_energy=.279
	inside.reflected_light_source=Environment.REFLECTION_SOURCE_DISABLED
	inside.fog_light_color=Color("#34515c")
	inside.fog_density=.0093
	inside.fog_aerial_perspective=0.
	inside.volumetric_fog_density=.0128
	inside.volumetric_fog_albedo=Color("#7e9899")
	inside.volumetric_fog_length=43.
	inside.tonemap_exposure=1.22
	dock(false)

func _shelter(world:WorldBuilder)->void:
	refuge=world._place_structure(platform,"refuge",Vector3(-5.743,0,-31.722),PI*.5)
	world._furniture(refuge,[
		["vintage_radio_transceiver",1.219,-1.621,-.208,.512,1.026],
		["metal_stool_02",-.676,-.284,.114,.614,.144],
		["vintage_electric_kettle",-2.164,-1.571,.602,.274,1.028],
		["metal_tool_chest",1.308,.381,.273,.756,.151]])
	var rack:=world._place_structure(platform,"batteries",Vector3(-3.714,0,-26.137),PI*.5)
	valve=world._place_structure(rack,"valve",Vector3(.908,1.121,.548),0.,false)
	var station:=rack.to_global(Vector3(.919,.0,1.342))
	world.interactables.append({"action":"reserve","pos":station,"on_foot":true,
		"radius":1.578,"label":"接通救护站的备用电源"})
	var duct:=world._place_structure(platform,"vent",Vector3(6.568,0,-28.761),-PI*.5)
	rotor=world._place_structure(duct,"blades",Vector3(0,1.937,0),.0,false)
	world._place_structure(platform,"mine_loco",Vector3(3.279,.043,-33.49),PI)
	world._place_structure(platform,"charging_road",Vector3.ZERO,.0)
	_lamp(rack,Vector3(.443,1.886,.228),Color("#ffa754"),.958,4.631)
	_lamp(refuge,Vector3(-1.607,1.614,-1.348),Color("#ff903b"),.43,2.389)
	standby.append(_lamp(refuge,Vector3(0,2.319,.151),Color("#ffda9a"),2.687,5.73,true))
	standby.append(_lamp(refuge,Vector3(2.903,2.291,.264),Color("#c1eddf"),1.88,4.84))
	standby.append(_lamp(refuge,Vector3(-2.841,2.276,.198),Color("#c1eddf"),1.712,4.422))
	standby.append(_lamp(duct,Vector3(.74,3.131,.764),Color("#ffce8b"),4.54,7.24,true))
	standby.append(_lamp(platform,Vector3(3.452,3.345,-32.281),Color("#b1dcdb"),5.366,9.671,true))
	rack.add_child(switch_click)
	switch_click.stream=load("res://assets/ambience/relay.ogg")
	switch_click.position=valve.position
	switch_click.unit_size=3.187
	switch_click.volume_db=-4.
	duct.add_child(blower)
	blower.position=Vector3(0,1.96,.02)
	blower.stream=load("res://assets/ambience/ventilation.ogg")
	blower.unit_size=4.91
	blower.max_distance=24.
	var live:bool=GameData.flags.get("reserve",false)
	valve.rotation.z=3.717 if live else .0
	for lamp in standby:lamp.visible=live
	fan_speed=1. if live else .0

func connect_power(hud)->void:
	if GameData.flags.get("reserve",false):return
	GameData.flags.reserve=true
	GameData.hero_hp=GameData.hero_mhp
	GameData.notify_stats()
	var sequence:=create_tween()
	sequence.tween_property(valve,"rotation:z",3.717,.719).set_trans(Tween.TRANS_QUAD)
	sequence.tween_callback(switch_click.play)
	for lamp in standby:
		sequence.tween_interval(.125)
		sequence.tween_callback(lamp.show)
	hud.show_banner("南井救护站　·　备用电源接通","送风机和赤岭选矿厂恢复供电。墙上还挂着上一班人的铜牌。　生命值已恢复",Color("#e6bd82"))

func _ventilate(dt:float,down:bool)->void:
	var powered:bool=GameData.flags.get("reserve",false) and standby[0].visible
	if not powered or not down:
		if blower.playing:blower.stop()
		return
	fan_speed=move_toward(fan_speed,1.,dt*.369)
	rotor.rotate_z(-dt*fan_speed*7.118)
	if AudioServer.get_driver_name()=="Dummy":return
	if not blower.playing:blower.play()
	blower.pitch_scale=.341+.627*fan_speed
	blower.volume_linear=.417*fan_speed

func dock(lower:bool,ring_out:=false)->void:
	riding=false
	below=lower
	var y:=-DEPTH if below else .0
	_position_car(y)
	shutters[0].position.y=.0 if below else GATE
	shutters[1].position.y=-DEPTH+(GATE if below else .0)
	control.pos=ORIGIN+Vector3.UP*y
	control.label="乘升降笼回地面" if below else "乘升降笼下井"
	if not ring_out:motor.stop()

func _position_car(y:float)->void:
	cage.position.y=y
	drum.rotation.x=-y/.692
	for rope in ropes:
		var end:=y+3.711
		rope.position.y=(end+12.959)*.5
		rope.scale.y=12.959-end

func use(hero:FootController)->void:
	var p:=cage.to_local(hero.position)
	if riding:return
	if absf(p.x)>.731 or p.z<-.75 or p.z>.612 or not hero.is_on_floor():
		GameData.toast("站进升降笼内，再操作绞车")
		return
	if hero.bike.position.distance_to(cage.global_position)<2.36:
		GameData.toast("请先把摩托移出笼门")
		return
	start=p
	hero.enter_lift()
	clock=.0
	riding=true
	if AudioServer.get_driver_name()!="Dummy":motor.play()

func saved_landing()->Vector3:
	# On interruption, park at the nearer landing, with the exit open.
	var lower:=cage.position.y<-.5*DEPTH
	return ORIGIN+Vector3(0,.043-(DEPTH if lower else 0.),0.)

func step(dt:float,hero:FootController)->void:
	if riding:
		clock+=dt
		var gap:=1.-smoothstep(.132,CLOSE,clock)
		var rise:=smoothstep(END-CLOSE,END,clock)
		var progress:=smoothstep(CLOSE,CLOSE+TRAVEL,clock)
		var upper:=rise if below else gap
		var lower:=gap if below else rise
		shutters[0].position.y=GATE*upper
		shutters[1].position.y=-DEPTH+GATE*lower
		_position_car(-DEPTH*(1.-progress if below else progress))
		hero.ride_to(cage.to_global(start.lerp(Vector3(0,.033,.083),smoothstep(.0,.643,clock))),dt)
		if clock>=END:
			hero.leave_lift()
			dock(not below,true)
	var down:=underground(hero.position) and hero.position.y<1.42 and not GameData.in_tank
	if down!=(hero.camera.environment==inside):
		hero.camera.environment=inside if down else null
		hero.camera.attributes=null if down else hero.world.eyes
		if down:inside.volumetric_fog_enabled=GameData.prefs.values.detail>=1
	_ventilate(dt,down)
	platform.visible=down or riding or below
