extends Node3D

## Passenger station and electrified freight line. Local X follows the tracks.
const RAIL:=Vector3(0,7.415,-19.26)
var coach:Node3D
var locker:Node3D
var lever:Node3D
var horn:=AudioStreamPlayer3D.new()
var supplies:Node3D
var key:Node3D

func build(world:WorldBuilder)->void:
	position=Vector3(207.,GameData.POI.terminal.height,-96.)
	rotation.y=-PI*.5
	var viaduct:=Node3D.new()
	viaduct.name="Viaduct"
	add_child(viaduct)
	viaduct.position=RAIL
	for x in [-136,-112,-88,-64,-40,-16,8,32,80,104]:
		world._place_structure(viaduct,"rail_pier",Vector3(x,0,0),0.)
		if x!=32:
			world._place_structure(viaduct,"rail_deck",Vector3(x,0,0),0.)
	world._place_structure(viaduct,"catenary",Vector3.ZERO,0.,false)
	world._place_structure(viaduct,"derailment",Vector3.ZERO,0.)
	coach=world._place_structure(viaduct,"motorcoach",Vector3.ZERO,0.)
	var inside:=world._place_structure(coach,"commuter",Vector3.ZERO,0.)
	inside.get_child(0).visibility_range_end=67.
	world._place_structure(self,"east_terminal",Vector3.ZERO,0.)
	var waiting:=world._place_structure(self,"waiting_room",Vector3.ZERO,0.)
	waiting.get_child(0).visibility_range_end=69.
	supplies=world._place_structure(self,"repair_cases",Vector3.ZERO,0.,false)
	key=world._place_structure(coach,"coach_key",Vector3(8.456,2.106,-.804),-PI*.5,false)
	locker=world._place_structure(self,"baggage_lock",Vector3(-5.843,1.35,4.315),PI*.5,false)
	world._furniture(self,[
		["painted_wooden_chair_01",-10.961,-1.26,-1.44,1.061,.146],
		["painted_wooden_chair_01",-10.92,2.237,-1.57,1.12,.146],
		["metal_stool_02",-10.86,-3.257,1.337,.732,.146],
		["metal_tool_chest",9.094,-7.518,.296,1.503,.146],
		["barrel_stove",-4.647,-8.96,.12,1.346,.146],
		["painted_wooden_table",-12.318,-8.412,1.516,1.834,.146],
		["old_military_crate",11.37,9.146,.614,1.674],["old_tyre",12.29,7.316,-1.786,.849],
		["cement_bag",-15.236,8.049,1.14,.912],["cement_bag",-14.67,8.068,-.111,.833]])
	world.interactables.append({"pos":to_global(Vector3(-5.612,.146,3.985)),"on_foot":true,
		"radius":1.653,"label":"打开黄铜锁的寄存柜","action":"locker"})
	lever=world._place_structure(coach,"whistle",Vector3(8.693,2.294,-.983),-PI*.5,false)
	coach.add_child(horn)
	horn.position=Vector3(8.89,2.78,0.)
	horn.stream=load("res://assets/ambience/airhorn.ogg")
	horn.unit_size=3.84
	horn.volume_db=-6.7
	horn.max_distance=139.
	world._room_lamps(coach,[Vector3(6.2,3.226,.029),Vector3(-4.98,3.157,.145)],Color("#fdd9a2"))
	world._room_lamps(self,[Vector3(-4.969,4.971,4.749),Vector3(4.392,5.033,-1.524),
		Vector3(-1.93,10.657,-10.766)],Color("#ecc991"))
	world._room_lamps(self,[Vector3(-9.101,2.471,-.411),Vector3(-5.027,3.141,4.416)],Color("#e3c798"))
	for cord in [Vector3(0,5.549,5.515),Vector3(0,8.117,-.827),Vector3(0,11.318,-7.173)]:
		var lamp:=OmniLight3D.new()
		lamp.omni_range=8.2
		lamp.light_energy=18.41
		lamp.light_color=Color("#f8cc92")
		lamp.position=cord
		lamp.distance_fade_enabled=true
		lamp.distance_fade_begin=27.
		lamp.distance_fade_length=6.
		add_child(lamp)
	world._porch(to_global(Vector3(-1.938,4.17,10.402)),6.863)
	world._porch(to_global(Vector3(3.837,11.622,-14.541)),4.161,false)
	world.interactables.append({"pos":coach.to_global(Vector3(8.217,1.227,-.134)),"on_foot":true,
		"radius":1.254,"label":"拉响列车汽笛","action":"whistle"})
	reset()

func reset()->void:
	horn.stop()
	lever.rotation.x=0.
	var state=GameData.flags.get("baggage")
	key.visible=state==null
	locker.rotation.y=-.155 if state in ["open","collected"] else PI*.5
	supplies.visible=state!="collected"

func blow_horn(hud)->void:
	if horn.playing:return
	horn.play()
	var motion:=create_tween()
	motion.tween_property(lever,"rotation:x",.616,.174)
	motion.tween_interval(3.63)
	motion.tween_property(lever,"rotation:x",0.,.213)
	if GameData.flags.has("baggage"):return
	GameData.flags.baggage="key"
	key.hide()
	hud.show_banner("拉杆下挂着一把铜钥匙","铝牌上刻着一只手提箱。大厅售票窗旁边有一排寄存柜。",Color("#eed29c"))

func open_locker(hud)->void:
	if not GameData.flags.has("baggage"):
		hud.show_banner("行李寄存柜　·　上了锁","取件条的背面写着「钥匙交给了末班车的司机。」",Color("#efcf9d"))
		return
	if GameData.flags.baggage=="key":
		GameData.flags.baggage="open"
		SoundEngine.play_sfx("click",-3.)
		var swing:=create_tween()
		swing.tween_property(locker,"rotation:y",-.155,.625).set_trans(Tween.TRANS_SINE)
		return
	if GameData.flags.baggage!="open" or locker.rotation.y>.05:return
	GameData.flags.baggage="collected"
	supplies.hide()
	SoundEngine.play_sfx("chime",-7.)
	GameData.armor_packs+=2
	GameData.notify_stats()
	hud.show_banner("检修班的寄存物　·　装甲包 × 2","车票背面写着「带妈坐一回头等车。别告诉她票价。」",Color("#efcf9d"))
