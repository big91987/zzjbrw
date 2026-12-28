extends Control

## A field notebook. The plan, minimap and noticeboard use the same terrain samples.
signal chosen
const Ladder:=preload("res://scripts/ladder.gd")
const PAGES := ["沿线全图","拉多镇","波布镇","灰港旧城"]
const TOWNS := ["","lado","bobu","oldcity"]
const NOTES := {
	"inn":"找挂着晾衣绳的二层外廊。正门进店，沿西侧楼梯上楼。",
	"shop_item":"条纹雨篷下卖胶囊和装甲片。北门旁有条铁梯，通往楼上的果汁作坊。",
	"shop_wpn":"铁窗里是枪匠的柜台。绕到东侧，沿铁梯上北门岗楼，可以接入警戒频段。",
	"shop_tank":"锯齿屋顶下能换装主炮。绕过柜台，从黄黑门楣下进铸造间。",
	"bounty":"绕过长桌可以查看侦察照并标记路线。右手楼梯通往档案室，里面还留着钟绳。",
	"garage":"正门进去是检修道。想换车漆，从摩托工坊旁上二楼。",
	"exchange":"三拱廊里有电磁武器。西墙外的楼梯通往商队的沙盘室。",
	"clinic":"旧泵站里能看病。从左边的旋梯上楼是病房，救护车后门里有药柜。",
	"depot":"从东西两侧都能开进补弹车道。顺南侧的黄边铁梯上值班室，风车井送水后能打开冲洗阀。",
	"souk":"陶罐摊边上石梯，穿过领航员的房间，沿阳台上屋顶。铜望远镜还看得清远处的航线。",
	"bakery":"北门向西拐，双烟囱旧窑的柜台上有留给过路人的面包。",
	"cinema":"水塔西面的老放映厅。沿雨棚走到开着的双扇门，放映桌上还有一卷旧片。",
	"pump":"绕到风车背面，检查水槽上方的取水阀。",
}
const PAPER := Color("#e5d4ab")
const INK := Color("#242d2c")
const RUST := Color("#ad4024")
const GOLD := Color("#ffc45b")
const ATLAS := Rect2(0,0,680,680)
var world: WorldBuilder
var courier:Courier
var terrain: Texture2D
var page := 0
var cursor := 0
var entries: Array[Dictionary] = []
var pins:=PackedVector2Array()
var origin := Vector2.ZERO
var span := GameData.WORLD_SIZE
var player := Vector2.ZERO
var bearing := 0.0
var vehicle := Vector2.ZERO
var goal := {}
var route := PackedVector2Array()
var _planned_from := Vector2.INF
var _offset := Vector2.ZERO
var sight:=Vector2.INF
var _plan: SubViewport
var _overhead: Camera3D

func setup(w: WorldBuilder,bike:Courier) -> void:
	courier=bike
	world = w
	set_anchors_and_offsets_preset(PRESET_FULL_RECT)
	hide()
	# Use the surface weights already sampled by the terrain builder. North-west
	# hill shading and five-metre contours keep both passes legible at a glance.
	var n := WorldBuilder.GRID+1
	var image := Image.create(n,n,false,Image.FORMAT_RGBA8)
	for i in world.ground_vertices.size():
		var v := world.ground_vertices[i]
		var mix := world.cover_weights[i]
		var col := Color("#d2bf91").lerp(Color("#879474"),mix.g*.92).lerp(Color("#d7a071"),mix.b)
		var dx := v.y-world.ground_vertices[maxi(i-1,0)].y if i%n>0 else 0.
		var dz := v.y-world.ground_vertices[maxi(i-n,0)].y
		var slope := clampf((dx+dz)*.085,-.33,.19)
		col = col.lerp(Color("#b5ac94"),mix.a*.75).lightened(slope)
		if floorf(v.y/5.) != floorf((v.y-maxf(dx,dz))/5.):
			col = col.darkened(.145)
		if v.y<world.water_y:
			col = Color("#90b2a5").lerp(Color("#376172"),smoothstep(0,6,world.water_y-v.y))
		image.set_pixel(i%n,floori(float(i)/n),col)
	image.generate_mipmaps()
	terrain = ImageTexture.create_from_image(image)

# Render the settlement itself once when the player unfolds a district map.
# Door pins use the interactable transforms, so a moved shop stays registered.
func _draw_district() -> void:
	if not _plan:
		_plan=SubViewport.new()
		_plan.gui_disable_input=true
		_plan.size=Vector2i(680,680)
		_plan.world_3d=world.get_world_3d()
		_plan.positional_shadow_atlas_size=0
		add_child(_plan)
		_overhead=Camera3D.new()
		_overhead.environment=Environment.new()
		_overhead.environment.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
		_overhead.environment.ambient_light_color=Color("#fff5df")
		_overhead.environment.ambient_light_energy=2.4
		_plan.add_child(_overhead)
	_overhead.set_orthogonal(span,1.,102.)
	_overhead.position=Vector3(origin.x,78,origin.y)
	_overhead.rotation.x=-PI*.5
	_plan.render_target_update_mode=SubViewport.UPDATE_ONCE

func open_at(pos: Vector2, yaw: float, tank_pos: Vector2) -> void:
	player = pos
	vehicle = tank_pos
	bearing = yaw
	var local := 0
	for i in range(1,TOWNS.size()):
		var town: Dictionary = GameData.POI[TOWNS[i]]
		if player.distance_to(town.pos) < town.radius+3 or (TOWNS[i]=="oldcity" and player.distance_to(Vector2(world.city.coach.global_position.x,world.city.coach.global_position.z))<9.):
			local=i
	select_page(local)
	show()

func select_page(which: int) -> void:
	sight=Vector2.INF
	page = wrapi(which,0,PAGES.size())
	origin = Vector2.ZERO if not page else GameData.POI[TOWNS[page]].pos
	span = GameData.WORLD_SIZE if not page else (116. if TOWNS[page]=="oldcity" else 90.)
	if page: _draw_district()
	entries.clear()
	if not page:
		for key in GameData.POI:
			var poi: Dictionary = GameData.POI[key]
			var note: String = poi.desc
			if key=="oldcity" and GameData.flags.has("mail"):
				match GameData.flags.mail:
					"desk":note="送件筐停在旧邮局大厅的柜台上。"
					"bag":note="去拉多镇北巷的面包房，把最后的信交给柳婶。"
					"received":note="迟到的信送到了。邮袋里还留着一张空回执。"
			elif key=="solar" and GameData.flags.has("solar"):
				note="夜里和刮沙暴时，跟着检修道的黄灯能回盐滩。晴天，镜面会跟着太阳转。"
			elif key=="soundings" and GameData.flags.has("soundings"):
				note="红点是航道浮标。沿海崖往南能回断潮港，向北绕过暗礁就到黑石湾。"
			elif key=="petrel" and player.x< -266. and player.y<.0:
				note="贴浮标东侧往北游，过船尾找黄梯。进舱穿过水密门，潜望镜还能用。"
			elif key=="quay":
				note="从拉多镇往西。下车沿栈桥走到绞盘，找那批失落的备件。"
			elif key=="terminal" and GameData.flags.has("baggage"):
				note="灰谷线的检修班再也没有来取行李。" if GameData.flags.baggage=="collected" else "钥匙上的手提箱图案，和大厅里一只寄存柜的黄铜锁一样。"
			elif key=="works":
				if GameData.flags.get("last_bus",false):
					note="末班车上的路单写着，三十七人一个也没少。" if GameData.flags.has("ticket") else "月票还有最后一格。顺着拉多果园旁的弯路，去灰港北口找那辆红白相间的客车。"
				elif GameData.flags.get("power",false):
					note="已经送电。上家属楼二楼，往西进门，录音机就在桌上。"
				else:
					note="沿旧加油站东边的公路往北走。配电间在两排变压器中间，电闸还在。"
			elif key=="fort":
				if GameData.flags.has("ribbon"):
					note="天线上多了一条红发带。车队说，戈麦斯带妮娜往东走了。"
				elif GameData.flags.has("boss_mane"):
					note="黑鬃的车瘫在院里。下车穿过北边那座双烟囱旧浴室，看看牢房后窗。"
				elif GameData.flags.has("breach"):
					note="铲板挡得住炮，车尾的油箱可不行。红灯亮起时，一定要留出转向的余地。"
				elif GameData.flags.has("boss_shark"):
					note="从灰谷东站向北。对准两座筒仓之间的铁门，主炮自动装填铁头弹。"
				else:
					note="戈麦斯的人占了粮仓。盐滩的运弹车上有能炸开这道铁门的铁头弹。"
			elif key=="desert" and GameData.flags.get("boss_shark",false):
				note="运弹车里找到了一枚铁头弹。去灰谷东站以北的粮仓看看。" if not GameData.flags.has("breach") else "盐滩上的风，把沙鲨留下的沟填平了。"
			elif key=="pass" and GameData.flags.get("boss_cannon",false):
				note="巨炮已经哑火。沿着公路穿过山口，就能抵达波布。"
			entries.append({"id":key,"title":poi.name,"pos":poi.pos,"note":note})
	elif TOWNS[page]=="oldcity":
		var city:=world.city
		var note:="电车道以南，铜穹顶下的取件柜台。停电时还有手轮能用。"
		match GameData.flags.get("mail"):
			"desk":note="送件筐沿轨道到了楼下，在西侧柜台取走挂号信。"
			"bag":note="带上挂号信去拉多镇北巷，在面包房门前找柳婶。"
			"received":note="柳婶已经签收。回执上写着这座城最后的邮戳日期。"
		_door("post","旧邮局",city.post,.0,17.62,note)
		_door("press","晨报印刷厂",city.press,6.01,9.346,"从装卸门进入，绕过印刷机，上二楼看编辑桌上的最后一期晨报。")
		_door("store","百货商场",city.store,2.214,16.11,"铜檐下吊着一架邮机。走北面救济站的铁梯能上屋顶，摩天轮的电源在北岸。")
		_door("hotel","海景饭店",city.hotel,-.684,11.877,"从旋转门进大堂。柜台上留着夜班交接簿，三楼海景房有架望远镜。")
		_door("studio","旧照相馆",city.gallery,-9.173,7.609,"从拱廊进门，坐到布景前的圆凳上能留影。临街橱窗会换上你的照片。")
		_door("barber","理发店",city.gallery,-.62,7.609,"东侧连廊中间有一根三色灯柱，进去能看见整面银镜。")
		_door("keel","船骨酒馆",city.gallery,8.97,7.609,"门内悬着一副巨大的鱼骨。吧台用旧救生艇改成。")
		_door("tram","塌陷的电车线",city,8.5,-.27,"电车卡在塌方边上。顺着轨道向东看，水还在往低处流。")
		_door("shelter","西街车站",city,-28.89,-3.99,"顺着电车线往西，找玻璃雨棚和候车长椅。")
		_door("plant_bus","北岸末班车",city.coach,4.036,2.481,"果园下的弯道有辆红白客车。车门都开着，司机留了张路单。" if not GameData.flags.has("ticket") else "车里落下了行李。路单上说，车上的人全都到站了。")
		_door("tunnel","海岬隧道",city.port,.0,1.117,"穿过船锚石雕下的洞门，就到西岬渡口。沿北侧楼梯下去可以登船。")
	else:
		for item in world.interactables:
			if not NOTES.has(item.action):
				continue
			var p: Vector3 = item.pos
			if Vector2(p.x,p.z).distance_to(origin)>span*.5:
				continue
			var entry := {"id":item.action,"title":item.label,"note":NOTES[item.action],"pos":Vector2(p.x,p.z)}
			if item.has("building"):
				# Mark the street side, even when the counter is behind a thick wall.
				p = item.building.to_global(Vector3(0,0,item.door+.88))
				entry.pos = Vector2(p.x,p.z)
			elif item.has("entrance"):
				entry.title = "老放映厅" if item.action=="cinema" else "北巷面包房"
				entry.pos = Vector2(item.entrance.x,item.entrance.z)
				if item.action=="bakery" and GameData.flags.get("mail")=="bag":
					entry.note="在门前找到柳婶，亲手把灰港的挂号信交给她。"
			else:
				entry.title = "风车井"
				if GameData.flags.get("pump")=="restored":
					entry.note = "铜叶轮已经装好。有人在水槽边留下了搪瓷杯。"
			entries.append(entry)
	if page==1:
		var at:=world.mine.global_position
		entries.append({"id":"mine","title":"南井","pos":Vector2(at.x,at.z-4.84),
			"note":"从火塘沿钢轨往南，两辆矿车后面是井口。进升降笼后操作拉杆下井。"})
		var stop:=world.ropeway.lower.to_global(Vector3(-12.954,.0,.0))
		entries.append({"id":"ropeway","title":"赤岭索道","pos":Vector2(stop.x,stop.z),
			"note":"车库背后，沿木梯登车上赤岭。山顶选矿厂和南井救护站共用一路备用电。"})
	if page==2:
		var door:=world.springs.weaver.to_global(Vector3(-2.469,0,6.572))
		entries.append({"id":"weaving","title":"染坊","pos":Vector2(door.x,door.z),
			"note":"门口晾着三张织毯。绕过靛青染缸，后墙的木梯通往楼上住家。"})
		var basin:=world.springs.court.to_global(Vector3(-2.466,0,3.277))
		entries.append({"id":"cistern","title":"椰枣庭院","pos":Vector2(basin.x,basin.z),
			"note":"顺着水渠可以找到镇北的喷泉。沿着外墙上到屋顶能看见穹顶。"})
	var bounds:=Rect2(origin-Vector2.ONE*span*.5,Vector2.ONE*span)
	if not GameData.in_tank and bounds.has_point(vehicle):
		entries.append({"id":"tank","title":"红狼战车","pos":vehicle,"note":"上次停车的位置。走近车身后按 Y 登车。" if GameData.pad.using else "上次停车的位置。走近车身后按 F 登车。"})
	var parked:=Vector2(courier.position.x,courier.position.z)
	if not courier.occupied and bounds.has_point(parked):
		entries.append({"id":"courier","title":"邮运摩托","pos":parked,"note":"靠近后按 Y 骑车。按住 A 刹车，停稳后按 Y 下车。" if GameData.pad.using else "走近按 E 骑上摩托。按住空格刹车，停稳后按 F 下车。"})
	cursor = 0
	for i in entries.size():
		if entries[i].id == goal.get("id",""):
			cursor=i
	_place_pins()
	queue_redraw()

func _door(id:String,title:String,building:Node3D,x:float,z:float,note:String)->void:
	var at:=building.to_global(Vector3(x,0,z))
	entries.append({"id":id,"title":title,"pos":Vector2(at.x,at.z),"note":note})

func select() -> void:
	goal=entries[cursor]
	_planned_from=Vector2.INF
	update_course(player)
	chosen.emit()

func clear_course() -> void:
	goal={}
	route.clear()
	_planned_from=Vector2.INF

func restore_course(id:String,parked:Vector3,walker:Vector3,pin:Array=[])->void:
	clear_course()
	if id.is_empty():return
	vehicle=Vector2(parked.x,parked.z)
	player=vehicle if GameData.in_tank else Vector2(walker.x,walker.z)
	if id=="pin":
		if pin.size()==2:mark(Vector2(pin[0],pin[1]))
		return
	if focus(id):
		goal=entries[cursor]
		update_course(player)

func focus(id:String)->bool:
	for district in PAGES.size():
		select_page(district)
		for i in entries.size():
			if entries[i].id==id:
				cursor=i
				return true
	return false

# A pencil mark is a bearing. It must not claim to know a safe road
# through a lake, a collapsed wall or a cliff.
static func within_map(at:Vector2)->bool:
	return at.is_finite() and maxf(absf(at.x),absf(at.y))<=GameData.TRAVEL_LIMIT

func mark(at:Vector2)->void:
	if not within_map(at):return
	goal={"id":"pin","title":"自定标记","pos":at}
	route=PackedVector2Array([player,at])
	update_course(player)
	queue_redraw()

func _boarding_rail(destination:Vector2)->Node3D:
	if destination==GameData.POI.petrel.pos:return world.petrel.rail
	if destination==GameData.POI.soundings.pos:return world.soundings.ladder
	return null

func waypoint(pos:Vector2)->Vector2:
	if goal.id=="pin":return goal.pos
	var rail:=_boarding_rail(goal.pos)
	if rail and pos.distance_to(goal.pos)<39.:return Ladder.approach(rail)
	return goal.pos

func update_course(pos: Vector2) -> void:
	if goal.is_empty():
		return
	if goal.id=="pin":
		if pos.distance_to(goal.pos)<3.:clear_course()
		else:route[0]=pos
		return
	var rail:=_boarding_rail(goal.pos)
	var distance:=pos.distance_to(goal.pos)
	var arrived:=distance<(6. if GameData.POI.has(goal.id) else 3.)
	if rail:
		# Being underneath the deck is not an arrival.
		var rider:=courier.rider
		arrived=distance<12. and not GameData.in_tank and not rider.ladder.active and rider.position.y>=rail.global_position.y-.21
	if (goal.id=="tank" and GameData.in_tank) or (goal.id=="courier" and courier.occupied) or arrived:
		clear_course()
		return
	if pos.distance_to(_planned_from)<(1.62 if rail and distance<42. else 6.):
		if route.size()>1:
			route[0]=pos
		return
	_planned_from=pos
	route=route_between(pos,goal.pos)

func route_between(pos:Vector2,destination:Vector2)->PackedVector2Array:
	var direct:=PackedVector2Array([pos,destination])
	var square:Vector2=GameData.POI.oldcity.pos
	var west:=Rect2(square-Vector2(142.,51.),Vector2(192.,102.))
	var city:=west.has_point(pos) or west.has_point(destination)
	var rail:=_boarding_rail(destination)
	# Keep the return leg around the office even within the usual
	# straight-line arrival radius. The shore is close across the wall.
	var beach:=pos.x< -248. and pos.y>=.0 and pos.y<30.8
	if pos.distance_to(destination)<(14. if city else 40.):
		if not rail and not (beach and destination.y>31.):return direct
		if rail and pos.distance_to(Ladder.approach(rail))<8.:
			return PackedVector2Array([pos,Ladder.approach(rail),destination])
	# Split each road at the two closest projections. Starting mid-segment
	# must not send a driver back to the last junction.
	var graph := AStar2D.new()
	var vertices := {}
	var edges := []
	var roads:=GameData.roads.duplicate()
	if destination==GameData.POI.solar.pos or pos.distance_squared_to(GameData.POI.solar.pos)<52.*52.:
		roads.append(GameData.salt_track)
	var offshore:=pos.x< -266. and pos.y<.0
	var inlet:=destination==GameData.POI.petrel.pos or (pos.x< -82. and pos.y< -208.) or offshore
	var station:=destination==GameData.POI.soundings.pos or offshore or beach
	var cove:=PackedVector2Array()
	if inlet:
		cove=world.petrel.approach()
		roads.append(cove)
	if station:
		# The coast between the ship and the radar is a continuous cliff.
		# Leave the road between the harbour office and the covered car.
		# The open freight container north of the jetty has no exit.
		var approach:=Ladder.approach(world.soundings.ladder)
		roads.append(PackedVector2Array([roads[4][-1],Vector2(-250.028,31.697),Vector2(-249.973,23.481),
			Vector2(-274.,22.342),Vector2(-276.,-9.),Vector2(-275.,-54.473),
			approach,GameData.POI.soundings.pos]))
		if inlet:
			# Keep the swimmer east of the stern and west of the shoal midway.
			roads.append(PackedVector2Array([cove[-2],Vector2(-280.88,-233.),
				Vector2(-292.,-187.),Vector2(-292.,-143.),Vector2(-278.,-97.),
				approach]))
	if city:
		# Stay west of the collapsed street and use the two arcades beside the post office.
		for offsets in [[GameData.POI.ferry.pos-square,Vector2(-35.,.31),Vector2.ZERO,Vector2(8.,0)],
				[Vector2.ZERO,Vector2(0,10.)],[Vector2(-16.,37.),Vector2(-16.,10.),Vector2(0,10.),Vector2(15.,10.),Vector2(15.,37.)]]:
			var street:=PackedVector2Array()
			for offset in offsets:street.append(square+offset)
			roads.append(street)
	for road in roads:
		for i in road.size():
			var p: Vector2 = road[i]
			if not vertices.has(p):
				vertices[p]=graph.get_available_point_id()
				graph.add_point(vertices[p],p)
			if i>0:
				edges.append([road[i-1],p])
	var ends := []
	for end in [pos,Ladder.approach(rail) if rail else destination]:
		var best := INF
		var near := Vector2.ZERO
		var split := 0
		for i in edges.size():
			var p := Geometry2D.get_closest_point_to_segment(end,edges[i][0],edges[i][1])
			var d := p.distance_squared_to(end)
			if d<best:
				near=p
				best=d
				split=i
		if not vertices.has(near):
			vertices[near]=graph.get_available_point_id()
			graph.add_point(vertices[near],near)
			var edge: Array = edges.pop_at(split)
			edges.append([edge[0],near])
			edges.append([near,edge[1]])
		ends.append(vertices[near])
	for edge in edges:
		graph.connect_points(vertices[edge[0]],vertices[edge[1]])
	var path := graph.get_point_path(ends[0],ends[1])
	if path.size()<=1:return direct
	path.insert(0,pos)
	path.append(destination)
	return path

func _project(p: Vector2) -> Vector2:
	return (p-origin)*ATLAS.size.x/span+ATLAS.size*.5

func _on_ground(p:Vector2)->Vector2:
	return origin+(p-ATLAS.size*.5)*span/ATLAS.size.x

func _place_pins()->void:
	# Keep hit testing on the printed number. Only the ink moves, never
	# the doorway (or the vehicle) used by the road planner.
	pins.clear()
	var margin:=ATLAS.grow(-23.)
	var reserved:=[_project(player),Vector2(636,54)]
	for entry in entries:
		var door:=_project(entry.pos)
		if not ATLAS.has_point(door):
			pins.append(Vector2.INF)
			continue
		var pin:=door.clamp(margin.position,margin.end)
		for n in 129:
			var radius:=ceilf(n/16.)*12.
			var trial:=door+Vector2.UP.rotated(n*TAU/16.)*radius
			if not margin.has_point(trial):continue
			var clear:=true
			for taken:Vector2 in reserved:
				if trial.distance_to(taken)<(52. if taken==Vector2(636,54) else 43.):
					clear=false
					break
			if clear:
				pin=trial
				break
		pins.append(pin)
		reserved.append(pin)

func _page_box(i: int) -> Rect2:
	return Rect2(712+i*99,4,95,48)

func _row(i: int) -> Rect2:
	var step:=mini(45,floori(374./maxi(1,entries.size())))
	return Rect2(712,124+i*step,392,step-1)

func _gui_input(event: InputEvent) -> void:
	if not (event is InputEventMouseButton or event is InputEventMouseMotion):
		return
	var p: Vector2 = event.position-_offset
	sight=p if ATLAS.has_point(p) else Vector2.INF
	queue_redraw()
	if event is InputEventMouseButton and event.pressed and event.button_index==MOUSE_BUTTON_RIGHT and sight.is_finite():
		mark(_on_ground(sight))
		return
	var click: bool = event is InputEventMouseButton and event.pressed and event.button_index==MOUSE_BUTTON_LEFT
	if click:
		for i in PAGES.size():
			if _page_box(i).has_point(p):
				select_page(i)
				return
		if Rect2(712,629,392,51).has_point(p):
			clear_course()
			chosen.emit()
			return
		if not Rect2(-20,-20,1144,720).has_point(p):
			chosen.emit()
			return
	for i in entries.size():
		var at := pins[i]
		if _row(i).has_point(p) or (ATLAS.has_point(at) and p.distance_to(at)<21):
			cursor=i
			queue_redraw()
			if click:
				select()
			return

func navigate(key: Key) -> void:
	match key:
		KEY_LEFT,KEY_A: select_page(page-1)
		KEY_RIGHT,KEY_D: select_page(page+1)
		KEY_UP,KEY_W: cursor=wrapi(cursor-1,0,entries.size())
		KEY_DOWN,KEY_S: cursor=wrapi(cursor+1,0,entries.size())
		KEY_ENTER,KEY_KP_ENTER,KEY_E: select()
		KEY_M:
			if sight.is_finite():mark(_on_ground(sight))
		KEY_BACKSPACE:
			clear_course()
			chosen.emit()
	queue_redraw()

func _text(p: Vector2, string: String, pts: int, col: Color, width := -1., align := HORIZONTAL_ALIGNMENT_LEFT) -> void:
	draw_string(get_theme_default_font(),p,string,align,width,pts,col)

func _process(dt:float)->void:
	if not is_visible_in_tree():return
	var pad:=GameData.pad
	if pad.using and pad.neutral and pad.right:
		if not sight.is_finite():
			sight=_project(goal.get("pos",player))
			if not ATLAS.has_point(sight):sight=ATLAS.get_center()
		sight=(sight+pad.right*471.*minf(.06,dt)).clamp(Vector2.ONE,ATLAS.end-Vector2.ONE)
		queue_redraw()
	if page==0 and (GameData.flags.has("soundings") or GameData.flags.has("watch")):
		queue_redraw()

func _ruler()->void:
	var marked:bool=goal.get("id")=="pin"
	var p:=_project(goal.pos) if marked else Vector2.INF
	if ATLAS.has_point(p):
		draw_circle(p,10.,INK,true,-1.,true)
		draw_circle(p,8.,GOLD,true,-1.,true)
		draw_circle(p,4.,RUST,true,-1.,true)
	if not sight.is_finite() and not marked:
		_text(Vector2(715,98),"公路手册     /     "+PAGES[page],22,PAPER)
		return
	if sight.is_finite():
		for dir in [Vector2.UP,Vector2.RIGHT,Vector2.DOWN,Vector2.LEFT]:
			draw_line(sight+dir*6.,sight+dir*16.,PAPER,4.,true)
			draw_line(sight+dir*6.,sight+dir*16.,INK,1.75,true)
	var at:Vector2=_on_ground(sight) if sight.is_finite() else goal.pos
	var diff:=at-player
	var deg:=wrapi(roundi(rad_to_deg(atan2(diff.x,-diff.y))),0,360)
	var h:=world.height_at(at.x,at.y)-world.water_y
	var relief:=("水深 " if h<0. else "海拔 ")+"%.1f m"%absf(h)
	if not within_map(at):relief="界外"
	_text(Vector2(715,98),PAGES[page],21,PAPER)
	_text(Vector2(818,97),"%03d°     %d m      %s"%[deg,roundi(diff.length()),relief],18,GOLD,284,HORIZONTAL_ALIGNMENT_RIGHT)

func _draw() -> void:
	_offset=((size-Vector2(1104,680))*.5).round()
	draw_rect(Rect2(Vector2.ZERO,size),Color(.022,.031,.032,.81))
	draw_set_transform(_offset)
	draw_rect(Rect2(-18,-18,1140,716),INK)
	draw_rect(Rect2(-19,-19,1142,718),Color("#ac996e"),false,1.3)
	draw_rect(ATLAS.grow(4),PAPER)
	var crop := Rect2(origin+Vector2.ONE*(GameData.HALF_WORLD-span*.5),Vector2.ONE*span)
	draw_texture_rect_region(terrain,ATLAS,Rect2(crop.position/GameData.WORLD_SIZE*terrain.get_size(),crop.size/GameData.WORLD_SIZE*terrain.get_size()))
	if page:
		draw_texture_rect(_plan.get_texture(),ATLAS,false,Color(.97,.92,.78,.8))
	for i in range(1,8):
		var a := ATLAS.size.x*i/8
		draw_line(Vector2(a,0),Vector2(a,680),Color(INK,.21),1)
		draw_line(Vector2(0,a),Vector2(680,a),Color(INK,.21),1)
	# Survey roads, doorways and the pencil route.
	for road in GameData.roads:
		_draw_path(road,Color("#73553e",.55 if page else 1.),4 if page else 5)
		_draw_path(road,Color("#e6d1a3",.66 if page else 1.),2. if page else 2.6)
	if route.size()>1:
		_draw_path(route,RUST,3,goal.get("id")=="pin")
	if page==0 and GameData.flags.has("soundings"):
		var channel:=world.soundings
		for j in channel.floats.size():
			var buoy:=channel.floats[j].global_position
			var point:=_project(Vector2(buoy.x,buoy.z))
			draw_circle(point,5.66,Color(PAPER,.94),true,-1.,true)
			draw_circle(point,3.876,RUST,true,-1.,true)
			if channel.lights[j%3].emission_energy_multiplier>3.:
				draw_circle(point,8.82,Color("#ffffdb"),false,1.56,true)
	if page==0 and GameData.flags.has("watch"):
		var n:=0
		for point in world.watch.contacts:
			if not point.is_finite():continue
			_echo(_project(point))
			n+=1
		draw_rect(Rect2(19,17,205,38),Color(PAPER,.9))
		_echo(Vector2(38,36))
		_text(Vector2(56,42),"北门回波   /   %02d"%n,18,INK)
	for i in entries.size():
		var at:=pins[i]
		if not at.is_finite():continue
		var actual:=_project(entries[i].pos)
		if at.distance_to(actual)>14.:
			draw_line(actual,at,PAPER,4.,true)
			draw_line(actual,at,INK,1.7,true)
			draw_circle(actual,3.,INK)
		if i==cursor: draw_circle(at,22,PAPER)
		draw_circle(at,16 if i==cursor else 14,RUST if i==cursor else INK)
		_text(at+Vector2(-14,6),str(i+1),18,PAPER,28,HORIZONTAL_ALIGNMENT_CENTER)
	var pos := _project(player)
	if ATLAS.grow(-7).has_point(pos):
		var dir := Vector2(-sin(bearing),-cos(bearing))
		draw_circle(pos,10,INK)
		draw_circle(pos,6,Color("#88f4e1"))
		draw_colored_polygon(PackedVector2Array([pos+dir*20,pos+dir.rotated(.68)*9,pos+dir.rotated(-.68)*9]),INK)
	# Compass rose and measured scale.
	var c := Vector2(636,54)
	draw_circle(c,29,Color(PAPER,.82))
	draw_arc(c,21,0,TAU,48,INK,1.4,true)
	draw_colored_polygon(PackedVector2Array([c+Vector2(0,-24),c+Vector2(-7,5),c,c+Vector2(7,5)]),RUST)
	draw_colored_polygon(PackedVector2Array([c+Vector2(0,21),c+Vector2(-7,5),c,c+Vector2(7,5)]),INK)
	_text(c+Vector2(-10,-30),"北",17,INK)
	var m := 10 if page else 100
	var unit := m*680/span
	draw_rect(Rect2(17,617,unit+24,46),Color(PAPER,.84))
	_text(Vector2(27,640),str(m)+" m",16,INK)
	draw_rect(Rect2(28,647,unit,5),INK)
	draw_rect(Rect2(29+unit*.5,648,unit*.5-2,3),PAPER)
	for i in PAGES.size():
		var b:=_page_box(i)
		draw_rect(b,GOLD if page==i else Color("#39423d"))
		_text(b.position+Vector2(0,31),PAGES[i],18,INK if page==i else PAPER,b.size.x,HORIZONTAL_ALIGNMENT_CENTER)
	_ruler()
	draw_line(Vector2(712,112),Vector2(1104,112),Color(PAPER,.5),1)
	for i in entries.size():
		var r:=_row(i)
		var item := entries[i]
		var selected := cursor==i
		if selected: draw_rect(r,Color("#45544d"))
		var col := GOLD if selected or goal.get("id")==item.id else PAPER
		var baseline:=roundi(.5*r.size.y+7.)
		_text(r.position+Vector2(10,baseline),"%02d"%(i+1),17,col)
		_text(r.position+Vector2(58,baseline),item.title,19,col)
		_text(r.position+Vector2(268,baseline),"%d m"%roundi(item.pos.distance_to(player)),17,col,110,HORIZONTAL_ALIGNMENT_RIGHT)
	draw_line(Vector2(712,502),Vector2(1104,502),Color(PAPER,.55),1)
	draw_multiline_string(get_theme_default_font(),Vector2(718,536),entries[cursor].note,HORIZONTAL_ALIGNMENT_LEFT,376,18,3,PAPER)
	_text(Vector2(715,611),"A  路线    ·    右摇杆移动，按下标点    ·    B  收起" if GameData.pad.using else "左键或回车选路线    ·    右键标点    ·    N  收起",17,GOLD)
	draw_rect(Rect2(712,629,392,51),Color("#313a35"))
	_text(Vector2(712,662),"清除标记    /    X" if GameData.pad.using else "清除标记    /    退格键",17,PAPER,392,HORIZONTAL_ALIGNMENT_CENTER)

func _echo(center:Vector2)->void:
	for sign_x in [-1.,1.]:
		var a:=center+Vector2(-6.,sign_x*6.)
		var b:=center+Vector2(6.,-sign_x*6.)
		draw_line(a,b,PAPER,6.,true)
		draw_line(a,b,Color("#9a301d"),3.,true)

func _draw_path(points, col: Color, w: float, dashed:=false) -> void:
	var rect:=ATLAS.grow(-w*.5)
	for i in range(1,points.size()):
		var a:=_project(points[i-1])
		var b:=_project(points[i])
		# Clip by parametric interval, preserving segments crossing both edges.
		var delta:=b-a
		var low:=0.
		var high:=1.
		for axis in 2:
			if absf(delta[axis])<.0001:
				if a[axis]<rect.position[axis] or a[axis]>rect.end[axis]: high=-1
				continue
			var first:float=(rect.position[axis]-a[axis])/delta[axis]
			var last:float=(rect.end[axis]-a[axis])/delta[axis]
			low=maxf(low,minf(first,last))
			high=minf(high,maxf(first,last))
		if high>low:
			if dashed:draw_dashed_line(a+delta*low,a+delta*high,col,w,8.,true,true)
			else:draw_line(a+delta*low,a+delta*high,col,w,true)
