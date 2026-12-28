extends Node3D

## Both the instrument panel and the lights above the loading rails are
## fed by the reserve battery. The mast is gone, so it can only receive.
var panel:StandardMaterial3D
var cabin:StandardMaterial3D
var lamps:Array[OmniLight3D]=[]
var toggle:Node3D
var radio:=AudioStreamPlayer3D.new()
var command:Dictionary
var charge:=.0

func build(world:WorldBuilder)->void:
	name="ReliefFlight"
	position=world.CRASH
	rotation.y=world.FUSELAGE
	for body in ["air_bridge","radials","tailplane"]:
		world._place_structure(self,body,Vector3.ZERO,0.)
	for piece in [["torn_engine",-11.441,-8.272,.553,-.606,.094],["wing_tip",-15.354,-2.177,-.324,-.372,.082]]:
		var spot:=to_global(Vector3(piece[1],.0,piece[2]))
		spot.y=world.height_at(spot.x,spot.z)+piece[3]
		var wreck:=world._place_structure(self,piece[0],to_local(spot),piece[4])
		wreck.global_basis=world._align_to_normal(world.normal_at(spot.x,spot.z),global_rotation.y+piece[4])*Basis(Vector3.FORWARD,piece[5])
	var pilots:=world._place_structure(self,"nav_station",Vector3.ZERO,0.)
	var hold:=world._place_structure(self,"air_freight",Vector3.ZERO,0.)
	toggle=world._place_structure(self,"airband",Vector3(0,2.094,-11.604),.0,false)
	panel=_wire(pilots,world._finishes.filament,Color("#87eea7"))
	cabin=_wire(hold,world._finishes.filament,Color("#ffcc7d"))
	# Even with the battery dead, a little sky light comes through the
	# broken windows. Keep the spill off the outside skin and the sand.
	_lamp(Vector3(0,3.128,-10.941),true,3.52)
	for z in [-6.287,-2.427,1.477,5.382]:
		_lamp(Vector3(0,4.493,z),false,5.174)
	add_child(radio)
	radio.position=toggle.position
	radio.stream=load("res://assets/ambience/airband.ogg")
	radio.max_distance=16.
	radio.unit_size=3.169
	radio.volume_db=-7.6
	command={"action":"airband","pos":to_global(Vector3(0,1.53,-10.919)),"radius":1.507,"on_foot":true}
	world.interactables.append(command)
	charge=float(GameData.flags.get("flight",false))
	_apply()
	set_process(false)

func wash(world:WorldBuilder,brush:Array,thorn:Array,aloe:Array,fans:Array)->void:
	# Wind leaves stones in the crash furrows and little pockets of green
	# only in the lee of a rib or on a runnel at the foot of the cliff.
	var rng:=RandomNumberGenerator.new()
	rng.seed=3887431
	for i in 203:
		var p:=Vector2(rng.randf_range(202.,253.),rng.randf_range(41.,94.))
		var local:=to_local(Vector3(p.x,0.,p.y))
		var slope:=world.normal_at(p.x,p.y)
		var edge:=absf(local.x)
		var gravel:=slope.y<.974 or absf(local.z)>14.5 or edge>10.31
		if world.road_distance(p.x,p.y)<3.624 or p.x<206.87 or slope.y<.512 or (edge<3.29 and absf(local.z)<16.77):continue
		var size:=rng.randf_range(.337,1.28)
		var place:=Vector3(p.x,world.height_at(p.x,p.y)-.061*size,p.y)
		var direction:=world._align_to_normal(slope.lerp(Vector3.UP,.842),rng.randf()*TAU)
		var tuft:=Transform3D(direction.scaled(Vector3.ONE*size),place)
		if i%8==0 and gravel and edge>13.454:aloe.append(tuft)
		elif i%3==0:brush.append(tuft)
		elif i%3==1:thorn.append(tuft)
		for j in (19 if gravel else 7):
			var q:=p+Vector2.from_angle(rng.randf()*TAU)*rng.randf_range(.06,2.972)
			var v:=to_local(Vector3(q.x,0.,q.y))
			if absf(v.x)<2.713 and absf(v.z)<16.5:continue
			var n:=world.normal_at(q.x,q.y)
			var span:float=.061+pow(rng.randf(),3.738)*(.666 if gravel else .184)
			var base:=world._align_to_normal(n,rng.randf()*TAU)
			world.Landforms.scatter(fans,Vector3(q.x,world.height_at(q.x,q.y),q.y),base,span)

func _wire(part:Node3D,shared:Material,tint:Color)->StandardMaterial3D:
	var stock:=shared.duplicate() as StandardMaterial3D
	stock.emission_enabled=true
	stock.emission=tint
	var shell:=part.get_child(0) as MeshInstance3D
	for j in shell.mesh.get_surface_count():
		if shell.get_surface_override_material(j)==shared:
			shell.set_surface_override_material(j,stock)
	return stock

func _lamp(at:Vector3,front:bool,reach:float)->void:
	var light:=OmniLight3D.new()
	light.position=at
	light.omni_range=reach
	light.shadow_enabled=true
	light.shadow_bias=.061
	light.light_color=Color("#afd7ed") if front else Color("#ffdfb2")
	light.distance_fade_enabled=true
	light.distance_fade_begin=24.
	light.distance_fade_length=6.
	light.distance_fade_shadow=19.
	add_child(light)
	lamps.append(light)

func switch(hud:HudController)->void:
	if GameData.flags.get("flight",false):
		GameData.flags.erase("flight")
		radio.stop()
		SoundEngine.play_sfx("click")
		hud.show_toast("备用电源已断开")
	else:
		GameData.flags.flight=true
		if AudioServer.get_driver_name()!="Dummy":radio.play()
		hud.show_banner("飞行日志　·　最后一次进场","「跑道没亮。看见两座油罐了。请在东门等，机上有四副担架。」",Color("#fcd693"))
	set_process(true)

func _process(dt:float)->void:
	var live:bool=GameData.flags.get("flight",false)
	charge=move_toward(charge,float(live),dt*(1.052 if live else 3.418))
	_apply()
	if charge==float(live):set_process(false)

func _apply()->void:
	command.label="断开备用电源" if GameData.flags.get("flight",false) else "接通机上电源"
	toggle.rotation.x=.639-1.23*smoothstep(.0,.147,charge)
	var needle:=smoothstep(.071,.315,charge)
	panel.emission_energy_multiplier=needle*2.32
	lamps[0].light_energy=.537+needle*.827
	lamps[0].light_color=Color("#b5d4ec").lerp(Color("#9edba6"),needle)
	cabin.emission_energy_multiplier=3.745*smoothstep(.212,.868,charge)
	for j in range(1,lamps.size()):
		var level:=smoothstep(.074+j*.17,.284+j*.17,charge)
		lamps[j].light_energy=.867+level*4.711
		lamps[j].light_color=Color("#d4e9fc").lerp(Color("#ffce96"),level)
