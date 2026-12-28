extends Node3D

## Grey Harbour grew around its tramway and central post office.
const PORTAL:=Vector3(-41.15,0,.31)
const TOP:=Vector3(4.71,8.854,-4.23)
const DESK:=Vector3(4.71,3.439,3.286)
var ferry:=preload("res://scripts/ferry.gd").new()
var pump:Node3D
var port:Node3D
var post:Node3D
var press:Node3D
var gallery:Node3D
var mirror:=preload("res://scripts/silver_mirror.gd").new()
var crank:Node3D
var basket:Node3D
var envelope:Node3D
var motor:AudioStreamPlayer3D
var tracks:AudioStreamPlayer3D
var in_transit:=false
var counter:Dictionary
var garden:=preload("res://scripts/roof_garden.gd").new()
var coach:Node3D
var lever:Node3D
var punch:=AudioStreamPlayer3D.new()
var hotel:Node3D
var binoculars:Node3D
var bearings:Array
var store:Node3D
var daylight:Array[OmniLight3D]=[]

func build(world:WorldBuilder)->void:
	name="OldHarbour"
	var district:Dictionary=GameData.POI.oldcity
	position=Vector3(district.pos.x,district.height,district.pos.y)
	_row_houses(world)
	_printworks(world)
	_post_office(world)
	_port_hotel(world)
	_avenue(world)
	_seaward(world)
	_department_store(world)
	_plant_bus(world)
	store.add_child(garden)
	garden.build(world)
	_coast_watch(world)
	_skylight(garden,Vector3(-.41,3.4,3.026),6.747,1.817)
	_skylight(garden,Vector3(1.412,7.728,4.307),8.911,2.514)

func _coast_watch(world:WorldBuilder)->void:
	var stand:=Node3D.new()
	stand.name="Azimuth"
	hotel.add_child(stand)
	stand.position=Vector3(-11.677,9.186,7.925)
	stand.rotation.y=PI
	binoculars=world._place_structure(stand,"coast_watch",Vector3.ZERO,.0,false)
	var wreck:=world.get_node("OldWorld/coaster") as Node3D
	bearings=[
		["store","屋顶摩天轮",garden.ring.global_position,1],
		["plant_bus","北岸末班车",coach.to_global(Vector3(.0,1.932,.0)),3],
		["quay","断潮港货轮",wreck.to_global(Vector3(-10.84,8.347,.14)),5],
	]
	world.interactables.append({"action":"spyglass","label":"使用双筒望远镜","on_foot":true,
		"radius":1.91,"pos":hotel.to_global(Vector3(-11.677,7.564,7.578)),
		"optic":binoculars,"sights":bearings})

func _plant_bus(world:WorldBuilder)->void:
	coach=world._place_structure(self,"relief_bus",Vector3(-26.15,-.234,-50.273),PI-.313)
	world._place_structure(coach,"bus_fittings",Vector3.ZERO,0.)
	var hinge:=Vector3(4.691,1.552,.154)+Vector3(-.153,.227,.054).rotated(Vector3.UP,-1.921)
	lever=world._place_structure(coach,"ticket_punch",hinge,-1.921,false)
	lever.add_child(punch)
	punch.stream=load("res://assets/ambience/punch.ogg")
	punch.max_distance=7.
	punch.unit_size=1.349
	world.interactables.append({"pos":coach.to_global(Vector3(4.038,.997,.102)),"action":"manifest",
		"label":"查看司机的行车路单","radius":1.123,"on_foot":true})
	_skylight(coach,Vector3(2.697,2.788,.023),5.487,1.573)
	_skylight(coach,Vector3(-2.78,2.811,-.017),5.262,1.246)

func clip_ticket()->void:
	punch.play()
	var travel:=lever.create_tween()
	travel.tween_property(lever,"rotation:x",1.247,.121).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN)
	travel.tween_interval(.071)
	travel.tween_property(lever,"rotation:x",.0,.147).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)

func _row_houses(world:WorldBuilder)->void:
	gallery=world._place_structure(self,"barber_house",Vector3(28.07,0.,26.819),-PI*.5)
	world._place_structure(gallery,"shears",Vector3.ZERO,0.)
	world._place_structure(gallery,"portrait_house",Vector3.ZERO,0.)
	world._place_structure(gallery,"darkroom",Vector3.ZERO,0.)
	world._place_structure(gallery,"keel",Vector3.ZERO,0.)
	world._furniture(gallery,[
		["painted_wooden_chair_01",-12.173,2.736,1.803,1.112,.122],
		["metal_stool_02",-13.177,-5.664,-.241,.637,.124],
		["wooden_bookshelf_worn",-14.114,3.847,1.571,2.214,4.234],
		["painted_wooden_chair_01",-10.721,.817,3.1,1.081,4.234],
		["painted_wooden_chair_01",-11.174,2.796,.14,1.169,4.234],
		["vintage_radio_transceiver",-6.319,-6.877,1.662,.49,4.233],
		["painted_wooden_chair_01",5.36,5.315,.097,1.116,.127],
		["painted_wooden_chair_01",4.12,4.211,1.71,1.134,.127],
		["painted_wooden_chair_01",11.551,4.524,1.361,1.116,.126],
		["brass_pan_01",4.936,3.881,.345,.496,.934],
		["wooden_bowl_02",5.592,4.227,.517,.247,.936]])
	_skylight(gallery,Vector3(9.553,3.312,2.26),8.392,3.762)
	_skylight(gallery,Vector3(-11.928,2.92,1.01),7.956,2.16)
	_skylight(gallery,Vector3(-11.521,6.82,5.553),8.446,3.241)
	_skylight(gallery,Vector3(-7.72,6.141,-4.581),6.761,2.47)
	world._room_lamps(gallery,[Vector3(-12.181,2.873,-1.674),Vector3(5.567,2.165,-.212)],Color("ffdfb5"))
	gallery.add_child(mirror)
	mirror.install(world)
	_skylight(gallery,Vector3(-.61,2.871,2.604),7.209,4.241)
	_skylight(gallery,Vector3(-1.537,6.775,5.271),8.419,3.196)
	_skylight(gallery,Vector3(.142,6.897,-4.01),7.826,2.76)
	world._furniture(gallery,[
		["painted_wooden_chair_01",.199,4.589,-1.738,1.097,4.236],
		["painted_wooden_chair_01",1.33,2.124,.413,1.143,4.235],
		["vintage_electric_kettle",1.011,3.563,-1.123,.37,5.052],
		["wooden_bookshelf_worn",2.269,.677,2.946,2.061,4.232],
		["wooden_ladder_02",1.231,7.759,.218,2.746,4.241]])
	world._room_lamps(gallery,[Vector3(-1.768,3.235,-.371),Vector3(-1.369,6.817,4.761)],Color("ffdfa5"))

func _printworks(world:WorldBuilder)->void:
	press=world._place_structure(self,"press_hall",Vector3(-28.,0.,24.22),PI*.5)
	world._place_structure(press,"press_rotary",Vector3.ZERO,0.)
	world._place_structure(press,"press_type",Vector3.ZERO,0.)
	world._furniture(press,[
		["metal_stool_02",1.441,2.786,-.327,.682,.134],
		["wooden_ladder_02",12.283,-2.649,-1.449,2.937,.128],
		["wooden_bookshelf_worn",-12.801,2.317,1.571,2.277,4.126],
		["painted_wooden_chair_01",-10.293,2.344,-.603,1.137,4.129],
		["painted_wooden_chair_01",-8.519,7.244,3.023,1.137,4.125],
		["vintage_electric_kettle",-12.635,5.354,1.073,.382,4.993],
		["wooden_crate_01",-6.602,7.824,.074,1.293,4.124]])
	world.interactables.append({"action":"paper","on_foot":true,"label":"展开最后一期《灰港晨报》",
		"pos":press.to_global(Vector3(-8.75,4.12,2.749)),"radius":1.893})
	world._room_lamps(press,[Vector3(-9.862,5.591,3.328)],Color("ffd199"))
	_skylight(press,Vector3(6.577,5.21,4.121),10.899,3.13)
	_skylight(press,Vector3(-1.477,5.692,-2.831),8.294,3.49)
	_skylight(press,Vector3(-9.634,2.681,2.853),7.226,2.74)
	_skylight(press,Vector3(-9.261,7.032,3.516),7.995,2.982)

func _post_office(world:WorldBuilder)->void:
	post=world._place_structure(self,"general_post",Vector3(0,0,31.412),PI)
	world._place_structure(post,"telegraph",Vector3.ZERO,.0)
	world._furniture(post,[
		["painted_wooden_chair_01",10.102,1.368,-1.347,1.113,6.562],
		["wooden_ladder_02",-9.874,-7.499,2.219,2.547,6.555],
		["old_military_crate",10.78,-3.49,1.736,1.19,1.152],
		["vintage_radio_transceiver",11.711,1.109,-1.533,.631,7.491],
		["metal_stool_02",10.074,5.241,.176,.653,6.555],
		["wooden_crate_01",-8.239,1.884,1.213,1.24,1.152]])
	world._room_lamps(post,[Vector3(-3.694,2.767,3.37)],Color("ffc77e"))
	_sorting_room(world)
	_skylight(post,Vector3(0.,6.784,3.336),12.436,4.569)
	_skylight(post,Vector3(4.612,9.179,-4.296),8.636,3.554)
	_skylight(post,Vector3(-4.638,4.742,-5.291),8.399,2.522)

func _port_hotel(world:WorldBuilder)->void:
	hotel=world._place_structure(self,"port_hotel",Vector3(23.14,0,-26.1),-PI*.5)
	world._place_structure(hotel,"folded_wing",Vector3.ZERO,.0)
	world._furniture(hotel,[
		["painted_wooden_bench",-5.296,-7.884,.029,2.432],
		["vintage_radio_transceiver",-9.863,5.098,3.02,.676,1.217],
		["wooden_crate_01",-11.282,7.618,.038,1.227],
		["vintage_radio_transceiver",-10.397,5.823,1.401,.559,8.419],
		["painted_wooden_chair_01",-11.172,4.669,1.207,1.107,7.57],
		["painted_wooden_chair_01",-6.14,6.341,1.921,1.092,4.181],
		["painted_wooden_chair_01",-8.201,7.538,-.962,1.042,4.183],
		["wooden_bookshelf_worn",-4.118,5.818,1.514,1.942,7.565],
	])
	var lamp:=OmniLight3D.new()
	lamp.light_color=Color("ffd394")
	lamp.light_energy=1.57
	lamp.omni_range=4.42
	lamp.position=Vector3(-9.961,8.726,4.533)
	lamp.distance_fade_enabled=true
	lamp.distance_fade_begin=17.
	hotel.add_child(lamp)
	# A live desk lamp illuminates the waiting ledger. Its reflected
	# light also gives arriving passengers a way to find the stair.
	var task:=world._downlight(hotel,Vector3(-6.541,1.648,5.255),Color("#ffe8b4"),.896,Vector3(-.596,-.803,0.))
	task.spot_range=2.596
	task.spot_angle=66.
	task.shadow_bias=.023
	task.light_size=.054
	var desk:=OmniLight3D.new()
	desk.position=Vector3(-6.743,1.655,5.309)
	desk.light_color=Color("#ffc981")
	desk.light_energy=1.539
	desk.omni_range=6.696
	desk.omni_attenuation=.716
	desk.light_specular=.159
	desk.distance_fade_enabled=true
	desk.distance_fade_begin=21.
	hotel.add_child(desk)
	world.interactables.append({"action":"guest_book","on_foot":true,"radius":2.095,
		"pos":hotel.to_global(Vector3(-7.279,.084,5.439)),"label":"翻看夜班交接簿"})
	_skylight(hotel,Vector3(-6.919,2.669,6.646),8.21,1.864)
	_skylight(hotel,Vector3(-6.184,3.228,1.091),6.946,1.44)

func _seaward(world:WorldBuilder)->void:
	port=world._place_structure(self,"sea_tunnel",PORTAL,PI*.5)
	world._place_structure(port,"trestle",Vector3.ZERO,.0)
	world._place_structure(port,"boat_stair",Vector3.ZERO,.0)
	for z in [-54.876,-60.756]:world._porch(port.to_global(Vector3(5.23,3.571,z)),4.821)
	port.add_child(ferry)
	ferry.build(world)
	var lanterns:=[]
	for j in 4:
		lanterns.append(Vector3(3.288 if j%2==0 else -3.288,1.711,-22.013-7.1*j))
	world._room_lamps(port,lanterns,Color("ffbf74"))

func _avenue(world:WorldBuilder)->void:
	world._place_structure(self,"traction",Vector3.ZERO,.0)
	world._place_structure(self,"tramcar",Vector3.ZERO,.0)
	world._place_structure(self,"tourer",Vector3(4.102,.0,-20.438),-.081)
	_skylight(self,Vector3(2.973,4.436,-22.024),7.346,1.894)
	pump=world._place_structure(self,"scavenger_pump",Vector3(25.75,.562,4.12),.0)
	preload("res://scripts/ladder.gd").install(world,pump)
	world._place_structure(self,"interceptor",Vector3(27.83,.0,-5.371),.0)
	world._room_lamps(pump,[Vector3(-.965,-8.076,-.36),Vector3(-.965,-4.513,-.36),
		Vector3(-.965,1.723,-.36)],Color("ffcc81"))
	_skylight(pump,Vector3(-.3,-4.45,-1.716),7.13,1.321)
	_skylight(self,Vector3(31.24,-3.261,.982),6.117,1.128)
	world._room_lamps(self,[Vector3(25.137,-4.319,-4.484)],Color("ffc083"))
	_drain(world,Vector3(27.83,-2.721,-5.194))
	var road:=world._place_structure(self,"civic_street",Vector3.ZERO,.0)
	var street:=road.get_child(0) as MeshInstance3D
	for i in street.mesh.get_surface_count():
		var stock=street.get_surface_override_material(i)
		if stock!=world._finishes.light:continue
		var glass:=stock.duplicate() as StandardMaterial3D
		glass.emission_energy_multiplier=.0
		street.set_surface_override_material(i,glass)
		world.lit_glass.append(glass)
	for pos in [Vector3(4.752,5.126,-32.365),Vector3(-4.096,5.104,-18.877),
		Vector3(-12.161,5.121,3.259),Vector3(9.473,5.112,10.978)]:
		world._porch(to_global(pos),8.86)


func _department_store(world:WorldBuilder)->void:
	store=world._place_structure(self,"emporium",Vector3(-23.88,0,-23.24),0.)
	world._place_structure(store,"receiving",Vector3(.0,.0,-14.39),PI)
	_skylight(store,Vector3(7.041,2.933,-15.862),6.82,2.063)
	_skylight(store,Vector3(-4.789,5.811,-15.117),7.846,1.847)
	world._place_structure(store,"escalators",Vector3.ZERO,.0)
	world._place_structure(store,"provisions",Vector3.ZERO,.0)
	world._furniture(store,[
		["wooden_crate_01",-6.123,-12.545,-.21,1.43],
		["wicker_basket_02",-5.264,-11.121,.427,.79],
		["barrel_stove",-12.563,-2.893,-1.78,1.379],
		["old_military_crate",-12.106,10.946,1.17,1.432],
		["vintage_electric_kettle",-9.983,-2.317,.0,.428,.932],
		["painted_wooden_chair_01",8.673,3.487,2.981,1.162],
		["old_military_crate",6.862,-11.817,-1.281,1.663]])
	world._shelf(store,"linen",12.082,-10.397,-PI*.5,2.25)
	world._room_lamps(store,[Vector3(9.881,1.375,4.788)],Color("ffd296"))
	_skylight(store,Vector3(-3.551,5.956,3.38),9.72,3.638)
	_skylight(store,Vector3(5.581,6.07,4.236),8.731,3.064)
	_skylight(store,Vector3(-8.844,3.078,3.829),7.47,2.126)
	_skylight(store,Vector3(.272,7.824,-6.911),8.617,2.181)
	var aircraft:=world._place_structure(store,"airmail",Vector3(.061,8.272,2.636),.398,false)
	aircraft.rotation.x=.153
	aircraft.rotation.z=.192
	# The four suspension cables terminate at roof trusses and wing spars.
	for rig in [[Vector3(-2.894,1.27,.87),Vector3(-2.91,11.936,3.582)],
		[Vector3(2.897,1.272,.874),Vector3(2.907,11.944,1.667)],
		[Vector3(0.,.207,-2.821),Vector3(.0,12.591,-.246)],
		[Vector3(0.,.548,1.4),Vector3(.0,12.356,4.539)]]:
		var tip:Vector3=aircraft.transform*rig[0]
		var lag:Vector3=rig[1]
		var wire:=world._add_box(store,Vector3(.021,.021,lag.distance_to(tip)+.062),tip.lerp(lag,.5),world._finishes.ink)
		wire.look_at(store.to_global(lag))


func _skylight(parent:Node3D,at:Vector3,radius:float,power:float)->void:
	var lamp:=OmniLight3D.new()
	lamp.omni_range=radius
	lamp.omni_attenuation=.653
	lamp.light_specular=.056
	lamp.distance_fade_enabled=true
	lamp.distance_fade_begin=24.
	lamp.distance_fade_length=12.
	lamp.position=at
	lamp.set_meta("energy",power)
	parent.add_child(lamp)
	daylight.append(lamp)

func light_rooms(amber:float,night:float,clouds:float)->void:
	var amount:=(1.-night)*(.979-clouds*.343-amber*.467)
	for lamp in daylight:
		lamp.light_color=Color("e4edf3").lerp(Color("ffc994"),amber)
		lamp.light_energy=amount*float(lamp.get_meta("energy"))
		lamp.visible=lamp.light_energy>.01

func _drain(world:WorldBuilder,spout:Vector3)->void:
	var drop:=to_global(spout).y-world.water_y
	var horizontal:=3.14*sqrt(2.*drop/9.81)
	var impact:=spout+Vector3(0,-drop,horizontal)
	var stream:=MeshInstance3D.new()
	var mesh:=CylinderMesh.new()
	mesh.height=2.
	mesh.cap_bottom=false
	mesh.cap_top=false
	mesh.radial_segments=49
	mesh.rings=83
	var mat:=ShaderMaterial.new()
	mat.shader=preload("res://shaders/outfall.gdshader")
	mat.set_shader_parameter("distance_xz",horizontal)
	mat.set_shader_parameter("turbulence",world.water.mats[0].get_shader_parameter("water_noise"))
	mat.render_priority=2
	mat.set_shader_parameter("drop",drop+.197)
	stream.mesh=mesh
	stream.material_override=mat
	stream.extra_cull_margin=7.45
	stream.position=spout
	stream.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	stream.layers=world.water.WATER_LAYER
	add_child(stream)
	var sheet:=world.water.get_node("FloodedStreet") as MeshInstance3D
	var surface:=sheet.material_override as ShaderMaterial
	var at:=to_global(impact)
	surface.set_shader_parameter("outfall",Vector2(at.x,at.z))
	var spray:=GPUParticles3D.new()
	add_child(spray)
	spray.position=impact
	spray.local_coords=true
	spray.amount=1456
	spray.preprocess=.517
	spray.visibility_range_end=63.
	spray.lifetime=.912
	spray.visibility_aabb=AABB(Vector3(-2,-.5,-2),Vector3(4,3.6,4))
	var pm:=ParticleProcessMaterial.new()
	pm.emission_shape=ParticleProcessMaterial.EMISSION_SHAPE_BOX
	pm.emission_box_extents=Vector3(.283,.084,.219)
	pm.direction=Vector3(.04,1.,.419)
	pm.spread=61.
	pm.gravity=Vector3.DOWN*9.81
	pm.initial_velocity_min=1.117
	pm.initial_velocity_max=4.6
	pm.scale_min=.41
	pm.scale_max=1.317
	spray.process_material=pm
	WorldBuilder.WaterSurface.attach_drops(spray,Vector2(.0214,.052))
	world.water.spray_mist(spray,.374)
	# Loose strands leave the lip at slightly different speeds. Gravity
	# separates the jet into a fringe of droplets at the foot of the fall.
	var fringe:=GPUParticles3D.new()
	fringe.amount=679
	fringe.position=spout
	fringe.lifetime=sqrt(2.*drop/9.81)+.169
	fringe.preprocess=.836
	fringe.visibility_range_end=48.
	fringe.visibility_aabb=AABB(Vector3(-2.,-drop-1.,-1.),Vector3(4.,drop+1.91,horizontal+2.37))
	var flight:=ParticleProcessMaterial.new()
	flight.emission_shape=ParticleProcessMaterial.EMISSION_SHAPE_BOX
	flight.emission_box_extents=Vector3(.337,.054,.026)
	flight.direction=Vector3.BACK
	flight.spread=4.34
	flight.gravity=Vector3.DOWN*9.81
	flight.initial_velocity_min=2.849
	flight.initial_velocity_max=3.572
	flight.scale_min=.379
	flight.scale_max=1.348
	fringe.process_material=flight
	WorldBuilder.WaterSurface.attach_drops(fringe,Vector2(.016,.084))
	add_child(fringe)
	var sound:=AudioStreamPlayer3D.new()
	sound.stream=load("res://assets/ambience/rill.ogg")
	sound.position=spout+Vector3(0,-.9,1.62)
	sound.pitch_scale=.748
	sound.volume_db=-5.
	sound.unit_size=8.
	sound.max_distance=38.
	add_child(sound)
	if AudioServer.get_driver_name()!="Dummy":sound.play()

func _sorting_room(world:WorldBuilder)->void:
	# An interrupted descent resumes at the counter. Only the physical trip
	# is transient, ownership of the parcel lives in the journey.
	var stage=GameData.flags.get("mail")
	crank=world._place_structure(post,"sorting_crank",Vector3(4.71,7.452,-5.109),.0,false)
	basket=world._place_structure(post,"mail_basket",TOP if stage==null else DESK,.0,false)
	envelope=world._place_structure(basket,"last_parcel",Vector3.ZERO,.0,false)
	envelope.visible=stage==null or stage=="desk"
	motor=AudioStreamPlayer3D.new()
	motor.stream=load("res://assets/ambience/sorting_crank.ogg")
	crank.add_child(motor)
	tracks=AudioStreamPlayer3D.new()
	tracks.stream=load("res://assets/ambience/dispatch_trolley.ogg")
	basket.add_child(tracks)
	for sound in [motor,tracks]:
		sound.max_distance=24.
		sound.unit_size=4.8
		sound.volume_db=-6.4
	world.interactables.append({"action":"dispatch","on_foot":true,"label":"转动分拣机手轮",
		"pos":post.to_global(Vector3(4.71,6.55,-5.472)),"radius":1.596})
	counter={"action":"parcel","on_foot":true,"label":"取走最后一件挂号邮件" if stage=="desk" else "查看取件回执",
		"pos":post.to_global(Vector3(4.71,1.151,3.914)),"radius":1.86}
	world.interactables.append(counter)

func dispatch()->void:
	if GameData.flags.has("mail"):return
	GameData.flags.mail="desk"
	in_transit=true
	if AudioServer.get_driver_name()!="Dummy":motor.play()
	var motion:=create_tween()
	motion.tween_property(crank,"rotation:z",-TAU*3.,2.041).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN_OUT)
	motion.tween_callback(func():
		if AudioServer.get_driver_name()!="Dummy":tracks.play())
	motion.tween_property(basket,"position",DESK,5.726).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN_OUT)
	motion.tween_callback(func():
		counter.label="取走最后一件挂号邮件"
		in_transit=false)

func collect(hud)->void:
	if in_transit:return
	var stage=GameData.flags.get("mail")
	if stage==null:
		hud.show_banner("黄铜夹子下压着一张回执","「停电时，到大厅后面上楼，转动手轮。听到铃声再来取件。」")
	elif stage=="desk":
		envelope.hide()
		GameData.flags.mail="bag"
		SoundEngine.play_sfx("chime",-12.)
		hud.show_banner("收件人　·　拉多镇北巷面包房，柳婶","邮戳已经褪了色。把这封挂号信亲手交给她。")

func deliver(person,hud)->void:
	if person.item.data.kind!="baker" or GameData.flags.get("mail")!="bag":return
	GameData.flags.mail="received"
	GameData.capsules+=2
	GameData.notify_stats()
	hud.modal_closed.connect(func():
		SoundEngine.play_sfx("chime",-11.)
		hud.show_banner("签收　·　迟到的信","柳婶把两粒回复胶囊塞进了你的上衣口袋。"),CONNECT_ONE_SHOT)

func roadside(world:WorldBuilder,scrub:Array,verge:Array,petals:Array,stones:Array)->void:
	var rng:=RandomNumberGenerator.new()
	rng.seed=81478
	var vines:Array[Transform3D]=[]
	var nettles:Array[Transform3D]=[]
	var grass:Array[Transform3D]=[]
	var tree_rows:=[[],[],[]]
	var trunks:=StaticBody3D.new()
	trunks.name="StreetTrees"
	add_child(trunks)
	var roots:Array[Vector4]=[]
	for spec in [[-6.148,-32.126,2,.731],[6.116,-38.449,1,.806],[6.19,-16.411,0,.682],
			[-6.347,-12.697,2,.674],[-11.791,-5.354,1,.687],[-35.875,5.473,0,.71],
			[-6.612,9.252,0,.911],[12.778,13.33,1,.786],[-20.433,6.169,2,.719],
			[-8.149,-38.497,1,.789],[19.791,-43.011,2,1.011],[38.437,-16.741,2,1.17],
			[-37.311,42.229,1,.911],[37.528,9.175,2,.719],[-34.131,-44.36,2,.917]]:
		var p:=Vector3(spec[0],.085 if spec[1]<-4.29 and absf(spec[0])<7.9 else .013,spec[1])
		var sc:float=spec[3]
		var base:=Basis(Vector3.UP,rng.randf()*TAU).scaled(Vector3.ONE*sc)
		tree_rows[spec[2]].append(Transform3D(base,to_global(p)))
		var core:=CollisionShape3D.new()
		var cylinder:=CylinderShape3D.new()
		cylinder.radius=sc*[.321,.359,.238][spec[2]]
		cylinder.height=sc*3.382
		core.shape=cylinder
		core.position=p+Vector3.UP*cylinder.height*.5
		trunks.add_child(core)
		roots.append(Vector4(p.x,p.z,1.481,.931))
	var bark:=world._make_pbr_mat("bark_brown_01",Color("#a69278"),.916,.0,Vector3.ONE*.83)
	var fronds:=ShaderMaterial.new()
	fronds.shader=preload("res://shaders/foliage.gdshader")
	fronds.set_shader_parameter("branches",load("res://assets/textures/foliage/jacaranda.jpg"))
	fronds.set_shader_parameter("opacity",load("res://assets/textures/foliage/jacaranda_alpha.png"))
	world.vegetation.append(fronds)
	for i in 3:
		var tree:=preload("res://scripts/trees.gd").new().jacaranda(i,bark,fronds)
		for t:Transform3D in tree_rows[i]:
			var plant:=MeshInstance3D.new()
			plant.mesh=tree
			plant.visibility_range_end=138.
			plant.visibility_range_end_margin=8.
			world.add_child(plant)
			plant.transform=t
	# The survivors weed the footpath to the post office. Water collects
	# in the broken gutter, beside the sinks and along two ribbons of rail.
	for item in [[-6.18,-24.6,.85,12.4],[5.477,-30.,.56,10.2],[4.793,-19.937,.573,2.176],
			[-5.13,-11.283,.514,3.832],[11.42,-14.12,1.583,8.163],[12.279,-33.893,1.2,5.836],
			[-7.182,-23.132,.84,12.98],[-32.121,-4.892,7.422,.619],[-13.469,-5.331,4.437,.612],
			[-26.24,1.131,15.474,.321],[-27.53,-.474,15.308,.29],[-31.528,4.665,8.371,.681],
			[-18.124,14.136,1.061,5.247],[-17.451,25.571,1.31,4.672],[-19.139,8.473,11.973,.593],
			[9.431,4.071,1.943,3.514],[12.524,-1.859,1.219,1.492],[8.419,-3.926,3.176,1.517],
			[-9.596,20.986,3.741,1.32],[10.311,20.693,3.141,1.55],[-8.653,15.601,1.02,3.943],
			[10.912,12.843,1.015,2.994],[-9.119,6.011,4.834,.719],[20.141,11.564,4.261,1.477],
			[29.611,10.96,6.314,.913],[17.887,34.052,.168,6.278],[23.416,41.979,7.981,1.167],
			[-10.919,42.803,12.831,.342],[-26.226,-38.828,11.034,1.177],
			[-43.178,-5.312,5.91,1.144],[-45.019,6.327,7.975,1.641],
			[-51.248,-11.624,9.724,6.158],[-46.519,12.227,6.341,7.419]]:
		roots.append(Vector4(item[0],item[1],item[2],item[3]))
	for patch in roots:
		for j in ceili(24.+(patch.z+patch.w)*5.82):
			var radial:=Vector2.from_angle(rng.randf()*TAU)*pow(rng.randf(),.602)
			var p:=Vector2(patch.x,patch.y)+radial*Vector2(patch.z,patch.w)
			if absf(p.x)<4.15 and p.y<4.:continue
			var raised:=(absf(p.x)>5.321 and absf(p.x)<8.361 and p.y< -5.7 and p.y> -43.6)
			raised=raised or (p.x< -5.65 and p.x> -39.68 and (p.y< -4.263 and p.y> -6.091 or p.y>4.838 and p.y<6.661))
			var site:=to_global(Vector3(p.x,.112 if raised else -.012,p.y))
			site.y=world.height_at(site.x,site.z)+(.112 if raised else -.012)
			var align:=world._align_to_normal(world.normal_at(site.x,site.z),rng.randf()*TAU)
			var pose:=Transform3D(align,site)
			var scale_factor:=rng.randf_range(.761,1.612)
			if j%16==0:
				if j%32==0:verge.append(pose.scaled_local(Vector3.ONE*scale_factor))
				elif j%3:petals.append(pose.scaled_local(Vector3.ONE*scale_factor))
				else:scrub.append(pose.scaled_local(Vector3.ONE*scale_factor*.836))
			elif j%8==0:
				var size:=rng.randf_range(.11,.363)
				pose.origin.y-=.079*size
				stones[j%3].append(pose.scaled_local(Vector3(size,size*.453,size)))
			elif j%5==0:vines.append(pose.scaled_local(Vector3.ONE*scale_factor*1.167))
			elif j%3==0:nettles.append(pose.scaled_local(Vector3.ONE*scale_factor*1.39))
			else:grass.append(pose.scaled_local(Vector3.ONE*scale_factor*3.643))
	world._spawn_model_mm("weed_plant_02",vines,false,47.)
	world._spawn_model_mm("nettle_plant",nettles,false,48.)
	world._spawn_model_mm("grass_bermuda_01",grass,false,39.)
