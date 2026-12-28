extends Node3D

## 主入口：串联世界、红狼战车、徒步红狼、实时战斗、HUD 与城镇设施交互
## 验证入口 --drive-check 和 --survey 共用游玩场景和输入。

var world: WorldBuilder
var tank: TankController
var foot: FootController
var bike:Courier
var combat: CombatSystem
var hud: HudController
var pause_menu:=preload("res://scripts/pause_menu.gd").new()

var cycle_time:=false
var _mount_pending := false
var _closing:=false
var _preparing_views:=false
var _playing:=false
var _save_in:=75.
var _shot_dir: String = ""

func _notification(what: int) -> void:
	if what == NOTIFICATION_WM_CLOSE_REQUEST:
		close_game()
	if what!=NOTIFICATION_APPLICATION_FOCUS_OUT and what!=NOTIFICATION_APPLICATION_FOCUS_IN:return
	if not _playing or Journey.testing or _closing:return
	if what==NOTIFICATION_APPLICATION_FOCUS_OUT:
		if hud.modal_open:GameData.pad.reset_pointer()
		else:pause_menu.open()
	elif what==NOTIFICATION_APPLICATION_FOCUS_IN:
		GameData.pad.update_pointer()

func close_game(status := 0) -> void:
	if _closing:return
	_closing=true
	if _playing:GameData.pad.stop_pulse()
	if _playing and not Journey.testing:
		if not Journey.save(self,Journey.AUTO):push_error("无法保存当前行程")
	set_process_unhandled_input(false)
	set_physics_process(false)
	# Stop independent world emitters before the mixer drains. No controller
	# or timer-driven mechanism should restart them during shutdown.
	process_mode=Node.PROCESS_MODE_DISABLED
	for kind in ["AudioStreamPlayer3D","AudioStreamPlayer"]:
		for player in find_children("*",kind,true,false):
			player.stop()
	SoundEngine.stop_all()
	var stopped:=Time.get_ticks_usec()
	if _preparing_views:
		# Do not tear down the render objects out from under queued work.
		get_viewport().disable_3d=true
		while _preparing_views:await get_tree().process_frame
	# The mixer runs on wall time even during accelerated replays. Let it
	# consume the final stops, with a bound for a suspended audio device.
	while true:
		await get_tree().process_frame
		var elapsed:=(Time.get_ticks_usec()-stopped)*.000001
		if elapsed>=.35 or elapsed>AudioServer.get_time_since_last_mix()+.001:break
	await get_tree().process_frame
	get_tree().quit(status)

func _ready() -> void:
	get_tree().auto_accept_quit = false
	set_process_unhandled_input(false)
	set_physics_process(false)
	get_viewport().disable_3d=true
	add_child(pause_menu)
	var args:=OS.get_cmdline_user_args()
	var start:=Time.get_ticks_msec()
	var record:=Journey.begin()
	if Journey.testing:
		_shot_dir=ProjectSettings.globalize_path("res://shots")
		# A batch assigns each route its own directory. The same camera
		# name can occur in several different locations on those routes.
		for argument in args:
			if argument.begins_with("--shot-dir="):
				_shot_dir=argument.trim_prefix("--shot-dir=")
		if DirAccess.make_dir_recursive_absolute(_shot_dir)!=OK:
			push_error("Unable to create capture directory "+_shot_dir)
			close_game(1)
			return
	# Select the final sample count before creating any renderable geometry.
	GameData.prefs.apply_viewport(get_viewport())
	var loading:=preload("res://scripts/loading_screen.gd").new()
	add_child(loading)
	await loading.begin(record)
	if _closing:return
	world = WorldBuilder.new()
	world.name = "World"
	add_child(world)
	await world.build_world(loading)
	if _closing:return
	GameData.prefs.apply(world)
	print("WORLD built ms=",Time.get_ticks_msec()-start)
	if not await loading.show_progress("检查战车装备",.91):return
	GameData.pad=DriverPad.new()

	combat = CombatSystem.new()
	combat.name = "Combat"
	add_child(combat)

	tank = TankController.new()
	tank.name = "RedWolfTank"
	add_child(tank)
	tank.setup(world, combat, GameData.START, -0.72)
	if GameData.flags.has("ribbon"):world.fort.ribbon.tie(tank.turret)
	tank.cam_yaw = 0.105
	tank.cam_pivot.rotation.y=tank.cam_yaw
	for item in world.interactables:
		if item.action=="exchange":
			preload("res://scripts/weapon_rig.gd").exchange_stock(item.building,tank.hull.stores)

	foot = FootController.new()
	foot.name = "RedWolfFoot"
	add_child(foot)
	foot.setup(world, combat)
	bike=Courier.new()
	bike.name="Courier"
	add_child(bike)
	bike.setup(world,foot)
	var reflection:=preload("res://scripts/vehicle_reflection.gd").new()
	world.add_child(reflection)
	reflection.setup(bike,tank)

	combat.setup(world, tank, foot)
	if record.has("mane"):combat.mane.restore(record.mane)
	world.watch=WorldBuilder.Watchtower.new()
	world.get_node("LadoTown/shop_wpn").add_child(world.watch)
	world.watch.build(combat)

	hud = HudController.new()
	hud.name = "HUD"
	add_child(hud)
	hud.setup(world, tank, foot, combat)
	add_child(GameData.pad)
	GameData.pad.process_mode=Node.PROCESS_MODE_DISABLED
	world.finish_shadows(foot.swim.cloth)
	SoundEngine.route_exterior(self)

	tank.camera.current = true
	if not record.is_empty():
		await Journey.prepare_landing(world,record)
		if _closing:return
		Journey.restore(self,record)

	if not await loading.show_progress("准备场景光照",.954):return
	get_viewport().disable_3d=false
	if DisplayServer.get_name()!="headless":
		var pivot:=tank.cam_pivot if tank.camera.current else foot.cam_pivot
		_preparing_views=true
		await loading.prepare_views(pivot)
		_preparing_views=false
		if not await loading.show_progress("点火出发",1.):return
		if args.has("--startup-check"):
			await capture_frame()
			_save_shot("on_route.png")
	loading.queue_free()
	if _closing:return
	var static_review:=args.has("--survey") and (args.has("--photos") or args.has("--clearance"))
	if not static_review:GameData.pad.process_mode=Node.PROCESS_MODE_ALWAYS
	set_physics_process(not static_review)
	set_process_unhandled_input(not static_review)
	_playing=true
	print("START ready ms=",Time.get_ticks_msec()-start)
	if args.has("--startup-check"):
		await get_tree().physics_frame
		if DisplayServer.get_name()!="headless":
			# The loading artwork can render even if the first 3D pass
			# failed. Inspect both sides of the handoff, with no input.
			for i in 12:await get_tree().process_frame
			await capture_frame()
			if is_instance_valid(loading) or not tank.camera.current:
				push_error("Startup never handed the viewport to the player")
				close_game(1)
				return
			if not _save_shot("first_drive.png"):return
			print("STARTUP failures=0")
		close_game()
		return
	if not static_review:
		# Loading can finish after the player has switched applications.
		# Wait for a deliberate resume in that case.
		if Journey.testing or get_window().has_focus():
			GameData.pad.reset_pointer()
		else:
			pause_menu.open()
		var tip:="鼠标转镜  ·  右键瞄准  ·  左键开火  ·  Esc 释放鼠标" if GameData.prefs.values.direct_look else "左键拖动环视  ·  右键瞄准  ·  J 开火"
		if GameData.in_tank and GameData.prefs.values.view_drive:tip="W 跟随视线  ·  "+tip
		if bike.occupied:tip="W 巡航  ·  Shift 加速  ·  空格刹车  ·  F 下车"
		elif not GameData.in_tank:
			if not foot.swim.free_hands():tip="W 游动  ·  Shift 加速  ·  靠近梯子按 E 攀爬"
			elif GameData.weapon_drawn:tip="W 小跑  ·  Shift 疾跑  ·  Z 收枪  ·  右键瞄准"
			else:tip="W 行走  ·  Shift 跑步  ·  Z 拔枪  ·  右键观察"
		if not Journey.notice.is_empty():tip=Journey.notice+"\n"+tip
		hud.show_toast(tip+"  ·  F1 指南")
	if args.has("--capture-shots") or args.has("--drive-check") or args.has("--survey"):
		if args.has("--survey"):add_child(preload("res://tests/survey.gd").new())
		else:add_child(preload("res://tests/play_check.gd").new())

func _unhandled_input(event: InputEvent) -> void:
	if hud.studio.visible:
		if hud.studio.navigate(event):hud.close_modal()
		return
	if hud.spyglass.visible:
		if event is InputEventKey and event.pressed and not event.echo and event.keycode==KEY_ENTER:
			hud.mark_location(hud.spyglass.landmark())
		elif hud.spyglass.navigate(event):hud.close_modal()
		return
	if (foot.boarding.active or foot.vault.active and event is InputEventKey) and not (event is InputEventKey and event.keycode in [KEY_ESCAPE,KEY_F5,KEY_F9]):return
	if hud.paper.visible:
		if hud.paper.navigate(event):hud.close_modal()
		return
	if hud.conversation.visible or hud.sheet.visible or hud.east.visible:
		if event is InputEventKey and event.pressed and not event.echo and event.keycode in [KEY_E,KEY_ESCAPE,KEY_ENTER,KEY_SPACE,KEY_TAB]:
			hud.close_modal()
		elif event is InputEventMouseButton and event.pressed and event.button_index==MOUSE_BUTTON_LEFT:
			hud.close_modal()
		return
	if event is InputEventMouseMotion:
		if hud.modal_open:
			return
		GameData.pad.mouse_pan(event.screen_relative)

	elif event is InputEventMouseButton or event is InputEventGesture:
		if hud.modal_open:
			return
		var steps:=preload("res://scripts/player_camera.gd").zoom_steps(event)
		if steps!=.0:
			if GameData.in_tank:tank.handle_zoom(.8*steps)
			else:foot.handle_zoom(.5*steps)


	elif event is InputEventKey and event.pressed and not event.echo:
		if hud.field_map.visible:
			if event.keycode in [KEY_ESCAPE,KEY_N,KEY_TAB]:
				hud.close_modal()
			else:
				hud.field_map.navigate(event.keycode)
			return
		if hud.modal_open and event.keycode not in [KEY_ESCAPE,KEY_TAB,KEY_F1]:
			return
		if foot.ladder.active and event.keycode in [KEY_SPACE,KEY_E]:
			foot.ladder.release(foot)
			return
		if event.keycode in [KEY_Z,KEY_G]:
			GameData.pad.toggle_hand_weapon()
			return
		if (foot.ladder.active or world.occupied_lift()) and event.keycode in [KEY_F,KEY_E,KEY_R,KEY_SPACE]:return
		if not GameData.in_tank and not foot.swim.free_hands() and event.keycode in [KEY_F,KEY_R,KEY_SPACE]:return
		if bike.occupied and event.keycode in [KEY_SPACE,KEY_R,KEY_Q]:return
		if event.keycode==KEY_J:GameData.pad.press_trigger(&"",KEY_J)
		if GameData.in_tank:
			match event.keycode:
				KEY_Q,KEY_K:GameData.pad.press_trigger(&"mg",event.keycode)
				KEY_R:GameData.pad.press_trigger(&"se",KEY_R)
		match event.keycode:
			KEY_N:
				if not hud.modal_open: hud.open_map()
			KEY_ESCAPE:
				if hud.modal_open:
					hud.close_modal()
				else:
					pause_menu.open()
			KEY_F5:
				if Journey.save(self,Journey.MANUAL):hud.show_toast("已记录当前行程    ·    F9  读取")
				else:hud.show_toast("无法记录行程，请检查磁盘可用空间")
			KEY_F9:
				pause_menu.open("load")
			KEY_F1:
				if hud.modal_open:
					hud.close_modal()
				else:
					hud.open_guide()
			KEY_F3:
				hud.lbl_perf.visible = not hud.lbl_perf.visible
			KEY_H:
				if GameData.in_tank:tank.toggle_view(TankController.View.CUPOLA)
			KEY_V:
				if GameData.in_tank:
					tank.toggle_view(TankController.View.OPTICS)
				else:
					foot.first_person = not foot.first_person
					if bike.occupied:foot.cam_pitch=-.266 if foot.first_person else -.135
			KEY_L:
				if GameData.in_tank:tank.hull.set_lights(not tank.hull.lights[0].visible)
				elif bike.occupied:bike.set_lamp(not bike.lamp.visible)
				else:foot.torch.visible=not foot.torch.visible
			KEY_Q:
				if not GameData.in_tank:
					foot.shoulder *= -1
			KEY_F:
				if not hud.modal_open:
					_mount_pending = true
			KEY_SPACE:
				if not GameData.in_tank:foot.jump()
			KEY_R:
				if not GameData.in_tank:foot.weapon.reload()
			KEY_E:
				if bike.occupied or bike.reachable():_mount_pending=true
				elif not hud.modal_open:_try_interact()
			KEY_TAB:
				if hud.modal_open:
					hud.close_modal()
				else:
					_open_equip_menu()
			KEY_3,KEY_4:
				if not hud.modal_open: _field_repair(event.keycode==KEY_3)
			KEY_1:
				GameData.weather_index = (GameData.weather_index + 1) % GameData.WEATHERS.size()
				world.apply_atmosphere(GameData.time_of_day, GameData.weather_index)
				hud.show_toast("天气切换：%s" % GameData.WEATHERS[GameData.weather_index])
			KEY_2:
				GameData.time_of_day = wrapf(GameData.time_of_day + 2.5,.0,24.)
				world.apply_atmosphere(GameData.time_of_day, GameData.weather_index)
				hud.show_toast("%02d:%02d"%[int(GameData.time_of_day),int(GameData.time_of_day*60.)%60])
			KEY_T:
				cycle_time=not cycle_time
				hud.show_toast("昼夜流转已开启" if cycle_time else "已固定当前时刻")
			KEY_M:
				SoundEngine.toggle_mute()
				hud.show_toast("已静音" if SoundEngine.muted else "已开启音效")

func _physics_process(dt: float) -> void:
	if not Journey.testing:
		_save_in-=dt
		if _save_in<=0:
			if not Journey.save(self,Journey.AUTO):hud.show_toast("无法保存行程，请检查本机可用空间")
			_save_in=75.
	if _mount_pending:
		GameData.pad.reset_pointer()
		_mount_pending = false
		if not hud.modal_open:_toggle_mount()
	# Walking, driving and simulation stay live with a free pointer.
	var active:=not hud.modal_open
	var enclosed:=GameData.in_tank and tank.view!=TankController.View.CHASE and not tank.orbit and not foot.boarding.active
	SoundEngine.soundscape(world,tank.position if GameData.in_tank else foot.position,dt,active,enclosed)
	if combat.mane.active and combat.mane.rumble.stream_paused==active:combat.mane.rumble.stream_paused=not active
	if not active:
		SoundEngine.drive(dt,tank,.0,.0,true)
		hud.step_hud(dt,"")
		return
	if cycle_time:
		GameData.time_of_day=fposmod(GameData.time_of_day+dt/75.,24.)
		if absf(world.last_hour-GameData.time_of_day)>.025:
			world.apply_atmosphere(GameData.time_of_day,GameData.weather_index)
	if not foot.boarding.active:GameData.pad.turn(dt)
	tank.step_tank(dt,GameData.in_tank and not foot.boarding.active)
	if foot.boarding.active:
		foot.boarding.step(dt)
		world.residents.step(dt,foot.model_root.global_position,false)
		combat.step_combat(dt)
		hud.step_hud(dt,"")
		return
	bike.step(dt)
	world.mine.step(dt,foot)
	world.ropeway.step(dt,foot)
	world.city.garden.step(dt,foot)
	var riding:=bike.occupied or world.occupied_lift()!=null
	var walking:=not GameData.in_tank and not riding
	foot.step_foot(dt,walking)
	world.residents.step(dt,tank.position if GameData.in_tank else foot.position,walking)
	combat.step_combat(dt)
	if foot.ladder.active:
		hud.step_hud(dt,"松手")
		return
	if riding or foot.vault.active:
		hud.step_hud(dt,"")
		return

	if (tank.zoom if GameData.in_tank else foot.ads_t)>0.2:
		hud.step_hud(dt,"")
		return
	var nearest = _find_nearest_interactable()
	var prompt := ""
	var key:="E"
	if not foot.swim.free_hands():
		hud.step_hud(dt,nearest.label if nearest else "")
		return
	if bike.reachable():
		prompt="骑上邮运摩托"
		if GameData.pad.using:key="F"
	elif nearest != null:
		prompt = nearest.label
		if nearest.action=="garage":
			prompt="" if world.garage.vehicle else "检修战车，补充弹药"
		if nearest.action=="depot":
			prompt="补充弹药，冲洗车身" if GameData.flags.get("pump")=="restored" else "补满主炮和火箭弹"
		if nearest.action in ["depot","wash"] and world.wash_house.clock>0.:prompt=""
		if nearest.action=="npc" and nearest.data.kind=="baker" and GameData.flags.get("mail")=="bag":
			prompt="把挂号信交给柳婶"
		if nearest.action=="locker" and GameData.flags.get("baggage")=="open":
			prompt="取走检修班的装甲包"
		if nearest.action=="garden" and not world.north.lamps.visible:prompt="检查停摆的摩天轮"
		if nearest.action=="manifest" and GameData.flags.has("last_bus") and not GameData.flags.has("ticket"):
			prompt="补打月票的最后一格"
		if nearest.action=="tape" and GameData.flags.get("power",false):
			prompt="停止播放" if world.north.recorder.playing else "播放窗边的磁带"
		if nearest.action=="lantern" and GameData.flags.get("power",false):
			prompt="关闭航标灯" if world.north.lantern.live else "接通航标灯"
		if nearest.action=="irrigate" and world.orchard.timer>0.:
			prompt="关闭果园喷灌"
		if nearest.action=="solar" and GameData.flags.has("solar"):
			prompt="断开定日镜总闸"
		if nearest.action=="soundings" and GameData.flags.has("soundings"):
			prompt="断开航道灯电闸"
		if nearest.action=="watch" and GameData.flags.has("watch"):
			prompt="断开北门警戒频段"
		if nearest.action=="pump":
			if GameData.flags.get("pump")=="cargo":
				prompt = "安装铜叶轮"
			elif GameData.flags.get("pump")=="restored":
				prompt = "喝水休息"
	elif not GameData.in_tank and foot.position.distance_to(tank.position) < 5.5:
		prompt = "登上红狼战车"
		key="F"
	hud.step_hud(dt, prompt,key)

func _toggle_mount() -> void:
	if bike.occupied:
		bike.dismount()
		return
	if bike.reachable():
		if not bike.mount():return
		hud.show_toast("RT 巡航    /    LS 加速    /    LT 刹车与倒车    /    Y 下车" if GameData.pad.using else "W 巡航    /    Shift 加速    /    空格刹车    /    F 下车")
		return
	if GameData.in_tank:
		if absf(tank.speed)>4.0:
			hud.show_toast("按住 A 制动后下车" if GameData.pad.using else "按住空格制动后下车")
			return
	elif foot.position.distance_to(tank.position)>5.5 or get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(foot.position+Vector3.UP*1.4,tank.position+Vector3.UP*1.4,1)):
		hud.show_toast("再靠近战车一些")
		return
	if not foot.boarding.begin(foot,tank):
		hud.show_toast("踏板旁空间不足，请换个位置")

func _find_nearest_interactable():
	var pos := tank.position if GameData.in_tank else foot.position
	var best = null
	var best_d := 1e9
	for item in world.interactables:
		if item.action=="ladder":
			if GameData.in_tank or foot.swim.active!=item.low:continue
			var local:Vector3=item.rail.to_local(pos)
			if (item.low and local.z>-.112) or (not item.low and local.z<.05):continue
		elif not GameData.in_tank and not foot.swim.free_hands():continue
		if GameData.in_tank and item.get("on_foot",false):
			continue
		if item.action in ["fort_aid","fort_gold"] and (GameData.flags.has(item.action) or not GameData.flags.has("breach")):continue
		if item.action=="ribbon" and (GameData.flags.has("ribbon") or not GameData.flags.has("boss_mane")):continue
		if item.action=="iron_gate" and (GameData.flags.has("breach") or GameData.in_tank and tank.iron_loaded):continue
		if item.action in ["mill","ore"] and item.label=="":continue
		if item.action=="dispatch" and GameData.flags.has("mail"):continue
		if item.action=="parcel" and (world.city.in_transit or GameData.flags.get("mail") in ["bag","received"]):continue
		if item.action in ["reserve","pharmacy"] and GameData.flags.has(item.action):continue
		if item.action=="locker" and GameData.flags.get("baggage")=="collected":continue
		if item.action=="bakery" and GameData.flags.get("bread",false):continue
		if item.action=="breaker" and GameData.flags.get("power",false):
			continue
		if item.action=="impeller" and GameData.flags.has("pump"):
			continue
		var d := pos.distance_to(item["pos"])
		if d <= item["radius"] and d < best_d:
			if item.action in ["npc","wash","relief","dispatch_board","mill","ore","irrigate","foundry","chime","paint","studio","spyglass","watch","airband","bell","solar","soundings","lantern","paper","parcel","dispatch","reserve","meal","cinema","bakery","pharmacy","radio","breaker","tape","manifest","guest_book","whistle","locker","ribbon","fort_aid","fort_gold"] or item.has("building"):
				var eye:=pos+Vector3.UP*(1.8 if GameData.in_tank else 1.41-.369*foot.crouch)
				var focus:Vector3=item.pos+Vector3.UP*(.486 if item.get("data",{}).get("animal",false) else 1.36)
				var blocked:=PhysicsRayQueryParameters3D.create(eye,focus,1)
				if get_world_3d().direct_space_state.intersect_ray(blocked):continue
			best_d = d
			best = item
	return best

func _try_interact() -> void:
	var item = _find_nearest_interactable()
	if item == null:
		return
	match item["action"]:
		"ladder":
			if not foot.ladder.begin(foot,item):hud.show_toast("正对梯口，留出落脚处")
		"fort_aid","fort_gold":
			world.fort.collect(item)
		"ribbon":
			hud.modal_open=true
			hud.root.hide()
			hud.east.begin(world,tank,foot)
		"iron_gate":
			world.fort.examine()
		"garden":
			world.city.garden.board(foot,hud)
		"manifest","guest_book":
			hud.modal_open=true
			hud.root.hide()
			if item.action=="guest_book":hud.sheet.read_register()
			else:hud.sheet.read(world.city)
		"irrigate":
			world.orchard.toggle()
		"watch":
			world.watch.link(hud)
		"dispatch_board":
			hud.modal_open=true
			hud.root.hide()
			hud.dispatch.inspect()
		"relief":
			hud.modal_open=true
			hud.root.hide()
			hud.survey_table.inspect(foot.position)
		"studio":
			hud.modal_open=true
			hud.root.hide()
			hud.studio.sit()
		"spyglass":
			hud.modal_open=true
			hud.root.hide()
			hud.spyglass.begin(item)
			GameData.pad.update_pointer()
		"mill":
			world.concentrator.start(hud)
		"ore":
			world.concentrator.collect(hud)
			world.foundry.update_prompt()
		"rope":
			world.ropeway.use(foot,item.cab)
		"cage":
			world.mine.use(foot)
		"reserve":
			world.mine.connect_power(hud)
		"pharmacy":
			item.tin.hide()
			GameData.flags.pharmacy=true
			GameData.capsules+=2
			GameData.notify_stats()
			SoundEngine.play_sfx("chime")
			hud.show_banner("急救药箱    ·    回复胶囊 × 2","盒盖上夹着一张字条。去东边送药的司机，过山口前记得回来报个平安。")
		"bakery":
			var note:="面包纸是张旧电影票。背面写着「今晚七点，水塔西边，给你留了靠过道的座儿。」"
			if GameData.hero_hp==GameData.hero_mhp:
				hud.show_banner("先给下一个过路人留着吧",note,Color("#f9d591"))
				return
			GameData.hero_hp=GameData.hero_mhp
			GameData.flags.bread=true
			item.bread.hide()
			GameData.notify_stats()
			SoundEngine.play_sfx("chime",-9.)
			hud.show_banner("还热着的面包　·　生命值已恢复",note,Color("#f9d591"))
		"cinema":
			world.cinema.toggle(world)
		"locker":
			world.terminal.open_locker(hud)
		"whistle":
			world.terminal.blow_horn(hud)
		"breaker":
			world.north.restore_power()
			hud.show_banner("北岸家属区　·　恢复供电","对面那栋楼的窗子亮了。上二楼，进西边的屋子。",Color("#ecd195"))
		"lantern":
			world.north.lantern.toggle(hud)
		"tape":
			world.north.play_tape(hud)
		"meal":
			GameData.hero_hp=GameData.hero_mhp
			GameData.notify_stats()
			SoundEngine.play_sfx("chime",-9.)
			var news:="进山口前记得停车。听见雷达响，那门炮就已经看见你了。"
			if GameData.flags.get("boss_cannon",false):
				news="刚才有辆运水车打东边过来。三年了，总算有人走这条路。"
			if GameData.flags.get("pump")=="restored":
				news="尝尝，今天的汤用的是波布送来的井水。"
			hud.show_banner("拾荒者食堂　·　生命值已恢复",news,Color("#f1c788"))
		"radio","inn","bounty","shop_item","souk":
			hud.open_counter(item)
		"impeller":
			GameData.flags["pump"] = "cargo"
			item.part.hide()
			SoundEngine.play_sfx("chime")
			hud.show_banner("最后一船备件","把这枚铜叶轮装到波布镇风车下的取水阀上。",Color("#f3b657"))
		"pump":
			if GameData.flags.get("pump")=="restored":
				GameData.hero_hp = GameData.hero_mhp
				GameData.notify_stats()
				hud.show_toast("清水已装满，生命值恢复")
			elif GameData.flags.get("pump")=="cargo":
				GameData.flags["pump"] = "restored"
				world.springs.refresh(true)
				GameData.gold += 800
				GameData.notify_stats()
				SoundEngine.play_sfx("chime")
				hud.show_banner("波布来水了","井底沉了三年的沙子终于冲出来了。商队酬金 800 G",Color("#81d9d3"))
			else:
				hud.show_banner("一口干井","阀上留着机修工的纸条。铜叶轮已到断潮港，去栈桥尽头的绞盘取。",Color("#efc886"))
		"solar":
			world.sunworks.switch(hud)
		"soundings":
			world.soundings.switch(hud)
		"airband":
			world.flight.switch(hud)
		"bell":
			world.city.ferry.ring_watch()
		"dispatch":
			world.city.dispatch()
		"paper":
			hud.modal_open=true
			hud.root.hide()
			hud.paper.unfold()
		"parcel":
			world.city.collect(hud)
		"npc":
			hud.open_talk(item.speaker)
			world.city.deliver(item.speaker,hud)
		"foundry":
			world.foundry.use(hud)
		"chime":
			world.tower.pull()
		"paint":
			hud.open_paint()
		"garage":
			world.garage.service(tank)
			hud.show_toast("装甲已修复    ·    弹药已补满")
		"exchange":
			hud.open_arsenal("波布商会", [["gun","rail_t"],["hand","rail_p"],["se","swarm"]],true)
		"clinic":
			GameData.hero_hp = GameData.hero_mhp
			GameData.notify_stats()
			hud.show_toast("流沙诊所 · 伤势已处理，生命值已恢复")
		"wash":
			if GameData.flags.get("pump")!="restored":
				hud.show_toast("管路没有水压，风车井缺一只叶轮。")
			elif world.wash_house.start(tank,bike):
				hud.show_toast("冲洗阀已打开，八秒后自动关闭。")
		"depot":
			GameData.refill_tank()
			var washing:=world.wash_house.start(tank,bike)
			hud.show_toast("弹药已补满    ·    正在冲洗车身" if washing else "东线补给站 · 主炮和火箭弹已补满")
		"shop_tank":
			hud.open_arsenal("战车装备店", [["gun", "g105"], ["gun", "g125"], ["mg", "vulcan"], ["mg", "twin"], ["se", "swarm"], ["se", "nuke"]],true)
		"shop_wpn":
			hud.open_arsenal("武器枪械店", [["hand", "shotgun"], ["hand", "rifle"], ["hand", "rail_p"]],true)

func _field_repair(medicine:bool)->void:
	if medicine:
		if GameData.hero_hp==GameData.hero_mhp:
			hud.show_toast("生命值已满")
			return
		if GameData.ampoules>0 and (GameData.hero_mhp-GameData.hero_hp>80 or GameData.capsules==0):
			GameData.ampoules-=1
			GameData.hero_hp=mini(GameData.hero_mhp,GameData.hero_hp+250)
			hud.show_toast("使用强效回复剂　剩余 %d 支"%GameData.ampoules)
		elif GameData.capsules>0:
			GameData.capsules-=1
			GameData.hero_hp=mini(GameData.hero_mhp,GameData.hero_hp+80)
			hud.show_toast("服用回复胶囊　剩余 %d"%GameData.capsules)
		else:
			hud.show_toast("没有胶囊了，去道具店或香料行补给")
			return
	else:
		if not GameData.in_tank:
			hud.show_toast("登车后才能修补战车")
			return
		if GameData.tank_sp==GameData.tank_msp:
			hud.show_toast("战车装甲完好")
			return
		if GameData.armor_packs<=0:
			hud.show_toast("没有装甲包了，去拉多镇补给")
			return
		GameData.armor_packs-=1
		GameData.tank_sp=mini(GameData.tank_msp,GameData.tank_sp+250)
		hud.show_toast("更换装甲片　剩余 %d 包"%GameData.armor_packs)
	SoundEngine.play_sfx("chime",-8.)
	GameData.notify_stats()

func _open_equip_menu() -> void:
	var rows:=[]
	for kind in (["gun","mg","se","hand"] if GameData.in_tank else ["hand","gun","mg","se"]):
		for id in GameData.inventory[kind]:
			rows.append([kind,id])
	hud.open_arsenal("红狼装备库",rows,false)

# Capture paths only. A covered Metal window can stop sending frame_post_draw
# while the scene tree keeps stepping. Wait on the tree and force an offscreen
# draw if no presentation took place during one complete process tick.
func capture_frame()->void:
	var rendered:=Engine.get_frames_drawn()
	await get_tree().process_frame
	if Engine.get_frames_drawn()==rendered:await get_tree().process_frame
	if Engine.get_frames_drawn()==rendered:
		RenderingServer.force_draw(false,1./60.)

static func _has_scene(img:Image)->bool:
	# A healthy HUD can conceal an entirely missing 3D pass. Sample away
	# from all four HUD edges, the central reticle and any scope mask.
	var lit:=0
	for y in range(5,15):
		for x in range(5,19):
			if x in range(10,14) and y in range(8,12):continue
			var shade:=img.get_pixel(floori((x+.5)*img.get_width()/24.),floori((y+.5)*img.get_height()/20.))
			if shade.v>.012:
				lit+=1
				if lit>=8:return true
	return false

func _save_shot(filename: String) -> bool:
	var img := get_viewport().get_texture().get_image()
	var full := _shot_dir.path_join(filename)
	var error := img.save_png(full)
	if error != OK:
		push_error("Screenshot failed: "+error_string(error))
		close_game(1)
		return false
	if not _has_scene(img):
		push_error("No rendered scene behind HUD in "+full)
		close_game(1)
		return false
	print("SAVED_SHOT: ", full)
	return true
