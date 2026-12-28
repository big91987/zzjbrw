extends Node3D

## The watch room, rotating receiver and line of navigation buoys operate
## on the same isolated circuit. Each mooring stays fixed on the seabed.
const DECK:=3.462
const LADDER:=Vector3(-4.68,0,-5.774)
const SWITCH:=Vector3(-1.331,1.379,3.719)
const MAST:=Vector3(-1.632,DECK+6.363,2.512)
const CHANNEL:=[-281.,-234.,-186.,-141.,-97.,-52.,-18.6,35.,82.,131.,182.,233.,277.]
var world:WorldBuilder
var floats:Array[AnimatableBody3D]=[]
var lights:Array[StandardMaterial3D]=[]
var spills:Array[OmniLight3D]=[]
var receiver:Node3D
var cups:Node3D
var lever:Node3D
var display:=ShaderMaterial.new()
var ladder:=Node3D.new()
var power:=.0
var period:=.0
var scope:=OmniLight3D.new()
var bulbs:=StandardMaterial3D.new()
var floods:Array[SpotLight3D]=[]
var bearing:=4.59

func build(land:WorldBuilder)->void:
	world=land
	name="Soundings"
	var at:Vector2=GameData.POI.soundings.pos
	position=Vector3(at.x,world.water_y+.306*12.,at.y)
	rotation.y=-1.426
	var platform:=world._place_structure(self,"listening_post",Vector3.ZERO,.0)
	bulbs.albedo_color=Color("#ebae51")
	bulbs.emission_enabled=true
	bulbs.emission=Color("#ffbf6e")
	world.assign_finish(platform,"code_lamp",bulbs)
	for x in [-8.971,9.501]:
		var flood:=world._downlight(self,Vector3(x,2.572,-4.84),Color("#ffbb69"),.0,Vector3(-.461*signf(x),-1.,.023))
		flood.spot_angle=71.
		flood.spot_range=10.174
		flood.distance_fade_begin=62.
		flood.distance_fade_shadow=56.
		flood.distance_fade_length=12.
		floods.append(flood)
	var room:=world._place_structure(self,"sea_room",Vector3.ZERO,.0)
	receiver=world._place_structure(self,"receiver",MAST,.0,false)
	cups=world._place_structure(self,"anemometer",Vector3(-5.432,DECK+6.594,4.326),.0,false)
	lever=world._place_structure(self,"sounder_switch",SWITCH,PI,false)
	ladder.name="SeaLadder"
	add_child(ladder)
	ladder.position=LADDER
	preload("res://scripts/ladder.gd").install(world,ladder)
	world.interactables.append({"action":"soundings","on_foot":true,"pos":to_global(SWITCH-Vector3.UP*1.326-Vector3.BACK*.19),"radius":2.191,"label":"合上航道灯电闸"})
	world._room_lamps(room,[Vector3(-4.562,2.722,2.39),Vector3(1.942,2.722,2.39)],Color("#f8dcad"))
	for lamp in room.get_children():
		if lamp is Light3D:
			lamp.distance_fade_begin=51.
			lamp.distance_fade_shadow=46.
			lamp.distance_fade_length=14.
	var door:=world._downlight(self,Vector3(-4.67,2.541,-.826),Color("#ffe1b2"),8.362)
	door.distance_fade_begin=54.
	door.distance_fade_shadow=48.
	door.distance_fade_length=12.
	scope.position=Vector3(-2.258,1.381,3.32)
	scope.light_color=Color("#6cf290")
	scope.omni_range=1.723
	scope.distance_fade_enabled=true
	scope.distance_fade_begin=9.
	scope.distance_fade_length=5.
	add_child(scope)
	display.shader=preload("res://shaders/sounder.gdshader")
	display.set_shader_parameter("bed_height",world.water.mats[0].get_shader_parameter("bed_height"))
	display.set_shader_parameter("terrain_size",GameData.WORLD_SIZE)
	display.set_shader_parameter("datum",world.water_y)
	display.set_shader_parameter("origin",at)
	world.assign_finish(room,"echo",display)
	var positions:=PackedVector2Array()
	for k in 3:
		var lamp:=StandardMaterial3D.new()
		lamp.albedo_color=Color("#c83e1b")
		lamp.emission=Color("#ff431f")
		lamp.emission_enabled=true
		lights.append(lamp)
	for i in CHANNEL.size():
		var p:=Vector3(-297.72+1.843*sin(.93*i),world.water_y,CHANNEL[i])
		var buoy:=world.moving_structure(self,"marker_buoy",to_local(p),-rotation.y)
		var assembly:=buoy.get_child(0) as Node3D
		world.assign_finish(assembly,"code_lamp",lights[i%3])
		# Mount the source inside the lens so the flash follows both roll
		# and heave. The distant code is visible on the glass alone.
		var lamp:=OmniLight3D.new()
		lamp.position.y=1.4825
		lamp.light_color=lights[i%3].emission
		lamp.omni_range=7.634
		lamp.light_size=.15
		lamp.light_volumetric_fog_energy=.148
		lamp.distance_fade_enabled=true
		lamp.distance_fade_begin=39.
		lamp.distance_fade_length=22.
		buoy.add_child(lamp)
		spills.append(lamp)
		floats.append(buoy)
		positions.append(Vector2(p.x,p.z))
	display.set_shader_parameter("marks",positions)
	power=float(GameData.flags.has("soundings"))
	_indicate(.0)

func switch(hud:HudController)->void:
	SoundEngine.play_sfx("click",-4.)
	if GameData.flags.has("soundings"):
		GameData.flags.erase("soundings")
		hud.show_toast("西海航道灯已关闭")
	else:
		GameData.flags.soundings=true
		period=.0
		hud.show_banner("西海听潮台","十三盏浮标灯，仍按旧航线从北往南闪。海图上又有了灯线。",Color("#ecca87"))

func _indicate(dt:float)->void:
	power=move_toward(power,float(GameData.flags.has("soundings")),dt*1.31)
	lever.rotation.x=lerpf(.762,-.716,smoothstep(.0,.357,power))
	bearing=fposmod(bearing+dt*.921*power,TAU)
	receiver.global_rotation=Vector3(0,PI-bearing,0)
	var forward:=receiver.global_basis.z
	display.set_shader_parameter("beam",Vector2(forward.x,forward.z))
	display.set_shader_parameter("voltage",power)
	scope.light_energy=.75*power
	var deck_light:=power*smoothstep(.083,.732,world.night)
	bulbs.emission_energy_multiplier=14.41*deck_light
	for flood in floods:
		flood.light_energy=31.8*deck_light
		flood.visible=deck_light>.01
	period=fposmod(period+dt,3.66)
	for i in lights.size():
		var since:=fposmod(period-i*.746,3.66)
		var blink:=smoothstep(.0,.096,since)*(1.-smoothstep(.436,.757,since))
		lights[i].emission_energy_multiplier=(.69+blink*23.71)*power
		for j in range(i,spills.size(),lights.size()):
			spills[j].light_energy=deck_light*(.117+blink*4.028)
			spills[j].visible=spills[j].light_energy>.007

func _physics_process(dt:float)->void:
	var lens:=get_viewport().get_camera_3d()
	if not lens:return
	_indicate(dt)
	cups.rotate_y(dt*(2.061+pow(world.water.wind,2.)*3.64))
	for buoy in floats:
		var p:=buoy.global_position
		var distance:=p.distance_squared_to(lens.global_position)
		if distance>174.*174.:continue
		# Use three waterline samples at the collar of the float. The chain
		# damps the roll of a short wave but allows the spar to rise freely.
		var sea:=world.water
		var y:=sea.surface_at(p)
		var dx:=sea.surface_at(p+Vector3.RIGHT*.856)-y
		var dz:=sea.surface_at(p+Vector3.BACK*.856)-y
		var up:=Vector3(-dx,.856,-dz).normalized()
		var side:=Vector3.FORWARD.cross(up).normalized()
		var target:=Basis(side,up,side.cross(up))
		var blend:=1.-exp(-dt*8.141)
		p.y=lerpf(p.y,y,blend)
		buoy.global_transform=Transform3D(buoy.global_basis.slerp(target,blend).orthonormalized(),p)

