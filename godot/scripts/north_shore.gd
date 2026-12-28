extends Node3D

## The apartments and switch house share a single electrical circuit.
const CRATE:=Vector2(-51.547,-168.873)
var sluice:=preload("res://scripts/sluice.gd").new()
var lantern:=preload("res://scripts/lantern.gd").new()
var flats:Node3D
var station:Node3D
var line:=PackedVector2Array()
var hall:Node3D
var breaker:Node3D
var spools:Array[Node3D]=[]
var lamps:=Node3D.new()
var bulbs:StandardMaterial3D
var recorder:=AudioStreamPlayer3D.new()
var relay:=AudioStreamPlayer3D.new()

func build(world)->void:
	var h:float=GameData.POI.works.height
	var cooling:Node3D=world._place_structure(self,"works",Vector3(-85,h,-179),-.168)
	hall=world._place_structure(self,"turbine",cooling.to_global(Vector3(-23.17,0,31.004)),cooling.rotation.y-.064)
	flats=world._place_structure(self,"residence",Vector3(-17.6,h,-193.),0.)
	station=world._place_structure(self,"substation",Vector3(-56.85,h,-177.),PI*.5)
	world._place_structure(self,"bus_stop",Vector3(-24.374,h,-163.119),PI-.24)
	world._place_structure(self,"works_yard",Vector3(0,h,0),0.)
	world._place_structure(self,"boiler_feed",Vector3(0,h,0),0.)
	for support in ["takeoff_tower","crossing_tower","ridge_tower","kneeling_tower","downed_line"]:
		var tower:Node3D=world._place_structure(self,support,Vector3(0,h,0),0.)
		# The pivot is surveyed at the centre of the concrete pads.
		var origin:Vector3=tower.get_child(0).global_position
		line.append(Vector2(origin.x,origin.z))
	var run:=line[-1]-line[-2]
	world.terrain_mat.set_shader_parameter("downed_span",Vector4(line[-1].x,line[-1].y,run.normalized().x,run.normalized().y))
	for j in [-1.,0.,1.]:
		var p:Vector2=line[-1]-run.normalized()*(19.487+j*.851)+run.normalized().orthogonal()*j*5.953
		var discs:Node3D=world._place_structure(self,"shattered_discs",Vector3(p.x,world.height_at(p.x,p.y),p.y),.625+j*1.723,false)
		discs.basis=world._align_to_normal(world.normal_at(p.x,p.y),discs.rotation.y)
	# Only the exterior is needed in views from across the reservoir.
	var contents:Node3D=world._place_structure(flats,"tenants",Vector3.ZERO,0.)
	contents.get_child(0).visibility_range_end=78.
	world._furniture(flats,[
		["painted_wooden_chair_01",-11.164,3.812,.136,1.053,3.452],
		["painted_wooden_chair_01",-11.498,1.848,2.44,1.051,3.452],
		["painted_wooden_chair_01",-7.542,-3.085,PI-.231,.982,3.452],
		["painted_wooden_chair_01",-13.011,2.767,-1.351,1.011,6.792],
		["metal_stool_02",-10.724,2.457,.761,.694,6.792],
		["metal_tool_chest",-3.204,-2.792,.124,1.245,.112],
		["old_military_crate",-9.613,-3.171,-.15,1.268,.112],
		["metal_jerrycan",-3.803,-2.334,.642,.611,6.792],
	])
	for prop in [["covered_car",-6.152,-181.716,-1.932,1.086],["concrete_road_barrier",-33.558,-192.617,1.571,1.306],
		["old_tyre",-7.641,-174.182,-.912,1.141],["old_military_crate",CRATE.x,CRATE.y,.264,1.18],
		["dead_tree_trunk_02",-20.486,-153.621,.267,1.237],["Barrel_01",-51.041,-171.61,.17,1.173],
		["painted_wooden_bench",-30.648,-183.921,-.183,1.71],["old_tyre",-8.433,-174.659,.493,1.171]]:
		world._spawn_model_grounded(prop[0],prop[1],prop[2],prop[3],prop[4],self,-.034,true)
	breaker=world._place_structure(station,"power_blade",Vector3(0,1.259,.273),0.,false)
	station.add_child(relay)
	relay.stream=load("res://assets/ambience/relay.ogg")
	relay.position=breaker.position
	relay.unit_size=3.31
	relay.volume_db=-3.
	world.interactables.append({"pos":station.to_global(Vector3(0,.12,.891)),"action":"breaker",
		"label":"合上家属区电闸","radius":2.217,"on_foot":true})
	var head:=Vector3(-3.774,4.271,.781)
	var tilt:=Basis(Vector3.RIGHT,-.113)
	for side in [-1.,1.]:
		var reel:Node3D=world._place_structure(flats,"spool",head+tilt*Vector3(.241*side,.321,.315),0.,false)
		reel.rotation.x=-.113
		spools.append(reel)
	flats.add_child(recorder)
	recorder.stream=load("res://assets/ambience/last_bus.ogg")
	recorder.position=head+Vector3(0,.242,.254)
	recorder.unit_size=3.1
	recorder.max_distance=14.4
	recorder.max_db=-2.
	recorder.attenuation_filter_cutoff_hz=4200.
	recorder.attenuation_filter_db=-8.
	world.interactables.append({"pos":flats.to_global(Vector3(-3.774,3.452,1.315)),
		"action":"tape","label":"检查开盘录音机","radius":1.956,"on_foot":true})
	bulbs=world._finishes.filament
	bulbs.emission_enabled=true
	bulbs.emission=Color("#ffd79a")
	add_child(lamps)
	var lights:=[]
	for floor_index in 3:
		var y:=.112+3.34*floor_index
		lights.append(flats.to_global(Vector3(0,y+2.681,4.122)))
		for x in [-12.046,-5.916]:
			lights.append(flats.to_global(Vector3(x,y+2.423,2.62)))
	lights.append(flats.to_global(Vector3(0,2.636,6.935)))
	for z in [-2.331,2.314,5.173]:
		lights.append(station.to_global(Vector3(0,3.0 if z>4. else 3.678,z)))
	for z in [-3.772,1.423]:
		lights.append(hall.to_global(Vector3(-12.376,7.32,z)))
	world._room_lamps(lamps,lights,Color("#ffdc9b"))
	for light in lamps.get_children():
		if not light is SpotLight3D:continue
		light.distance_fade_begin=46.
		light.distance_fade_length=25.
		light.distance_fade_shadow=15.
		light.spot_range=5.434
		light.light_energy=4.613
	for x in [-7.481,3.994]:
		for z in [-3.65,3.698]:
			var bay:=SpotLight3D.new()
			lamps.add_child(bay)
			bay.global_position=hall.to_global(Vector3(x,8.049,z))
			bay.rotation.x=-PI*.5
			bay.spot_angle=46.
			bay.spot_range=16.1
			bay.spot_attenuation=.736
			bay.light_color=Color("#dae8ff")
			bay.light_energy=30.73
			bay.light_volumetric_fog_energy=1.3
			bay.distance_fade_enabled=true
			bay.distance_fade_begin=43.
			bay.distance_fade_length=18.
			bay.distance_fade_shadow=17.
			bay.shadow_enabled=true
	add_child(sluice)
	sluice.build(world)
	add_child(lantern)
	lantern.build(world)
	world._room_lamps(lamps,[lantern.cab.to_global(Vector3(.0,10.122,.122))],Color("#ffda92"))
	reset()

func under_wires(point:Vector2)->bool:
	for i in range(1,line.size()):
		var nearest:=Geometry2D.get_closest_point_to_segment(point,line[i-1],line[i])
		var limit:=9.186 if i==line.size()-1 else 6.012
		if nearest.distance_squared_to(point)<limit*limit:return true
	return false

func _process(dt:float)->void:
	if recorder.playing:
		spools[0].rotate_object_local(Vector3.BACK,dt*3.361)
		spools[1].rotate_object_local(Vector3.BACK,dt*2.833)

func _supply(connected:bool)->void:
	sluice.powered=connected
	lantern.power(connected and GameData.flags.has("beacon"))
	lamps.visible=connected
	bulbs.emission_energy_multiplier=3.74 if connected else 0.

func reset()->void:
	var connected:bool=GameData.flags.get("power",false)
	breaker.rotation.x=.083 if connected else 1.868
	_supply(connected)
	recorder.stop()

func restore_power()->void:
	if GameData.flags.get("power",false):return
	GameData.flags.power=true
	relay.play()
	var motion:=create_tween()
	motion.tween_property(breaker,"rotation:x",.083,.32).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_IN)
	motion.tween_callback(_supply.bind(true))
	motion.tween_interval(.08)
	motion.tween_callback(_supply.bind(false))
	motion.tween_interval(.146)
	motion.tween_callback(_supply.bind(true))

func play_tape(hud)->void:
	if not GameData.flags.get("power",false):
		hud.show_banner("开盘录音机　·　电源指示灯不亮","顺着阳台外的架空线找找，西侧两排变压器中间是配电间。",Color("#f4ce98"))
		return
	if recorder.playing:
		recorder.stop()
		return
	recorder.play()
	var contents:="一只过期的月票夹，夹层里还剩两颗回复胶囊。"
	if not GameData.flags.get("last_bus",false):
		GameData.flags.last_bus=true
		GameData.capsules+=2
		GameData.notify_stats()
		contents="收好月票和两颗回复胶囊。车票背面印着「终点　灰港北口」。"
	else:
		contents="票夹还在，月票的最后一格有了剪口。" if GameData.flags.has("ticket") else "月票的最后一个孔没有打。"
	hud.show_banner("磁带盒背面　·　末班车", "“妈，听见喇叭就下楼，我在老地方等你。”　"+contents,Color("#efcb95"))

func overgrowth(world,grass_mesh:Mesh)->void:
	var rng:=RandomNumberGenerator.new()
	rng.seed=36851
	var grass:Array[Transform3D]=[]
	var blossom:Array[Transform3D]=[]
	var scrub:Array[Transform3D]=[]
	# A thin fan of volunteer plants radiates from the footings and broken curbs.
	# Leave the tracks and door thresholds clear.
	for row in [
		[-35.,-180.35,-20.43,-180.35,.447],[-15.2,-180.41,-6.37,-180.41,.411],
		[-36.13,-171.88,-29.64,-171.88,.648],[-16.38,-172.,-7.006,-172.,.536],
		[-31.981,-186.65,-28.237,-186.38,.784],[-25.334,-186.207,-20.23,-185.819,.886],
		[-12.39,-185.249,.462,-186.379,2.552],[-4.09,-181.89,-.34,-167.33,2.318],
		[-4.45,-173.32,-9.038,-166.551,1.47],[-14.93,-163.021,-11.303,-165.619,.873],
		[-30.804,-166.593,-33.942,-163.41,1.671],[-26.928,-161.485,-21.18,-160.813,.584],
		[-35.63,-157.027,-28.9,-157.008,1.813],[-21.,-156.896,-7.982,-156.711,1.461],
		[-58.97,-165.116,-46.723,-165.208,1.332],[-62.,-190.06,-46.721,-189.717,1.451],
		[-52.032,-181.76,-50.04,-187.845,1.393],[-51.951,-172.957,-50.853,-166.3,1.449],
		[-36.113,-185.2,-34.582,-201.891,.978],[-39.606,-195.233,-51.761,-193.243,1.813],
		[-69.772,-166.394,-82.73,-151.863,2.114],[-89.393,-166.723,-125.,-166.463,2.814],
		[-132.,-147.72,-78.,-144.1,3.128]]:
		var a:=Vector2(row[0],row[1])
		var to:=Vector2(row[2],row[3])
		var count:=int(a.distance_to(to)*7.716)
		for i in count:
			var offset:=Vector2.from_angle(rng.randf()*TAU)*pow(rng.randf(),1.72)*float(row[4])
			var p:=a.lerp(to,rng.randf())+offset
			if p.distance_squared_to(CRATE)<.57:continue
			var base:=Vector3(p.x,world.height_at(p.x,p.y)-.026,p.y)
			var b:=Basis(Vector3.UP,rng.randf()*TAU)
			var size:=rng.randf_range(.529,1.477)
			if i%17==3 and row[4]>.58:
				scrub.append(Transform3D(b.scaled(Vector3.ONE*size),base))
			elif i%31==6:blossom.append(Transform3D(b.scaled(Vector3.ONE*size*1.881),base))
			else:grass.append(Transform3D(b.scaled(Vector3(size,size*1.363,size)),base))
	world._spawn_chunks("Grass",grass_mesh,grass,false,66.)
	world._spawn_model_mm("wild_rooibos_bush",scrub,true,74.)
	world._spawn_model_mm("flower_gazania",blossom,false,49.)
