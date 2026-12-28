extends Node3D

## A disused grain elevator. All positions below are in the loading yard's frame.
const GATE:=37.5
const HINGE:=5.6
const SWING:=1.515
var leaves:Array[AnimatableBody3D]=[]
var lamps:Array[Node3D]=[]
var sweep:=.0
var packing:Node3D
var repair:Node3D
var jail:Node3D
var shutter:AnimatableBody3D
var ribbon:=preload("res://scripts/ribbon.gd").new()
const CELL:=Vector3(0,.087,1.796)
const OPEN:=Vector3(2.651,.087,1.796)
const WINDOW:=Vector3(0,1.683,-4.443)

func build(world:WorldBuilder)->void:
	name="GrainElevator"
	var site:Dictionary=GameData.POI.fort
	position=Vector3(site.pos.x,site.height,site.pos.y)
	for s in [-1,1]:
		for i in 6:
			var wall:int=([2,0,0,1,2,1] if s<0 else [0,1,2,1,0,2])[i]
			world._place_structure(self,"yard_wall_%d"%wall,Vector3(31.25*s,0,12.5*(i-2.5)),s*PI*.5)
		world._place_structure(self,"yard_wall_%d"%(0 if s<0 else 2),Vector3(25.*s,0,GATE),.0)
	for i in 5:
		world._place_structure(self,"yard_wall_%d"%[1,2,0,1,0][i],Vector3((i-2)*12.5,0,-GATE),PI)
	world._place_structure(self,"bridgehouse",Vector3(0,0,GATE),.0)
	for s in [-1,1]:
		var leaf:=world.moving_structure(self,"iron_west" if s<0 else "iron_east",Vector3(s*HINGE,0,GATE))
		leaves.append(leaf)
		for d in [-1,1]:
			world._porch(to_global(Vector3(4.81*s,5.824,GATE+2.427*d)),4.23)
			world.street_lights.back().shadow_enabled=false
	world.interactables.append({"pos":to_global(Vector3(.0,.0,GATE+8.452)),
		"action":"iron_gate","label":"观察匪帮铁门","radius":9.78,"on_foot":false})
	_open(1. if GameData.flags.has("breach") else .0)
	var plant:=world._place_structure(self,"headhouse",Vector3(14.832,0,26.372),.0)
	world._place_structure(plant,"elevator_drive",Vector3(0,.078,0),PI)
	var bulb:=OmniLight3D.new()
	plant.add_child(bulb)
	bulb.position=Vector3(.132,3.573,.362)
	bulb.omni_range=6.863
	bulb.light_color=Color("#ffd597")
	bulb.light_energy=3.89
	bulb.distance_fade_enabled=true
	bulb.distance_fade_begin=28.
	bulb.distance_fade_length=13.
	world._place_structure(self,"silo_poured",Vector3(-15.141,0,26.372),PI)
	world._place_structure(self,"silo_lined",Vector3(-25,0,26.372),-2.244)
	world._place_structure(self,"silo_lined",Vector3(24.894,0,26.372),2.686)
	world._place_structure(self,"bucket_auger",Vector3(0,23.916,26.638),.0)
	world._place_structure(self,"flour_lorry",Vector3(-13.844,-.016,41.685),-.312)
	world._place_structure(self,"blockade",Vector3(13.018,-.045,41.791),.061)
	_depots(world)
	_prison(world)
	_searchlight(world,Vector3(-5.522,9.37,38.743))
	_searchlight(world,Vector3(7.055,6.091,38.52))
	_searchlight(world,Vector3(11.316,27.598,22.044))
	_patrol()

func _searchlight(world:WorldBuilder,at:Vector3)->void:
	var lamp:=world._place_structure(self,"watch_lamp",at,.0,false)
	lamps.append(lamp)
	var light:=SpotLight3D.new()
	lamp.add_child(light)
	light.position=Vector3(0,.56,.384)
	light.rotation=Vector3(-.35,PI,0)
	light.spot_range=69.74
	light.spot_attenuation=.548
	light.spot_angle=10.97
	light.spot_angle_attenuation=.843
	light.light_size=.183
	light.distance_fade_enabled=true
	light.distance_fade_begin=95.
	light.distance_fade_length=35.
	light.light_color=Color("#d4ebff")
	light.light_energy=14.69
	light.light_volumetric_fog_energy=1.331
	light.visible=false

func night_lights(level:float)->void:
	for lamp in lamps:
		lamp.get_child(-1).visible=level>.1 and not GameData.flags.has("boss_mane")

func _process(dt:float)->void:
	if GameData.flags.has("boss_mane"):return
	sweep+=dt
	_patrol()

func _patrol()->void:
	for i in lamps.size():
		var angle:=.83*sin(i*3.61+sweep*(.411+.028*i))
		lamps[i].rotation.y=angle+float([.19,-.462,PI+.36][i])
		lamps[i].rotation.x=.445 if i==2 else .088+.074*cos(sweep*.681+i)

func _open(portion:float)->void:
	leaves[0].rotation.y=portion*SWING
	leaves[1].rotation.y=-portion*SWING


func roadside(world:WorldBuilder,scrub:Array,verge:Array,gravel:Array)->void:
	var rng:=RandomNumberGenerator.new()
	rng.seed=517522
	for s in [-1,1]:
		for i in 87:
			var point:=Vector2(s*rng.randf_range(6.85,31.33),rng.randf_range(38.13,44.28))
			if i<42:point=Vector2(s*rng.randf_range(30.32,36.333),rng.randf_range(-39.4,39.32))
			if i<15:point=Vector2(s*rng.randf_range(1.163,32.793),rng.randf_range(-39.459,-36.38))
			if i>72:point=Vector2(s*rng.randf_range(5.763,28.967),rng.randf_range(44.397,66.328))
			point+=GameData.POI.fort.pos
			for j in rng.randi_range(5,16):
				var q:=point+Vector2.from_angle(rng.randf()*TAU)*rng.randf_range(.018,1.934)
				if world.road_distance(q.x,q.y)<4.317:continue
				var at:=Vector3(q.x,world.height_at(q.x,q.y),q.y)
				var rot:=world._align_to_normal(world.normal_at(q.x,q.y),rng.randf()*TAU)
				if j%6==0:
					var size:=rng.randf_range(.443,1.181)
					var t:=Transform3D(rot.scaled(Vector3.ONE*size),at-Vector3.UP*.044)
					if i%3==1:scrub.append(t)
					else:verge.append(t)
				else:
					WorldBuilder.Landforms.scatter(gravel,at,rot,rng.randf_range(.038,.282))


func inside(point:Vector3)->bool:
	var local:=to_local(point)
	return absf(local.x)<31.25 and absf(local.z)<GATE

func is_gate(target:Variant)->bool:
	# A ray may hit terrain, a vehicle, or nothing. A typed Array rejects
	# those unrelated classes even for a simple membership lookup.
	return target is AnimatableBody3D and leaves.has(target)

func accepts_round(target:Variant)->bool:
	return not GameData.flags.has("breach") and GameData.flags.has("boss_shark") and is_gate(target)

func examine()->void:
	if GameData.flags.has("boss_shark"):
		GameData.toast("对准门扇，主炮会自动装填铁头弹。保持距离再开火。")
	else:
		GameData.banner_requested.emit("戈麦斯的徽记","普通炮弹只能留下浅坑。去红沙公路找沙鲨吞下的运弹车。",Color("#ffbd71"))

func hit_gate(iron:bool)->void:
	if GameData.flags.has("breach"):return
	if not iron or not GameData.flags.has("boss_shark"):
		examine()
		return
	GameData.flags.breach=true
	var swing:=create_tween().set_process_mode(Tween.TWEEN_PROCESS_PHYSICS)
	swing.tween_method(_open,.0,1.035,1.572).set_trans(Tween.TRANS_QUART).set_ease(Tween.EASE_OUT)
	swing.tween_method(_open,1.035,1.,.452).set_trans(Tween.TRANS_SINE)
	SoundEngine.play_at("iron_gate",to_global(Vector3(0,2.756,GATE)),.0)
	GameData.banner_requested.emit("铁门已破","无线电里传来一个男人的声音。   「红色的战车……你就是红狼？」",Color("#ffb275"))
	GameData.notify_stats()


func _prison(world:WorldBuilder)->void:
	jail=world._place_structure(self,"bath_block",Vector3(0,0,-31.678),.0)
	world._place_structure(jail,"old_ward",Vector3.UP*.089,.0)
	world._place_structure(jail,"steam_header",Vector3.UP*.089,.0)
	shutter=world.moving_structure(jail,"cell_gate",OPEN if GameData.flags.has("boss_mane") else CELL)
	ribbon.position=WINDOW
	jail.add_child(ribbon)
	for pos:Vector3 in [Vector3(-7.613,3.084,-1.581),Vector3(7.529,3.134,-1.296),Vector3(.0,3.172,3.512),Vector3(1.868,1.368,-3.917)]:
		var lamp:=OmniLight3D.new()
		jail.add_child(lamp)
		lamp.position=pos
		lamp.light_color=Color("#ffab5d") if pos.y<2. else Color("#ffe4b7")
		lamp.omni_range=4.96 if pos.y<2. else 7.828
		lamp.light_energy=1.911 if pos.y<2. else 4.022
		lamp.distance_fade_enabled=true
		lamp.distance_fade_begin=26.
		lamp.distance_fade_length=8.
	# The cell and side rooms use the same lights at night as in daylight.
	for x in [-1.39,1.39]:
		world._porch(jail.to_global(Vector3(x,3.398,6.291)),4.517)
		world.street_lights.back().shadow_enabled=false
	world.interactables.append({"pos":jail.to_global(Vector3(.0,.095,-4.219)),"radius":1.731,
		"action":"ribbon","on_foot":true,"label":"解下窗栏上的红发带"})

func release()->void:
	var motion:=create_tween().set_process_mode(Tween.TWEEN_PROCESS_PHYSICS)
	motion.tween_property(shutter,"position",OPEN,1.732).set_trans(Tween.TRANS_SINE)
	SoundEngine.play_at("unlatch",shutter.global_position,1.)
	night_lights(.0)


func _depots(world:WorldBuilder)->void:
	packing=world._place_structure(self,"bagging_hall",Vector3(-24.688,0,-10.831),PI*.5)
	world._place_structure(packing,"hopper_scales",Vector3.UP*.127,.0)
	repair=world._place_structure(self,"recovery_bay",Vector3(24.743,0,-11.921),-PI*.5)
	world._place_structure(repair,"parts_hull",Vector3.UP*.122,.0)
	_cache(world,packing,Vector3(-1.186,.126,1.676),-.31,true)
	_cache(world,repair,Vector3(.676,.124,2.642),.212,false)
	for bay in [packing,repair]:
		for side in [-1,1]:
			world._porch(bay.to_global(Vector3(side*3.89,4.281,4.763)),5.384)
			world.street_lights.back().shadow_enabled=false
	world._place_structure(self,"weighbridge",Vector3(-12.27,0,10.17),.241)
	world._place_structure(self,"carrier_shell",Vector3(11.537,0,5.878),-.413)
	world._place_structure(self,"grain_stop",Vector3(14.642,0,15.678),-.273)
	world._place_structure(self,"road_block",Vector3(-12.885,0,-2.121),-.969)
	world._place_structure(self,"road_block",Vector3(15.514,0,-22.828),.584)
	for data in [[packing,-2.16,3.712,2.192],[packing,2.16,3.71,-1.836],
			[repair,1.261,4.347,2.796],[repair,-4.807,4.347,2.836]]:
		var lamp:=OmniLight3D.new()
		data[0].add_child(lamp)
		lamp.position=Vector3(data[1],data[2],data[3])
		lamp.light_color=Color("#ffddaf") if data[0]==packing else Color("#cadffa")
		lamp.light_energy=3.743
		lamp.omni_range=7.92
		lamp.distance_fade_enabled=true
		lamp.distance_fade_begin=43.
		lamp.distance_fade_length=11.

func _cache(world:WorldBuilder,bay:Node3D,at:Vector3,turn:float,medical:bool)->void:
	var action:="fort_aid" if medical else "fort_gold"
	var box:=world._place_structure(bay,"drug_box" if medical else "strongbox",at,turn)
	var hinge:=world._place_structure(box,"crate_lid",Vector3(.0,.625,-.417),.0,false)
	if GameData.flags.has(action):hinge.rotation.x=-1.813
	world.interactables.append({"pos":box.to_global(Vector3(0,.07,.521)),"radius":1.53,
		"action":action,"on_foot":true,"lid":hinge,
		"label":"打开急救箱" if medical else "打开保险箱"})

func collect(item:Dictionary)->void:
	if GameData.flags.has(item.action) or not GameData.flags.has("breach"):return
	GameData.flags[item.action]=true
	var hinge:=item.lid as Node3D
	var open:=create_tween()
	open.tween_property(hinge,"rotation:x",-1.813,.673).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)
	SoundEngine.play_at("unlatch",hinge.global_position,-5.)
	if item.action=="fort_aid":
		GameData.ampoules+=3
		GameData.toast("强效回复剂 × 3　　重伤时按 ↓ 优先使用" if GameData.pad.using else "强效回复剂 × 3　　重伤时按 3 优先使用")
	else:
		GameData.gold+=2000
		GameData.toast("找回了运粮车的货款　　+2,000 G")
	GameData.notify_stats()
