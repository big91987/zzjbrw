extends Node

## Runs on the real main scene under Metal. Only starting positions are set per route.
const TEST_MOUSE := 42
var game
var failures := 0
var driver: TankController
var hero: FootController
var timing:=preload("res://tests/frame_times.gd").new()

func _input(event: InputEvent) -> void:
	# Keep desktop pointer movement from changing the scripted sightline.
	if event is InputEventMouseMotion and event.device != TEST_MOUSE:
		get_viewport().set_input_as_handled()

func frames(n: int) -> void:
	for i in n:
		await get_tree().physics_frame

func key(code: Key, down := true) -> void:
	var event := InputEventKey.new()
	event.keycode = code
	event.physical_keycode = code
	event.pressed = down
	Input.parse_input_event(event)
	Input.flush_buffered_events()

func tap(code: Key) -> void:
	key(code)
	key(code,false)

func pan(pixels:Vector2)->void:
	var event:=InputEventMouseMotion.new()
	event.device=TEST_MOUSE
	event.screen_relative=pixels
	Input.parse_input_event(event)
	Input.flush_buffered_events()

func mouse(button: MouseButton, down: bool) -> void:
	var event := InputEventMouseButton.new()
	event.button_index = button
	event.pressed = down
	Input.parse_input_event(event)
	Input.flush_buffered_events()

func pinch(factor:float,at:=Vector2(800,450))->void:
	var event:=InputEventMagnifyGesture.new()
	event.device=TEST_MOUSE
	event.factor=factor
	event.position=get_viewport().get_final_transform()*at
	Input.parse_input_event(event)
	Input.flush_buffered_events()

func scroll(two_fingers:Vector2)->void:
	var event:=InputEventPanGesture.new()
	event.device=TEST_MOUSE
	event.position=get_viewport().get_final_transform()*Vector2(800,450)
	event.delta=two_fingers
	Input.parse_input_event(event)
	Input.flush_buffered_events()

func verify(ok: bool, label: String) -> void:
	print("PASS " if ok else "FAIL ",label)
	if not ok:
		failures += 1

func shot(label: String) -> void:
	await game.capture_frame()
	if not game._save_shot(label+".png"):failures+=1
	# Discard the interval spent reading pixels and writing the PNG.
	timing.previous=0

func _ready() -> void:
	game = get_parent()
	driver = game.tank
	hero = game.foot
	if OS.get_cmdline_user_args().has("--strand"):
		await strand_check()
		return
	if OS.get_cmdline_user_args().has("--cruise"):
		await cruise_check()
		return
	if OS.get_cmdline_user_args().has("--roam"):
		await roam_check()
		return
	if OS.get_cmdline_user_args().has("--handling"):
		await handling_check()
		return
	if OS.get_cmdline_user_args().has("--heading"):
		await heading_check()
		return
	if OS.get_cmdline_user_args().has("--stability"):
		await stability_check()
		return
	if OS.get_cmdline_user_args().has("--mouselook"):
		await mouse_look_check()
		return
	if OS.get_cmdline_user_args().has("--counters"):
		await counter_check()
		return
	if OS.get_cmdline_user_args().has("--impacts"):
		await impact_check()
		return
	if OS.get_cmdline_user_args().has("--weld"):
		await torching()
		return
	if OS.get_cmdline_user_args().has("--paint"):
		await paint_check()
		return
	if OS.get_cmdline_user_args().has("--wash"):
		await wash_check()
		return
	if OS.get_cmdline_user_args().has("--fort"):
		await fort_story()
		return
	if OS.get_cmdline_user_args().has("--overdrive"):
		await sentry_check()
		return
	if OS.get_cmdline_user_args().has("--vaulting"):
		await vaulting_check()
		return
	if OS.get_cmdline_user_args().has("--briefing"):
		await dispatch_check()
		return
	if OS.get_cmdline_user_args().has("--controller"):
		await pad_check()
		return
	if OS.get_cmdline_user_args().has("--footfalls"):
		await footfalls_check()
		return
	if OS.get_cmdline_user_args().has("--cupola"):
		await cupola_check()
		return
	if OS.get_cmdline_user_args().has("--swimming"):
		await swim_check()
		return
	if OS.get_cmdline_user_args().has("--quickshot"):
		await trigger_check()
		return
	if OS.get_cmdline_user_args().has("--traction"):
		await traction_check()
		return
	if OS.get_cmdline_user_args().has("--guide"):
		await guide_check()
		return
	if OS.get_cmdline_user_args().has("--arsenal"):
		await arsenal_check()
		return
	if OS.get_cmdline_user_args().has("--resupply"):
		await drive_depot()
		return
	if OS.get_cmdline_user_args().has("--hatch"):
		await crew_check()
		return
	if OS.get_cmdline_user_args().has("--tunnel"):
		await tram_drive()
		return
	if OS.get_cmdline_user_args().has("--courier"):
		await courier_check()
		return
	if OS.get_cmdline_user_args().has("--journey"):
		await journey_check()
		return
	if OS.get_cmdline_user_args().has("--battery"):
		await battery()
		return
	if OS.get_cmdline_user_args().has("--evade"):
		await evade()
		return
	if OS.get_cmdline_user_args().has("--sand"):
		await sand_trial()
		return
	if OS.get_cmdline_user_args().has("--motorpool"):
		await motorpool()
		return
	if OS.get_cmdline_user_args().has("--equipment"):
		await equipment()
		return
	await frames(220)
	await shot("drive")
	var view := driver.cam_yaw
	var rounds_at_start:=GameData.gun_ammo
	pan(Vector2(237.5,0))
	await frames(8)
	verify(absf(driver.cam_yaw-view+237.5*.00094)<.0001 and GameData.gun_ammo==rounds_at_start,"default mouse turns view without a button or a shot")
	timing.start()
	key(KEY_W)
	key(KEY_A)
	var start := driver.position
	var heading := driver.yaw
	await frames(46)
	key(KEY_A,false)
	await frames(26)
	verify(driver.position.distance_to(start)>3.4 and driver.yaw>heading+0.35,"throttle and steering")
	tap(KEY_F)
	await frames(3)
	verify(GameData.in_tank,"moving dismount rejected")
	key(KEY_W,false)
	key(KEY_SPACE)
	await frames(31)
	key(KEY_SPACE,false)
	verify(absf(driver.speed)<0.15,"brake")
	key(KEY_S)
	await frames(30)
	key(KEY_S,false)
	verify(driver.speed < -1.0,"reverse")
	await frames(43)
	mouse(MOUSE_BUTTON_RIGHT,true)
	await frames(32)
	verify(driver.camera.fov<36 and game.combat.projectiles.is_empty(),"zoom without firing")
	await shot("aim")
	mouse(MOUSE_BUTTON_LEFT,true)
	await frames(2)
	mouse(MOUSE_BUTTON_LEFT,false)
	mouse(MOUSE_BUTTON_RIGHT,false)
	verify(GameData.gun_ammo==15,"fire one shell")
	await frames(35)
	await transfer()
	await frames(32)
	verify(not GameData.in_tank and hero.camera.current,"dismount")
	await shot("foot")
	tap(KEY_Z)
	mouse(MOUSE_BUTTON_RIGHT,true)
	await frames(22)
	verify(GameData.weapon_drawn and hero.ads_t>0.9,"shoulder aim")
	await shot("shoulder")
	var wide:float=GameData.prefs.values.foot_fov
	var before:=hero.cam_yaw
	pan(Vector2(19.,0.))
	var shift:=(before-hero.cam_yaw)/tan(deg_to_rad(hero.camera.fov*.5))
	verify(absf(shift-19.*.00235*DriverPad.MOUSE_GAIN/tan(deg_to_rad(wide*.5)))<.0001,"foot reticle speed follows optical magnification")
	pan(Vector2(-19.,0.))
	mouse(MOUSE_BUTTON_RIGHT,false)
	tap(KEY_G)
	tap(KEY_V)
	await frames(17)
	verify(hero.first_person and hero.close_view() and hero.model_root.visible,"first person hides the body only in the active lens")
	await shot("look")
	tap(KEY_V)
	await transfer()
	await frames(5)
	verify(GameData.in_tank and driver.camera.current,"remount")
	verify(timing.finish("FRAME ms /",get_viewport())>0,"measured rendered frame frames")
	await lake_drive()
	await transfer()
	await frames(12)
	await combat_check()
	# Finish at the drive-through so the parked tank doesn't block the
	# pedestrian approach to the garage during the tour below.
	await service_check(game.world.get_node("LadoTown/garage"),false)
	await service_check(game.world.get_node("Bobu/depot"),true)
	hero.activate_at(Vector3(-150,4,90),-0.13)
	hero.cam_pitch = 0.05
	await frames(90)
	await shot("square")
	timing.start()
	for site in game.world.interactables:
		if not site.has("building"):
			continue
		var building: Node3D = site.building
		var depth: float = site.door
		var entrance := building.to_global(Vector3(0,0,depth+(7.6 if site.action=="bounty" else 5.0)))
		hero.activate_at(entrance,building.rotation.y)
		hero.cam_pitch = 0.263 if site.action=="bounty" else 0.102
		await frames(76 if site.action=="exchange" else 23)
		await shot(site.action+"_front")
		hero.cam_pitch = -0.093
		var distance:=building.to_local(hero.position).z-1.41
		key(KEY_W)
		for tick in ceili(distance*Engine.physics_ticks_per_second/FootController.WALK_SPEED)+44:
			await frames(1)
			if building.to_local(hero.position).z <= 1.41:
				break
		key(KEY_W,false)
		await frames(21)
		var local := building.to_local(hero.position)
		var active = game._find_nearest_interactable()
		verify(local.z<1.6 and active!=null and active.action==site.action,site.action+" entry "+str(local))
		await shot(site.action+"_inside")
		if site.action in ["garage","depot"]:
			GameData.gun_ammo = 3
			GameData.se_ammo = 1
		if site.action=="clinic":
			GameData.hero_hp = 80
		tap(KEY_E)
		await frames(5)
		match site.action:
			"clinic":
				verify(GameData.hero_hp==GameData.hero_mhp,"clinic treats injuries")
			"garage","depot":
				verify(GameData.gun_ammo==GameData.get_gun().ammo and GameData.se_ammo==GameData.get_se().ammo,site.action+" resupply")
			_:
				verify(game.hud.modal_open,site.action+" interact")
		if game.hud.modal_open:
			tap(KEY_ESCAPE)
			await frames(3)
		key(KEY_S)
		await frames(int((depth+1.1)*60./FootController.WALK_SPEED)+15)
		key(KEY_S,false)
		verify(building.to_local(hero.position).z>depth+0.4,site.action+" exit")
	verify(timing.finish("TOWN ms /",get_viewport())>0,"measured rendered town frames")
	var armory: Node3D = game.world.get_node("LadoTown/shop_wpn")
	var a := armory.to_global(Vector3(0,1.4,0))
	var b := armory.to_global(Vector3(9,1.4,0))
	verify(not game.combat.trace(a,b,true).is_empty(),"side wall blocks fire")
	await frames(8)
	print("PLAY CHECK failures=",failures)
	if failures:
		game.close_game(1)
	else:
		get_tree().root.propagate_notification(NOTIFICATION_WM_CLOSE_REQUEST)

func lake_drive() -> void:
	# Only keyboard inputs between spawn and the north gate. Stop and pivot at the bend.
	key(KEY_C)
	for target in [Vector2(-149.65,50),Vector2(-149.65,76)]:
		var delta: Vector2 = target-Vector2(driver.position.x,driver.position.z)
		var angle := angle_difference(driver.yaw,atan2(-delta.x,-delta.y))
		var turn := KEY_A if angle>0 else KEY_D
		key(turn)
		for i in 150:
			await frames(1)
			var remaining := angle_difference(driver.yaw,atan2(-delta.x,-delta.y))
			if absf(remaining)<0.105 or remaining*angle<0:
				break
		key(turn,false)
		await frames(13)
		if target.y>60:
			await shot("gateway")
		key(KEY_W)
		for i in ceili(delta.length()*60./TankController.CRUISE_SPEED)+102:
			await frames(1)
			delta = target-Vector2(driver.position.x,driver.position.z)
			if delta.length()<driver.speed*driver.speed/52.0+0.35:
				break
		key(KEY_W,false)
		key(KEY_SPACE)
		await frames(52)
		key(KEY_SPACE,false)
		verify(Vector2(driver.position.x,driver.position.z).distance_to(target)<1.6,"lake road to "+str(target)+" reached "+str(driver.position))
		await shot("north_gate" if target.y<60 else "arrival")
	key(KEY_C,false)

func service_check(bay: Node3D, through: bool) -> void:
	driver.position = bay.to_global(Vector3(0,0.2,11.7))
	driver.yaw = bay.rotation.y
	driver.cam_yaw = driver.yaw
	driver.cam_pitch = -0.12
	hero.activate_at(driver.position+bay.basis.x*3.0,driver.yaw)
	await frames(7)
	await transfer()
	await frames(22)
	verify(GameData.in_tank,"board for "+str(bay.name))
	GameData.gun_ammo = 2
	key(KEY_W)
	for tick in 160:
		await frames(1)
		if bay.to_local(driver.position).z<3.77:
			break
	key(KEY_W,false)
	key(KEY_SPACE)
	await frames(45)
	key(KEY_SPACE,false)
	var parked := bay.to_local(driver.position)
	verify(parked.z<3.9 and parked.z>-3.9,"drive into service bay "+str(parked))
	tap(KEY_E)
	await frames(22)
	await shot("loaded" if through else "parked")
	verify(GameData.gun_ammo==GameData.get_gun().ammo,"service restores ammunition")
	var gear := KEY_W if through else KEY_S
	key(gear)
	for tick in 224:
		await frames(1)
		var travel:float=bay.to_local(driver.position).z*(-1. if through else 1.)
		if travel>9.1:break
	key(gear,false)
	key(KEY_SPACE)
	await frames(40)
	key(KEY_SPACE,false)
	if through:
		verify(bay.to_local(driver.position).z < -9.0,"drive through depot")
	else:
		verify(bay.to_local(driver.position).z>9.0,"reverse out of garage")
	await transfer()
	await frames(7)
	verify(not GameData.in_tank,"dismount on square")


func combat_check() -> void:
	var bay: Node3D = game.world.get_node("LadoTown/garage")
	driver.position = bay.to_global(Vector3(0,0.08,-2.05))
	driver.yaw = bay.rotation.y
	driver.cam_yaw = driver.yaw
	driver.cam_pitch = -0.03
	hero.activate_at(driver.position+bay.basis.x*2.9,driver.yaw)
	await frames(6)
	await transfer()
	await frames(87)
	var ammo := GameData.gun_ammo
	key(KEY_J,true)
	await frames(3)
	key(KEY_J,false)
	verify(driver.barrel_blocked and ammo==GameData.gun_ammo,"muzzle behind wall prevents firing")
	var boss: Dictionary = game.combat.enemies.filter(func(e): return e.kind=="cannon").front()
	var pos: Vector3 = boss.node.position+Vector3.LEFT*28
	pos.y = game.world.height_at(pos.x,pos.z)
	driver.position = pos
	driver.yaw = -PI*0.5
	driver.cam_yaw = driver.yaw
	driver.cam_pitch = -0.012
	await frames(140)
	await shot("cannon")
	var hp: int = boss.hp
	key(KEY_J,true)
	await frames(4)
	key(KEY_J,false)
	await frames(24)
	verify(boss.hp<hp,"shell damages east pass target")
	await shot("east_pass")
	await transfer()
	await frames(6)

func pointer_event(at:Vector2,button:MouseButton,pressed:bool)->void:
	var point:=get_viewport().get_final_transform()*at
	var event:=InputEventMouseButton.new()
	event.button_index=button
	event.position=point
	event.global_position=point
	event.device=TEST_MOUSE
	event.pressed=pressed
	Input.parse_input_event(event)
	Input.flush_buffered_events()

func click_at(at:Vector2)->void:
	pointer_event(at,MOUSE_BUTTON_LEFT,true)
	pointer_event(at,MOUSE_BUTTON_LEFT,false)
	await frames(3)

func select_weapon(identifier:String)->void:
	var shelf=game.hud.arsenal
	var index:=-1
	for i in shelf.stock.size():
		if shelf.stock[i][1]==identifier:index=i
	if index<0:
		verify(false,"missing weapon "+identifier)
		return
	for i in shelf.stock.size():
		if index>=shelf.first+shelf.ROWS:tap(KEY_DOWN)
		elif index<shelf.first:tap(KEY_UP)
		else:break
	var cash:=GameData.gold
	var old:=GameData.equipped.duplicate()
	await click_at(shelf._origin()+shelf._row(index).get_center())
	verify(GameData.gold==cash and old==GameData.equipped and shelf.stage.id==identifier,"inspect only "+identifier)

func counter_check()->void:
	await frames(49)
	await transfer()
	await frames(19)
	var hud:HudController=game.hud
	var desk=hud.counter
	var camera:=hero.camera
	GameData.gold=175
	var med:=GameData.capsules
	var repair:=GameData.armor_packs
	await open_store("shop_item")
	await frames(31)
	verify(hud.conversation.lens.current and not hero.visible and desk.visible,"look at shopkeeper across counter")
	await shot("grocer")
	tap(KEY_DOWN)
	tap(KEY_ENTER)
	verify(GameData.gold==25 and GameData.armor_packs==repair+1,"buy armour by keyboard")
	tap(KEY_ENTER)
	verify(GameData.gold==25 and GameData.armor_packs==repair+1 and desk.feedback.contains("125"),"reject second unaffordable pack")
	await shot("no_credit")
	await click_button("capsule")
	verify(GameData.gold==0 and GameData.capsules==med+1,"buy capsule by pointer")
	tap(KEY_ESCAPE)
	await frames(5)
	verify(camera.current and hero.visible and not hud.modal_open,"recover hero and view after shop")
	tap(KEY_V)
	await open_store("inn")
	await frames(41)
	await shot("innkeeper")
	var hour:=GameData.time_of_day
	tap(KEY_ENTER)
	verify(hud.modal_open and GameData.time_of_day==hour,"no stay without funds")
	GameData.hero_hp=59
	GameData.tank_sp=41
	GameData.gun_ammo=0
	GameData.gold=111
	tap(KEY_ENTER)
	await frames(15)
	verify(GameData.gold==81 and is_equal_approx(GameData.time_of_day,7.) and is_equal_approx(game.world.last_hour,7.) and GameData.hero_hp==GameData.hero_mhp and GameData.tank_sp==GameData.tank_msp and GameData.gun_ammo==GameData.get_gun().ammo,"paid night restores supplies and dawn light")
	verify(camera.current and hero.close_view() and hero.visible and not hud.modal_open,"restore first-person camera")
	await shot("breakfast_time")
	var stand:Node3D=game.world.get_node("Bobu/souk")
	hero.activate_at(stand.to_global(Vector3(.0,0,1.248)),stand.rotation.y)
	await frames(18)
	tap(KEY_E)
	await frames(34)
	verify(desk.visible and desk.action=="souk" and desk.rows.size()==1,"one medicine offer at bazaar")
	await shot("spice_broker")
	await click_button("capsule")
	verify(GameData.gold==63 and GameData.capsules==med+2,"oasis discount")
	await click_at(desk.origin()+desk.EXIT.get_center())
	verify(camera.current and not hud.modal_open,"mouse exits trade")
	await open_store("bounty")
	await frames(23)
	await shot("circular")
	tap(KEY_S)
	tap(KEY_ENTER)
	await frames(8)
	verify(not hud.modal_open and hud.field_map.goal.id=="desert","select second commission with keyboard")
	print("COUNTERS failures=",failures)
	game.close_game(1 if failures else 0)


func impact_check()->void:
	await frames(44)
	await transfer()
	await frames(11)
	var f=game.combat.effects
	var scars=f.scars
	var debris=f.spent
	var shop:=game.world.get_node("LadoTown/shop_wpn") as Node3D
	hero.activate_at(shop.to_global(Vector3(0,0,1.24)),shop.global_rotation.y-PI*.5)
	hero.cam_pitch=-.083
	GameData.acquire("hand","rifle")
	GameData.acquire("hand","shotgun")
	GameData.acquire("hand","rail_p")
	GameData.equip("hand","rifle")
	tap(KEY_G)
	tap(KEY_V)
	await frames(23)
	mouse(MOUSE_BUTTON_RIGHT,true)
	await frames(31)
	Engine.time_scale=.25
	mouse(MOUSE_BUTTON_LEFT,true)
	await frames(10)
	mouse(MOUSE_BUTTON_LEFT,false)
	await shot("ejection")
	await frames(19)
	await shot("in_flight")
	Engine.time_scale=1.
	var count:int=debris.cases.size()
	verify(count==1 and GameData.hand_ammo==23,"one airborne rifle case")
	mouse(MOUSE_BUTTON_RIGHT,false)
	await frames(96)
	if not debris.cases.is_empty():
		var casing:Dictionary=debris.cases[0]
		print("CASING ",casing.node.position," spin=",casing.spin," bounces=",casing.bounces)
		verify(casing.at_rest and casing.bounces>=2,"brass has bounced and settled")
		var p:Vector3=casing.node.global_position
		var support:Dictionary=game.get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(p+Vector3.UP*.081,p-Vector3.UP*.106,1))
		verify(not support.is_empty() and p.distance_to(support.position)<.023,"brass lies against ground")
		await detail(p+Vector3(.092,.081,.136),p,32.,"case")
	var ammo:=GameData.hand_ammo
	var first:int=scars.marks.size()
	verify(first==1,"one mark on structure")
	if first:
		var mark:Decal=scars.marks[0]
		print("MARK ",shop.to_local(mark.global_position)," normal=",mark.global_basis.y)
		await detail(mark.global_position+mark.global_basis.y*.384,mark.global_position,36.,"pitting")
	GameData.equip("hand","shotgun")
	hero.cam_pitch=-.053
	await frames(35)
	key(KEY_J,true)
	await frames(3)
	key(KEY_J,false)
	verify(debris.cases.size()==count,"wait for pump to extract the hull")
	await frames(18)
	verify(debris.cases.size()==count+1,"one hull for nine projectiles")
	verify(scars.marks.size()>first+3,"spread leaves multiple distinct pits")
	if first:
		var mark:Decal=scars.marks[0]
		await detail(mark.global_position+mark.global_basis.y*1.214,mark.global_position,56.,"pellets")
	GameData.equip("hand","revolver")
	await frames(53)
	for i in 3:
		key(KEY_J,true)
		await frames(2)
		key(KEY_J,false)
		await frames(24)
	verify(debris.cases.size()==count+1,"revolver retains spent brass")
	tap(KEY_R)
	await frames(58)
	verify(debris.cases.size()==count+4,"open cylinder ejects the three spent rounds only")
	await shot("cylinder")
	await frames(72)
	GameData.equip("hand","rail_p")
	await frames(47)
	key(KEY_J,true)
	await frames(3)
	key(KEY_J,false)
	verify(debris.cases.size()==count+4,"cell does not eject brass")
	await frames(66)
	verify(GameData.inventory.hand.rifle==ammo,"switching keeps ammunition exact")
	await detail(shop.to_global(Vector3(1.918,.436,.628)),shop.to_global(Vector3(1.918,.052,1.612)),51.,"litter")
	hero.activate_at(Vector3(-125.,0.,23.),-.287)
	await frames(27)
	var x:Vector3=hero.position+Vector3(1.63,3.,.773)
	game.combat.spawn_shell(x,Vector3.DOWN*52.,1,6.,true)
	await frames(143)
	var scorch:Decal=scars.marks[-1] if not scars.marks.is_empty() else null
	verify(scorch and scorch.size.x>2. and scorch.cull_mask==(1<<16),"scorch limited to terrain")
	if scorch:await detail(scorch.position+Vector3(2.877,4.331,3.483),scorch.position,55.,"scorch")
	var over:=Vector3(-112.,game.world.water_y+.131,-67.)
	var before:int=debris.cases.size()
	debris.toss(hero.weapon.get_node("LongCase"),Transform3D(Basis.IDENTITY,over),Vector3.DOWN*8.)
	await frames(7)
	verify(debris.cases.size()==before and not game.world.water.impacts.is_empty(),"water swallows brass")
	for i in debris.LIMIT+3:
		debris.toss(hero.weapon.get_node("LongCase"),Transform3D(Basis.IDENTITY,x),Vector3.ZERO)
	verify(debris.cases.size()==debris.LIMIT,"discard oldest casings")
	var down:=PhysicsRayQueryParameters3D.create(x,x+Vector3.DOWN*5.,1)
	var ground:Dictionary=game.get_world_3d().direct_space_state.intersect_ray(down)
	for i in scars.LIMIT+3:scars.stamp(ground,.0)
	verify(scars.marks.size()==scars.LIMIT,"recycle projections")
	scars.advance(175.)
	debris.advance(35.)
	verify(debris.cases.is_empty() and scars.marks.all(func(n):return not n.visible),"marks and casings expire")
	print("IMPACTS failures=",failures)
	game.close_game(1 if failures else 0)

func detail(at:Vector3,target:Vector3,fov:float,caption:String)->void:
	var lens:=Camera3D.new()
	add_child(lens)
	lens.near=.016
	lens.fov=fov
	lens.position=at
	lens.look_at(target)
	lens.current=true
	await frames(16)
	await shot(caption)
	hero.camera.current=true
	lens.queue_free()


func torching()->void:
	var bay:=game.world.get_node("LadoTown/garage") as Node3D
	var rig=game.world.garage
	driver.position=bay.to_global(Vector3(.317,.13,11.931))
	driver.yaw=bay.rotation.y
	driver.cam_yaw=driver.yaw
	driver.cam_pitch=-.086
	await frames(25)
	await shot("coachworks")
	key(KEY_W)
	for i in 214:
		await frames(1)
		if bay.to_local(driver.position).z<2.816:break
	key(KEY_W,false)
	key(KEY_SPACE)
	await frames(56)
	key(KEY_SPACE,false)
	GameData.gun_ammo=2
	GameData.tank_sp=53
	tap(KEY_E)
	await frames(44)
	verify(rig.vehicle==driver and GameData.gun_ammo==GameData.get_gun().ammo and GameData.tank_sp==GameData.tank_msp,"service and move the bridge")
	key(KEY_ALT)
	driver.cam_yaw=driver.yaw+.471
	driver.cam_pitch=-.197
	await frames(39)
	await shot("lower_ram")
	var near:=false
	for i in 154:
		await frames(1)
		if rig.arc.visible and not near:
			var pt:=driver.hull.to_local(rig.torch.to_global(rig.TIP))
			print("weld at ",pt)
			verify(rig.spark.emitting and rig.noise.playing and absf(pt.x-1.711)<.021 and absf(pt.y-1.262)<.031 and absf(pt.z-.428)<.204,"weld contacts actual armour")
			near=true
			await shot("electrode")
			driver.cam_yaw=driver.yaw+1.247
			driver.cam_pitch=-.377
			await frames(22)
			await shot("arc_weld")
		if rig.returning:break
	verify(near,"electric arc emitted")
	await frames(106)
	verify(not rig.vehicle and not rig.arc.visible and rig.head.is_equal_approx(rig.PARK),"automatic stow")
	driver.cam_yaw=driver.yaw
	key(KEY_ALT,false)
	tap(KEY_E)
	await frames(141)
	verify(rig.arc.visible,"repeat the repair stroke")
	key(KEY_S)
	await frames(30)
	verify(not rig.arc.visible and not rig.noise.playing and rig.returning,"torch retracts on departure")
	await frames(108)
	key(KEY_S,false)
	key(KEY_SPACE)
	await frames(25)
	key(KEY_SPACE,false)
	verify(bay.to_local(driver.position).z>9.,"clear the shed")
	print("WELD failures=",failures)
	game.close_game(1 if failures else 0)


func mix_enamel()->void:
	var bay:=game.world.get_node("LadoTown/garage") as Node3D
	hero.activate_at(bay.to_global(Vector3(8.657,3.308,-2.849)),bay.rotation.y,true)
	await frames(13)
	tap(KEY_E)
	await frames(6)

func paint_check()->void:
	await frames(26)
	await transfer()
	GameData.acquire("gun","g125")
	GameData.equip("gun","g125")
	var bill:=GameData.gold
	await mix_enamel()
	var shelf=game.hud.arsenal
	verify(shelf.visible and shelf.stage.vehicle and shelf.stage.id=="red","sample from real bench")
	if not shelf.visible:
		game.close_game(1)
		return
	verify(shelf.stage.vehicle.barrel.mesh==shelf.stage.vehicle.stores.g125,"actual mounted cannon")
	for j in GameData.COATS.size():
		tap(KEY_1+j)
		await frames(6)
		var id:String=GameData.COATS.keys()[j]
		verify(shelf.stage.id==id and not GameData.flags.has("coat") and driver.hull.materials.paint.get_shader_parameter("pattern")==0,"try without committing "+id)
		await shot("finish_"+id)
	tap(KEY_4)
	var start:float=shelf.stage.yaw
	key(KEY_A)
	await frames(18)
	key(KEY_A,false)
	verify(absf(shelf.stage.yaw-start)>.3,"turn complete tank")
	key(KEY_SHIFT)
	tap(KEY_ENTER)
	await frames(4)
	verify(shelf.visible and shelf.stage.id=="red","comparison cannot commit")
	key(KEY_SHIFT,false)
	await frames(4)
	verify(shelf.stage.id=="navy","return to new coating")
	tap(KEY_ESCAPE)
	await frames(5)
	verify(not shelf.visible and not GameData.flags.has("coat"),"discard preview")
	tap(KEY_E)
	await frames(8)
	await click_at(shelf._origin()+shelf._row(1).get_center())
	await click_at(shelf._origin()+shelf.APPLY.get_center())
	verify(not game.hud.modal_open and GameData.flags.get("coat")=="pine" and GameData.gold==bill and driver.hull.materials.paint.get_shader_parameter("pattern")==1,"spray actual armour once")
	await frames(16)
	await shot("painted")
	game.hud.hide()
	await detail(driver.to_global(Vector3(-6.973,2.989,-9.168)),driver.to_global(Vector3(.0,1.29,-1.297)),39.,"forest_green")
	game.hud.show()
	tap(KEY_E)
	await frames(8)
	verify(shelf.stage.id=="pine","bench remembers")
	tap(KEY_HOME)
	tap(KEY_ENTER)
	await frames(4)
	verify(not GameData.flags.has("coat") and driver.hull.materials.oxide.get_shader_parameter("pattern")==0,"factory reset")
	tap(KEY_TAB)
	await frames(12)
	verify(shelf.visible and not shelf.paint_target and shelf.stage.id==GameData.equipped.hand,"equipment works after painting")
	tap(KEY_ESCAPE)
	print("PAINT failures=",failures)
	game.close_game(1 if failures else 0)


func wash_check()->void:
	var bay:=game.world.get_node("Bobu/depot") as Node3D
	var plant=game.world.wash_house
	driver.position=bay.to_global(Vector3(.164,.092,.293))
	driver.yaw=bay.rotation.y
	driver.cam_yaw=driver.yaw
	driver.cam_pitch=-.074
	driver.tread.dirt=.923
	await frames(38)
	tap(KEY_E)
	verify(plant.clock<=0.,"depot operates dry before the repair")
	await detail(bay.to_global(Vector3(-3.519,1.539,4.031)),driver.position+Vector3.UP*1.436,61.,"sandblasted")
	driver.camera.current=true
	GameData.flags.pump="restored"
	game.world.springs.refresh()
	driver.cam_yaw+=.62
	joy_button(JOY_BUTTON_X,true)
	await frames(37)
	joy_button(JOY_BUTTON_X,false)
	await frames(3)
	verify(plant.clock<=.0 and absf(angle_difference(driver.cam_yaw,driver.yaw))<.043,"hold X in bay only centres the view")
	joy_button(JOY_BUTTON_B,true)
	joy_button(JOY_BUTTON_X,true)
	await frames(4)
	joy_button(JOY_BUTTON_B,false)
	joy_button(JOY_BUTTON_X,false)
	await frames(4)
	verify(plant.clock<=.0,"releasing rear view in reverse order does not wash the tank")
	await press_button(JOY_BUTTON_X)
	await frames(65)
	await shot("wash_bay")
	print("Wash pressure / dirt / water ",plant.pressure," ",driver.tread.dirt," ",driver.tread.wet)
	verify(plant.pressure>.98 and driver.tread.dirt<.811 and driver.tread.wet>.947,"water hits armour and lifts dust")
	if plant.jets.size()==14:
		var centre:MeshInstance3D=plant.jets[3]
		var point:=driver.to_local(centre.to_global(Vector3.DOWN*.5))
		print("JET HIT ",point)
		verify(point.y>1.17 and point.y<2.66 and point.x>.72 and point.x<1.79,"stop spray at vehicle")
		await detail(bay.to_global(Vector3(-3.654,1.369,3.996)),driver.position+Vector3.UP*1.569,57.,"cutting_dust")
		await detail(bay.to_global(Vector3(2.919,2.949,3.437)),driver.position+Vector3(0.,1.837,0.),49.,"nozzles")
		driver.camera.current=true
		await frames(121)
		verify(driver.tread.dirt==0. and plant.wet>.93,"expose clean coat with wet apron")
		key(KEY_W)
		await frames(133)
		key(KEY_W,false)
		key(KEY_SPACE)
		await frames(43)
		key(KEY_SPACE,false)
		verify(bay.to_local(driver.position).z< -11. and plant.clock>0. and driver.tread.wet<.974,"drive off mid-cycle and dry")
		verify(centre.to_global(Vector3.DOWN*.5).y-bay.global_position.y<.131,"drain water to floor after departure")
		await frames(132)
		verify(plant.clock==0. and not centre.visible and driver.tread.wet>.341,"shut valve once")
		await detail(driver.to_global(Vector3(-3.683,1.767,4.247)),driver.position+Vector3.UP*1.466,63.,"bright_steel")
	print("WASH failures=",failures)
	game.close_game(1 if failures else 0)


func fort_story()->void:
	var yard:=game.world.fort as WorldBuilder.Fort
	var battle:CombatSystem=game.combat
	var guard:=battle.mane
	var unit:=guard.encounter
	await frames(85)
	await transfer()
	await open_store("bounty")
	verify(game.hud.counter.rows==["cannon","shark","mane"],"all three contracts are on the board")
	await click_button("mane")
	verify(not game.hud.modal_open and game.hud.field_map.goal.get("id")=="fort" and game.hud.field_map.route.size()>2,"mark the grain yard from the actual poster")
	hero.activate_at(driver.position+Vector3.RIGHT*3.4,driver.yaw)
	await frames(9)
	await transfer()
	driver.position=yard.to_global(Vector3(.0,.092,53.822))
	driver.rotation.y=.0
	driver.yaw=.0
	driver.cam_yaw=.0
	driver.cam_pitch=-.014
	tap(KEY_V)
	await frames(83)
	var contact:=battle.trace(driver.turret.global_position,guard.turret.global_position,true)
	verify(yard.is_gate(contact.get("collider")) and not guard.active,"steel gate protects the compound")
	var stock:=GameData.gun_ammo
	var before:=GameData.gold
	tap(KEY_E)
	await shot("inspect_gate")
	key(KEY_J)
	await frames(3)
	key(KEY_J,false)
	await frames(89)
	verify(GameData.gun_ammo==stock-1 and not GameData.flags.has("breach") and not guard.active,"ordinary shell dents the door without alerting the boss")
	GameData.flags.boss_shark=true
	var ground:StaticBody3D=game.world.get_node("TerrainMesh").find_children("*","StaticBody3D",false,false)[0]
	verify(not yard.accepts_round(ground) and not yard.accepts_round(null) and not yard.accepts_round(yard.shutter),"only the two outer gate leaves can request iron rounds")
	GameData.gun_ammo=0
	await frames(12)
	verify(driver.iron_loaded and not driver.barrel_blocked,"separate iron shell with an empty magazine")
	await shot("iron_round")
	key(KEY_Q)
	await frames(22)
	key(KEY_Q,false)
	verify(not GameData.flags.has("breach"),"coaxial fire cannot break the lock")
	key(KEY_J,true)
	await frames(2)
	key(KEY_J,false)
	verify(not GameData.flags.has("breach") and battle.projectiles.any(func(p):return p.get("iron",false)),"iron round must travel to the actual door")
	await frames(24)
	verify(GameData.flags.has("breach") and not driver.iron_loaded and GameData.gun_ammo==0,"the impact opens the door without borrowing a shell")
	await shot("breach")
	await frames(107)
	verify(guard.active and absf(yard.leaves[1].rotation.y+yard.SWING)<.012,"open blast doors and live guard")
	# Start the firing trial with the same ammunition as before the empty-magazine case.
	GameData.gun_ammo=stock-1
	key(KEY_W)
	await frames(139)
	key(KEY_W,false)
	key(KEY_SPACE)
	await frames(52)
	key(KEY_SPACE,false)
	verify(yard.to_local(driver.position).z<33. and driver.is_on_floor(),"drive under the gate on both tracks")
	await shot("gate_crossing")
	mouse(MOUSE_BUTTON_RIGHT,true)
	var initial:=GameData.tank_sp
	var warned:=false
	var injured:=false
	var raised:=false
	var firing:=false
	var fire_index:=0
	for i in 1510:
		await get_tree().physics_frame
		if not unit.alive or not GameData.in_tank:break
		var delta:=guard.turret.global_position+Vector3.UP*.376-driver.cam_pivot.position
		var bearing:=atan2(-delta.x,-delta.z)
		var rise:=atan2(delta.y,Vector2(delta.x,delta.z).length())
		var motion:=InputEventMouseMotion.new()
		motion.device=TEST_MOUSE
		var sensitivity:=.00235*DriverPad.MOUSE_GAIN*tan(deg_to_rad(driver.camera.fov*.5))/tan(deg_to_rad(28.5))
		motion.screen_relative=Vector2(clampf(-angle_difference(driver.cam_yaw,bearing)/sensitivity,-56.,56.),
			clampf((driver.cam_pitch-rise)/(sensitivity*GameData.prefs.values.vertical*.01),-28.,28.))
		Input.parse_input_event(motion)
		Input.flush_buffered_events()
		if not warned and guard.warning>0.:
			warned=true
			await shot("guard_warning")
		if not injured and GameData.tank_sp<initial:
			injured=true
			await shot("cannon_hit")
		if not firing and (injured or i>432):
			firing=true
			mouse(MOUSE_BUTTON_LEFT,true)
			key(KEY_Q)
		if firing:
			fire_index+=1
			if fire_index==43:key(KEY_R)
		if guard.overdrive and not raised:
			raised=true
			await shot("overdrive")
		if GameData.tank_sp<145 and GameData.armor_packs>0:tap(KEY_4)
	mouse(MOUSE_BUTTON_LEFT,false)
	mouse(MOUSE_BUTTON_RIGHT,false)
	key(KEY_Q,false)
	key(KEY_R,false)
	verify(warned and injured,"the sentry telegraphs live fire, then hits an exposed tank")
	verify(guard.tracks.travel.length()>.05 and raised,"tracked movement and overdrive under fire")
	verify(not unit.alive and GameData.flags.has("boss_mane"),"defeat the armoured guard with the starter weapons")
	await frames(129)
	verify(GameData.gold==before+GameData.ENEMIES.mane.gold and yard.shutter.position.is_equal_approx(yard.OPEN),"a single bounty and physical access to the bath house")
	await shot("clear_yard")
	print("FORT failures=",failures)
	game.close_game(1 if failures else 0)

func sentry_check()->void:
	await frames(35)
	var site:=game.world.fort as WorldBuilder.Fort
	var combat:=game.combat as CombatSystem
	var guard:=combat.mane
	var unit:=guard.encounter
	var hp:int=unit.hp
	combat._damage_enemy(unit,2077)
	verify(unit.hp==hp and not guard.active,"no damage to the captive guard through the closed gates")
	GameData.flags.boss_shark=true
	site.hit_gate(true)
	await frames(128)
	# Send rays through the assembled collision mesh at the same height.
	var pads:=[Vector3(0.,.872,-8.),Vector3(-8.,.872,.0),Vector3(.936,1.42,8.)]
	var ratios:=[.47,1.,1.81]
	var impacts:Array[Vector3]=[]
	for i in pads.size():
		var from:=guard.to_global(pads[i])
		var to:=guard.to_global(Vector3(pads[i].x if i==2 else .0,pads[i].y,0.))
		var hit:=combat.trace(from,to,true)
		verify(hit.has("enemy") and hit.enemy.node==guard and is_equal_approx(guard.armour(hit.position),ratios[i]),"plate response "+str(i))
		impacts.append(hit.get("position",Vector3.INF))
	if failures:
		game.close_game(1)
		return
	for i in pads.size():
		var from:=guard.to_global(pads[i])
		combat.spawn_bullet(from,from.direction_to(impacts[i])*71.,100,true)
		await frames(9)
		hp-=roundi(100*ratios[i])
		verify(unit.hp==hp,"live projectile uses plate response "+str(i))
	combat._damage_enemy(unit,unit.hp-497)
	driver.position=site.to_global(Vector3(-1.32,.082,14.434))
	driver.yaw=.0
	driver.cam_yaw=.0
	driver.cam_pitch=-.061
	await frames(13)
	verify(guard.overdrive and guard.repair_used and guard.repairing>1.8 and guard.smoke.emitting,"one attempt to repair under thirty percent")
	var start:=guard.position
	var bearing:=guard.turret.global_rotation.y
	await shot("field_repair")
	var breech:=guard.to_global(pads[2])
	combat.spawn_shell(breech,breech.direction_to(impacts[2])*88.,103,2.,true)
	await frames(12)
	verify(guard.repairing==.0 and not guard.smoke.emitting and unit.hp==497-roundi(103*1.81),"direct fuel hit stops repair")
	verify(start.distance_to(guard.position)<.21 and absf(angle_difference(guard.turret.global_rotation.y,bearing))<.34,"hull pauses while the crew works")
	await frames(173)
	verify(guard.repairing==.0 and unit.hp<400 and guard.position.distance_to(start)>1.,"no second heal and combat resumes")
	var origin:=site.packing.to_global(Vector3(.0,1.512,-6.3))
	var behind:=site.packing.to_global(Vector3(.0,1.436,.0))
	verify(guard._blocked(origin,behind),"masonry cuts the line of fire")
	driver.position=Vector3(-125.,game.world.height_at(-125.,22.)+.061,22.)
	await frames(4)
	verify(not guard.active and guard.warning==0. and guard.lamp.light_energy==0.,"firing warning resets outside the perimeter")
	var purse:=GameData.gold
	combat._damage_enemy(unit,1900)
	combat._damage_enemy(unit,1900)
	verify(GameData.gold==purse+GameData.ENEMIES.mane.gold and not unit.alive,"only the first lethal hit pays out")
	print("OVERDRIVE failures=",failures)
	game.close_game(1 if failures else 0)

func clear_test_slots()->void:
	# Only discard records created by the current test process.
	var prefix:="user://check_%d_"%OS.get_process_id()
	if not Journey.testing or not Journey.folder.begins_with(prefix):
		verify(false,"isolated test save folder")
		return
	var folder:=DirAccess.open(Journey.folder)
	if folder:
		for entry in folder.get_files():folder.remove(entry)
	verify(DirAccess.remove_absolute(Journey.folder)==OK,"retire temporary save files")

func vaulting_check()->void:
	verify(Journey.testing and Journey.folder.begins_with("user://check_"),"isolated save location for mid-air recovery")
	await frames(45)
	await transfer()
	var wall:Node3D=game.world.fort.get_node("grain_stop")
	var bike:Courier=game.bike
	var origin:=bike.position
	var angle:=bike.rotation.y
	for d in [1,-1]:
		var turn:=wall.global_rotation.y+(.0 if d>0 else PI)
		hero.first_person=d<0
		hero.activate_at(wall.to_global(Vector3(0,.0,1.856*d)),turn,true)
		hero.cam_pitch=-.514 if d<0 else -.19
		await frames(11)
		key(KEY_W)
		key(KEY_SHIFT)
		await frames(8)
		tap(KEY_SPACE)
		await frames(3)
		var motion=hero.vault
		verify(motion.active and not hero.weapon.visible,"sprint jump plants the hands from side "+str(d))
		if motion.active:
			var anchor:Vector3=motion.start
			var shots:=GameData.hand_ammo
			var saved:bool=false
			var seen:=false
			var palms_in_view:=false
			var max_error:=.0
			var travel:=.0
			var last:=hero.position
			tap(KEY_F)
			tap(KEY_F1)
			tap(KEY_Q)
			tap(KEY_F5)
			key(KEY_J,true)
			var slot:=Journey.read_slot(Journey.MANUAL)
			if slot.has("foot"):saved=anchor.distance_to(Vector3(slot.foot[0],slot.foot[1],slot.foot[2]))<.007
			verify(saved and not game.hud.modal_open and not GameData.in_tank,"saving mid-air remembers the last piece of firm ground")
			for j in 81:
				if not motion.active:break
				travel=maxf(travel,last.distance_to(hero.position))
				last=hero.position
				if d<0 and motion.phase>=.249 and motion.phase<=.303 and not seen:
					var frame:=hero.camera.get_viewport().get_visible_rect().grow(-6.)
					palms_in_view=hero.jacket.visible
					for palm:Vector3 in motion.grips:
						palms_in_view=palms_in_view and not hero.camera.is_position_behind(palm) and frame.has_point(hero.camera.unproject_position(palm))
					seen=true
					await shot("gloves_on_wood")
				if motion.phase>=.329 and motion.phase<=.416:
					max_error=maxf(max_error,hero.pose.grip_error)
					if d>0 and not seen:
						seen=true
						await shot("clear_the_sacks")
				if motion.phase>.724:
					key(KEY_W,false)
					key(KEY_SHIFT,false)
					key(KEY_J,false)
				await frames(1)
			if d<0:verify(palms_in_view,"a downward look catches both palms before pushing off")
			verify(seen and max_error<.045 and shots==GameData.hand_ammo,"hands stay on the cap and the weapon is safe")
			verify(travel<.243 and not motion.active and wall.to_local(hero.position).z*d< -1.1,"continuous trajectory across the lip")
		key(KEY_W,false)
		key(KEY_SHIFT,false)
		key(KEY_J,false)
		await frames(14)
		verify(hero.is_on_floor() and absf(wall.to_local(hero.position).y)<.076,"solid footing after release")
	# Put the parked motorcycle exactly where the player would have to land.
	bike.position=wall.to_global(Vector3(.0,.014,-1.61))
	bike.rotation.y=wall.global_rotation.y+PI*.5
	hero.activate_at(wall.to_global(Vector3(0,.0,1.591)),wall.global_rotation.y,true)
	await frames(12)
	verify(not hero.vault.plan(hero,-wall.global_basis.z),"reject a landing occupied by a motorcycle")
	key(KEY_SHIFT)
	key(KEY_W)
	tap(KEY_SPACE)
	await frames(4)
	verify(not hero.vault.active and hero.velocity.y>1.,"unsafe vault falls back to ordinary jump")
	key(KEY_W,false)
	key(KEY_SHIFT,false)
	await frames(53)
	verify(wall.to_local(hero.position).z>.477,"obstructed landing never teleports through the barrier")
	bike.position=origin
	bike.rotation.y=angle
	hero.activate_at(wall.to_global(Vector3(.0,.0,1.488)),wall.global_rotation.y,true)
	await frames(11)
	key(KEY_SHIFT)
	key(KEY_W)
	tap(KEY_SPACE)
	await frames(13)
	verify(hero.vault.active,"restart after clearing the landing")
	bike.position=wall.to_global(Vector3(.0,.016,-1.611))
	bike.rotation.y=wall.global_rotation.y+PI*.5
	key(KEY_SHIFT,false)
	key(KEY_W,false)
	await frames(56)
	verify(not hero.vault.active and wall.to_local(hero.position).z> -1.146,"a new obstruction interrupts the crossing before contact")
	verify(not hero.test_move(hero.global_transform,Vector3.ZERO),"no penetration after interrupted motion")
	bike.position=origin
	bike.rotation.y=angle
	if not failures:clear_test_slots()
	print("VAULTING failures=",failures)
	game.close_game(1 if failures else 0)


func dispatch_check()->void:
	await frames(42)
	await transfer()
	var office:Node3D=game.world.get_node("LadoTown/bounty")
	var ui:HudController=game.hud
	var paper=ui.dispatch
	var map=ui.field_map
	hero.activate_at(office.to_global(Vector3(-2.137,.442,-3.046)),office.global_rotation.y-.478,true)
	await frames(15)
	var here=game._find_nearest_interactable()
	verify(here!=null and here.action=="dispatch_board","reach the contact prints beyond the meeting table")
	var start:=hero.position
	var angle:=hero.cam_yaw
	tap(KEY_E)
	await frames(6)
	verify(paper.visible and paper.lens.current and not ui.root.visible and ui.modal_open,"inspect the physical board")
	if not paper.visible:
		print("BRIEFING failures=",failures)
		game.close_game(1)
		return
	tap(KEY_LEFT)
	await frames(4)
	verify(paper.PLATES[paper.selected]=="quay","select the photograph pinned opposite the pass")
	tap(KEY_S)
	await shot("inspect_dispatch")
	verify(hero.position.distance_to(start)<.028 and paper.PLATES[paper.selected]=="oldcity","selection does not move the player")
	tap(KEY_ESCAPE)
	await frames(4)
	verify(not paper.visible and not ui.modal_open and map.goal.is_empty() and hero.camera.current and Input.mouse_mode==Input.MOUSE_MODE_CAPTURED,"cancel without replacing a course")
	tap(KEY_E)
	await frames(4)
	tap(KEY_DOWN)
	tap(KEY_ENTER)
	await frames(3)
	verify(map.goal.get("id")=="desert" and map.route.size()>4 and hero.camera.current,"copy a truck sighting onto the map")
	for i in paper.PLATES.size():
		tap(KEY_E)
		await frames(5)
		if not paper.visible:
			verify(false,"reopen the board")
			break
		var photo:Vector2=paper._screen(paper._center(i))
		var anchor:Vector2=paper._screen(paper._location(GameData.POI[paper.PLATES[i]].pos))
		var before=map.goal.get("id")
		pointer_event(photo,MOUSE_BUTTON_LEFT,true)
		pointer_event(Vector2(14,8),MOUSE_BUTTON_LEFT,false)
		await frames(3)
		verify(paper.visible and map.goal.get("id")==before,"dragging off a print preserves the last destination")
		await click_at(photo if i%2==0 else anchor)
		verify(not paper.visible and map.goal.get("id")==paper.PLATES[i] and hero.camera.current and ui.root.visible and is_equal_approx(hero.cam_yaw,angle),"follow "+paper.PLATES[i])
	tap(KEY_N)
	await frames(8)
	verify(map.visible and map.goal.get("id")=="desert","open the field notebook with the same sighting")
	await shot("marked_convoy")
	tap(KEY_N)
	await frames(4)
	hero.activate_at(office.to_global(Vector3(0,.44,.663)),office.global_rotation.y,true)
	await frames(9)
	here=game._find_nearest_interactable()
	verify(here!=null and here.action=="bounty","the guild counter is still available")
	print("BRIEFING failures=",failures)
	game.close_game(1 if failures else 0)


func axis(which:JoyAxis,value:float)->void:
	var event:=InputEventJoypadMotion.new()
	event.device=0
	event.axis=which
	event.axis_value=value
	Input.parse_input_event(event)
	Input.flush_buffered_events()

func joy_button(which:JoyButton,down:bool)->void:
	var event:=InputEventJoypadButton.new()
	event.device=0
	event.button_index=which
	event.pressed=down
	Input.parse_input_event(event)
	Input.flush_buffered_events()

func press_button(which:JoyButton)->void:
	joy_button(which,true)
	joy_button(which,false)
	await frames(4)

func pad_check()->void:
	# Local Godot events only. No OS input or physical controller is required.
	process_mode=PROCESS_MODE_ALWAYS
	await frames(43)
	var pad:=GameData.pad
	var hud:HudController=game.hud
	var menu=game.pause_menu
	var origin:=driver.position
	var yaw:=driver.cam_yaw
	axis(JOY_AXIS_LEFT_Y,-.096)
	axis(JOY_AXIS_RIGHT_X,.103)
	await frames(10)
	verify(not pad.using and driver.position.distance_to(origin)<.04,"idle hardware cannot capture the UI")
	await press_button(JOY_BUTTON_DPAD_UP)
	verify(pad.using and hud.guide.visible and hud.guide.page==0,"pad field guide")
	await press_button(JOY_BUTTON_RIGHT_SHOULDER)
	verify(hud.guide.page==1,"read next chapter")
	await shot("controller_guide")
	await press_button(JOY_BUTTON_B)
	verify(not hud.modal_open,"return to driving")
	pan(Vector2(-233.,112.))
	verify(pad.using and driver.cam_yaw==yaw,"an idle pointer cannot steal gamepad control")
	axis(JOY_AXIS_RIGHT_X,.104)
	await frames(10)
	verify(absf(driver.cam_yaw-yaw)<.002,"resting stick does not drift")
	axis(JOY_AXIS_RIGHT_X,.299)
	await frames(10)
	var fine:=absf(driver.cam_yaw-yaw)
	yaw=driver.cam_yaw
	axis(JOY_AXIS_RIGHT_X,.926)
	await frames(10)
	axis(JOY_AXIS_RIGHT_X,.0)
	var large:=absf(driver.cam_yaw-yaw)
	verify(fine>.001 and large>fine*5.,"two look speeds %.4f %.4f"%[fine,large])
	joy_button(JOY_BUTTON_X,true)
	await frames(35)
	joy_button(JOY_BUTTON_X,false)
	verify(absf(angle_difference(driver.cam_yaw,driver.yaw))<.03,"centre chassis")
	var front:=driver.camera.heading()
	joy_button(JOY_BUTTON_B,true)
	joy_button(JOY_BUTTON_X,true)
	await frames(11)
	verify(not hud.modal_open and driver.orbit and driver.camera.global_basis.z.dot(driver.basis.z)<-.94,"B + X looks behind the hull without using an item")
	joy_button(JOY_BUTTON_X,false)
	joy_button(JOY_BUTTON_B,false)
	await frames(7)
	verify(not driver.orbit and absf(angle_difference(driver.camera.heading(),front))<.002,"release to recover pad aim")
	await press_button(JOY_BUTTON_RIGHT_STICK)
	var power:=driver.sight_fov
	axis(JOY_AXIS_TRIGGER_LEFT,.835)
	await press_button(JOY_BUTTON_DPAD_UP)
	await frames(23)
	verify(driver.view==TankController.View.OPTICS and driver.sight_fov<power and driver.camera.fov<18. and not hud.modal_open,"sight magnification")
	await shot("controller_crosshair")
	axis(JOY_AXIS_TRIGGER_LEFT,.0)
	await press_button(JOY_BUTTON_RIGHT_STICK)
	await press_button(JOY_BUTTON_BACK)
	var map=hud.field_map
	var first:int=map.page
	await press_button(JOY_BUTTON_RIGHT_SHOULDER)
	verify(map.visible and map.page!=first,"open and navigate district map")
	var before:=driver.cam_yaw
	axis(JOY_AXIS_RIGHT_X,.87)
	await frames(23)
	axis(JOY_AXIS_RIGHT_X,.0)
	await press_button(JOY_BUTTON_RIGHT_STICK)
	verify(map.visible and map.goal.get("id")=="pin" and map.sight.x>350. and map._on_ground(map.sight).distance_to(map.goal.pos)<.01,"move a free sight over a district")
	verify(absf(driver.cam_yaw-before)<.001,"plotting does not move the camera")
	await press_button(JOY_BUTTON_LEFT_SHOULDER)
	await press_button(JOY_BUTTON_DPAD_DOWN)
	var target:String=map.entries[map.cursor].id
	await press_button(JOY_BUTTON_A)
	verify(not map.visible and map.goal.get("id","")==target,"choose waypoint without a mouse")
	await press_button(JOY_BUTTON_DPAD_LEFT)
	var shop=hud.arsenal
	verify(shop.visible,"open armory")
	if shop.visible:
		var spin:float=shop.stage.yaw
		var scale_before:float=shop.stage.zoom
		axis(JOY_AXIS_RIGHT_X,.715)
		await frames(22)
		axis(JOY_AXIS_RIGHT_X,.0)
		await press_button(JOY_BUTTON_DPAD_RIGHT)
		verify(absf(shop.stage.yaw-spin)>.01 and shop.stage.zoom!=scale_before,"turn weapon and zoom")
		await press_button(JOY_BUTTON_X)
		await press_button(JOY_BUTTON_B)
	var rounds:=GameData.gun_ammo
	await press_button(JOY_BUTTON_START)
	verify(get_tree().paused and menu.visible,"pause on menu button")
	axis(JOY_AXIS_LEFT_Y,.92)
	await frames(7)
	axis(JOY_AXIS_LEFT_Y,0.)
	verify(menu.cursor==1,"stick advances one row at a time")
	await press_button(JOY_BUTTON_DPAD_DOWN)
	await press_button(JOY_BUTTON_DPAD_DOWN)
	await press_button(JOY_BUTTON_A)
	verify(menu.mode=="settings","select controls")
	if menu.mode=="settings":
		await press_button(JOY_BUTTON_DPAD_UP)
		await press_button(JOY_BUTTON_DPAD_UP)
		var previous:int=GameData.prefs.values.deadzone
		await press_button(JOY_BUTTON_DPAD_RIGHT)
		verify(GameData.prefs.values.deadzone==previous+1,"change radial deadzone")
		await press_button(JOY_BUTTON_DPAD_LEFT)
		for i in 2:await press_button(JOY_BUTTON_DPAD_UP)
		var strength:int=GameData.prefs.values.rumble
		await press_button(JOY_BUTTON_DPAD_LEFT)
		verify(GameData.prefs.values.rumble==strength-5,"adjust vibration strength")
		await press_button(JOY_BUTTON_DPAD_RIGHT)
		pad.pulse(.6,.8,.17)
		verify(pad.motors==Vector2.ZERO,"no recoil in menu")
		await press_button(JOY_BUTTON_B)
	axis(JOY_AXIS_TRIGGER_RIGHT,.91)
	axis(JOY_AXIS_LEFT_Y,-.95)
	await press_button(JOY_BUTTON_B)
	await frames(17)
	verify(not menu.visible and not pad.neutral and GameData.gun_ammo==rounds and absf(driver.speed)<.05,"resume requires release before drive and fire")
	axis(JOY_AXIS_LEFT_Y,.0)
	axis(JOY_AXIS_TRIGGER_RIGHT,.0)
	await frames(4)
	axis(JOY_AXIS_TRIGGER_RIGHT,.74)
	await frames(6)
	axis(JOY_AXIS_TRIGGER_RIGHT,.0)
	verify(pad.neutral and GameData.gun_ammo==rounds-1,"release and pull to fire")
	var recoil:=pad.motors
	verify(recoil.y>recoil.x and is_equal_approx(recoil.y,GameData.prefs.values.rumble*.01),"heavy motor responds to actual cannon fire")
	pad.pulse(.24,.181,.072)
	verify(recoil==pad.motors,"shift cannot interrupt cannon recoil")
	await frames(14)
	verify(pad.motors==Vector2.ZERO,"recoil impulse ends")
	var original:int=GameData.prefs.values.rumble
	GameData.prefs.values.rumble=0
	pad.pulse(.32,.8,.157)
	verify(pad.motors==Vector2.ZERO,"zero strength disables vibration")
	GameData.prefs.values.rumble=original
	axis(JOY_AXIS_LEFT_Y,-.3)
	await frames(44)
	var partial:=driver.speed
	var requested:float=-pad.left.y*TankController.CRUISE_SPEED
	axis(JOY_AXIS_LEFT_Y,-1.)
	await frames(30)
	verify(partial>.45 and absf(partial-requested)<.1 and driver.speed>partial+2.5,"proportional throttle %.2f -> %.2f"%[partial,driver.speed])
	axis(JOY_AXIS_LEFT_Y,.0)
	joy_button(JOY_BUTTON_A,true)
	await frames(25)
	joy_button(JOY_BUTTON_A,false)
	verify(absf(driver.speed)<.01,"full brake")
	await press_button(JOY_BUTTON_Y)
	await wait_for_step()
	await frames(12)
	verify(not GameData.in_tank and hero.is_on_floor(),"dismount on Y")
	var step_start:=hero.position
	axis(JOY_AXIS_LEFT_Y,-.56)
	await frames(17)
	axis(JOY_AXIS_LEFT_Y,.0)
	verify(hero.stride.length()>.68 and hero.stride.length()<1.08 and hero.position.distance_to(step_start)>.12,"walk at half speed")
	joy_button(JOY_BUTTON_B,true)
	await frames(29)
	verify(hero.crouch>.89,"hold crouch")
	joy_button(JOY_BUTTON_B,false)
	await frames(37)
	await press_button(JOY_BUTTON_A)
	verify(hero.velocity.y>1. and not hero.is_on_floor(),"jump")
	await frames(61)
	axis(JOY_AXIS_TRIGGER_LEFT,.921)
	await frames(25)
	verify(not GameData.weapon_drawn and hero.focus>.97,"left trigger observes with free hands")
	axis(JOY_AXIS_TRIGGER_LEFT,.0)
	hero.activate_at(Vector3(-149.65,.0,57.),.0)
	await frames(20)
	await press_button(JOY_BUTTON_Y)
	var side:=hero.shoulder
	await press_button(JOY_BUTTON_LEFT_SHOULDER)
	axis(JOY_AXIS_TRIGGER_LEFT,.921)
	await frames(28)
	verify(hero.shoulder==-side and GameData.weapon_drawn and hero.ads_t>.85,"aim and change shoulder")
	axis(JOY_AXIS_TRIGGER_LEFT,.0)
	await frames(16)
	var bike:Courier=game.bike
	await beside(bike,-1.435,.651,-.377,"controller_bike")
	await press_button(JOY_BUTTON_Y)
	await frames(94)
	verify(bike.occupied and not bike.leaving,"mount on Y")
	axis(JOY_AXIS_TRIGGER_RIGHT,.482)
	await frames(25)
	var forward:=bike.speed
	axis(JOY_AXIS_TRIGGER_RIGHT,.0)
	axis(JOY_AXIS_TRIGGER_LEFT,.69)
	await frames(30)
	axis(JOY_AXIS_TRIGGER_LEFT,.0)
	verify(forward>1.1 and bike.speed<-.35,"motorcycle throttle and brake %.2f -> %.2f"%[forward,bike.speed])
	joy_button(JOY_BUTTON_A,true)
	await frames(25)
	joy_button(JOY_BUTTON_A,false)
	await press_button(JOY_BUTTON_Y)
	await frames(94)
	verify(not bike.occupied,"park motorcycle")
	axis(JOY_AXIS_LEFT_Y,-.52)
	await frames(5)
	pad.pulse(.37,.41,.18)
	pad._connection(0,false)
	await frames(5)
	verify(pad.motors==Vector2.ZERO,"no stale pulse after disconnect")
	verify(not pad.using and not pad.left and menu.visible and get_tree().paused,"controller lost, neutral and paused")
	tap(KEY_ESCAPE)
	await frames(4)
	await press_button(JOY_BUTTON_DPAD_UP)
	verify(pad.using and hud.guide.visible,"controller can take over after disconnect")
	tap(KEY_ESCAPE)
	await frames(4)
	verify(not pad.using and not hud.modal_open and not menu.visible,"keyboard takes over")
	print("CONTROLLER failures=",failures)
	game.close_game(1 if failures else 0)


func footfalls_check()->void:
	await frames(44)
	await transfer()
	hero.activate_at(Vector3(78.,.0,203.),.0)
	await frames(19)
	var gait=hero.feet
	var trail=gait.trail
	var next:int=trail.next
	var frozen:=[Vector3.INF,Vector3.INF]
	var samples:=0
	var worst:=.0
	var miss:=.0
	var contacts:=0
	var drift:=.0
	key(KEY_W)
	for frame in 238:
		if frame==68:tap(KEY_Z)
		if frame==130:key(KEY_SHIFT)
		await frames(1)
		if frame in [61,102,169]:
			await shot("loose_ground_%d"%frame)
		if gait.blend<.999:continue
		if next!=trail.next:
			var mark:Decal=trail.impressions[next]
			contacts+=1
			next=trail.next
			var offset:=mark.global_position
			drift=maxf(drift,absf(offset.y-game.world.height_at(offset.x,offset.z)))
		miss=maxf(miss,hero.pose.sole_error)
		for leg in 2:
			if not gait.planted[leg]:
				frozen[leg]=Vector3.INF
				continue
			var contact:Vector3=gait.floor_at[leg].origin
			if not frozen[leg].is_finite():
				frozen[leg]=contact
			else:
				if contact.distance_to(frozen[leg])>maxf(.012,worst):
					print("Boot slipped frame=",frame," phase=",gait.phase," duty=",gait.duty," speed=",hero.speed," lock=",frozen[leg]," new=",contact)
				worst=maxf(worst,contact.distance_to(frozen[leg]))
				samples+=1
	key(KEY_SHIFT,false)
	key(KEY_W,false)
	await frames(33)
	verify(hero.position.z<189. and samples>66,"jog and sprint on loose ground")
	verify(worst<.012 and miss<.018,"planted boot lock %.4f m, reach error %.4f m"%[worst,miss])
	verify(contacts>=8 and drift<.06,"footprints at terrain height %d, %.3f m"%[contacts,drift])
	verify(gait.blend==.0 and hero.speed<.09,"settle both feet after braking")
	hero.cam_yaw=PI
	hero.cam_pitch=-.569
	await frames(15)
	await shot("trail_across_salt")
	var count:int=trail.next
	hero.activate_at(Vector3(-150.,.0,87.672),.0)
	await frames(16)
	key(KEY_W)
	await frames(46)
	key(KEY_W,false)
	await frames(18)
	verify(trail.next==count,"dry hard paving takes no sand prints")
	print("FOOTFALLS failures=",failures)
	game.close_game(1 if failures else 0)


func cupola_check()->void:
	await frames(41)
	var hud:HudController=game.hud
	var cab=hud.cupola
	var parent:=hud.instruments.get_parent()
	verify(not cab.visible and not cab.room,"chase starts without a second 3D pass")
	tap(KEY_H)
	await frames(18)
	verify(driver.view==TankController.View.CUPOLA and cab.visible and not driver.sight_active(),"independent commander view")
	if not cab.room:
		game.close_game(1)
		return
	verify(SoundEngine.enclosure>.95 and SoundEngine.shell_filter.cutoff_hz<2100.,"listening inside the armour")
	verify(driver.camera.global_position.distance_to(driver.viewing_port())<.084 and absf(driver.camera.fov-61.)<.1,"port and world camera aligned")
	verify(hud.instruments.get_parent()==cab.atlas and hud.instruments.aboard,"chart belongs to receiver")
	var speed_before:float=cab.needles[0].rotation.z
	key(KEY_W)
	await frames(52)
	key(KEY_W,false)
	verify(driver.speed>2. and cab.needles[0].rotation.z<speed_before-.167,"actual speedometer on acceleration")
	await shot("driver_station")
	mouse(MOUSE_BUTTON_RIGHT,true)
	await frames(24)
	verify(driver.sight_active() and not cab.visible and driver.camera.fov<19.,"aim through the periscope")
	verify(hud.instruments.get_parent()==parent and hud.instruments.size.is_equal_approx(hud.root.size),"full chart at the sight")
	mouse(MOUSE_BUTTON_RIGHT,false)
	await frames(32)
	key(KEY_Z)
	await frames(14)
	verify(driver.orbit and not cab.visible and driver.camera.position.z>1. and SoundEngine.enclosure<.05,"clear view while looking back")
	key(KEY_Z,false)
	await frames(15)
	verify(cab.visible and not driver.orbit,"return to the port")
	var front:=driver.camera.heading()
	var bearing:=driver.turret_yaw
	var rounds:=GameData.gun_ammo
	key(KEY_X)
	await frames(8)
	mouse(MOUSE_BUTTON_LEFT,true)
	await frames(6)
	mouse(MOUSE_BUTTON_LEFT,false)
	verify(driver.orbit and not cab.visible and driver.camera.global_basis.z.dot(driver.basis.z)<-.94,"hold X for the road behind the tank")
	verify(absf(angle_difference(bearing,driver.turret_yaw))<.001 and rounds==GameData.gun_ammo,"hold fire and keep the gun laid")
	await shot("rearward")
	key(KEY_X,false)
	await frames(7)
	verify(cab.visible and absf(angle_difference(front,driver.camera.heading()))<.003 and rounds==GameData.gun_ammo,"return to the cupola with no delayed shot")
	tap(KEY_N)
	await frames(8)
	verify(hud.modal_open and not cab.visible,"route map covers cupola")
	tap(KEY_ESCAPE)
	await frames(9)
	verify(cab.visible and hud.instruments.aboard,"resume aboard")
	tap(KEY_1)
	for i in 4:
		if GameData.weather_index==4:break
		tap(KEY_1)
	await frames(78)
	var old_angle:float=cab.blade.rotation.z
	await frames(19)
	verify(cab.material==cab.rain and cab.wetness>.67 and absf(old_angle-cab.blade.rotation.z)>.036,"wiper travels in rain")
	await shot("driving_rain")
	tap(KEY_V)
	await frames(9)
	verify(driver.view==TankController.View.OPTICS and not cab.visible and driver.sight_active(),"V still selects gunner")
	await press_button(JOY_BUTTON_RIGHT_STICK)
	verify(driver.view==TankController.View.CHASE,"right stick tap exits gunner")
	joy_button(JOY_BUTTON_RIGHT_STICK,true)
	await frames(39)
	joy_button(JOY_BUTTON_RIGHT_STICK,false)
	await frames(7)
	verify(driver.view==TankController.View.CUPOLA and cab.visible,"long stick press enters commander once")
	tap(KEY_H)
	await frames(9)
	verify(not cab.visible and cab.room.render_target_update_mode==SubViewport.UPDATE_DISABLED and cab.atlas.render_target_update_mode==SubViewport.UPDATE_DISABLED,"no hidden instrument passes")
	verify(hud.instruments.get_parent()==parent and not hud.instruments.aboard,"HUD restored")
	print("CUPOLA failures=",failures)
	game.close_game(1 if failures else 0)

func swim_check()->void:
	await frames(48)
	await transfer()
	var water:WorldBuilder.WaterSurface=game.world.water
	hero.activate_at(Vector3(-120.,.0,-24.),.0)
	hero.first_person=false
	await frames(11)
	if not GameData.weapon_drawn:tap(KEY_G)
	key(KEY_W)
	var wet_feet:=false
	var wading:=false
	for i in 492:
		await frames(1)
		if hero.swim.depth>.09 and hero.swim.depth<.633 and not hero.swim.active:wet_feet=true
		if hero.swim.depth>.86 and not hero.swim.active:wading=true
		if hero.swim.active:break
	verify(wet_feet and wading and hero.swim.active and not GameData.weapon_drawn,"walk, wade, stow and swim "+str(hero.position))
	var low:=hero.position.z
	await frames(118)
	verify(hero.swim.drive>.927 and low-hero.position.z>1.808,"continuous breaststroke")
	verify(not water.impacts.is_empty() and not game.world.dry_footing(hero.position),"each stroke disturbs the lake, vehicles stay ashore")
	await shot("offshore")
	var rounds:=GameData.hand_ammo
	mouse(MOUSE_BUTTON_RIGHT,true)
	mouse(MOUSE_BUTTON_LEFT,true)
	tap(KEY_G)
	tap(KEY_R)
	tap(KEY_SPACE)
	await frames(29)
	verify(not GameData.weapon_drawn and not hero.weapon.visible and GameData.hand_ammo==rounds and absf(hero.velocity.y)<.12,"neither fire nor jump ungrounded")
	mouse(MOUSE_BUTTON_LEFT,false)
	mouse(MOUSE_BUTTON_RIGHT,false)
	tap(KEY_V)
	low=hero.position.z
	key(KEY_SHIFT)
	await frames(138)
	verify(hero.first_person and low-hero.position.z>4.013,"fast strokes in first person")
	await shot("lake_eye")
	key(KEY_SHIFT,false)
	key(KEY_W,false)
	await frames(87)
	verify(hero.swim.active and hero.speed<.035 and hero.swim.drive<.035 and absf(water.height-hero.position.y-hero.swim.DRAFT)<.029,"tread water at rest")
	hero.cam_yaw=PI
	key(KEY_W)
	for i in 717:
		await frames(1)
		if hero.position.z> -25.:break
	key(KEY_W,false)
	await frames(21)
	verify(hero.is_on_floor() and hero.swim.free_hands() and not hero.swim.active and is_equal_approx(hero.floor_snap_length,hero.STEP_UP),"climb the beach "+str(hero.position))
	verify(hero.swim.wet_line>.1,"cloth stays wet after crossing")
	tap(KEY_G)
	await frames(24)
	verify(GameData.weapon_drawn and hero.weapon.visible,"weapons ready on dry land")
	hero.activate_at(Vector3(-292.,water.height-hero.swim.DRAFT,85.),PI*.5,true)
	GameData.weather_index=4
	game.world.apply_atmosphere(14.,4)
	var margin:=INF
	var heave:=Vector2(INF,-INF)
	for i in 324:
		if i==161:tap(KEY_V)
		hero.cam_pitch=-.161+.542*sin(i*.044)
		hero.cam_yaw+=.0093
		await frames(1)
		if i in [127,236]:await shot("at_sea_%d"%i)
		if i<6 or abs(i-161)<6:continue
		var lens:=hero.camera.global_position
		margin=minf(margin,lens.y-water.surface_at(lens))
		heave=Vector2(minf(heave.x,hero.model_root.position.y),maxf(heave.y,hero.model_root.position.y))
	verify(margin>.041 and heave.y-heave.x>.136,"rough water camera clearance %.3f   heave %.3f"%[margin,heave.y-heave.x])
	var pump:Node3D=game.world.city.pump
	var climb:=hero.ladder
	climb.locate(pump,water.height)
	var foot:=climb.sample(.0)
	hero.activate_at(foot-Vector3.BACK*.618,PI,true)
	await frames(28)
	var prompt=game._find_nearest_interactable()
	verify(prompt!=null and prompt.action=="ladder" and prompt.low,"spot the ladder from the water")
	tap(KEY_E)
	await frames(67)
	verify(climb.active and not hero.swim.active,"catch the ladder")
	key(KEY_W)
	await frames(140)
	key(KEY_W,false)
	await frames(31)
	var middle:=hero.position.y
	await frames(46)
	verify(climb.active and middle>foot.y+2.4 and absf(hero.position.y-middle)<.024,"rest on the rungs")
	await shot("rung_pause")
	tap(KEY_SPACE)
	await frames(81)
	verify(not climb.active and hero.swim.active,"let go into the water")
	tap(KEY_E)
	await frames(63)
	key(KEY_W)
	key(KEY_SHIFT)
	for i in 464:
		await frames(1)
		if not climb.active:break
	key(KEY_W,false)
	key(KEY_SHIFT,false)
	await frames(18)
	var top:=pump.to_local(hero.position)
	verify(not climb.active and hero.is_on_floor() and top.y>-.07 and top.z>.528,"reach the pump "+str(top))
	await shot("rescue_deck")
	tap(KEY_E)
	await frames(136)
	verify(climb.active,"climb down from the deck")
	key(KEY_S)
	for i in 636:
		await frames(1)
		if not climb.active:break
	key(KEY_S,false)
	await frames(31)
	verify(not climb.active and hero.swim.active and hero.position.distance_to(foot)<.342,"back into the pool")
	print("SWIMMING failures=",failures)
	game.close_game(1 if failures else 0)


# Compare three successive rendered frames. Count an isolated bright or
# dark sample only if it reverses on the very next frame. A passing edge
# or an exposure adjustment is usually monotonic. Include wind and waves.
func temporal_sample(place:String,moving:bool,water:bool)->void:
	var prev:=PackedFloat32Array()
	var before:=PackedFloat32Array()
	var spike_count:=0
	var last_mean:=-1.
	var max_step:=.0
	var mirror_live:=true
	var heading:=hero.cam_yaw
	var n:=24
	var tag:=place+("_pan" if moving else "_still")
	for i in n:
		if moving:pan(Vector2(1.275,.0))
		await game.capture_frame()
		var image:=get_viewport().get_texture().get_image()
		if water and game.world.water.mirror.render_target_update_mode==SubViewport.UPDATE_DISABLED:mirror_live=false
		var current:=PackedFloat32Array()
		var luminance:=.0
		var j:=0
		for y in range(47,image.get_height()-47,13):
			for x in range(42,image.get_width()-42,13):
				var value:=image.get_pixel(x,y).get_luminance()
				luminance+=value
				current.append(value)
				if i>=2:
					var rise:=prev[j]-before[j]
					var fall:=prev[j]-value
					if rise*fall>.0 and minf(absf(rise),absf(fall))>.12:spike_count+=1
				j+=1
		luminance/=j
		if i>0:max_step=maxf(max_step,absf(luminance-last_mean))
		last_mean=luminance
		before=prev
		prev=current
	var spikes:=float(spike_count)/(prev.size()*(n-2))
	print("SEQUENCE ",tag," peaks=",spikes," mean_step=",max_step," heading=",hero.cam_yaw-heading)
	verify(is_equal_approx(heading,hero.cam_yaw) if not moving else absf(hero.cam_yaw-heading)>.02,"camera input "+tag)
	verify(mirror_live and last_mean>.05 and max_step<.025,"continuous picture "+tag)
	verify(spikes<.003,"fewer than three isolated contrasts per thousand samples "+tag)

func stability_check()->void:
	await frames(35)
	await transfer()
	hero.first_person=true
	game.hud.hide()
	for view in [["crown",-109.6,12.31,303.,15.],["trail",-124.,18.,6.,-8.],
			["roofs",-150.,90.,-6.,7.7],["reservoir",-89.,-29.,33.,-14.],
			["sea",-270.,11.,98.,-8.],["sunset",-270.,11.,98.,-10.]]:
		var place:String=view[0]
		GameData.weather_index=1 if place=="reservoir" else 0
		GameData.time_of_day=17.713 if place=="sunset" else 10.83
		game.world.apply_atmosphere(GameData.time_of_day,GameData.weather_index)
		var sun:Vector3=game.world.sun_node.global_basis.z
		var bearing:=atan2(-sun.x,-sun.z) if place=="sunset" else deg_to_rad(view[3])
		hero.activate_at(Vector3(view[1],.0,view[2]),bearing)
		hero.cam_pitch=deg_to_rad(view[4])
		await frames(48)
		await shot("sample_"+place)
		for moving in [false,true]:
			await temporal_sample(place,moving,place in ["trail","reservoir","sea","sunset"])
	print("STABILITY failures=",failures)
	game.close_game(1 if failures else 0)

func park_for_heading(at:Vector3,heading:float,view:float)->void:
	driver.position=at
	driver.speed=.0
	driver.velocity=Vector3.ZERO
	driver.yaw=heading
	driver.rotation.y=heading
	driver.cam_yaw=view
	driver.cam_pitch=-.11
	driver.turret_yaw=.0
	driver.turret.rotation.y=.0
	driver.active_cam=false
	driver.park_tracks()

# The HUD and the sky can remain bright when a material renders black.
# Sample this fixed, sunlit drive separately from dark interiors and nights.
var daylight_samples:=0

func check_daylight(pose:String)->void:
	var frame:=get_viewport().get_texture().get_image()
	if not frame or frame.is_empty():
		verify(false,"missing daylight frame at "+pose)
		return
	daylight_samples+=1
	var black:=0
	var hull_black:=0
	var hull_count:=0
	for y in range(15,87):
		for x in range(6,171):
			var pixel:=frame.get_pixel(floori(x*frame.get_width()/178.),floori(y*frame.get_height()/100.))
			if pixel.v<.01:black+=1
			if x>=76 and x<101 and y>=56 and y<72:
				hull_count+=1
				if pixel.v<.01:hull_black+=1
	var coverage:=float(black)/(72.*165.)
	var hull_coverage:=float(hull_black)/hull_count
	var lit:=coverage<.012 and hull_coverage<.12
	print("DAYLIGHT ",pose," black=",coverage," hull=",hull_coverage)
	if not lit:game._save_shot("dark_"+pose+".png")
	verify(lit,"daylight materials visible at "+pose)

func handling_check()->void:
	# One continuous trip from the driver's seat to the shoulder camera.
	# Use ordinary input, including releases between physics steps.
	var graphics:=DisplayServer.get_name()!="headless"
	if not Journey.has_meta("handling_saved"):
		await frames(24)
		verify(Journey.testing and Journey.folder.begins_with("user://check_") and Journey.save(game,Journey.AUTO),"save a driving position in isolation")
		if failures:
			game.close_game(1)
			return
		Journey.set_meta("handling_saved",true)
		get_tree().reload_current_scene.call_deferred()
		return
	await frames(12)
	var toast:Label=game.hud.toast_lbl
	verify(not Journey.notice.is_empty() and toast.text.begins_with(Journey.notice+"\n"),"restored journey and controls occupy separate lines")
	if graphics:
		var font:=toast.get_theme_font("font")
		var width:=font.get_string_size(toast.text.get_slice("\n",1),HORIZONTAL_ALIGNMENT_LEFT,-1,toast.get_theme_font_size("font")).x
		verify(toast.get_line_count()==2 and (toast.size.x-width)*.5>=488.,"control hint clears map and inventory keys")
		await shot("resumed_drive")
	await frames(82)
	var initial:=Vector2(driver.cam_yaw,driver.cam_pitch)
	var hull:=driver.yaw
	var loaded:=GameData.gun_ammo
	var gun:=driver.turret_yaw
	var elevation:=driver.gun_pitch
	var yaw_speed:=.0
	var pitch_speed:=.0
	for tick in 12:
		pan(Vector2(135.,-25.))
		await frames(1)
		yaw_speed=maxf(yaw_speed,absf(angle_difference(gun,driver.turret_yaw))*60.)
		pitch_speed=maxf(pitch_speed,absf(driver.gun_pitch-elevation)*60.)
		gun=driver.turret_yaw
		elevation=driver.gun_pitch
	await frames(8)
	var travel:=initial-Vector2(driver.cam_yaw,driver.cam_pitch)
	var lag:=absf(angle_difference(driver.camera.heading(),driver.yaw+driver.turret_yaw))
	print("HANDLING sweep deg=",travel*180./PI," lag=",rad_to_deg(lag)," turret deg/s=",rad_to_deg(yaw_speed)," elevation deg/s=",rad_to_deg(pitch_speed))
	verify(travel.distance_to(Vector2(1.5228,-.1128))<.0002,"third-person pan preserves distance and forty percent vertical gain")
	verify(driver.yaw==hull and lag>1. and GameData.gun_ammo==loaded,"look around a parked tank without steering or firing")
	verify(yaw_speed<TankController.TRAVERSE_SPEED+.001 and pitch_speed<TankController.ELEVATION_SPEED+.001 and pitch_speed>.01,"both gun motors respect their mechanical limits")
	if graphics:await shot("traverse")
	await frames(82)
	verify(absf(angle_difference(driver.cam_yaw,driver.yaw+driver.turret_yaw))<.06,"gun catches the target after the camera stops")
	mouse(MOUSE_BUTTON_RIGHT,true)
	await frames(26)
	var magnified:=driver.cam_yaw
	pan(Vector2(35.,.0))
	var aimed_turn:=magnified-driver.cam_yaw
	verify(aimed_turn>.015 and aimed_turn<.021 and driver.zoom>.99,"magnified gun reacts immediately with reduced gain")
	await frames(8)
	verify(is_equal_approx(driver.cam_yaw,magnified-aimed_turn),"no smoothing tail through the gun sight")
	mouse(MOUSE_BUTTON_RIGHT,false)
	await frames(30)
	var before_map:=driver.cam_yaw
	pan(Vector2(-285.,-57.))
	tap(KEY_N)
	pan(Vector2(312.,108.))
	tap(KEY_N)
	await frames(12)
	verify(driver.cam_yaw==before_map and loaded==GameData.gun_ammo,"map discards pending camera motion")
	await transfer()
	await frames(18)
	verify(not GameData.in_tank and not GameData.weapon_drawn,"step down without drawing a weapon")
	var here:=hero.position
	var body:=hero.yaw
	var look:=hero.cam_yaw
	for i in 4:
		pan(Vector2(204.,.0))
		await frames(1)
	await frames(10)
	verify(absf(look-hero.cam_yaw-.76704)<.001 and absf(angle_difference(body,hero.yaw))<.002 and here.distance_to(hero.position)<.08,"look around the stationary character without rotating their body")
	if graphics:await shot("on_foot")
	# Use the straight northern approach for a running change of course.
	hero.activate_at(Vector3(-149.65,.0,57.),.0)
	await frames(15)
	key(KEY_W)
	await frames(24)
	for i in 5:
		pan(Vector2(-135.,.0))
		await frames(1)
	await frames(13)
	var after:=hero.position
	var direct:=Vector3.FORWARD.rotated(Vector3.UP,hero.cam_yaw)
	await frames(24)
	key(KEY_W,false)
	var step:=hero.position-after
	step.y=.0
	print("HANDLING walk metres=",step.length()," alignment=",step.normalized().dot(direct))
	verify(step.length()>.55 and step.normalized().dot(direct)>.994 and absf(angle_difference(hero.yaw,hero.cam_yaw))<.014,"holding W follows a moving camera on foot")
	await frames(15)
	tap(KEY_Z)
	mouse(MOUSE_BUTTON_RIGHT,true)
	await frames(29)
	look=hero.cam_yaw
	pan(Vector2(-44.,.0))
	var aimed:=hero.cam_yaw
	verify(aimed>look+.02 and aimed<look+.03 and GameData.weapon_drawn and hero.ads_t>.98,"right mouse raises the sidearm and applies fine aim on the input event")
	await frames(7)
	verify(aimed==hero.cam_yaw,"shoulder aim holds still")
	if graphics:await shot("shoulder_aim")
	mouse(MOUSE_BUTTON_RIGHT,false)
	tap(KEY_G)
	tap(KEY_V)
	await frames(34)
	look=hero.cam_yaw
	pan(Vector2(80.,20.))
	verify(hero.first_person and absf(look-hero.cam_yaw-.0752)<.0001,"first person turns in the same event")
	clear_test_slots()
	print("HANDLING failures=",failures)
	game.close_game(1 if failures else 0)

func heading_check()->void:
	process_mode=Node.PROCESS_MODE_ALWAYS
	var graphics:=DisplayServer.get_name()!="headless"
	verify(absf(angle_difference(driver.camera.heading(),driver.cam_yaw))<.001 and absf(driver.cam_pivot.rotation.x-driver.cam_pitch)<.001,"loading restores the exact driving view")
	if graphics:RenderingServer.frame_post_draw.connect(check_daylight.bind("departure"),CONNECT_ONE_SHOT)
	await frames(80)
	if graphics:check_daylight("parked")
	var pitch:=driver.cam_pitch
	var camera_start:=driver.cam_yaw
	verify(GameData.prefs.values.direct_look==1 and GameData.prefs.values.view_drive==1,"default continuous mouse and view-relative drive")
	pan(Vector2(100.,-240.))
	await frames(1)
	var first_step:=camera_start-driver.cam_yaw
	verify(first_step>.06 and first_step<.09,"chase camera moves on first tick with a bounded soft stop")
	await frames(8)
	var lift:=rad_to_deg(driver.cam_pitch-pitch)
	var swing:=rad_to_deg(camera_start-driver.cam_yaw)
	print("LOOK degrees horizontal=",swing," first=",rad_to_deg(first_step)," rise=",lift)
	verify(absf(swing-5.386)<.01 and absf(lift-3.878)<.01,"one-tick vertical spike is clipped without losing horizontal travel")
	await frames(2)
	var held:=driver.cam_pitch
	for i in 6:pan(Vector2(.0,-1250.))
	await frames(9)
	var spike:=driver.cam_pitch
	await frames(9)
	print("LOOK spike degrees=",rad_to_deg(spike-held)," release residual=",absf(driver.cam_pitch-spike))
	verify(spike>held and spike-held<deg_to_rad(4.) and is_equal_approx(driver.cam_pitch,spike),"many vertical packets share one limit and come to rest")
	driver.cam_pitch=-.11
	await frames(35)
	driver.cam_yaw=driver.yaw+PI
	if graphics:RenderingServer.frame_post_draw.connect(check_daylight.bind("rear"),CONNECT_ONE_SHOT)
	var goal:=driver.cam_yaw
	var turret_before:=driver.turret_yaw
	var initial_rate:=driver.turret_rate
	await frames(7)
	var traverse:=absf(rad_to_deg(angle_difference(turret_before,driver.turret_yaw)))
	print("SLEW degrees in 7 ticks=",traverse," initial rate=",initial_rate)
	verify(absf(initial_rate)<.04 and traverse>.1 and traverse<5.,"turret starts without snapping to the other side")
	await frames(42)
	var start:=driver.position
	var desired:=Vector3.FORWARD.rotated(Vector3.UP,goal)
	key(KEY_W)
	key(KEY_SHIFT)
	if graphics:RenderingServer.frame_post_draw.connect(check_daylight.bind("engage"),CONNECT_ONE_SHOT)
	await frames(52)
	verify(not driver.is_boosting and absf(driver.speed)<.04,"no boost into a backwards start")
	key(KEY_SHIFT,false)
	var progress:=(driver.position-start).dot(desired)
	var error:=absf(angle_difference(driver.yaw,goal))
	print("HEADING 180 first progress=",progress," error_deg=",rad_to_deg(error))
	verify(progress>-.09 and error<deg_to_rad(140.),"W pivots without driving away from a rearward view")
	if graphics:
		await shot("pivot")
		check_daylight("pivot")
	await frames(42)
	if graphics:check_daylight("rolling")
	await frames(87)
	key(KEY_W,false)
	var distance:=(driver.position-start).dot(desired)
	var remaining:=absf(angle_difference(driver.yaw,goal))
	print("HEADING 180 end progress=",distance," error_deg=",rad_to_deg(remaining))
	verify(remaining<.02 and distance>1.0,"W drives into the original world heading")
	verify(absf(angle_difference(driver.cam_yaw,goal))<.01,"automatic follow never pulls the target back to the old hull")
	if graphics:
		await shot("aligned")
		check_daylight("aligned")
		verify(daylight_samples==7,"all seven drive views were drawn and sampled")
	# Cross the angle seam in both directions. A trained gun should not be
	# dragged around the world by the moving hull.
	for side:float in [1.,-1.]:
		var chassis:=side*deg_to_rad(151.)
		var look:=-side*deg_to_rad(119.)
		park_for_heading(start,chassis,look)
		await frames(98)
		var worst:=.0
		var wrong_way:=.0
		var last:=driver.yaw
		key(KEY_W)
		for i in 90:
			await frames(1)
			var gap:=angle_difference(driver.yaw+driver.turret_yaw,look)
			worst=maxf(worst,absf(gap))
			wrong_way=minf(wrong_way,side*angle_difference(last,driver.yaw))
			last=driver.yaw
		key(KEY_W,false)
		print("STEER side=",side," max gun offset degrees=",rad_to_deg(worst)," reversed=",wrong_way)
		verify(wrong_way>-.0001 and absf(angle_difference(driver.yaw,look))<.017,"take shortest turn through north or south without reversing")
		verify(worst<deg_to_rad(5.),"aligned barrel holds the world target during the turn")
		await frames(2)
	# Releasing W or braking cancels a turn even if not yet aligned.
	park_for_heading(start,.0,2.83)
	await frames(4)
	key(KEY_W)
	await frames(21)
	key(KEY_W,false)
	var stopped:=driver.yaw
	await frames(11)
	verify(stopped>.15 and driver.yaw==stopped and is_inf(driver.drive_heading),"releasing W stops a pivot")
	key(KEY_W)
	await frames(15)
	key(KEY_SPACE)
	stopped=driver.yaw
	await frames(9)
	verify(driver.yaw==stopped and not driver.speed and is_inf(driver.drive_heading),"brake interrupts a pivot")
	key(KEY_W,false)
	key(KEY_SPACE,false)
	key(KEY_S)
	await frames(22)
	key(KEY_S,false)
	verify(driver.yaw==stopped and driver.speed<-.9,"S reverses relative to the hull without a U-turn")
	park_for_heading(start,.0,.0)
	await frames(7)
	key(KEY_W)
	await frames(14)
	for i in 4:
		pan(Vector2(145.,.0))
		await frames(1)
	await frames(7)
	var bend:=driver.cam_yaw
	await frames(52)
	verify(bend<-.5 and absf(angle_difference(driver.yaw,bend))<.017,"panning while moving commands a new heading")
	key(KEY_Z)
	var gun:=driver.turret_yaw
	var rounds:=GameData.gun_ammo
	var before_orbit:=driver.cam_pitch
	for i in 4:
		pan(Vector2(-395.,-28.))
		await frames(1)
	await frames(8)
	verify(driver.camera.heading()>.8 and driver.cam_yaw==bend and absf(angle_difference(driver.yaw,bend))<.017 and absf(angle_difference(gun,driver.turret_yaw))<.001,"free look leaves both course and barrel alone")
	mouse(MOUSE_BUTTON_LEFT,true)
	key(KEY_Z,false)
	var last_error:=PI
	var worst_gun:=.0
	var returning:=true
	for i in 36:
		await frames(1)
		var gap:=absf(angle_difference(driver.camera.heading(),bend))
		returning=returning and gap<=last_error+.001 and (i>0 or gap>1.)
		last_error=gap
		worst_gun=maxf(worst_gun,absf(angle_difference(driver.turret_yaw,gun)))
	mouse(MOUSE_BUTTON_LEFT,false)
	print("ORBIT return residual deg=",rad_to_deg(last_error)," barrel deg=",rad_to_deg(worst_gun))
	verify(returning and last_error<.001 and not driver.orbit and driver.cam_pitch==before_orbit,"return smoothly to pre-glance bearing and elevation")
	verify(worst_gun<.05 and rounds==GameData.gun_ammo and absf(angle_difference(driver.yaw,bend))<.017,"no glance-induced gun sweep, queued shot or course change")
	key(KEY_X)
	await frames(6)
	verify(absf(angle_difference(driver.camera.heading(),driver.yaw+PI))<.02 and absf(angle_difference(driver.yaw,bend))<.017,"rear view never commands a U-turn")
	key(KEY_X,false)
	key(KEY_A)
	await frames(23)
	key(KEY_A,false)
	var manual:=driver.yaw
	await frames(16)
	key(KEY_W,false)
	verify(manual>bend+.2 and absf(angle_difference(driver.yaw,manual))<.01,"steering takes priority and releasing it does not undo the bend")
	park_for_heading(start,.0,PI*.72)
	tap(KEY_ESCAPE)
	for i in 3:tap(KEY_DOWN)
	tap(KEY_ENTER)
	for i in 5:tap(KEY_DOWN)
	tap(KEY_LEFT)
	tap(KEY_DOWN)
	tap(KEY_DOWN)
	tap(KEY_RIGHT)
	await frames(3)
	verify(GameData.prefs.values.view_drive==0 and GameData.prefs.values.vertical==35,"independent travel direction and pitch settings")
	if graphics:await shot("driving_settings")
	tap(KEY_ESCAPE)
	tap(KEY_ESCAPE)
	await frames(4)
	var saved=load("res://scripts/preferences.gd").new()
	saved.read(Journey.folder)
	verify(saved.values.view_drive==0 and saved.values.vertical==35,"driving preferences persist")
	key(KEY_W)
	await frames(26)
	key(KEY_W,false)
	verify(absf(driver.yaw)<.001 and driver.speed>1.,"hull-relative controls remain selectable")
	clear_test_slots()
	print("HEADING failures=",failures)
	game.close_game(1 if failures else 0)

func switch_mouse_mode(direct:bool)->void:
	var menu=game.pause_menu
	tap(KEY_ESCAPE)
	for i in 3:tap(KEY_DOWN)
	tap(KEY_ENTER)
	verify(menu.mode=="settings" and menu.rows[0][0]=="direct_look","mouse mode reachable from pause")
	if bool(GameData.prefs.values.direct_look)!=direct:tap(KEY_RIGHT)
	await frames(3)
	verify(bool(GameData.prefs.values.direct_look)==direct and Input.mouse_mode==Input.MOUSE_MODE_VISIBLE,"menu pointer stays free while choosing a mode")
	tap(KEY_ESCAPE)
	tap(KEY_ESCAPE)
	await frames(2)
	verify(not get_tree().paused and Input.mouse_mode==(Input.MOUSE_MODE_CAPTURED if direct else Input.MOUSE_MODE_VISIBLE),"apply pointer mode on resume")

func mouse_look_check()->void:
	process_mode=Node.PROCESS_MODE_ALWAYS
	await frames(36)
	verify(GameData.prefs.values.direct_look==1 and Input.mouse_mode==Input.MOUSE_MODE_CAPTURED,"new journeys start with captured direct look")
	await switch_mouse_mode(false)
	var rounds:=GameData.gun_ammo
	var start:=Vector2(driver.cam_yaw,driver.cam_pitch)
	var heading:=driver.yaw
	var pivot:=driver.camera.heading()
	for i in 9:pan(Vector2(120.,-57.))
	await frames(4)
	verify(Input.mouse_mode==Input.MOUSE_MODE_VISIBLE and Vector2(driver.cam_yaw,driver.cam_pitch)==start and is_equal_approx(driver.camera.heading(),pivot),"passive motion never takes the tank camera")
	mouse(MOUSE_BUTTON_LEFT,true)
	pan(Vector2(100,31))
	await frames(4)
	var turned:=Vector2(driver.cam_yaw,driver.cam_pitch)
	print("DRAG start=",start," end=",turned," heading=",driver.camera.heading())
	verify(Input.mouse_mode==Input.MOUSE_MODE_CAPTURED and (start-turned).distance_to(Vector2(.094,.011656))<.0001,"a held drag rotates at the lower gain")
	verify(is_equal_approx(driver.yaw,heading) and driver.zoom<.001 and GameData.gun_ammo==rounds,"inspection leaves the hull still without zoom or fire")
	mouse(MOUSE_BUTTON_LEFT,false)
	pan(Vector2(-760.,98.))
	await frames(8)
	verify(Input.mouse_mode==Input.MOUSE_MODE_VISIBLE and Vector2(driver.cam_yaw,driver.cam_pitch)==turned,"release stops rotation on the same event")
	mouse(MOUSE_BUTTON_LEFT,true)
	mouse(MOUSE_BUTTON_RIGHT,true)
	await frames(17)
	verify(driver.zoom>.9 and GameData.gun_ammo==rounds,"adding aim to a drag cannot turn it into a shot")
	mouse(MOUSE_BUTTON_LEFT,false)
	mouse(MOUSE_BUTTON_RIGHT,false)
	await frames(24)
	mouse(MOUSE_BUTTON_RIGHT,true)
	pan(Vector2(65,-2))
	await frames(24)
	verify(driver.cam_yaw<turned.x-.04 and driver.zoom>.97,"right drag controls the sight")
	mouse(MOUSE_BUTTON_LEFT,true)
	await frames(3)
	mouse(MOUSE_BUTTON_RIGHT,false)
	pan(Vector2(304.,11.))
	verify(not GameData.pad.fire() and not GameData.pad.mouse_look() and GameData.gun_ammo==rounds-1,"release aim first silences the trigger")
	mouse(MOUSE_BUTTON_LEFT,false)
	var heading_after:=driver.cam_yaw
	mouse(MOUSE_BUTTON_LEFT,true)
	tap(KEY_N)
	await frames(4)
	verify(game.hud.field_map.visible and Input.mouse_mode==Input.MOUSE_MODE_VISIBLE,"map cancels an active drag")
	tap(KEY_N)
	pan(Vector2(475.,90.))
	mouse(MOUSE_BUTTON_LEFT,false)
	verify(not game.hud.modal_open and driver.cam_yaw==heading_after,"closing a map cannot revive the drag")
	key(KEY_J)
	verify(GameData.pad.fire(),"keyboard fire is live outside menus")
	tap(KEY_N)
	tap(KEY_N)
	verify(not GameData.pad.fire(),"a held key cannot discharge after closing a map")
	key(KEY_J,false)
	mouse(MOUSE_BUTTON_RIGHT,true)
	tap(KEY_ESCAPE)
	await frames(3)
	tap(KEY_ESCAPE)
	pan(Vector2(132.,.0))
	await frames(6)
	verify(not GameData.pad.aim() and driver.cam_yaw==heading_after and Input.mouse_mode==Input.MOUSE_MODE_VISIBLE,"pause forgets held aim until the next press")
	mouse(MOUSE_BUTTON_RIGHT,false)
	tap(KEY_H)
	pan(Vector2(110.,-25.))
	verify(driver.cam_yaw==heading_after,"no passive turn inside the cupola")
	tap(KEY_H)
	tap(KEY_V)
	pan(Vector2(111.,-31.))
	verify(driver.cam_yaw==heading_after,"no passive turn through the gun sight")
	tap(KEY_V)
	# Let the lens return to full width before checking the unzoomed gain.
	await frames(42)
	await switch_mouse_mode(true)
	verify(driver.zoom<.0001 and driver.cam_yaw==heading_after,"full view restored at the last heading")
	pan(Vector2(100.,.0))
	await frames(9)
	verify(absf(driver.cam_yaw-heading_after+.094)<.0001,"continuous mode uses the same controlled gain")
	tap(KEY_F1)
	await frames(4)
	verify(Input.mouse_mode==Input.MOUSE_MODE_VISIBLE,"manual unlocks the pointer in continuous mode")
	await click_at(game.hud.guide._origin()+game.hud.guide.EXIT.get_center())
	verify(Input.mouse_mode==Input.MOUSE_MODE_CAPTURED and GameData.gun_ammo==rounds-1,"manual returns to continuous mode without firing")
	tap(KEY_ESCAPE)
	for i in 3:tap(KEY_DOWN)
	tap(KEY_ENTER)
	await frames(3)
	await shot("mouse_settings")
	tap(KEY_ESCAPE)
	tap(KEY_ESCAPE)
	await switch_mouse_mode(false)
	var parked:=driver.position
	key(KEY_W)
	await frames(29)
	key(KEY_W,false)
	key(KEY_SPACE)
	await frames(17)
	key(KEY_SPACE,false)
	verify(driver.position.distance_to(parked)>.5 and Input.mouse_mode==Input.MOUSE_MODE_VISIBLE,"keyboard driving stays live with a free pointer")
	await transfer()
	await frames(14)
	verify(not GameData.in_tank and not GameData.weapon_drawn,"exit with hands free")
	var walk:=hero.cam_yaw
	pan(Vector2(-181.,55.))
	verify(walk==hero.cam_yaw,"no passive turn on foot")
	var here:=hero.position
	var forward:=Vector3(-sin(walk),.0,-cos(walk))
	key(KEY_W)
	mouse(MOUSE_BUTTON_LEFT,true)
	pan(Vector2(1125.,.0))
	await frames(31)
	mouse(MOUSE_BUTTON_LEFT,false)
	var step:=hero.position-here
	step.y=.0
	verify(absf(hero.cam_yaw-walk)>1. and not GameData.weapon_drawn and step.dot(forward)>.62 and step.normalized().dot(forward)>.98,"look across the walking direction without veering or drawing a weapon")
	var released:=hero.position
	await frames(24)
	var next:=hero.position-released
	next.y=.0
	verify(next.length()>.5 and next.normalized().dot(forward)>.98,"releasing a look does not turn a held W")
	key(KEY_W,false)
	await frames(21)
	var new_course:=Vector3(-sin(hero.cam_yaw),.0,-cos(hero.cam_yaw))
	here=hero.position
	key(KEY_W)
	await frames(23)
	key(KEY_W,false)
	step=hero.position-here
	step.y=.0
	verify(step.length()>.42 and step.normalized().dot(new_course)>.98,"new movement follows the new camera bearing")
	await frames(18)
	tap(KEY_V)
	var eye:=hero.cam_yaw
	pan(Vector2(182.,.0))
	verify(hero.first_person and hero.cam_yaw==eye,"first person respects the free pointer")
	tap(KEY_Z)
	mouse(MOUSE_BUTTON_RIGHT,true)
	pan(Vector2(-55.,.0))
	await frames(26)
	mouse(MOUSE_BUTTON_RIGHT,false)
	verify(hero.ads_t>.91 and hero.cam_yaw>eye+.035 and GameData.weapon_drawn,"press to raise and steer a weapon on foot")
	tap(KEY_G)
	tap(KEY_V)
	await beside(game.bike,1.574,-.419,-.564,"before_ride")
	tap(KEY_E)
	await frames(60)
	var road:=hero.cam_yaw
	pan(Vector2(322.,20.))
	verify(game.bike.occupied and road==hero.cam_yaw,"passive motion does not steer the motorcycle camera")
	mouse(MOUSE_BUTTON_LEFT,true)
	pan(Vector2(96.,-35.))
	mouse(MOUSE_BUTTON_LEFT,false)
	var ride:=hero.cam_yaw
	pan(Vector2(271.,.0))
	verify(absf(road-ride-96.*.00094)<.0002 and ride==hero.cam_yaw,"bike drag and release use the same gain")
	await shot("rider_look")
	print("MOUSELOOK failures=",failures)
	game.close_game(1 if failures else 0)

func trigger_check()->void:
	await frames(56)
	verify(Input.mouse_mode==Input.MOUSE_MODE_CAPTURED and GameData.prefs.values.direct_look==1,"direct fire is ready without visiting settings")
	var rounds:=GameData.gun_ammo
	var count:=driver.secondary_shot
	# Both edges occur before the next physics tick.
	mouse(MOUSE_BUTTON_LEFT,true)
	mouse(MOUSE_BUTTON_LEFT,false)
	tap(KEY_Q)
	await frames(5)
	verify(GameData.gun_ammo==rounds-1 and driver.secondary_shot==count+1,"sub-frame primary and coaxial taps")
	tap(KEY_J)
	await frames(20)
	verify(GameData.pad.queued.is_empty(),"no late discharge from an early tap")
	for i in 220:
		if driver.cd_main<=.067:break
		await frames(1)
	verify(GameData.gun_ammo==rounds-1 and driver.cd_main>.0,"awaiting the sear")
	tap(KEY_J)
	await frames(9)
	verify(GameData.gun_ammo==rounds-2 and GameData.pad.queued.is_empty(),"one shot as the breech closes")
	key(KEY_W)
	await frames(36)
	key(KEY_W,false)
	key(KEY_S)
	await frames(4)
	verify(driver.speed>1.1 and driver.hull.braking,"opposite input lights the brake lamps")
	await frames(22)
	verify(driver.speed<-.27 and not driver.hull.braking,"lamps release once reversing")
	key(KEY_S,false)
	key(KEY_SPACE)
	await frames(23)
	key(KEY_SPACE,false)
	await transfer()
	hero.activate_at(Vector3(-126.,0.,20.),.094)
	await frames(15)
	var loaded:=GameData.hand_ammo
	mouse(MOUSE_BUTTON_LEFT,true)
	mouse(MOUSE_BUTTON_LEFT,false)
	await frames(18)
	verify(GameData.weapon_drawn and GameData.hand_ammo==loaded-1,"draw and fire on a single tap")
	await frames(26)
	axis(JOY_AXIS_TRIGGER_RIGHT,.977)
	axis(JOY_AXIS_TRIGGER_RIGHT,.017)
	await frames(4)
	verify(GameData.hand_ammo==loaded-2,"brief trigger pull survives the release event")
	mouse(MOUSE_BUTTON_LEFT,true)
	mouse(MOUSE_BUTTON_LEFT,false)
	tap(KEY_N)
	await frames(18)
	verify(game.hud.field_map.visible and GameData.pad.queued.is_empty(),"map cancels pending fire")
	tap(KEY_N)
	await frames(26)
	verify(not game.hud.modal_open and GameData.hand_ammo==loaded-2,"no shot on returning to the street")
	tap(KEY_G)
	await frames(14)
	axis(JOY_AXIS_TRIGGER_RIGHT,.996)
	tap(KEY_G)
	await frames(17)
	axis(JOY_AXIS_TRIGGER_RIGHT,.0)
	await frames(9)
	verify(GameData.pad.queued.is_empty(),"no retained trigger after switching input devices")
	print("QUICKSHOT failures=",failures)
	game.close_game(1 if failures else 0)


func traction_check()->void:
	await frames(36)
	var air=game.world.air
	var stopping:=[]
	var road:=GameData.roads[0]
	# Use the straight west of camp. The eastbound patrol can ram a
	# braking tank on the next stretch and invalidate the distance.
	var start:=road[3].lerp(road[4],.129)
	var direction:=road[3].direction_to(road[4])
	var test_speed:=80./3.6
	for lap in 3:
		var weather:=0 if lap==0 else 4
		GameData.weather_index=weather
		game.world.apply_atmosphere(11.25,weather)
		GameData.boost=GameData.boost_max
		driver.position=Vector3(start.x,game.world.height_at(start.x,start.y)+.045,start.y)
		driver.yaw=atan2(-direction.x,-direction.y)
		driver.rotation.y=driver.yaw
		driver.cam_yaw=driver.yaw
		driver.cam_pitch=-.139
		driver.active_cam=false
		driver.park_tracks()
		await frames(48)
		var grip:float=driver.tread.grip
		key(KEY_W)
		key(KEY_SHIFT)
		var clear_lane:=true
		var rain_samples:=0
		var drift:=.0
		var wind:=.0
		for i in 194:
			await frames(1)
			if lap>0 and driver.speed>13.4 and air.rain.visible:
				rain_samples+=1
				drift=maxf(drift,air.rain.global_position.distance_to(driver.camera.global_position))
				wind=maxf(wind,air.observer.dot(-driver.basis.z))
			clear_lane=clear_lane and not driver.is_on_wall() and not driver.auto_brake
			if driver.speed>=test_speed:break
		verify(driver.speed>=test_speed and driver.speed<test_speed+.25,"attain 80 km/h on the through road")
		if lap>0:
			print("RAIN ",rain_samples," frames, camera offset ",drift," observer ",wind)
			verify(rain_samples>23 and drift<4.6 and wind>16.,"rain field follows the moving driver")
		if lap==0:
			var angle:=driver.cam_yaw
			pan(Vector2(37.,.0))
			await frames(7)
			verify(driver.camera.fov>GameData.prefs.values.drive_fov+3. and absf(angle-driver.cam_yaw-37.*.00235*DriverPad.MOUSE_GAIN)<.0001,"unchanged mouse angle at speed with expanded field of view")
			pan(Vector2(-37.,.0))
			await frames(7)
		if lap==2:
			key(KEY_A)
			await frames(21)
			verify(driver.lateral_speed>.56 and driver.lateral_speed<2.6,"carry momentum through a turn")
			key(KEY_A,false)
		key(KEY_SHIFT,false)
		key(KEY_W,false)
		var initial:=driver.position
		var speed:=driver.speed
		key(KEY_SPACE)
		for i in 132:
			await frames(1)
			clear_lane=clear_lane and not driver.is_on_wall() and not driver.auto_brake
			if i==8:await shot(["hard_stop","wet_stop","wet_turn"][lap])
			if absf(driver.speed)<.01:break
		key(KEY_SPACE,false)
		await frames(9)
		var gap:=driver.position.distance_to(initial)
		if lap<2:
			verify(clear_lane,"unassisted straight braking without a vehicle or barrier collision")
			stopping.append(gap/maxf(1.,speed*speed))
		print("TRACTION surface=",driver.tread.surface," grip=",grip," speed=",speed," distance=",gap)
		verify(absf(driver.speed)+absf(driver.lateral_speed)<.03 and gap>7.,"brake and regain grip")
	verify(stopping[1]>stopping[0]*1.058 and stopping[1]<stopping[0]*1.34,"longer controlled stop on wet pavement")
	# Reverse from a complete stop on the sloping bank. A downward
	# ground bias used to cancel the first powered tick indefinitely.
	var bank:=Vector2(-120.243,-25.446)
	driver.position=Vector3(bank.x,game.world.height_at(bank.x,bank.y)+.82,bank.y)
	driver.velocity=Vector3.ZERO
	driver.yaw=.0
	driver.cam_yaw=.0
	driver.rotation.y=.0
	driver.park_tracks()
	await frames(41)
	var rest:=driver.position
	await frames(14)
	verify(driver.is_on_floor() and driver.position.distance_to(rest)<.017 and driver.hull.basis.z.y>.16,"hold the tank still on the sloping shore")
	key(KEY_S)
	await frames(46)
	key(KEY_S,false)
	print("BACK UP grade=",driver.hull.basis.z.y," distance=",driver.position.z-rest.z," speed=",driver.speed)
	verify(driver.speed< -2. and driver.position.z-rest.z>1. and driver.position.y>rest.y+.116,"reverse uphill from a standstill")
	key(KEY_SPACE)
	await frames(27)
	key(KEY_SPACE,false)
	await yard_impacts()
	print("TRACTION failures=",failures)
	game.close_game(1 if failures else 0)


func yard_impacts()->void:
	# Both vehicles approach the closed rear wall of the garage under power.
	# A hard stop rocks the chassis once. Holding the throttle does not
	# replay the impact, and reversing away remains possible.
	var bay:Node3D=game.world.get_node("LadoTown/garage")
	var original:=driver.position
	var bike:Courier=game.bike
	for actor:CharacterBody3D in [driver,bike]:
		actor.position=bay.to_global(Vector3(.0,.149,9.22))
		actor.rotation.y=bay.global_rotation.y
		actor.velocity=Vector3.ZERO
		var jolt=driver.impact if actor==driver else bike.impact
		if actor==driver:
			driver.yaw=driver.rotation.y
			driver.cam_yaw=driver.yaw
			driver.park_tracks()
		else:
			GameData.in_tank=false
			driver.position=original
			driver.park_tracks()
			hero.activate_at(bike.position,bike.rotation.y,true)
			hero.camera.current=true
			bike.mount(true)
		await frames(31)
		# Full-power shunt. Unboosted cruising is exercised separately.
		key(KEY_W)
		key(KEY_SHIFT)
		var impact_speed:=.0
		var peak:=.0
		var last_tick:=-1
		for i in 195:
			await frames(1)
			impact_speed=maxf(impact_speed,actor.speed)
			peak=maxf(peak,-jolt.tilt.x)
			if jolt.tilt.x<-.014 and last_tick<0:
				last_tick=i
				await shot("fork_reaction" if actor==bike else "hull_reaction")
		key(KEY_W,false)
		key(KEY_SHIFT,false)
		var stopped:=bay.to_local(actor.position)
		print("SHUNT ",actor.name," approach=",impact_speed," hit_frame=",last_tick," angle=",peak," rest=",stopped," indicated=",actor.speed)
		verify(last_tick>48 and peak>.018 and peak<.104 and absf(jolt.tilt.x)<.001,"one damped impact on the back wall")
		verify(stopped.z<.0 and stopped.z> -6.5 and actor.get_real_velocity().length()<.3 and absf(actor.speed)<.3,"speedometer settles while blocked by the garage wall")
		key(KEY_S)
		await frames(62)
		key(KEY_S,false)
		verify(bay.to_local(actor.position).z-stopped.z>1. and jolt.tilt.is_zero_approx(),"reverse clear without bouncing or playing the impact again")


func guide_check()->void:
	await frames(43)
	var guide=game.hud.guide
	var start:=driver.position
	var light:bool=driver.hull.lights[0].visible
	var day:=GameData.time_of_day
	var rain:=GameData.weather_index
	var chase:=driver.cam_dist
	var optics:=driver.sight_fov
	scroll(Vector2(4.,-.19))
	verify(driver.cam_dist==chase,"horizontal trackpad movement leaves the chase camera alone")
	for i in 4:scroll(Vector2(0,-.25))
	await frames(4)
	print("LENS chase=",chase," adjusted=",driver.cam_dist," camera=",driver.camera.position.z)
	verify(is_equal_approx(driver.cam_dist,chase-.8) and driver.camera.position.z<chase-.6,"fractional scroll moves the live chase lens one wheel step")
	scroll(Vector2(0,1.))
	tap(KEY_V)
	pinch(1.21)
	print("LENS scope=",optics," pinched=",driver.sight_fov)
	verify(driver.sight_fov<optics-2. and is_equal_approx(driver.cam_dist,chase),"pinch changes the gun sight without moving the chase lens")
	pinch(1./1.21)
	tap(KEY_V)
	print("LENS inverse=",driver.sight_fov)
	verify(is_equal_approx(driver.sight_fov,optics),"inverse pinch restores sight magnification")
	tap(KEY_N)
	pinch(1.32)
	scroll(Vector2(.0,-1.3))
	verify(game.hud.field_map.visible and is_equal_approx(driver.cam_dist,chase),"map gestures cannot zoom the tank")
	tap(KEY_N)
	tap(KEY_ESCAPE)
	pinch(1.42)
	verify(game.pause_menu.visible and is_equal_approx(driver.cam_dist,chase),"paused gestures cannot move the lens")
	tap(KEY_ESCAPE)
	tap(KEY_F1)
	await frames(6)
	verify(guide.visible and guide.page==0 and game.hud.modal_open,"tank chapter")
	var fits:=true
	for book in [guide.BINDINGS,guide.PAD_BINDINGS]:
		for chapter in book:
			for i in chapter.size():
				var bounds:Rect2=guide.index_row(i,chapter.size())
				fits=fits and bounds.position.y>=178. and bounds.size.y>=42. and bounds.end.y<=716.
				for j in 2:
					var key_width:float=guide.face.get_string_size(chapter[i][j*2],HORIZONTAL_ALIGNMENT_LEFT,-1,17).x
					var legend:=ThemeDB.fallback_font.get_string_size(chapter[i][j*2+1],HORIZONTAL_ALIGNMENT_LEFT,-1,20)
					fits=fits and key_width<=106. and legend.x<=(183. if j else 213.)
	verify(fits,"all ten control tables fit between the fold, caption and footer")
	await shot("driving_manual")
	tap(KEY_2)
	tap(KEY_D)
	await frames(5)
	verify(guide.page==2 and GameData.time_of_day==day,"browse chapters without changing time")
	await shot("rider_manual")
	key(KEY_W)
	tap(KEY_L)
	tap(KEY_1)
	await frames(11)
	key(KEY_W,false)
	verify(start.distance_to(driver.position)<.05 and GameData.weather_index==rain and light==driver.hull.lights[0].visible,"driving and weather input stay blocked")
	tap(KEY_LEFT)
	verify(guide.page==4,"turn past first page")
	await shot("last_page")
	await click_at(guide._origin()+guide._tab(3).get_center())
	verify(guide.page==3,"select route chapter")
	await shot("road_notes")
	await click_at(guide._origin()+guide.EXIT.get_center())
	verify(not game.hud.modal_open and Input.mouse_mode==Input.MOUSE_MODE_CAPTURED,"return to controls")
	await transfer()
	var boots:=hero.cam_dist
	pinch(1.21)
	verify(hero.cam_dist<boots-.25 and is_equal_approx(driver.cam_dist,chase),"foot pinch affects the pedestrian camera only")
	pinch(1./1.21)
	tap(KEY_V)
	scroll(Vector2(0,-2.))
	verify(hero.first_person and is_equal_approx(hero.cam_dist,boots),"first-person scroll preserves walking distance")
	tap(KEY_V)
	tap(KEY_F1)
	await frames(5)
	verify(guide.visible and guide.page==1,"walking chapter")
	await shot("field_notes")
	var position_before:Vector3=hero.position
	var yaw_before:float=hero.cam_yaw
	var armed_before:=GameData.weapon_drawn
	tap(KEY_ENTER)
	await frames(24)
	verify(guide.model!=null,"open the live character from the guide")
	if guide.model:
		var preview=guide.model
		verify(preview.actor!=hero and preview.find_world_3d()!=hero.get_world_3d(),"display has its own stage")
		await shot("hunter_view")
		var initial:float=preview.angle
		tap(KEY_W)
		tap(KEY_A)
		await frames(28)
		verify(preview.mood==0 and preview.actor.pose.face.get_blend_shape_value(preview.actor.pose.shapes.Knit)>.86,"preview stern expression")
		verify(absf(angle_difference(preview.subject.rotation.y,initial))>.45,"turn the head without changing chapters")
		await shot("hunter_stern")
		await click_at(guide._origin()+guide._choice(4).get_center())
		tap(KEY_D)
		tap(KEY_D)
		await frames(28)
		verify(preview.mood==2 and preview.actor.pose.face.get_blend_shape_value(preview.actor.pose.shapes.Smile)>.58,"select a smile by mouse")
		await shot("hunter_smile")
		tap(KEY_SPACE)
		for i in 6:tap(KEY_D)
		await frames(32)
		verify(preview.framing>.95 and guide.page==1,"full figure and reverse angle on the same page")
		await shot("hunter_coat")
		pinch(1.56)
		verify(preview.distance<.7 and is_equal_approx(hero.cam_dist,boots),"pinch affects the portrait only")
		var centre:Vector2=guide._origin()+guide.PORTRAIT.get_center()
		var angle_before:float=preview.angle
		var old_distance:float=preview.distance
		var shift:=Vector2(93.,27.)
		pointer_event(centre,MOUSE_BUTTON_LEFT,true)
		var motion:=InputEventMouseMotion.new()
		motion.device=TEST_MOUSE
		motion.position=get_viewport().get_final_transform()*(centre+shift)
		motion.global_position=motion.position
		motion.relative=get_viewport().get_final_transform().basis_xform(shift)
		motion.button_mask=MOUSE_BUTTON_MASK_LEFT
		Input.parse_input_event(motion)
		Input.flush_buffered_events()
		pointer_event(centre+shift,MOUSE_BUTTON_LEFT,false)
		pointer_event(centre,MOUSE_BUTTON_WHEEL_UP,true)
		await frames(6)
		verify(absf(angle_difference(angle_before,preview.angle))>.42 and preview.elevation>.05,"drag the model across and up")
		verify(preview.distance<old_distance and guide.page==1,"wheel zoom in the live portrait")
		tap(KEY_ESCAPE)
		await frames(3)
		verify(not is_instance_valid(preview) and guide.visible,"free the live model on returning to the manual")
		await click_at(guide._origin()+guide.PLATE.get_center())
		verify(guide.model!=null,"reopen the character with the pointer")
		tap(KEY_3)
		await frames(2)
		verify(not guide.model and guide.page==2,"changing chapters releases the preview")
		tap(KEY_2)
	verify(position_before.is_equal_approx(hero.position) and hero.cam_yaw==yaw_before and GameData.weapon_drawn==armed_before,"manual leaves weapon and outdoor camera intact")
	tap(KEY_F1)
	await frames(4)
	await beside(game.bike,1.574,-.419,-.564,"ready_to_ride")
	tap(KEY_E)
	await frames(60)
	var rider:float=game.bike.camera_distance
	scroll(Vector2(.0,-.5))
	verify(game.bike.camera_distance<rider-.17 and is_equal_approx(hero.cam_dist,boots),"motorcycle scroll leaves walking distance intact")
	scroll(Vector2(.0,.5))
	verify(is_equal_approx(game.bike.camera_distance,rider),"rider can recover the same framing")
	tap(KEY_F1)
	await frames(5)
	verify(game.bike.occupied and guide.visible and guide.page==2,"motorcycle chapter")
	tap(KEY_ESCAPE)
	await frames(5)
	verify(not game.hud.modal_open and not get_tree().paused,"resume without pausing")
	print("GUIDE failures=",failures)
	game.close_game(1 if failures else 0)


func arsenal_check()->void:
	await frames(42)
	tap(KEY_TAB)
	await frames(17)
	var shelf=game.hud.arsenal
	verify(shelf.visible and shelf.stage.id==GameData.equipped.gun,"tank catalogue focus")
	await shot("kit_book")
	tap(KEY_END)
	await frames(7)
	await shot("sidearm")
	tap(KEY_ESCAPE)
	await frames(5)
	await transfer()
	await open_store("shop_tank")
	await frames(9)
	await shot("cannons")
	var bill:=GameData.gold
	await select_weapon("swarm")
	await shot("magazines")
	var at:Vector2=shelf._origin()+shelf.VIEW.get_center()
	pointer_event(at,MOUSE_BUTTON_RIGHT,true)
	await frames(5)
	verify(shelf.stage.id==GameData.equipped.se and shelf.compare,"hold to see installed rack")
	await shot("old_rack")
	key(KEY_SHIFT)
	pointer_event(at,MOUSE_BUTTON_RIGHT,false)
	await frames(3)
	verify(shelf.compare,"Shift keeps comparison after mouse up")
	key(KEY_SHIFT,false)
	await frames(3)
	verify(not shelf.compare,"release comparison")
	var initial:float=shelf.stage.yaw
	pointer_event(at,MOUSE_BUTTON_LEFT,true)
	var turn:=InputEventMouseMotion.new()
	turn.position=get_viewport().get_final_transform()*(at+Vector2(79,32))
	turn.relative=Vector2(79,32)
	turn.device=TEST_MOUSE
	turn.button_mask=MOUSE_BUTTON_MASK_LEFT
	Input.parse_input_event(turn)
	Input.flush_buffered_events()
	pointer_event(at+Vector2(79,32),MOUSE_BUTTON_LEFT,false)
	pointer_event(at,MOUSE_BUTTON_WHEEL_UP,true)
	pointer_event(at,MOUSE_BUTTON_WHEEL_UP,false)
	await frames(8)
	verify(not shelf.compare and shelf.stage.id=="swarm" and absf(shelf.stage.yaw-initial)>.2 and shelf.stage.zoom>1.,"drag and wheel change only the inspection camera")
	var before_pinch:float=shelf.stage.zoom
	var outside:=hero.cam_dist
	pinch(1.2,at)
	print("LENS rack=",before_pinch," after=",shelf.stage.zoom," position=",at," actual=",get_viewport().get_final_transform()*at," distance=",outside," now=",hero.cam_dist)
	verify(is_equal_approx(shelf.stage.zoom,before_pinch*1.2) and outside==hero.cam_dist,"pinching the display magnifies the model alone")
	pinch(1./1.2,at)
	verify(is_equal_approx(shelf.stage.zoom,before_pinch),"reverse inspection pinch restores the rack")
	await shot("rack_details")
	tap(KEY_R)
	tap(KEY_ENTER)
	await frames(5)
	verify(GameData.gold==bill and shelf.visible and not GameData.inventory.se.has("swarm") and is_equal_approx(shelf.stage.zoom,1.),"reject unaffordable weapon and centre view")
	tap(KEY_HOME)
	await frames(4)
	tap(KEY_ENTER)
	await frames(5)
	verify(GameData.gold==bill-GameData.GUNS.g105.price and GameData.equipped.gun=="g105" and not game.hud.modal_open,"buy selected cannon once")
	GameData.gold=6800
	await open_store("shop_wpn")
	await select_weapon("rifle")
	await shot("rifle_store")
	await select_weapon("rail_p")
	await shot("capacitor")
	tap(KEY_ESCAPE)
	for kind:String in GameData.CATALOG:
		for id:String in GameData.CATALOG[kind]:
			GameData.acquire(kind,id)
	tap(KEY_TAB)
	await frames(5)
	for index in shelf.stock.size():
		var id:String=shelf.stock[index][1]
		await select_weapon(id)
		verify(shelf.stage.object.get_child(0).get_child_count()>0,"preview geometry "+id)
		if id not in ["revolver","rail_p","rifle"]:await shot("inspect_"+id)
	tap(KEY_END)
	await frames(7)
	await shot("depot_list")
	tap(KEY_TAB)
	await frames(3)
	verify(not shelf.visible and not game.hud.modal_open and shelf.stage.object==null and Input.mouse_mode==Input.MOUSE_MODE_CAPTURED,"return sight to player")
	print("ARSENAL failures=",failures)
	game.close_game(1 if failures else 0)

func click_button(identifier:String) -> void:
	await frames(3)
	if game.hud.arsenal.visible:
		var shelf=game.hud.arsenal
		await select_weapon(identifier)
		await click_at(shelf._origin()+shelf.APPLY.get_center())
		return
	var desk=game.hud.counter
	var index:int=desk.rows.find(identifier)
	verify(index>=0,"counter item "+identifier)
	if index>=0:await click_at(desk.origin()+desk.rect(index).get_center())

func open_store(address:String)->void:
	var building:=game.world.get_node("LadoTown/"+address) as Node3D
	hero.activate_at(building.to_global(Vector3(0,0,1.24)),building.global_rotation.y)
	await frames(11)
	tap(KEY_E)
	await frames(4)
	verify(game.hud.modal_open,"enter "+address)

func equipment()->void:
	await frames(59)
	await transfer()
	await frames(24)
	verify(not GameData.in_tank and hero.camera.current,"begin foot check")
	await shot("traveller")
	hero.cam_yaw+=PI-.23
	hero.cam_pitch=-.157
	await frames(36)
	await shot("pilot")
	hero.activate_at(Vector3(-128,0,21),.056)
	await frames(21)
	var start:=hero.position
	key(KEY_SHIFT)
	key(KEY_W)
	await frames(23)
	verify(hero.speed>6. and hero.position.distance_to(start)>1.59,"sprint")
	await shot("jog")
	var before:=hero.position.y
	tap(KEY_SPACE)
	await frames(16)
	verify(hero.position.y>before+.518 and not hero.is_on_floor(),"leave ground")
	await shot("jump")
	key(KEY_W,false)
	key(KEY_SHIFT,false)
	await frames(45)
	verify(hero.is_on_floor(),"land")
	key(KEY_CTRL)
	await frames(29)
	verify(hero.crouch>.96 and hero.eye_height-hero.position.y<1.162,"crouch and headroom")
	await shot("kneel")
	key(KEY_CTRL,false)
	await frames(28)
	verify(hero.crouch<.05 and hero.eye_height-hero.position.y>1.59,"stand")
	GameData.gold=20000
	GameData.gun_ammo=5
	GameData.se_ammo=1
	for id in ["g105","swarm"]:
		await open_store("shop_tank")
		var before_gold:=GameData.gold
		await click_button(id)
		verify(GameData.gold<before_gold and not game.hud.modal_open,"purchase "+id)
	GameData.gun_ammo=7
	GameData.se_ammo=2
	for id in ["g88","rocket","g105","swarm"]:
		tap(KEY_TAB)
		await click_button(id)
		verify(not game.hud.modal_open and id in GameData.equipped.values(),"equip "+id)
		if id=="rocket":verify(GameData.gun_ammo==5 and GameData.se_ammo==1,"original magazines retained")
	verify(GameData.gun_ammo==7 and GameData.se_ammo==2,"upgrade magazines retained")
	for id in ["shotgun","rifle","rail_p"]:
		await open_store("shop_wpn")
		var paid:=GameData.gold
		await click_button(id)
		verify(GameData.equipped.hand==id and GameData.gold==paid-GameData.HAND_WPNS[id].price,"purchase "+id)
	await open_store("shop_wpn")
	var cash:=GameData.gold
	await click_button("rifle")
	verify(cash==GameData.gold and game.hud.modal_open and not GameData.weapon_drawn,"owned row disabled and click safe")
	tap(KEY_F)
	tap(KEY_G)
	tap(KEY_V)
	await frames(3)
	verify(game.hud.modal_open and not GameData.weapon_drawn and not hero.first_person and not GameData.in_tank,"shop owns keyboard")
	tap(KEY_ESCAPE)
	await frames(4)
	await open_store("shop_item")
	var previous:=GameData.capsules
	var repair:=GameData.armor_packs
	await click_button("capsule")
	await click_button("armor")
	verify(GameData.capsules==previous+1 and GameData.armor_packs==repair+1 and GameData.gold==cash-175,"supply purchases")
	tap(KEY_ESCAPE)
	GameData.hero_hp-=106
	tap(KEY_3)
	tap(KEY_4)
	verify(GameData.hero_hp==GameData.hero_mhp-26 and GameData.capsules==previous and GameData.armor_packs==repair+1,"capsule consumed, armour requires vehicle")
	hero.activate_at(Vector3(-126.,0.,20.),.094)
	hero.cam_pitch=-.079
	await frames(14)
	tap(KEY_G)
	await frames(31)
	for id in ["revolver","shotgun","rifle","rail_p"]:
		tap(KEY_TAB)
		await frames(6)
		if id=="shotgun":await shot("equipment")
		await click_button(id)
		await frames(31)
		var rig=hero.weapon
		verify(rig.visible and rig.id==id and rig.gun.visible and not rig.blocked,id+" model and clear barrel")
		print("WRIST ",id," standing ",hero.pose.grip_error)
		await shot("ready_"+id)
		mouse(MOUSE_BUTTON_RIGHT,true)
		await frames(28)
		await shot("aim_"+id)
		print("WRIST ",id," aiming ",hero.pose.grip_error)
		verify(hero.ads_t>.94 and hero.pose.grip_error<.118,id+" shoulder sight and grip")
		tap(KEY_Q)
		await frames(32)
		verify(signf(hero.shoulder_blend)==signf(hero.shoulder),"change shoulder "+id)
		tap(KEY_Q)
		mouse(MOUSE_BUTTON_RIGHT,false)
		tap(KEY_V)
		await frames(27)
		await shot("carry_"+id)
		mouse(MOUSE_BUTTON_RIGHT,true)
		await frames(37)
		await shot("sight_"+id)
		var tip:Vector3=rig.to_global(Vector3(0.,rig.FIT[id].sight,rig.FIT[id].front))
		var center:=hero.camera.get_viewport().get_visible_rect().size*.5
		var error:=hero.camera.unproject_position(tip).distance_to(center)
		print("SIGHT ",id," pixels ",error)
		verify(hero.first_person and hero.close_view() and hero.model_root.visible and error<3.,id+" aligned first-person sight")
		if id in ["rifle","rail_p"]:
			var lit:Vector2=rig.gun.get_instance_shader_parameter(&"reticle")
			verify(lit.length()>.94 and (lit.x>.5)==(id=="rifle"),id+" illuminated lens")
			var copy=rig.full_size.get_node(id).get_instance_shader_parameter(&"reticle")
			verify(copy==null or copy==Vector2.ZERO,id+" no reticle in mirrors")
		var loaded:=GameData.hand_ammo
		var shots_before:int=rig.round_index
		mouse(MOUSE_BUTTON_LEFT,true)
		await frames(2)
		mouse(MOUSE_BUTTON_LEFT,false)
		# Sample cooldown at trigger release. A GPU readback can outlast a rifle cycle.
		var fired:bool=rig.cycle>0. and rig.round_index==shots_before+1 and GameData.hand_ammo==loaded-1
		await shot("blast_"+id)
		verify(fired and rig.round_index==shots_before+1 and GameData.hand_ammo==loaded-1,id+" single shot")
		mouse(MOUSE_BUTTON_RIGHT,false)
		if id=="rifle":
			await frames(14)
			key(KEY_J,true)
			await frames(26)
			key(KEY_J,false)
			verify(GameData.hand_ammo<=loaded-4,"held rifle bursts")
		tap(KEY_R)
		await frames(42)
		verify(rig.reload_left>.0 and GameData.hand_ammo<loaded,"loading "+id)
		await shot("reload_"+id)
		await frames(107)
		verify(GameData.hand_ammo==loaded and rig.reload_left==0.,"reload "+id)
		tap(KEY_V)
		await frames(18)
	var shop:=game.world.get_node("LadoTown/shop_wpn") as Node3D
	# Approach the same wall as the tank test from inside, at walking speed.
	hero.activate_at(shop.to_global(Vector3(0,0,1.24)),shop.global_rotation.y-PI*.5)
	key(KEY_W)
	await frames(128)
	key(KEY_W,false)
	mouse(MOUSE_BUTTON_RIGHT,true)
	await frames(32)
	var rounds:=GameData.hand_ammo
	mouse(MOUSE_BUTTON_LEFT,true)
	await frames(7)
	mouse(MOUSE_BUTTON_LEFT,false)
	mouse(MOUSE_BUTTON_RIGHT,false)
	await shot("cover")
	verify(hero.weapon.blocked and GameData.hand_ammo==rounds,"foot muzzle cannot fire through wall")
	print("EQUIPMENT failures=",failures)
	game.close_game(1 if failures else 0)

func motorpool()->void:
	await frames(83)
	var hull:=driver.hull
	var target:=driver.position+Vector3.UP*1.2
	var front:=target-driver.basis.z*2.438
	var side:=driver.basis.x*4.
	verify(game.combat.trace(front-side,front+side,false,target).has("player"),"round hits actual front of track outside the old sphere")
	var clear:=target+driver.basis.x*1.92
	verify(not game.combat.trace(clear-driver.basis.z*4.,clear+driver.basis.z*4.,false,target).has("player"),"round passes outside left track")
	await shot("takeoff")
	var original:=driver.turret_yaw
	key(KEY_Z)
	await frames(2)
	for sample in 8:
		pan(Vector2(1071.,-.51)/(8.*DriverPad.MOUSE_GAIN))
		await frames(1)
	await frames(38)
	verify(driver.orbit and absf(driver.turret_yaw-original)<.002 and driver.camera.heading()<-2.34,"orbit keeps turret on target")
	await shot("rover")
	driver.orbit_offset=Vector2.ZERO
	tap(KEY_L)
	await frames(4)
	verify(hull.lights[0].visible and hull.lights[1].visible,"both headlights")
	driver.cam_dist=7.72
	driver.cam_yaw=2.074
	driver.cam_pitch=-.065
	await frames(22)
	await shot("arc")
	var rounds:=GameData.gun_ammo
	mouse(MOUSE_BUTTON_LEFT,true)
	await frames(3)
	mouse(MOUSE_BUTTON_LEFT,false)
	verify(GameData.gun_ammo==rounds,"no accidental fire while inspecting")
	var previous:={}
	var mgs:=["m77","vulcan","twin"]
	var pods:=["rocket","swarm","nuke"]
	var i:=0
	for id in GameData.GUNS:
		for pair in [["gun",id],["mg",mgs[i%3]],["se",pods[i%3]]]:
			GameData.acquire(pair[0],pair[1])
			GameData.equip(pair[0],pair[1])
		verify(hull.barrel.mesh==hull.stores[id] and hull.coax.mesh==hull.stores[mgs[i%3]] and hull.launcher.mesh==hull.stores[pods[i%3]],"mounted "+id)
		var length:=absf(driver.muzzle_main.position.z)
		verify(length>3. and not previous.has(length) and absf(length+hull.barrel.mesh.get_aabb().position.z)<.021,"muzzle clears barrel "+id)
		previous[length]=true
		driver.cam_dist=8.962
		driver.cam_pitch=-.149
		driver.cam_yaw=-2.078
		await frames(22)
		await shot("rig_"+id)
		i+=1
	tap(KEY_L)
	driver.cam_yaw=.106
	driver.cam_pitch=-.074
	key(KEY_Z,false)
	await frames(38)
	tap(KEY_V)
	await frames(29)
	await shot("gunner")
	mouse(MOUSE_BUTTON_RIGHT,true)
	await frames(23)
	var fov:=driver.camera.fov
	mouse(MOUSE_BUTTON_WHEEL_UP,true)
	mouse(MOUSE_BUTTON_WHEEL_UP,false)
	await frames(9)
	verify(driver.view==TankController.View.OPTICS and driver.camera.fov<fov-2. and driver.camera.global_position.distance_to(driver.turret.global_position)<2.,"independent variable magnification")
	await shot("scope")
	mouse(MOUSE_BUTTON_RIGHT,false)
	tap(KEY_V)
	await frames(31)
	for id in GameData.GUNS:
		GameData.equip("gun",id)
		await frames(13)
		var ammo:=GameData.gun_ammo
		var point:=driver.muzzle_main.global_position
		key(KEY_J,true)
		await frames(2)
		key(KEY_J,false)
		var found:=false
		for p in game.combat.projectiles:
			if p.from_player and p.is_shell and not p.homing and p.dmg==GameData.GUNS[id].atk:
				found=p.node.global_position.distance_to(point)<GameData.GUNS[id].speed*.052 and absf(p.vel.length()-GameData.GUNS[id].speed)<.31
		verify(GameData.gun_ammo==ammo-1 and found,id+" uses live muzzle and calibrated velocity")
		await frames(8)
		verify(hull.barrel.position.z>.11,"recoil "+id)
		await frames(ceili(GameData.GUNS[id].cd*60.))
	for id in GameData.MGS:
		GameData.equip("mg",id)
		var shots:=driver.secondary_shot
		key(KEY_Q)
		await frames(25)
		key(KEY_Q,false)
		verify(driver.secondary_shot>shots+1 and (id!="vulcan" or hull.spin>21.),"automatic fire "+id)
		await frames(24)
	for id in GameData.SES:
		GameData.equip("se",id)
		var ammo:=GameData.se_ammo
		key(KEY_R)
		await frames(2)
		key(KEY_R,false)
		var count:=0
		for p in game.combat.projectiles:
			if p.homing and p.life>4.92:count+=1
		verify(GameData.se_ammo==ammo-1 and count==GameData.SES[id].cnt,"live tubes "+id)
		if id!="nuke":await frames(ceili(GameData.SES[id].cd*60.))
	key(KEY_W)
	await frames(97)
	key(KEY_W,false)
	key(KEY_SPACE)
	await frames(35)
	key(KEY_SPACE,false)
	driver.cam_yaw=driver.yaw
	driver.cam_pitch=-.425
	driver.cam_dist=12.2
	await frames(24)
	verify(driver.tread.strips.size()>=8,"independent terrain tread marks")
	await shot("treads")
	driver.cam_pitch=-.123
	driver.cam_dist=8.87
	game.world.apply_atmosphere(15.,4)
	GameData.weather_index=4
	tap(KEY_L)
	await frames(97)
	await shot("lamps")
	await transfer()
	await frames(26)
	var chest:=driver.global_position+Vector3.UP*1.125
	# Fire from the flank opposite the driver's actual exit.
	var flank:=1. if driver.to_local(hero.position).x>0. else -1.
	var a:=chest-driver.basis.x*5.*flank
	var b:=chest+driver.basis.x*5.*flank
	var blocked:Dictionary=game.combat.trace(a,b,false,b)
	verify(not GameData.in_tank and blocked.get("collider")==driver and not blocked.has("player"),"dismounted driver can hide behind hull")
	var hp:=GameData.hero_hp
	var start:=hero.global_position+Vector3.UP+hero.basis.z*1.74
	game.combat.spawn_bullet(start,-hero.basis.z*32.,3,false)
	await frames(4)
	verify(GameData.hero_hp==hp-3 and game.hud.hurt_time>1. and game.hud.incoming.dot(hero.basis.z)>.97,"damage direction follows incoming round")
	await shot("incoming")
	GameData.hero_hp=1
	game.combat.spawn_bullet(hero.global_position+Vector3.UP+Vector3.BACK*1.467,Vector3.FORWARD*47.,4,false)
	await frames(48)
	verify(GameData.hero_hp==GameData.hero_mhp and not GameData.in_tank and hero.is_on_floor() and hero.position.distance_to(driver.position)>2.1 and absf(hero.position.y-GameData.POI.lado.height)<.23,"revival returns to clear pavement")
	var restored:=PhysicsShapeQueryParameters3D.new()
	restored.shape=driver.get_child(0).shape
	restored.collision_mask=driver.collision_mask
	restored.transform=driver.global_transform.translated(Vector3.UP*.075)
	var walls:=driver.get_world_3d().direct_space_state.intersect_shape(restored,2)
	print("TOWED hull ",driver.position," operator ",hero.position," obstacles ",walls)
	verify(walls.is_empty() and Vector2(driver.position.x,driver.position.z).distance_to(GameData.POI.lado.pos)<16.,"tow truck left both tracks clear of the ore wagons")
	await shot("back_on_feet")
	await transfer()
	await frames(5)
	verify(GameData.in_tank,"remount after revival")
	await transfer()
	await frames(22)
	verify(not GameData.in_tank and hero.is_on_floor(),"safe dismount after revival")
	hero.activate_at(Vector3(-126.,0.,20.),.094)
	await frames(19)
	var level:=hero.position+Vector3.UP*1.54
	var aim:=hero.capsule.global_position
	verify(game.combat.trace(level-Vector3.RIGHT*2.,level+Vector3.RIGHT*2.,false,aim).has("player"),"standing head intersects incoming shot")
	key(KEY_CTRL)
	await frames(17)
	aim=hero.capsule.global_position
	verify(hero.crouch>.99 and not game.combat.trace(level-Vector3.RIGHT*2.,level+Vector3.RIGHT*2.,false,aim).has("player"),"crouching clears the same shot")
	verify(game.combat.trace(aim-Vector3.RIGHT*2.,aim+Vector3.RIGHT*2.,false,aim).has("player"),"crouching still exposes the torso")
	await frames(4)
	var protected_hp:=GameData.hero_hp
	game.combat.spawn_bullet(level+Vector3.BACK*1.88,Vector3.FORWARD*48.,6,false)
	await frames(5)
	verify(GameData.hero_hp==protected_hp and game.hud.pass_time>.0 and game.hud.passing.y<-.74,"near miss overhead without damage")
	await shot("low_enough")
	key(KEY_CTRL,false)
	await frames(25)
	verify(game.hud.pass_time==.0,"near miss fades away")
	print("MOTORPOOL failures=",failures)
	game.close_game(1 if failures else 0)

func sand_trial()->void:
	var combat:CombatSystem=game.combat
	var entry:Dictionary=combat.enemies.filter(func(e):return e.kind=="shark").front()
	var beast:=entry.node as CombatSystem.SandShark
	var starting_gold:=GameData.gold
	var armour:=GameData.tank_sp
	await frames(105)
	await switch_mouse_mode(true)
	await transfer()
	await frames(5)
	await open_store("bounty")
	await shot("orders")
	await click_button("shark")
	verify(not game.hud.modal_open and game.hud.field_map.goal.get("id","")=="desert" and game.hud.field_map.route.size()>1,"poster pins route to salt pan")
	hero.activate_at(driver.position+Vector3.RIGHT*3.4,driver.yaw)
	await frames(9)
	await transfer()
	await frames(6)
	verify(GameData.in_tank,"remount after selecting contract")
	verify(not beast.targetable and not beast.model.visible,"no shark in the starting forest")
	driver.position=Vector3(111.481,game.world.height_at(111.481,173.12),173.12)
	driver.cam_yaw=PI
	driver.yaw=PI
	driver.cam_pitch=-.043
	driver.active_cam=false
	var firing:=false
	var previous:=-1
	var images:={}
	var last_hp:int=entry.hp
	var closeup:=false
	var protected:=false
	for frame in 3950:
		await get_tree().physics_frame
		if not entry.alive:break
		if previous!=beast.phase:
			previous=beast.phase
			print("SALT step ",frame," pass ",beast.hunts," phase ",beast.phase," at ",beast.position," armour ",GameData.tank_sp," boss ",entry.hp)
		if beast.phase==beast.Phase.BURIED and beast.hunts==1 and not images.has("shelter"):
			images.shelter=true
			verify(GameData.tank_sp==armour,"fuel tanker intercepts first rush")
		if beast.phase==beast.Phase.WAKE:
			if not protected and beast.timer>.953:
				var head:=beast.position+Vector3.UP*.63
				var low:=combat.trace(head-Vector3.RIGHT*4.,head+Vector3.RIGHT*4.,true)
				verify(not low.has("enemy") and combat._nearest_enemy(head,16.)==null,"sand screens buried target from hits and guidance")
				protected=true
			if beast.timer>1.4 and not images.has("furrow"):images.furrow=true;await shot("furrow")
		if beast.phase==beast.Phase.BREACH:
			if not images.has("leap") and beast.timer>.661:
				images.leap=true
				await shot("leap")
			if beast.hunts==1 and not closeup and beast.timer>.174:
				mouse(MOUSE_BUTTON_RIGHT,true)
				closeup=true
		if beast.phase==beast.Phase.RUSH:
			if not images.has("snap") and beast.timer>.584:images.snap=true;await shot("snap")
			if beast.hunts==1 and beast.timer>.686:
				mouse(MOUSE_BUTTON_RIGHT,false)
		if beast.phase==beast.Phase.DIVE:
			mouse(MOUSE_BUTTON_RIGHT,false)
			if not images.has("dive") and beast.timer>.037:images.dive=true;await shot("dive")
		if entry.hp<last_hp:
			if not images.has("impact"):images.impact=true;await shot("impact")
			last_hp=entry.hp
		if beast.hunts>1:
			var target:=beast.position+Vector3.UP*1.39
			var offset:=target-driver.cam_pivot.position
			var goal_yaw:=atan2(-offset.x,-offset.z)
			var goal_pitch:=atan2(offset.y,Vector2(offset.x,offset.z).length())
			var look:=InputEventMouseMotion.new()
			look.device=TEST_MOUSE
			look.screen_relative=Vector2(clampf(-angle_difference(driver.cam_yaw,goal_yaw)/.00235,-19.,19.),clampf((driver.cam_pitch-goal_pitch)/.00235,-8.,8.))/Vector2(DriverPad.MOUSE_GAIN,DriverPad.MOUSE_GAIN*GameData.prefs.values.vertical*.01)
			Input.parse_input_event(look)
			Input.flush_buffered_events()
			if firing!=beast.targetable:
				firing=beast.targetable
				mouse(MOUSE_BUTTON_LEFT,firing)
				key(KEY_Q,firing)
				key(KEY_R,firing and GameData.se_ammo>0)
	mouse(MOUSE_BUTTON_LEFT,false)
	mouse(MOUSE_BUTTON_RIGHT,false)
	key(KEY_Q,false)
	key(KEY_R,false)
	verify(GameData.tank_sp<armour,"unopposed rush reaches stationary vehicle")
	verify(images.has("impact") and GameData.gun_ammo<GameData.GUNS.g88.ammo,"starter weapons damage the exposed machinery")
	verify(not entry.alive and GameData.flags.get("boss_shark",false),"combined fire destroys the cutter")
	verify(not GameData.flags.get("boss_cannon",false) and not GameData.inventory.gun.has("howitzer"),"pass not cleared by desert fight")
	await frames(38)
	await shot("salvage")
	verify(GameData.gold==starting_gold+GameData.ENEMIES.shark.gold,"one bounty paid even under sustained fire")
	await transfer()
	await frames(6)
	if not GameData.in_tank:
		await open_store("bounty")
		await shot("receipt")
		tap(KEY_ENTER)
		await frames(8)
		verify(not game.hud.modal_open and game.hud.field_map.goal.get("id","")=="pass","keyboard selects active commission")
	print("SAND failures=",failures)
	game.close_game(1 if failures else 0)

func evade()->void:
	await frames(157)
	var combat:CombatSystem=game.combat
	var e:Dictionary=combat.enemies.filter(func(entry):return entry.kind=="shark").front()
	var beast:=e.node as CombatSystem.SandShark
	driver.position=Vector3(131.64,game.world.height_at(131.64,181.23),181.23)
	driver.cam_yaw=PI+.046
	driver.yaw=-PI*.5
	driver.cam_pitch=-.058
	driver.active_cam=false
	var previous:=-1
	var accelerated:=false
	var crossed:=false
	var wake:=false
	var high:=false
	var photographed:=false
	var launch:=Vector3.ZERO
	var first:=Vector3.ZERO
	var start:=driver.position
	for frame in 543:
		await get_tree().physics_frame
		if beast.phase!=previous:
			previous=beast.phase
			print("EVADE step ",frame," phase ",previous," path ",beast.position," driver ",driver.position)
		if beast.phase==beast.Phase.WAKE:
			if beast.timer>.514:
				mouse(MOUSE_BUTTON_RIGHT,true)
			var delta:=beast.position-driver.cam_pivot.position
			driver.cam_yaw=atan2(-delta.x,-delta.z)
			if beast.timer>1.537 and not wake:
				wake=true
				await shot("fin")
		if beast.phase==beast.Phase.BREACH:
			if beast.timer>.571 and not accelerated:
				# Leave the sight on the shark and set off along the hull.
				# Plain W would turn the tracks into the attack lane.
				key(KEY_ALT)
				key(KEY_W)
				key(KEY_SHIFT)
				accelerated=true
			elif accelerated and Input.is_key_pressed(KEY_ALT):
				key(KEY_ALT,false)
			if beast.timer>.81 and not high:
				high=true
				launch=-beast.basis.z
				first=beast.position
				await shot("breakthrough")
		if beast.phase==beast.Phase.RUSH:
			var sight:=beast.position+Vector3.UP*1.67-driver.cam_pivot.position
			driver.cam_yaw=atan2(-sight.x,-sight.z)
			driver.cam_pitch=-.078
			if beast.timer>.172:key(KEY_SHIFT,false)
			if beast.timer>.361 and not photographed:
				photographed=true
				await shot("overtake")
				mouse(MOUSE_BUTTON_RIGHT,false)
			if beast.timer>.54:
				key(KEY_W,false)
				key(KEY_SPACE)
			if (beast.position-start).dot(launch)>1.84 and not crossed:
				crossed=true
				await shot("sidestep")
				verify(launch.dot(-beast.basis.z)>.999 and absf((beast.position-first).dot(beast.basis.x))<.08,"shark commits to attack lane")
		if beast.phase==beast.Phase.DIVE or (beast.hunts>0 and beast.phase==beast.Phase.BURIED):
			if crossed:await shot("miss")
			break
	mouse(MOUSE_BUTTON_RIGHT,false)
	for code in [KEY_ALT,KEY_SPACE,KEY_SHIFT,KEY_W]:key(code,false)
	verify(crossed and driver.position.distance_to(start)>4. and GameData.tank_sp==GameData.tank_msp,"lateral boost evades exposed charge")
	print("EVADE failures=",failures)
	game.close_game(1 if failures else 0)

func battery()->void:
	var combat:CombatSystem=game.combat
	var e:Dictionary=combat.enemies.filter(func(entry):return entry.kind=="cannon").front()
	var gunner:CombatSystem.PassTurret=e.gunner
	var station:Node3D=game.world.get_node("Landmarks/battery")
	var origin:Vector3=e.node.position
	var toward:Vector3=station.basis.z
	await frames(117)
	var approach:=origin+toward*37.75
	approach.y=game.world.height_at(approach.x,approach.z)
	driver.position=approach
	driver.yaw=station.rotation.y
	driver.cam_yaw=driver.yaw
	driver.cam_pitch=.012
	driver.active_cam=false
	var warned:=false
	var fired:={}
	var full:=GameData.tank_sp
	mouse(MOUSE_BUTTON_RIGHT,true)
	for i in 455:
		await get_tree().physics_frame
		if gunner.lock_on and not warned:
			warned=true
			await shot("lock")
		if gunner.settle[0]>.657 and not fired.has(0):
			verify(warned and gunner.settle[1]==0.,"lock precedes left recoil")
			await shot("counterfire")
			fired[0]=true
		if gunner.settle[1]>.657 and not fired.has(1):
			verify(gunner.settle[0]==0.,"right recoil after left resets")
			fired[1]=true
			await shot("other_barrel")
		if fired.size()==2 and GameData.tank_sp<full-e.cfg.atk:break
	mouse(MOUSE_BUTTON_RIGHT,false)
	verify(fired.size()==2 and GameData.tank_sp<=full-2*e.cfg.atk,"alternating barrels both hit the approach")
	# Pick the highest visible shoulder overlooking the approach. A point
	# on the road centre would not exercise elevation correction.
	var shoulder:=driver.position
	var space:PhysicsDirectSpaceState3D=game.world.get_world_3d().direct_space_state
	for z in range(-75,76,3):
		for x in range(-75,76,3):
			if Vector2(x,z).length()>80. or Vector2(x,z).length()<31.:continue
			var p:=station.to_global(Vector3(x,0,z))
			p.y=game.world.height_at(p.x,p.z)
			if p.y<shoulder.y or game.world.normal_at(p.x,p.z).y<.948:continue
			if space.intersect_ray(PhysicsRayQueryParameters3D.create(origin+Vector3.UP*4.46,p+Vector3.UP,1)):continue
			shoulder=p
	driver.position=shoulder
	var dir:=origin-shoulder
	driver.yaw=atan2(-dir.x,-dir.z)
	driver.cam_yaw=driver.yaw
	driver.cam_pitch=atan2(dir.y,Vector2(dir.x,dir.z).length())
	driver.active_cam=false
	var previous:=GameData.tank_sp
	var fired_high:=false
	for n in 427:
		await get_tree().physics_frame
		if gunner.settle.length()>.62 and gunner.guns[0].rotation.x>.062:fired_high=true
		if fired_high and GameData.tank_sp<previous:break
	await shot("hillside")
	print("HILLSIDE ",driver.position," health ",previous," -> ",GameData.tank_sp," pitch ",gunner.guns[0].rotation.x)
	verify(fired_high and driver.position.y>origin.y+2. and GameData.tank_sp<=previous-e.cfg.atk,"gun elevation tracks hillside")
	driver.position=approach
	driver.yaw=station.rotation.y
	driver.cam_yaw=driver.yaw
	driver.cam_pitch=-.017
	driver.active_cam=false
	await frames(61)
	mouse(MOUSE_BUTTON_RIGHT,true)
	await frames(24)
	mouse(MOUSE_BUTTON_LEFT,true)
	key(KEY_Q)
	key(KEY_R)
	var impact:MeshInstance3D
	var snapshots:={}
	for i in 572:
		if not e.alive:break
		await get_tree().physics_frame
		if not combat.effects.bursts.is_empty() and combat.effects.bursts[-1].at.distance_to(e.node.position)<9.:
			var plume:Dictionary=combat.effects.bursts[-1]
			if plume.age>.13 and not snapshots.has("detonation"):
				snapshots.detonation=true
				impact=plume.node
				await shot("detonation")
			elif plume.age>.421 and not snapshots.has("embers"):
				snapshots.embers=true
				await shot("embers")
	mouse(MOUSE_BUTTON_RIGHT,false)
	mouse(MOUSE_BUTTON_LEFT,false)
	key(KEY_Q,false)
	key(KEY_R,false)
	verify(not e.alive and GameData.inventory.gun.has("howitzer"),"stock vehicle disables checkpoint and recovers howitzer")
	await frames(64)
	await shot("sinking")
	await frames(88)
	verify(not is_instance_valid(e.node),"turret lift cleared")
	verify(snapshots.has("detonation") and not is_instance_valid(impact),"fireball freed after impact")
	key(KEY_W)
	for i in 384:
		await get_tree().physics_frame
		if (driver.position-origin).dot(toward)<-6.:break
	key(KEY_W,false)
	key(KEY_SPACE)
	await frames(38)
	key(KEY_SPACE,false)
	print("GATE ",driver.position," from ",approach)
	verify((driver.position-origin).dot(toward)<-4.,"drive across loading pit after battle")
	driver.cam_yaw+=PI
	await frames(26)
	await shot("crossed")
	print("BATTERY failures=",failures)
	game.close_game(1 if failures else 0)

func journey_check()->void:
	# The autoload outlives the scene. Each recovery goes through the normal
	# menu, scene reload and full reconstruction in an isolated directory.
	process_mode=PROCESS_MODE_ALWAYS
	await frames(42)
	var stage:int=Journey.get_meta("visit",0)
	var menu=game.pause_menu
	var station=game.world.terminal
	var house:Node3D=game.world.springs.weaver
	var bedroom:=Vector3(.214,3.738,-1.126)
	match stage:
		0:
			verify(Journey.testing and Journey.folder.begins_with("user://check_"),"isolated save location")
			if failures:
				game.close_game(1)
				return
			tap(KEY_ESCAPE)
			await frames(3)
			verify(get_tree().paused and menu.visible,"Esc pauses simulation")
			# A settings file written before drag mode has no direct_look key.
			var old_file:=ConfigFile.new()
			old_file.set_value("controls","tank",75)
			old_file.set_value("controls","invert",1)
			verify(old_file.save(Journey.folder+"settings.cfg")==OK,"write prior controls in the isolated save")
			var upgraded=load("res://scripts/preferences.gd").new()
			upgraded.read(Journey.folder)
			verify(upgraded.values.view_drive==1 and upgraded.values.vertical==40,"old settings get assisted steering and gentler pitch")
			verify(upgraded.values.direct_look and upgraded.values.tank==75 and upgraded.values.invert==1,"keep earlier sensitivity and inversion while defaulting to direct look")
			old_file.set_value("controls","direct_look",0)
			old_file.set_value("controls","view_drive",0)
			old_file.set_value("controls","vertical",45)
			verify(old_file.save(Journey.folder+"settings.cfg")==OK,"write existing drag mode and hull steering")
			upgraded.read(Journey.folder)
			verify(not upgraded.values.direct_look and not upgraded.values.view_drive and upgraded.values.vertical==45,"preserve existing drag, hull steering and pitch")
			await shot("break")
			for i in 3:tap(KEY_DOWN)
			tap(KEY_ENTER)
			verify(menu.rows[menu.cursor][0]=="direct_look" and GameData.prefs.values.direct_look,"new journeys default to direct look")
			tap(KEY_DOWN)
			tap(KEY_RIGHT)
			tap(KEY_DOWN)
			tap(KEY_LEFT)
			await frames(3)
			verify(menu.mode=="settings" and GameData.prefs.values.tank==95,"keyboard sensitivity")
			verify(game.world.water.resolution>.8,"high definition reflections")
			for i in 8:tap(KEY_DOWN)
			verify(menu.rows[menu.cursor][0]=="foot_fov","foot angle control available")
			tap(KEY_RIGHT)
			verify(GameData.prefs.values.foot_fov==60 and GameData.prefs.values.drive_fov==57,"foot lens independent of chase")
			tap(KEY_DOWN)
			tap(KEY_LEFT)
			await frames(2)
			verify(GameData.prefs.values.drive_fov==56 and absf(driver.camera.fov-driver.chase_fov())<.01,"chase angle preview while paused")
			await shot("preferences")
			tap(KEY_ESCAPE)
			tap(KEY_ESCAPE)
			await frames(4)
			var saved_prefs=load("res://scripts/preferences.gd").new()
			saved_prefs.read(Journey.folder)
			verify(saved_prefs.values.direct_look==1 and Input.mouse_mode==Input.MOUSE_MODE_CAPTURED,"continuous mode survives closing the settings")
			await switch_mouse_mode(false)
			saved_prefs.read(Journey.folder)
			verify(saved_prefs.values.direct_look==0,"save the return to drag mode")
			verify(not get_tree().paused and saved_prefs.values.tank==95 and saved_prefs.values.drive_fov==56 and saved_prefs.values.foot_fov==60,"settings survive closing menu")
			tap(KEY_L)
			tap(KEY_H)
			await frames(11)
			verify(game.hud.cupola.visible,"commander selected before leaving vehicle")
			mouse(MOUSE_BUTTON_WHEEL_UP,true)
			mouse(MOUSE_BUTTON_WHEEL_UP,false)
			verify(is_equal_approx(driver.sight_fov,13.8),"adjust sight before dismount")
			await transfer()
			await frames(23)
			verify(not GameData.in_tank and not game.hud.cupola.visible,"exit before saving")
			verify(absf(hero.camera.fov-60.)<.08,"foot field of view after boarding transition")
			var wagon:Node3D=game.world.get_node("Bobu/clinic/ambulance")
			hero.activate_at(wagon.to_global(Vector3(.0,.839,1.201)),wagon.global_rotation.y,true)
			await frames(8)
			tap(KEY_E)
			verify(GameData.flags.get("pharmacy",false) and GameData.capsules==7,"pick up medicine before saving")
			hero.activate_at(game.world.watch.to_global(Vector3(0,.042,.0)),game.world.watch.global_rotation.y,true)
			await frames(8)
			tap(KEY_E)
			verify(GameData.flags.get("watch",false),"tune in before saving")
			var buoy=game.world.soundings
			hero.activate_at(buoy.to_global(Vector3(-1.874,.051,2.813)),buoy.rotation.y+PI,true)
			await frames(8)
			tap(KEY_E)
			verify(GameData.flags.has("soundings"),"turn on the buoy circuit before saving")
			var solar=game.world.sunworks
			hero.activate_at(solar.to_global(Vector3(-.19,solar.CONTROL+.046,2.81)),solar.rotation.y+PI,true)
			await frames(8)
			tap(KEY_E)
			verify(GameData.flags.has("solar"),"mirror field connected before save")
			var gallery:Node3D=game.world.city.gallery
			hero.activate_at(gallery.to_global(Vector3(-10.528,.122,-2.584)),gallery.global_rotation.y,true)
			await frames(10)
			tap(KEY_E)
			await frames(31)
			verify(game.hud.studio.visible,"portrait studio open before save")
			if game.hud.studio.visible:
				tap(KEY_ENTER)
				await get_tree().create_timer(1.456).timeout
				tap(KEY_ENTER)
				verify(not game.hud.studio.visible and game.hud.studio.frame.visible,"choose a studio print")
				if game.hud.studio.visible:tap(KEY_ESCAPE)
			Journey.set_meta("studio_print",game.hud.studio.portrait)
			driver.tread.dirt=.623
			await mix_enamel()
			tap(KEY_3)
			tap(KEY_ENTER)
			await frames(4)
			verify(driver.tread.dirt<.001,"wash before repaint")
			verify(game.bike.odometer==.0 and game.bike.dial.drums==0,"parked motorcycle has not travelled")
			verify(GameData.flags.get("coat")=="dune","paint at the shop before saving")
			var plant=game.world.foundry
			hero.activate_at(plant.to_global(Vector3(.538,.193,-9.555)),plant.global_rotation.y+PI*.5,true)
			await frames(9)
			tap(KEY_E)
			await frames(8)
			verify(plant.age>.0 and GameData.flags.get("casting",false),"start casting before save")
			hero.activate_at(house.to_global(bedroom),house.rotation.y+PI,true)
			tap(KEY_V)
			tap(KEY_L)
			tap(KEY_G)
			tap(KEY_2)
			await frames(8)
			game.world.north.restore_power()
			station.blow_horn(game.hud)
			station.open_locker(game.hud)
			for enemy in game.combat.enemies:
				if enemy.kind=="cannon":
					game.combat._damage_enemy(enemy,enemy.mhp)
			verify(GameData.purchase("hand","shotgun"),"buy before saving")
			GameData.hand_ammo=3
			GameData.equip("gun","howitzer")
			driver.tread.dirt=.721
			game.bike.tread.dirt=.193
			game.bike.odometer=13018.37
			game.hud.field_map.restore_course("cinema",driver.position,hero.position)
			await frames(48)
			station.open_locker(game.hud)
			var before:=GameData.gold
			game.world.city.dispatch()
			verify(plant.age>0. and plant.age<plant.DONE,"armour still in production")
			verify(game.world.city.in_transit,"record journey while mail is moving")
			Journey.set_meta("gold",before)
			tap(KEY_F5)
			var slot:=Journey.read_slot(Journey.MANUAL)
			verify(not slot.is_empty() and slot.stats.gold==before and slot.stats.inventory.hand.shotgun==3,"manual save")
			if slot.is_empty():
				game.close_game(1)
				return
			verify(slot.view=="CUPOLA" and is_equal_approx(slot.get("sight_fov",.0),13.8),"save last vehicle view and optical setting while on foot")
			verify(slot.get("portrait","")==Journey.get_meta("studio_print") and slot.has("portrait"),"the manual record includes the contact print")
			var older:=slot.duplicate(true)
			older.portrait="incomplete plate"
			verify(not Journey._valid(older),"reject truncated photo")
			older.portrait="A".repeat(53999)+"!"
			verify(not Journey._valid(older),"reject damage even at full print length")
			older.erase("portrait")
			verify(Journey._valid(older),"existing journeys need no photo")
			older.bike.odometer=-1.
			verify(not Journey._valid(older),"reject negative mileage")
			older.bike.erase("odometer")
			older.sight_fov=0.
			verify(not Journey._valid(older),"reject invalid optical angle")
			older.erase("sight_fov")
			older.erase("view")
			older.optics=true
			verify(Journey._valid(older) and older.view=="OPTICS","previous gunner view remains readable")
			older.view="invalid"
			verify(not Journey._valid(older),"reject unknown camera name")
			verify(Journey.save(game,Journey.AUTO),"autosave written separately")
			GameData.gold=82
			tap(KEY_F5)
			var damaged:=Journey.folder+Journey.MANUAL+".json"
			var bad:=FileAccess.open(damaged,FileAccess.WRITE)
			slot.stats.weather_index=1001
			bad.store_string(JSON.stringify(slot))
			bad.close()
			var recovered:=Journey.read_slot(Journey.MANUAL)
			verify(recovered.get("recovered",false) and recovered.stats.gold==before,"bad weather data recovers previous good manual slot")
			verify(Journey.read_slot(Journey.AUTO).get("stats",{}).get("gold")==before,"automatic slot intact")
			tap(KEY_F9)
			await frames(2)
			verify(menu.mode=="load" and menu.visible and menu.rows.size()==3,"F9 offers two slots and back")
			if menu.rows.size()==3 and menu.mode=="load":
				var manual:Array=menu.rows[menu.cursor]
				verify(manual[5] is Texture2D,"manual preview includes the sitter's photograph")
				verify(manual[0]==Journey.MANUAL and manual[3].get("recovered",false) and manual[3].stats.gold==before and manual[4] is Texture2D,"manual preview uses backup stats and its area photo")
				tap(KEY_DOWN)
				await frames(2)
				var automatic:Array=menu.rows[menu.cursor]
				verify(automatic[0]==Journey.AUTO and not automatic[3].has("recovered") and automatic[3].stats.gold==before and automatic[4] is Texture2D,"select the intact automatic record")
				tap(KEY_UP)
				await frames(2)
			await shot("logbook")
			if not failures:
				Journey.set_meta("visit",1)
				tap(KEY_ENTER)
				return
		1:
			verify(not GameData.in_tank and hero.camera.current and hero.torch.visible and GameData.weapon_drawn,"restore foot controls")
			verify(hero.position.distance_to(house.to_global(bedroom))<.162,"restore on second floor")
			verify(game.hud.studio.portrait==Journey.get_meta("studio_print") and game.hud.studio.frame.visible,"restore the selected print from backup")
			verify(GameData.gold==Journey.get_meta("gold") and GameData.hand_ammo==3 and GameData.equipped.hand=="shotgun","restore wallet and magazine")
			verify(GameData.equipped.gun=="howitzer" and driver.hull.barrel.mesh==driver.hull.stores.howitzer,"restore equipped tank gun")
			verify(driver.hull.lights[0].visible and driver.hull.materials.has("lamp") and driver.hull.materials.has("tail"),"lamp and brake materials survive reloading")
			verify(GameData.flags.get("power",false) and game.world.north.lamps.visible,"restore electricity")
			verify(GameData.flags.get("watch",false),"keep radio tuned after reload")
			verify(GameData.flags.has("soundings") and game.world.soundings.power==1.,"restore the offshore circuit")
			verify(GameData.flags.has("solar"),"restore the mirror field switch")
			verify(game.world.foundry.plate.visible and game.world.foundry.age<.0 and GameData.flags.get("casting",false),"recover one uncharged plate")
			verify(absf(driver.tread.dirt-.721)<.004 and absf(game.bike.tread.dirt-.193)<.004,"restore dust on both parked vehicles")
			verify(absf(game.bike.odometer-13018.37)<.001 and game.bike.dial.drums==1301,"restore mechanical trip meter")
			verify(GameData.flags.get("coat")=="dune" and driver.hull.materials.paint.get_shader_parameter("pattern")==2,"restore paint after reload")
			var city=game.world.city
			verify(GameData.flags.get("mail")=="desk" and not city.in_transit and city.basket.position.is_equal_approx(city.DESK) and city.envelope.visible,"save during dispatch recovers a single letter on the counter")
			verify(not station.key.visible and not station.supplies.visible,"locker contents stay collected")
			verify(GameData.flags.has("pharmacy") and not game.world.get_node("Bobu/clinic/ambulance/pharmacy_tin").visible and GameData.capsules==7,"medicine stays collected after load")
			station.open_locker(game.hud)
			verify(GameData.armor_packs==4,"no double reward")
			verify(game.hud.field_map.goal.get("id")=="cinema","restore route by destination")
			verify(is_equal_approx(GameData.time_of_day,13.3),"restore afternoon")
			verify(game.combat.enemies.all(func(e):return e.kind!="cannon"),"no respawn for defeated bounty")
			await shot("resumed")
			var record:=Journey.read_slot(Journey.AUTO)
			# A platform removed by a newer map must not strand the character.
			record.foot[1]=58.
			if not failures:
				Journey.set_meta("visit",2)
				menu._restart(record)
				return
		2:
			verify(GameData.in_tank and driver.camera.current and not hero.visible,"unavailable floor returns hunter to tank")
			verify(driver.view==TankController.View.CUPOLA and game.hud.cupola.visible and is_equal_approx(driver.sight_fov,13.8),"restore commander, chart and optical setting")
			tap(KEY_ESCAPE)
			for i in 4:tap(KEY_DOWN)
			tap(KEY_ENTER)
			verify(menu.mode=="fresh" and menu.cursor==0,"fresh run confirms before replacing")
			tap(KEY_DOWN)
			if not failures:
				Journey.set_meta("visit",3)
				tap(KEY_ENTER)
				return
		3:
			verify(GameData.flags.is_empty() and GameData.gold==1200 and GameData.equipped.gun=="g88","fresh run resets mission and stock")
			verify(not Journey.read_slot(Journey.MANUAL).is_empty(),"new journey preserves manual slot")
			verify(game.hud.studio.portrait=="" and not game.hud.studio.frame.visible,"new journey resets only the shop display")
			verify(not game.world.north.lamps.visible and station.supplies.visible,"reset world actors")
			verify(GameData.prefs.values.tank==95 and driver.camera.current,"controller settings independent of journey")
			await transfer()
			await frames(15)
			hero.activate_at(game.bike.to_global(Vector3(-1.6,0,.37)),game.bike.rotation.y)
			await frames(9)
			tap(KEY_E)
			await frames(52)
			tap(KEY_L)
			key(KEY_W)
			await frames(58)
			key(KEY_W,false)
			verify(game.bike.occupied and game.bike.position.distance_to(Vector3(Courier.HOME.x,4.,Courier.HOME.y))>1.8,"bike has left the shop")
			game.hud.field_map.mark(Vector2(-51.874,69.125))
			verify(Journey.save(game,Journey.AUTO),"save riding position")
			var bad_pin:=Journey.read_slot(Journey.AUTO)
			for coords in [null,[13.],["0",13.],[GameData.TRAVEL_LIMIT+1.,13.],[0.,NAN]]:
				bad_pin.pin=coords
				verify(not Journey._valid(bad_pin),"reject missing, malformed or unreachable pin")
			Journey.set_meta("location",game.bike.position)
			if not failures:
				Journey.set_meta("visit",4)
				get_tree().reload_current_scene.call_deferred()
				return
		4:
			verify(game.bike.occupied and hero.camera.current and not GameData.in_tank,"resume mounted")
			var chart=game.hud.field_map
			verify(chart.goal.get("id")=="pin" and chart.goal.pos.distance_to(Vector2(-51.874,69.125))<.001 and chart.route.size()==2,"restore free bearing on a bike")
			verify(game.bike.lamp.visible and game.bike.position.distance_to(Journey.get_meta("location"))<.241,"restore bike position with lamp")
			tap(KEY_F)
			await frames(55)
			verify(not game.bike.occupied and hero.is_on_floor(),"leave restored bike")
			tap(KEY_N)
			await frames(3)
			verify(game.hud.field_map.entries[-1].id=="courier" and game.hud.field_map.entries[-1].pos.distance_to(Vector2(game.bike.position.x,game.bike.position.z))<.05,"map knows parked position")
			tap(KEY_ESCAPE)
			await frames(5)
			var lift=game.world.mine
			hero.activate_at(lift.global_position+.05*Vector3.UP,.0,true)
			await frames(22)
			tap(KEY_E)
			await frames(312)
			verify(lift.riding and hero.position.y< -6.,"caught between landings")
			verify(Journey.save(game,Journey.AUTO),"save during hoist travel")
			var record:=Journey.read_slot(Journey.AUTO)
			verify(absf(record.foot[1]+15.16)<.05,"record safe landing")
			if not failures:
				Journey.set_meta("visit",5)
				get_tree().reload_current_scene.call_deferred()
				return
		5:
			var lift=game.world.mine
			verify(not GameData.in_tank and lift.below and not lift.riding and hero.is_on_floor(),"resume at open lower gate")
			verify(hero.camera.environment==lift.inside,"underground light after reload")
			hero.activate_at(lift.platform.to_global(Vector3(.072,.078,-24.255)),.67,true)
			lift.connect_power(game.hud)
			await frames(38)
			verify(hero.is_on_floor() and Journey.save(game,Journey.AUTO),"save in stope")
			if not failures:
				Journey.set_meta("visit",6)
				get_tree().reload_current_scene.call_deferred()
				return
		6:
			var lift=game.world.mine
			verify(lift.below and hero.is_on_floor() and hero.position.distance_to(lift.platform.to_global(Vector3(.072,.078,-24.255)))<.124,"recover exact underground floor")
			verify(GameData.flags.get("reserve",false) and lift.standby[0].visible,"reserve circuit restored")
			await shot("recovery_mine")
			lift.dock(false)
			var boat=game.world.city.ferry
			# A long hull averages out short waves. Use the strongest wind
			# to save at least 58 mm below the bridge's calm-water height.
			for i in GameData.WEATHERS.size():
				if GameData.WEATHERS[GameData.weather_index]=="沙暴":break
				tap(KEY_1)
				await frames(2)
			var level:float=boat.get_parent_node_3d().to_global(boat.BERTH+Vector3(8.11,3.076,.953)).y
			hero.activate_at(boat.to_global(Vector3(8.11,3.081,.953)),.0,true)
			await frames(39)
			for i in 3300:
				if hero.is_on_floor() and level-hero.position.y>.058:break
				await frames(1)
			print("Saved ferry height ",hero.position.y," drop ",level-hero.position.y," time ",boat.clock)
			verify(hero.is_on_floor() and level-hero.position.y>.058 and boat.to_local(hero.position).distance_to(Vector3(8.11,3.076,.953))<.15,"lower wave phase on bridge")
			verify(Journey.save(game,Journey.AUTO),"save at sea")
			if not failures:
				Journey.set_meta("visit",7)
				get_tree().reload_current_scene.call_deferred()
				return
		7:
			var boat=game.world.city.ferry
			verify(not GameData.in_tank and hero.is_on_floor() and boat.to_local(hero.position).distance_to(Vector3(8.11,3.076,.953))<.15,"return on deck despite changed wave phase")
			verify(GameData.WEATHERS[GameData.weather_index]=="沙暴","wind restored with deck position")
			await shot("home_port")
			for i in GameData.WEATHERS.size():
				if GameData.weather_index==0:break
				tap(KEY_1)
				await frames(2)
			var line=game.world.ropeway
			hero.activate_at(line.cars[0].global_position+Vector3.UP*.043,line.global_rotation.y,true)
			await frames(19)
			tap(KEY_E)
			await frames(341)
			verify(line.riding and Journey.save(game,Journey.MANUAL),"save from first span")
			var early:=Journey.read_slot(Journey.MANUAL)
			verify(not early.is_empty() and absf(early.foot[1]-8.442)<.031,"nearest valley platform")
			await frames(492)
			verify(line.riding and Journey.save(game,Journey.AUTO),"save from last span")
			var late:=Journey.read_slot(Journey.AUTO)
			verify(not late.is_empty() and absf(late.foot[1]-45.162)<.031,"nearest high platform")
			if not failures:
				Journey.set_meta("visit",8)
				get_tree().reload_current_scene.call_deferred()
				return
		8:
			var line=game.world.ropeway
			verify(not GameData.in_tank and hero.is_on_floor() and not line.riding and line.upper.to_local(hero.position).distance_to(Vector3.UP*4.392)<.14,"stable platform after aerial recovery")
			hero.activate_at(line.cars[1].global_position+Vector3.UP*.041,line.global_rotation.y,true)
			await frames(29)
			tap(KEY_E)
			await frames(1218)
			verify(line.at_top and not line.riding and line.cars[1].to_local(hero.position).length()<.227,"green tram descends")
			verify(Journey.save(game,Journey.AUTO),"record halt inside green carriage")
			if not failures:
				Journey.set_meta("visit",9)
				get_tree().reload_current_scene.call_deferred()
				return
		9:
			var line=game.world.ropeway
			verify(not GameData.in_tank and hero.is_on_floor() and line.at_top and line.cars[1].to_local(hero.position).length()<.23,"stand in the same green carriage after reload")
			verify(not line.riding and line.doors[3].position.x>1.1 and line.guards[1].position.y>line.Ridge.DECK+2.3,"carriage doors and valley gate open after load")
			var mill=game.world.concentrator
			hero.activate_at(mill.to_global(Vector3(2.318,4.419,-1.218)),mill.global_rotation.y,true)
			await frames(21)
			tap(KEY_E)
			await frames(102)
			verify(mill.elapsed>0. and mill.elapsed<3. and Journey.save(game,Journey.AUTO),"save turning drum before hoist")
			var invalid:=Journey.read_slot(Journey.AUTO)
			if not invalid.is_empty():
				invalid.stats.flags.erase("reserve")
				verify(not Journey._valid(invalid),"reject concentrate from unpowered plant")
			if not failures:
				Journey.set_meta("visit",10)
				get_tree().reload_current_scene.call_deferred()
				return
		10:
			var mill=game.world.concentrator
			verify(mill.elapsed<.0 and mill.ore.visible and is_equal_approx(mill.bucket.position.y,mill.TOP),"power loss leaves one filled bucket")
			hero.activate_at(mill.to_global(Vector3(-4.98,4.418,-1.217)),mill.global_rotation.y,true)
			await frames(21)
			tap(KEY_E)
			await frames(6)
			verify(not mill.ore.visible and GameData.flags.get("ore")=="carried" and Journey.save(game,Journey.AUTO),"save after collection")
			if not failures:
				Journey.set_meta("visit",11)
				get_tree().reload_current_scene.call_deferred()
				return
		11:
			var plant=game.world.foundry
			verify(not game.world.concentrator.ore.visible and plant.console.label.contains("精矿"),"apply credit on reloaded foundry panel")
			hero.activate_at(plant.to_global(Vector3(.538,.193,-9.555)),plant.global_rotation.y+PI*.5,true)
			await frames(25)
			GameData.gold=0
			Journey.set_meta("packs",GameData.armor_packs)
			tap(KEY_E)
			await frames(554)
			tap(KEY_E)
			verify(GameData.flags.get("ore")=="spent" and GameData.gold==0 and Journey.save(game,Journey.AUTO),"save after barter")
			if not failures:
				Journey.set_meta("visit",12)
				get_tree().reload_current_scene.call_deferred()
				return
		12:
			var plant=game.world.foundry
			verify(not plant.plate.visible and plant.console.label.contains("90") and GameData.armor_packs==Journey.get_meta("packs")+1,"one pack persists and no duplicate credit")
			tap(KEY_E)
			await frames(568)
			tap(KEY_E)
			verify(GameData.flags.get("casting",false) and plant.plate.visible and GameData.armor_packs==Journey.get_meta("packs")+1,"now requires payment after reload")
			# This is the new journey. The mine reserve cannot supply the
			# tenements or the wheel until we reconnect the north grid.
			var north=game.world.north
			verify(GameData.flags.has("reserve") and not north.lamps.visible,"independent mine and north shore supplies after reload")
			hero.activate_at(north.station.to_global(Vector3(.061,0,1.772)),north.station.rotation.y)
			await frames(18)
			tap(KEY_E)
			await frames(48)
			verify(GameData.flags.get("power",false) and north.lamps.visible,"switch on the north shore before using the recorder")
			var flats:Node3D=north.flats
			hero.activate_at(flats.to_global(Vector3(-3.846,3.455,2.153)),-.021,true)
			await frames(14)
			tap(KEY_E)
			verify(GameData.flags.has("last_bus"),"collect pass before saving")
			var coach:Node3D=game.world.city.coach
			hero.activate_at(coach.to_global(Vector3(4.036,.997,.024)),coach.rotation.y-1.63,true)
			await frames(19)
			tap(KEY_E)
			verify(GameData.flags.has("ticket") and game.hud.sheet.punch,"clip the last square")
			tap(KEY_ESCAPE)
			Journey.set_meta("capsules",GameData.capsules)
			verify(Journey.save(game,Journey.AUTO),"save driver's log")
			var bad:=Journey.read_slot(Journey.AUTO)
			bad.stats.flags.erase("last_bus")
			verify(not Journey._valid(bad),"no receipt without the pass")
			if not failures:
				Journey.set_meta("visit",13)
				get_tree().reload_current_scene.call_deferred()
				return
		13:
			var coach:Node3D=game.world.city.coach
			verify(absf(coach.to_local(hero.position).y-.997)<.117,"resume aboard the bus")
			tap(KEY_E)
			verify(game.hud.sheet.visible and GameData.flags.has("ticket") and not game.hud.sheet.punch,"no second punch on reload")
			tap(KEY_ESCAPE)
			var flats:Node3D=game.world.north.flats
			hero.activate_at(flats.to_global(Vector3(-3.846,3.455,2.153)),-.021,true)
			await frames(13)
			tap(KEY_E)
			verify(game.world.north.recorder.playing and GameData.capsules==Journey.get_meta("capsules"),"the tape can play again without duplicate supplies")
			var garden=game.world.city.garden
			hero.activate_at(garden.saved_landing(),PI,true)
			await frames(21)
			tap(KEY_E)
			await frames(284)
			verify(garden.riding and hero.position.y>garden.saved_landing().y+.01,"travel before saving")
			verify(Journey.save(game,Journey.AUTO),"save during wheel rotation")
			if not failures:
				Journey.set_meta("visit",14)
				get_tree().reload_current_scene.call_deferred()
				return
		14:
			var garden=game.world.city.garden
			verify(not GameData.in_tank and not garden.riding and hero.position.distance_to(garden.saved_landing())<.14,"saved passenger returns to boarding point")
			verify(garden.power.visible and not garden.rolling.playing and hero.is_on_floor(),"live circuit and stationary cabin")
			var control=game._find_nearest_interactable()
			verify(control!=null and control.action=="garden","ride still available")
			var old:=Journey.read_slot(Journey.AUTO)
			old.stats.erase("ampoules")
			verify(Journey._valid(old) and old.stats.ampoules==0,"existing journals still load without medicine fields")
			var yard:WorldBuilder.Fort=game.world.fort
			var boss:CombatSystem.BlackMane=game.combat.mane
			var former:=yard.to_global(Vector3(1.3,.017,2.1))
			verify(not Journey._landing(hero,hero.capsule,former,.04).is_finite(),"old parking site behind the new wall is closed")
			GameData.flags.boss_shark=true
			yard.hit_gate(true)
			for item in game.world.interactables:
				if item.action in ["fort_gold","fort_aid"]:yard.collect(item)
			boss.position=yard.to_global(Vector3(-3.623,.017,6.814))
			boss.rotation.y=1.981
			boss.turret.rotation.y=-.746
			boss.encounter.hp=517
			boss.repair_used=true
			boss.repairing=1.231
			Journey.set_meta("purse",GameData.gold)
			verify(Journey.save(game,Journey.AUTO),"record an interrupted battle and both chests")
			var saved:=Journey.read_slot(Journey.AUTO)
			if saved.is_empty():
				game.close_game(1)
				return
			var bad:=saved.duplicate(true)
			bad.stats.flags.erase("boss_shark")
			verify(not Journey._valid(bad),"no breach without the munition")
			bad=saved.duplicate(true)
			bad.stats.flags.ribbon=true
			verify(not Journey._valid(bad),"no ribbon before the cell is unlocked")
			bad=saved.duplicate(true)
			bad.mane.hp=0
			verify(not Journey._valid(bad),"a destroyed guard must be accounted for")
			bad=saved.duplicate(true)
			bad.stats.ampoules=4
			verify(not Journey._valid(bad),"the medical chest holds only three ampoules")
			if not failures:
				Journey.set_meta("visit",15)
				get_tree().reload_current_scene.call_deferred()
				return
		15:
			var yard:WorldBuilder.Fort=game.world.fort
			var boss:CombatSystem.BlackMane=game.combat.mane
			verify(absf(yard.leaves[0].rotation.y-yard.SWING)<.002 and yard.shutter.position.is_equal_approx(yard.CELL),"breached perimeter, closed cell")
			verify(boss.encounter.hp==517 and boss.repair_used and is_equal_approx(boss.repairing,1.231),"same damage and one unfinished repair")
			verify(absf(boss.rotation.y-1.981)<.002 and absf(boss.turret.rotation.y+.746)<.002 and boss.position.distance_to(yard.to_global(Vector3(-3.623,.015,6.814)))<.03,"resume both guard headings on the saved patch of concrete")
			for item in game.world.interactables:
				if item.action in ["fort_gold","fort_aid"]:
					verify(item.lid.rotation.x< -1.7,"open lid "+item.action)
					yard.collect(item)
			verify(GameData.ampoules==3 and GameData.gold==Journey.get_meta("purse"),"no duplicate contents on reload")
			game.combat._damage_enemy(boss.encounter,999)
			await frames(116)
			verify(yard.shutter.position.is_equal_approx(yard.OPEN),"the cell unlocked after the last hit")
			hero.activate_at(yard.jail.to_global(Vector3(0,.116,-3.239)),.0,true)
			await frames(17)
			tap(KEY_E)
			await frames(16)
			verify(game.hud.east.visible and not hero.camera.current,"enter the closing sequence")
			tap(KEY_ESCAPE)
			await frames(4)
			verify(not game.hud.east.visible and hero.camera.current and yard.ribbon.get_parent()==driver.turret,"skipping keeps the ribbon and returns control")
			verify(Journey.save(game,Journey.AUTO),"save the open cell, ribbon and wreck")
			if not failures:
				Journey.set_meta("visit",16)
				get_tree().reload_current_scene.call_deferred()
				return
		16:
			var yard:WorldBuilder.Fort=game.world.fort
			var boss:CombatSystem.BlackMane=game.combat.mane
			verify(GameData.flags.has("ribbon") and yard.shutter.position.is_equal_approx(yard.OPEN),"bath block stays open")
			verify(not GameData.in_tank and yard.jail.to_local(hero.position).z< -3. and yard.ribbon.get_parent()==driver.turret,"resume in the cell with the ribbon on the vehicle")
			verify(boss.encounter.is_empty() and boss.collision_layer==1 and not boss.active and boss.hull.position.y<-.2,"the wreck cannot fire again")
			verify(boss.position.distance_to(yard.to_global(Vector3(-3.623,.015,6.814)))<.03,"restore the wreck where it actually fell")
			tap(KEY_E)
			verify(not game.hud.east.visible and GameData.gold==Journey.get_meta("purse")+GameData.ENEMIES.mane.gold,"one award, one ending")
			await shot("homebound")
			var level:float=game.world.water_y
			hero.activate_at(Vector3(-120.,level-hero.swim.DRAFT,-52.),.43,true)
			await frames(11)
			verify(hero.swim.active and Journey.save(game,Journey.AUTO),"save on open water")
			if not failures:
				Journey.set_meta("visit",17)
				get_tree().reload_current_scene.call_deferred()
				return
		17:
			var at:=Vector3(-120.,game.world.water_y-hero.swim.DRAFT,-52.)
			verify(not GameData.in_tank and hero.swim.active and hero.position.distance_to(at)<.091,"resume afloat, never on the lake bed")
			verify(not hero.weapon.visible and not GameData.weapon_drawn,"holstered on the water")
			var climb:=hero.ladder
			climb.locate(game.world.city.pump,game.world.water_y)
			hero.activate_at(climb.sample(.0),climb.yaw,true)
			await frames(22)
			tap(KEY_E)
			key(KEY_W)
			await frames(341)
			key(KEY_W,false)
			await frames(22)
			verify(climb.active and climb.travel>climb.height*.5,"above the halfway rung")
			verify(Journey.save(game,Journey.AUTO),"save on the ladder")
			if not failures:
				Journey.set_meta("visit",18)
				get_tree().reload_current_scene.call_deferred()
				return
		18:
			var top:Vector3=game.world.city.pump.to_local(hero.position)
			verify(not GameData.in_tank and hero.is_on_floor() and absf(top.y)<.063 and absf(top.x)<.076 and top.z>.81 and top.z<1.1,"resume at nearest safe landing "+str(top))
	if not failures:clear_test_slots()
	print("JOURNEY failures=",failures)
	game.close_game(1 if failures else 0)

func beside(bike:Courier,x:float,z:float,pitch:float,label:String)->void:
	hero.activate_at(bike.to_global(Vector3(x,0,z)),bike.rotation.y+atan2(x,z))
	hero.cam_pitch=pitch
	await frames(26)
	await shot(label)

func courier_check()->void:
	var bike:Courier=game.bike
	await frames(38)
	await transfer()
	await frames(9)
	tap(KEY_V)
	await beside(bike,1.971,-1.891,-.377,"dispatch")
	await beside(bike,1.574,-.419,-.564,"boxer")
	await beside(bike,-1.435,.651,-.627,"mail")
	verify(bike.reachable() and bike.is_on_floor(),"courier parked within reach")
	var start:=bike.position
	# Inspect the changing contact points from outside the first-person rig.
	tap(KEY_V)
	var view:=Camera3D.new()
	add_child(view)
	view.position=bike.to_global(Vector3(-3.16,1.411,1.244))
	view.look_at(bike.position+Vector3.UP*.914)
	view.fov=39.
	view.current=true
	tap(KEY_E)
	await frames(15)
	verify(bike.occupied and bike.seated>.12 and bike.seated<.421 and bike.position.distance_to(start)<.07,"approach from left with wheels still")
	await shot("approach")
	await frames(12)
	await shot("swing_over")
	await frames(8)
	await shot("leg_down")
	await frames(17)
	verify(bike.seated==1. and hero.pose.grip_error<.03,"both grips settle")
	hero.camera.current=true
	view.queue_free()
	tap(KEY_V)
	await frames(4)
	verify(bike.occupied and hero.capsule.disabled and not GameData.weapon_drawn,"E starts engine")
	verify(bike.loops[0].playing and bike.stand.rotation.x<-1.2,"motor idle and stand raised")
	# Cross each real recording boundary in the live mix, including
	# the wind layer that only becomes audible at highway speed.
	for layer in bike.loops:layer.seek(layer.stream.get_length()-.058)
	tap(KEY_L)
	await frames(8)
	verify(bike.lamp.visible,"bike lamp")
	await shot("dash")
	hero.cam_pitch=-.542
	await frames(29)
	var wrapped:=0
	for layer in bike.loops:
		var clip:=layer.stream as AudioStreamOggVorbis
		var cursor:=layer.get_playback_position()
		print("RIDE ",clip.resource_path.get_file()," length=",clip.get_length()," cursor=",cursor," playing=",layer.playing)
		if clip.loop and layer.playing and cursor>.0 and cursor<clip.get_length()*.5:wrapped+=1
	verify(wrapped==3,"idle, running engine and wind all cross the loop point")
	await shot("speedometer")
	verify(bike.rear_view.render_target_update_mode==SubViewport.UPDATE_ALWAYS and bike.rear_camera.global_basis.z.dot(bike.basis.z)<-.968,"rear lens shows road behind")
	var glance_from:=hero.camera.heading()
	key(KEY_X)
	await frames(12)
	verify(hero.camera.global_basis.z.dot(bike.basis.z)<-.91 and bike.rear_view.render_target_update_mode==SubViewport.UPDATE_DISABLED,"look over shoulder without rendering the mirrors")
	await shot("shoulder_check")
	key(KEY_X,false)
	await frames(8)
	verify(absf(angle_difference(hero.camera.heading(),glance_from))<.002 and bike.rear_view.render_target_update_mode==SubViewport.UPDATE_ALWAYS,"recover motorcycle controls and both mirrors")
	tap(KEY_V)
	hero.cam_yaw=bike.rotation.y+1.878
	bike.camera_distance=3.742
	hero.cam_pitch=-.223
	await frames(33)
	await shot("dispatch_rider")
	print("WRIST motorcycle ",hero.pose.grip_error," axle ",bike.position," eye ",hero.camera.global_position)
	verify(hero.pose.grip_error<.03,"hands reach grips")
	key(KEY_A)
	await frames(23)
	verify(bike.steering>.97 and hero.pose.grip_error<.008,"hands follow left lock")
	await shot("standstill")
	key(KEY_A,false)
	key(KEY_D)
	await frames(34)
	verify(bike.steering<-.97 and hero.pose.grip_error<.008,"hands follow right lock")
	verify(bike.rear_view.render_target_update_mode==SubViewport.UPDATE_DISABLED,"third person releases mirror viewport")
	key(KEY_D,false)
	await frames(17)
	key(KEY_C)
	await frames(29)
	key(KEY_C,false)
	key(KEY_W)
	await frames(78)
	tap(KEY_F)
	await frames(3)
	verify(bike.occupied and bike.speed>8. and bike.position.distance_to(start)>5.1,"accelerate and reject high-speed exit")
	await shot("post_run")
	key(KEY_W,false)
	key(KEY_SPACE)
	await frames(47)
	key(KEY_SPACE,false)
	print("PARK ",bike.position," speed ",bike.speed)
	verify(absf(bike.speed)<.11 and bike.position.distance_to(start)<14.7,"brake in square")
	tap(KEY_F)
	await frames(55)
	verify(not bike.occupied and not hero.capsule.disabled and not bike.loops[0].playing,"dismount onto street")
	verify(bike.loops.all(func(layer:AudioStreamPlayer):return not layer.playing),"dismount stops every riding loop")
	verify(hero.is_on_floor() and hero.position.distance_to(bike.position)>.88,"foot clearance")
	await shot("kickstand")
	await ride_to_lake(bike)
	await beside_wall(bike)
	print("COURIER failures=",failures)
	game.close_game(1 if failures else 0)

func beside_wall(bike:Courier)->void:
	var garage:Node3D=game.world.get_node("LadoTown/garage")
	bike.position=garage.to_global(Vector3(8.045,.11,-1.51))
	bike.rotation.y=garage.rotation.y
	bike.contact=false
	hero.first_person=false
	await beside(bike,1.815,.343,-.231,"side_street")
	tap(KEY_E)
	await frames(56)
	verify(bike.occupied and bike.foot_side>0.,"board with left side against real garage wall")
	tap(KEY_F)
	await frames(19)
	verify(bike.leaving and bike.foot_side>0.,"reject dismount through a wall")
	await frames(35)
	verify(not bike.occupied and hero.is_on_floor() and bike.to_local(hero.position).x>.9,"use the open side")
	await shot("safe_side")

func ride_to_lake(bike:Courier)->void:
	# Second start on a sloping road. Use the same wheels, camera, stopping
	# distance and shoreline rules as riding out of town.
	var initial:=bike.odometer
	var at:=Vector2(-132.,21.)
	bike.position=Vector3(at.x,game.world.height_at(at.x,at.y)+.074,at.y)
	bike.rotation.y=-.2947
	bike.lean=.0
	bike.velocity=Vector3.ZERO
	hero.first_person=true
	await beside(bike,-2.071,.823,-.478,"overlook_bike")
	await beside(bike,-1.399,.412,-.633,"postbag")
	await beside(bike,1.374,-.916,-.566,"flat_twin")
	tap(KEY_E)
	await frames(51)
	verify(bike.foot_side==1. and bike.seated==1. and bike.occupied,"mount from right on hill")
	hero.cam_pitch=-.392
	await frames(12)
	await shot("handlebars")
	tap(KEY_V)
	bike.camera_distance=4.821
	hero.cam_yaw=bike.rotation.y-1.414
	hero.cam_pitch=-.164
	await frames(19)
	await shot("postman")
	key(KEY_C)
	await frames(32)
	key(KEY_C,false)
	key(KEY_W)
	key(KEY_SHIFT)
	verify(is_equal_approx(bike.odometer,initial),"relocating the parked bike does not advance the drums")
	# Sample actual ground travel across the whole ride, including physics
	# frames which elapse while the renderer is saving screenshots.
	var path:=PackedVector3Array([bike.position])
	var record:=func():path.append(bike.position)
	get_tree().physics_frame.connect(record)
	var contact:=0
	var peak:=0.
	var drift:=.0
	for i in 154:
		await get_tree().physics_frame
		if bike.contact:contact+=1
		peak=maxf(peak,bike.speed)
		if i==69:key(KEY_A)
		if i==81:key(KEY_A,false)
		if i==90:key(KEY_D)
		if i==102:key(KEY_D,false)
		if i==78:await shot("lean")
		if i==124:await shot("coast_down")
		drift=maxf(drift,absf(bike.lean))
	print("RIDE ",bike.position," peak ",peak," lean ",drift," contact frames ",contact)
	verify(bike.position.z< -7. and contact>112 and peak>20.,"real downhill ride")
	verify(drift>.193 and drift<.551,"cornering bank")
	verify(bike.tread.mist[0].emitting and bike.tread.strips.size()>17 and bike.tread.strips[0].size.x<.18,"single track and speed-driven spray")
	verify(bike.gear>2 and bike.loops[2].volume_linear>.083,"road gears and wind")
	verify(bike.odometer-initial>=path[0].distance_to(bike.position)-.04 and bike.dial.drums==floori(bike.odometer*.1) and bike.dial.gear==bike.gear,"drums and gear follow the moving bike")
	key(KEY_SHIFT,false)
	key(KEY_W,false)
	key(KEY_SPACE)
	await frames(98)
	key(KEY_SPACE,false)
	print("SHORE ",bike.position," ground ",game.world.height_at(bike.position.x,bike.position.z))
	verify(bike.position.y>game.world.water_y-.115 and absf(bike.speed)<.2,"lake margin blocks deep water and brake settles")
	get_tree().physics_frame.disconnect(record)
	path.append(bike.position)
	var length:=.0
	for i in range(1,path.size()):length+=path[i-1].distance_to(path[i])
	print("MILEAGE start=",initial," path=",length," rolling=",bike.odometer-initial," drums=",bike.dial.drums)
	verify(absf(bike.odometer-initial-length)<.12 and length>48.,"odometer follows the three-dimensional downhill route")
	var stopped:=bike.odometer
	key(KEY_S)
	await frames(46)
	key(KEY_S,false)
	print("REVERSE speed=",bike.speed," rolled=",bike.odometer-stopped," gear=",bike.dial.gear)
	verify(bike.speed< -1.61 and bike.dial.gear==-1,"clear bank in reverse and show R on the dial")
	verify(bike.odometer>60. and bike.odometer>stopped+1. and bike.dial.drums==floori(bike.odometer*.1),"wheel travel drives odometer past 60 m including the reverse leg")
	key(KEY_SPACE)
	await frames(17)
	key(KEY_SPACE,false)
	tap(KEY_F)
	await frames(55)
	verify(not bike.occupied and hero.is_on_floor(),"safe exit on bank")
	verify(not bike.tread.mist[0].emitting,"dust settles while parked")

func tram_drive()->void:
	var track:Node3D=game.world.city.port
	driver.position=track.to_global(Vector3(.0,.164,11.93))
	driver.yaw=track.rotation.y
	driver.cam_yaw=track.rotation.y
	driver.cam_pitch=-.166
	await frames(67)
	await shot("tram_tank")
	tap(KEY_L)
	key(KEY_W)
	var grade:=0.
	var dips:=0.
	var viewed:=false
	# Cruise all the way to the pier. Use the remaining stopping distance
	# at the actual approach speed instead of a high-speed brake marker.
	var pier:=-54.68
	for i in ceili((11.93-pier)*60./TankController.CRUISE_SPEED)+149:
		var p:=track.to_local(driver.position)
		dips=maxf(dips,absf(p.y))
		grade=maxf(grade,driver.hull.basis.y.angle_to(Vector3.UP))
		if p.z<=pier+driver.speed**2/(2.*26.*maxf(.25,driver.tread.grip)):break
		if not viewed and p.z< -33.67:
			viewed=true
			await shot("through_bore")
		await frames(1)
	key(KEY_W,false)
	key(KEY_SPACE)
	await frames(65)
	key(KEY_SPACE,false)
	var end:=track.to_local(driver.position)
	print("Port brake ",end," vertical ",dips," slope ",rad_to_deg(grade))
	verify(end.z< -52.2 and end.z> -58.03 and absf(end.x)<.482 and dips<.34 and rad_to_deg(grade)<4.1,"tank crosses the underpass level and stops before the buffers")
	await shot("tank_pier")
	key(KEY_S)
	for i in ceili((3.5-end.z)*60./TankController.REVERSE_SPEED)+149:
		if track.to_local(driver.position).z>3.5:break
		await frames(1)
	key(KEY_S,false)
	key(KEY_SPACE)
	await frames(36)
	key(KEY_SPACE,false)
	verify(track.to_local(driver.position).z>3.27,"reverse from above the sea to the tram stop")
	print("TUNNEL failures=",failures)
	game.close_game(1 if failures else 0)

func transfer()->void:
	tap(KEY_F)
	await frames(2)
	await wait_for_step()

func wait_for_step()->void:
	for _i in 276:
		if not hero.boarding.active:return
		await frames(1)
	verify(false,"loader timed out")

func crew_check()->void:
	await frames(66)
	var scene:=hero.boarding
	var start:=driver.position
	var angle:=driver.cam_yaw
	var ammo:=GameData.gun_ammo
	tap(KEY_F)
	await frames(6)
	verify(scene.active and hero.visible and hero.camera.current and scene.side>0.,"select clear right ladder")
	key(KEY_W)
	mouse(MOUSE_BUTTON_LEFT,true)
	tap(KEY_F)
	await frames(24)
	await shot("unlatch")
	key(KEY_W,false)
	mouse(MOUSE_BUTTON_LEFT,false)
	verify(driver.position.distance_to(start)<.075 and GameData.gun_ammo==ammo,"no motion or gunfire while climbing")
	await wait_for_step()
	await frames(12)
	verify(not GameData.in_tank and hero.is_on_floor() and not hero.capsule.disabled and absf(angle_difference(angle,hero.cam_yaw))<.01,"land on both feet facing previous view")
	await shot("landing")
	hero.activate_at(driver.to_global(Vector3(.605,0,3.697)),driver.yaw)
	await frames(11)
	tap(KEY_F)
	await frames(4)
	verify(scene.active and scene.route.point_count>=3,"round end of track")
	var checkpoints:={.104:"grab",.23:"rung",.354:"grapple",.447:"skirt",.553:"grip",.646:"coaming",.72:"hatch",.853:"lowering",.927:"inside"}
	for i in 264:
		if not scene.active:break
		if scene.phase==0. and i==22:await shot("jog")
		if scene.phase>.004:
			for t in checkpoints.keys():
				if scene.phase>=t:
					await shot(checkpoints[t])
					checkpoints.erase(t)
					break
		await frames(1)
	await frames(6)
	verify(GameData.in_tank and driver.camera.current and not hero.visible and scene.door.rotation.x==0.,"secured hatch and gun camera")
	var bay:=game.world.get_node("LadoTown/garage") as Node3D
	driver.position=bay.to_global(Vector3(4.553,.09,2.163))
	driver.yaw=bay.global_rotation.y
	driver.cam_yaw=driver.yaw+PI
	driver.cam_pitch=-.108
	await frames(96)
	tap(KEY_F)
	await frames(14)
	verify(scene.active and scene.side<0. and scene.door.name=="Loader","astern turret and wall force safe exit")
	await frames(29)
	await shot("astern")
	await wait_for_step()
	await frames(14)
	print("Ladder exit ",bay.to_local(hero.position)," tank ",bay.to_local(driver.position))
	verify(not GameData.in_tank and hero.is_on_floor() and driver.to_local(hero.position).x< -2.43,"exit inside workshop")
	verify(absf(angle_difference(PI,driver.turret_yaw))<.01,"astern gun parks over the rear deck after a left exit")
	tap(KEY_V)
	tap(KEY_F)
	await frames(64)
	await shot("ladder")
	await wait_for_step()
	verify(GameData.in_tank and not scene.active,"board from first person")
	await transfer()
	await frames(4)
	verify(hero.close_view() and hero.camera.current and hero.model_root.position.length()<.004,"resume first person after dismount")
	tap(KEY_F)
	var busy:Vector3=game.world.recovery_bay()
	game.bike.position=busy+Vector3.UP*.041
	await frames(43)
	GameData.hero_hp=1
	game.combat._damage_player(7,driver.position)
	await frames(17)
	verify(not scene.active and not hero.capsule.disabled and hero.camera.current and not GameData.in_tank and scene.door.rotation.x==.0 and GameData.hero_hp==GameData.hero_mhp,"incoming fire interrupts transfer and restores body")
	verify(game.bike.position.distance_to(busy)<.15 and driver.position.distance_to(busy)>6. and Vector2(driver.position.x,driver.position.z).distance_to(GameData.POI.lado.pos)<16.,"tow around a parked motorcycle without moving it")
	await transfer()
	verify(GameData.in_tank and driver.camera.current,"board at the alternate recovery bay")
	await transfer()
	await frames(12)
	var line=game.world.ropeway
	hero.activate_at(line.cars[0].global_position+Vector3.UP*.043,line.global_rotation.y,true)
	await frames(20)
	tap(KEY_E)
	await frames(138)
	verify(line.riding and line.rolling.playing,"leave station before interruption")
	game.combat._damage_player(GameData.hero_mhp,driver.position)
	await frames(25)
	verify(not line.riding and not line.rolling.playing and not GameData.in_tank and hero.position.distance_to(driver.position)<4.33 and hero.is_on_floor(),"tram no longer owns a revived passenger")
	var station:Node3D=game.world.north.station
	hero.activate_at(station.to_global(Vector3(.06,.108,1.772)),station.rotation.y,true)
	await frames(16)
	tap(KEY_E)
	await frames(57)
	var wheel=game.world.city.garden
	hero.activate_at(wheel.to_global(Vector3(.0,.474,.01)),wheel.global_rotation.y,true)
	await frames(16)
	tap(KEY_E)
	await frames(148)
	verify(wheel.riding and wheel.rolling.playing,"observation car leaves the platform")
	game.combat._damage_player(GameData.hero_mhp,driver.position)
	await frames(25)
	verify(not wheel.riding and not wheel.rolling.playing and absf(wheel.gate.rotation.y+PI*.5)<.01 and not GameData.in_tank and hero.position.distance_to(driver.position)<4.33 and hero.is_on_floor(),"observation car releases a revived passenger and opens the gate")
	print("HATCH failures=",failures)
	game.close_game(1 if failures else 0)

func drive_depot()->void:
	await frames(49)
	var bay:=game.world.get_node("Bobu/depot") as Node3D
	driver.cam_dist=8.683
	for east in [true,false]:
		var sign_z:= -1. if east else 1.
		driver.position=bay.to_global(Vector3(0,.085,sign_z*15.776))
		driver.yaw=bay.rotation.y+(PI if east else 0.)
		driver.cam_yaw=driver.yaw
		driver.cam_pitch=-.12
		driver.active_cam=false
		await frames(37)
		await shot("tank_farm" if east else "refuelling")
		await transfer()
		await frames(9)
		verify(not GameData.in_tank and hero.is_on_floor(),"step down at "+("reservoirs" if east else "square"))
		await transfer()
		await frames(8)
		verify(GameData.in_tank and driver.camera.current,"room for ladder at both entrances")
		GameData.gun_ammo=1
		GameData.se_ammo=0
		key(KEY_W)
		for _i in 202:
			await frames(1)
			if bay.to_local(driver.position).z*sign_z<1.709:break
		key(KEY_W,false)
		key(KEY_SPACE)
		await frames(54)
		verify(absf(bay.to_local(driver.position).z)<2.34,"reach pit "+str(bay.to_local(driver.position)))
		tap(KEY_E)
		await frames(8)
		verify(GameData.gun_ammo==GameData.get_gun().ammo and GameData.se_ammo==GameData.get_se().ammo,"both magazines stocked")
		key(KEY_SPACE,false)
		key(KEY_W)
		for _i in 220:
			await frames(1)
			if bay.to_local(driver.position).z*sign_z< -14.129:break
		key(KEY_W,false)
		key(KEY_SPACE)
		await frames(47)
		key(KEY_SPACE,false)
		verify(sign_z*bay.to_local(driver.position).z< -14.5,"clear lane at "+str(bay.to_local(driver.position)))
		await shot("square_return" if east else "east_gate")
	print("RESUPPLY failures=",failures)
	game.close_game(1 if failures else 0)

func strand_check()->void:
	await frames(30)
	await transfer()
	game.hud.hide()
	hero.hide()
	var lens:=Camera3D.new()
	add_child(lens)
	lens.near=.051
	lens.fov=59.
	lens.current=true
	var water=game.world.water
	# Keep the lower band on exposed wet sand. Bright foam can legitimately
	# move by several pixels in one frame. Sample a patch, not a single grain.
	for view in [["wreck",Vector3(-270.656,.8,-5.),10.8,0,2],
			["jetty",Vector3(-267.133,.8,48.),15.2,1,2],
			["low",Vector3(-270.656,.8,-5.),10.8,0,0],
			["gloss",Vector3(-270.656,.8,-5.),10.8,0,3]]:
		var label:String=view[0]
		var point:Vector3=view[1]
		GameData.time_of_day=view[2]
		GameData.weather_index=view[3]
		GameData.prefs.values.detail=view[4]
		GameData.prefs.apply(game.world)
		game.world.apply_atmosphere(view[2],view[3])
		lens.position=point+Vector3(4.7,2.8,5.)
		lens.look_at(point)
		water.swell_time=4.28
		await frames(22)
		for moving in [false,true]:
			var tag:=label+("_move" if moving else "_still")
			var prev:=PackedFloat32Array()
			var before:=PackedFloat32Array()
			var spikes:=0
			var largest:=0
			var light:=.0
			var start:float=water.swell_time
			for frame in 43:
				if moving:lens.translate_object_local(Vector3(.012,.0,-.007))
				await game.capture_frame()
				var image:=get_viewport().get_texture().get_image()
				if frame==17:game._save_shot(tag+".png")
				for level in 4:image.shrink_x2()
				var current:=PackedFloat32Array()
				var patches:=0
				for y in range(39,53):
					for x in range(25,68):
						var lum:=image.get_pixel(x,y).get_luminance()
						var i:=current.size()
						if frame>1 and minf(before[i],lum)-prev[i]>.075:patches+=1
						current.append(lum)
						light+=lum
				largest=maxi(largest,patches)
				spikes+=patches
				before=prev
				prev=current
			var total:=float(prev.size())
			var rate:=spikes/(41.*total)
			print("BEACH ",tag," dark_reversals=",spikes," fraction=",rate," worst_frame=",largest/total," avg=",light/(43.*total))
			verify(water.swell_time-start>.55 and light/(43.*total)>.1 and water.coast.is_visible_in_tree(),"moving water and illuminated sand "+tag)
			verify(rate<.0005 and largest/total<.01,"no patches flashing dark on wet sand "+tag)
	print("STRAND failures=",failures)
	game.close_game(1 if failures else 0)

func walk_past_tank()->void:
	# The access angle for the loader's hatch used to leave the barrel
	# across the camera as soon as the operator walked past the front wheel.
	var skel:=hero.pose.skeleton
	var sight_gap:=INF
	var start_walk:=hero.position
	var passing:=false
	key(KEY_W)
	for tick in 167:
		if tick==112:key(KEY_SHIFT)
		await frames(1)
		var head:=skel.to_global(skel.get_bone_global_pose(hero.pose.bones.Head).origin)+Vector3.UP*.072
		var points:=Geometry3D.get_closest_points_between_segments(
			driver.barrel_node.global_position,driver.muzzle_main.global_position,
			hero.camera.global_position,head)
		sight_gap=minf(sight_gap,points[0].distance_to(points[1]))
		if not passing and hero.position.distance_to(start_walk)>5.38:
			passing=true
			if DisplayServer.get_name()!="headless":await shot("past_the_barrel")
	key(KEY_SHIFT,false)
	key(KEY_W,false)
	print("CRUISE sightline clearance (m) ",sight_gap," distance on foot ",hero.position.distance_to(start_walk))
	verify(passing and sight_gap>.27,"walk forward with an unobstructed view after leaving the tank")

func cruise_check()->void:
	await frames(36)
	var road:=GameData.roads[0]
	var start:=road[3].lerp(road[4],.087)
	var dir:=road[3].direction_to(road[4])
	var at:=Vector3(start.x,game.world.height_at(start.x,start.y)+.042,start.y)
	var course:=atan2(-dir.x,-dir.y)
	var home:=driver.position
	park_for_heading(at,course,course)
	for ride in [driver,game.bike]:
		var bike:bool=ride!=driver
		var label:="bike" if bike else "tank"
		var target:float=(32. if bike else 24.)/3.6
		if bike:
			await transfer()
			await walk_past_tank()
			park_for_heading(home,0.,0.)
			ride.position=at
			ride.rotation.y=course
			ride.velocity=Vector3.ZERO
			ride.contact=false
			hero.activate_at(ride.to_global(Vector3(-1.44,0.,.32)),course)
			await frames(30)
			tap(KEY_E)
			await frames(58)
			verify(ride.occupied and ride.seated==1.,"mount and settle on bike")
		await frames(35)
		verify(absf(ride.speed)<.01 and ride.is_on_floor(),label+" holds still after boarding")
		var samples:=[]
		var peak:=.0
		var delta:=.0
		var obstruction:=false
		var charge:=GameData.boost
		var low:=INF
		var high:=.0
		key(KEY_W)
		for tick in 214:
			var before:float=ride.speed
			await frames(1)
			delta=maxf(delta,absf(ride.speed-before))
			peak=maxf(peak,ride.speed)
			obstruction=obstruction or ride.auto_brake or ride.is_on_wall()
			if tick%30==29:samples.append(snappedf(ride.speed*3.6,.01))
			if tick>=99:
				low=minf(low,ride.speed)
				high=maxf(high,ride.speed)
		print("CRUISE ",label," half-second samples km/h=",samples," steady range (m/s)=",[low,high]," position=",ride.position," surface=",ride.tread.surface)
		verify(not obstruction and low>target-.15 and high<=target+.02 and high-low<.06,label+" holds a constant road speed without Shift")
		verify(peak<=target+.02 and delta<.16 and float(samples[0])>.0 and float(samples[0])<target*3.,label+" eases up to cruise without overshoot")
		verify(GameData.boost==charge and not driver.is_boosting,label+" normal travel uses no boost")
		if DisplayServer.get_name()!="headless":await shot(label+"_cruise")
		key(KEY_SHIFT)
		await frames(37)
		var raised:float=ride.speed
		key(KEY_SHIFT,false)
		verify(raised>target+3. and (bike or driver.is_boosting),label+" Shift increases speed")
		var last:=raised
		var smooth:=true
		for j in 122:
			await frames(1)
			smooth=smooth and ride.speed<=last+.008 and last-ride.speed<.234
			last=ride.speed
		print("COAST ",label," boost_kmh=",raised*3.6," return_kmh=",last*3.6," position=",ride.position)
		verify(smooth and absf(last-target)<.12,label+" releasing Shift returns smoothly to cruise with W held")
		key(KEY_W,false)
		await frames(16)
		verify(ride.speed<target-.45 and ride.speed>1.,label+" releasing W coasts")
		key(KEY_SPACE)
		await frames(43)
		verify(absf(ride.speed)<.01,label+" brake brings the vehicle to rest")
		key(KEY_SPACE,false)
		key(KEY_S)
		await frames(42)
		key(KEY_S,false)
		verify(ride.speed<-.91,label+" reverse remains available")
		key(KEY_SPACE)
		await frames(42)
		key(KEY_SPACE,false)
	print("CRUISE failures=",failures)
	game.close_game(1 if failures else 0)

func carry_view(label:String)->void:
	# Follow the actual movement and grip targets from the other side.
	# A temporary inspection lens leaves the gameplay camera untouched.
	var lens:=Camera3D.new()
	hero.model_root.add_child(lens)
	lens.position=Vector3(-2.39,1.117,-2.614)
	lens.look_at(hero.position+Vector3.UP*.948)
	lens.fov=36.
	lens.current=true
	game.hud.hide()
	await shot(label)
	hero.camera.current=true
	game.hud.show()
	lens.queue_free()

func check_carry(label:String,switching:=false)->void:
	# Bone attachments see the final skinned pose, including the reach for
	# the belt, the support hand and the forward lean of a sprint.
	var rig:=hero.weapon
	var sockets:Array[BoneAttachment3D]=[]
	var last:Array[Vector3]=[]
	for arm in hero.pose.arm_lengths:
		for bone in [arm.c,arm.b]:
			var socket:=BoneAttachment3D.new()
			hero.pose.skeleton.add_child(socket)
			socket.bone_idx=bone
			sockets.append(socket)
			last.append(hero.to_local(socket.global_position))
	var single:=false
	var continuous:=true
	var step:=[.0,.0]
	var error:=.0
	var pitch:=-INF
	if switching:
		var before:=GameData.weapon_drawn
		tap(KEY_Z)
		verify(GameData.weapon_drawn!=before and not GameData.pad.fire(),"Z changes the carry state and clears the trigger")
	for frame in (27 if switching else 43):
		await get_tree().physics_frame
		continuous=continuous and rig.gun.visible!=rig.holster.visible
		single=single or (rig.gun.visible and not rig.get_node("Brace").visible)
		for j in sockets.size():
			var at:=hero.to_local(sockets[j].global_position)
			if frame>0:step[j%2]=maxf(step[j%2],at.distance_to(last[j]))
			last[j]=at
		error=maxf(error,hero.pose.grip_error)
		pitch=maxf(pitch,hero.cam_pivot.global_basis.y.dot(-rig.global_basis.z))
	for socket in sockets:socket.free()
	print("ARMS ",label," largest wrist / elbow step ",step)
	verify(step[0]<.179 and step[1]<.19,label+" no wrist or elbow pop")
	if switching:
		verify(step[0]>.01 and continuous and single,"one visible sidearm and a one-handed stage between belt and two-handed grip")
	else:
		print("CARRY ",label," worst wrist error ",error," muzzle elevation ",rad_to_deg(asin(clampf(pitch,-1.,1.))))
		verify(error<.035 and pitch<-.12,label+" holds both hands on a lowered weapon")

func roam_check()->void:
	var graphics:=DisplayServer.get_name()!="headless"
	await frames(36)
	await transfer()
	hero.activate_at(Vector3(78.,.0,203.),.0)
	GameData.time_of_day=15.776
	GameData.weather_index=0
	game.world.apply_atmosphere(GameData.time_of_day,GameData.weather_index)
	await frames(27)
	verify(not GameData.in_tank and not GameData.weapon_drawn and not hero.weapon.visible,"start walking with hands free")
	var rounds:=GameData.hand_ammo
	var wide:=hero.camera.fov
	var here:=hero.position
	key(KEY_W)
	await frames(41)
	verify(hero.current_clip=="Walk_Loop" and hero.speed>1.42 and hero.speed<2.1 and here.distance_to(hero.position)>.8,"W walks upright at a pedestrian pace")
	if graphics:await shot("unarmed_walk")
	key(KEY_SHIFT)
	await frames(39)
	verify(hero.speed>6. and not hero.weapon.visible and hero.current_clip=="Sprint_Loop","hands-free run")
	if graphics:
		await shot("unarmed_run")
		await carry_view("stride_free")
	key(KEY_W,false)
	key(KEY_SHIFT,false)
	await frames(36)
	var bearing:=hero.yaw
	mouse(MOUSE_BUTTON_RIGHT,true)
	await frames(29)
	pan(Vector2(137.,.0))
	await frames(3)
	print("FOCUS ",wide," -> ",hero.camera.fov," body=",hero.yaw-bearing," view=",hero.cam_yaw-bearing)
	verify(not GameData.weapon_drawn and not hero.weapon.visible and hero.ads_t<.01 and GameData.hand_ammo==rounds,"right mouse only observes with empty hands")
	verify(hero.camera.fov<wide-6. and hero.camera.fov>wide*.69 and absf(angle_difference(hero.yaw,bearing))<.01,"narrow the lens without steering the body")
	if graphics:await shot("observe")
	mouse(MOUSE_BUTTON_RIGHT,false)
	await frames(31)
	verify(absf(hero.camera.fov-wide)<.09,"releasing focus restores normal framing")
	await check_carry("Draw",true)
	verify(GameData.weapon_drawn and hero.weapon.drawn>.99 and hero.weapon.visible,"Z draws sidearm")
	key(KEY_W)
	await frames(41)
	verify(hero.current_clip=="Jog_Fwd_Loop" and hero.speed>3.1 and hero.weapon.visible,"armed jog with a separate carry pose")
	await check_carry("Jog")
	if graphics:
		await shot("armed_jog")
		await carry_view("stride_armed")
	key(KEY_SHIFT)
	await frames(44)
	verify(hero.run_fraction>.9 and GameData.weapon_drawn and hero.weapon.visible,"keep a drawn weapon in hand while sprinting")
	await check_carry("Sprint")
	if graphics:
		await shot("armed_run")
		await carry_view("stride_lowered")
	key(KEY_SHIFT,false)
	key(KEY_W,false)
	mouse(MOUSE_BUTTON_RIGHT,true)
	await frames(33)
	verify(GameData.weapon_drawn and hero.ads_t>.98 and hero.camera.fov<39.,"right mouse aims with a drawn weapon")
	if graphics:await shot("armed_sight")
	mouse(MOUSE_BUTTON_LEFT,true)
	await check_carry("Stow",true)
	verify(not hero.weapon.visible and not GameData.weapon_drawn and hero.ads_t<.01 and GameData.hand_ammo==rounds,"Z holsters while observing and cancels pending fire")
	mouse(MOUSE_BUTTON_LEFT,false)
	mouse(MOUSE_BUTTON_RIGHT,false)
	tap(KEY_V)
	await frames(20)
	mouse(MOUSE_BUTTON_RIGHT,true)
	await frames(25)
	verify(hero.first_person and not GameData.weapon_drawn and hero.ads_t<.01 and hero.camera.fov<wide-6.,"first-person observation stays unarmed")
	if graphics:await shot("inspect")
	mouse(MOUSE_BUTTON_RIGHT,false)
	tap(KEY_G)
	await frames(22)
	verify(hero.weapon.visible and GameData.hand_ammo==rounds,"G remains a safe alternative")
	tap(KEY_Z)
	tap(KEY_V)
	await frames(26)
	verify(not hero.weapon.visible and not GameData.weapon_drawn and not hero.first_person,"leave both views with hands free")
	tap(KEY_Z)
	await frames(8)
	verify(hero.weapon.gun.visible and not hero.weapon.holster.visible,"draw can be interrupted after lifting the gun")
	tap(KEY_Z)
	await frames(14)
	verify(not hero.weapon.visible and hero.weapon.holster.visible and GameData.hand_ammo==rounds,"reversing a draw returns the sidearm without firing")
	# The stock sits closer to the shoulder than a pistol grip. Check the
	# elbow through a full running stride with each of the longer weapons.
	for id in ["shotgun","rifle","rail_p"]:
		GameData.acquire("hand",id)
		GameData.equip("hand",id)
		hero.activate_at(Vector3(78.,.0,203.),.0)
		await frames(7)
		tap(KEY_Z)
		key(KEY_W)
		key(KEY_SHIFT)
		await frames(43)
		verify(hero.weapon.id==id and hero.run_fraction>.92,id+" ready during sprint")
		await check_carry(id)
		key(KEY_SHIFT,false)
		key(KEY_W,false)
		tap(KEY_Z)
		await frames(27)
		verify(not hero.weapon.visible and not GameData.weapon_drawn,id+" returns to hands free")
	print("ROAM failures=",failures)
	game.close_game(1 if failures else 0)
