extends Node3D

## Each walk joins actual workstations on the level. Stop to talk to the
## player, queue behind traffic and keep the prompt attached to the person.
const NEIGHBOURS:=64
const DOG:="res://assets/people/watchdog.glb"

class Walker extends CharacterBody3D:
	var character:Node3D
	var animations:AnimationPlayer
	var stops:=PackedVector3Array()
	var facing:=.0
	var target:=0
	var pause:=.0
	var speed:=.0
	var pace:=1.32
	var dog:=false
	var item:Dictionary
	var waiting:=.0
	var settled:=false
	var refuge:=Vector3.INF
	var back_to:=Vector3.INF
	var check_in:=.0

	func words()->String:
		var pump=GameData.flags.get("pump")
		match item.data.kind:
			"mary":
				if pump=="cargo":return "你还真从那堆锈铁里把它翻出来了。\n过了东山口，找波布镇西边那架缺叶片的风车。"
				if pump=="restored":return "昨天波布送了两车清水来。几年来头一回，澡堂又点上火了。"
			"irrigator":
				if pump=="cargo":return "这个尺寸刚好！放进风车底下的泵里试试。\n我去开分水闸。"
				if pump=="restored":return "先让水走过长沟，井里的沙就沉下去了。\n来，尝尝。还有一股薄荷味。"
			"weaver":
				if pump=="restored":return "今天洗了第一缸布。晒干了，我想给看井的姑娘裁件新衫。"
			"salvor":
				if pump=="cargo":return "过荒漠时，别让沙进了轴承。\n等我把船舱里的东西拖完，也去波布讨一碗水喝。"
				if pump=="restored":return "孩子们送来的井水我尝过了。这艘破船总算干了件好事。"
			"collier":
				if GameData.flags.get("ore")=="spent":return "听见车间开炉，我差点就去拉交班的铃了。\n这口井没白挖。"
				if GameData.flags.get("ore")=="carried":return "还认得这矿，放炉里火星子是白的。\n去战车零件铺后面，拿它换包新装甲。"
				if GameData.flags.get("ore")=="bucket":return "老机器的毛病，料斗升上去就卡住。\n伸手拿就行，别再拉电闸了。"
				if GameData.flags.get("reserve",false):return "听见风扇声，我差点就去拉交班的铃了。\n坐车库后边的索道上去，厂里还能筛出最后一斗矿。"
			"baker":
				if GameData.flags.get("mail")=="bag":return "这邮戳……是他。信里只有两张票，七点场，靠过道。\n他答应过我，送完最后一趟邮件就回来。谢谢你跑这一趟。"
				if GameData.flags.get("mail")=="received":return "我去水塔西边的电影院看过了。那两个座位还在，正对着银幕。"
				if GameData.flags.get("bread",false):return "那张电影票还在吗？水塔西边还有台放映机。\n摇上几圈，说不定你还能看见火车过河。"
			"hunter":
				if GameData.flags.has("ribbon"):return "我认得那条发带。你去找她吧。\n这头的路，我替你看着。"
				if GameData.flags.has("boss_mane"):return "牢房修在旧浴室里，北头，两个烟囱。\n你找过靠窗那张床没有？"
				if GameData.flags.has("breach"):return "别跟他顶牛。黑鬃把车头焊得跟山一样，\n车尾那两只油桶可没地方藏。"
				if GameData.flags.has("boss_shark"):return "托你的福，运粮的车能过盐滩了。\n那枚铁头弹留着，去灰谷东站北边，给黑鬃敲个门。"
				if GameData.flags.has("boss_cannon"):return "黑鬃把一个系红发带的姑娘押去了粮仓。\n想进那扇门，先找沙鲨。它吞了一整辆运弹车。"
			"drover":
				if GameData.flags.has("boss_mane"):return "我看见戈麦斯的车队了，就在三天前。\n他们没在井边停，顺着铁路线往东走了。"
				if GameData.flags.has("boss_shark"):return "那枚铁头弹是我弟弟装的。\n他没能回来。替我把粮仓的门轰开吧。"
		return item.data.text

	func _pose(step:bool,speaking:bool)->void:
		var hurry:=speed>2.32
		var walking:="Jog_Fwd_Loop" if hurry else "Walk_Loop"
		var clip:=walking if step else ("Idle_Talking_Loop" if speaking else "Idle_Loop")
		if dog:
			walking="Gallop" if hurry else "Walk"
			clip="AnimalArmature|"+(walking if step else ("Idle_2_HeadLow" if target%2==0 and not speaking else "Idle"))
		if clip!=animations.current_animation:
			animations.play(clip,.211)
			if speaking and not dog:animations.seek(fposmod(instance_phase(),animations.current_animation_length))
		var stride:=(3.786 if dog else 4.03) if hurry else (1.07 if dog else 1.898)
		animations.speed_scale=clampf(speed/stride,.49,1.58) if step else .873+.11*sin(instance_phase())

	func instance_phase()->float:
		return float(hash(character.name)%2341)*.086

	func _advance_stop()->void:
		target=(target+1)%stops.size()
		pause=(1.03 if dog else 2.376)+1.656*(1.+sin(instance_phase()+target*2.371))

	func _floor_at(at:Vector3)->Dictionary:
		var probe:=PhysicsRayQueryParameters3D.create(at+Vector3.UP*.203,at-Vector3.UP*.282,1)
		return get_world_3d().direct_space_state.intersect_ray(probe)

	# A full body sweep catches fences. Probe the surface along the escape
	# route as well, so a dock worker never runs over the edge of the pier.
	func _can_cross(displacement:Vector3)->bool:
		if test_move(global_transform,displacement):return false
		var steps:=ceili(displacement.length()/.39)
		var feet:=position
		for i in steps:
			var step:=_floor_at(feet+displacement/steps)
			if not step or step.normal.y<.742 or absf(step.position.y-feet.y)>.15:return false
			feet=step.position
		return true

	func step_aside(forward:Vector3,side:float,width:float)->void:
		if refuge.is_finite() or check_in>.0:return
		check_in=.185
		pause=maxf(pause,.687)
		if absf(side)>=width-.036:return
		var right:=forward.cross(Vector3.UP)
		var nearest:=1. if side>=.0 else -1.
		for towards:float in [nearest,-nearest]:
			var across:=right*(width*towards-side)
			for extra:float in [.0,1.437,-.967]:
				var offset:=across+forward*extra
				if _can_cross(offset):
					back_to=position
					refuge=position+offset
					return

	func walk(dt:float,viewer:Vector3,on_foot:bool)->void:
		var range_sq:=viewer.distance_squared_to(position)
		if range_sq>83.*83.:
			if visible:
				visible=false
				animations.active=false
			return
		if not visible:
			visible=true
			animations.active=true
		if not settled:
			var ground:=_floor_at(position)
			if ground:position.y=ground.position.y
			settled=true
		check_in=maxf(.0,check_in-dt)
		var to_player:=(viewer-position)*Vector3(1,0,1)
		var speaking:=on_foot and range_sq<5.09 and to_player.length_squared()>.191
		if speaking:
			var ray:=PhysicsRayQueryParameters3D.create(position+Vector3.UP*(.397 if dog else 1.459),viewer+Vector3.UP*1.46,1)
			speaking=get_world_3d().direct_space_state.intersect_ray(ray).is_empty()
		var destination:=stops[target]
		if back_to.is_finite():destination=back_to
		if refuge.is_finite():destination=refuge
		var delta:=(destination-position)*Vector3(1,0,1)
		var distance:=delta.length()
		if distance<.075:
			if refuge.is_finite():
				refuge=Vector3.INF
				pause=maxf(pause,.966)
				facing=atan2(to_player.x,to_player.z)
				speed=.0
			elif back_to.is_finite():back_to=Vector3.INF
			else:_advance_stop()
			distance=.0
		var avoiding:=refuge.is_finite() and not speaking
		var hold:=speaking or (pause>.0 and not avoiding)
		var direction:=delta.normalized()
		if speaking:
			facing=atan2(to_player.x,to_player.z)
			pause=maxf(pause,.47)
		elif not hold:
			facing=atan2(direction.x,direction.z)
		pause=maxf(0.,pause-dt)
		rotation.y=rotate_toward(rotation.y,facing,dt*(9.17 if avoiding else (4.29 if dog else 3.143)))
		var aligned:=absf(angle_difference(rotation.y,facing))<.531
		var wish:=minf(3.83,distance*9.24) if avoiding else minf(pace,distance*3.76)
		speed=move_toward(speed,wish if aligned and not hold else .0,dt*(12.94 if avoiding else 4.03))
		if speed>.01 and distance>.0:
			var displacement:=direction*minf(speed*dt,distance)
			var at:=_floor_at(position+displacement)
			if not at or at.normal.y<.742 or test_move(global_transform,direction*.154):
				speed=.0
				waiting+=dt
				if avoiding and waiting>.31:
					refuge=Vector3.INF
					check_in=.0
			else:
				position=at.position
				waiting=.0
		_pose(speed>.169,false)
		item.pos=position

var walkers:Array[Walker]=[]

func _add(world:WorldBuilder,kind:String,title:String,words:String,female:bool,home:Vector3,points:Array,yaw:float,pace:float)->void:
	var walker:=Walker.new()
	walker.dog=kind=="shiba"
	walker.name=kind+"_round"
	walker.collision_layer=NEIGHBOURS
	walker.collision_mask=1|2|4|8|16|Courier.LAYER|NEIGHBOURS
	walker.facing=yaw
	walker.rotation.y=yaw
	walker.pace=pace
	var body:=CapsuleShape3D.new()
	body.radius=.152 if walker.dog else .247
	body.height=.323 if walker.dog else 1.489
	var clearance:=CollisionShape3D.new()
	clearance.shape=body
	clearance.position.y=body.height*.5+(.097 if walker.dog else .237)
	walker.add_child(clearance)
	for node in points:walker.stops.append(home+Vector3(node.x,0,node.y))
	walker.position=walker.stops[0]
	add_child(walker)
	walker.character=load(DOG if walker.dog else "res://assets/people/residents/%s.gltf"%kind).instantiate()
	walker.character.name=kind
	walker.add_child(walker.character)
	if walker.dog:
		walker.character.scale=Vector3.ONE*.22
		# All surfaces use painted colour, including the skin beneath the fur.
		for part:MeshInstance3D in walker.character.find_children("*","MeshInstance3D",true,false):
			for i in part.mesh.get_surface_count():
				var material:=part.get_active_material(i) as StandardMaterial3D
				material.vertex_color_use_as_albedo=true
	else:CharAnimator.resident(walker.character,female)
	walker.animations=walker.character.find_children("*","AnimationPlayer",true,false)[0]
	walker._pose(false,false)
	walker._advance_stop()
	walker.pause+=2.48
	walker.item={"action":"npc","speaker":walker,"pos":walker.position,"radius":2.462,"label":"对话 · "+title,
		"data":{"name":title,"text":words,"animal":walker.dog,"kind":kind},"on_foot":true}
	world.interactables.append(walker.item)
	walkers.append(walker)

func setup(world:WorldBuilder)->void:
	name="StreetLife"
	var town:=Vector3(GameData.POI.lado.pos.x,GameData.POI.lado.height,GameData.POI.lado.pos.y)
	_add(world,"mary","镇民 · 玛丽","风车还在转，波布的孩子却没有水喝。\n最后那船备件搁浅在西海岸。沿镇西的旧路走，栈桥那头有人捞上来一只铜叶轮。",true,town,
		[Vector2(-5.832,-13.521),Vector2(-10.438,-13.681),Vector2(-10.691,-10.57),Vector2(-6.31,-9.889)],.38,1.237)
	_add(world,"machinist","机械师 · 老巴克","进车库前把炮口摆正，上回有个人把我吊车的链子都带走了。\n装甲和炮弹我来补。换漆上二楼，我调了罐松针绿。",false,town,
		[Vector2(13.4,14.52),Vector2(10.482,15.129),Vector2(9.91,16.779),Vector2(9.184,13.751)],-1.13,1.34)
	_add(world,"hunter","赏金猎人 · 杰克","看见钟楼下的告示板了吗？盐滩那单没人接。\n车队最后一次通话，说有东西在跟着发动机走。",false,town,
		[Vector2(-12.2,11.9),Vector2(-10.984,8.675),Vector2(-8.08,8.562),Vector2(-9.371,11.625)],.81,1.545)
	_add(world,"shiba","波奇","波奇抖了抖耳朵，盯着火上的锅，怎么叫也不肯走。",false,town,
		[Vector2(-2.642,-1.31),Vector2(-3.327,-2.111),Vector2(-2.811,-.341),Vector2(-.371,.312),Vector2(1.941,.087),Vector2(-.398,1.469),Vector2(-2.968,.063),Vector2(-3.18,-1.693)],.656,1.111)
	_add(world,"collier","卷扬工 · 田叔","别踩钢轨当中的油。笼子到底以后，顺着灯走。\n进了大洞，左手边的蓄电池还能带得动救护站。",false,town,
		[Vector2(2.473,19.784),Vector2(2.253,22.443),Vector2(3.652,22.817),Vector2(2.346,21.361)],-1.128,1.278)
	_add(world,"baker","面包师 · 柳婶","没电也能烤，窑里烧的是枯松枝。\n我在柜台上留了一份。趁热吃。",true,town,
		[Vector2(-16.7,-32.67),Vector2(-19.579,-32.63),Vector2(-22.925,-31.99),Vector2(-19.477,-30.437)],.659,1.129)
	var oasis:=Vector3(GameData.POI.bobu.pos.x,GameData.POI.bobu.height,GameData.POI.bobu.pos.y)
	_add(world,"weaver","染织匠 · 阿岚","以前洗一次靛蓝，庭院里那条水沟能蓝上半天。\n现在缸里的水得留给孩子。",true,oasis,
		[Vector2(13.274,11.081),Vector2(10.446,10.917),Vector2(8.063,9.316),Vector2(8.852,11.024)],-1.124,1.149)
	_add(world,"irrigator","看井人 · 小芹","往西找高架风车。水泵转得动，里头的叶轮却磨没了。",true,oasis,
		[Vector2(-11.135,3.178),Vector2(-10.669,5.187),Vector2(-8.45,3.276),Vector2(-9.219,.707)],1.34,1.416)
	_add(world,"drover","领队 · 西蒙","沙漠里别跟着车辙一直往前。遇到盐壳鼓起来，立刻转向，躲开它的头。",false,oasis,
		[Vector2(1.023,-8.289),Vector2(4.691,-8.773),Vector2(6.028,-5.271),Vector2(1.137,-6.14)],-.15,1.473)
	_add(world,"salvor","潜水工 · 老伍","捞上来的东西都在栈桥尽头。铜叶轮就搁在绞盘底座上，拿走吧。\n那艘船的船底早就让礁石豁开了。",false,Vector3(-256.2,1.937,34.2),
		[Vector2(-16.89,1.061),Vector2(-13.132,1.192),Vector2(-9.673,1.061),Vector2(-12.596,1.046)],1.399,1.407)

	# Members of a trade carry the same fitted piece indoors and outdoors.
	var tools:=preload("res://scripts/weapon_rig.gd").prepared_kit("res://assets/trades.glb")
	for piece:MeshInstance3D in tools.get_children():
		var role:=String(piece.name).get_slice("_",0)
		var worker:Walker=get_node(role+"_round")
		var face=worker.character.find_children("*","SkeletonModifier3D",true,false)[0]
		tools.remove_child(piece)
		face.carry(piece)
	tools.free()

# Project the vehicle's footprint along its actual travel, including
# reverse and sliding. People on another floor or behind a wall stay put.
func make_way(vehicle:CharacterBody3D,direction:Vector3,speed:float,brake:float,dt:float)->float:
	if speed<=.0:return speed
	var bike:=vehicle is Courier
	var across:=direction.cross(Vector3.UP)
	var slip:=absf(vehicle.global_basis.x.dot(direction))
	var nose:=1.061 if bike else 2.68+1.69*slip
	var width:=.366 if bike else 1.69+2.68*slip
	var look_ahead:=maxf(3.24+speed*1.583,speed*speed/(2.*brake)+speed*dt+2.)
	for walker in walkers:
		var relative:=walker.position-vehicle.position
		if absf(relative.y)>2.48:continue
		var gap:=relative.dot(direction)-nose
		var side:=relative.dot(across)
		if gap< -nose or gap>look_ahead or absf(side)>width+1.374:continue
		var eye:=vehicle.position+Vector3.UP*1.136
		var head:=walker.position+Vector3.UP*(.394 if walker.dog else 1.356)
		var ray:=PhysicsRayQueryParameters3D.create(eye,head,1)
		if not vehicle.get_world_3d().direct_space_state.intersect_ray(ray).is_empty():continue
		walker.step_aside(direction,side,width+.912)
		if absf(side)<width+.479:
			speed=minf(speed,WorldBuilder.stopping_speed(gap-.814,brake,dt))
	return speed

func step(dt:float,at:Vector3,on_foot:bool)->void:
	for walker in walkers:walker.walk(dt,at,on_foot)
