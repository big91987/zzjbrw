extends Node

## Repeatable visual checks using the two actual player cameras.
@onready var game := get_parent()
@onready var hero: FootController = game.foot
@onready var world: WorldBuilder = game.world
var failures := 0
var still_camera:=false

func _input(event: InputEvent) -> void:
	if event is InputEventMouseMotion:
		get_viewport().set_input_as_handled()

func set_atmosphere(hour: float, weather: int) -> void:
	# Keep the player's watch, weather icon and reflections on the same time.
	GameData.time_of_day=hour
	GameData.weather_index=weather
	world.apply_atmosphere(hour,weather)

func picture(file: String, frames := 18) -> void:
	if still_camera:
		# No input, locomotion, enemy AI or projectile simulation during
		# stills. Keep the real camera, atmosphere, shadows and reflections.
		hero._camera(.25,Vector3(cos(hero.cam_yaw),0.,-sin(hero.cam_yaw)))
		game.hud.step_hud(.25,"")
	for i in frames:
		await get_tree().process_frame
	if DisplayServer.get_name()=="headless":return
	await game.capture_frame()
	if still_camera:
		var view:=get_viewport()
		print("LENS ",file,
			" visible=",view.get_render_info(Viewport.RENDER_INFO_TYPE_VISIBLE,Viewport.RENDER_INFO_DRAW_CALLS_IN_FRAME),
			" faces=",view.get_render_info(Viewport.RENDER_INFO_TYPE_VISIBLE,Viewport.RENDER_INFO_PRIMITIVES_IN_FRAME),
			" shadows=",view.get_render_info(Viewport.RENDER_INFO_TYPE_SHADOW,Viewport.RENDER_INFO_DRAW_CALLS_IN_FRAME),
			" shadow_faces=",view.get_render_info(Viewport.RENDER_INFO_TYPE_SHADOW,Viewport.RENDER_INFO_PRIMITIVES_IN_FRAME),
			" water=",int(world.water.mirror.render_target_update_mode!=SubViewport.UPDATE_DISABLED))
		print("VIEW ",file," draws=",RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME),
			" primitives=",RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME),
			" texture_bytes=",RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TEXTURE_MEM_USED))
	if not game._save_shot(file+".png"):failures+=1

# Both shots down the culvert are framed by the same shaded deck and
# girder. Measure the outfall and pool between them, in the 80 × 45 grid.
const OUTFALL:=Rect2i(32,12,16,24)
func shore(file: String,x: float,z: float,bearing: float, pitch: float,weather: int,area:=Rect2i(8,6,64,33)) -> void:
	hero.activate_at(Vector3(x,0,z),deg_to_rad(bearing))
	hero.cam_pitch = deg_to_rad(pitch)
	GameData.weather_index = weather
	set_atmosphere(GameData.time_of_day,weather)
	await picture(file)
	# A geometrically correct mirror can still be hidden by a branch across
	# the lens. Sample these daylight shores away from the UI, including
	# the standing view inside the low boughs above the reservoir.
	if DisplayServer.get_name()!="headless":
		var view:=get_viewport().get_texture().get_image()
		var dark:=0
		var total:=0
		for row in range(area.position.y,area.end.y):
			var py:=floori((row+.5)*view.get_height()/45.)
			for col in range(area.position.x,area.end.x):
				var px:=floori((col+.5)*view.get_width()/80.)
				if view.get_pixel(px,py).v<.06:dark+=1
				total+=1
		var covered:=float(dark)/total
		print("SHORE ",file," dark=",covered," samples=",total)
		expect(covered<.15,"open view across the water at "+file)
	var water := world.water
	var camera := hero.camera.get_camera_transform()
	var reflected := water.reflected.global_position
	var diff := reflected.distance_to(Vector3(camera.origin.x,2.0*world.water_y-camera.origin.y,camera.origin.z))
	if diff>0.07 or water.mirror.render_target_update_mode==SubViewport.UPDATE_DISABLED:
		push_error("Missing or misaligned reflection in "+file)
		failures += 1
	print(file,"  player=",hero.position,"   mirror error m=",diff)

func across_street() -> void:
	for node in game.find_children("*","Label3D",true,false):
		push_error("Unexpected floating sign at "+str(node.get_path()))
		failures += 1
	for item in world.interactables:
		if not item.has("building"): continue
		var shop: Node3D = item.building
		var side := -6.0 if item.action in ["inn","shop_tank","garage"] else 5.84
		var dist: float = item.door + (11.7 if item.action=="bounty" else 10.3)
		var at := shop.to_global(Vector3(side,0,dist))
		hero.activate_at(at,shop.rotation.y+atan2(side,dist-item.door+2.3))
		hero.cam_pitch = deg_to_rad(11 if item.action!="bounty" else 17)
		await picture(item.action+"_street",22)
	hero.activate_at(Vector3(-150,4,90),-.104)
	hero.cam_pitch = .134
	await picture("highstreet")
	hero.activate_at(Vector3(-149.7,4,44),PI-.07)
	hero.cam_pitch = .106
	await picture("checkpoint")
	hero.activate_at(Vector3(-147.5,4,86),PI-.3)
	hero.cam_pitch=.081
	await picture("salvage_row")
	await landscape(148,22,210,9,"bobu_entry")
	await landscape(161,42,211,6,"gateway_market")
	await landscape(165,55,69,7,"market")
	await landscape(155.15,54.82,34,-6,"spice")
	await landscape(167,73,112,4,"carriers")
	await landscape(151,100,328,8,"southern_arch")
	hero.activate_at(Vector3(173.35,5,69.6),1.174)
	hero.cam_pitch=.118
	await picture("well")
	hero.activate_at(Vector3(160.38,5,43.92),-2.57)
	hero.cam_pitch=.109
	await picture("caravan")
	hero.activate_at(Vector3(-144,4,91),.64)
	hero.cam_pitch=.105
	set_atmosphere(GameData.time_of_day,1)
	await picture("traders")

func walk_to(limit: Callable, frame_limit: int, key:=KEY_W) -> void:
	var press := InputEventKey.new()
	press.keycode = key
	press.physical_keycode = key
	press.pressed = true
	Input.parse_input_event(press)
	Input.flush_buffered_events()
	# Waypoints are measured in metres. Leave time to reach them on foot.
	var budget:=ceili(frame_limit*3.9/FootController.WALK_SPEED)
	for tick in budget:
		await get_tree().physics_frame
		if limit.call():
			break
	press.pressed = false
	Input.parse_input_event(press)
	Input.flush_buffered_events()
	for i in 19:
		await get_tree().physics_frame

func upstairs() -> void:
	var inn := world.get_node("LadoTown/inn") as Node3D
	hero.activate_at(inn.to_global(Vector3(-7.11,0,-2.75)),inn.rotation.y+PI)
	hero.cam_pitch = .177
	await picture("at_stairs",24)
	await walk_to(func(): return inn.to_local(hero.position).z>5.31,182)
	await picture("landing")
	var pos := inn.to_local(hero.position)
	print("Landed ",pos)
	if pos.y<3.84 or pos.z<5.21:
		push_error("Unable to walk up the lodging stairs")
		failures += 1
		return
	hero.cam_yaw=inn.rotation.y-PI*.5
	hero.cam_pitch=-.043
	await picture("balcony")
	await walk_to(func(): return inn.to_local(hero.position).x>-2.426,111)
	hero.cam_yaw=inn.rotation.y
	hero.cam_pitch=-.142
	await walk_to(func(): return inn.to_local(hero.position).z<2.621,86)
	hero.cam_yaw=inn.rotation.y+.467
	await picture("guest_room")
	pos=inn.to_local(hero.position)
	print("Room ",pos)
	if pos.y<3.84 or pos.z>2.645:
		push_error("Guest room blocked")
		failures += 1
		return
	hero.cam_yaw=inn.rotation.y+PI
	await walk_to(func(): return inn.to_local(hero.position).z>5.344,94)
	hero.cam_yaw=inn.rotation.y+PI*.5
	await walk_to(func(): return inn.to_local(hero.position).x< -6.91,124)
	hero.cam_yaw=inn.rotation.y
	hero.cam_pitch=-.631
	await picture("downstairs")
	await walk_to(func(): return inn.to_local(hero.position).z< -2.441,167)
	pos=inn.to_local(hero.position)
	print("Street ",pos)
	if pos.y>.1 or pos.z> -2.41 or not hero.is_on_floor():
		push_error("Could not walk back down")
		failures += 1

func wharf() -> void:
	hero.activate_at(Vector3(-251,0,34.2),PI*.5)
	hero.cam_pitch=-.133
	await picture("jetty",36)
	await walk_to(func():return hero.position.x < -278.9,527)
	await picture("winch")
	var item = game._find_nearest_interactable()
	print("Pier position ",hero.position)
	if hero.position.x> -278.8 or hero.position.y<world.water_y+1.1 or not item or item.action!="impeller":
		push_error("No access to the recovery crane")
		failures += 1
		return
	var gold := GameData.gold
	tap_use()
	await picture("find",21)
	if GameData.flags.get("pump")!="cargo" or item.part.visible or game._find_nearest_interactable()!=null:
		push_error("Pier part should only be collectible once")
		failures += 1
	hero.cam_yaw=.342
	hero.cam_pitch=.069
	await picture("anchorage")
	hero.cam_yaw=-PI*.5
	hero.cam_pitch=-.051
	await walk_to(func():return hero.position.x> -253,494)
	if hero.position.x< -253.1:
		push_error("Could not get back to shore")
		failures += 1
	var pump := world.get_node("Bobu/pump") as Node3D
	hero.activate_at(pump.to_global(Vector3(1.427,0,-5.466)),pump.rotation.y+PI)
	hero.cam_pitch=-.336
	await picture("empty_pump")
	tap_use()
	await picture("fresh_water")
	GameData.hero_hp=55
	tap_use()
	await picture("drink")
	if GameData.flags.get("pump")!="restored" or GameData.gold!=gold+800 or GameData.hero_hp!=GameData.hero_mhp or not pump.get_node("FreshWater").visible:
		push_error("Water service, reward or repeated use failed")
		failures += 1

func tap_use(key := KEY_E) -> void:
	for state in [true,false]:
		var e := InputEventKey.new()
		e.keycode=key
		e.pressed=state
		Input.parse_input_event(e)
		Input.flush_buffered_events()

func expect(ok: bool, label: String) -> void:
	if not ok:
		failures+=1
		push_error(label)
	else:
		print("PASS ",label)

func maps() -> void:
	var hud: HudController=game.hud
	var book:=hud.field_map
	await picture("ridge",46)
	tap_use(KEY_N)
	await picture("atlas",6)
	expect(book.visible and hud.modal_open and book.page==0 and book.entries.size()==GameData.POI.size()+1 and book.entries[-1].id=="courier","open road map with parked bike")
	tap_use(KEY_RIGHT)
	await picture("lado_map",4)
	expect(book.visible and book.page==1 and book.entries.size()==11 and book.entries[8].id=="mine" and book.entries[9].id=="ropeway" and book.entries[-1].id=="courier","Lado landmarks")
	for i in 5: tap_use(KEY_DOWN)
	tap_use(KEY_ENTER)
	await picture("marked",9)
	expect(not book.visible and not hud.modal_open and book.goal.get("id")=="garage" and book.route.size()>2,"select garage route")
	tap_use(KEY_N)
	await picture("course",5)
	tap_use(KEY_LEFT)
	tap_use(KEY_DOWN)
	await picture("harbour_map",7)
	expect(book.page==3 and book.entries.size()==11 and book.entries[1].id=="press" and book.entries[9].id=="plant_bus" and book.pins[9].is_finite(),"Grey Harbour doors and tram")
	tap_use(KEY_ENTER)
	await picture("to_press",4)
	expect(book.goal.get("id")=="press" and book.route.size()>5,"route to the newspaper loading bay")
	tap_use(KEY_N)
	tap_use(KEY_LEFT)
	tap_use(KEY_LEFT)
	await picture("bobu_map",4)
	expect(book.page==2 and book.entries.size()==7 and book.entries[-1].id=="cistern","Bobu landmarks")
	var point:=book._offset+book._project(book.entries[0].pos)
	for down in [true,false]:
		var event:=InputEventMouseButton.new()
		event.position=get_viewport().get_final_transform()*point
		event.button_index=MOUSE_BUTTON_LEFT
		event.pressed=down
		Input.parse_input_event(event)
		Input.flush_buffered_events()
	await picture("to_bobu",5)
	expect(not book.visible and book.goal.get("id")=="pump" and book.route.size()>6,"select water pump by mouse")
	tap_use(KEY_N)
	await picture("caravan_route",4)
	tap_use(KEY_BACKSPACE)
	await get_tree().process_frame
	expect(not book.visible and book.goal.is_empty() and book.route.is_empty(),"clear route")
	tap_use(KEY_N)
	await get_tree().process_frame
	var at:=Vector2(-289.517,-194.527)
	for pos in [at,Vector2(317.,-212.)]:
		for down in [true,false]:
			var pin:=InputEventMouseButton.new()
			pin.position=get_viewport().get_final_transform()*(book._offset+book._project(pos))
			pin.button_index=MOUSE_BUTTON_RIGHT
			pin.pressed=down
			Input.parse_input_event(pin)
			Input.flush_buffered_events()
		await get_tree().process_frame
		expect(book.visible and book.goal.get("id")=="pin" and book.goal.pos.distance_to(at)<.9 and book.route.size()==2,"free bearing with a mouse, ignore the rim of the paper")
	tap_use(KEY_ESCAPE)
	expect(not book.visible and not hud.modal_open and Input.mouse_mode==Input.MOUSE_MODE_CAPTURED,"escape to driving")
	await picture("range_line",6)
	expect(book.goal.get("id")=="pin","closing a map preserves a free bearing")
	book.update_course(at)
	expect(book.goal.is_empty() and book.route.is_empty(),"reach custom waypoint")
	GameData.in_tank=false
	hero.camera.current=true
	hero.activate_at(world.city.to_global(Vector3(.0,0.,-16.7)),PI)
	await picture("by_tracks",3)
	tap_use(KEY_N)
	await picture("on_site",5)
	expect(book.page==3,"automatically open the district when standing in Grey Harbour")
	tap_use(KEY_DOWN)
	tap_use(KEY_ENTER)
	expect(book.goal.get("id")=="press" and book.route.size()>=5,"turn through the post square to the loading dock")
	tap_use(KEY_N)
	tap_use(KEY_RIGHT)
	for i in GameData.POI.size()-1:tap_use(KEY_DOWN)
	tap_use(KEY_ENTER)
	expect(book.goal.get("id")=="ferry" and book.route.has(GameData.POI.oldcity.pos),"use tramway to reach ferry")
	tap_use(KEY_N)
	await picture("west_line",7)
	tap_use(KEY_ESCAPE)

func road_check() -> void:
	await get_tree().physics_frame
	await get_tree().physics_frame
	var space := world.get_world_3d().direct_space_state
	var q:=PhysicsShapeQueryParameters3D.new()
	q.shape=game.tank.get_child(0).shape
	q.collision_mask=9|Courier.LAYER
	q.exclude=[world.get_node("TerrainMesh").get_child(0).get_rid()]
	# The fortification itself closes this route until the hunter clears it.
	for foe in game.combat.enemies:
		if foe.kind=="cannon":
			q.transform=Transform3D(Basis.IDENTITY,foe.node.position+Vector3.UP*.24)
			expect(not space.intersect_shape(q,1).is_empty(),"cannon blocks the pass")
			game.combat._damage_enemy(foe,foe.mhp)
	await get_tree().physics_frame
	await get_tree().physics_frame
	var blocked := {}
	var tested:=0
	var steepest:=0.
	var worst:=Vector2.ZERO
	for line in GameData.roads:
		for i in range(1,line.size()):
			var start:Vector2=line[i-1]
			var finish:Vector2=line[i]
			var direction:Vector2=start.direction_to(finish)
			var count:=ceili(start.distance_to(finish))
			for k in count+1:
				var p:=start.lerp(finish,float(k)/count)
				var h:=world.height_at(p.x,p.y)
				var tilt:=rad_to_deg(acos(clampf(world.normal_at(p.x,p.y).y,0.,1.)))
				if tilt>steepest:
					steepest=tilt
					worst=p
				q.transform=Transform3D(Basis(Vector3.UP,atan2(-direction.x,-direction.y)),Vector3(p.x,h+.264,p.y))
				tested+=1
				for hit in space.intersect_shape(q,8):
					var root: Node=hit.collider
					if not blocked.has(root) and not root.is_ancestor_of(game.tank):
						print("Obstruction ",p," at ",root.get_path())
						blocked[root]=true
	expect(steepest<18., "maximum road slope %.2f deg at %s" % [steepest,worst])
	expect(blocked.is_empty(), "clear road along "+str(tested)+" hull placements")
	for van in game.combat.enemies:
		if van.kind!="raider":continue
		var found_wall:=false
		var longest:=.0
		var start:Vector3=van.node.position
		for target in [Vector3(158,6,51),Vector3(-26,6,21),Vector3(106,9,-28)]:
			for sample in 960:
				game.combat._move_patrol(van,1./60.,target,van.node.position.distance_to(target))
				var p:Vector3=van.node.position
				longest=maxf(longest,p.distance_to(start))
				if sample%15==0:
					q.transform=Transform3D(van.node.basis,p+Vector3.UP*.29)
					found_wall=found_wall or world.road_distance(p.x,p.z)>.25 or not space.intersect_shape(q,1).is_empty()
		expect(longest>10. and not found_wall and van.moving_parts.size()==4,"wheeled patrol stays on the road and outside shops")

func weather_check() -> void:
	hero.activate_at(Vector3(-149.668,4,88.11),.018)
	hero.cam_pitch=-.113
	await picture("stove",59)
	GameData.weather_index=4
	set_atmosphere(11,4)
	await picture("cloudburst",123)
	expect(world.air.rain.emitting and world.air.roofs!=null, "rain is occluded by roofs")
	var inn:=world.get_node("LadoTown/inn") as Node3D
	hero.activate_at(inn.to_global(Vector3(-1.6,0.,.76)),inn.rotation.y+PI+.428)
	hero.cam_pitch=-.011
	await picture("shelter",116)
	hero.activate_at(Vector3(-270,0,11),deg_to_rad(81))
	hero.cam_pitch=deg_to_rad(-13)
	await picture("squall",114)
	var start:=hero.camera.global_position
	var to:=start-hero.camera.global_basis.z*27.
	var impact:Dictionary=game.combat.trace(start,to,true)
	expect(impact.get("water",false),"sight hits water before bottom")
	game.combat.spawn_shell(start,start.direction_to(to)*78.,145,4.5,true)
	await picture("splash",17)
	expect(not world.water.impacts.is_empty(),"shell kicks up a wave")
	await picture("wake",33)
	GameData.weather_index=3
	set_atmosphere(13,3)
	hero.activate_at(Vector3(179,0,72),.986)
	hero.cam_pitch=-.058
	await picture("storm",123)
	expect(world.air.dust.emitting and not world.air.rain.emitting and world.water.impacts.is_empty(), "storm switches and old wakes decay")
	set_atmosphere(10,0)
	await get_tree().process_frame
	expect(not world.air.dust.emitting and world.air.roofs==null,"precipitation disabled in clear weather")

func landscape(x:float,z:float,yaw:float,pitch:float,file:String) -> void:
	hero.activate_at(Vector3(x,0,z),deg_to_rad(yaw))
	hero.cam_pitch=deg_to_rad(pitch)
	await picture(file,26)
	var h:=world.height_at(x,z)
	if hero.camera.global_position.y<=world.water_y:
		expect(false,"underwater viewpoint at "+file)
	if Vector2(hero.position.x-x,hero.position.z-z).length()>.75:
		print("DRIFT ",file," intended ",Vector3(x,h,z)," stopped ",hero.position)
		for j in hero.get_slide_collision_count():
			var hit:=hero.get_slide_collision(j)
			print("CONTACT ",hit.get_collider().get_path()," ",hit.get_normal())
		expect(false,"camera left the observation point at "+file)
	elif absf(hero.position.y-h)>1.4:
		print("Elevated ",file,hero.position," ground ",h)

func south() -> void:
	await landscape(158,87,155,3,"salt_road")
	await landscape(147,117,155,6,"gorge")
	await landscape(119,155,194,5,"arch")
	await landscape(110,166,168,3,"caravan_wreck")
	await landscape(97,174,215,-2,"bonnet")
	await landscape(119,169,213,-8,"lost_cargo")
	await landscape(118,179,192,-3,"flats")
	await landscape(99,195,0,3,"red_sands")
	await landscape(64,172,241,3,"wash")
	await landscape(189,147,127,6,"outcrop")
	await landscape(91,226,2,4,"erg")
	await landscape(167,76,206,4,"south_gate")
	await landscape(-48,29,310,5,"kitchen")
	await landscape(68,-14,288,9,"pass")

func canteen() -> void:
	var cafe:Node3D=world.get_node("Landmarks/kitchen")
	var yaw:=rad_to_deg(cafe.rotation.y)
	for v in [[-22.28,15.31,-45.,8.,"kitchen"],[7.26,21.82,17.,8.,"forecourt"],
			[-11.141,7.561,-48.,4.,"dinette"],[-5.187,1.093,66.,-4.,"booth"]]:
		var p:=cafe.to_global(Vector3(v[0],0,v[1]))
		await landscape(p.x,p.z,yaw+v[2],v[3],v[4])
	hero.activate_at(cafe.to_global(Vector3(.21,0,8.93)),cafe.rotation.y)
	hero.cam_pitch=-.054
	await picture("pumps")
	await walk_to(func():return cafe.to_local(hero.position).z<1.68,188)
	var pos:=cafe.to_local(hero.position)
	print("Dining ",pos)
	expect(pos.z<2.16 and pos.y>.08,"walk to the counter from the pumps")
	GameData.hero_hp=51
	await picture("supper")
	tap_use()
	expect(GameData.hero_hp==GameData.hero_mhp,"travelling meal heals the hunter")
	hero.cam_yaw+=PI
	await walk_to(func():return cafe.to_local(hero.position).z>8.1,187)
	expect(cafe.to_local(hero.position).z>7.9,"exit the diner")
	set_atmosphere(18.3,1)
	await landscape(-44.1,33.3,320,7,"canteen_evening")
	set_atmosphere(GameData.time_of_day,0)

func frontier() -> void:
	var station:Node3D=world.get_node("Landmarks/battery")
	await landscape(59,-11,287,7,"pass")
	# Use the same shoulder before and after the blast. A patrol can
	# occupy the carriageway while the player visits the shelter.
	var shoulder:=Vector2(77.,-25.)
	await landscape(shoulder.x,shoulder.y,270,11,"gun_line")
	var lookout:=hero.position
	var angle:=rad_to_deg(station.rotation.y)
	for view in [[-12.88,19.65,13,"shelter_entry"],[-13.12,6.11,0,"shelter_chamber"],
			[.158,14.43,11,"rangefinder"],[16.09,17.84,4,"exhausts"]]:
		var point:=station.to_global(Vector3(view[0],0,view[1]))
		await landscape(point.x,point.z,angle,view[2],view[3])
	var console:=station.to_global(Vector3(-13.113,.184,-2.462))
	hero.activate_at(console,station.rotation.y)
	hero.position=console
	var cannon:Dictionary=game.combat.enemies.filter(func(e): return e.kind=="cannon").front()
	cannon.cd=.008
	var hp:=GameData.hero_hp
	var old:=world.radar.rotation.y
	await picture("listening",36)
	expect(hp==GameData.hero_hp and cannon.cd<.25,"blast wall shields the duty desk")
	expect(absf(old-world.radar.rotation.y)>.01,"receiver tracks the road")
	tap_use()
	expect(game.hud.modal_open,"listen to the duty tape")
	await picture("audition")
	game.hud.close_modal()
	game.combat._damage_enemy(cannon,cannon.mhp)
	old=world.radar.rotation.y
	await landscape(shoulder.x,shoulder.y,270,11,"power_cut")
	expect(hero.position.distance_to(lookout)<.25,"return to the same viewpoint above the road")
	expect(is_equal_approx(old,world.radar.rotation.y) and world.beacon.emission_energy_multiplier==0.,"radar and beacons go offline with the cannon")

func walk_segment(p:Node3D,x:float,z:float,description:String)->bool:
	var start:=p.to_local(hero.position)
	var target:=Vector2(x,z)
	var delta:=target-Vector2(start.x,start.z)
	var bearing:=delta.normalized()
	hero.cam_yaw=p.global_rotation.y+atan2(-delta.x,-delta.y)
	await walk_to(func():
		var at:=p.to_local(hero.position)
		return bearing.dot(target-Vector2(at.x,at.z))<.132,ceili(25.*delta.length())+39)
	var last:=p.to_local(hero.position)
	var clear:=target.distance_to(Vector2(last.x,last.z))<.46
	print(description," to ",last)
	if not clear:
		var hit_ahead:=KinematicCollision3D.new()
		var motion:=p.global_basis*Vector3(bearing.x,0,bearing.y)*.128
		if hero.test_move(hero.global_transform,motion,hit_ahead,.001,false,6):
			for j in hit_ahead.get_collision_count():
				print("Ahead ",hit_ahead.get_collider(j).get_path()," at ",p.to_local(hit_ahead.get_position(j)),
					" normal ",p.global_basis.inverse()*hit_ahead.get_normal(j))
		for i in hero.get_slide_collision_count():
			var hit:=hero.get_slide_collision(i)
			print("Blocked by ",hit.get_collider().get_path(), " at ", p.to_local(hit.get_position()), " normal ",hit.get_normal())
		await picture("route_blocked")
	expect(clear,description)
	return clear

func machinery()->void:
	var hall:Node3D=world.north.hall
	await landscape(-32.14,-176.847,309,9,"tenements")
	await landscape(-17.812,-175.723,146,2,"gardens")
	await landscape(-63.124,-150.278,96,17,"mains")
	await landscape(-86.415,-168.419,42,38,"stack")
	await landscape(-86.174,-141.884,72,12,"turbine_house")
	await landscape(-114.983,-133.283,355,16,"turbine_bank")
	hero.activate_at(hall.to_global(Vector3(18.71,0,0)),hall.rotation.y+PI*.5)
	hero.cam_pitch=.24
	await picture("turbine_entrance",29)
	if not await walk_segment(hall,10.843,0.,"generator door"):return
	hero.cam_pitch=.138
	await picture("rotor")
	if not await walk_segment(hall,14.015,-.322,"under the fallen roof"):return
	if not await walk_segment(hall,14.053,-4.393,"behind the bearing"):return
	hero.cam_yaw=hall.rotation.y+PI*.5
	hero.cam_pitch=.339
	await picture("steps")
	if not await walk_segment(hall,3.953,-4.383,"maintenance stair"):return
	expect(absf(hall.to_local(hero.position).y-4.369)<.074,"gallery height")
	hero.cam_yaw=hall.rotation.y+2.379
	hero.cam_pitch=-.281
	await picture("casing")
	if not await walk_segment(hall,-11.984,-4.423,"ran gallery to control room"):return
	hero.cam_yaw=hall.rotation.y-2.832
	hero.cam_pitch=-.102
	await picture("operators")
	if not await walk_segment(hall,-11.936,-.371,"between switchboards"):return
	hero.cam_yaw=hall.rotation.y-1.422
	hero.cam_pitch=-.193
	await picture("indicators")
	if not await walk_segment(hall,-11.981,2.381,"reach report desk"):return
	if not await walk_segment(hall,-14.248,2.438,"door to lookout"):return
	if not await walk_segment(hall,-14.21,4.743,"lookout"):return
	hero.cam_pitch=-.078
	hero.cam_yaw=hall.rotation.y+PI
	await picture("workers_view")
	world.north.restore_power()
	set_atmosphere(21.117,0)
	await picture("workers_night",54)
	tap_use(KEY_L)
	expect(hero.torch.visible and hero.torch.shadow_enabled,"headlamp on")
	hero.activate_at(hall.to_global(Vector3(4.537,4.369,-4.031)),hall.rotation.y+2.269,true)
	hero.cam_pitch=-.116
	await picture("turbine_night",46)
	hero.activate_at(hall.to_global(Vector3(5.991,0,4.764)),hall.rotation.y+1.009)
	hero.cam_pitch=.162
	await picture("workshop_lamp",37)
	tap_use(KEY_L)
	expect(not hero.torch.visible,"headlamp off")
	await landscape(-113.917,-135.021,355,15,"lit_turbine")

func works()->void:
	var bus:=world.city.coach
	hero.activate_at(bus.to_global(Vector3(4.036,.997,.024)),bus.rotation.y-1.63,true)
	hero.cam_pitch=-.599
	await picture("empty_clip")
	tap_use()
	await picture("waybill",31)
	expect(game.hud.sheet.visible and not game.hud.sheet.punch and not GameData.flags.has("ticket"),"read the original route before finding the pass")
	tap_use()
	expect(not game.hud.modal_open,"leave the logbook on the dash")
	var station:Node3D=world.north.station
	var building:Node3D=world.north.flats
	await landscape(-41,-149,322,12,"brick_row")
	await landscape(-34,-172.4,311,13,"block")
	await landscape(-19.512,-173.8,154,1,"last_stop")
	await landscape(-4.167,-179.573,18,14,"exposed")
	await landscape(-40.103,-174.518,84,10,"transformers")
	var capsules:=GameData.capsules
	var player:AudioStreamPlayer3D=world.north.recorder
	hero.activate_at(building.to_global(Vector3(-3.789,3.455,2.052)),0.,true)
	hero.cam_pitch=-.271
	await picture("unplugged",32)
	tap_use()
	expect(not player.playing and GameData.capsules==capsules and not world.north.lamps.visible,"no electricity before reset")
	hero.activate_at(station.to_global(Vector3(.062,0.,7.167)),station.rotation.y)
	hero.cam_pitch=.016
	await picture("switchyard",27)
	if not await walk_segment(station,.061,1.772,"walk through the sliding doors"):return
	hero.cam_pitch=-.114
	await picture("control_room")
	var item=game._find_nearest_interactable()
	expect(item!=null and item.action=="breaker","unobstructed breaker grip")
	if item==null:return
	tap_use()
	await picture("online",48)
	expect(GameData.flags.get("power",false) and world.north.breaker.rotation.x<.112 and world.north.lamps.visible and world.north.bulbs.emission_energy_multiplier>1.,"switch energizes circuit")
	expect(game._find_nearest_interactable()==null,"no repeated power reward")
	if not await walk_segment(station,0.,7.223,"leave substation"):return
	if not await walk_segment(building,-27.297,18.35,"cross service yard"):return
	if not await walk_segment(building,-.916,18.382,"walk to tower"):return
	hero.cam_pitch=.138
	hero.cam_yaw=.085
	await picture("letterboxes")
	if not await walk_segment(building,-.959,3.532,"entry portico"):return
	hero.cam_pitch=.239
	await picture("tenement")
	for i in 3:
		hero.cam_pitch=.272
		if not await walk_segment(building,-.968,-2.667,"stairs %dA"%i):return
		hero.cam_pitch=-.066
		if not await walk_segment(building,.944,-2.619,"half landing %d"%i):return
		hero.cam_pitch=.246
		if not await walk_segment(building,.953,3.613,"stairs %dB"%i):return
		var floor_level:=building.to_local(hero.position).y
		expect(absf(floor_level-(.112+(i+1)*3.34))<.086,"reached level %d"%(i+2))
		if i==0:
			hero.cam_pitch=-.166
			if not await walk_segment(building,-4.363,3.601,"second-floor doorway"):return
			await picture("kitchen_table")
			if not await walk_segment(building,-3.846,2.153,"approach the recorder"):return
			hero.cam_yaw=-.021
			hero.cam_pitch=-.287
			await picture("phonograph")
			item=game._find_nearest_interactable()
			expect(item!=null and item.action=="tape","play tape")
			var start:Basis=world.north.spools[0].basis
			tap_use()
			await picture("last_bus",58)
			expect(GameData.capsules==capsules+2 and player.playing and not start.is_equal_approx(world.north.spools[0].basis),"transport turns and first supplies")
			tap_use()
			expect(not player.playing,"stop transport")
			tap_use()
			expect(player.playing and GameData.capsules==capsules+2,"playback without duplicate supplies")
			if not await walk_segment(building,-8.952,2.416,"cross living room"):return
			hero.cam_pitch=-.095
			hero.cam_yaw=1.443
			await picture("breakfast")
			if not await walk_segment(building,-8.962,6.999,"exit onto balcony"):return
			hero.cam_yaw=PI+.005
			hero.cam_pitch=-.169
			await picture("bus_view")
			if not await walk_segment(building,-8.985,3.394,"back inside"):return
			if not await walk_segment(building,-.962,3.572,"return to stairwell"):return
		if i==1:
			hero.cam_pitch=-.103
			if not await walk_segment(building,-5.632,3.588,"shelter entrance"):return
			await picture("refuge")
			if not await walk_segment(building,-.961,3.61,"return from shelter"):return
	hero.cam_pitch=.051
	if not await walk_segment(building,-6.882,3.641,"roof access"):return
	hero.cam_yaw=2.478
	await picture("summit")
	hero.cam_yaw=.652
	hero.cam_pitch=.17
	await picture("roof_tank")
	for i in range(3,0,-1):
		hero.cam_pitch=-.366
		if not await walk_segment(building,.967,3.582,"top landing %d"%i):return
		if not await walk_segment(building,.977,-2.693,"down %dB"%i):return
		if not await walk_segment(building,-.961,-2.716,"turn %d"%i):return
		if not await walk_segment(building,-.938,3.632,"down %dA"%i):return
	hero.cam_pitch=-.082
	if not await walk_segment(building,-7.993,3.548,"laundry entry"):return
	await picture("laundry")
	if not await walk_segment(building,.042,3.677,"leave laundry"):return
	if not await walk_segment(building,0.,12.456,"exit to courtyard"):return
	expect(building.to_local(hero.position).y<.179,"returned to street")
	set_atmosphere(22.15,0)
	await landscape(-30.33,-172.146,332,12,"homecoming")
	await landscape(-41.612,-180.715,103,8,"illuminated")
	await landscape(-120,-29,7,5,"across_lake")
	set_atmosphere(13.4,0)
	await aboard_coach()

func aboard_coach()->void:
	var bus:=world.city.coach
	hero.activate_at(bus.to_global(Vector3(4.036,0.,3.027)),bus.rotation.y)
	await picture("coach_door")
	if not await walk_segment(bus,4.036,-.017,"climb the folding front stair"):return
	expect(absf(bus.to_local(hero.position).y-.997)<.09,"aboard the relief bus")
	hero.cam_yaw=bus.rotation.y-1.63
	hero.cam_pitch=-.639
	await picture("fare_machine")
	var item=game._find_nearest_interactable()
	expect(item!=null and item.action=="manifest" and GameData.flags.has("last_bus"),"tape and driver's time sheet")
	tap_use()
	await picture("month_end",53)
	expect(GameData.flags.has("ticket") and game.hud.sheet.visible and game.hud.sheet.punch,"punch the vacant place")
	tap_use(KEY_ESCAPE)
	expect(not game.hud.modal_open,"put sheet away")
	tap_use()
	await picture("driver_log",27)
	expect(game.hud.sheet.visible and not game.hud.sheet.punch and absf(world.city.lever.rotation.x)<.001,"return spring and used ticket")
	tap_use()
	if not await walk_segment(bus,-4.036,.0,"walk the bus aisle"):return
	if not await walk_segment(bus,-4.035,2.742,"rear steps and verge"):return
	expect(bus.to_local(hero.position).y<.23,"back to the road")

func nightfall()->void:
	expect(world.street_lights.size()>=16 and not world.street_lights.front().visible,"street lights are off at noon")
	for bed in SoundEngine.beds.values():
		expect(bed.stream.loop and bed.stream.get_length()>14.,"looped environmental recording")
	hero.activate_at(Vector3(-128.347,0,19.21),.105)
	hero.cam_pitch=.109
	for i in 5:tap_use(KEY_2)
	await picture("starlight",44)
	expect(hero.is_on_floor() and absf(hero.position.y-world.height_at(hero.position.x,hero.position.z))<.43,"safe hillside at night")
	expect(world.night>.95 and world.street_lights.front().visible and not world.lit_glass.is_empty(),"street lighting switches on")
	expect(SoundEngine.beds.night.volume_db>-28.,"night sounds audible")
	var start:=GameData.time_of_day
	tap_use(KEY_T)
	for i in 143:await get_tree().physics_frame
	tap_use(KEY_T)
	expect(world.last_hour>start and not game.cycle_time,"continuous time and manual freeze")
	await landscape(-150,90,354,7,"watch")
	await landscape(-158,77,69,8,"night_inn")
	await landscape(-111,-32,1,6,"moonwater")
	expect(SoundEngine.beds.lake.volume_db>-23.,"close lake lapping")
	await landscape(-252,16,66,5,"tide")
	expect(SoundEngine.beds.surf.volume_db>-21.,"coastal breakers")
	GameData.weather_index=4
	set_atmosphere(GameData.time_of_day,4)
	hero.activate_at(Vector3(-150,0,90),-.104)
	hero.cam_pitch=.036
	await picture("night_rain",105)
	var rain:float=SoundEngine.beds.rain.volume_db
	expect(not SoundEngine.covered and rain>-14.,"outdoor rain audible")
	expect(SoundEngine.room.wet==.0 and not AudioServer.is_bus_effect_enabled(SoundEngine._room_bus,0),"open street keeps local sounds dry")
	var bay:=world.get_node("LadoTown/garage") as Node3D
	hero.activate_at(bay.to_global(Vector3(.4,0.,-1.961)),bay.rotation.y)
	await picture("work_light",71)
	expect(SoundEngine.covered and SoundEngine.beds.rain.volume_db<rain-2.29 and SoundEngine.beds.mill.volume_db>-17.,"interior muffles rain and workshop is audible")
	expect(SoundEngine.room.wet>.073 and AudioServer.is_bus_effect_enabled(SoundEngine._room_bus,0),"workshop walls reflect footsteps and short reports")
	tap_use(KEY_1)
	tap_use(KEY_2)
	expect(GameData.time_of_day<2. and world.night>.9 and not world.air.rain.emitting,"midnight rollover and storm ended")
	for hour in [5.571,6.528,10.8,17.81,18.633,18.8,19.48,22.849]:
		GameData.time_of_day=hour
		set_atmosphere(hour,0)
		await landscape(-119,-27,7,10,"hour_%02d%02d"%[int(hour),int(hour*60)%60])
	expect(SoundEngine.beds.rain.volume_db< -50.,"old showers have faded")
	expect(not SoundEngine.covered and SoundEngine.room.wet==.0,"no reverb left over after leaving the workshop")
	set_atmosphere(10.8,0)
	expect(world.night<.01 and not world.street_lights.front().visible,"return to day")

func interiors()->void:
	check_placement()
	verify_slabs()
	for item in world.interactables:
		if not item.has("building"):continue
		var building:Node3D=item.building
		var start:=Vector3(.024,.12,1.472)
		if item.action in ["garage","depot"]:start.z=2.914
		hero.activate_at(building.to_global(start),building.rotation.y)
		hero.cam_pitch=.051
		await picture(item.action+"_room",25)
		expect(absf(building.to_local(hero.global_position).y)<.4,item.action+" floor")
		expect(game._find_nearest_interactable()==item,item.action+" prompt")
		if item.action=="bounty":
			for side in [-1,1]:
				hero.activate_at(building.to_global(Vector3(-3.46 if side<0 else 3.414,0,-2.39)),building.rotation.y+.022)
				hero.cam_pitch=.315
				await picture("contracts" if side<0 else "quarry")
		if item.action=="inn":
			hero.activate_at(building.to_global(Vector3(-1.738,0,2.414)),building.rotation.y+1.287)
			hero.cam_pitch=-.328
			await picture("lobby")
		if item.action=="exchange":
			for key in ["rail_t","swarm"]:
				var mount:=building.get_node_or_null(key) as MeshInstance3D
				expect(mount!=null and mount.mesh==game.tank.hull.stores[key],key+" on display")
			hero.activate_at(building.to_global(Vector3(-3.987,0,-1.941)),building.rotation.y-.761)
			hero.cam_pitch=.213
			await picture("rail_test")
		if item.action=="shop_item":
			hero.activate_at(building.to_global(Vector3(-2.91,0,-2.247)),building.rotation.y+.022)
			hero.cam_pitch=.115
			await picture("pantry")
		if item.action=="shop_wpn":
			var count:=0
			for node in building.find_children("*","MeshInstance3D",true,false):
				if node.name in ["rifle","rail_p","shotgun","revolver"]:count+=1
			expect(count==15,"wall display has all fifteen complete weapons")
			hero.activate_at(building.to_global(Vector3(2.184,0,.172)),building.rotation.y+.377)
			hero.cam_pitch=.064
			await picture("sights")
		if item.action=="shop_tank":
			hero.activate_at(building.to_global(Vector3(1.022,0,1.126)),building.rotation.y-.449)
			hero.cam_pitch=-.137
			await picture("overhaul")
		if item.action=="garage":
			hero.activate_at(building.to_global(Vector3(1.45,0,-1.362)),building.rotation.y+.317)
			hero.cam_pitch=.016
			await picture("bay")
		if item.action=="clinic":
			hero.activate_at(building.to_global(Vector3(-2.998,0,.741)),building.rotation.y+.073)
			hero.cam_pitch=.042
			await picture("surgery")

func forest() -> void:
	await landscape(-124.,18.,6.,-8.,"tree_line")
	await landscape(-118.4,13.5,311.,-17.,"brush")
	await landscape(-109.6,12.31,303.,15.,"canopy")
	await landscape(-150.7,12.3,273.,-8.,"roots")
	await landscape(-169.,-18.,341.,6.,"grove")
	await landscape(-66.,-120.,321.,-2.,"burn")
	await landscape(-35.,-106.,32.,1.,"works")
	await landscape(-120.,-120.,185.,-3.,"north_water")
	var firs:={}
	var aspens:={}
	var conifers:=0
	var deciduous:=0
	for node in world.get_children():
		if not node is MultiMeshInstance3D:continue
		var mesh:Mesh=node.multimesh.mesh
		if mesh.get_surface_count()!=2:continue
		var leaves:=mesh.surface_get_material(1) as ShaderMaterial
		if not leaves or leaves.shader!=preload("res://shaders/foliage.gdshader"):continue
		var bark:=mesh.surface_get_material(0) as ShaderMaterial
		if bark and bark.shader==preload("res://shaders/aspen.gdshader"):
			aspens[mesh]=true
			deciduous+=node.multimesh.instance_count
		else:
			firs[mesh]=true
			conifers+=node.multimesh.instance_count
	print("CANOPY firs ",conifers," variants ",firs.size()," aspens ",deciduous," variants ",aspens.size())
	expect(conifers>170 and firs.size()==4,"living firs and woodland growth stages")
	expect(deciduous>120 and aspens.size()==4,"four aspen profiles on the sheltered coast")
	set_atmosphere(11.,3)
	for mat in world.vegetation:
		expect(is_equal_approx(mat.get_shader_parameter("wind"),world.rotor_target),"vegetation responds to storm")
	set_atmosphere(11.,0)

func residents() -> void:
	var visitors:=get_tree().get_nodes_in_group("Residents")
	expect(visitors.size()==17,"all seventeen residents are dressed")
	for actor:Node3D in visitors:
		var skel:=CharAnimator._find_skeleton(actor)
		expect(not actor.find_children("*","SkeletonModifier3D",true,false).is_empty(),"facial controls "+actor.name)
		var fitted:=0
		for part:MeshInstance3D in actor.find_children("*","MeshInstance3D",true,false):
			if not part.get_blend_shape_count():continue
			for i in part.mesh.get_surface_count():
				var layer:=part.get_surface_override_material(i) as ShaderMaterial
				if layer and layer.shader==preload("res://shaders/wet_cloth.gdshader"):
					if layer not in hero.swim.cloth and layer.get_shader_parameter("roof_depth") is Texture2D and layer in world._garments:
						fitted+=1
		expect(fitted==4,"independent skin, uniform, gear and boots under shelter "+actor.name)
		var head:=skel.global_transform*skel.get_bone_global_pose(skel.find_bone("Head"))
		var ankle:=skel.global_transform*skel.get_bone_global_pose(skel.find_bone("Foot.R"))
		var palm:=skel.global_transform*skel.get_bone_global_pose(skel.find_bone("Hand.L"))
		var standing:=head.origin.y-ankle.origin.y
		print(actor.name," ankle=",(ankle.origin-actor.global_position).y," height=",standing," palm=",palm.origin-actor.global_position)
		expect(standing>1.25 and standing<1.94 and palm.origin.distance_to(head.origin)<1.32,"natural posture "+actor.name)
		var view:=actor.to_global(Vector3(.121,0,1.798))
		hero.activate_at(view,actor.global_rotation.y+.063,actor.name=="salvor")
		hero.cam_pitch=-.155
		await picture("resident_"+actor.name,17)
		if actor.name in ["cook","mary","smith","doctor"]:
			var close:=actor.to_global(Vector3(-.193,0,1.135 if actor.name=="mary" else 1.824))
			hero.activate_at(close,actor.global_rotation.y-.119)
			hero.cam_pitch=clampf(atan2(head.origin.y+.061-hero.eye_height,1.64),-.24,.24)
			await picture("portrait_"+actor.name)
	
func boarding()->void:
	var depot:Node3D=world.terminal
	hero.activate_at(depot.to_global(Vector3(.02,0,18.63)),depot.rotation.y)
	hero.cam_pitch=.327
	await picture("departure_hall")
	if not await walk_segment(depot,.01,6.374,"through entrance under canopy"):return
	var supplies:=GameData.armor_packs
	if not await walk_segment(depot,-4.016,6.591,"round the stair rail"):return
	if not await walk_segment(depot,-4.85,4.093,"find the luggage lockers"):return
	hero.cam_yaw=depot.rotation.y+PI*.5
	hero.cam_pitch=-.284
	await picture("lockers")
	tap_use(KEY_E)
	await picture("lost_key")
	expect(not GameData.flags.has("baggage") and GameData.armor_packs==supplies and is_equal_approx(world.terminal.locker.rotation.y,PI*.5),"locker needs its key")
	if not await walk_segment(depot,-4.016,6.591,"leave the lockers"):return
	if not await walk_segment(depot,.01,6.374,"return to steps"):return
	hero.cam_yaw=depot.rotation.y
	hero.cam_pitch=.368
	await picture("glass_hall")
	if not await walk_segment(depot,0.,-3.136,"intermediate landing"):return
	expect(absf(depot.to_local(hero.position).y-4.394)<.16,"first 24 risers")
	await picture("stairway")
	if not await walk_segment(depot,.0,-14.808,"platform through the vault"):return
	hero.cam_pitch=.035
	expect(absf(depot.to_local(hero.position).y-8.642)<.16,"second 24 risers")
	await picture("step_aboard")
	if not await walk_segment(depot,.0,-19.238,"enter passenger compartment"):return
	hero.cam_yaw=depot.rotation.y+PI*.5
	hero.cam_pitch=-.107
	await picture("carriage")
	hero.cam_yaw=depot.rotation.y-PI*.5
	await picture("aisle")
	if not await walk_segment(depot,7.998,-19.278,"pass between seats into cab"):return
	hero.cam_pitch=-.367
	await picture("console")
	var target=game._find_nearest_interactable()
	expect(target!=null and target.action=="whistle","cab lever reachable")
	tap_use(KEY_E)
	await picture("airhorn")
	expect(world.terminal.horn.playing and GameData.flags.get("baggage")=="key" and world.terminal.lever.rotation.x>.41,"lever, horn and brass key")
	if not await walk_segment(depot,.0,-19.258,"return through carriage"):return
	hero.cam_pitch=.019
	if not await walk_segment(depot,0.,-14.711,"leave train"):return
	if not await walk_segment(depot,12.647,-14.741,"walk to cab end"):return
	hero.cam_yaw=depot.rotation.y+.583
	hero.cam_pitch=.081
	await picture("streamliner")
	if not await walk_segment(depot,0.,-14.725,"return to hall"):return
	hero.cam_pitch=-.394
	hero.cam_yaw=depot.rotation.y+PI
	await picture("overlook")
	if not await walk_segment(depot,0.,6.512,"descend both stair flights"):return
	hero.cam_pitch=-.163
	if not await walk_segment(depot,-4.016,6.591,"take the station key downstairs"):return
	if not await walk_segment(depot,-4.784,3.83,"unlock baggage compartment"):return
	hero.cam_yaw=depot.rotation.y+PI*.5
	hero.cam_pitch=-.312
	tap_use(KEY_E)
	for i in 44:await get_tree().physics_frame
	await picture("two_tickets")
	expect(GameData.flags.get("baggage")=="open" and world.terminal.locker.rotation.y<.14 and world.terminal.supplies.visible,"open locker still contains cases")
	tap_use(KEY_E)
	await picture("punch_card")
	tap_use(KEY_E)
	expect(GameData.flags.get("baggage")=="collected" and not world.terminal.supplies.visible and GameData.armor_packs==supplies+2,"claim kits only once")
	if not await walk_segment(depot,-4.732,.763,"pass locker hinge"):return
	if not await walk_segment(depot,-8.467,.763,"ticket window"):return
	await picture("window_seat")
	if not await walk_segment(depot,-4.469,.763,"walk away from ticket desk"):return
	if not await walk_segment(depot,-4.414,6.61,"reach vestibule"):return
	if not await walk_segment(depot,-.063,6.618,"reach street door"):return
	hero.cam_pitch=.0
	if not await walk_segment(depot,0.,14.1,"return to street"):return

func quarry() -> void:
	for foe in game.combat.enemies:
		if foe.kind=="cannon": game.combat._damage_enemy(foe,foe.mhp)
	for t in 244:await get_tree().physics_frame
	await landscape(124,-32,286,6,"east_cut")
	await landscape(152,-40,259,8,"cutaway")
	await landscape(194,-28,243,9,"overhead")
	await landscape(164,-43,313,6,"grey_valley")
	await landscape(196,-57,241,12,"transfer")
	await landscape(167,-91,256,11,"terminal")
	await landscape(185,-103,237,8,"concourse")
	await landscape(222,-70,358,15,"viaduct")
	await landscape(242,-37,289,19,"flooded")
	await landscape(270,-28,39,14,"digging")
	await landscape(235,-55,239,16,"dragline")
	await landscape(270,-142,171,2,"upper_works")
	await shore("pit_wall",286,-57,71,-5,0)
	await landscape(243,-109,103,17,"railway")
	await shore("blue_cut",268,-149,173,1,0)
	await landscape(197,-119,289,11,"east_end")
	await landscape(188,-96,270,11,"side")
	await landscape(170,-173,201,-14,"stair_mine")

func patrol() -> void:
	for kind in ["ant","drone","raider"]:
		var enemy:Dictionary=game.combat.enemies.filter(func(e):return e.kind==kind)[0]
		var pos:Vector3=enemy.node.position
		var offset:Vector3={
			"ant":Vector3(.826,0,-6.784),"drone":Vector3(.697,0,-4.87),
			"raider":enemy.node.basis*Vector3(3.33,0,-6.24)
		}[kind]
		hero.activate_at(pos+offset,atan2(offset.x,offset.z))
		await get_tree().physics_frame
		hero.cam_pitch=atan2(game.combat.aim_point(enemy).y-hero.position.y-1.64,offset.length())
		if kind=="ant":
			hero.cam_pitch=-.268
		enemy.cd=1.4
		await picture(kind,17 if kind=="ant" else 28)
		var eye:=hero.camera.global_position
		var goal:Vector3=game.combat.aim_point(enemy)
		var hit:Dictionary=game.combat.trace(eye,goal+eye.direction_to(goal)*.31,true)
		expect(hit.has("enemy") and hit.enemy.node==enemy.node,kind+" shot intersects visible body")
		if kind=="ant":
			var hp:=GameData.hero_hp
			hero.cam_pitch=-.424
			for i in 126:
				await get_tree().physics_frame
				if GameData.hero_hp<hp: break
			print("BITE ",GameData.hero_hp," distance ",hero.position.distance_to(enemy.node.position)," next ",enemy.cd," jaws ",enemy.jaws.size())
			await picture("mandibles",4)
			expect(GameData.hero_hp<hp and enemy.jaws.size()==2,"mandibles hit at touching distance")
		if kind=="drone":
			var above:=goal+Vector3.UP*1.317
			hit=game.combat.trace(above-Vector3.RIGHT*3.,above+Vector3.RIGHT*3.,true)
			expect(not hit.has("enemy"),"no phantom collider above rotor plane")
		if kind=="raider":
			var gun:Node3D=enemy.turret
			expect(gun.global_basis.z.dot(gun.global_position.direction_to(eye))<-.93,"scout points gun at driver")

func cinema_walk()->void:
	var hall=world.cinema
	var side:Vector3=hall.to_global(Vector3(-7.882,0,16.217))
	hero.activate_at(side,hall.rotation.y-.689)
	hero.cam_pitch=.281
	await picture("silhouette")
	hero.activate_at(hall.to_global(Vector3(-3.919,0,12.04)),hall.rotation.y)
	hero.cam_pitch=.162
	await picture("ticket_booth")
	if not await walk_segment(hall,-3.919,5.534,"pass beneath the marquee"):return
	hero.cam_yaw=hall.rotation.y-1.31
	hero.cam_pitch=-.102
	await picture("foyer")
	if not await walk_segment(hall,.925,5.181,"the film table"):return
	hero.cam_yaw=hall.rotation.y
	hero.cam_pitch=-.243
	await picture("projector")
	expect(hall.viewport==null and hall.reels.size()==2 and not hall.score.playing,"reels attached, cold projector allocates no film viewport")
	tap_use()
	await picture("flicker",53)
	expect(hall.score.playing and hall.motor.playing and hall.elapsed>0.,"score and motor engaged")
	if hall.elapsed<.0:return
	var old:float=hall.train.position.x
	var angle:float=hall.reels[0].rotation.x
	hero.cam_pitch=.152
	hero.cam_yaw=hall.rotation.y+.084
	await picture("premiere",86)
	expect(old+3.<hall.train.position.x and absf(angle-hall.reels[0].rotation.x)>.05,"moving train and spool")
	tap_use()
	await picture("intermission")
	expect(not hall.motor.playing and hall.viewport.render_target_update_mode==SubViewport.UPDATE_DISABLED and not hall.beam.visible,"interrupt cuts shutter, beam and sound")
	tap_use()
	await picture("rewind",14)
	if not await walk_segment(hall,-3.922,5.623,"along the ticket hall"):return
	if not await walk_segment(hall,-3.934,2.519,"enter auditorium"):return
	if not await walk_segment(hall,-.018,2.499,"rear cross aisle"):return
	hero.cam_yaw=hall.rotation.y
	hero.cam_pitch=.184
	await picture("matinee")
	for instant in [4.,9.,13.,18.,21.,25.,29.]:
		while hall.elapsed>=0. and hall.elapsed<instant:
			await get_tree().process_frame
		if hall.elapsed<0.:break
		await picture("reel_%02d"%int(instant),3)
	if not await walk_segment(hall,0.,-4.908,"down the centre aisle"):return
	hero.cam_yaw=hall.rotation.y+PI
	hero.cam_pitch=.073
	await picture("auditorium")
	for i in 212:
		if hall.elapsed<0.:break
		await get_tree().process_frame
	expect(not hall.score.playing and not hall.motor.playing and not hall.is_processing(),"natural end of film")
	if not await walk_segment(hall,-5.031,-4.91,"along the stage"):return
	if not await walk_segment(hall,-5.084,2.432,"side aisle"):return
	if not await walk_segment(hall,-3.921,2.535,"exit at the back"):return
	if not await walk_segment(hall,-3.92,11.72,"back to the street"):return
	hero.activate_at(hall.to_global(Vector3(5.137,.064,-4.921)),hall.rotation.y+PI,true)
	if not await walk_segment(hall,5.127,1.644,"western aisle"):return
	if not await walk_segment(hall,8.621,1.631,"leave by the side exit"):return
	if not await walk_segment(hall,8.632,-9.248,"round the projection house"):return
	if not await walk_segment(hall,-5.171,-9.337,"behind the screen"):return
	if not await walk_segment(hall,-5.171,-19.543,"climb the steps to the highway"):return
	expect(absf(hall.to_local(hero.position).y-4.39)<.24,"escape stair reaches the upper landing")
	set_atmosphere(21.45,0)
	hero.activate_at(side,hall.rotation.y-.681)
	hero.cam_pitch=.328
	await picture("evening_show",46)

func bakery_walk()->void:
	var b:=world.bakery
	hero.activate_at(b.to_global(Vector3(12.426,0,12.426)),b.rotation.y+.829)
	hero.cam_pitch=.285
	await picture("bakehouse")
	hero.activate_at(b.to_global(Vector3(-1.754,0,10.91)),b.rotation.y)
	hero.cam_pitch=.306
	await picture("bread_lane")
	if not await walk_segment(b,-1.744,2.837,"through arch to bread counter"):return
	if not await walk_segment(b,.68,2.743,"beside brass scales"):return
	hero.cam_yaw=b.rotation.y
	hero.cam_pitch=-.353
	await picture("loaves")
	tap_use()
	await picture("ticket_stub",13)
	expect(not GameData.flags.has("bread") and b.get_node("Bread").visible,"full health leaves rations")
	GameData.hero_hp-=61
	tap_use()
	expect(GameData.hero_hp==GameData.hero_mhp and GameData.flags.get("bread",false) and not b.get_node("Bread").visible,"collect a single breakfast")
	GameData.hero_hp-=21
	tap_use()
	expect(GameData.hero_hp==GameData.hero_mhp-21,"no second serving")
	if not await walk_segment(b,-1.696,2.819,"end of counter"):return
	if not await walk_segment(b,-1.823,-1.056,"walk behind ovens"):return
	hero.cam_yaw=b.rotation.y-1.064
	hero.cam_pitch=-.118
	await picture("firing")
	if not await walk_segment(b,-1.813,7.436,"return to arcade"):return
	if not await walk_segment(b,6.289,7.543,"under the balcony"):return
	hero.cam_yaw=b.rotation.y
	hero.cam_pitch=.38
	await picture("stairwell")
	if not await walk_segment(b,6.331,-3.681,"private stair up 22 steps"):return
	expect(absf(b.to_local(hero.position).y-4.133)<.17,"upstairs landing")
	if not await walk_segment(b,3.576,-3.751,"round railing"):return
	if not await walk_segment(b,3.484,-.286,"dining room"):return
	hero.cam_yaw=b.rotation.y+2.017
	hero.cam_pitch=-.184
	await picture("supper")
	if not await walk_segment(b,2.212,-1.187,"between sink and chairs"):return
	if not await walk_segment(b,-2.036,-.982,"pass the window"):return
	if not await walk_segment(b,-2.18,-.163,"outside sleeping bay"):return
	if not await walk_segment(b,-4.529,-.071,"through west doorway"):return
	hero.cam_pitch=-.22
	hero.cam_yaw=b.rotation.y+2.674
	await picture("childhood")
	if not await walk_segment(b,-2.16,-.022,"back through west door"):return
	if not await walk_segment(b,-1.911,-1.229,"into kitchen"):return
	if not await walk_segment(b,3.519,-1.22,"return along sink"):return
	if not await walk_segment(b,3.589,-3.677,"toward landing"):return
	if not await walk_segment(b,6.332,-3.754,"top of stair"):return
	if not await walk_segment(b,6.327,7.512,"return down to street"):return
	expect(absf(b.to_local(hero.position).y)<.17,"out of dwelling at street level")
	set_atmosphere(20.62,0)
	hero.activate_at(b.to_global(Vector3(10.822,0,11.713)),b.rotation.y+.891)
	hero.cam_pitch=.231
	await picture("late_baking",42)


func spring_walk()->void:
	var water=world.springs
	var patio:Node3D=water.court
	hero.activate_at(patio.to_global(Vector3(-3.942,0,12.513)),patio.rotation.y-.336)
	hero.cam_pitch=.187
	await picture("date_court")
	hero.activate_at(patio.to_global(Vector3(-2.466,0,3.277)),patio.rotation.y-.978)
	hero.cam_pitch=-.423
	await picture("silent_spring")
	expect(not water.tap_water.visible and not water.irrigation.visible and not water.flow_sounds[2].playing,"dry spring and channel")
	var pump:Node3D=world.get_node("Bobu/pump")
	hero.activate_at(pump.to_global(Vector3(1.427,0,-5.467)),pump.rotation.y+PI)
	hero.cam_pitch=-.234
	await picture("old_well")
	tap_use()
	expect(not GameData.flags.has("pump") and not water.spigots.visible,"no spring until the replacement arrives")
	GameData.flags.pump="cargo"
	tap_use()
	await picture("first_water",12)
	var wheel_turn:Basis=water.wheel.basis
	expect(water.spigots.visible and water.irrigation.visible and not water.tap_water.visible,"clear water reaches the well first")
	hero.activate_at(water.to_global(Vector3(-19.371,0,-6.311)),PI-.815)
	hero.cam_pitch=-.369
	await picture("irrigation",57)
	var timeout:=get_tree().create_timer(6.2)
	while water.filling.is_running() and timeout.time_left>0.:
		await get_tree().process_frame
	print("Fountain ",water.tap_water.visible," sound ",water.flow_sounds[2].playing," reached ",water.last.get_instance_shader_parameter("reach")," time ",water.filling.get_total_elapsed_time())
	expect(water.tap_water.visible and water.flow_sounds[2].playing and is_equal_approx(water.last.get_instance_shader_parameter("reach"),1.),"fountain and orchard supplied")
	expect(water.wheel.is_visible_in_tree() and not wheel_turn.is_equal_approx(water.wheel.basis),"the 880 mm salvage wheel spins on the well shaft")
	hero.activate_at(pump.to_global(Vector3(.101,0,-5.311)),pump.rotation.y+PI-.152)
	hero.cam_pitch=-.241
	await picture("restored_pump")
	await landscape(146.49,65.321,53,-16,"palm_walk")
	await landscape(155.,54.23,198,16,"well_canopy")
	await landscape(167.29,71.549,121,10,"grove_well")
	hero.activate_at(patio.to_global(Vector3(-2.442,0,7.741)),patio.rotation.y)
	hero.cam_pitch=.246
	await picture("water_arch")
	if not await walk_segment(patio,-2.529,3.223,"through fountain gate"):return
	hero.cam_yaw=patio.rotation.y-.982
	hero.cam_pitch=-.394
	await picture("running_spring")
	if not await walk_segment(patio,-3.369,-.933,"west side of basin"):return
	hero.cam_yaw=patio.rotation.y-1.862
	hero.cam_pitch=-.119
	await picture("tea")
	if not await walk_segment(patio,-2.628,3.268,"around stone lip"):return
	if not await walk_segment(patio,-2.478,7.026,"through arch"):return
	if not await walk_segment(patio,5.124,6.974,"outside stair"):return
	if not await walk_segment(patio,5.121,-1.927,"steps to terrace"):return
	expect(absf(patio.to_local(hero.position).y-3.97)<.14,"spring roof height")
	hero.cam_yaw=patio.rotation.y+1.538
	hero.cam_pitch=.041
	await picture("domed_roof")
	if not await walk_segment(patio,.752,-1.414,"under roof cover"):return
	hero.cam_yaw=patio.rotation.y+2.749
	hero.cam_pitch=-.232
	await picture("terrace")
	if not await walk_segment(patio,5.129,-2.051,"return to stair"):return
	if not await walk_segment(patio,5.126,6.937,"down from spring roof"):return
	expect(absf(patio.to_local(hero.position).y)<.162,"at street level again")
	set_atmosphere(20.33,0)
	hero.activate_at(patio.to_global(Vector3(-2.579,0,3.246)),patio.rotation.y-.703)
	hero.cam_pitch=-.213
	await picture("fountain_evening")


func weaver_walk()->void:
	var house:Node3D=world.springs.weaver
	hero.activate_at(house.to_global(Vector3(6.422,0,12.91)),house.rotation.y+.567)
	hero.cam_pitch=.315
	await picture("dyers")
	hero.activate_at(house.to_global(Vector3(-2.396,0,8.341)),house.rotation.y)
	hero.cam_pitch=.071
	await picture("workroom")
	if not await walk_segment(house,-2.621,1.377,"behind the hanging rugs"):return
	hero.cam_pitch=-.04
	await picture("weaving")
	if not await walk_segment(house,-.324,1.481,"between bench and vats"):return
	if not await walk_segment(house,.019,.06,"clear bath"):return
	if not await walk_segment(house,5.583,-.057,"toward rear corridor"):return
	hero.cam_yaw=house.rotation.y+2.315
	hero.cam_pitch=-.271
	await picture("madder")
	if not await walk_segment(house,5.482,-3.201,"between sacks and table"):return
	if not await walk_segment(house,-5.317,-3.069,"up the rear stair"):return
	expect(absf(house.to_local(hero.position).y-3.738)<.149,"upper landing height")
	if not await walk_segment(house,-5.067,-.611,"along passage"):return
	hero.cam_yaw=house.rotation.y-1.669
	hero.cam_pitch=-.163
	await picture("weavers_flat")
	if not await walk_segment(house,-4.938,-1.77,"round reading desk"):return
	if not await walk_segment(house,-2.031,-1.793,"enter rug room"):return
	if not await walk_segment(house,-.732,-1.167,"find bedroom"):return
	hero.cam_yaw=house.rotation.y+PI
	hero.cam_pitch=-.148
	await picture("retreat")
	if not await walk_segment(house,-.716,.784,"step into alcove"):return
	if not await walk_segment(house,3.427,.838,"west loft"):return
	hero.cam_yaw=house.rotation.y
	hero.cam_pitch=-.143
	await picture("tea_table")
	if not await walk_segment(house,2.967,-1.738,"leave sleeping room"):return
	if not await walk_segment(house,-5.228,-1.765,"back to landing"):return
	if not await walk_segment(house,-5.452,-3.041,"turn at landing"):return
	if not await walk_segment(house,5.534,-3.037,"down to workroom"):return
	if not await walk_segment(house,5.509,.194,"back to dye vats"):return
	if not await walk_segment(house,-2.127,1.148,"loom bench"):return
	if not await walk_segment(house,-2.178,7.61,"return to lane"):return
	expect(absf(house.to_local(hero.position).y)<.15,"left weaver's quarters")
	hero.activate_at(house.to_global(Vector3(2.814,0,7.911)),house.rotation.y-.126)
	hero.cam_pitch=.097
	await picture("woven")
	var shop:=world.get_node("Bobu/exchange") as Node3D
	hero.activate_at(shop.to_global(Vector3(-3.,0,12.93)),shop.rotation.y-.23)
	hero.cam_pitch=.452
	await picture("trade")


func cover_photo()->void:
	# The title photograph uses a free lens at the actual starting overlook.
	# No skybox substitutions, lighting rigs or scene edits.
	game.set_physics_process(false)
	game.hud.hide()
	var rover:TankController=game.tank
	var eye:=Camera3D.new()
	eye.near=.12
	rover.get_parent().add_child(eye)
	eye.current=true
	rover.rotation.y=2.161
	rover.turret.rotation.y=.134
	rover.gun_pivot.rotation.x=.054
	for option in [
			[Vector3(.06,2.85,12.8),Vector3(-3.271,2.17,0),40.,10.81,"cover_lake"],
			[Vector3(-2.4,1.86,11.261),Vector3(-2.342,2.413,-.632),42.,17.14,"cover_sunset"],
			[Vector3(-1.478,3.513,10.437),Vector3(-3.,2.315,-.281),48.,8.32,"cover_sunrise"],
			[Vector3(1.71,1.221,10.59),Vector3(-2.891,2.164,.311),45.,15.59,"cover_fern"]]:
		eye.fov=option[2]
		eye.position=rover.position+option[0]
		eye.look_at(rover.position+option[1])
		set_atmosphere(option[3],0)
		await picture(option[4],58)


func machine_yard()->void:
	await landscape(-148.7,89.8,10,-5,"turntable")
	await landscape(-150.84,85.18,351,-29,"rack")
	await landscape(-148.1,87.461,162,5,"pithead")
	await landscape(-146.1,96.231,154,-5,"ore_siding")
	await landscape(-157.1,88.141,64,5,"walkway")
	await landscape(-163.3,80.64,268,-4,"crossing")
	await landscape(-141.7,97.387,344,3,"wagon_alley")
	await landscape(-141.4,83.4,211,4,"work_road")
	await landscape(-153.9,76.14,92,4,"grocer_corner")
	await landscape(-146.64,72.657,258,4,"counter_yard")
	await landscape(158.78,61.27,22,-6,"souq_paving")
	GameData.weather_index=4
	set_atmosphere(16.801,4)
	await landscape(-157.11,82.616,245,-10,"wet_steel")
	GameData.weather_index=0
	set_atmosphere(19.888,0)
	await landscape(-147.16,87.85,21,-6,"gathering")
	expect(world.get_node("LadoTown/ore_yard").get_child_count()==1,"decks and grates don't catch hull")


func underground_walk()->void:
	var lift:=world.mine
	var level:=lift.platform
	# Reject any actual overlap of the rock shell and occupied refuge volume.
	var room:=BoxShape3D.new()
	room.size=Vector3(8.28,2.523,4.243)
	var check:=PhysicsShapeQueryParameters3D.new()
	check.shape=room
	check.transform=lift.refuge.global_transform.translated_local(Vector3(0,1.469,0))
	check.collision_mask=1
	var rocks:=level.get_node("ore_body/zz_solid")
	var clear:=true
	for hit in world.get_world_3d().direct_space_state.intersect_shape(check,256):
		if hit.collider==rocks:clear=false
	expect(clear,"excavation clears the refuge")
	await landscape(-145.11,100.478,163,9,"haulage_gate")
	await landscape(-147.533,104.786,112,-12,"tipper")
	hero.activate_at(lift.to_global(Vector3(1.419,0,-5.87)),PI-.463)
	hero.cam_pitch=.083
	await picture("headframe")
	if not await walk_segment(lift,.0,-3.427,"through hoist shed"):return
	if not await walk_segment(lift,.0,.033,"into cage"):return
	hero.cam_pitch=-.094
	await picture("cage_inside")
	tap_use()
	hero.cam_yaw=.0
	for i in 88:await get_tree().physics_frame
	await picture("lowering",1)
	expect(lift.riding and lift.shutters[0].position.y<.05,"lock the surface before descending")
	if not lift.riding:return
	hero.cam_yaw=.11
	for i in 115:await get_tree().physics_frame
	await picture("shaft",1)
	expect(hero.position.distance_to(lift.cage.global_position)<.191,"rider follows cage")
	expect(lift.saved_landing().y>3.9,"early run saves a safe surface landing")
	for i in 126:await get_tree().physics_frame
	expect(lift.saved_landing().y< -14.,"last half saves at bottom")
	for i in 196:await get_tree().physics_frame
	expect(not lift.riding and lift.below and hero.is_on_floor(),"stable landing below map")
	await picture("pit_bottom")
	if not await walk_segment(level,0,-4.1,"walk clear of cage"):return
	await picture("gallery")
	if not await walk_segment(level,0,-13.66,"reach shaft timbers"):return
	await picture("lagging")
	if not await walk_segment(level,0,-22.716,"walk into stope"):return
	await picture("stope")
	tap_use(KEY_L)
	hero.cam_yaw=1.077
	await picture("refuge")
	if not await walk_segment(level,-.657,-26.969,"charging road"):return
	hero.cam_yaw=PI*.5
	hero.cam_pitch=-.264
	await picture("battery_rack")
	if not await walk_segment(level,-2.387,-27.021,"reach switchboard"):return
	GameData.hero_hp=87
	tap_use()
	for i in 15:await get_tree().physics_frame
	expect(GameData.flags.get("reserve",false) and not lift.standby[0].visible,"turn handle before contact")
	for i in 90:await get_tree().physics_frame
	expect(lift.standby[-1].visible and lift.fan_speed>.08 and GameData.hero_hp==GameData.hero_mhp,"light the gallery")
	await picture("backup_light")
	GameData.hero_hp=151
	tap_use()
	await get_tree().physics_frame
	expect(GameData.hero_hp==151,"no duplicate healing")
	if not await walk_segment(level,-1.35,-28.69,"around suspended hook"):return
	if not await walk_segment(level,-1.463,-31.689,"cross to refuge"):return
	hero.cam_yaw=PI*.5
	hero.cam_pitch=.06
	await picture("safe_haven")
	if not await walk_segment(level,-5.37,-31.69,"open pressure door"):return
	hero.cam_pitch=-.15
	await picture("counting_board")
	hero.cam_yaw=PI
	await picture("changing_room")
	hero.cam_yaw=.0
	await picture("oxygen")
	if not await walk_segment(level,-1.349,-31.726,"return through pressure door"):return
	if not await walk_segment(level,.0,-28.783,"watch fan"):return
	hero.cam_yaw=-PI*.5
	hero.cam_pitch=.047
	var angle:=lift.rotor.rotation.z
	await picture("ventilation")
	expect(absf(angle_difference(angle,lift.rotor.rotation.z))>.097,"fan reaches speed")
	hero.cam_yaw=-.526
	hero.cam_pitch=-.125
	await picture("battery_loco")
	if not await walk_segment(level,.0,-31.06,"under crane"):return
	await picture("fall")
	hero.cam_yaw=PI+.05
	await picture("home_line")
	if not await walk_segment(level,.0,-6.27,"return along track"):return
	if not await walk_segment(level,.0,.0,"enter cage from below"):return
	tap_use()
	hero.cam_yaw=.0
	for i in 502:await get_tree().physics_frame
	expect(not lift.riding and not lift.below and hero.is_on_floor() and hero.position.y>3.96,"surface again")
	await picture("topside")
	if not await walk_segment(lift,.0,-3.761,"exit on foot"):return
	await walk_segment(lift,1.854,-5.138,"clear ore wagon")


func rounds()->void:
	# Run at the actual physics rate, with no time scaling in the simulation.
	var group:=world.residents.walkers
	var routes:={}
	var changed:={}
	for walker in group:
		routes[walker.name]=0
		changed[walker.name]=walker.target
	for home in [Vector2(-150,93),Vector2(177,66),Vector2(-254,34)]:
		hero.activate_at(Vector3(home.x,0,home.y),.0)
		for i in 3380:
			await get_tree().physics_frame
			if i%4:continue
			for walker in group:
				if walker.target!=changed[walker.name]:
					routes[walker.name]+=1
					changed[walker.name]=walker.target
	for walker in group:
		var count:int=routes[walker.name]
		var speaker:String=walker.character.name
		var at:=walker.global_position
		print("ROUND ",speaker," stops=",count," pos=",at," next=",walker.stops[walker.target]," waiting=",walker.waiting)
		if count<walker.stops.size():
			var hit:=KinematicCollision3D.new()
			var direction:=(walker.stops[walker.target]-at)*Vector3(1,0,1)
			if walker.test_move(walker.global_transform,direction.normalized()*.224,hit,.001,true):
				print("OBSTRUCTION ",speaker," ",hit.get_collider().get_path()," ",hit.get_position())
			else:print("FOOTING ",speaker," ",walker._floor_at(walker.position+direction.normalized()*.025))
		expect(count>=walker.stops.size() and walker.item.pos.distance_to(at)<.03,speaker+" full walk and interaction")


func passing_in_town()->void:
	# The dog's normal circuit crosses the west road. Start at the southern
	# stop, where the dog would be directly in the path of an eastbound hull.
	var dog=world.residents.get_node("shiba_round")
	var stop:Vector3=dog.stops[5]
	dog.position=stop
	dog.speed=.0
	dog.target=6
	dog.pause=3.1
	var car:TankController=game.tank
	GameData.in_tank=true
	hero.deactivate()
	car.camera.current=true
	car.position=Vector3(-168.,4.085,85.26)
	car.yaw=-PI*.5-deg_to_rad(5.)
	car.rotation.y=car.yaw
	car.cam_yaw=car.yaw
	car.park_tracks()
	for i in 9:await get_tree().physics_frame
	var trace:={"gap":INF,"shift":.0,"gallop":false}
	await walk_to(func():
		var p:=car.to_local(dog.position)
		if absf(p.z)<3.17:trace.gap=minf(trace.gap,absf(p.x))
		trace.shift=maxf(trace.shift,dog.position.distance_to(stop))
		trace.gallop=trace.gallop or dog.animations.current_animation.ends_with("Gallop")
		return car.position.x> -143.2,245)
	await walk_to(func():return absf(car.speed)<.01,94,KEY_SPACE)
	print("YIELD ",trace," car=",car.position," dog=",dog.position)
	expect(car.position.x> -143.2 and trace.gallop and trace.shift>1.84,"accelerate through the square as the dog moves to the curb")
	expect(is_finite(trace.gap) and trace.gap>1.95,"no overlap between dog and track")
	for i in 424:
		await get_tree().physics_frame
		if dog.target!=6:break
	expect(dog.target!=6 and not dog.refuge.is_finite() and not dog.back_to.is_finite(),"return to the circuit after the tank passes")


func conversations()->void:
	var screen:=game.hud as HudController
	var dialogue:=screen.conversation
	for walker in world.residents.walkers:
		var kind:String=walker.character.name
		var pos:=walker.to_global(Vector3(.082,0,1.438))
		hero.first_person=kind not in ["baker","mary","salvor"]
		hero.activate_at(pos,walker.rotation.y+.035,kind=="salvor")
		for i in 24:await get_tree().physics_frame
		var nearest=game._find_nearest_interactable()
		if not nearest or nearest.get("speaker")!=walker:
			print("INTERACTION ",kind," ",hero.position," at ",walker.position," nearest ",nearest.get("label") if nearest else "-")
			expect(false,"approach "+kind)
			continue
		if kind=="weaver":GameData.flags.pump="restored"
		if kind=="collier":GameData.flags.reserve=true
		var yaw:=hero.cam_yaw
		tap_use()
		await picture("talk_"+kind,34)
		if not walker.dog:
			var rig=walker.character.find_children("*","SkeletonModifier3D",true,false)[0]
			expect(rig.tool and rig.tool.is_visible_in_tree() and rig.reach_error<.014,"trade equipment during conversation "+kind)
		expect(screen.modal_open and not screen.root.visible and dialogue.speaker==walker and dialogue.lens.current and not hero.visible and dialogue.line.text==walker.words(),"talk "+kind)
		if kind=="weaver":expect(dialogue.line.text.contains("今天洗"),"water reconnected")
		if kind=="collier":expect(dialogue.line.text.contains("风扇声"),"fans reconnected")
		if kind=="shiba":
			var lens:=dialogue.lens
			lens.global_position=walker.to_global(Vector3(.977,.529,.914))
			lens.look_at(walker.to_global(Vector3(0,.365,.152)))
			await picture("watchdog",17)
			lens.global_position=walker.to_global(Vector3(.095,.59,1.061))
			lens.look_at(walker.to_global(Vector3(0,.527,.331)))
			await picture("guardsman",18)
		tap_use(KEY_ESCAPE if kind=="mary" else KEY_E)
		await get_tree().physics_frame
		expect(not screen.modal_open and not dialogue.visible and hero.visible and hero.camera.current and is_equal_approx(hero.cam_yaw,yaw),"return "+kind)


func old_city()->void:
	await landscape(-160.625,119.314,-164,6,"south_skyline")
	await landscape(-198.724,122.286,-141,9,"cliff_turn")
	await landscape(-168.81,141.514,-154,18,"harbour_hill")
	await landscape(-166.442,158.647,-132,22,"spire")
	await landscape(-171.023,186.646,-74,22,"collapse")
	await landscape(-165.872,206.608,-34,24,"pancake")
	await landscape(-120.276,222.317,24,14,"ruined_port")
	await landscape(-165.847,207.351,-84,-17,"tramcut")
	await landscape(-166.863,155.429,177,4,"trunk_road")
	await landscape(-165.124,179.636,129,12,"northshops")
	await landscape(-166.127,202.433,32,9,"port_avenue")
	await landscape(-165.024,191.245,171,13,"civic_square")
	await landscape(-167.774,209.187,117,6,"west_square")
	await landscape(-166.199,211.634,-117,4,"south_east")
	await landscape(-165.183,201.634,181,9,"copper_dome")


func hotel_walk()->void:
	var hall:=world.city.hotel
	hero.activate_at(hall.to_global(Vector3(-.684,0,14.439)),hall.rotation.y)
	hero.cam_pitch=.179
	await picture("hotel_entry")
	if not await walk_segment(hall,-.684,3.706,"revolving doors"):return
	hero.cam_pitch=-.157
	hero.cam_yaw=hall.rotation.y+1.781
	await picture("port_bell")
	if not await walk_segment(hall,-7.263,3.861,"under the lobby lamp"):return
	hero.cam_yaw=hall.rotation.y+PI
	hero.cam_pitch=-.235
	var old_flags:=GameData.flags.duplicate(true)
	tap_use()
	var sheet:=game.hud.sheet as Control
	expect(game.hud.modal_open and sheet.visible and sheet.guest_book,"open the night register beside the service bell")
	if not sheet.visible:return
	await picture("night_register",32)
	tap_use(KEY_ESCAPE)
	expect(not sheet.visible and not game.hud.modal_open and old_flags==GameData.flags,"return register without punching a ticket")
	if not await walk_segment(hall,-12.585,3.727,"behind the front desk"):return
	if not await walk_segment(hall,-12.645,1.226,"first foot"):return
	hero.cam_pitch=.327
	hero.cam_yaw=hall.rotation.y-PI*.5
	await picture("double_stair")
	if not await walk_segment(hall,-2.518,1.229,"flight one"):return
	expect(absf(hall.to_local(hero.position).y-4.18)<.19,"first floor")
	if not await walk_segment(hall,-2.515,-1.614,"across landing"):return
	if not await walk_segment(hall,-12.057,-1.639,"flight two"):return
	expect(absf(hall.to_local(hero.position).y-7.564)<.19,"second floor")
	hero.cam_pitch=-.067
	if not await walk_segment(hall,-12.109,6.451,"corner room"):return
	hero.cam_yaw=hall.rotation.y+PI+.036
	await picture("seaview")
	hero.cam_yaw=hall.rotation.y-PI*.343
	hero.cam_pitch=-.243
	await picture("seaview_room")
	hero.cam_yaw=hall.rotation.y+PI+.236
	hero.cam_pitch=.007
	var scope=game.hud.spyglass
	var map=game.hud.field_map
	var here:=hero.position
	var near=game._find_nearest_interactable()
	expect(near!=null and near.get("optic")==world.city.binoculars,"walk to the tripod in the upstairs room")
	if not near or near.get("optic")!=world.city.binoculars:return
	tap_use()
	expect(scope.visible and scope.lens.current and scope.barrel==world.city.binoculars,"look through coastal binoculars")
	if not scope.visible:return
	for i in 3:
		tap_use([KEY_1,KEY_2,KEY_3][i])
		await picture(["watch_dial","watch_bus","watch_dock"][i],12)
		expect(scope.metres>28. and scope.landmark()==world.city.bearings[i][0],"range reading from upstairs")
	tap_use(KEY_1)
	tap_use(KEY_ENTER)
	expect(map.goal.get("id")=="store" and map.page==3,"choose the department store in the district atlas")
	expect(not game.hud.modal_open and hero.camera.current and here.is_equal_approx(hero.position),"leave the glass and retain the player's own view")
	tap_use()
	scope._turn(Vector2(.105,.329))
	scope.measure()
	var point:Vector2=scope.point
	expect(scope.landmark()=="" and scope.can_mark(),"take a free bearing between the stops")
	tap_use(KEY_ENTER)
	expect(map.goal.get("id")=="pin" and point.is_equal_approx(map.goal.pos),"transfer the sighted position exactly")
	if scope.visible:tap_use(KEY_ESCAPE)
	map.clear_course()
	if not await walk_segment(hall,-12.118,-1.642,"back to second landing"):return
	hero.cam_pitch=-.324
	if not await walk_segment(hall,-2.511,-1.622,"down to first"):return
	if not await walk_segment(hall,-2.511,1.223,"switchback"):return
	if not await walk_segment(hall,-12.451,1.223,"down to lobby"):return
	if not await walk_segment(hall,-12.482,3.734,"behind counter"):return
	if not await walk_segment(hall,-.668,3.745,"luggage"):return
	if not await walk_segment(hall,-.653,14.438,"return to tramline"):return
	expect(hall.to_local(hero.position).y<.211,"at street level")


func tram_line()->void:
	await landscape(-185.541,204.811,-86,4,"steel_tracks")
	await landscape(-164.42,201.949,-99,3,"tram_guard")
	await landscape(-158.13,198.959,-119,-11,"hung_car")
	await landscape(-151.291,195.579,-153,-21,"off_rail")
	await landscape(-143.451,213.844,32,-33,"tram_fall")
	await landscape(-136.781,212.474,6,-35,"washout")
	var sheet:=world.water.get_node("FloodedStreet") as MeshInstance3D
	expect(sheet.visible and (sheet.material_override as ShaderMaterial).get_shader_parameter("reflect_scene"),"street crater has a live reflection")
	expect(world.height_at(-141.,203.31)<world.water_y-2.,"flooded street is cut into the terrain")
	await landscape(-124.651,202.719,89,-21,"drainage")
	await landscape(-149.,193.75,169,-19,"severed_line")
	set_atmosphere(17.69,1)
	await landscape(-140.694,213.891,41,-28,"port_reflection")
	GameData.weather_index=3
	set_atmosphere(17.69,3)
	await landscape(-153.141,195.315,-148,-18,"fallen_tram")


func gallery()->void:
	var b:=world.city.store
	await landscape(-160.178,209.81,42,9,"skyline_corner")
	await landscape(-168.661,172.373,124,10,"arcade")
	await landscape(-178.319,155.318,147,8,"relief_hall")
	hero.activate_at(b.to_global(Vector3(2.214,0,18.438)),.0)
	hero.cam_pitch=.241
	await picture("emerald_arch")
	if not await walk_segment(b,2.168,10.801,"through display windows"):return
	hero.cam_yaw=.188
	hero.cam_pitch=.567
	await picture("drop_off")
	if not await walk_segment(b,1.191,8.742,"reach tread plates"):return
	hero.cam_pitch=.421
	if not await walk_segment(b,1.168,-3.417,"climb stopped escalator"):return
	expect(absf(b.to_local(hero.position).y-4.846)<.173,"on gallery")
	hero.cam_pitch=.279
	hero.cam_yaw=PI-.121
	await picture("mail_wings")
	hero.cam_yaw=-.118
	hero.cam_pitch=-.15
	await picture("piano_hall")
	if not await walk_segment(b,-8.339,-3.537,"cross gallery"):return
	if not await walk_segment(b,-8.39,2.411,"turn onto west balcony"):return
	hero.cam_pitch=.183
	hero.cam_yaw=-PI*.5
	await picture("biplane")
	if not await walk_segment(b,-8.327,-3.494,"walk back along railing"):return
	if not await walk_segment(b,-1.18,-3.419,"second set of steps"):return
	hero.cam_pitch=-.338
	hero.cam_yaw=PI-.068
	await picture("atrium")
	if not await walk_segment(b,-1.186,9.913,"descend to relief line"):return
	hero.cam_yaw=1.078
	hero.cam_pitch=-.027
	await picture("soup_kitchen")
	if not await walk_segment(b,2.155,10.516,"between cases"):return
	if not await walk_segment(b,2.181,17.479,"outside on the street"):return
	expect(absf(b.to_local(hero.position).y)<.263,"crossing tram road")


func post_office()->void:
	var post:=world.city.post
	hero.activate_at(post.to_global(Vector3(.0,0,33.722)),PI)
	hero.cam_pitch=.321
	await picture("old_post")
	if not await walk_segment(post,.0,16.773,"cross post square"):return
	await picture("mail_portico")
	hero.cam_pitch=.091
	if not await walk_segment(post,.0,6.34,"up the seven front steps"):return
	expect(absf(post.to_local(hero.position).y-1.15)<.12,"post lobby")
	hero.cam_pitch=.263
	await picture("parcels")
	if not await walk_segment(post,.0,.571,"below the dome"):return
	hero.cam_pitch=1.276
	await picture("oculus")
	hero.cam_pitch=.07
	if not await walk_segment(post,.029,-3.493,"through the dispatch hall"):return
	if not await walk_segment(post,-6.394,-3.527,"toward stairs"):return
	if not await walk_segment(post,-6.375,-5.563,"left of the gallery"):return
	if not await walk_segment(post,-7.737,-5.572,"round pillar"):return
	if not await walk_segment(post,-7.812,-7.732,"stair foot"):return
	hero.cam_pitch=.379
	if not await walk_segment(post,4.726,-7.668,"thirty step flight"):return
	expect(absf(post.to_local(hero.position).y-6.55)<.127,"upper sorting floor")
	hero.cam_pitch=-.221
	if not await walk_segment(post,4.713,-6.766,"crank side"):return
	await picture("sorting_floor")
	var station:=world.city
	tap_use()
	await get_tree().physics_frame
	expect(station.in_transit and GameData.flags.get("mail")=="desk","release one basket")
	hero.cam_pitch=.12
	for i in 171:await get_tree().physics_frame
	await picture("transit")
	expect(station.basket.position.y<station.TOP.y and station.basket.position.y>station.DESK.y,"rolling down suspended track")
	for i in 326:await get_tree().physics_frame
	expect(not station.in_transit and station.basket.position.is_equal_approx(station.DESK),"arrive over delivery desk")
	if not await walk_segment(post,4.804,-7.689,"back to stair"):return
	hero.cam_pitch=-.391
	if not await walk_segment(post,-7.848,-7.675,"step down"):return
	hero.cam_pitch=.0
	if not await walk_segment(post,-7.846,-5.587,"back past newel"):return
	if not await walk_segment(post,-6.318,-5.576,"back to hall"):return
	if not await walk_segment(post,-6.292,-3.412,"leave gallery"):return
	if not await walk_segment(post,.0,-3.427,"walk under rails"):return
	if not await walk_segment(post,.0,4.491,"along counters"):return
	hero.cam_pitch=-.199
	if not await walk_segment(post,4.764,4.49,"at delivery desk"):return
	hero.cam_yaw=post.rotation.y
	hero.cam_pitch=-.39
	await picture("delivery")
	tap_use()
	expect(not station.envelope.visible and GameData.flags.get("mail")=="bag","take the registered letter")
	if not await walk_segment(post,.0,4.496,"towards entrance"):return
	if not await walk_segment(post,.0,18.41,"return to post square"):return
	expect(absf(post.to_local(hero.position).y)<.221,"street level")
	var baker=world.residents.walkers.filter(func(w):return w.character.name=="baker").front()
	hero.activate_at(baker.to_global(Vector3(.08,0,1.416)),baker.rotation.y+.06)
	for i in 24:await get_tree().physics_frame
	var before:=GameData.capsules
	tap_use()
	await picture("signed_for",34)
	expect(game.hud.conversation.line.text.contains("两张票") and GameData.flags.get("mail")=="received","correct recipient remembers theatre")
	tap_use()
	await picture("thank_you",22)
	tap_use()
	for i in 6:await get_tree().physics_frame
	expect(game.hud.conversation.line.text.contains("座位") and GameData.capsules==before+2,"signed only once")
	tap_use()


func printworks()->void:
	var hall:=world.city.press
	hero.activate_at(hall.to_global(Vector3(21.912,0.,23.329)),hall.rotation.y+.604)
	hero.cam_pitch=.301
	await picture("newspaper")
	# Join the mapped arcade at the far kerb. The diagonal across the
	# square now runs into the cast-iron street lamp beside the press.
	if not await walk_segment(world.city,-13.48,10.,"cross avenue to the arcade"):return
	if not await walk_segment(hall,6.017,12.985,"turn at the printworks"):return
	hero.cam_pitch=.236
	await picture("printworks")
	if not await walk_segment(hall,6.035,5.563,"open loading doors"):return
	expect(absf(hall.to_local(hero.position).y-.126)<.112,"print floor")
	hero.cam_pitch=.099
	await picture("rotary_press")
	if not await walk_segment(hall,1.912,5.431,"next to flywheel"):return
	hero.cam_yaw=hall.rotation.y+.039
	await picture("print_run")
	if not await walk_segment(hall,-7.482,5.472,"through fire wall"):return
	await picture("news_stand")
	if not await walk_segment(hall,-11.73,3.135,"stock room"):return
	hero.cam_pitch=.417
	if not await walk_segment(hall,-11.863,-7.502,"cast iron stair"):return
	expect(absf(hall.to_local(hero.position).y-4.12)<.132,"editorial floor")
	hero.cam_pitch=-.061
	if not await walk_segment(hall,-8.728,-7.481,"top of stair"):return
	hero.cam_yaw=hall.rotation.y-PI
	await picture("editorial")
	if not await walk_segment(hall,-8.734,2.037,"original edition"):return
	hero.cam_pitch=-.472
	await picture("copy_desk")
	tap_use()
	await picture("gazette",6)
	expect(game.hud.paper.visible and game.hud.modal_open,"read last edition")
	var paper=game.hud.paper
	var center:Vector2=paper.page_rect().get_center()
	var distance_before:=hero.cam_dist
	var magnify:=InputEventMagnifyGesture.new()
	magnify.factor=1.38
	magnify.position=get_viewport().get_final_transform()*center
	Input.parse_input_event(magnify)
	Input.flush_buffered_events()
	expect(is_equal_approx(paper.magnification,1.38) and center.distance_to(paper.page_rect().get_center())<.5,"keep the line of type under the pointer")
	var scroll:=InputEventPanGesture.new()
	scroll.position=magnify.position
	scroll.delta=Vector2(.0,3.)
	Input.parse_input_event(scroll)
	Input.flush_buffered_events()
	expect(paper.offset>.6 and hero.cam_dist==distance_before,"two-finger scroll moves the page without zooming the player")
	magnify=magnify.duplicate()
	magnify.factor=.5
	Input.parse_input_event(magnify)
	Input.flush_buffered_events()
	expect(paper.magnification==1. and paper.offset==.0,"pinch back to the full front page")
	tap_use(KEY_SPACE)
	await picture("headlines",5)
	for k in 7:tap_use(KEY_S)
	await picture("notice",5)
	expect(paper.magnification==paper.READING_SCALE and paper.offset==1.,"zoom and scroll to missing courier")
	tap_use(KEY_E)
	expect(not game.hud.modal_open and not game.hud.paper.visible,"put the paper down")
	if not await walk_segment(hall,-8.707,-7.498,"return to the stair"):return
	if not await walk_segment(hall,-11.841,-7.463,"downstairs landing"):return
	if not await walk_segment(hall,-11.826,3.193,"descend press stair"):return
	if not await walk_segment(hall,-9.512,5.582,"paper sellers gate"):return
	hero.cam_pitch=.112
	if not await walk_segment(hall,-9.512,12.484,"walk out by front desk"):return
	expect(absf(hall.to_local(hero.position).y)<.164,"street outside paper")


func barber_mirror()->void:
	var shop:=world.city.gallery
	var glass:=world.city.mirror
	hero.activate_at(shop.to_global(Vector3(-1.228,.041,12.332)),shop.rotation.y)
	hero.cam_pitch=.317
	await picture("shears")
	hero.cam_pitch=.113
	if not await walk_segment(shop,-.684,4.478,"through barber door"):return
	hero.cam_pitch=-.04
	await picture("barber")
	if not await walk_segment(shop,-.524,-.054,"between chairs"):return
	hero.cam_pitch=.087
	hero.cam_yaw=shop.rotation.y
	await picture("silver")
	var frame:=glass.to_local(hero.camera.get_camera_transform().origin)
	if DisplayServer.get_name()!="headless":
		var reflected:=glass.to_local(glass.view.lens.global_position)
		expect(glass.view.render_target_update_mode==SubViewport.UPDATE_ALWAYS and reflected.distance_to(Vector3(frame.x,frame.y,-frame.z))<.042,"first-person reflection remains at equal distance")
		expect((glass.view.lens.cull_mask&FootController.BODY_LAYER)!=0 and (glass.view.lens.cull_mask&FootController.HANDS_LAYER)==0 and hero.close_view(),"mirror only sees full body")
	hero.cam_yaw=shop.rotation.y+.847
	hero.cam_pitch=-.283
	await picture("basin")
	hero.cam_yaw=shop.rotation.y
	hero.cam_pitch=.0
	tap_use(KEY_G)
	await picture("barber_revolver",33)
	expect(GameData.weapon_drawn and hero.weapon.full_size.is_visible_in_tree(),"body size and first person arms")
	tap_use(KEY_G)
	hero.activate_at(shop.to_global(Vector3(.599,.143,1.72)),shop.rotation.y+.343,true)
	hero.cam_pitch=.021
	await picture("parallax",33)
	if DisplayServer.get_name()!="headless":
		var center:=glass.view.lens.unproject_position(glass.global_position)/Vector2(glass.view.size)
		print("Glass centre on sensor ",center)
		expect(center.distance_to(Vector2(.5,.5))<.024,"off-axis eye shifts with mirror")
	tap_use(KEY_V)
	await picture("salon",32)
	hero.cam_yaw=shop.rotation.y-PI
	await picture("barber_exit")
	if DisplayServer.get_name()!="headless":expect(glass.view.render_target_update_mode==SubViewport.UPDATE_DISABLED,"back to mirror costs no rendering")
	tap_use(KEY_V)
	if not await walk_segment(shop,-.63,4.02,"on rug"):return
	if not await walk_segment(shop,-.68,11.24,"return to arcade"):return


func photographers()->void:
	var b:=world.city.gallery
	hero.activate_at(b.to_global(Vector3(-17.616,.091,23.572)),b.rotation.y-.476)
	hero.cam_pitch=.394
	await picture("oriel")
	if not await walk_segment(b,-8.023,13.681,"pass between the tram stop and the street tree"):return
	if not await walk_segment(b,-9.17,11.725,"down by tram stop"):return
	hero.cam_pitch=.016
	if not await walk_segment(b,-9.173,4.219,"photo shop entrance"):return
	hero.cam_yaw=b.rotation.y+.714
	await picture("display")
	if not await walk_segment(b,-9.356,-1.347,"under the stairs"):return
	hero.cam_yaw=b.rotation.y+2.254
	hero.cam_pitch=-.076
	await picture("bellows")
	hero.cam_yaw=b.rotation.y+.868
	await picture("sitting")
	if not await walk_segment(b,-10.528,-2.584,"approach studio stool"):return
	var studio=game.hud.studio
	var here:=hero.position
	var previous:=hero.model_root.transform
	tap_use()
	expect(studio.visible and game.hud.modal_open,"take a seat beside the shutter pedal")
	if not studio.visible:return
	await picture("sitter",23)
	tap_use(KEY_W)
	await picture("sitter_stern",24)
	expect(hero.pose.portrait_mood<.0 and hero.pose.face.get_blend_shape_value(hero.pose.shapes.Knit)>.81,"knit the brows without moving the stool")
	tap_use(KEY_LEFT)
	await picture("sitter_turn",29)
	expect(hero.pose.portrait_turn<-.4,"turn across the light")
	tap_use(KEY_ENTER)
	await get_tree().create_timer(1.37).timeout
	expect(studio.proof and studio.portrait=="" and not studio.frame.visible,"unconfirmed print is not in the shop")
	if studio.proof:
		await picture("proof_sheet")
		tap_use(KEY_S)
		expect(hero.pose.portrait_mood<.0,"exposed plate locks the expression")
		tap_use(KEY_R)
		expect(not studio.proof,"discard only the trial print")
		tap_use(KEY_DOWN)
		tap_use(KEY_S)
		tap_use(KEY_D)
		tap_use(KEY_D)
		await picture("sitter_smile",34)
		expect(hero.pose.portrait_mood>.0 and hero.pose.face.get_blend_shape_value(hero.pose.shapes.Smile)>.56,"a new expression after a retake")
		tap_use(KEY_ENTER)
		await get_tree().create_timer(1.54).timeout
		tap_use(KEY_ENTER)
		expect(studio.portrait.length()==54000 and studio.frame.visible,"place the chosen print in its brass frame")
	if studio.visible:tap_use(KEY_ESCAPE)
	expect(hero.pose.portrait_mood==.0,"restore field expression on leaving the stool")
	expect(hero.position.is_equal_approx(here) and hero.model_root.transform.is_equal_approx(previous),"return from the stool without moving the player")
	tap_use()
	tap_use(KEY_ESCAPE)
	expect(not studio.visible and studio.frame.visible,"cancel leaves the previous print intact")
	if not await walk_segment(b,-9.356,-1.347,"back out of the set"):return
	if not await walk_segment(b,-9.208,4.341,"back to stair foot"):return
	if not await walk_segment(b,-7.117,4.318,"beside display"):return
	hero.cam_pitch=.418
	if not await walk_segment(b,-7.17,-5.056,"climb twenty-three treads"):return
	expect(absf(b.to_local(hero.position).y-4.232)<.127,"studio landing")
	hero.cam_yaw=b.rotation.y+1.89
	hero.cam_pitch=.053
	await picture("archive")
	if not await walk_segment(b,-6.762,-4.918,"end of stair handrail"):return
	if not await walk_segment(b,-2.04,-4.916,"cross into flat"):return
	await picture("upper_rooms")
	if not await walk_segment(b,-1.835,3.806,"reach lounge"):return
	await picture("front_room")
	if not await walk_segment(b,-.921,7.119,"to the shutters"):return
	if not await walk_segment(b,-.956,10.297,"onto private balcony"):return
	expect(absf(b.to_local(hero.position).y-4.232)<.124,"stand on private balcony")
	hero.cam_yaw=b.rotation.y-.893-PI
	hero.cam_pitch=-.116
	await picture("neighbours")
	if not await walk_segment(b,-.926,7.146,"back through french doors"):return
	if not await walk_segment(b,-1.895,3.477,"stay clear of table"):return
	if not await walk_segment(b,-2.04,-4.918,"past beds"):return
	if not await walk_segment(b,-7.197,-4.922,"rejoin camera shop"):return
	hero.cam_pitch=-.269
	if not await walk_segment(b,-7.156,4.42,"down from flat"):return
	if not await walk_segment(b,-9.152,4.32,"next to frames"):return
	if not await walk_segment(b,-9.174,11.323,"out to gallery"):return
	expect(absf(b.to_local(hero.position).y)<.139,"back to pavement")


func tavern()->void:
	var b:=world.city.gallery
	hero.activate_at(b.to_global(Vector3(-13.72,.092,12.885)),b.rotation.y-1.294)
	hero.cam_pitch=.29
	await picture("arcades")
	if not await walk_segment(b,-11.723,8.37,"round camera shop"):return
	hero.cam_pitch=.019
	if not await walk_segment(b,-4.617,8.29,"under first arch"):return
	await picture("pole")
	if not await walk_segment(b,8.97,8.313,"enter end house"):return
	hero.cam_yaw=b.rotation.y
	hero.cam_pitch=.061
	await picture("oyster")
	if not await walk_segment(b,8.976,4.172,"through brass lights"):return
	hero.cam_pitch=.146
	await picture("ribs")
	if not await walk_segment(b,8.96,1.623,"round a fallen stool"):return
	hero.cam_yaw=b.rotation.y+.732
	hero.cam_pitch=-.278
	await picture("keel")
	if not await walk_segment(b,8.915,8.279,"leave the bar"):return
	if not await walk_segment(b,9.01,12.37,"by collapsed wall"):return
	expect(absf(b.to_local(hero.position).y)<.175,"end of houses")
	hero.activate_at(b.to_global(Vector3(25.75,0.,17.125)),b.rotation.y+.99)
	hero.cam_pitch=.35
	await picture("shell")
	hero.activate_at(b.to_global(Vector3(25.347,0.,2.026)),b.rotation.y+1.473)
	hero.cam_pitch=.558
	await picture("cutaway")


func traffic()->void:
	await landscape(-167.811,167.593,186,6,"city_limit")
	await landscape(-164.427,178.383,-151,-11,"lost_saloon")
	await landscape(-162.096,179.326,-167,-26,"under_bonnet")
	await landscape(-165.184,182.918,-89,-13,"hubcaps")
	await landscape(-163.912,184.41,-127,-17,"wreck_window")
	await landscape(-168.553,188.726,160,-5,"walk_signal")
	await landscape(-184.133,205.93,50,1,"waiting_room")
	await landscape(-193.697,201.137,21,-2,"stop")
	await landscape(-197.826,202.805,93,4,"west_tracks")
	await landscape(-166.254,209.733,-71,15,"demolition")
	await landscape(-139.713,218.484,173,18,"corner_tower")
	await landscape(-118.184,199.165,104,5,"gates")
	await landscape(-165.82,204.383,-82,1,"inland")
	set_atmosphere(17.61,1)
	await landscape(-165.053,214.829,45,12,"gaslight")
	set_atmosphere(21.57,3)
	await landscape(-163.534,177.168,-168,-5,"last_taxi")
	await landscape(-164.815,188.873,-179,9,"streetlights")
	await landscape(-176.71,205.38,62,2,"rain_stop")


func coast_walk()->void:
	var port:=world.city.port
	hero.activate_at(port.to_global(Vector3(.0,0.,12.941)),port.rotation.y)
	hero.cam_pitch=.193
	await picture("sea_road")
	if not await walk_segment(port,0.,-5.03,"over two brick arches"):return
	hero.cam_pitch=.194
	await picture("portal")
	if not await walk_segment(port,.0,-28.431,"under the cliff"):return
	hero.cam_pitch=.054
	await picture("tunnel")
	if not await walk_segment(port,.0,-43.831,"look out to sea"):return
	hero.cam_pitch=-.061
	await picture("daylight")
	if not await walk_segment(port,.0,-54.319,"above the harbour"):return
	hero.cam_pitch=-.094
	await picture("last_stop")
	hero.cam_yaw+=PI
	hero.cam_pitch=.217
	await picture("headland")
	if not await walk_segment(port,.0,-57.069,"beside the rail stop"):return
	if not await walk_segment(port,4.924,-57.042,"beneath the ticket canopy"):return
	if not await walk_segment(port,4.934,-63.583,"at the boat stair"):return
	hero.cam_pitch=-.432
	await picture("boat_stair")
	if not await walk_segment(port,4.934,-79.958,"both stair flights to the berth"):return
	var landing:=port.to_local(hero.position)
	expect(absf(landing.y+6.282)<.13,"stand on the timber landing above the sea")
	hero.cam_yaw+=1.491
	hero.cam_pitch=.161
	await picture("jetty")
	hero.cam_yaw-=1.491
	hero.cam_pitch=.263
	await picture("embark")
	var boat:=world.city.ferry
	var ramp:=boat.gangway
	if not await walk_segment(ramp,.0,-1.271,"walk onto the hinged gangway"):return
	hero.cam_pitch=-.643
	await picture("boarding_bridge",22)
	var contact:=ramp.to_local(hero.position)
	expect(hero.is_on_floor() and absf(contact.y)<.052 and absf(contact.x)<.39,"remain on the moving tread plate")
	var recovered:=Journey._landing(hero,hero.capsule,hero.position,.04)
	expect(recovered.is_finite() and absf(recovered.y-hero.position.y)<.05,"safe landing for a gangway save")
	if not await walk_segment(boat,4.922,.043,"cross gangway and enter ferry saloon"):return
	hero.cam_pitch=-.106
	await picture("packet_room")
	if not await walk_segment(boat,1.369,.011,"through saloon to promenade"):return
	if not await walk_segment(boat,1.364,-3.026,"at foot of bridge stairs"):return
	hero.cam_pitch=.22
	await picture("companionway")
	if not await walk_segment(boat,8.129,-3.039,"climb to the bridge"):return
	await picture("bow")
	expect(absf(boat.to_local(hero.position).y-3.073)<.07,"upper deck on moving ship")
	if not await walk_segment(boat,8.117,1.334,"enter wheelhouse"):return
	hero.cam_yaw=boat.global_rotation.y-PI*.55
	hero.cam_pitch=-.11
	await picture("brass_helm")
	if not await walk_segment(boat,8.127,-3.029,"out on the seaward wing"):return
	if not await walk_segment(boat,1.293,-3.014,"boat stairs down"):return
	if not await walk_segment(boat,1.315,.0,"beside saloon bench"):return
	if not await walk_segment(boat,4.948,.013,"return to saloon"):return
	if not await walk_segment(boat,4.914,2.842,"cross passenger room"):return
	hero.cam_yaw+=1.482
	hero.cam_pitch=-.114
	await picture("paddlebox")
	if not await walk_segment(port,4.921,-79.943,"cross from moving hull to dock"):return
	if not await walk_segment(port,4.917,-57.036,"climb from water to the tram"):return
	if not await walk_segment(port,.0,-57.067,"return to tracks"):return
	if not await walk_segment(port,.0,6.0,"tramway back to Grey Harbour"):return


func watch_bell()->void:
	var boat:=world.city.ferry
	var initial:=Vector3(8.018,3.087,.962)
	expect(boat.position.distance_to(boat.BERTH)<.116,"ferry begins at its mooring outside the starting camera")
	hero.activate_at(boat.to_global(initial),boat.global_rotation.y-PI*.616,true)
	hero.cam_pitch=-.076
	await picture("wheelhouse",51)
	var arch:=boat.gangway
	var start:=arch.rotation.x
	var change:=.0
	for tick in 87:
		await get_tree().physics_frame
		change=maxf(change,absf(arch.rotation.x-start))
		var contact:=boat.to_local(arch.to_global(Vector3(.0,-.044,-2.532)))
		if absf(contact.y-.033)>.002 or not arch.position.is_equal_approx(boat.PIN):
			expect(false,"gangway stays on deck and pinned at the dock")
			break
	expect(change>.0001,"deck responds to the waves")
	var offer=game._find_nearest_interactable()
	expect(offer!=null and offer.action=="bell","near the ship bell")
	if not offer:return
	hero.cam_yaw=boat.global_rotation.y-PI*.466
	hero.cam_pitch=.061
	await picture("roost",3)
	tap_use(KEY_E)
	await picture("alarm_bell",12)
	expect(absf(boat.bell.rotation.z)>.14,"clock bell swings")
	await picture("take_wing",19)
	expect(boat.birds.any(func(b):return b.airborne),"bell puts gulls to flight")
	await picture("flight",22)
	var first:=boat.elapsed
	tap_use(KEY_E)
	expect(is_equal_approx(first,boat.elapsed),"no double ring while swinging")
	await picture("sail",45)
	hero.cam_yaw=boat.global_rotation.y-PI*.271
	await picture("outward",74)
	expect(boat.to_local(hero.position).distance_to(initial)<.242,"stand on the moving deck without drifting")
	if not await walk_segment(boat,8.097,-3.064,"look out over water"):return
	hero.cam_yaw=boat.global_rotation.y-.065
	hero.cam_pitch=-.281
	await picture("astern",56)
	if not await walk_segment(boat,9.963,-3.036,"forward railing"):return
	hero.cam_yaw=boat.global_rotation.y-1.337
	hero.cam_pitch=-.147
	await picture("forepeak",19)
	if not await walk_segment(boat,8.14,-3.017,"beside the stairs"):return
	if not await walk_segment(boat,8.142,2.996,"cross the wheelhouse"):return
	hero.cam_yaw=boat.global_rotation.y-3.147
	hero.cam_pitch=.411
	await picture("shipping_office",14)
	hero.cam_pitch=-.123
	if not await walk_segment(boat,9.992,3.014,"harbour wing"):return
	for i in 1311:
		if boat.flock_age<0.:break
		await get_tree().physics_frame
	expect(not boat.birds.any(func(b):return b.airborne),"gulls resettle on the bow rail")
	hero.cam_yaw=boat.global_rotation.y-1.886
	hero.cam_pitch=-.361
	await picture("gannet",27)
	set_atmosphere(17.833,1)
	hero.activate_at(world.city.port.to_global(Vector3(5.316,.142,-64.591)),PI*.5,true)
	hero.cam_pitch=-.209
	await picture("evening_ferry",37)
	set_atmosphere(22.681,4)
	await picture("ferry_rain",39)


func _frame_cost(label:String,count:int=72,group:="WATER")->void:
	var timing:=preload("res://tests/frame_times.gd").new()
	timing.start()
	for i in count*4:
		await get_tree().process_frame
		if timing.samples.size()>=count:break
	var v:=get_viewport()
	expect(timing.finish(group+" "+label,v)>=count,"render samples "+label)
	print("GEOMETRY ",label,
		" calls=",v.get_render_info(Viewport.RENDER_INFO_TYPE_VISIBLE,Viewport.RENDER_INFO_DRAW_CALLS_IN_FRAME),
		" primitives=",v.get_render_info(Viewport.RENDER_INFO_TYPE_VISIBLE,Viewport.RENDER_INFO_PRIMITIVES_IN_FRAME),
		" shadows=",v.get_render_info(Viewport.RENDER_INFO_TYPE_SHADOW,Viewport.RENDER_INFO_PRIMITIVES_IN_FRAME),
		" mirror=",world.water.mirror.render_target_update_mode!=SubViewport.UPDATE_DISABLED)

func tide()->void:
	var port:=world.city.port
	var deck:=world.city.ferry
	var quality:=int(GameData.prefs.values.detail)
	hero.activate_at(deck.to_global(Vector3(10.061,3.111,2.973)),.307,true)
	hero.cam_pitch=-.347
	await picture("perch",37)
	hero.activate_at(port.to_global(Vector3(5.372,.172,-64.747)),PI*.5,true)
	hero.cam_pitch=-.223
	await picture("paddle_day",37)
	await _frame_cost("pier")
	hero.activate_at(port.to_global(Vector3(7.408,-6.127,-81.021)),.593,true)
	hero.cam_pitch=-.278
	await picture("fender",45)
	hero.activate_at(deck.to_global(Vector3(9.961,3.126,-3.172)),.47,true)
	hero.cam_pitch=-.256
	await picture("coastline",24)
	await _frame_cost("open sea")
	hero.cam_yaw=1.604
	hero.cam_pitch=-.346
	await picture("glints",24)
	set_atmosphere(17.833,1)
	await picture("silver_path",32)
	set_atmosphere(10.8,0)
	hero.activate_at(Vector3(-276.74,3.12,31.924),-.32,true)
	hero.cam_pitch=-.282
	await picture("coaster_day",43)
	hero.activate_at(Vector3(-93,0,-33.1),.516)
	hero.cam_pitch=-.192
	await picture("lake_default",37)
	await _frame_cost("lake")
	for detail in [0,3]:
		GameData.prefs.values.detail=detail
		GameData.prefs.apply(world)
		await picture("lake_tier_%d"%detail,45)
		await _frame_cost("lake %d"%detail)
	GameData.prefs.values.detail=quality
	GameData.prefs.apply(world)


func lakeside()->void:
	var reeds:=world.get_node("Cattail") as MultiMeshInstance3D
	var pads:=world.get_node("Blossom") as MultiMeshInstance3D
	expect(reeds!=null and pads!=null,"both littoral and floating plants")
	if not reeds or not pads:return
	for waterline in [reeds,pads]:
		var point:Vector3=waterline.multimesh.get_instance_transform(0).origin
		var d:=GameData.WATER_CENTER.direction_to(Vector2(point.x,point.z))
		var drop:=world.height_at(point.x,point.z)
		print(waterline.name," at ",point," floor ",drop)
		expect((is_equal_approx(point.y,world.water_y) and point.y>drop) if waterline==pads else (absf(drop-point.y)<.022),"tied to water or ground surface")
		var pt:=Vector2(point.x,point.z)+d*2.231
		for i in 19:
			if world.height_at(pt.x,pt.y)>world.water_y+.067:break
			pt+=d*.34
		hero.activate_at(Vector3(pt.x,0,pt.y),atan2(d.x,d.y))
		hero.cam_pitch=-.528 if waterline==pads else -.427
		await picture("blossom" if waterline==pads else "cattails",38)
		if waterline==pads:
			var mat:=waterline.multimesh.mesh.surface_get_material(0) as ShaderMaterial
			set_atmosphere(14.,4)
			await picture("lily_rain",65)
			expect(mat.get_shader_parameter("wind")==world.water.mats[0].get_shader_parameter("wind"),"waves drive leaf motion in rain")
			set_atmosphere(11.,0)
	await shore("slipway",-120,-26,9,-6,0)
	await shore("causeway",-145,-29,-6,-7,0)
	await shore("island",-89,-29,33,-14,1)
	await shore("shoal",-121,-30,7,-27,0)
	await shore("plant",-85,-118,-163,-5,0)
	await landscape(-183,-84,259,-13,"reed_bed")
	await landscape(-64,-109,125,-16,"bracken")
	await landscape(-153,-117,210,-18,"north_west")
	await landscape(-40,-55,54,-3,"light_on_water")


func tower_walk()->void:
	var lamp:=world.north.lantern
	var cab:Node3D=lamp.cab
	var lens:=lamp.drum
	hero.activate_at(cab.to_global(Vector3(47.807,0.,0.)),cab.global_rotation.y+PI*.5)
	hero.cam_pitch=.086
	await picture("waterworks")
	if not await walk_segment(cab,41.997,.0,"landward landing"):return
	if not await walk_segment(cab,34.781,.0,"twenty grated steps above intake"):return
	expect(absf(cab.to_local(hero.position).y-4.536)<.068,"above the intake mains")
	await picture("catwalk")
	if not await walk_segment(cab,11.886,.0,"walk above the lake"):return
	await picture("night_shift")
	if not await walk_segment(cab,4.683,.0,"sixteen steps to the cabin"):return
	expect(absf(cab.to_local(hero.position).y-7.384)<.089,"reach keeper's deck")
	if not await walk_segment(cab,.122,.0,"through the dogged door"):return
	hero.cam_pitch=-.148
	await picture("keeper")
	hero.cam_yaw=cab.global_rotation.y
	await picture("coolant")
	hero.cam_yaw=cab.global_rotation.y+PI
	await picture("helmet")
	if not await walk_segment(cab,4.804,.0,"out of the keeper's room"):return
	if not await walk_segment(cab,4.984,-4.154,"round the deck"):return
	if not await walk_segment(cab,-3.878,-4.162,"climb the lamp stair"):return
	expect(absf(cab.to_local(hero.position).y-11.584)<.084,"roof elevation")
	if not await walk_segment(cab,-3.742,.436,"reach the lamp room"):return
	await picture("lantern_deck")
	if not await walk_segment(cab,-1.692,.399,"through glazed lantern door"):return
	hero.cam_yaw=cab.global_rotation.y-PI*.5
	hero.cam_pitch=-.043
	await picture("prisms")
	if not await walk_segment(cab,-1.451,.999,"reach isolator"):return
	var item=game._find_nearest_interactable()
	if not item or item.action!="lantern":
		expect(false,"isolator in reach")
		return
	tap_use(KEY_E)
	await picture("off_grid",9)
	expect(not lamp.live and not GameData.flags.has("beacon"),"dead circuit can't spin the optic")
	world.north.restore_power()
	await picture("pilot_lamp",48)
	tap_use(KEY_E)
	await picture("incandescence",31)
	expect(GameData.flags.has("beacon") and lamp.live and lamp.beams.is_visible_in_tree(),"close isolator on live mains")
	set_atmosphere(21.6,0)
	hero.cam_yaw=cab.rotation.y-1.064
	var spin:=lens.rotation.y
	await picture("lantern",71)
	expect(absf(angle_difference(spin,lens.rotation.y))>.133,"motor turns the lens")
	tap_use(KEY_E)
	await picture("switched_off",5)
	expect(not GameData.flags.has("beacon") and not lamp.beams.visible,"turn off and persist")
	tap_use(KEY_E)
	await picture("ignition",13)
	if not await walk_segment(cab,-1.687,.46,"return to glass"):return
	if not await walk_segment(cab,-3.675,.513,"slip through lantern frame"):return
	hero.cam_yaw=cab.global_rotation.y-.25
	hero.cam_pitch=-.206
	await picture("by_beacon")
	if not await walk_segment(cab,-3.719,-4.061,"reach stair again"):return
	if not await walk_segment(cab,4.923,-4.133,"descend from dome"):return
	if not await walk_segment(cab,4.838,.036,"find jetty"):return
	hero.cam_pitch=-.249
	await picture("night_walk")
	if not await walk_segment(cab,18.517,.018,"return to jetty"):return
	hero.cam_pitch=.223
	hero.cam_yaw=cab.global_rotation.y+PI*.5
	await picture("signal")
	if not await walk_segment(cab,43.372,.016,"descend to shore"):return
	hero.cam_yaw=cab.global_rotation.y+PI*.5
	hero.cam_pitch=.136
	await picture("landfall")
	await landscape(-103,-28,336,7,"lantern_shore")
	set_atmosphere(19.74,4)
	await landscape(-121,-27,320,6,"sheets")
	set_atmosphere(21.34,0)
	await landscape(-121,-27,320,4,"crosslight")

func spillcheck()->void:
	var gate:=world.north.sluice
	var station:=world.north.station
	var at:=Vector3(-1.642,3.765,10.663)
	var aim:=Vector3(.0,2.466,.023)
	hero.activate_at(gate.to_global(Vector3(-.356,0,-14.521)),PI)
	hero.cam_pitch=-.113
	await picture("crest_road")
	if not await walk_segment(gate,-.374,-5.163,"on the spillway deck"):return
	await picture("gantry")
	if not await walk_segment(gate,-3.755,-6.95,"to the instrument cabinet"):return
	hero.cam_yaw=PI
	hero.cam_pitch=-.241
	await picture("valves")
	expect(absf(gate.to_local(hero.position).y-6.738)<.083,"maintenance platform on bedrock")
	var eye:=Camera3D.new()
	eye.fov=51.
	eye.near=.112
	eye.far=2600.
	gate.add_child(eye)
	eye.current=true
	eye.position=at
	eye.look_at(gate.to_global(aim))
	await picture("gravity",32)
	expect(not gate.powered and is_zero_approx(gate.opening),"passive outflow before restoration")
	var low:=gate.spray.position
	var slider:=gate.gate.position
	hero.camera.current=true
	hero.activate_at(station.to_global(Vector3(.063,0,1.861)),station.rotation.y)
	await picture("mains",27)
	tap_use()
	eye.current=true
	await get_tree().create_timer(1.253).timeout
	await picture("charging",9)
	expect(gate.powered and gate.opening>0. and gate.opening<1.,"raise centre gate continuously")
	await get_tree().create_timer(3.79).timeout
	await picture("discharge",14)
	print("Sluice rise ",gate.gate.position.y-slider.y,", reach ",gate.spray.position.z-low.z,", motor ",gate.opening,", sound ",gate.rush.playing)
	expect(is_equal_approx(gate.opening,1.) and gate.gate.position.y-slider.y>.788 and gate.spray.position.z-low.z>.91,"increased flow travels downstream")
	if AudioServer.get_driver_name()!="Dummy":expect(gate.rush.playing and gate.rush.stream.loop,"positional waterfall")
	var flow:Vector3=gate.lake.get_shader_parameter("sluice")
	var point:=gate.spray.global_position
	expect(Vector2(point.x,point.z).distance_to(Vector2(flow.x,flow.y))<.003,"particle and shader impact agree")
	set_atmosphere(15.,4)
	await picture("stormwater",60)
	set_atmosphere(16.842,0)
	eye.position=Vector3(-4.744,1.242,5.574)
	eye.look_at(gate.to_global(Vector3(-.299,1.837,.779)))
	await picture("boil")
	eye.position=Vector3(11.33,4.162,13.277)
	eye.look_at(gate.to_global(Vector3(2.476,4.256,-1.29)))
	await picture("headwall")
	eye.position=Vector3(-5.425,21.226,29.63)
	eye.look_at(gate.to_global(Vector3(.0,8.492,-9.)))
	await picture("bank_slope")
	set_atmosphere(21.83,0)
	eye.position=Vector3(-13.957,3.258,23.472)
	eye.look_at(gate.to_global(Vector3(-1.267,3.856,-1.028)))
	await picture("return_flow")

func dial_check()->void:
	var hud:HudController=game.hud
	var gauge:=hud.instruments
	var bike:Courier=game.bike
	hero.activate_at(Vector3(-149.87,4.,85.),.51)
	await picture("instrument_walk",40)
	expect(gauge.here.distance_to(Vector2(hero.position.x,hero.position.z))<.09 and gauge.range_m<47.,"walker map centers on actual position")
	tap_use(KEY_N)
	await get_tree().process_frame
	tap_use(KEY_DOWN)
	tap_use(KEY_ENTER)
	GameData.tank_sp=105
	GameData.hero_hp=31
	tap_use(KEY_G)
	GameData.hand_ammo=3
	await picture("instrument_alert",27)
	expect(not hud.field_map.goal.is_empty() and gauge.echo_hp>GameData.hero_hp,"waypoint and damage trail")
	tap_use(KEY_R)
	await picture("instrument_reload",33)
	expect(hero.weapon.reload_left>.0,"actual reload while route visible")
	hud.field_map.clear_course()
	GameData.weather_index=1
	GameData.time_of_day=21.8
	set_atmosphere(GameData.time_of_day,GameData.weather_index)
	hero.activate_at(world.city.to_global(Vector3(.0,0.,-16.7)),PI)
	await picture("instrument_night",41)
	hero.activate_at(world.mine.to_global(Vector3(.0,-world.mine.DEPTH,-8.291)),.0,true)
	tap_use(KEY_L)
	await picture("instrument_mine",47)
	expect(gauge.below and gauge.range_m<28.,"underground map uses tunnel level")
	GameData.weather_index=4
	GameData.time_of_day=12.1
	set_atmosphere(GameData.time_of_day,GameData.weather_index)
	hero.activate_at(bike.to_global(Vector3(-1.42,.0,.31)),bike.rotation.y)
	await picture("instrument_rain",18)
	bike.mount(true)
	tap_use(KEY_L)
	hero.first_person=false
	await picture("instrument_ride",28)
	expect(bike.occupied and not gauge.below and gauge.range_m>30.,"road instruments on motorcycle")

func faults()->void:
	await landscape(196.734,66.17,-90.,6.,"saddle")
	await landscape(206.27,67.912,-93.2,9.,"approach_wash")
	await landscape(220.316,78.875,-39.14,8.,"wash")
	await landscape(212.51,58.22,-133.,5.9,"fans")
	await landscape(221.,51.,-127.,7.3,"raking")
	await landscape(176.68,64.,-92.8,3.,"pipeline")
	await landscape(165.363,42.64,-127.,2.,"caravan_road")
	await landscape(181.129,8.778,-159.,5.,"plateau")
	await landscape(110.277,11.538,-133.,2.83,"south_ridge")
	await landscape(42.,-5.,-75.28,4.3,"sentry")
	await landscape(4.115,6.65,-78.25,3.66,"throat")
	await landscape(-68.,43.14,-66.,4.351,"trunk_line")
	await landscape(-156.2,25.,174.,1.6,"mining_town")
	await landscape(-202.26,105.72,-173.7,3.72,"west_rise")
	await landscape(-166.34,151.51,179.48,4.63,"coastal_road")
	await landscape(-97.34,81.71,-138.26,4.4,"wastes")
	await landscape(-47.28,178.16,113.,5.54,"beyond")
	await landscape(-42.64,-146.,-17.,6.76,"service_road")
	await landscape(-13.,-114.73,-94.91,1.22,"narrows")

func freighter()->void:
	var body:Node3D=world.flight
	await landscape(196.734,66.17,-90.,6.,"saddle")
	await landscape(206.27,67.912,-93.2,9.,"approach_wash")
	await landscape(220.316,78.875,-39.14,8.,"wash")
	await landscape(212.51,58.22,-133.,5.9,"fans")
	await landscape(221.,51.,-127.,7.3,"raking")
	await landscape(219.947,48.224,-126.,-7.631,"broken_engine")
	await landscape(211.126,50.47,-125.,-.6,"broken_wing")
	for id in ["air_bridge","tailplane","torn_engine","wing_tip"]:
		var shell:=body.get_node(id).get_child(0) as MeshInstance3D
		var low:=INF
		for v in shell.global_transform*shell.mesh.get_faces():
			low=minf(low,v.y-world.height_at(v.x,v.z))
		expect(low<.0 and low> -3.64,"%s wreck contact %.2f m"%[id,low])
	hero.activate_at(body.to_global(Vector3(.03,0,15.159)),body.rotation.y)
	hero.cam_pitch=.053
	await picture("aft")
	if not await walk_segment(body,.0,5.113,"cargo ramp"):return
	expect(absf(body.to_local(hero.position).y-.784)<.08,"cargo deck")
	await picture("hold")
	if not await walk_segment(body,.0,-5.312,"through the hold"):return
	hero.cam_pitch=.152
	await picture("pressure_door")
	if not await walk_segment(body,.0,-10.492,"forward steps"):return
	hero.cam_pitch=-.331
	expect(absf(body.to_local(hero.position).y-1.531)<.08,"flight deck")
	await picture("flight_deck")
	tap_use(KEY_E)
	await get_tree().create_timer(1.17).timeout
	await picture("homing")
	expect(GameData.flags.get("flight",false) and world.flight.charge>.99 and world.flight.lamps[-1].light_energy>4.1,"emergency battery lights the whole aircraft")
	tap_use(KEY_E)
	await get_tree().create_timer(.41).timeout
	expect(not GameData.flags.has("flight") and not world.flight.radio.playing and world.flight.charge==.0,"isolate the receiver")
	tap_use(KEY_E)
	hero.cam_yaw=body.rotation.y+PI
	hero.cam_pitch=-.168
	await picture("eve")
	if not await walk_segment(body,.0,2.01,"leave the cabin"):return
	hero.cam_yaw=body.rotation.y
	hero.cam_pitch=-.106
	await picture("relief_flight")
	hero.cam_yaw=body.rotation.y-1.53
	await picture("gauze")
	if not await walk_segment(body,.0,14.53,"off the ramp"):return
	expect(absf(body.to_local(hero.position).y)<.14,"back on sand")
	hero.cam_yaw=body.rotation.y
	hero.cam_pitch=.118
	await picture("air_tail")
	await landscape(210.987,85.814,-59.28,9.357,"empennage")
	await landscape(222.,46.13,-138.242,6.11,"four_blades")
	await landscape(222.24,53.171,-127.09,21.484,"bent_prop")
	set_atmosphere(17.37,0)
	await landscape(207.1,63.143,-95.4,6.3,"aerodrome")
	set_atmosphere(22.39,0)
	await landscape(213.616,71.531,-73.73,5.1,"distress")

func headlands()->void:
	var cliffs:=world.get_node("OldWorld/Outcrops")
	var depths:=world.get_world_3d().direct_space_state
	var solid:=0
	var complete:=true
	for rock:Node3D in cliffs.get_children():
		var shell:=rock.get_child(0) as MeshInstance3D
		var stone:=shell.get_surface_override_material(0) as ShaderMaterial
		for slot in ["diffuse","arm","detail"]:
			if not stone.get_shader_parameter(slot) is Texture2D:
				complete=false
				print("Map missing: ",shell.name," ",slot)
		var body:=rock.get_node("bedrock")
		var hit:=false
		var bounds:=shell.mesh.get_aabb()
		for ax in [.51,.32,.77,.63,.195,.86]:
			for az in [.85,.76,.61,.93]:
				var p:=rock.to_global(bounds.position+bounds.size*Vector3(ax,1.,az))
				var q:=PhysicsRayQueryParameters3D.create(p+Vector3.UP,p-Vector3.UP*38.,1)
				if depths.intersect_ray(q).get("collider")==body:
					hit=true
					break
			if hit:break
		if hit:solid+=1
		else:print("No exposed top ",rock.position)
	print("Exposed rocks ",solid," / ",cliffs.get_child_count())
	expect(complete,"PBR maps resolved for all transplanted ledges")
	expect(solid==cliffs.get_child_count(),"cliff collision on each exposed crest")
	await landscape(-256.,52.23,153.,6.5,"south_bluff")
	await landscape(-260.92,-3.,-18.61,4.25,"wreck_beach")
	await landscape(-249.2,88.5,189.,-24.73,"back_slope")
	await landscape(-233.,117.,87.7,-23.76,"grass_edge")
	await landscape(27.253,-13.18,32.81,11.6,"road_cut")
	await landscape(59.2,-10.54,-140.76,8.62,"escarpment")
	await landscape(45.51,-13.72,-29.,13.8,"talus")
	await landscape(69.882,-9.733,115.6,4.562,"westbound")
	# Move a survey camera along the sea at deck height. Do not ground
	# the player below sea level or switch off the reflection pass.
	hero.activate_at(Vector3(-258.4,0.,43.),0.)
	var deck:=Camera3D.new()
	deck.fov=67.
	add_child(deck)
	deck.current=true
	for shot in [
		[Vector3(-291.18,4.102,82.124),Vector3(-261.,4.,96.),"breakers"],
		[Vector3(-268.289,2.35,128.917),Vector3(-253.23,2.743,119.34),"tideline"],
		[Vector3(-303.08,6.429,150.07),Vector3(-264.78,5.213,177.816),"caps"],
		[Vector3(-276.75,2.38,187.382),Vector3(-256.039,4.423,188.68),"outer_point"],
		[Vector3(-279.514,5.24,-51.421),Vector3(-252.016,4.18,-31.827),"inlet"],
		[Vector3(-278.782,6.180,-95.112),Vector3(-257.485,3.87,-113.317),"reef"],
		[Vector3(-275.835,2.045,-90.42),Vector3(-257.934,3.248,-79.873),"rocks"],
		[Vector3(-286.3,3.24,-130.621),Vector3(-256.3,4.651,-138.82),"gully"]
	]:
		deck.global_position=shot[0]
		deck.look_at(shot[1])
		await picture(shot[2],21)
		if world.water.mirror.render_target_update_mode==SubViewport.UPDATE_DISABLED:
			expect(false,"mirror missing at "+shot[2])
	hero.camera.current=true
	deck.queue_free()


func transmission()->void:
	var line:=world.north.line
	print("Line ",line)
	expect(line.size()==5 and line[-1].distance_to(line[0])>209.,"five distinct powerline footings")
	for i in line.size():
		var p:=line[i]
		var h:=world.height_at(p.x,p.y)
		expect(world.north.under_wires(p) and world.road_distance(p.x,p.y)>6.31 and h>3.6,"tower footing clear of carriageway")
	hero.activate_at(Vector3(-41,0,-162.),0.)
	var drone:=Camera3D.new()
	drone.fov=55.
	add_child(drone)
	drone.current=true
	for shot in [
		[Vector3(-62.58,58.,-163.228),Vector3(-62.47,7.79,-169.8),"busbars"],
		[Vector3(-26.46,17.741,-123.617),Vector3(-59.16,21.74,-150.94),"outgoing"],
		[Vector3(-42.47,21.486,-74.349),Vector3(-20.5,15.423,-94.638),"powerlines"],
		[Vector3(19.27,42.119,-12.29),Vector3(-2.26,18.222,-44.794),"hilltop"],
		[Vector3(-7.119,15.473,35.882),Vector3(22.7,14.161,23.857),"end_line"],
		[Vector3(22.381,41.62,61.079),Vector3(28.134,9.,45.613),"collapse_site"]
	]:
		drone.global_position=shot[0]
		drone.look_at(shot[1])
		await picture(shot[2],20)
	drone.queue_free()
	hero.camera.current=true
	await landscape(-40.581,-146.83,72.1,21.4,"overhead")
	await landscape(-26.24,-119.83,-27.18,21.39,"crossing_over")
	await landscape(-27.272,-68.88,-112.9,11.7,"relay")
	await landscape(-4.43,-5.67,-4.12,13.82,"northern_line")
	await landscape(-3.42,7.31,-121.,7.18,"turn_off")
	await landscape(44.24,32.598,66.28,8.18,"south_leg")
	await landscape(38.03,72.07,29.27,3.88,"beyond_camp")
	await landscape(31.97,44.46,41.57,-18.46,"insulators")
	await landscape(28.72,45.17,179.16,-22.08,"wire_fail")
	await landscape(17.72,14.37,200.39,17.86,"buckled")
	await landscape(-60.36,-166.71,114.,30.84,"feeders")


func manual_plates()->void:
	# Source photographs for the printed field guide. Keep candidates in
	# shots until reviewed, so running QA never changes a shipped texture.
	if DisplayServer.get_name()=="headless":
		expect(false,"field guide photography needs a 3D renderer")
		return
	var folder:String=game._shot_dir.path_join("plates")
	DirAccess.make_dir_recursive_absolute(folder)
	game.hud.hide()
	var tank:TankController=game.tank
	var bike:Courier=game.bike
	var eye:=Camera3D.new()
	eye.near=.048
	add_child(eye)
	eye.current=true
	var p:=tank.position
	var b:=Vector3(-132.,world.height_at(-132.,21.)+.065,21.)
	hero.first_person=false
	hero.activate_at(Vector3(-123,0,15),-3.036)
	hero.cam_pitch=-.056
	hero.pose.blink_time=hero.pose.time+16.
	for i in 28:await get_tree().physics_frame
	game.set_physics_process(false)
	tank.rotation.y=2.161
	tank.turret.rotation.y=.134
	tank.gun_pivot.rotation.x=.054
	var h:=hero.position
	var city:=Vector3(-164.815,10.44,188.873)
	var v:=Vector3(147.,world.height_at(147.,117.)+1.62,117.)
	for shot in [
		["treads",p+Vector3(.141,2.183,11.94),p+Vector3(-1.45,1.29,.093),38.,10.81,0],
		["pilot",h+Vector3(1.059,1.512,1.993),h+Vector3(0,1.405,0),28.7,8.18,0],
		["saddle",b+Vector3(2.944,1.461,.364),b+Vector3(.0,.669,.0),43.,9.27,0],
		["route",v,v+Basis.from_euler(Vector3(.107,deg_to_rad(155.),0.))*Vector3.FORWARD,55.,15.29,0],
		["night",city,city+Vector3(.02,.156,1.),55.,18.11,0]
	]:
		if shot[0]=="saddle":
			bike.position=b
			bike.rotation.y=-.2947
			bike.contact=false
			bike.velocity=Vector3.ZERO
			for i in 27:
				await get_tree().physics_frame
				bike.step(1./60.)
		set_atmosphere(shot[4],shot[5])
		eye.position=shot[1]
		eye.look_at(shot[2])
		eye.fov=shot[3]
		for i in 42:await get_tree().process_frame
		await game.capture_frame()
		var photo:=get_viewport().get_texture().get_image()
		var dims:=photo.get_size()
		var y:=mini(dims.y,roundi(dims.x*.75))
		var area:=Vector2i(roundi(y*4./3.),y)
		var plate:=photo.get_region(Rect2i(Vector2i(Vector2(dims-area)*.5),area))
		expect(plate.save_jpg(folder.path_join(shot[0]+".jpg"),.966)==OK,"manual plate "+shot[0])
	hero.camera.current=true
	eye.queue_free()


func ward()->void:
	var clinic:Node3D=world.get_node("Bobu/clinic")
	var wagon:Node3D=clinic.get_node("ambulance")
	var tin:Node3D=wagon.get_node("pharmacy_tin")
	hero.activate_at(wagon.to_global(Vector3(0,0,5.479)),wagon.global_rotation.y)
	hero.cam_pitch=-.049
	await picture("dispensary_steps",28)
	var eye:=Camera3D.new()
	add_child(eye)
	eye.current=true
	for shot in [
		[Vector3(-6.827,1.936,6.536),Vector3(.0,1.439,.3),37.,"ambulance"],
		[Vector3(4.71,1.286,-6.752),Vector3(.0,1.487,-.287),36.,"rescue"],
		[Vector3(-2.797,.909,2.028),Vector3(-1.06,.496,1.556),39.,"hub"],
		[Vector3(-3.748,2.433,-3.22),Vector3(-.108,1.942,-1.745),42.,"windscreen"],
		[Vector3(-7.917,8.895,10.012),Vector3(.0,1.46,.0),47.,"annex"]
	]:
		eye.position=wagon.to_global(shot[0])
		eye.look_at(wagon.to_global(shot[1]))
		eye.fov=shot[2]
		await picture(shot[3],20)
	hero.camera.current=true
	eye.queue_free()
	var have:=GameData.capsules
	for sign_x:float in [-1.,1.]:
		# Frame the cross and the observation glass before stepping up
		# to the panel. At arm's length the raised trim fills the lens.
		hero.activate_at(wagon.to_global(Vector3(sign_x*2.639,0,.314)),wagon.global_rotation.y+sign_x*2.174)
		hero.cam_pitch=.221
		await picture("pharmacy_window" if sign_x>0 else "medallion",18)
		hero.activate_at(wagon.to_global(Vector3(sign_x*1.51,0,.347)),wagon.global_rotation.y+PI*.5*sign_x)
		for i in 18:await get_tree().physics_frame
		var ray:=PhysicsRayQueryParameters3D.create(hero.position+Vector3.UP*1.41,wagon.to_global(Vector3(0,2.197,.347)),1)
		var hit:=world.get_world_3d().direct_space_state.intersect_ray(ray)
		expect(not hit.is_empty() and wagon.is_ancestor_of(hit.collider),"the ambulance shell shields the cabinet from outside")
		tap_use()
		expect(tin.visible and not GameData.flags.has("pharmacy") and not game.hud.modal_open,"closed panels block collection")
	hero.activate_at(wagon.to_global(Vector3(0,0,5.291)),wagon.global_rotation.y)
	await picture("toward_ward",17)
	if not await walk_segment(wagon,0.,2.448,"climb ambulance steps"):return
	hero.cam_pitch=-.407
	await picture("van_interior",26)
	if not await walk_segment(wagon,0.,1.291,"cot and medicine cabinet"):return
	hero.cam_pitch=-.548
	await picture("surgical_tin")
	var target=game._find_nearest_interactable()
	expect(target!=null and target.action=="pharmacy" and tin.visible,"reach the medicine case")
	tap_use()
	tap_use()
	expect(not tin.visible and GameData.capsules==have+2 and GameData.flags.has("pharmacy"),"one box, even on repeated use")
	hero.cam_yaw=wagon.global_rotation.y+PI
	hero.cam_pitch=-.267
	await picture("medicine_run")
	await walk_segment(wagon,0,5.313,"descend to clinic forecourt")
	hero.activate_at(clinic.to_global(Vector3(0,.01,1.211)),clinic.global_rotation.y)
	await picture("clinic_desk",18)
	GameData.hero_hp=13
	tap_use()
	expect(GameData.hero_hp==GameData.hero_mhp,"clinic remains open after taking the case")


func contact_surfaces()->void:
	await get_tree().physics_frame
	var inn:=world.get_node("LadoTown/inn") as Node3D
	var light:Node3D=world.north.lantern.cab
	var samples:={
		"boards":inn.to_global(Vector3(-2.47,4.66,5.455)),
		"steel":light.to_global(Vector3(15.165,5.3,.51)),
		"stone":light.to_global(Vector3(16.256,5.3,.51)),
		"sand":Vector3(92.,14.,166.),
		"earth":Vector3(-72.,25.,41.),
		"water":Vector3(-126.,14.,-64.)
	}
	var space:=world.get_world_3d().direct_space_state
	for kind in samples:
		var start:Vector3=samples[kind]
		var hit:=space.intersect_ray(PhysicsRayQueryParameters3D.create(start,start+Vector3.DOWN*37.,1))
		var heard:=world.contact_material(hit)
		expect(not hit.is_empty() and heard==kind,"ground %s, found %s at %s"%[kind,heard,hit.get("position","unknown")])
		for i in 4:
			var stream=SoundEngine._streams.get("step_%s_%d"%[kind,i])
			expect(stream!=null and stream.get_length()>.19,"%s step %d"%[kind,i])
	if failures:return
	hero.activate_at(light.to_global(Vector3(47.807,0.,.0)),light.global_rotation.y+PI*.5)
	await picture("intake_steps",14)
	if not await walk_segment(light,41.997,.0,"approach across shore landing"):return
	if not await walk_segment(light,34.6,.0,"up metal steps"):return
	if not await walk_segment(light,15.16,.0,"walk mixed steel and paving on the same body"):return
	expect(absf(light.to_local(hero.position).y-4.536)<.068,"no falling through floor seams")


func uphill_orchard()->void:
	var garden:=world.orchard
	hero.activate_at(garden.to_global(Vector3(garden.STAIR[0],.037,3.02)),garden.rotation.y,true)
	hero.cam_pitch=.248
	await picture("fruit_lane")
	for i in 3:
		var step_x:float=garden.STAIR[i]
		var z:float=-i*garden.BAY
		if i>0 and not await walk_segment(garden,step_x,z+2.91,"cross picking row"):return
		if not await walk_segment(garden,step_x,z-3.286,"up stone flight %d"%(i+1)):return
		expect(absf(garden.to_local(hero.position).y-garden.RISE*(i+1))<.048,"rise of fifteen stone treads")
	hero.cam_pitch=-.09
	# Leave the last handrail behind before crossing to the orchard side
	# of the retaining wall. The valve is just ahead of the apple trees.
	if not await walk_segment(garden,-8.704,-18.26,"turn on upper landing"):return
	if not await walk_segment(garden,-7.168,-16.739,"pass the last rail"):return
	if not await walk_segment(garden,garden.TAP.x,-16.672,"approach water bowser"):return
	hero.cam_yaw=garden.rotation.y
	hero.cam_pitch=-.306
	await picture("turn_tap")
	tap_use()
	for i in 74:await get_tree().physics_frame
	expect(garden.timer>0. and garden.flow>.99 and garden.sprinklers.size()==28 and garden.sprinklers[0].emitting,"twenty-eight live irrigation jets")
	if failures:return
	var connected:=garden.streams.size()==garden.sprinklers.size()
	for i in garden.streams.size():
		var core:=garden.streams[i]
		var mouth:=core.to_global(Vector3(.181,.029,.0))
		connected=connected and core.visible and mouth.distance_to(garden.sprinklers[i].global_position)<.001
	expect(connected and garden.jet_water.get_shader_parameter("pressure")>.99,"continuous jets meet both moving nozzles of every head")
	var theta:=garden.rotors[0].rotation.y
	hero.cam_yaw=garden.rotation.y+1.147
	hero.cam_pitch=-.23
	await picture("orchard_row")
	expect(not is_equal_approx(theta,garden.rotors[0].rotation.y) and garden.water>.142,"rotating arms wet the earth")
	if not await walk_segment(garden,.735,-16.652,"walk along spraying orchard"):return
	hero.cam_yaw=garden.rotation.y+.173
	hero.cam_pitch=-.256
	await picture("jets")
	if not await walk_segment(garden,.751,-18.141,"step closer to the rotating jets"):return
	hero.cam_yaw=garden.rotation.y+.428
	hero.cam_pitch=-.431
	await picture("sprinkler_head")
	if not await walk_segment(garden,.756,-16.658,"back to the picking lane"):return
	hero.cam_yaw=garden.rotation.y-.277
	hero.cam_pitch=-.43
	await picture("watering")
	if not await walk_segment(garden,garden.TAP.x,-16.665,"return to operator wheel"):return
	hero.cam_yaw=garden.rotation.y
	tap_use()
	for i in 72:await get_tree().physics_frame
	expect(garden.timer==0. and garden.flow==0. and not garden.sprinklers[0].emitting and garden.water>.1,"tap closes before the damp soil dries")
	expect(garden.streams.all(func(core):return not core.visible),"no water columns left on the nozzles after shutoff")

func ice_house()->void:
	await uphill_orchard()
	if failures:return
	var shop:=world.get_node("LadoTown/shop_item") as Node3D
	hero.activate_at(shop.to_global(Vector3(5.384,.0,-5.259)),shop.rotation.y+PI*.5)
	hero.cam_pitch=.256
	await picture("north_alley",29)
	if not await walk_segment(shop,-2.568,-5.24,"climb north market staircase"):return
	expect(absf(shop.to_local(hero.position).y-3.972)<.069,"twenty one steps")
	hero.cam_yaw=shop.rotation.y+PI
	hero.cam_pitch=.0
	await picture("fire_escape")
	if not await walk_segment(shop,-2.571,-.117,"enter fruit workshop"):return
	hero.first_person=true
	hero.cam_pitch=-.186
	hero.cam_yaw=shop.rotation.y+1.41
	await picture("reduction")
	hero.cam_yaw=shop.rotation.y-2.38
	await picture("bottle_rack")
	var before:=world.mill_rolls[0].basis
	hero.cam_yaw=shop.rotation.y+PI
	await picture("cider")
	expect(not before.is_equal_approx(world.mill_rolls[0].basis),"working fruit mill")
	if not await walk_segment(shop,-2.667,1.644,"approach rollers"):return
	hero.cam_yaw=shop.rotation.y+PI-.083
	hero.cam_pitch=-.374
	await picture("crusher")
	if not await walk_segment(shop,-2.04,.017,"return to partition"):return
	if not await walk_segment(shop,2.097,.017,"cross glazed wall"):return
	hero.cam_pitch=-.151
	hero.cam_yaw=shop.rotation.y-.59
	await picture("keepers_bed")
	hero.cam_pitch=-.26
	hero.cam_yaw=shop.rotation.y-1.902
	await picture("domestic")
	if not await walk_segment(shop,2.439,2.141,"front room"):return
	hero.cam_yaw=shop.rotation.y+PI
	hero.cam_pitch=-.22
	await picture("french_doors")
	if not await walk_segment(shop,2.337,4.771,"through sliding doors"):return
	expect(shop.to_local(hero.position).y>3.87,"walkable street balcony")
	hero.cam_yaw=shop.rotation.y-2.846
	await picture("marigolds")
	if not await walk_segment(shop,2.408,.151,"leave balcony"):return
	if not await walk_segment(shop,-2.4,.057,"back to cold room"):return
	if not await walk_segment(shop,-2.411,-5.227,"rear exit"):return
	if not await walk_segment(shop,5.332,-5.262,"descend stairs into street"):return
	expect(shop.to_local(hero.position).y<.24,"return to ground")
	hero.first_person=false
	hero.activate_at(shop.to_global(Vector3(-5.848,.0,14.822)),shop.rotation.y-.428)
	hero.cam_pitch=.179
	await picture("bottlers")
	set_atmosphere(20.41,0)
	before=world.mill_rolls[0].basis
	await picture("lamp_in_window",23)
	expect(before.is_equal_approx(world.mill_rolls[0].basis),"mill stops after closing")


func navigator()->void:
	var shop:Node3D=world.get_node("Bobu/souk")
	var scope=game.hud.spyglass
	hero.activate_at(shop.to_global(Vector3(-7.411,.0,6.847)),shop.rotation.y)
	hero.cam_pitch=.284
	await picture("stone_stair")
	if not await walk_segment(shop,-7.411,-2.175,"climb outer wall"):return
	hero.cam_pitch=-.034
	hero.cam_yaw=shop.rotation.y-PI*.5
	await picture("arched_room")
	if not await walk_segment(shop,-4.612,-2.173,"enter surveyor's house"):return
	if not await walk_segment(shop,-4.366,-1.298,"walk along map table"):return
	if not await walk_segment(shop,-2.184,-1.239,"reach chart"):return
	hero.cam_yaw=shop.rotation.y
	hero.cam_pitch=-.426
	await picture("navigation")
	hero.cam_yaw=shop.rotation.y-.744
	hero.cam_pitch=-.091
	await picture("ecliptic")
	hero.cam_yaw=shop.rotation.y-1.857
	hero.cam_pitch=-.141
	await picture("silk")
	if not await walk_segment(shop,-1.739,2.261,"step out under balcony arch"):return
	hero.cam_pitch=-.077
	hero.cam_yaw=shop.rotation.y-2.252
	await picture("over_spices")
	if not await walk_segment(shop,2.848,2.454,"cross the upper balcony"):return
	if not await walk_segment(shop,4.441,3.081,"turn below second stair"):return
	if not await walk_segment(shop,4.443,-3.152,"east stair to rooftop"):return
	if not await walk_segment(shop,2.259,-2.735,"under roof rails"):return
	expect(absf(shop.to_local(hero.position).y-7.578)<.088,"on roof paving")
	if not await walk_segment(shop,-4.088,-2.297,"pass under return flight"):return
	if not await walk_segment(shop,-4.084,.036,"below the wind screen"):return
	if not await walk_segment(shop,2.321,.011,"climb first return"):return
	if not await walk_segment(shop,2.393,-2.176,"turn on the half landing"):return
	if not await walk_segment(shop,-4.818,-2.319,"ascend to viewing deck"):return
	expect(absf(shop.to_local(hero.position).y-13.935)<.193,"above the cisterns")
	hero.cam_yaw=shop.rotation.y-2.357
	hero.cam_pitch=-.156
	await picture("sextant")
	if not await walk_segment(shop,-5.168,-1.616,"align behind eyepiece"):return
	hero.cam_yaw=scope.fork.global_rotation.y
	hero.cam_pitch=-.068
	await picture("optic")
	var near=game._find_nearest_interactable()
	expect(near!=null and near.action=="spyglass","reach telescope")
	if not near:return
	var here:=hero.position
	var orientation:=hero.camera.global_basis
	tap_use()
	await picture("glass_landing")
	expect(game.hud.modal_open and scope.lens.current,"look through mounted telescope")
	if not scope.visible:return
	var scale:float=scope.lens.fov
	var wheel:=InputEventMouseButton.new()
	wheel.button_index=MOUSE_BUTTON_WHEEL_UP
	wheel.pressed=true
	Input.parse_input_event(wheel)
	Input.flush_buffered_events()
	wheel=wheel.duplicate()
	wheel.pressed=false
	Input.parse_input_event(wheel)
	Input.flush_buffered_events()
	await picture("survey_zoom")
	expect(scope.lens.fov<scale,"optical magnification")
	var foot_distance:=hero.cam_dist
	var scroll:=InputEventPanGesture.new()
	scroll.position=get_viewport().get_final_transform()*Vector2(800,450)
	scroll.delta=Vector2(.0,.25)
	for j in 4:
		Input.parse_input_event(scroll.duplicate())
		Input.flush_buffered_events()
	print("LENS spyglass base=",scale," adjusted=",scope.lens.fov," dial=",scope.dial)
	expect(is_equal_approx(scope.lens.fov,scale) and hero.cam_dist==foot_distance,"four fractional scrolls advance exactly one telescope stop")
	var pinch:=InputEventMagnifyGesture.new()
	pinch.position=scroll.position
	pinch.factor=1.127
	Input.parse_input_event(pinch)
	Input.flush_buffered_events()
	expect(scope.lens.fov<scale and hero.cam_dist==foot_distance,"pinch magnifies the telescope and leaves walking distance intact")
	var direction:Vector3=scope.lens.global_basis.z
	await walk_to(func():return direction.angle_to(scope.lens.global_basis.z)>.133,42)
	expect(direction.angle_to(scope.lens.global_basis.z)>.12 and here.is_equal_approx(hero.position),"pan without walking")
	tap_use(KEY_R)
	await picture("meridian",12)
	expect(direction.angle_to(scope.lens.global_basis.z)<.004 and is_equal_approx(scale,scope.lens.fov),"reset telescope")
	tap_use(KEY_ESCAPE)
	expect(hero.camera.current and not game.hud.modal_open and orientation.is_equal_approx(hero.camera.global_basis),"return to player's own view")
	if not await walk_segment(shop,-4.807,-2.288,"clear tripod"):return
	if not await walk_segment(shop,2.424,-2.196,"leave viewing deck"):return
	if not await walk_segment(shop,2.387,.012,"round the half landing"):return
	if not await walk_segment(shop,-4.087,.037,"back to shaded roof"):return
	if not await walk_segment(shop,-4.119,-2.338,"pass the pitchers"):return
	if not await walk_segment(shop,2.229,-2.744,"back to east landing"):return
	if not await walk_segment(shop,4.395,-3.148,"step out over canopy"):return
	if not await walk_segment(shop,4.395,3.026,"down to balcony"):return
	if not await walk_segment(shop,2.51,2.421,"turn the rail"):return
	if not await walk_segment(shop,-1.708,2.193,"return along balcony"):return
	if not await walk_segment(shop,-1.703,-1.296,"back through front arch"):return
	if not await walk_segment(shop,-4.683,-1.341,"pass the charts"):return
	if not await walk_segment(shop,-4.679,-2.171,"leave room"):return
	if not await walk_segment(shop,-7.416,-2.223,"outer landing"):return
	if not await walk_segment(shop,-7.423,6.857,"back to the bazaar"):return
	expect(shop.to_local(hero.position).y<.2,"back at ground level")
	hero.activate_at(shop.to_global(Vector3(2.742,.0,14.332)),shop.rotation.y+.186)
	hero.cam_pitch=.304
	await picture("bazaar")


func optical_axis()->void:
	var shop:Node3D=world.get_node("Bobu/souk")
	var scope=game.hud.spyglass
	hero.activate_at(shop.to_global(Vector3(-5.194,13.957,-1.652)),scope.fork.global_rotation.y,true)
	await picture("eyepiece",15)
	tap_use()
	if not scope.visible:
		expect(false,"reach lens on roof")
		return
	await picture("runway")
	var start:Vector3=scope.lens.global_position
	var hit:=world.get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(start,start-scope.lens.global_basis.z*210.,1))
	if hit:print("OPTIC sees ",hit.collider.get_path())
	expect(hit and world.flight.is_ancestor_of(hit.collider),"clear sight to relief flight")
	for i in 3:
		tap_use([KEY_1,KEY_2,KEY_3][i])
		await picture(["flight_deck","arch_scope","checkpoint_scope"][i],24)
		expect(scope.landmark()==["airfield","desert","pass"][i],"align notch %d"%i)
		expect(scope.metres>70.,"no foreground obstruction at notch %d"%i)
	tap_use(KEY_ENTER)
	expect(game.hud.field_map.goal.get("id")=="pass" and hero.camera.current,"plot the pass from the observation tower")
	hero.activate_at(shop.to_global(Vector3(2.742,.0,14.332)),shop.rotation.y+.186)
	hero.cam_pitch=.304
	await picture("bazaar")


func scene_cost()->void:
	var shop:=world.get_node("LadoTown/shop_item") as Node3D
	var souk:=world.get_node("Bobu/souk") as Node3D
	print("DISPLAY ",get_viewport().get_visible_rect().size," detail=",GameData.prefs.values.detail,
		" occlusion=",get_viewport().use_occlusion_culling)
	for shot in [
		["reservoir",Vector3(-93,0,-33.1),.516,-.192],
		["square",Vector3(-150,4,90),-.104,.134],
		["cider",shop.to_global(Vector3(-2.564,3.872,-2.215)),shop.rotation.y+PI,-.05],
		["balcony",shop.to_global(Vector3(2.311,3.972,4.713)),shop.rotation.y-2.846,-.21],
		["caravan",souk.to_global(Vector3(2.742,.0,14.332)),souk.rotation.y+.186,.153],
		["avenue",Vector3(-167.811,.0,167.593),deg_to_rad(186.),deg_to_rad(6.)],
		["shore",Vector3(-176.71,.0,205.38),deg_to_rad(62.),deg_to_rad(2.)],
	]:
		hero.activate_at(shot[1],shot[2],shot[0] in ["cider","balcony"])
		hero.cam_pitch=shot[3]
		await picture("frame_"+shot[0],43)
		await _frame_cost(shot[0],96,"SCENE")
		expect(hero.position.distance_to(shot[1])<1.4 or shot[1].y==.0,"maintain stance on "+shot[0])


func armourer()->void:
	var shop:=world.get_node("LadoTown/utilities") as Node3D
	hero.activate_at(shop.to_global(Vector3(16.758,.0,-22.712)),shop.rotation.y)
	hero.cam_pitch=.173
	await picture("parapet",29)
	if not await walk_segment(shop,16.858,-26.147,"round the shutter"):return
	if not await walk_segment(shop,17.006,-28.727,"foot of the gate stair"):return
	hero.cam_yaw=PI*.5
	hero.cam_pitch=.401
	await picture("gantry")
	if not await walk_segment(shop,6.182,-28.719,"climb to inspection bridge"):return
	expect(absf(shop.to_local(hero.position).y-6.467)<.093,"gantry landing")
	hero.cam_pitch=-.146
	await picture("battlement")
	if not await walk_segment(shop,-1.678,-28.716,"cross north gate"):return
	hero.cam_yaw=-1.927
	hero.cam_pitch=.27
	await picture("air_watch")
	if not await walk_segment(shop,6.147,-28.743,"return to cabin stairs"):return
	if not await walk_segment(shop,6.185,-25.797,"cross over to tower"):return
	expect(absf(shop.to_local(hero.position).y-7.648)<.093,"steel stair reaches cabin")
	hero.first_person=true
	hero.cam_yaw=PI+.186
	hero.cam_pitch=-.09
	await picture("threshold")
	if not await walk_segment(shop,6.636,-23.393,"enter signal room"):return
	hero.cam_pitch=-.228
	await picture("watch_office")
	if not await walk_segment(shop,6.73,-22.774,"approach range dial"):return
	hero.cam_pitch=-.312
	hero.cam_yaw=PI+.186
	await picture("radioscope")
	var radio:=world.watch
	var antenna:=radio.aerial.global_basis
	tap_use()
	expect(GameData.flags.has("watch"),"connect to gate watch")
	var m:=0
	for c in radio.contacts:
		if c.is_finite():m+=1
	expect(m>=5,"measure the living patrols")
	tap_use(KEY_N)
	tap_use(KEY_A)
	await picture("intercept")
	expect(game.hud.field_map.visible and game.hud.field_map.page==0,"show the regional contact sheet")
	tap_use(KEY_N)
	tap_use()
	expect(not GameData.flags.has("watch"),"drop the link")
	tap_use()
	await picture("frequency",24)
	expect(not radio.aerial.global_basis.is_equal_approx(antenna),"antenna turns with the sweep")
	var truck_index:int=game.combat.enemies.size()-1
	var last:=radio.contacts[truck_index]
	hero.cam_yaw=PI+.186-PI*.5
	await picture("shortwave")
	if not await walk_segment(shop,6.136,-25.873,"exit blast doors"):return
	if not await walk_segment(shop,6.142,-28.748,"descend cabin steps"):return
	set_atmosphere(22.36,0)
	hero.cam_yaw=1.343
	hero.cam_pitch=-.204
	await picture("outward")
	var direction:=radio.posts[0].rotation.y
	if not await walk_segment(shop,16.926,-28.728,"down the long stair"):return
	expect(shop.to_local(hero.position).y<.146,"back on the street")
	if not await walk_segment(shop,16.818,-22.538,"leave armoury alley"):return
	expect(last.is_finite() and radio.contacts[truck_index].is_finite() and last.distance_to(radio.contacts[truck_index])>.287,"sample van again after crossing its bearing")
	hero.activate_at(shop.to_global(Vector3(-2.096,.0,-44.735)),PI+.154)
	hero.cam_pitch=.231
	await picture("last_light",43)
	expect(radio.beams[0].visible and absf(radio.posts[0].rotation.y-direction)>.001,"working searchlight carriage")
	hero.activate_at(shop.to_global(Vector3(3.597,.0,-39.722)),PI-.307)
	hero.cam_pitch=.372
	await picture("pass_lamps",41)
	var vehicle:Dictionary=game.combat.enemies[truck_index]
	game.combat._damage_enemy(vehicle,vehicle.mhp)
	await get_tree().process_frame
	await get_tree().process_frame
	expect(not radio.contacts[truck_index].is_finite(),"discard destroyed truck on next sweep")


func service_lift()->void:
	var shop:=world.get_node("LadoTown/garage") as Node3D
	hero.activate_at(shop.to_global(Vector3(6.347,.0,17.581)),shop.rotation.y+.221)
	hero.cam_pitch=.127
	await picture("roundhouse",33)
	var rotor:=world.garage.fan.basis
	if not await walk_segment(shop,8.673,5.123,"reach the small service bay"):return
	hero.cam_pitch=.0
	hero.first_person=true
	await picture("motor_door",21)
	expect(not rotor.is_equal_approx(world.garage.fan.basis),"turn the exhaust fan")
	if not await walk_segment(shop,8.696,-2.876,"enter motorcycle workshop"):return
	hero.cam_pitch=-.296
	await picture("lathe")
	if not await walk_segment(shop,8.743,4.349,"out to apron"):return
	if not await walk_segment(shop,11.344,4.247,"walk along brickwork"):return
	hero.cam_yaw=shop.rotation.y
	hero.cam_pitch=.294
	await picture("stanchion")
	if not await walk_segment(shop,11.352,-2.85,"climb iron stringers"):return
	expect(absf(shop.to_local(hero.position).y-3.307)<.095,"landing level with paint room")
	hero.cam_pitch=.0
	hero.cam_yaw=shop.rotation.y+PI*.5
	await picture("colour_shop")
	if not await walk_segment(shop,8.657,-2.849,"through the paint room door"):return
	hero.cam_pitch=-.258
	hero.cam_yaw=shop.rotation.y
	await picture("enamel")
	hero.cam_yaw=shop.rotation.y+PI
	await picture("apprentice")
	if not await walk_segment(shop,8.615,1.697,"tools and swatches"):return
	hero.cam_pitch=-.196
	await picture("spray")
	if not await walk_segment(shop,8.69,-2.87,"turn from oriel"):return
	if not await walk_segment(shop,11.311,-2.827,"leave paint room"):return
	if not await walk_segment(shop,11.323,4.298,"back down to apron"):return
	expect(shop.to_local(hero.position).y<.16,"no drop at door")
	hero.activate_at(shop.to_global(Vector3(-2.512,.0,-3.372)),shop.rotation.y-2.872)
	hero.cam_pitch=.378
	await picture("daylight_shop",27)
	set_atmosphere(21.347,0)
	hero.activate_at(shop.to_global(Vector3(-4.373,.0,18.81)),shop.rotation.y-.322)
	hero.cam_pitch=.197
	await picture("night_garage",34)


func dispatch()->void:
	var shop:=world.get_node("LadoTown/bounty") as Node3D
	var tower:=world.tower
	hero.activate_at(shop.to_global(Vector3(.0,.0,14.711)),shop.rotation.y)
	hero.cam_pitch=.301
	await picture("guildhall",37)
	if not await walk_segment(shop,.0,3.996,"through the winged wheel arch"):return
	hero.first_person=true
	hero.cam_yaw=shop.rotation.y-PI*.5
	hero.cam_pitch=.071
	await picture("right_aisle")
	if not await walk_segment(shop,4.67,4.016,"turn at the arch"):return
	hero.cam_yaw=shop.rotation.y
	hero.cam_pitch=.411
	await picture("bounty_steps")
	if not await walk_segment(shop,4.67,-3.93,"climb the public stair"):return
	expect(absf(shop.to_local(hero.position).y-5.017)<.15,"step off at archive")
	if not await walk_segment(shop,2.976,-3.878,"north landing"):return
	hero.cam_yaw=shop.rotation.y+2.99
	hero.cam_pitch=.186
	await picture("torn_roof")
	if not await walk_segment(shop,.24,-2.873,"archive entrance"):return
	hero.cam_yaw=shop.rotation.y+1.996
	hero.cam_pitch=-.156
	await picture("records")
	if not await walk_segment(shop,-.877,-.335,"reading table"):return
	hero.cam_yaw=shop.rotation.y+1.042
	hero.cam_pitch=-.182
	await picture("tracing")
	if not await walk_segment(shop,-3.43,-.393,"near drafting board"):return
	hero.cam_yaw=shop.rotation.y
	hero.cam_pitch=-.622
	await picture("parallel_rule")
	hero.cam_yaw=shop.rotation.y+2.049
	hero.cam_pitch=-.251
	await picture("card_index")
	if not await walk_segment(shop,-.014,.21,"leave west wing"):return
	hero.cam_yaw=shop.rotation.y+PI
	hero.cam_pitch=.0
	await picture("clock_room")
	if not await walk_segment(shop,-.027,2.329,"enter belfry"):return
	var before:=tower.pendulum.rotation.z
	var first:=tower.pinion.rotation.z
	hero.cam_pitch=-.301
	await picture("escapement",24)
	expect(absf(tower.pendulum.rotation.z-before)>.001 and tower.ticking.playing,"pendulum in motion")
	if not await walk_segment(shop,-.822,2.435,"reach rope"):return
	hero.cam_yaw=shop.rotation.y+2.896
	hero.cam_pitch=-.297
	await picture("bell_pull",53)
	expect(not is_equal_approx(first,tower.pinion.rotation.z),"escapement advances")
	tap_use()
	# The clapper reaches the bronze after 390 ms. Rendered frame
	# counts are not a clock, especially in the sheltered interior.
	await get_tree().create_timer(.48).timeout
	expect(tower.stroke>=.39 and tower.chime.playing and tower.rope.position.y<6.16,"pull once to ring the tower bell")
	await picture("swing",1)
	if not await walk_segment(shop,.0,2.217,"leave rope"):return
	if not await walk_segment(shop,.0,-3.794,"exit clock room"):return
	if not await walk_segment(shop,4.67,-3.955,"reach stairhead"):return
	hero.cam_pitch=-.508
	hero.cam_yaw=shop.rotation.y+PI
	await picture("downstairs")
	if not await walk_segment(shop,4.67,4.036,"return downstairs"):return
	if not await walk_segment(shop,.0,3.992,"turn towards bounty wall"):return
	if not await walk_segment(shop,.0,.507,"back to dispatch desk"):return
	var interaction=game._find_nearest_interactable()
	expect(interaction!=null and interaction.action=="bounty","contracts remain usable")
	set_atmosphere(16.986,0)
	tap_use(KEY_T)
	for frame in 163:
		await get_tree().physics_frame
		if tower.previous>=17.:break
	tap_use(KEY_T)
	await get_tree().create_timer(.48).timeout
	var aligned:=tower.hands.size()==8 and tower.previous>=17. and tower.previous<17.026
	for i in tower.hands.size():
		var angle:float=-tower.previous*TAU/(12. if i%2==0 else 1.)
		aligned=aligned and absf(angle_difference(angle,tower.hands[i].rotation.z))<.0001
	print("CHIME time ",tower.previous," stroke ",tower.stroke," audio ",tower.chime.playing)
	expect(aligned and not game.cycle_time and tower.stroke>=.39 and tower.chime.playing,"hour strike on all four dials")
	await picture("contracts_wall",1)
	set_atmosphere(20.73,0)
	hero.activate_at(shop.to_global(Vector3(6.596,0,18.451)),shop.rotation.y+.377)
	hero.cam_pitch=.283
	await picture("distant_chime")


func foundry()->void:
	var shop:=world.get_node("LadoTown/shop_tank") as Node3D
	hero.activate_at(shop.to_global(Vector3(-2.683,.0,13.849)),shop.rotation.y-.204)
	hero.cam_pitch=.241
	await picture("iron_shop",35)
	if not await walk_segment(shop,.0,6.39,"walk under the crane"):return
	hero.first_person=true
	hero.cam_yaw=shop.rotation.y+1.201
	hero.cam_pitch=.124
	await picture("shell_window")
	if not await walk_segment(shop,.0,.972,"enter gun shop"):return
	if not await walk_segment(shop,.911,.918,"beside counter"):return
	hero.cam_pitch=.044
	if not await walk_segment(shop,1.113,-3.122,"clear V block"):return
	hero.cam_yaw=shop.rotation.y
	hero.cam_pitch=-.051
	await picture("work_door")
	if not await walk_segment(shop,1.337,-6.03,"step into ironworks"):return
	hero.cam_yaw=shop.rotation.y+.991
	hero.cam_pitch=.148
	await picture("ironworks")
	if not await walk_segment(shop,.538,-9.555,"reach furnace controls"):return
	hero.cam_yaw=shop.rotation.y+PI*.5
	hero.cam_pitch=-.077
	await picture("ladle")
	var batch:=world.foundry
	var charge:=GameData.gold
	var plates:=GameData.armor_packs
	tap_use()
	await get_tree().create_timer(.64).timeout
	await picture("iron_bath",1)
	expect(batch.age>.0 and GameData.flags.get("casting",false),"start pour with E")
	if batch.age<0.:return
	tap_use()
	# Sample the actual pour regardless of frame rate. Give the stream
	# time to reach the pan before measuring how it meets the metal.
	for frame in 185:
		if batch.age>=batch.FIRST+.817 or batch.age<.0:break
		await get_tree().physics_frame
	await picture("white_heat",1)
	expect(batch.jet.visible and batch.plate.visible and GameData.gold==charge and batch.sparks.emitting,"stream, sparks and no duplicate charge")
	var strike:=batch.jet.position+(batch.stream.get_shader_parameter("fall") as Vector3)
	expect(absf(strike.x-batch.PAN.x)<.62 and absf(strike.y-batch.plate.position.y)<.05,"stream enters mould")
	hero.cam_pitch=-.251
	if not await walk_segment(shop,.127,-11.626,"watch the pour from outside the guard"):return
	hero.cam_yaw=shop.rotation.y+2.046
	hero.cam_pitch=-.134
	await picture("orange_metal",14)
	for frame in 254:
		if batch.age>=5.376 or batch.age<.0:break
		await get_tree().physics_frame
	await picture("quench",1)
	expect(batch.steam.emitting and not batch.jet.visible,"water quench")
	if not await walk_segment(shop,.117,-9.936,"return to the press button"):return
	hero.cam_yaw=shop.rotation.y+PI*.5
	hero.cam_pitch=-.287
	for frame in 295:
		if batch.age<.0:break
		await get_tree().physics_frame
	await picture("iron_cold")
	expect(batch.age<0. and batch.plate.visible and not batch.heat.visible,"cool the casting")
	GameData.gold=10
	tap_use()
	await picture("saved_plate")
	expect(GameData.gold==10 and GameData.armor_packs==plates and batch.plate.visible,"retain plate on shortfall")
	GameData.gold=charge
	tap_use()
	await picture("pickup_plate")
	expect(not GameData.flags.has("casting") and not batch.plate.visible and GameData.gold==charge-batch.PRICE and GameData.armor_packs==plates+1,"take a single plate")
	hero.cam_yaw=shop.rotation.y-PI*.513
	hero.cam_pitch=.076
	await picture("press_shop")
	if not await walk_segment(shop,1.34,-6.17,"return beside loading rail"):return
	if not await walk_segment(shop,1.324,-3.827,"down to shop floor"):return
	if not await walk_segment(shop,.913,.62,"beside V block"):return
	var p=game._find_nearest_interactable()
	expect(p!=null and p.action=="shop_tank","armament counter unobstructed")
	if not await walk_segment(shop,.0,7.02,"leave the shop"):return
	hero.activate_at(shop.to_global(Vector3(12.773,.0,-19.752)),shop.rotation.y+2.09)
	hero.cam_pitch=.249
	await picture("redbrick")


func medic()->void:
	var shop:=world.get_node("Bobu/clinic") as Node3D
	hero.activate_at(shop.to_global(Vector3(-4.317,.0,10.18)),shop.rotation.y-.178)
	hero.cam_pitch=.237
	await picture("pump_house",31)
	if not await walk_segment(shop,.0,7.863,"approach triage door"):return
	hero.first_person=true
	hero.cam_pitch=.0
	if not await walk_segment(shop,.0,1.52,"enter the clinic"):return
	hero.cam_yaw=shop.rotation.y+PI*.5
	await picture("reception")
	if not await walk_segment(shop,-5.618,1.512,"enter the circular stair"):return
	hero.cam_yaw=shop.rotation.y+.218
	hero.cam_pitch=.38
	await picture("rising")
	for k in range(1,11):
		var a:=k*TAU/10.
		if not await walk_segment(shop,-7.079+1.473*cos(a),1.512-1.473*sin(a),"spiral up %d"%k):return
		if k==4:await picture("drum")
	expect(absf(shop.to_local(hero.position).y-4.303)<.071,"upper landing")
	hero.cam_yaw=shop.rotation.y-PI*.5
	hero.cam_pitch=.0
	await picture("conservatory")
	if not await walk_segment(shop,-.69,1.462,"cross the enclosed bridge"):return
	hero.cam_yaw=shop.rotation.y-1.037
	hero.cam_pitch=-.149
	var fan:=world.ward_fan.basis
	await picture("convalescence")
	expect(not fan.is_equal_approx(world.ward_fan.basis),"ward fan turns")
	if not await walk_segment(shop,.497,.241,"between beds"):return
	hero.cam_yaw=shop.rotation.y-.869
	hero.cam_pitch=-.281
	await picture("ward_bed")
	if not await walk_segment(shop,.213,-1.18,"visit rehabilitation corner"):return
	hero.cam_yaw=shop.rotation.y+1.12
	hero.cam_pitch=-.398
	await picture("physio")
	if not await walk_segment(shop,-.453,1.455,"return to ward door"):return
	if not await walk_segment(shop,-5.613,1.503,"back to spiral landing"):return
	hero.cam_pitch=-.376
	for k in range(9,-1,-1):
		var a:=k*TAU/10.
		if not await walk_segment(shop,-7.079+1.473*cos(a),1.512-1.473*sin(a),"spiral down %d"%k):return
		if k==7:await picture("landing_view")
	expect(shop.to_local(hero.position).y<.17,"back at ground floor")
	if not await walk_segment(shop,.0,1.411,"return to the doctor"):return
	expect(game._find_nearest_interactable().action=="clinic","the physician can still treat the hunter")
	if not await walk_segment(shop,.0,8.034,"leave clinic"):return
	set_atmosphere(20.05,0)
	hero.activate_at(shop.to_global(Vector3(-11.086,.0,11.372)),shop.rotation.y-.671)
	hero.cam_pitch=.256
	await picture("night_ward")


func courtyard()->void:
	var shop:=world.get_node("Bobu/exchange") as Node3D
	hero.activate_at(shop.to_global(Vector3(-8.872,.0,10.617)),shop.rotation.y-.382)
	hero.cam_pitch=.255
	await picture("west_stairs",34)
	hero.first_person=true
	hero.cam_pitch=.37
	if not await walk_segment(shop,-8.868,-.947,"climb west stair"):return
	expect(absf(shop.to_local(hero.position).y-4.838)<.125,"covered landing")
	hero.cam_yaw=shop.rotation.y-PI*.5
	hero.cam_pitch=.021
	await picture("ledger_door")
	if not await walk_segment(shop,-5.936,-.777,"enter counting room"):return
	if not await walk_segment(shop,-5.948,1.303,"reach the map bench"):return
	hero.cam_yaw=shop.rotation.y-PI*.5
	hero.cam_pitch=-.33
	await picture("terrain_table")
	var table=game.hud.survey_table
	var book=game.hud.field_map
	tap_use()
	await picture("topography",26)
	expect(table.visible and table.lens.current and table.selected==0,"open topographic model")
	if not table.visible:return
	tap_use(KEY_UP)
	await picture("silk_road",16)
	expect(table.selected==GameData.POI.size()-1 and table.distance>390. and book.goal.is_empty(),"preview a long road without changing the notebook")
	tap_use(KEY_ESCAPE)
	expect(hero.camera.current and not table.visible and book.goal.is_empty(),"leave table without committing")
	tap_use()
	for j in table.pins.size():
		var point:Vector2=table.lens.unproject_position(table.pins[j].global_position+Vector3.UP*.092)
		for down in [true,false]:
			var event:=InputEventMouseButton.new()
			event.position=get_viewport().get_final_transform()*point
			event.button_index=MOUSE_BUTTON_LEFT
			event.pressed=down
			Input.parse_input_event(event)
			Input.flush_buffered_events()
		expect(table.selected==j,"select pin "+str(j+1))
	tap_use(KEY_ENTER)
	expect(hero.camera.current and book.goal.get("id")=="ferry" and book.route.size()>6,"transfer the westbound road to the field map")
	book.clear_course()
	if not await walk_segment(shop,-5.919,-.818,"back around table"):return
	if not await walk_segment(shop,-.851,-.73,"walk below wind scoop"):return
	hero.cam_yaw=shop.rotation.y-2.186
	hero.cam_pitch=-.172
	await picture("counting_house")
	if not await walk_segment(shop,.876,-.026,"enter till room"):return
	hero.cam_yaw=shop.rotation.y-1.981
	hero.cam_pitch=-.23
	await picture("cashier")
	if not await walk_segment(shop,-1.036,1.297,"walk between rooms"):return
	hero.cam_yaw=shop.rotation.y+.0
	await picture("wind_duct")
	if not await walk_segment(shop,-.978,6.634,"step onto loggia"):return
	hero.cam_yaw=shop.rotation.y+PI
	hero.cam_pitch=-.226
	await picture("over_court")
	if not await walk_segment(shop,-.967,-.826,"return from sun terrace"):return
	if not await walk_segment(shop,-8.868,-.852,"emerge on stairhead"):return
	hero.cam_pitch=-.478
	hero.cam_yaw=shop.rotation.y+PI
	await picture("traders_entrance")
	if not await walk_segment(shop,-8.874,9.841,"descend over oil jars"):return
	if not await walk_segment(shop,.0,9.813,"reach centre arch"):return
	if not await walk_segment(shop,.0,1.628,"back at weapons counter"):return
	expect(game._find_nearest_interactable().action=="exchange","trade from original counter")


func washroom()->void:
	var shop:=world.get_node("Bobu/depot") as Node3D
	var plant:=world.wash_house
	hero.activate_at(shop.to_global(Vector3(8.129,0,10.418)),shop.rotation.y)
	hero.cam_pitch=.237
	await picture("yellow_treads",34)
	hero.first_person=true
	hero.cam_pitch=.464
	if not await walk_segment(shop,8.117,.347,"climb wash gallery"):return
	expect(absf(shop.to_local(hero.position).y-5.642)<.115,"top of 30 steps")
	hero.cam_yaw=shop.rotation.y+PI*.5
	hero.cam_pitch=-.073
	await picture("steel_walk")
	if not await walk_segment(shop,5.872,.334,"cross west gutter"):return
	if not await walk_segment(shop,5.864,2.651,"to booth threshold"):return
	hero.cam_yaw=shop.rotation.y+PI*.5
	await picture("control_door")
	if not await walk_segment(shop,3.346,2.69,"enter valve house"):return
	if not await walk_segment(shop,2.832,3.434,"past the stores"):return
	hero.cam_yaw=shop.rotation.y+1.273
	hero.cam_pitch=-.127
	await picture("standpipe")
	if not await walk_segment(shop,-1.816,3.379,"pass shift log"):return
	hero.cam_yaw=shop.rotation.y-.911
	hero.cam_pitch=-.242
	await picture("shift_record")
	if not await walk_segment(shop,-1.947,2.579,"reach wash controls"):return
	hero.cam_yaw=shop.rotation.y+PI*.5
	hero.cam_pitch=-.471
	var near=game._find_nearest_interactable()
	expect(near!=null and near.action=="wash","reach wheel")
	await picture("console_valve")
	tap_use()
	expect(plant.clock==.0,"no discharge until wind pump repaired")
	GameData.flags.pump="restored"
	world.springs.refresh()
	tap_use()
	await picture("priming",48)
	expect(plant.pressure>.9 and plant.jets.size()==14,"activate both wash bars")
	var start:=plant.clock
	tap_use()
	expect(plant.clock<=start,"no stacked spray cycle")
	if not await walk_segment(shop,-1.764,3.368,"turn from brass wheel"):return
	if not await walk_segment(shop,2.852,3.434,"return around stool"):return
	if not await walk_segment(shop,3.389,2.661,"clear door leaf"):return
	if not await walk_segment(shop,5.882,2.644,"leave booth"):return
	if not await walk_segment(shop,5.895,.221,"over steel landing"):return
	if not await walk_segment(shop,8.127,.221,"reach stairhead"):return
	hero.cam_yaw=shop.rotation.y+PI
	hero.cam_pitch=-.594
	await picture("cloth_alley")
	if not await walk_segment(shop,8.141,10.654,"down the wash stair"):return
	expect(plant.clock<=0. and not plant.jets[0].visible and not plant.splash[0].emitting,"valve springs shut")


func ravine_views()->void:
	hero.first_person=true
	await landscape(-131.782,114.251,-118.92,7.4,"railhead")
	await landscape(-120.461,108.188,-161.43,11.3,"foundations")
	await landscape(-104.79,94.11,-139.32,7.17,"east_grass")
	await landscape(-102.17,84.355,-151.67,8.9,"old_slopes")
	await landscape(-79.051,87.402,178.433,6.1,"rift_north")
	await landscape(-69.58,123.62,-165.82,12.61,"erosion")
	await landscape(-96.74,148.699,-41.383,11.6,"ballast")
	await landscape(-102.237,179.211,-49.012,7.3,"gulch")
	await landscape(-83.158,178.148,-65.264,7.1,"red_wall")
	await landscape(-69.606,198.957,-61.398,8.11,"ash")
	await landscape(-34.126,184.413,51.7,-12.244,"canyon")
	await landscape(-34.745,133.493,151.92,17.56,"stacks")
	await landscape(15.724,158.749,121.47,11.9,"bordure")
	await landscape(61.517,172.631,87.96,7.12,"from_pan")
	await landscape(-3.274,60.043,166.53,7.76,"furrows")
	await landscape(-25.219,21.648,127.342,5.67,"lowlands")
	await landscape(-50.238,212.554,21.739,4.813,"divide")
	await landscape(-79.223,255.111,-10.275,3.383,"scrublands")


func haul_clearance_query()->PhysicsShapeQueryParameters3D:
	var line:=world.ropeway
	var clearance:=PhysicsShapeQueryParameters3D.new()
	var shell:=BoxShape3D.new()
	shell.size=Vector3(3.211,2.552,2.316)
	clearance.shape=shell
	clearance.collision_mask=1
	var exclude:Array[RID]=[hero.get_rid()]
	for moving in line.cars:exclude.append(moving.get_rid())
	for leaf in line.doors:exclude.append(leaf.get_node("zz_solid").get_rid())
	clearance.exclude=exclude
	return clearance

func haul_clearance()->void:
	# Check both sagging spans even in the short headless run. Keep the
	# moving test as well, so bad door timing still fails on a real ride.
	var line:=world.ropeway
	var space:=world.get_world_3d().direct_space_state
	var probe:=haul_clearance_query()
	var steps:=ceili(line.Ridge.RUN*10.)
	var strikes:={}
	for side:float in [-line.RAIL,line.RAIL]:
		for i in steps+1:
			var x:=line.Ridge.RUN*i/steps
			var p:=Vector3(x,line.Ridge.line_height(x)+1.051,side)
			probe.transform=line.global_transform.translated_local(p)
			for hit in space.intersect_shape(probe,4):
				if not strikes.has(hit.collider):strikes[hit.collider]=[hit.collider.get_path(),p]
	print("HAUL samples ",(steps+1)*2," blocks ",strikes.values())
	expect(strikes.is_empty(),"both cabins clear the rock faces and trestles")
	# Start each recovery with the wrong car at the station. Both
	# directions must have a real floor before testing player clearance.
	for station:Node3D in [line.lower,line.upper]:
		for above:bool in [true,false]:
			var i:=0 if (station==line.upper)==above else 1
			var point:=station.to_global(Vector3(0,line.Ridge.DECK+.02,line.RAIL if above else -line.RAIL))
			await Journey.prepare_landing(world,{"in_tank":false,"foot":[point.x,point.y,point.z]})
			var deck:=Journey._landing(hero,hero.capsule,point,.04)
			expect(line.at_top==above and deck.is_finite() and line.cars[i].to_local(deck).length()<.05,"reload %s car %d on a solid floor"%[station.name,i])

func ore_line()->void:
	var line:=world.ropeway
	var shop:=line.lower
	hero.activate_at(shop.to_global(Vector3(-14.42,.0,.0)),shop.global_rotation.y-PI*.5)
	hero.first_person=true
	hero.cam_pitch=.351
	await picture("timber_works",45)
	if not await walk_segment(shop,-3.639,.0,"climb from the ore spur"):return
	expect(absf(shop.to_local(hero.position).y-line.Ridge.DECK)<.122,"24 treads to island platform")
	hero.cam_yaw=shop.global_rotation.y-1.123
	hero.cam_pitch=.063
	await picture("return_terminal")
	if not await walk_segment(shop,.0,.0,"reach valley gate"):return
	hero.cam_yaw=shop.global_rotation.y
	hero.cam_pitch=-.078
	await picture("red_gondola")
	if not await walk_segment(shop,.0,-3.142,"step into red carriage"):return
	hero.cam_yaw=shop.global_rotation.y-PI*.5
	hero.cam_pitch=.105
	await picture("rollers")
	hero.cam_yaw=shop.global_rotation.y+PI
	hero.cam_pitch=-.026
	var near=game._find_nearest_interactable()
	expect(near!=null and near.action=="rope" and near.cab==0,"intercom selected from cabin")
	tap_use()
	if not line.riding:
		expect(false,"depart valley")
		return
	await picture("gate_drop",26)
	tap_use(KEY_SPACE)
	tap_use(KEY_F)
	tap_use(KEY_G)
	var outside:=.0
	var blocked:=false
	var clearance:=haul_clearance_query()
	var strikes:={}
	var positions:=[.13,.312,.484,.661,.85]
	var index:=0
	for frame in 1350:
		if not line.riding:break
		await get_tree().physics_frame
		var p:=line.cars[0].to_local(hero.position)
		outside=maxf(outside,p.length())
		if line.clock>line.GATE and line.clock<line.END-line.GATE:
			if line.guards[0].position.y>line.Ridge.DECK+.001 or line.guards[2].position.y>line.Ridge.DECK+.001:blocked=true
		for car in line.cars:
			clearance.transform=car.global_transform.translated_local(Vector3.UP*1.051)
			for hit in hero.get_world_3d().direct_space_state.intersect_shape(clearance):
				if not strikes.has(hit.collider):strikes[hit.collider]=[hit.collider.get_path(),car.position]
		var u:=line.cars[0].position.x/line.Ridge.RUN
		if index<positions.size() and u>positions[index]:
			hero.cam_yaw=shop.global_rotation.y+[-1.611,-3.126,2.952,2.88,.487][index]
			hero.cam_pitch=[.146,-.041,.016,-.447,-.364][index]
			await picture(["saddles","twin_span","opposite","river_path","above_lado"][index],6)
			index+=1
	expect(not line.riding,"arrive within scheduled time")
	if line.riding:return
	await picture("headstock",22)
	expect(strikes.is_empty(),"clearance along both haul lines "+str(strikes.values()))
	expect(outside<.368 and not GameData.in_tank and not GameData.weapon_drawn,"remain aboard with free camera")
	expect(not blocked and line.at_top and hero.is_on_floor(),"gates closed during traverse, arrive at summit")
	shop=line.upper
	if not await walk_segment(shop,.0,.0,"step off at summit"):return
	hero.cam_yaw=shop.global_rotation.y+PI
	hero.cam_pitch=.089
	await picture("summit_landing")
	if not await walk_segment(shop,-7.886,.0,"reach high gallery"):return
	hero.cam_yaw=shop.global_rotation.y+PI
	hero.cam_pitch=-.24
	await picture("switchback")
	if not await walk_segment(shop,-8.071,6.957,"first flight into yard"):return
	if not await walk_segment(shop,-11.291,6.921,"turn on mezzanine"):return
	if not await walk_segment(shop,-11.276,.798,"reach upper yard"):return
	expect(absf(shop.to_local(hero.position).y)<.12,"down to ground")
	hero.cam_pitch=.247
	hero.cam_yaw=shop.global_rotation.y-1.04
	await picture("summit_yard")
	if not await walk_segment(shop,-11.308,6.914,"return to concrete landing"):return
	if not await walk_segment(shop,-8.12,6.893,"turn on platform"):return
	if not await walk_segment(shop,-8.116,.073,"back to high gallery"):return
	if not await walk_segment(shop,.0,.053,"stand between hoist ropes"):return
	if not await walk_segment(shop,.0,3.15,"return in red car"):return
	hero.cam_yaw=shop.global_rotation.y-1.291
	hero.cam_pitch=-.241
	tap_use()
	expect(line.riding,"depart summit")
	if not line.riding:return
	var check:=false
	for frame in 1350:
		if not line.riding:break
		await get_tree().physics_frame
		if not check and line.clock>8.76:
			check=true
			await picture("counterweight",8)
	expect(not line.riding,"return within scheduled time")
	if line.riding:return
	await picture("descending",24)
	shop=line.lower
	expect(not line.at_top and hero.is_on_floor(),"valley landing clear")
	if not await walk_segment(shop,.0,.01,"leave red car"):return
	hero.cam_pitch=-.207
	if not await walk_segment(shop,-13.791,.01,"return to town level"):return
	expect(absf(shop.to_local(hero.position).y)<.121,"complete round trip")


func mill_clearance()->void:
	# Reserve a carrying lane from the yard through the receiving door,
	# including the flat part of the cliff top in front of the building.
	var lane:=PhysicsShapeQueryParameters3D.new()
	lane.collision_mask=1
	lane.shape=BoxShape3D.new()
	lane.shape.size=Vector3(1.626,1.921,13.14)
	lane.transform=world.concentrator.global_transform.translated_local(Vector3(-8.11,1.087,4.))
	var hits:=world.get_world_3d().direct_space_state.intersect_shape(lane,4)
	for hit in hits:print("MILL ACCESS ",hit.collider.get_path())
	expect(hits.is_empty(),"clear receiving lane from the cable yard")

func mill_walk()->void:
	mill_clearance()
	var shop:=world.concentrator
	var yaw:=shop.global_rotation.y
	var deck:=world.ropeway.Ridge.DECK
	hero.activate_at(shop.to_global(Vector3(-8.145,.0,10.437)),yaw-.326)
	hero.cam_pitch=.321
	await picture("ironstone",45)
	if not await walk_segment(shop,-8.104,-2.481,"cross the lower receiving door"):return
	hero.cam_yaw=yaw-.468
	hero.cam_pitch=.152
	await picture("grates")
	if not await walk_segment(shop,-6.653,-3.76,"pass the motor cage"):return
	hero.cam_yaw=yaw-1.196
	hero.cam_pitch=.437
	await picture("head_gear")
	if not await walk_segment(shop,-6.931,-1.286,"turn by bunker"):return
	if not await walk_segment(shop,3.427,-1.521,"walk the length of the lower machine guard"):return
	hero.cam_yaw=yaw+.551
	hero.cam_pitch=.416
	await picture("under_rolls")
	if not await walk_segment(shop,-8.119,-1.253,"back to loading door"):return
	if not await walk_segment(shop,-8.191,5.734,"walk out to yards"):return
	var line:=world.ropeway
	hero.activate_at(line.upper.to_global(Vector3(-.13,deck+.042,.0)),yaw+PI*.5,true)
	await picture("second_level")
	if not await walk_segment(line.upper,-7.536,.0,"reach concentrator platform"):return
	hero.cam_yaw=yaw
	hero.cam_pitch=.094
	await picture("iron_bridge")
	if not await walk_segment(shop,.024,-1.491,"bridge to screening floor"):return
	hero.cam_pitch=-.143
	hero.cam_yaw=yaw-.673
	await picture("sorting_house")
	if not await walk_segment(shop,2.317,-1.282,"reach sorter"):return
	hero.cam_yaw=yaw
	hero.cam_pitch=-.206
	await picture("interlock")
	var near=game._find_nearest_interactable()
	expect(near!=null and near.action=="mill","standing at switch")
	tap_use()
	expect(not GameData.flags.has("ore") and shop.elapsed<0.,"no current before restoring reserve")
	var lift:=world.mine
	hero.activate_at(lift.platform.to_global(Vector3(-2.397,.084,-27.021)),PI*.5,true)
	for i in 19:await get_tree().physics_frame
	tap_use()
	expect(GameData.flags.get("reserve",false),"enable the mine circuit at switch")
	hero.activate_at(shop.to_global(Vector3(2.319,deck+.061,-1.246)),yaw,true)
	hero.cam_pitch=-.164
	await picture("breaker_return",32)
	tap_use()
	await picture("mill_control",27)
	expect(GameData.flags.get("ore")=="bucket" and shop.elapsed>.0 and shop.bucket.position.y<shop.TOP,"lever primes bucket")
	if shop.elapsed<.0:return
	var first:=shop.drum.basis
	tap_use()
	if not await walk_segment(shop,-1.919,-1.427,"follow concentrate"):return
	hero.cam_yaw=yaw-.867
	hero.cam_pitch=-.22
	for frame in 116:
		if shop.elapsed>=1.72 or shop.elapsed<.0:break
		await get_tree().physics_frame
	await picture("screening",2)
	expect(not first.is_equal_approx(shop.drum.basis) and shop.dust.emitting,"ore barrel turns and tail ejects dust")
	if not await walk_segment(shop,-4.937,-1.142,"step to weighing station"):return
	tap_use()
	expect(GameData.flags.get("ore")=="bucket","wait for load, prevent early collection")
	hero.cam_yaw=yaw
	hero.cam_pitch=-.461
	for i in 510:
		if shop.elapsed>7.445 or shop.elapsed<.0:break
		await get_tree().physics_frame
	await picture("scales",6)
	for i in 200:
		if shop.elapsed<.0:break
		await get_tree().physics_frame
	await picture("coarse_ore",24)
	expect(shop.ore.visible and absf(shop.bucket.position.y-shop.TOP)<.001,"loaded bucket delivered")
	tap_use()
	tap_use()
	expect(GameData.flags.get("ore")=="carried" and not shop.ore.visible,"claim once")
	await picture("delivered_ore")
	var plant:=world.foundry
	var rolls:=GameData.armor_packs
	GameData.gold=0
	hero.activate_at(plant.to_global(Vector3(.538,.193,-9.555)),plant.global_rotation.y+PI*.5,true)
	await picture("exchange_ore",23)
	expect(plant.console.label.contains("精矿"),"prompt pays with concentrate")
	tap_use()
	for i in 628:
		if plant.age<.0:break
		await get_tree().physics_frame
	await picture("barter")
	tap_use()
	expect(GameData.gold==0 and GameData.flags.get("ore")=="spent" and GameData.armor_packs==rolls+1,"one free armor even with empty wallet")
	expect(plant.console.label.contains("90") and not GameData.flags.has("casting"),"next casting costs full price")
	hero.activate_at(shop.to_global(Vector3(2.319,deck+.061,-1.246)),yaw,true)
	for i in 20:await get_tree().physics_frame
	tap_use()
	expect(shop.elapsed<.0 and GameData.flags.get("ore")=="spent","cannot repeat last consignment")
	set_atmosphere(20.386,0)
	hero.cam_yaw=yaw+1.117
	hero.cam_pitch=.071
	await picture("night_crew",33)


# Static camera sets only. This path never injects a key or a pointer
# event. The live world and renderer are shared for the whole roll.
func still(frame:Node3D, file:String, at:Vector3, subject:Vector3)->void:
	var ray:=frame.to_global(subject)-frame.to_global(at+Vector3.UP*1.632)
	hero.activate_at(frame.to_global(at),atan2(-ray.x,-ray.z),true)
	hero.cam_pitch=atan2(ray.y,Vector2(ray.x,ray.z).length())
	await picture(file,19)

func inn_grounds()->void:
	var inn:Node3D=world.get_node("LadoTown/inn")
	await still(inn,"guesthouse",Vector3(-6.,0,14.8),Vector3(0,4.151,4.239))
	await still(inn,"check_in",Vector3(3.24,0,10.),Vector3(-2.146,1.831,6.443))
	await still(inn,"porter",Vector3(-3.221,0,9.286),Vector3(-4.742,.691,7.632))
	await still(inn,"gazania",Vector3(1.59,.02,8.085),Vector3(2.637,.461,6.611))
	await still(inn,"potager",Vector3(-6.322,.147,-15.695),Vector3(1.,2.936,-7.437))
	await still(inn,"irrigation",Vector3(-7.371,0,-7.831),Vector3(-5.188,1.475,-5.867))
	await still(inn,"potting",Vector3(-.138,0,-7.211),Vector3(1.392,1.09,-5.43))
	await still(inn,"cabbage",Vector3(-2.98,.031,-12.218),Vector3(-4.16,.512,-11.729))
	await still(inn,"tomatoes",Vector3(-.401,0,-9.331),Vector3(-1.477,1.488,-10.166))
	await still(inn,"back_gate",Vector3(6.565,0,-7.433),Vector3(-2.3,1.313,-11.123))
	await still(inn,"fields",Vector3(-8.884,.47,-20.25),Vector3(1.,1.873,-13.467))
	set_atmosphere(16.75,0)
	await still(inn,"sundown",Vector3(-5.869,.122,-12.516),Vector3(.414,1.047,-10.957))
	set_atmosphere(19.945,0)
	await still(inn,"porch",Vector3(-5.864,0,13.515),Vector3(0,2.785,4.763))

func boundary()->void:
	for f in [[285.,279.,141.,-13.,"southern_edge"],[232.,261.,226.,-2.,"east_dune"],
			[277.,-258.,-61.,-6.,"east_rim"],[204.,-267.,38.,1.,"quarry_north"],
			[-229.,-268.,64.,-3.,"cape"],[-220.,286.,-136.,-4.,"south_head"],
			[81.,-116.,15.,10.,"high_country"],[-124.,-26.,-3.,6.,"fir_silhouette"],
			[123.,145.,-134.,6.,"southern_desert"],[258.,34.,-91.,6.,"low_pass"],
			[70.16,-9.71,112.,6.,"western_climb"]]:
		await landscape(f[0],f[1],f[2],f[3],f[4])

func blocks()->void:
	var high:=Camera3D.new()
	game.add_child(high)
	high.fov=58.
	high.far=2600.
	high.current=true
	game.hud.visible=false
	for scene in [
			["west_blocks",Vector3(-165,91,90),Vector3(-165,3,84)],
			["workshops",Vector3(-142,33,125),Vector3(-132,5,91)],
			["inner_yard",Vector3(-182,46,103),Vector3(-182,4,92)],
			["main_line",Vector3(-117,44,30),Vector3(-159,4,100)],
			["southern_quarter",Vector3(-213,38,158),Vector3(-166,4,101)],
			["oasis_court",Vector3(163,98,58),Vector3(163,5,56)],
			["port_quarters",Vector3(-166,117,214),Vector3(-166,8.72,203)],
			["dockyards",Vector3(-308,43,241),Vector3(-231,10,203)]]:
		high.global_position=scene[1]
		high.look_at(scene[2])
		await picture(scene[0],22)
	hero.camera.current=true
	high.queue_free()
	game.hud.visible=true
	var guild:Node3D=world.get_node("LadoTown/bounty")
	await still(guild,"globe",Vector3(10.,0,12.),Vector3(4.,1.9,5.1))
	await still(guild,"courthouse",Vector3(-6.,0,13.),Vector3(1.,2.3,4.2))
	await still(guild,"dispatch_lane",Vector3(8.71,0,-3.617),Vector3(4.123,1.81,6.247))
	await still(guild,"dispatch_back",Vector3(6.841,.112,-10.516),Vector3(-3.442,2.671,-5.21))

func check_placement()->void:
	var scene:=world.get_world_3d().direct_space_state
	var boxes:=0
	var overlaps:=0
	for body:StaticBody3D in world.find_children("*Collision*","StaticBody3D",true,false):
		for col:CollisionShape3D in body.find_children("*","CollisionShape3D",false,false):
			if not col.shape is BoxShape3D:continue
			var bounds:Vector3=col.shape.size
			if minf(bounds.x,minf(bounds.y,bounds.z))<.28:continue
			boxes+=1
			# Inset 65.5 mm on each side for bedding in soil, masonry trim
			# and the empty corners of a scan's rectangular collision hull.
			var box:=BoxShape3D.new()
			box.size=bounds-Vector3.ONE*.131
			var q:=PhysicsShapeQueryParameters3D.new()
			q.transform=col.global_transform
			q.shape=box
			q.exclude=[body.get_rid()]
			q.collision_mask=1
			var contacts:=scene.intersect_shape(q,5)
			if not contacts.is_empty():
				overlaps+=1
				var local:Node3D=body.get_parent()
				var hit=contacts[0].collider
				print("FURNITURE ",local.name,"/",body.name," ",body.position," in ",hit.get_parent().name,"/",hit.name)
	print("PLACEMENT checked=",boxes," overlaps=",overlaps)
	expect(boxes>=150 and overlaps==0,"Furniture is clear of architecture and other large obstacles")

func shelf_stock()->void:
	await get_tree().physics_frame
	check_placement()
	var garage:Node3D=world.get_node("LadoTown/garage")
	await still(garage,"parts_shelf",Vector3(-3.525,.086,-.51),Vector3(-5.71,1.226,-1.929))
	var shop:Node3D=world.get_node("LadoTown/shop_item")
	await still(shop,"stock",Vector3(1.64,.06,2.861),Vector3(4.43,1.176,.728))
	await still(shop,"stall",Vector3(-5.811,0,10.835),Vector3(.637,1.387,4.166))
	await still(shop,"apples",Vector3(-2.839,.02,6.441),Vector3(-3.721,.971,5.266))
	await still(shop,"pears",Vector3(2.719,.02,6.637),Vector3(3.425,.977,5.37))
	await still(shop,"tinned_food",Vector3(3.333,.051,.742),Vector3(4.414,1.221,.751))
	await still(garage,"filters",Vector3(-4.548,.07,-2.311),Vector3(-5.918,1.442,-1.81))
	await still(world.city.store,"supplies",Vector3(9.974,.101,-10.577),Vector3(12.082,1.197,-10.393))

func lamp_bearer()->void:
	var stone:Node3D=world.get_node("LadoTown/lamp_bearer")
	await still(stone,"guild_approach",Vector3(-.521,0,6.753),Vector3(1.028,1.635,.019))
	await still(stone,"coal_dust",Vector3(-1.791,0,2.673),Vector3(0,1.55,.056))
	await still(stone,"lamp",Vector3(.811,0,1.694),Vector3(.14,2.352,.131))
	await still(stone,"old_shift",Vector3(1.1,0,2.156),Vector3(-.154,.598,.325))
	await still(stone,"engraving",Vector3(2.238,.0,.953),Vector3(0,1.417,.138))
	await still(stone,"from_cinema",Vector3(-2.718,0,-4.167),Vector3(.0,1.594,-.05))
	set_atmosphere(20.21,0)
	await still(stone,"remembrance",Vector3(.37,0,2.627),Vector3(.122,1.942,.13))
	await still(stone,"vigil",Vector3(-1.782,0,6.695),Vector3(.401,2.639,.362))

func furniture_review()->void:
	await get_tree().physics_frame
	check_placement()
	await still(world.get_node("LadoTown/inn"),"inn_east",Vector3(2.437,3.954,.23),Vector3(4.,4.619,-2.17))
	await still(world.get_node("LadoTown/shop_tank"),"generator",Vector3(2.226,.062,1.491),Vector3(3.826,.588,-.574))
	await still(world.bakery,"bakers_ladder",Vector3(-3.66,.051,-.214),Vector3(-6.416,1.28,-2.448))
	await still(world.north.flats,"chess_room",Vector3(-8.462,6.803,4.238),Vector3(-11.116,7.392,2.265))
	await still(world.city.hotel,"upper_hotel",Vector3(-12.541,7.589,6.113),Vector3(-11.054,8.214,4.671))
	await still(world.city.store,"stew",Vector3(-11.038,.062,-5.362),Vector3(-12.252,.784,-3.021))
	await still(world.get_node("LadoTown/shop_tank"),"fuse_bank",Vector3(-7.262,.112,7.064),Vector3(-5.552,1.435,5.19))
	await still(world.get_node("LadoTown/garage"),"service_box",Vector3(-5.628,.135,8.247),Vector3(-3.961,1.46,6.838))
	await still(world.get_node("Landmarks/kitchen"),"wireless",Vector3(-2.938,.156,1.628),Vector3(-2.719,1.471,-.677))
	await still(world,"station_car",Vector3(-11.12,7.475,-178.016),Vector3(-6.012,8.526,-181.731))
	await still(world,"sidewalk_crate",Vector3(-49.,7.467,-165.924),Vector3(-52.11,7.881,-169.734))
	await still(world,"hovel",Vector3(-187.59,4.12,94.412),Vector3(-182.79,4.642,92.645))
	await still(world,"salvage_yard",Vector3(-242.217,3.97,24.721),Vector3(-247.341,4.241,27.361))

func orchard_views()->void:
	var garden:Node3D=world.orchard
	await still(garden,"west_cut",Vector3(13.,.671,14.519),Vector3(0,3.654,-4.52))
	await still(garden,"orchard",Vector3(-18.344,1.878,19.647),Vector3(.371,4.513,-6.31))
	await still(garden,"harvest",Vector3(-4.375,.08,4.979),Vector3(-1.571,1.006,1.426))
	await still(garden,"weighing",Vector3(-1.835,.072,3.059),Vector3(-1.498,1.161,1.632))
	await still(garden,"honey",Vector3(-16.831,.162,4.059),Vector3(-12.632,.751,.989))
	await still(garden,"pruning",Vector3(-3.639,2.608,-2.738),Vector3(-.576,3.78,-5.266))
	await still(garden,"fieldstone",Vector3(2.613,.05,3.54),Vector3(.453,1.12,.1))
	await still(garden,"first_steps",Vector3(5.412,.026,4.166),Vector3(5.495,2.741,-2.716))
	await still(garden,"fruit_trees",Vector3(11.673,2.581,-2.848),Vector3(1.46,4.833,-4.97))
	await still(garden,"crown",Vector3(4.582,2.587,-3.674),Vector3(2.589,5.09,-4.911))
	await still(garden,"windfall",Vector3(3.883,2.58,-3.141),Vector3(2.089,2.693,-4.289))
	await still(garden,"picker",Vector3(-1.443,5.123,-10.091),Vector3(.99,7.391,-11.213))
	await still(garden,"upper_garden",Vector3(-11.568,7.663,-18.733),Vector3(9.995,9.132,-18.631))
	await still(garden,"header_tank",Vector3(4.312,7.684,-16.821),Vector3(7.829,9.139,-19.972))
	await still(garden,"gate_valve",Vector3(7.649,7.674,-16.768),Vector3(7.637,8.975,-17.957))
	await still(garden,"home_road",Vector3(-3.037,7.772,-16.621),Vector3(7.622,1.54,54.128))

func coastal_approach()->void:
	await landscape(-193.35,88.612,189,3,"behind_inn")
	await landscape(-202.07,104.535,234,-2,"fallow")
	await landscape(-201.01,109.295,178,3.1,"west_lane")
	await landscape(-198.64,124.381,239,9.34,"approach")
	await landscape(-190.671,125.663,303,2,"cinema_west")
	await landscape(-180.019,141.13,327,-1,"miners_road")
	await landscape(-173.943,143.294,223,9,"city_approach")
	await landscape(-163.52,152.47,24,-5,"leaving_town")
	await landscape(-165.981,160.643,180,12,"into_harbour")
	await landscape(-193.581,145.931,210,9,"shops_rear")
	await landscape(-165.731,135.211,97,-3,"rear_cinema")
	await landscape(-147.223,149.431,171,15,"port_flank")
	await landscape(-130.04,156.25,147,13,"east_tower")
	await landscape(-208.459,172.224,273,12,"dept_store")
	await landscape(-221.339,132.142,19,9,"apiary")
	await landscape(-226.46,89.587,188,5,"north_bank")

func floors()->void:
	verify_slabs()
	await still(world.cinema,"aisle",Vector3(.02,.081,2.895),Vector3(0,1.81,-6.993))
	await still(world.cinema,"seating",Vector3(-5.49,.097,-5.664),Vector3(.0,.694,-2.09))
	await still(world.cinema,"cashier",Vector3(2.697,.072,6.374),Vector3(-3.921,1.226,4.15))
	await still(world.cinema,"rear_entrance",Vector3(.663,4.109,-15.211),Vector3(.642,4.516,-8.057))

func verify_slabs()->void:
	var buildings:=0
	var intrusions:=0
	var samples:=0
	for body:StaticBody3D in world.find_children("zz_solid","StaticBody3D",true,false):
		var block:Node3D=body.get_parent()
		# The mine has a second walkable level under the surface.
		if world.Mine.on_level(block.global_position) or not block.has_meta("walls"):continue
		var verts:PackedVector3Array=block.get_meta("walls")[0]
		var mesh:Node3D=block.get_child(0)
		var high:=.0
		var worst:=Vector3.ZERO
		var triangles:=0
		for i in range(0,verts.size(),3):
			var a:=mesh.to_global(verts[i])
			var dy:=a.y-block.global_position.y
			if dy<.006 or dy>.4:continue
			var b:=mesh.to_global(verts[i+1])
			var c:=mesh.to_global(verts[i+2])
			if absf(b.y-a.y)>.006 or absf(c.y-a.y)>.006:continue
			if (c-a).cross(b-a).y<2.76:continue
			triangles+=1
			# Include every corner and edge. A triangle-centre test misses
			# encroachment from a raised road at the back of a building.
			var n:=ceili(maxf(a.distance_to(b),maxf(a.distance_to(c),b.distance_to(c)))*2.5)
			for j in n+1:
				for k in (n-j+1):
					samples+=1
					var p:=a+((b-a)*j+(c-a)*k)/n
					var rise:=world.height_at(p.x,p.z)-p.y
					if rise>high:
						worst=p
						high=rise
		if triangles:buildings+=1
		if high>.006:
			intrusions+=1
			print("FLOOR ",block.name," intruding ",snappedf(high,.001)," at ",worst," local ",block.to_local(worst)," tris ",triangles)
	print("SLABS ",buildings," intrusions ",intrusions," samples ",samples)
	expect(buildings>=40 and intrusions==0,"road shoulders and terrain clear of building floors")

func backstage()->void:
	var hall:=world.cinema
	await still(hall,"flytower",Vector3(2.198,4.522,-21.712),Vector3(.357,3.749,-8.712))
	await still(hall,"bill",Vector3(-3.131,1.386,-13.682),Vector3(-1.832,4.004,-8.149))
	await still(hall,"cinema_steps",Vector3(-8.037,.0,-8.167),Vector3(-5.201,2.15,-13.213))
	await still(hall,"fire_exit",Vector3(10.723,.166,2.743),Vector3(6.255,1.744,1.558))
	await still(hall,"blackout",Vector3(5.23,.063,-3.457),Vector3(5.31,1.339,1.638))
	await still(hall,"reels",Vector3(9.08,.078,-1.751),Vector3(7.45,.867,-1.153))
	await still(hall,"cooling",Vector3(11.132,.67,-1.815),Vector3(6.628,3.227,-5.563))
	await still(hall,"crossing_lane",Vector3(19.224,2.462,5.11),Vector3(.037,2.178,-.409))
	set_atmosphere(20.15,0)
	await still(hall,"last_show",Vector3(5.041,4.979,-18.956),Vector3(.181,3.63,-8.427))
	await still(hall,"alley_lamp",Vector3(9.391,.183,-7.816),Vector3(7.173,1.764,3.611))

func highway_views()->void:
	await verge_view()
	await landscape(-201.436,123.115,208,-1.84,"outside_bend")
	await landscape(-197.652,121.671,335,-23,"reflector")
	await landscape(-197.074,124.77,227,-18,"road_bank")
	await landscape(-187.85,142.086,41,-9,"upper_cut")
	await landscape(-174.829,143.874,117,-4,"layby")
	await landscape(-137.829,37.64,306,-13,"look_down")
	await landscape(-19.676,-49.096,19,-3,"lake_curve")
	await landscape(22.417,2.074,287,4,"dry_lands")
	set_atmosphere(18.206,1)
	await landscape(-194.742,139.954,31,-2,"old_bend")
	await landscape(-199.64,127.994,251,-3,"twilight_rails")

func verge_view()->void:
	await landscape(-202.76,115.103,187,1.71,"ascent")

func coach_views()->void:
	var coach:Node3D=world.city.coach
	await still(coach,"last_run",Vector3(9.413,.712,7.61),Vector3(1.164,1.692,.0))
	await still(coach,"boarding_point",Vector3(1.217,-.064,5.706),Vector3(3.982,1.634,1.004))
	await still(coach,"radiator",Vector3(8.246,.283,-.491),Vector3(5.68,1.629,-.272))
	await still(coach,"tyre",Vector3(1.377,.034,3.242),Vector3(2.519,.886,1.112))
	await still(coach,"rear_grille",Vector3(-9.474,.112,4.912),Vector3(-4.608,1.728,.507))
	await still(coach,"roof_rack",Vector3(-6.163,4.577,4.293),Vector3(-2.917,3.617,.076))
	await still(coach,"entry_step",Vector3(3.963,.093,2.953),Vector3(3.932,1.316,.526))
	await still(coach,"destination",Vector3(-3.934,.998,.072),Vector3(4.093,1.913,-.132))
	await still(coach,"last_seats",Vector3(3.868,.998,.137),Vector3(-3.713,1.793,.098))
	await still(coach,"fares",Vector3(3.93,.731,.432),Vector3(4.675,1.893,.146))
	await still(coach,"steering",Vector3(3.919,1.103,-.636),Vector3(4.479,1.887,-.616))
	await still(coach,"tickets",Vector3(-.884,.997,.024),Vector3(.504,1.516,.724))
	await still(coach,"route_card",Vector3(-2.431,.997,-.147),Vector3(-2.861,2.438,-1.128))
	game.hud.sheet.elapsed=1.6
	game.hud.sheet.show()
	await picture("line_27",6)
	game.hud.sheet.hide()
	set_atmosphere(18.236,1)
	await still(coach,"red_coach",Vector3(-6.864,.123,9.911),Vector3(-1.049,1.736,.408))
	set_atmosphere(21.9,4)
	await still(coach,"late_arrival",Vector3(8.171,.213,4.711),Vector3(2.318,1.69,.0))

func receiving_views()->void:
	var shop:=world.city.store
	await still(shop,"back_wall",Vector3(.91,1.3,-31.288),Vector3(.0,6.83,-14.))
	await still(shop,"shipping_door",Vector3(10.824,.056,-21.581),Vector3(6.16,2.708,-14.))
	await still(shop,"service_yard",Vector3(-13.768,.043,-21.549),Vector3(1.189,3.018,-15.41))
	await still(shop,"dock_west",Vector3(-21.378,.041,-8.691),Vector3(-14.418,3.714,-5.434))
	await still(shop,"neck",Vector3(16.886,.04,-24.453),Vector3(.0,10.,-7.5))
	await still(shop,"upper_stock",Vector3(11.821,12.179,-16.322),Vector3(-7.363,13.778,-9.32))
	await still(shop,"atrium_roof",Vector3(-3.417,20.846,-21.38),Vector3(.25,9.763,-6.19))
	await still(shop,"relief_apron",Vector3(3.837,.071,-11.275),Vector3(8.067,1.472,-14.44))
	await still(shop,"roof_path",Vector3(-7.026,4.853,-8.306),Vector3(-7.116,6.284,-14.37))
	await still(shop,"waterfront_view",Vector3(-17.729,10.42,1.12),Vector3(4.63,13.883,-7.888))

func funfair()->void:
	var garden:=world.city.garden
	var shop:=world.city.store
	await landscape(-201.375,123.171,194,7.2,"skyline_fair")
	await landscape(-189.167,140.061,203,14.361,"prewar")
	await still(shop,"flight_one",Vector3(3.379,.063,-18.268),Vector3(-6.845,5.349,-18.274))
	await still(shop,"concert_exit",Vector3(-7.878,4.846,-17.874),Vector3(-7.762,6.276,-11.712))
	await still(shop,"flight_two",Vector3(-8.159,4.846,-15.898),Vector3(1.953,10.488,-15.87))
	await still(garden,"garden_landing",Vector3(5.081,.021,7.489),Vector3(-.118,4.587,.018))
	await still(garden,"fare_booth",Vector3(-1.914,.05,4.876),Vector3(-5.276,1.476,4.376))
	await still(garden,"last_turn",Vector3(.112,.03,5.283),Vector3(.01,2.566,-.336))
	await still(garden,"drive_unit",Vector3(-6.225,.02,-.781),Vector3(-4.611,1.017,-2.561))
	await still(garden,"sky_gate",Vector3(.063,.431,2.717),Vector3(.021,1.853,.069))
	await still(garden,"inside_car",Vector3(.0,.46,.334),Vector3(-1.012,1.243,-.662))
	await still(garden,"pin",Vector3(2.729,6.812,4.047),Vector3(.0,7.911,1.362))
	await still(garden,"forecourt",Vector3(11.897,3.798,17.846),Vector3(1.589,5.03,.0))
	# Light study with the cab placed at its highest point. No rider,
	# input or ride simulation in the photography path.
	garden._rotate(PI,.0,.0)
	garden.gate.rotation.y=0.
	await still(garden.cars[0],"at_the_top",Vector3(-.264,.03,.086),Vector3(-1.013,.972,2.238))
	await still(garden.cars[0],"facing_south",Vector3(-.264,.03,.086),Vector3(-.753,1.246,-2.04))
	garden.gate.rotation.y=-PI*.5
	garden._rotate(.0,.0,.0)
	var connected:=world.north.lamps.visible
	world.north._supply(true)
	set_atmosphere(18.048,1)
	await still(garden,"golden_hour",Vector3(-7.181,3.447,13.672),Vector3(.0,5.61,.0))
	set_atmosphere(21.367,0)
	await landscape(-186.416,136.769,184.4,15.249,"toward_the_fair")
	await still(garden,"nine_cabins",Vector3(5.081,.021,6.219),Vector3(-.118,5.676,.018))
	await still(garden,"lamp_strings",Vector3(.03,.457,2.833),Vector3(.021,1.789,.023))
	set_atmosphere(18.437,4)
	await still(garden,"lights_in_rain",Vector3(-7.181,3.447,13.672),Vector3(.0,5.61,.0))
	world.north._supply(connected)

func northern_road()->void:
	await landscape(188.05,-98.136,358.,1.996,"past_the_station")
	await landscape(188.6,-121.723,342.7,-1.342,"rail_cut")
	await landscape(195.874,-145.718,3.284,4.28,"rail_bank")
	await landscape(197.541,-164.592,27.810,6.263,"silo_horizon")
	await landscape(190.271,-173.125,19.338,8.181,"walled_yard")
	await landscape(179.549,-187.409,.0,6.734,"locked_iron")
	await landscape(166.171,-191.696,342.608,8.736,"gun_slit")
	await landscape(179.683,-195.707,180.,.811,"road_home")
	await still(world,"grain_valley",Vector3(143.852,31.756,-177.448),Vector3(179.5,7.7,-231.133))
	await still(world,"view_from_pit",Vector3(226.141,18.426,-237.079),Vector3(166.151,8.288,-239.901))
	await still(world,"junction",Vector3(204.509,22.317,-147.636),Vector3(184.582,6.91,-105.014))
	await still(world,"north_cliffs",Vector3(189.016,29.786,-282.296),Vector3(179.523,8.336,-223.232))

func loading_apron()->void:
	var yard:=world.fort
	var tank:TankController=game.tank
	var base:=tank.position
	var facing:=tank.rotation.y
	var camera_pose:=tank.cam_pivot.transform
	GameData.in_tank=true
	tank.camera.current=true
	for frame in [
		["pursuit",195.826,-145.822,.03,-.091],
		["defile",197.04,-165.765,.471,-.085],
		["checkpoint",180.467,-187.25,.033,-.048],
		["dead_stop",179.5,-193.45,.0,-.024]]:
		var at:=Vector3(frame[1],world.height_at(frame[1],frame[2])+.038,frame[2])
		tank.position=at
		tank.rotation.y=frame[3]
		tank.cam_pivot.position=at+Vector3.UP*3.04
		tank.cam_pivot.rotation=Vector3(frame[4],frame[3],.0)
		tank.camera.frame(tank.cam_dist)
		await get_tree().physics_frame
		tank.lay_gun(3.)
		await picture(frame[0],25)
	GameData.flags.boss_shark=true
	tank.camera.frame(.001)
	tank.camera.fov=tank.sight_fov
	tank.cam_pivot.position=tank.turret.to_global(Vector3(-.032,1.046,-.832))
	tank.cam_pivot.rotation=Vector3(-.002,0,0)
	tank.view=TankController.View.OPTICS
	await get_tree().physics_frame
	tank.lay_gun(3.)
	await picture("weak_seam",23)
	expect(tank.iron_loaded and not tank.barrel_blocked,"the gate closes at the central sightline")
	GameData.flags.erase("boss_shark")
	tank.iron_loaded=false
	tank.view=TankController.View.CHASE
	tank.camera.fov=57.
	tank.camera.frame(tank.cam_dist)
	tank.position=base
	tank.rotation.y=facing
	tank.cam_pivot.transform=camera_pose
	GameData.in_tank=false
	hero.camera.current=true
	await still(yard,"claw",Vector3(-2.617,.031,41.538),Vector3(-.212,2.518,37.866))
	await still(yard,"booth",Vector3(1.261,.031,46.76),Vector3(-5.782,5.197,37.86))
	await still(yard,"auger",Vector3(1.339,.034,10.2),Vector3(-6.992,11.233,26.95))
	await still(yard,"manhole",Vector3(-12.636,.04,16.237),Vector3(-15.095,1.73,21.834))
	yard._open(1.)
	await still(yard,"threshold",Vector3(2.638,.031,46.032),Vector3(-.318,2.127,33.71))
	await still(yard,"service_gate",Vector3(6.147,.031,20.532),Vector3(-.894,3.614,36.51))
	set_atmosphere(19.782,0)
	await still(yard,"search_party",Vector3(-3.87,.031,52.46),Vector3(1.,5.691,32.85))
	yard._open(.0)
	await still(yard,"watch_lights",Vector3(9.623,.14,54.267),Vector3(-.161,5.69,36.821))

func elevator_views()->void:
	var place:=world.fort
	var room:=place.get_node("headhouse") as Node3D
	await still(place,"flour",Vector3(-8.626,.057,46.721),Vector3(-14.041,1.51,41.536))
	await still(place,"contraband",Vector3(-16.221,.0,44.71),Vector3(-14.,1.239,42.553))
	await still(place,"stove",Vector3(11.061,.0,45.131),Vector3(13.481,.976,41.896))
	await still(place,"ascent",Vector3(7.53,.051,21.339),Vector3(8.417,3.44,31.911))
	await still(place,"high_post",Vector3(8.68,6.141,36.739),Vector3(-.178,5.731,37.223))
	await still(place,"cupola",Vector3(1.142,6.113,36.742),Vector3(-3.23,.29,56.292))
	await still(room,"crusher",Vector3(-.073,.031,-9.171),Vector3(-.029,2.633,.529))
	await still(room,"drive_bay",Vector3(-.063,.103,-3.471),Vector3(-.741,1.87,2.272))
	await still(room,"bearing",Vector3(.289,.142,-.371),Vector3(-2.115,1.312,2.159))
	await still(room,"switchgear",Vector3(1.283,.124,.255),Vector3(3.037,1.364,-1.716))
	await still(room,"mill_plans",Vector3(-1.379,.101,-.694),Vector3(-3.297,1.436,-1.15))

func pumping_baths()->void:
	var fort:=world.fort
	var block:=fort.jail
	await still(fort,"slipway",Vector3(3.551,.028,24.669),Vector3(.221,2.05,-23.941))
	await still(block,"steam_colonnade",Vector3(-10.21,.018,21.681),Vector3(.014,3.438,2.733))
	await still(block,"sentry",Vector3(4.28,.011,10.481),Vector3(-.972,2.177,4.933))
	await still(block,"sentenced",Vector3(.126,.092,4.726),Vector3(.51,1.667,1.787))
	await still(block,"unwashed",Vector3(5.071,.092,4.261),Vector3(9.779,1.22,1.952))
	await still(block,"galley",Vector3(-5.316,.092,.839),Vector3(-8.916,1.14,-3.157))
	await still(block,"orderly",Vector3(-10.812,.092,-1.433),Vector3(-4.73,1.027,-3.657))
	await still(block,"header",Vector3(10.215,.092,.913),Vector3(6.977,1.688,-2.677))
	fort.shutter.position=fort.OPEN
	await still(block,"calm",Vector3(.102,.093,2.873),Vector3(.134,1.371,-3.799))
	await still(block,"last_night",Vector3(-.162,.092,-1.031),Vector3(-.039,1.278,-4.258))
	await still(block,"remnant",Vector3(-.322,.092,-3.366),Vector3(.077,1.517,-4.479))
	await still(block,"days",Vector3(-1.534,.092,-1.854),Vector3(-3.13,1.078,-2.403))
	set_atmosphere(18.711,0)
	await still(block,"last_light",Vector3(.942,.093,-1.003),Vector3(-.183,1.384,-4.411))
	await still(block,"vapor",Vector3(8.89,.0,16.767),Vector3(1.231,2.841,4.417))
	fort.ribbon.tie(game.tank.turret)
	await still(game.tank,"red_thread",Vector3(-1.735,2.642,2.816),Vector3(-.94,4.074,.86))
	fort.shutter.position=fort.CELL
	fort.ribbon.reparent(block,false)
	fort.ribbon.moving=false
	fort.ribbon.position=fort.WINDOW
	fort.ribbon._reset()

func east_frames()->void:
	var hud:HudController=game.hud
	var tank:TankController=game.tank
	var movie:=hud.east
	var at:=tank.position
	var bearing:=tank.rotation.y
	var flags:=GameData.flags.duplicate()
	GameData.flags.merge({"boss_shark":true,"boss_cannon":true,"breach":true,"boss_mane":true})
	var site:=world.fort
	site.shutter.position=site.OPEN
	site._open(1.)
	tank.position=site.to_global(Vector3(4.064,.045,-16.294))
	tank.rotation.y=.123
	hero.activate_at(site.jail.to_global(Vector3(.1,.109,-3.74)),.0,true)
	hud.root.hide()
	movie.begin(world,tank,hero)
	movie.set_process(false)
	for scene in [["farewell",1.],["the_fabric",3.43],["the_pin",5.154],["the_hunter",8.479],["beyond",10.832],["chapter",13.134]]:
		movie.elapsed=scene[1]
		movie._frame()
		await picture(scene[0],20)
	movie.finish()
	hud.root.show()
	tank.position=at
	tank.rotation.y=bearing
	site.shutter.position=site.CELL
	site._open(.0)
	site.ribbon.reparent(site.jail,false)
	site.ribbon.moving=false
	site.ribbon.position=site.WINDOW
	site.ribbon._reset()
	GameData.flags=flags
	world.apply_atmosphere(GameData.time_of_day,GameData.weather_index)

func arsenal_yard()->void:
	var fort:=world.fort
	var west:=fort.packing
	var east:=fort.repair
	await still(fort,"inner_basin",Vector3(-4.39,.024,29.451),Vector3(1.339,3.181,-25.939))
	await still(fort,"side_lane",Vector3(-10.332,.017,17.463),Vector3(-19.121,2.567,-10.126))
	await still(fort,"lading",Vector3(-9.676,.019,14.335),Vector3(-12.649,1.251,10.277))
	await still(fort,"cannibalized",Vector3(6.114,.03,8.328),Vector3(11.931,1.186,5.913))
	await still(fort,"defensive_ring",Vector3(23.91,17.461,21.444),Vector3(-10.34,.553,-8.335))
	await still(west,"loading_arch",Vector3(-3.141,.013,16.781),Vector3(-.038,3.746,3.439))
	await still(west,"grist",Vector3(-3.671,.186,3.639),Vector3(-2.618,2.171,-1.713))
	await still(west,"weighed",Vector3(-3.046,.198,.534),Vector3(-1.21,1.436,-.81))
	await still(west,"first_aid",Vector3(-2.82,.167,3.306),Vector3(-1.114,.579,1.436))
	await still(west,"stockroom",Vector3(-.182,.136,1.119),Vector3(5.346,.945,.094))
	await still(east,"dismantler",Vector3(3.72,.04,14.391),Vector3(-1.741,2.631,4.022))
	await still(east,"donor_hull",Vector3(-.36,.128,5.686),Vector3(-2.461,1.39,.09))
	await still(east,"under_hook",Vector3(.018,.143,.19),Vector3(-3.413,1.483,.114))
	await still(east,"ready_cash",Vector3(.517,.173,4.312),Vector3(.61,.557,2.782))
	await still(east,"trestle",Vector3(3.421,.121,-1.151),Vector3(5.931,1.112,-2.222))
	set_atmosphere(18.107,0)
	await still(fort,"captive_yard",Vector3(12.573,.0,14.493),Vector3(-3.965,2.779,-24.591))

func black_armour()->void:
	var boss:=game.combat.mane as CombatSystem.BlackMane
	var root:Control=game.hud.root
	root.hide()
	await still(boss,"armored",Vector3(-6.384,.738,-8.142),Vector3(.0,1.792,-.554))
	await still(boss,"hard_nose",Vector3(2.967,-.662,-8.192),Vector3(-.366,1.986,-2.482))
	await still(boss,"plough",Vector3(-1.106,-.424,-5.912),Vector3(-.357,1.681,-2.872))
	await still(boss,"louvres",Vector3(3.773,.353,.262),Vector3(1.637,2.521,-.043))
	await still(boss,"drive_belt",Vector3(-4.381,-.633,3.091),Vector3(-1.86,.745,1.257))
	await still(boss,"canisters",Vector3(-1.927,.276,7.426),Vector3(.344,1.926,2.412))
	await still(boss,"deck_grille",Vector3(3.582,4.711,5.747),Vector3(-.124,1.31,1.317))
	await still(boss,"top_armor",Vector3(4.312,7.816,-6.33),Vector3(.15,1.966,-1.335))
	boss.turret.rotation.y=.653
	boss.cradle.rotation.x=.038
	boss._lamp(9.8)
	await still(boss,"threat",Vector3(-8.573,1.145,-6.473),Vector3(.0,2.018,-1.532))
	await still(boss,"twin_fangs",Vector3(-6.715,.623,-2.694),Vector3(-.444,2.756,-1.651))
	set_atmosphere(15.86,0)
	await still(boss,"bounty_photo",Vector3(-9.486,.181,-6.722),Vector3(-.582,2.058,-.948))
	var photo:=get_viewport().get_texture().get_image()
	var h:=photo.get_height()
	var square:=photo.get_region(Rect2i((photo.get_width()-h)>>1,0,h,h))
	expect(square.save_jpg(game._shot_dir.path_join("mane.jpg"),.964)==OK,"take a surveillance photo for the hunters' board")
	set_atmosphere(17.184,0)
	var tank:TankController=game.tank
	var at:=tank.position
	var angle:=tank.rotation.y
	tank.position=world.fort.to_global(Vector3(-4.813,.012,7.487))
	tank.rotation.y=-.16
	await still(world.fort,"standoff",Vector3(-10.152,1.628,10.973),Vector3(-1.88,1.471,-4.936))
	set_atmosphere(18.378,0)
	await still(boss,"spotted",Vector3(-6.384,.738,-8.142),Vector3(.0,1.792,-.554))
	tank.position=at
	tank.rotation.y=angle
	boss._lamp(.0)
	boss.cradle.rotation.x=.0
	boss.turret.rotation.y=.0
	root.show()

func wanted_board()->void:
	var office:Node3D=world.get_node("LadoTown/bounty")
	var hud:HudController=game.hud
	var old:=GameData.flags.duplicate()
	hud.root.hide()
	await still(office,"dispatches",Vector3(.267,.432,.782),Vector3(.047,2.247,-4.381))
	await still(office,"the_wanted",Vector3(2.613,.691,-2.316),Vector3(3.383,2.39,-4.482))
	await still(office,"last_sighting",Vector3(3.523,.889,-3.182),Vector3(4.122,2.551,-4.461))
	GameData.flags.erase("boss_shark")
	GameData.flags.erase("boss_cannon")
	GameData.flags.erase("boss_mane")
	GameData.flags.erase("breach")
	GameData.flags.erase("ribbon")
	hud.counter.open({"action":"bounty","label":"赏金"})
	await still(office,"contracts",Vector3(-.68,.433,1.893),Vector3(.86,1.967,-4.483))
	GameData.flags.merge({"boss_shark":true,"boss_cannon":true})
	hud.counter.open({"action":"bounty","label":"赏金"})
	await picture("contract_three")
	hud.counter.hide()
	var atlas:=hud.field_map
	atlas.open_at(Vector2(-127.,19.),.162,Vector2(-125.,19.))
	atlas.cursor=GameData.POI.keys().find("fort")
	atlas.queue_redraw()
	await picture("grain_route")
	atlas.hide()
	GameData.flags=old
	hud.root.show()

func check_casters()->void:
	var missing:=0
	var casting:=0
	var repeated:=0
	var faces:=0
	var visible_faces:=0
	for shell:MeshInstance3D in world.find_children("*","MeshInstance3D",true,false):
		if shell.name=="zz_shadow" or shell.get_parent().has_meta("caster") and shell.name!="Caster":
			missing+=1
			print("UNIMPORTED ",shell.get_path())
		if not shell.has_meta("caster"):continue
		var shade:=shell.get_node_or_null("Caster") as MeshInstance3D
		if not shade or not shade.transform.is_equal_approx(Transform3D.IDENTITY) or shade.mesh.get_surface_count()!=1:
			missing+=1
			print("MISSING DEPTH ",shell.get_path())
			continue
		if shade.layers!=shell.layers or not is_equal_approx(shell.visibility_range_end,shade.visibility_range_end) or shell.cast_shadow!=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF or shade.cast_shadow!=GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY:
			repeated+=1
			print("WRONG DEPTH FLAGS ",shell.get_path())
		if not shell.get_aabb().grow(.071).encloses(shade.get_aabb()):
			missing+=1
			print("OFFSET CASTER ",shell.get_path()," shell=",shell.get_aabb()," depth=",shade.get_aabb())
		casting+=1
		faces+=shade.mesh.surface_get_array_index_len(0)
		for j in shell.mesh.get_surface_count():visible_faces+=shell.mesh.surface_get_array_index_len(j)
	print("DEPTH ",casting," surfaces, ",roundi(faces/3.)," casting triangles from ",roundi(visible_faces/3.)," visible triangles")
	expect(casting>100 and missing==0 and repeated==0 and faces<visible_faces,"the building and its depth surface share one pivot and range")

func shadow_views()->void:
	check_casters()
	var office:Node3D=world.get_node("LadoTown/bounty")
	var inn:Node3D=world.get_node("LadoTown/inn")
	var garage:Node3D=world.get_node("LadoTown/garage")
	await still(office,"desk_lamps",Vector3(.267,.432,.782),Vector3(.047,2.247,-4.381))
	await still(office,"board_lamp",Vector3(3.523,.889,-3.182),Vector3(4.122,2.551,-4.461))
	await still(inn,"inn_shadow",Vector3(2.437,3.954,.23),Vector3(4.,4.619,-2.17))
	await still(garage,"gantry",Vector3(-1.361,.103,6.137),Vector3(.803,2.261,-2.91))
	await landscape(-150,90,-5.96,7.677,"square")
	await landscape(-149.7,44,175.98,6.07,"north_gate")
	await landscape(-127.08,21.86,7.59,-5.744,"tree_shadow")
	await landscape(-123.39,-29.41,1.29,-4.77,"reflection")
	await landscape(-167.44,200.73,43.481,9.15,"tram_shadow")
	set_atmosphere(17.36,0)
	await landscape(-146.2,83.787,157.18,3.081,"long_shadows")
	set_atmosphere(21.881,0)
	await landscape(-150,90,-5.96,7.677,"night_square")
	await still(inn,"night_inn",Vector3(2.437,3.954,.23),Vector3(4.,4.619,-2.17))
	await still(garage,"night_gantry",Vector3(-1.361,.103,6.137),Vector3(.803,2.261,-2.91))

func street_cover()->void:
	var border:Node3D=world.get_node("LadoTown/streets")
	var pivot:=border.to_global(Vector3(25.25,0,-27.90))
	var bearing:=-.833
	var across:=Vector3.RIGHT.rotated(Vector3.UP,bearing)
	var passed:=0
	for d in [-1,1]:
		var turn:=bearing+(.0 if d>0 else PI)
		var forward:=Vector3.FORWARD.rotated(Vector3.UP,turn)
		for x in [-1.371,-.784,-.36,.047,.423,.792,1.24]:
			hero.activate_at(pivot+across*x-forward*1.327,turn,true)
			var clear:=hero.vault.plan(hero,forward)
			if clear:passed+=1
			print("SACKS ",d," x=",x," from=",hero.position," ready=",clear)
	print("STREET SUPPORT ",passed," of 14")
	expect(passed>=4,"usable gaps on both faces of the old checkpoint")
	await still(border,"old_checkpoint",Vector3(27.488,.025,-29.944),Vector3(25.25,.408,-27.90))

func vault_frames()->void:
	await street_cover()
	var wall:Node3D=world.fort.get_node("grain_stop")
	await still(wall,"loading_chute",Vector3(-3.275,.016,4.39),Vector3(.363,.628,0))
	await get_tree().physics_frame
	var path=hero.vault
	for d in [-1,1]:
		hero.activate_at(wall.to_global(Vector3(0,.0,d*1.543)),wall.global_rotation.y+(.0 if d>0 else PI),true)
		var clear:bool=path.plan(hero,-wall.global_basis.z*d)
		print("VAULT ",d," ready=",clear," height=",path.height," start=",path.start," finish=",path.end)
		expect(clear,"safe approach across the boarded chute")
		if not clear:return
	hero.first_person=false
	game.hud.hide()
	var eye:=Camera3D.new()
	add_child(eye)
	eye.current=true
	eye.fov=47.
	eye.near=.041
	for entry in [["vault_start",.168],["vault_reach",.303],["vault_brace",.408],["vault_push",.482],["vault_carry",.54],["vault_kick",.681],["vault_drop",.823],["vault_land",.934],["vault_front",.382],["vault_back",.428],["vault_swing",.495]]:
		path.phase=entry[1]
		hero.position=path.sample(path.phase)
		var aim:=hero.position+Vector3.UP*(.917-.293*path.fold())
		var offset:=Vector3(2.822,.263,.068)
		if entry[0]=="vault_front":offset=Vector3(.971,.426,-2.38)
		if entry[0] in ["vault_back","vault_swing"]:offset=Vector3(1.134,.719,2.819)
		eye.global_position=aim+wall.global_basis*offset
		eye.look_at(aim)
		await picture(entry[0],12)
		print("HOLD ",entry[0]," miss=",hero.pose.grip_error)
		if entry[1]>=.302 and entry[1]<=.42:
			expect(hero.pose.grip_error<.029,"both palms reach the lip "+entry[0])
	eye.queue_free()
	hero.camera.current=true
	hero.first_person=true
	for entry in [["watch_hands",.269,-.617],["palm_first",.346,-.714],["palm_back",.398,-1.152],["toes_over",.585,-1.346],["heel_strike",.87,-.811]]:
		path.phase=entry[1]
		hero.position=path.sample(path.phase)
		hero.cam_pitch=entry[2]
		await picture(entry[0],12)
	path.phase=-1.
	hero.activate_at(wall.to_global(Vector3(.0,.0,1.542)),wall.global_rotation.y,true)
	hero.cam_pitch=-1.372
	await picture("look_down",12)
	hero.crouch=1.
	await picture("crouch_low",12)
	expect(hero.jacket.visible and hero.boots.visible and hero.close_view(),"first-person uniform uses the moving skeleton")
	hero.crouch=.0
	game.hud.show()

func uniform_views()->void:
	var wall:Node3D=world.fort.get_node("grain_stop")
	hero.activate_at(wall.to_global(Vector3(0,0,1.543)),wall.global_rotation.y,true)
	await get_tree().physics_frame
	var move:=hero.vault
	expect(move.plan(hero,-wall.global_basis.z),"track the hands in first person")
	game.hud.hide()
	hero.first_person=true
	var sample_angles:=[.267,.32,.391,.574,.762,.92]
	for t in sample_angles:
		move.phase=t
		hero.position=move.sample(t)
		hero.cam_pitch=-.773
		await picture("visor_%d"%roundi(t*100),8)
		if t>.285 and t<=.4:
			hero.cam_pitch=-1.317
			await picture("chin_%d"%roundi(t*100),8)
	move.phase=-1.
	for degrees in [0,18,31,45,68,79]:
		hero.activate_at(wall.to_global(Vector3(0,.0,1.448)),wall.global_rotation.y,true)
		hero.cam_pitch=deg_to_rad(-degrees)
		await picture("tilt_%02d"%degrees,8)
	hero.crouch=1.
	await picture("lowered",12)
	hero.crouch=.0
	game.hud.show()
	await street_cover()

func field_prints()->void:
	game.hud.hide()
	set_atmosphere(9.74,0)
	for view in [
			["works",-121.,-26.6,-1.,-1.],["quay",-256.,2.,62.,.081],
			["oldcity",-120.276,222.317,24.,14.],
			["pass",68.,-14.,288.,9.],["desert",110.,166.,168.,3.]]:
		await landscape(view[1],view[2],view[3],view[4],"evidence_"+view[0])
		store_print(view[0])
	await still(world,"evidence_fort",Vector3(143.852,31.756,-177.448),Vector3(179.5,7.7,-231.133))
	store_print("fort")
	game.hud.show()

func store_print(id:String)->void:
	var slide:=get_viewport().get_texture().get_image()
	slide.resize(768,432,Image.INTERPOLATE_LANCZOS)
	var file:String=game._shot_dir.path_join(id+".jpg")
	expect(slide.save_jpg(file,.969)==OK,"expose plate "+id)

func dispatch_views()->void:
	var office:Node3D=world.get_node("LadoTown/bounty")
	var tower:Node3D=world.get_node("Bobu/souk")
	var ui:HudController=game.hud
	ui.root.hide()
	await still(office,"dispatches",Vector3(.267,.432,.782),Vector3(.047,2.247,-4.381))
	await still(office,"tack",Vector3(1.227,.447,-3.208),Vector3(1.133,2.425,-4.496))
	await still(office,"scale",Vector3(-.483,.48,-3.392),Vector3(-.348,2.21,-4.5))
	var printout:=ui.dispatch
	printout.inspect()
	await picture("six_plates",16)
	for i in printout.PLATES.size():
		var location:String=printout.PLATES[i]
		var point:=printout._screen(printout._center(i))
		var pin:=printout._screen(printout._location(GameData.POI[location].pos))
		expect(printout._plate_at(point)==i and printout._plate_at(pin)==i,"%s pin and print agree"%location)
	expect(printout._plate_at(printout._screen(Vector2(1068.,576.)))==-1,"uncharted ground has no photo")
	var plate:Texture2D=printout.paper_ink.get_shader_parameter("plates")
	expect(plate!=null and plate.get_size()==printout.SHEET,"high-resolution field survey ready")
	if plate:
		var ink:=plate.get_image()
		for i in printout.PLATES.size():
			var low:=1.
			var high:=.0
			for x in range(-172,179,9):
				for y in range(-126,69,11):
					var point:=printout._plate_point(i,Vector2(x,y))
					var tone:=ink.get_pixelv(Vector2i(point)).get_luminance()
					low=minf(low,tone)
					high=maxf(high,tone)
			expect(high-low>.365 and low<.37,"developed image on "+printout.PLATES[i])
	printout.selected=3
	printout.queue_redraw()
	set_atmosphere(21.41,0)
	await picture("sighting",16)
	printout.hide()
	hero.camera.current=true
	set_atmosphere(13.03,0)
	await still(tower,"on_the_desk",Vector3(-1.875,4.572,-1.834),Vector3(-2.123,5.32,-2.574))
	ui.root.show()

func control_plates()->void:
	var ui:HudController=game.hud
	var menu=game.pause_menu
	ui.root.hide()
	await landscape(-78,69,52.,-5.1,"pad_field")
	GameData.pad.using=true
	for i in ui.guide.TOPICS.size():
		ui.guide.open(i)
		await picture("pad_book_%d"%i,6)
		for row:Array in ui.guide.PAD_BINDINGS[i]:
			for col in [0,2]:
				var label:String=row[col]
				expect(ui.guide.face.get_string_size(label,HORIZONTAL_ALIGNMENT_LEFT,-1,17).x<103.,"guide key "+label)
	ui.guide.hide()
	ui.field_map.open_at(Vector2.ZERO,.043,Vector2(23.,76.))
	await picture("pad_route",9)
	var book:=ui.field_map
	var channel:=Vector2(-284.,-181.)
	book.sight=book._project(channel)
	book.mark(channel)
	await picture("survey_line",6)
	book.select_page(3)
	var square:Vector2=GameData.POI.oldcity.pos+Vector2(17.16,-9.54)
	book.sight=book._project(square)
	expect(book._on_ground(book.sight).distance_to(square)<.001,"street coordinates")
	book.mark(square)
	await picture("survey_corner",9)
	book.clear_course()
	ui.field_map.hide()
	menu.location=GameData.POI.lado.name
	menu.show()
	menu._show_page("settings",menu.OPTIONS.size()-2)
	await picture("pad_controls",8)
	expect(menu.origin.y+menu.rows.size()*menu.entry_height+64.<menu.screen.size.y-62,"settings fit the safe area")
	menu.hide()
	var stock:=[["gun","g105"],["gun","g125"],["mg","vulcan"],["mg","twin"],["se","swarm"],["se","nuke"]]
	ui.arsenal.open("战车装备店",stock,true,game.tank.hull.stores)
	await picture("pad_shop",12)
	ui.arsenal.dismiss()
	ui.counter.open({"action":"bounty","label":"通缉令"})
	await picture("pad_contract",8)
	ui.counter.hide()
	GameData.pad.using=false
	ui.root.show()

func water_aperture()->void:
	var water:=world.water
	var office:Node3D=world.get_node("LadoTown/bounty")
	await still(office,"covered_board",Vector3(3.523,.889,-3.182),Vector3(4.122,2.551,-4.461))
	expect(water.mirror.render_target_update_mode==SubViewport.UPDATE_DISABLED,"opaque board blocks lake pass")
	await landscape(-127.08,21.86,7.59,-5.744,"shore_through_firs")
	expect(water.mirror.render_target_update_mode==SubViewport.UPDATE_ALWAYS,"open hillside sees the water beyond the trees")
	await shore("shore_pass",-123.39,-29.41,1.29,-4.77,0)
	await shore("quarry_pass",286,-57,71,-5,4)
	await shore("street_pass",-136.781,212.474,6,-35,1,OUTFALL)
	var boat:=world.city.ferry
	hero.activate_at(boat.to_global(Vector3(8.018,3.087,.962)),boat.global_rotation.y-PI*.616,true)
	hero.cam_pitch=-.076
	await picture("through_glass",20)
	expect(water.mirror.render_target_update_mode==SubViewport.UPDATE_ALWAYS,"transparent pane retains the sea reflection")
	await still(office,"closed_room",Vector3(.267,.432,.782),Vector3(.047,2.247,-4.381))
	expect(water.mirror.render_target_update_mode==SubViewport.UPDATE_DISABLED,"interior turns off distant reflections")

func ranger_views()->void:
	# Check the silhouette in the follow view and at conversational distance.
	var lens:=Camera3D.new()
	add_child(lens)
	lens.near=.019
	lens.current=true
	game.hud.hide()
	GameData.weapon_drawn=false
	hero.first_person=false
	hero.pose.blink_time=hero.pose.time+35.
	hero.activate_at(Vector3(78.,.0,195.),.0)
	hero.position.y=world.height_at(hero.position.x,hero.position.z)
	for view in [
		["hunter",Vector3(-1.862,1.255,-3.907),.93,29.],
		["hunter_back",Vector3(1.65,1.437,3.3),.93,34.],
		["hunter_portrait",Vector3(-.58,1.622,-1.19),1.504,32.],
		["hunter_face",Vector3(.298,1.668,-.874),1.62,30.],
		["hunter_shoulder",Vector3(-1.,1.58,1.342),1.342,31.],
		["hunter_belt",Vector3(1.389,1.017,-1.231),.89,36.]]:
		set_atmosphere(9.17 if view[1].z>.0 else 15.776,0)
		lens.global_position=hero.position+view[1]
		lens.look_at(hero.position+Vector3.UP*view[2])
		lens.fov=view[3]
		await picture(view[0],22)
	var t:Vector3=game.tank.position
	for view in [
		["roadside",Vector3(-1.39,.0,-3.618),.046,Vector3(-1.54,1.312,-3.049),Vector3(.436,1.026,.0),34.6,15.27],
		["trackside",Vector3(.5,.0,-4.31),-.054,Vector3(-.85,1.513,-2.549),Vector3(-.377,1.362,.0),24.63,16.25]]:
		set_atmosphere(view[6],0)
		hero.activate_at(t+view[1],view[2])
		hero.position.y=world.height_at(hero.position.x,hero.position.z)
		hero.cam_pitch=-.056
		lens.global_position=hero.position+view[3]
		lens.look_at(hero.position+view[4])
		lens.fov=view[5]
		await picture(view[0],22)
	expect(hero.pose.trail>=0 and hero.pose.gust>=0,"wind shapes on the fitted outfit")
	lens.queue_free()
	hero.camera.current=true
	hero.first_person=true
	game.hud.show()

func check_face(lens:Camera3D,label:String)->void:
	# Use the bone attachment after IK. Reading the skeleton between
	# frames would instead project the unmodified, standing pose.
	var plate:Node3D=hero.model_root.find_child("BrowPlate",true,false)
	var film:=lens.get_viewport().get_texture().get_image()
	var pos:=plate.to_global(Vector3(.0,.008,.113))
	var at:=Vector2i(lens.unproject_position(pos))
	var sample:=film.get_region(Rect2i(at-Vector2i(8,6),Vector2i(16,12)))
	sample.resize(1,1,Image.INTERPOLATE_LANCZOS)
	var exposure:=sample.get_pixel(0,0).get_luminance()
	print("METER ",label," position=",at," on=",film.get_size()," value=",exposure)
	expect(exposure>.17 and exposure<.995,"skin visible in "+label)

func portrait_views()->void:
	# Reuse the player rig and sun. Hold each lid pose for a complete frame.
	var lens:=Camera3D.new()
	add_child(lens)
	lens.current=true
	lens.near=.017
	lens.fov=26.
	game.hud.hide()
	GameData.weapon_drawn=false
	hero.first_person=false
	hero.activate_at(Vector3(78.,.0,195.),.0)
	hero.position.y=world.height_at(hero.position.x,hero.position.z)
	hero.pose.blink_time=hero.pose.time+35.
	var head:=hero.position+Vector3(.05,1.636,-.168)
	for view in [
		["front",.0,15.776,0,.021],
		["profile",1.481,14.85,0,-.016],
		["temple",-.894,14.13,0,.082],
		["nape",2.677,8.85,0,.072],
		["rain",-.324,14.36,4,.026],
		["twilight",.45,18.53,1,.13],
		["side_light",.597,10.29,0,-.023]]:
		set_atmosphere(view[2],view[3])
		lens.global_position=head+Vector3(sin(view[1])*.894,view[4],-cos(view[1])*.894)
		lens.look_at(head)
		if view[0]=="front":
			await game.capture_frame()
			await game.capture_frame()
			check_face(lens,"first outdoor portrait")
		await picture("hunter_"+view[0],16)
		if view[0]=="front":check_face(lens,"outdoor portrait")
	var rig:=hero.pose
	expect(rig.blink>=0,"eyelids present on the fitted head")
	if rig.blink>=0:
		rig.active=false
		for pose in [["half",.5],["closed",1.],["open",.0]]:
			rig.face.set_blend_shape_value(rig.blink,pose[1])
			await picture("lid_"+pose[0],7)
		rig.active=true
	lens.queue_free()
	hero.camera.current=true
	hero.first_person=true
	game.hud.show()

func footfall_frames()->void:
	var stride=hero.feet
	var trail=stride.trail
	var lens:=Camera3D.new()
	add_child(lens)
	lens.current=true
	lens.near=.02
	lens.fov=43.
	game.hud.hide()
	hero.first_person=false
	var base:=Vector3(78.,.0,195.)
	hero.activate_at(base,0.)
	set_atmosphere(16.134,0)
	hero.position.y=world.height_at(base.x,base.z)
	var walk:=hero.anim_player
	var floor_space:=hero.get_world_3d().direct_space_state
	for step in 13:
		var at:=hero.position+Vector3(.109 if step%2 else -.109,.6,.271+.733*step)
		var hit:=floor_space.intersect_ray(PhysicsRayQueryParameters3D.create(at,at-Vector3.UP*1.272,1))
		if not hit:continue
		var ground:=world.contact_material(hit)
		if ground!=&"sand":continue
		var toes:=Vector3.FORWARD.slide(hit.normal).normalized()
		var plane:=Basis(hit.normal.cross(toes),hit.normal,toes)
		trail.press(Transform3D(plane,hit.position),step%2,ground)
	expect(trail.impressions.size()>=9,"prints lie on exposed sand")
	if trail.impressions.size()>1:
		var stamp:Decal=trail.impressions[1]
		var target:=stamp.global_position
		lens.global_position=target+Vector3(.272,.394,.372)
		lens.look_at(target)
		await picture("outsole",17)
	lens.global_position=hero.position+Vector3(-.352,.679,3.873)
	lens.look_at(hero.position+Vector3.UP*.807)
	await picture("retracing",16)
	stride.blend=1.
	walk.speed_scale=.0
	for sample in [
		["heel_down",1.775,.025],["toes_down",1.775,.493],["stroll",1.775,.127],
		["jog_stance",3.9,.076],["jog_step",3.9,.239],["jog_swing",3.9,.344],
		["sprint",7.1,.063],["sprint_step",7.1,.184],["sprint_swing",7.1,.348],
		["run_front",7.1,.287],["run_back",7.1,.587]]:
		var label:String=sample[0]
		hero.speed=sample[1]
		var clip:="Walk_Loop" if hero.speed<2.6 else "Jog_Fwd_Loop" if hero.speed<5.8 else "Sprint_Loop"
		walk.play(clip,0.)
		stride.cadence(hero.speed)
		stride.phase=sample[2]
		walk.seek(walk.current_animation_length*stride.clip_position(clip,false),true)
		for leg in 2:
			var p:float=stride._fraction(leg)
			var at:=hero.position+Vector3(.105 if leg else -.105,0.,-stride.reach(p))
			var floor_hit:=floor_space.intersect_ray(PhysicsRayQueryParameters3D.create(at+Vector3.UP*.421,at-Vector3.UP*.51,1))
			if not floor_hit:continue
			var forward:=Vector3.FORWARD.slide(floor_hit.normal).normalized()
			var sole:=Transform3D(Basis(floor_hit.normal.cross(forward),floor_hit.normal,forward),floor_hit.position)
			stride.planted[leg]=p<=stride.duty
			stride.ankle[leg]=stride.pose_at(sole,p,false)
		lens.global_position=hero.position+Vector3(-2.949,.986,.087)
		var aim:=hero.position+Vector3.UP*.933
		if label in ["heel_down","toes_down"]:
			aim=hero.position+Vector3(-.091,.145,-stride.reach(stride.phase))
			lens.global_position=aim+Vector3(-.64,.027,.288)
		if label=="run_front":lens.global_position=hero.position+Vector3(1.37,1.036,-2.993)
		if label=="run_back":lens.global_position=hero.position+Vector3(-.732,1.611,3.07)
		lens.look_at(aim)
		await picture(label,9)
		expect(hero.pose.sole_error<.023,"planted sole reaches ground "+label)
		if label in ["sprint","jog_stance"]:
			var skel:Skeleton3D=hero.pose.skeleton
			var index:=skel.find_bone("Hand.L")
			var rest:=skel.get_bone_global_rest(index)
			# Sample the attachment after the modifier has finished. The
			# skeleton itself returns to the raw clip pose between frames.
			var tracker:=BoneAttachment3D.new()
			skel.add_child(tracker)
			tracker.bone_idx=index
			await get_tree().process_frame
			await get_tree().process_frame
			var hand:=tracker.global_transform*rest.affine_inverse()
			var palm:=hand*(rest.origin+Vector3(.095,-.019,.005))
			lens.global_position=palm+Vector3(-.303,-.047,.177)
			lens.look_at(palm)
			await picture("curl_"+label,11)
			tracker.queue_free()
	walk.speed_scale=1.
	walk.play("Idle_Loop",.0)
	hero.activate_at(base,.0)
	hero.first_person=true
	lens.queue_free()
	hero.camera.current=true
	game.hud.show()

func salt_light()->void:
	game.hud.hide()
	set_atmosphere(16.134,0)
	await landscape(79.37,192.01,155.4,-4.76,"basin")
	await landscape(77.27,198.07,-13.41,-11.47,"lee")
	await landscape(78.271,194.71,39.,-47.228,"sand_fan")
	await landscape(142.,139., -43.,-21.33,"ripple")
	await landscape(171.39,130.285,-41.21,6.87,"crooked")
	await landscape(165.049,153.429,13.,-14.77,"ochre")
	set_atmosphere(10.8,0)
	await landscape(158,87,155,3,"salt_road")
	await landscape(99,195,0,3,"red_sands")
	await landscape(115.05,187.06,24.85,-41.1,"crust")
	game.hud.show()

func cupola_views()->void:
	var tank:TankController=game.tank
	var cabin=game.hud.cupola
	var original:=tank.transform
	var camera_pose:=tank.cam_pivot.transform
	var stored:=[tank.yaw,tank.cam_yaw,tank.cam_pitch,tank.turret_yaw,tank.gun_pitch,
		GameData.gun_ammo,GameData.tank_sp,GameData.boost,tank.hull.lights[0].visible]
	var original_hud:Node=game.hud.instruments.get_parent()
	GameData.in_tank=true
	hero.hide()
	tank.camera.current=true
	tank.view=TankController.View.CUPOLA
	tank.camera.frame(.001)
	for frame in [
		["commander",195.826,-145.822,.03,-.073,10.38,0,0.],
		["landfall",-93.,-33.1,.516,-.143,16.274,0,15.3],
		["firing_step",179.5,-193.45,.0,-.027,17.174,1,.0],
		["monsoon",-124.,18.,.071,-.099,11.731,4,13.18],
		["return_stroke",-124.,18.,.071,-.099,11.731,4,13.18],
		["lamp_test",-163.3,80.64,4.681,-.087,20.146,0,4.78],
		["high_range",158.,87.,2.705,-.032,13.617,0,31.13],
		["approach_sight",179.5,-193.45,.0,-.027,11.637,0,.0]]:
		set_atmosphere(frame[5],frame[6])
		var name_id:String=frame[0]
		var wet:bool=frame[6]==4
		var alert:=name_id=="lamp_test"
		tank.position=Vector3(frame[1],world.height_at(frame[1],frame[2])+.039,frame[2])
		tank.yaw=frame[3]
		tank.rotation.y=tank.yaw
		tank.cam_yaw=tank.yaw
		tank.cam_pitch=frame[4]
		tank.turret_yaw=.0
		tank.turret.rotation.y=.0
		tank.speed=frame[7]
		tank.gear=1
		while tank.gear<tank.GEARS.size()-1 and tank.speed>tank.GEARS[tank.gear]:tank.gear+=1
		tank.revs=inverse_lerp(tank.GEARS[tank.gear-1],tank.GEARS[tank.gear],tank.speed)
		GameData.boost=7. if alert else (53. if tank.gear>3 else 87.)
		GameData.gun_ammo=0 if alert else stored[5]
		GameData.tank_sp=41 if alert else stored[6]
		tank.boost_locked=alert
		tank.zoom=.532 if name_id=="approach_sight" else .0
		tank.cd_main=.624 if name_id=="landfall" else .0
		tank.hull.set_lights(wet or alert)
		tank.camera.fov=tank.port_fov()
		tank.cam_pivot.position=tank.viewing_port()
		tank.cam_pivot.rotation=Vector3(tank.cam_pitch,tank.cam_yaw,0)
		await get_tree().physics_frame
		tank.lay_gun(3.)
		game.hud.step_hud(.25,"")
		cabin.set_process(false)
		cabin.clock=.697 if name_id=="monsoon" else (2.063 if wet else .0)
		cabin.wetness=float(wet)
		cabin.seconds=82.47
		cabin._update(.0)
		expect(game.hud.instruments.aboard and game.hud.instruments.get_parent()==cabin.atlas,"one live receiver")
		expect(cabin.blade.position.distance_to(Vector3(-.246,-.188,-.672))<.001,"wiper origin")
		await picture(name_id,12)
	tank.speed=.0
	tank.gear=1
	tank.revs=.0
	tank.cd_main=.0
	tank.zoom=.0
	tank.boost_locked=false
	tank.view=TankController.View.CHASE
	tank.camera.fov=57.
	tank.camera.frame(tank.cam_dist)
	tank.transform=original
	tank.cam_pivot.transform=camera_pose
	tank.yaw=stored[0]
	tank.cam_yaw=stored[1]
	tank.cam_pitch=stored[2]
	tank.turret_yaw=stored[3]
	tank.turret.rotation.y=stored[3]
	tank.gun_pitch=stored[4]
	tank.gun_pivot.rotation.x=stored[4]
	GameData.gun_ammo=stored[5]
	GameData.tank_sp=stored[6]
	GameData.boost=stored[7]
	tank.hull.set_lights(stored[8])
	GameData.in_tank=false
	hero.show()
	hero.camera.current=true
	game.hud.step_hud(.25,"")
	expect(game.hud.instruments.get_parent()==original_hud and not cabin.visible,"restore street instruments")
	expect(cabin.room.render_target_update_mode==SubViewport.UPDATE_DISABLED,"no cabin pass outside")
	await landscape(-124.,18.,6.,-8.,"ground_chart")

func shelter_views()->void:
	var office:Node3D=world.get_node("LadoTown/bounty")
	var inn:Node3D=world.get_node("LadoTown/inn")
	var garage:Node3D=world.get_node("LadoTown/garage")
	var depth:Texture2D=world.terrain_mat.get_shader_parameter("roof_depth")
	if not depth:
		expect(false,"shelter texture on terrain")
		return
	var roof:=depth.get_image()
	var wind:=world.AirEffects.WIND
	var resolution:=float(roof.get_width())/GameData.WORLD_SIZE
	var covered:=0
	var open:=0
	var missed:=0
	var locations:={}
	var windward:=Vector3(-wind.x,1.,-wind.y)
	for building:Node3D in [office,inn,garage,world.bakery,world.get_node("Bobu/clinic"),world.get_node("LadoTown/shop_tank")]:
		for x in range(-10,11):
			for z in range(-10,11):
				var p:=building.to_global(Vector3(x*.849,1.317,z*.846))
				var uv:=Vector2(p.x+p.y*wind.x,p.z+p.y*wind.y)+Vector2.ONE*GameData.HALF_WORLD
				var pixel:=Vector2i((uv*resolution).floor())
				var q:=(Vector2(pixel)+Vector2.ONE*.5)/resolution-uv
				p+=Vector3(q.x,.0,q.y)
				# Cast along the drop, including the upper faces of one-sided sheets.
				var query:=PhysicsRayQueryParameters3D.create(p+windward*31.,p+.423*windward,1)
				var hit:=world.get_world_3d().direct_space_state.intersect_ray(query)
				var actual:=not hit.is_empty()
				var shielded:=roof.get_pixelv(pixel).r>p.y+.423
				if actual:covered+=1
				else:open+=1
				if actual!=shielded:
					var part:String=hit.collider.get_parent().name if actual else "inflated"
					var site:=String(building.name)+"/"+part
					locations[site]=locations.get(site,0)+1
					missed+=1
					print("EXPOSURE ",site," ",building.to_local(p)," height=",snappedf(roof.get_pixelv(pixel).r-p.y,.01)," physics=",snappedf(hit.position.y-p.y,.01) if actual else -1.)
	if missed:print("ROOF DETAILS ",locations)
	print("ROOFS sheltered=",covered," open=",open," different=",missed)
	expect(covered>651 and open>521 and missed<.005*(covered+open),"oblique rain hits beams and roof pitches")
	game.hud.hide()
	set_atmosphere(11.481,4)
	await still(office,"paper_dry",Vector3(.267,.432,.782),Vector3(.047,2.247,-4.381))
	await still(inn,"loft_rain",Vector3(2.437,3.954,.23),Vector3(4.,4.619,-2.17))
	await still(garage,"roof_edge",Vector3(-1.361,.103,6.137),Vector3(.803,2.261,-2.91))
	await still(garage,"storm_door",Vector3(-1.317,.103,3.516),Vector3(.841,.172,9.641))
	await still(inn,"wet_beds",Vector3(1.59,.02,8.085),Vector3(2.637,.461,6.611))
	await still(inn,"wet_arrival",Vector3(3.24,0,10.),Vector3(-2.146,1.831,6.443))
	await landscape(-149.7,44,175.98,6.07,"gate_in_rain")
	set_atmosphere(19.347,4)
	await landscape(-150,90,-5.96,4.134,"after_storm")
	await still(garage,"under_cover",Vector3(-1.361,.103,6.137),Vector3(.803,2.261,-2.91))
	await still(inn,"dim_porch",Vector3(-5.864,0,13.515),Vector3(0,2.785,4.763))
	game.hud.show()

func swimming_views()->void:
	set_atmosphere(15.53,0)
	var lens:=Camera3D.new()
	add_child(lens)
	lens.near=.045
	lens.fov=43.
	lens.current=true
	game.hud.hide()
	hero.first_person=false
	hero.activate_at(Vector3(-120.,world.water_y-hero.swim.DRAFT-.05,-49.),.0,true)
	var lens_level:=Vector3(hero.position.x,world.water_y,hero.position.z)
	hero.anim_player.speed_scale=.0
	hero.anim_player.play("Idle_Loop",.0)
	hero.anim_player.seek(.0,true)
	expect(hero.swim.active,"deep water, free of bottom")
	for sample in [
		["scull",.21,.0,Vector3(1.491,.672,-1.634)],
		["streamline",.061,1.,Vector3(-1.618,1.941,-1.284)],
		["outsweep",.32,1.,Vector3(1.33,.671,-1.816)],
		["recovery",.532,1.,Vector3(.0,2.534,.071)],
		["scissors",.704,1.,Vector3(-1.827,.57,.721)]]:
		hero.swim.phase=sample[1]
		hero.swim.drive=sample[2]
		world.water.wake(hero.position,Vector3.FORWARD*(hero.swim.drive*2.131))
		lens.global_position=lens_level+sample[3]
		lens.look_at(lens_level+Vector3(0,.032,-.181))
		await picture(sample[0],14)
	lens.queue_free()
	hero.camera.current=true
	hero.cam_pitch=-.076
	game.hud.show()
	await picture("breakwater",18)
	hero.swim.phase=.061
	hero.cam_pitch=-.394
	hero.first_person=true
	await picture("surface_level",16)
	expect(hero.camera.global_position.y>world.water.surface_at(hero.camera.global_position)+.114,"eye above the small waves")
	hero.cam_pitch=-.053
	set_atmosphere(18.2,3)
	await picture("evening_crawl",16)
	set_atmosphere(11.23,0)
	hero.first_person=false
	hero.activate_at(Vector3(-120.,.0,-32.891),.0)
	expect(not hero.swim.active and hero.swim.depth>.48,"standing in the shallows")
	hero.anim_player.speed_scale=1.
	await picture("shallows",17)
	hero.first_person=true
	hero.activate_at(Vector3(-141.,world.water_y-hero.swim.DRAFT-.05,203.31),.0,true)
	hero.cam_pitch=.337
	await picture("sinkhole_north",15)
	hero.cam_yaw=PI
	hero.yaw=PI
	hero.model_root.rotation.y=PI
	await picture("sinkhole_south",15)
	hero.activate_at(Vector3(-120.,.0,-24.),.0)

func sump_photos()->void:
	var bank:MeshInstance3D=world.get_node("ExposedBeds")
	var layer:=bank.mesh.surface_get_arrays(0)
	var points:PackedVector3Array=layer[Mesh.ARRAY_VERTEX]
	var normals:PackedVector3Array=layer[Mesh.ARRAY_NORMAL]
	var down:=0
	var embedded:=0
	var gaps:=0
	var gap:=.0
	for i in points.size():
		var p:=points[i]
		var r:=GameData.COLLAPSE-Vector2(p.x,p.z)
		var toward:=Vector3(r.x,.0,r.y).normalized()
		if normals[i].dot(toward)<.0:down+=1
		var normal:=world.normal_at(p.x,p.z,.31)
		var relief:=(p.y-world.height_at(p.x,p.z))*normal.y
		if relief<-.014:embedded+=1
		if relief>.291:gaps+=1
		gap=maxf(gap,relief)
	print("BANK samples=",points.size()," reversed=",down," buried=",embedded," detached=",gaps," max relief=",gap)
	expect(down==0 and embedded<.001*points.size() and gaps==0,"erosion follows the collision triangles")
	var lens:=Camera3D.new()
	add_child(lens)
	lens.fov=58.
	lens.near=.048
	lens.current=true
	hero.hide()
	game.hud.hide()
	var origin:=world.city.pump.global_position-Vector3.UP*.562
	var space:=hero.get_world_3d().direct_space_state
	for index in range(-3,4):
		var heights:=[]
		for span in range(21):
			var p:=origin+Vector3(index*.438,.0,span*.61)
			var top:=space.intersect_ray(PhysicsRayQueryParameters3D.create(p+Vector3.UP*5.,p-Vector3.UP*14.,1))
			heights.append("%.2f"%(top.position.y-origin.y) if top else "n/a")
		print("WASHOUT ",index,"  "," ".join(heights))
	for view in [
		["sump_plan",Vector3(.0,19.,2.451),Vector3(.0,.0,2.26)],
		["groundwater",Vector3(.21,-7.151,-5.274),Vector3(.0,-3.,.911)],
		["access_road",Vector3(-.156,2.179,7.523),Vector3(.1,.618,2.619)],
		["upper_deck",Vector3(5.038,3.638,3.64),Vector3(-1.321,.116,2.181)],
		["earthworks",Vector3(-4.893,-2.142,-4.331),Vector3(.0,-4.154,-.142)],
		["overflow",Vector3(-3.316,-6.253,-.927),Vector3(1.942,-3.395,-9.325)],
		["mud_lines",Vector3(1.27,-6.996,-5.38),Vector3(8.617,-4.832,-4.132)],
		["crosscut",Vector3(-3.7,-5.178,-5.964),Vector3(-12.725,-4.46,-3.996)],
		["wet_stones",Vector3(3.382,-7.536,-2.46),Vector3(5.521,-7.123,2.42)],
		["split_main",Vector3(4.187,-5.235,-2.43),Vector3(8.447,-3.612,-.771)],
		["trunk_line",Vector3(-4.847,-4.998,-6.947),Vector3(-8.58,-3.952,-8.54)],
		["lagging_wall",Vector3(-2.182,-6.261,-2.763),Vector3(-4.582,-4.931,2.61)]]:
		lens.global_position=origin+view[1]
		lens.look_at(origin+view[2])
		await picture(view[0],16)
	set_atmosphere(21.346,0)
	lens.global_position=origin+Vector3(.716,-7.262,-4.328)
	lens.look_at(origin+Vector3(.0,-3.886,.0))
	await picture("night_shift",18)
	set_atmosphere(10.8,0)
	hero.show()
	game.hud.show()
	lens.queue_free()
	hero.first_person=true
	hero.camera.current=true
	await shore("high_bank",-136.781,212.474,6,-35,0,OUTFALL)

func ladder_photos()->void:
	var pump:=world.city.pump
	var climb:=hero.ladder
	climb.locate(pump,world.water_y)
	var lens:=Camera3D.new()
	add_child(lens)
	lens.fov=48.
	lens.near=.035
	lens.current=true
	hero.first_person=false
	hero.activate_at(climb.sample(.0),climb.yaw,true)
	hero.swim.reset(hero)
	climb.active=true
	climb.mount=1.
	hero.anim_player.speed_scale=.0
	var rail_top:=climb.sample(climb.height)
	var path:=hero.global_transform
	path.origin=climb.sample(.0)
	expect(not hero.test_move(path,rail_top-path.origin),"vertical ladder clearance")
	path.origin=rail_top
	expect(not hero.test_move(path,climb.sample(climb.height+climb.STEP_OVER)-rail_top),"deck step over")
	game.hud.hide()
	for view in [
		["ladder_base",.727,Vector3(1.041,1.051,-2.188),Vector3(.0,.844,.0)],
		["ladder_side",3.429,Vector3(2.085,1.322,-.717),Vector3(.0,.873,.147)],
		["ladder_top",6.261,Vector3(-.372,2.934,-.65),Vector3(.0,.811,.31)],
		["ladder_palm",3.126,Vector3(.069,1.687,.781),Vector3(.229,1.465,.422)],
		["contact",3.365,Vector3(.012,1.621,.812),Vector3(-.213,1.466,.446)],
		["rung_boot",6.541,Vector3(.763,.371,-.378),Vector3(.0,.275,.27)],
		["rail_hand",9.108,Vector3(.954,1.586,-.427),Vector3(.137,1.29,.26)],
		["ladder_out",9.61,Vector3(2.139,.765,-1.247),Vector3(.0,.782,.09)]]:
		climb.travel=view[1]
		hero.position=climb.sample(climb.travel)
		lens.global_position=hero.position+view[2]
		lens.look_at(hero.position+view[3])
		await picture(view[0],13)
	lens.queue_free()
	hero.camera.current=true
	game.hud.show()
	climb.travel=4.841
	hero.position=climb.sample(climb.travel)
	hero.cam_pitch=-.287
	await picture("rung_chase",16)
	hero.first_person=true
	hero.cam_pitch=.12
	await picture("rung_grip",16)
	hero.cam_pitch=-.381
	await picture("rung_interlock",16)
	hero.cam_pitch=-1.154
	await picture("rung_down",16)
	hero.anim_player.speed_scale=1.
	hero.activate_at(climb.sample(climb.height+climb.STEP_OVER),.0,true)
	hero.cam_pitch=-.451
	await picture("sump_view",15)

func vehicle_materials()->void:
	var lens:=Camera3D.new()
	add_child(lens)
	lens.near=.029
	lens.fov=47.
	lens.current=true
	var courier:Courier=game.bike
	var parked:=courier.global_transform
	var driver:TankController=game.tank
	hero.hide()
	game.hud.hide()
	set_atmosphere(13.141,0)
	courier.position.y=world.height_at(courier.position.x,courier.position.z)
	for sample in [
		["brass_cap",Vector3(1.824,1.374,.929),Vector3(.0,.594,.0)],
		["side_engine",Vector3(-.971,.464,-.574),Vector3(-.184,.427,-.124)],
		["saddlery",Vector3(-.958,1.151,.826),Vector3(-.177,.703,.418)],
		["saddlebag",Vector3(-.932,.839,.486),Vector3(-.28,.603,.756)],
		["hot_pipe",Vector3(.904,.211,.621),Vector3(.104,.226,.173)],
		["rim",Vector3(1.161,.31,-1.313),Vector3(.0,.374,-.713)],
		["fork_lens",Vector3(-.452,1.159,-1.375),Vector3(.0,.944,-.639)],
		["rear_tag",Vector3(.36,.63,1.657),Vector3(.0,.594,.96)],
		["luggage",Vector3(.694,1.235,1.391),Vector3(.0,.798,.741)],
		["dial",Vector3(.0,1.413,-.141),Vector3(.0,1.031,-.495)]]:
		lens.global_position=courier.to_global(sample[1])
		lens.look_at(courier.to_global(sample[2]))
		await picture(sample[0],26 if sample[0]=="brass_cap" else 14)
	var envmap:=world.get_node("VehicleReflection")
	if GameData.prefs.values.detail>=2:
		expect(envmap.active and envmap.front.get_layers()==6 and envmap.center.distance_to(courier.position)<1.1,"complete cubemap under garage canopy")
	expect(courier.dial.drums==0 and courier.dial.gear==0,"cold bike reads zero")
	# Static bench position. No movement or simulation while inspecting the print.
	var normal:=courier.bars.global_basis*Vector3(0.,sin(.991),cos(.991))
	var hub:=courier.bars.to_global(Vector3(.0,.187,.017))
	lens.global_position=hub+normal*.264
	lens.look_at(hub,courier.bars.global_basis*Vector3(.0,cos(.991),-sin(.991)))
	courier.speed=80./3.6
	courier.odometer=31829.1
	courier.gear=4
	courier.occupied=true
	courier.set_lamp(true)
	set_atmosphere(20.71,0)
	await picture("night_dial",24)
	lens.global_position=courier.to_global(Vector3(.76,1.116,-1.935))
	lens.look_at(courier.to_global(Vector3(.0,.896,-.598)))
	await picture("dipped_beam",16)
	expect(courier.dial.drums==3182 and courier.dial.gear==4 and courier.dial.beam,"rolling drums and headlamp switch")
	courier.speed=0.
	courier.odometer=0.
	courier.gear=1
	courier.occupied=false
	courier.set_lamp(false)
	set_atmosphere(16.014,4)
	for mat in courier.finishes.values():mat.set_shader_parameter("wetness",.82)
	lens.global_position=courier.to_global(Vector3(.673,.873,-.835))
	lens.look_at(courier.to_global(Vector3(.072,.749,-.353)))
	await picture("wet_engine",33)
	for mat in courier.finishes.values():mat.set_shader_parameter("wetness",.0)
	set_atmosphere(14.39,0)
	courier.position=Vector3(-123.572,world.height_at(-123.572,14.09),14.09)
	courier.rotation.y=-2.627
	lens.global_position=courier.to_global(Vector3(-1.975,1.531,.795))
	lens.look_at(courier.to_global(Vector3(.0,.679,-.144)))
	lens.fov=59.
	await picture("trail_bike",35)
	lens.global_position=courier.to_global(Vector3(1.234,.652,-1.636))
	lens.look_at(courier.to_global(Vector3(.0,.697,-.356)))
	await picture("pine_shade",17)
	courier.position=Vector3(-128.,world.height_at(-128.,6.),6.)
	courier.rotation.y=PI*.30
	courier._suspension(.631)
	lens.fov=60.
	lens.global_position=courier.to_global(Vector3(-1.883,1.439,.947))
	lens.look_at(courier.to_global(Vector3(.0,.836,-.127)))
	await picture("lake_chrome",31)
	lens.global_position=courier.to_global(Vector3(-1.237,.821,.473))
	lens.look_at(courier.to_global(Vector3(-.216,.512,.578)))
	lens.fov=47.
	await picture("muffler",17)
	lens.global_position=courier.to_global(Vector3(-1.883,1.439,.947))
	lens.look_at(courier.to_global(Vector3(.0,.836,-.127)))
	lens.fov=60.
	set_atmosphere(15.127,4)
	for mat in courier.finishes.values():mat.set_shader_parameter("wetness",.924)
	await picture("rain_chrome",29)
	if GameData.prefs.values.detail>=2:
		expect(envmap.active and envmap.front.get_layers()==6 and envmap.center.distance_to(courier.position)<1.1 and envmap.climate==4,"rebuild cubemap by the rainy shore")
	lens.fov=43.
	lens.global_position=courier.to_global(Vector3(-.698,1.267,-.231))
	lens.look_at(courier.to_global(Vector3(.0,.953,-.271)))
	await picture("raindrops",19)
	for mat in courier.finishes.values():mat.set_shader_parameter("wetness",.0)
	set_atmosphere(14.39,0)
	courier.global_transform=parked
	courier._suspension(.631)
	lens.fov=41.
	for sample in [
		["plate",Vector3(-3.97,1.166,-4.751),Vector3(-.3,1.352,-1.141)],
		["track_shoe",Vector3(-2.952,.495,-2.26),Vector3(-1.257,.672,-1.913)],
		["turret",Vector3(2.297,2.759,-2.678),Vector3(.339,2.038,-.415)]]:
		lens.global_position=driver.to_global(sample[1])
		lens.look_at(driver.to_global(sample[2]))
		await picture(sample[0],27)
	courier.home()
	lens.queue_free()
	game.hud.show()
	hero.first_person=true
	hero.camera.current=true

func _track_clearance(vehicle:TankController.Scout)->float:
	var tracks:=vehicle.tracks
	var max_gap:=.0
	var count:=0
	for i in tracks.wheels.instance_count:
		var hub:=tracks.wheels.get_instance_transform(i).origin
		var contact:=vehicle.to_global(hub-Vector3.UP*tracks.height)
		var gap:=absf(contact.y-world.support_height(contact))
		if gap>.039:
			var query:=PhysicsRayQueryParameters3D.create(contact+Vector3.UP*.737,contact-Vector3.UP*1.03,1)
			var hit:=world.get_world_3d().direct_space_state.intersect_ray(query)
			print("WHEEL ",i," at ",contact," ground ",world.height_at(contact.x,contact.z)," support ",str(hit.position) if hit else "none"," item ",str(hit.collider.get_path()) if hit else "-")
		max_gap=maxf(max_gap,gap)
		count+=1
	var tread_gap:=.0
	for i in tracks.links.instance_count:
		var shoe:=tracks.links.get_instance_transform(i)
		if shoe.basis.y.y<.977 or absf(shoe.origin.z)>tracks.run*.5:continue
		var contact:=vehicle.to_global(shoe*Vector3(0.,-.069,0.))
		tread_gap=maxf(tread_gap,absf(contact.y-world.support_height(contact)))
	print("ROAD CONTACT n=",count," hub error=",max_gap," pad=",tread_gap," height=",vehicle.position.y)
	return max_gap

func armor_views()->void:
	var lens:=Camera3D.new()
	add_child(lens)
	lens.near=.027
	lens.fov=46.
	lens.current=true
	var driver:TankController=game.tank
	var vehicle:=driver.hull
	hero.hide()
	game.hud.hide()
	set_atmosphere(14.39,0)
	var gap:=_track_clearance(vehicle)
	expect(gap<.039,"road wheels follow slope at spawn")
	for sample in [
		["salvager",Vector3(-5.74,2.054,-7.713),Vector3(.0,1.467,-.849)],
		["return_road",Vector3(5.23,2.404,6.1),Vector3(.0,1.384,.163)],
		["tailboard",Vector3(.175,1.074,5.068),Vector3(.0,1.229,2.385)],
		["louvres",Vector3(-1.87,3.31,3.19),Vector3(-.16,1.48,1.916)],
		["jerry",Vector3(2.843,2.426,2.684),Vector3(1.016,1.469,1.687)],
		["coils",Vector3(.813,2.938,-3.94),Vector3(.077,1.29,-2.19)],
		["driver_port",Vector3(-1.169,1.817,-3.523),Vector3(-.779,1.422,-2.144)],
		["headlamp",Vector3(-1.883,1.517,-3.542),Vector3(-1.251,1.234,-2.697)],
		["mantlet",Vector3(-1.904,2.98,-3.532),Vector3(-.119,2.143,-1.767)],
		["optics",Vector3(-1.438,2.814,-2.371),Vector3(-.597,2.362,-1.527)],
		["grenades",Vector3(-2.139,2.688,-1.937),Vector3(-1.243,2.158,-.909)],
		["cupola_lid",Vector3(-1.415,3.775,.626),Vector3(-.346,2.598,-.317)],
		["welds",Vector3(-2.723,1.945,.751),Vector3(-1.166,1.966,-.241)],
		["catches",Vector3(-2.895,1.501,-1.226),Vector3(-1.58,1.303,-1.244)],
		["rollers",Vector3(2.451,.449,.697),Vector3(1.499,.417,.083)],
		["shoe",Vector3(2.321,.277,-3.44),Vector3(1.424,.446,-2.272)],
		["stowage",Vector3(-1.716,2.511,2.882),Vector3(.0,2.148,1.12)],
		["periscope",Vector3(-.87,2.814,-1.016),Vector3(-.566,2.679,-.543)]]:
		var frame:Node3D=vehicle
		if sample[0] in ["salvager","return_road"]:frame=driver
		lens.global_position=frame.to_global(sample[1])
		lens.look_at(frame.to_global(sample[2]))
		await picture(sample[0],31 if sample[0]=="salvager" else 14)
	for spec in [["gale",16.191,3,.0,.563],["downpour",15.516,4,.91,.192],["rush_hour",18.48,1,.0,.171]]:
		set_atmosphere(spec[1],spec[2])
		vehicle.set_lights(spec[0]!="gale")
		for mat in vehicle.materials.values():
			mat.set_shader_parameter("wetness",spec[3])
			mat.set_shader_parameter("road_dirt",spec[4])
		lens.global_position=driver.to_global(Vector3(-4.815,1.442,-5.514))
		lens.look_at(driver.to_global(Vector3(-.564,1.365,-1.025)))
		await picture(spec[0],28)
	for mat in vehicle.materials.values():
		mat.set_shader_parameter("wetness",.0)
		mat.set_shader_parameter("road_dirt",.0)
	vehicle.set_lights(false)
	set_atmosphere(14.39,0)
	lens.queue_free()
	game.hud.show()
	hero.first_person=true
	hero.camera.current=true

func suspension_views()->void:
	var lens:=Camera3D.new()
	add_child(lens)
	lens.near=.039
	lens.fov=39.
	lens.current=true
	var tank:TankController=game.tank
	var saved:=tank.transform
	hero.hide()
	game.hud.hide()
	set_atmosphere(13.237,0)
	var collider:=tank.get_child(0) as CollisionShape3D
	var blocked:=Vector3(90.,world.height_at(90.,-7.)+.06,-7.)
	tank.rotation.y=2.4
	expect(not Journey._landing(tank,collider,blocked,.16).is_finite(),"battery wall blocks the parking space")
	var probe:=PhysicsShapeQueryParameters3D.new()
	probe.collision_mask=tank.collision_mask
	probe.shape=collider.shape
	probe.motion=Vector3.DOWN*2.74
	probe.margin=.002
	for site in [
		["camber",-125.,22.,-.72,Vector3(-4.44,.743,-5.41)],
		["turnout",-137.,30.,.7,Vector3(-6.18,.962,.32)],
		["gully",-142.,36.,-.362,Vector3(5.47,.961,.08)],
		["asphalt",-149.62,59.,.0,Vector3(-4.97,.526,-2.405)],
		["shoulder",161.,17.,-1.2,Vector3(5.141,.874,-3.241)],
		["embankment",-121.,10.,.59,Vector3(-5.121,.782,-1.147)],
		["sidecut",87.,-19.,-1.24,Vector3(4.187,.518,-.681)]]:
		# A stationary shape sweep locates the bottom of the full collision
		# hull even when the uphill end meets the road before the centre.
		tank.rotation.y=site[3]
		var above:=Vector3(site[1],world.height_at(site[1],site[2])+1.376,site[2])
		probe.transform=Transform3D(tank.basis,above)*collider.transform
		var floor_hit:=world.get_world_3d().direct_space_state.cast_motion(probe)
		expect(floor_hit.size()==2 and floor_hit[0]<1.,"support under "+site[0])
		if floor_hit.size()!=2 or floor_hit[0]>=1.:continue
		tank.position=above+probe.motion*floor_hit[0]
		var reachable:=Journey._landing(tank,collider,tank.position,.16).is_finite()
		if not reachable:
			probe.transform=Transform3D(tank.basis,tank.position+Vector3.UP*.16)*collider.transform
			for hit in world.get_world_3d().direct_space_state.intersect_shape(probe):
				print("BLOCKED ",site[0]," by ",hit.collider.get_path())
		expect(reachable,"parkable at "+site[0])
		tank.park_tracks()
		var eye:=tank.to_global(site[4])
		eye.y=maxf(eye.y,world.height_at(eye.x,eye.z)+.179)
		lens.global_position=eye
		lens.look_at(tank.hull.to_global(Vector3(.0,.924,.0)))
		await picture(site[0],21)
		var error:=_track_clearance(tank.hull)
		if error>.046:
			lens.global_position=tank.to_global(Vector3(-6.941,6.411,7.092))
			lens.look_at(tank.position)
			await picture(site[0]+"_overview",17)
			print("SUSPENSION ",site[0]," measured ",tank.hull.tracks.contact," lift ",tank.hull.tracks.lift)
		expect(error<.046,"contact at "+site[0])
	tank.transform=saved
	tank.park_tracks()
	lens.queue_free()
	game.hud.show()
	hero.first_person=true
	hero.camera.current=true

func tailpipe_views()->void:
	var lens:=Camera3D.new()
	add_child(lens)
	lens.near=.041
	lens.fov=47.
	lens.current=true
	hero.hide()
	game.hud.hide()
	var tank:TankController=game.tank
	var vehicle:=tank.hull
	var engine:=tank.exhaust
	var bike:Courier=game.bike
	var motor:=bike.exhaust
	set_atmosphere(11.21,0)
	lens.global_position=vehicle.to_global(Vector3(-2.847,1.371,5.49))
	lens.look_at(vehicle.to_global(Vector3(-.07,1.117,2.361)))
	# Static materials and emitter states. Neither machine is driven here.
	engine.heat=.0
	engine.step(.014,true,.124,.097)
	await picture("cold_diesel",31)
	expect(engine.running and engine.outlets.all(func(o):return o.emitting and not o.local_coords),"plumes in world space")
	engine.heat=1.
	engine.step(.577,true,0.,.0)
	await picture("warm_diesel",24)
	engine.step(.637,true,.937,.965)
	vehicle.brakes(true)
	await picture("brake_lamps",27)
	engine.step(1.,false,.0,.0)
	expect(engine.running,"idle before cutoff")
	engine.step(5.,false,.0,.0)
	expect(not engine.running and engine.outlets.all(func(o):return not o.emitting),"diesel shutdown")
	vehicle.brakes(false)
	await picture("clear_tail",29)
	lens.global_position=bike.to_global(Vector3(-1.366,.758,2.213))
	lens.look_at(bike.to_global(Vector3(-.21,.459,.977)))
	motor.heat=.0
	motor.step(.062,true,.132,.109)
	await picture("starter",31)
	lens.global_position=bike.to_global(Vector3(2.163,.841,1.491))
	lens.look_at(bike.to_global(Vector3(.115,.596,.371)))
	await picture("side_flow",19)
	lens.global_position=bike.to_global(Vector3(-1.366,.758,2.213))
	lens.look_at(bike.to_global(Vector3(-.21,.459,.977)))
	set_atmosphere(11.21,4)
	motor.step(.079,true,.713,.647)
	await picture("condensation",26)
	motor.step(.112,false,0.,0.)
	expect(not motor.running and motor.outlets.all(func(o):return not o.emitting),"motorcycle ignition off")
	await picture("engine_off",25)
	set_atmosphere(14.39,0)
	lens.queue_free()
	game.hud.show()
	hero.first_person=true
	hero.camera.current=true

func weather_views()->void:
	var inn:Node3D=world.get_node("LadoTown/inn")
	var garage:Node3D=world.get_node("LadoTown/garage")
	game.hud.hide()
	set_atmosphere(10.72,4)
	await landscape(179.,72.,56.49,-4.132,"steppe_shower")
	await landscape(-270.,11.,81.,-13.,"downpour")
	await still(garage,"windward",Vector3(-2.361,.103,8.137),Vector3(.803,2.261,-2.91))
	await still(garage,"leeward",Vector3(-1.317,.103,3.516),Vector3(.841,.172,9.641))
	set_atmosphere(21.79,4)
	await still(inn,"night_rain",Vector3(-5.864,0,13.515),Vector3(0,2.785,4.763))
	set_atmosphere(13.37,3)
	await landscape(179.,72.,56.49,-4.132,"squall_line")
	await landscape(99.,195.,.0,-6.431,"dry_gusts")
	for emitter:GPUParticles3D in [world.air.rain,world.air.dust]:
		var cover:Texture2D=emitter.draw_pass_1.material.get_shader_parameter("roof_depth")
		expect(cover==world.terrain_mat.get_shader_parameter("roof_depth"),"shared roof projection for "+emitter.name)
		expect(emitter.process_material.get_shader_parameter("bed_height")==world.water.mats[0].get_shader_parameter("bed_height"),"shared surface profile for "+emitter.name)
		expect(emitter.preprocess<.09 and not emitter.local_coords,"no settling time or camera lock")
	expect(world.air.observer.length()<.085,"no apparent motion after a cut")
	expect(world.air.dust.position.distance_to(hero.camera.global_position)<.017,"dust centred for desert still")
	await landscape(-150.,90.,-5.96,4.134,"dust_front")
	await still(garage,"dust_shade",Vector3(-1.317,.103,3.516),Vector3(.841,.172,9.641))
	game.hud.show()

func summit_views()->void:
	game.hud.hide()
	for shot in [
		[13.37,0,99.,195.,0.,2.14,"timber_line"],
		[10.23,0,-4.43,-5.67,-4.12,13.82,"sunlit_crest"],
		[13.37,3,99.,195.,0.,2.14,"sand_curtain"],
		[10.23,3,-4.43,-5.67,-4.12,13.82,"ochre_crest"],
		[11.29,4,-4.43,-5.67,-4.12,13.82,"cold_front"],
		[11.29,2,-4.43,-5.67,-4.12,13.82,"low_cloud"],
		[10.45,4,-120.,-120.,185.,-3.,"headwind"],
		[10.45,0,-120.,-120.,185.,-3.,"cirrus"],
		[22.52,0,-120.,-120.,185.,-3.,"distant_lights"],
		[17.437,1,-120.,-120.,185.,-3.,"into_dusk"],
		[14.39,3,-256.,52.23,153.,6.5,"hazy_bay"]]:
		set_atmosphere(shot[0],shot[1])
		await landscape(shot[2],shot[3],shot[4],shot[5],shot[6])
	game.hud.show()

func spray_views()->void:
	var lens:=Camera3D.new()
	add_child(lens)
	lens.near=.042
	lens.fov=54.
	lens.current=true
	game.hud.hide()
	hero.hide()
	var gate:=world.north.sluice
	var prior:=gate.powered
	var lifted:=gate.opening
	var spring:=world.springs
	var wet:=spring.tap_water.visible
	spring.tap_water.show()
	set_atmosphere(12.336,0)
	for info in [
		["leak",gate,Vector3(-1.642,3.765,10.663),Vector3(.0,2.466,.023)],
		["header_flow",gate,Vector3(3.252,2.145,4.088),Vector3(1.07,1.621,2.284)],
		["plunge",gate,Vector3(.313,.754,6.825),Vector3(.367,1.427,2.876)],
		["fountain_head",spring.tap_water,Vector3(.214,.901,1.742),Vector3(-.087,.617,.74)],
		["arc_fall",world.city,Vector3(22.913,-4.452,.127),Vector3(27.83,-4.524,-3.224)],
		["pipe_lip",world.city,Vector3(28.83,-2.497,-3.237),Vector3(27.83,-2.631,-5.258)],
		["aeration",world.city,Vector3(28.946,-7.247,-1.294),Vector3(27.83,-7.561,-2.01)],
		["water_veil",world.city,Vector3(27.617,-7.443,1.719),Vector3(27.83,-5.772,-3.09)],
		["noon_spill",world.city,Vector3(30.2,-1.274,.43),Vector3(27.83,-6.716,-2.183)],
		["street_drizzle",world.city,Vector3(24.12,-7.16,.435),Vector3(27.83,-6.317,-2.189)]]:
		if info[0]=="header_flow":
			gate.powered=true
			gate.opening=1.
			gate._set_flow()
		if info[0]=="street_drizzle":set_atmosphere(19.211,4)
		var frame:Node3D=info[1]
		lens.global_position=frame.to_global(info[2])
		lens.look_at(frame.to_global(info[3]))
		await picture(info[0],18)
	gate.powered=prior
	gate.opening=lifted
	gate._set_flow()
	spring.tap_water.visible=wet
	hero.show()
	hero.camera.current=true
	game.hud.show()
	lens.queue_free()

func lens_views()->void:
	var inn:Node3D=world.get_node("LadoTown/inn")
	var garage:Node3D=world.get_node("LadoTown/garage")
	var office:Node3D=world.get_node("LadoTown/bounty")
	var store:Node3D=world.city.store
	var tank:TankController=game.tank
	var near_plane:=SphereShape3D.new()
	near_plane.radius=.083
	var probe:=PhysicsShapeQueryParameters3D.new()
	probe.shape=near_plane
	probe.collision_mask=hero.collision_mask
	var space:=world.get_world_3d().direct_space_state
	var side:=hero.shoulder
	var samples:=0
	var clipped:=0
	var through:=0
	var retracted:=0
	var sites:={}
	hero.first_person=false
	for site in [
		["door_reveal",office,Vector3(.122,.452,3.867),5],
		["fuel_aisle",garage,Vector3(-4.548,.07,-2.311),2],
		["brick_corner",inn,Vector3(2.437,3.954,.23),13],
		["retreat",garage,Vector3(-3.525,.086,-.51),9],
		["driver_exit",tank,Vector3(2.85,.0,.0),0],
		["loading_dock",store,Vector3(10.824,.056,-21.581),3],
		["room_cross",inn,Vector3(-1.6,.0,.76),6],
		["doorway",office,Vector3(.267,.432,.782),11],
		["shoulder_guard",garage,Vector3(-1.317,.103,3.516),7]]:
		var frame:Node3D=site[1]
		var at:=frame.to_global(site[2])
		for j in 24:
			var heading:=frame.global_rotation.y+TAU*float(j%12)/12.
			hero.shoulder=1 if j<12 else -1
			hero.shoulder_blend=hero.shoulder
			hero.activate_at(at,heading,true)
			hero.cam_pitch=[-.083,-.394,.168][j%3]
			hero._camera(.25,Vector3(cos(heading),0.,-sin(heading)))
			await get_tree().physics_frame
			await get_tree().physics_frame
			var origin:=hero.position+Vector3.UP*1.632
			var lens:=hero.camera.global_position
			var ray:=PhysicsRayQueryParameters3D.create(origin,lens,probe.collision_mask)
			probe.transform=Transform3D(Basis.IDENTITY,lens)
			var touching:=not space.intersect_shape(probe,1).is_empty()
			var sight:=space.intersect_ray(ray)
			if touching or sight:
				if not sites.has(site[0]):sites[site[0]]=[]
				sites[site[0]].append(j)
			if touching:clipped+=1
			if sight:through+=1
			if lens.distance_to(origin)<1.218:retracted+=1
			samples+=1
			if j==site[3]:await picture(site[0],14)
	print("LENS CHECK ",samples," clipped=",clipped," blocked=",through," close=",retracted," ",sites)
	expect(retracted>12,"sample tight rooms and doorways")
	expect(clipped==0 and through==0,"no wall or bodywork between the lens and the operator")
	hero.shoulder=side
	hero.shoulder_blend=side
	hero.first_person=true
	hero.set_close_view(true)

func water_contacts()->void:
	var water:=world.water
	var graze:=0
	var largest:=.0
	var datum:=water.height
	for weather in [0,2,3,4]:
		set_atmosphere(13.916,weather)
		for k in 30:
			var start:=Vector3(-301.+k*.417,datum+.031,1.371*k+19.73)
			var finish:=start+Vector3(.0,.0,19.39)
			if start.y<=water.surface_at(start):continue
			var hit:Dictionary=game.combat.trace(start,finish,true)
			if hit.get("water",false):
				graze+=1
				largest=maxf(largest,absf(hit.position.y-water.surface_at(hit.position)))
	print("CRESTS hits=",graze," height error=",largest)
	expect(largest<.001,"grazing hit lands on the displaced surface")
	expect(graze>25,"horizontal rays can clip a crest above the datum")
	var lens:=Camera3D.new()
	add_child(lens)
	lens.near=.051
	lens.fov=63.
	lens.current=true
	game.hud.hide()
	hero.hide()
	for shot in [["trough",4,Vector3(-294.,1.462,20.),Vector3(-268.,2.148,14.)],
			["swells",0,Vector3(-274.,1.273,25.83),Vector3(-285.,1.619,32.151)],
			["sea_haze",3,Vector3(-269.,1.738,6.),Vector3(-283.,1.367,22.45)],
			["wavelet",0,Vector3(-114.476,1.151,-95.381),Vector3(-101.,1.6,-119.)]]:
		set_atmosphere(11.641,shot[1])
		lens.position=shot[2]
		lens.look_at(shot[3])
		await picture(shot[0],16)
	lens.position=Vector3(-263.571,1.792,48.682)
	lens.look_at(Vector3(-267.368,.744,44.261))
	set_atmosphere(16.793,0)
	await picture("backwash",19)
	var tide_start:=water.swell_time
	await picture("draining",7)
	var bank:=world.terrain_mat
	expect(water.swell_time>tide_start and is_equal_approx(bank.get_shader_parameter("swell_time"),water.swell_time),"bank film uses the water clock")
	expect(bank.get_shader_parameter("spectrum")==water.sea and bank.get_shader_parameter("pond_modes")==water.reservoir.slice(0,3),"swash follows reservoir and sea spectra")
	lens.position=Vector3(-270.832,1.583,10.86)
	lens.look_at(Vector3(-269.243,.638,2.548))
	await picture("tide_mark",18)
	var port:=world.city.port
	set_atmosphere(17.28,1)
	for view in [
		["embarkation",Vector3(4.388,-4.945,-79.367),Vector3(5.1,-5.893,-83.869)],
		["brass_pin",Vector3(3.088,-5.945,-80.863),Vector3(3.786,-6.218,-81.409)],
		["ramp_rollers",Vector3(7.795,-5.412,-81.853),Vector3(4.964,-5.973,-83.13)]]:
		lens.position=port.to_global(view[1])
		lens.look_at(port.to_global(view[2]))
		await picture(view[0],24)
	lens.queue_free()
	hero.show()
	hero.camera.current=true
	game.hud.show()

func glint_views()->void:
	var lens:=Camera3D.new()
	add_child(lens)
	lens.near=.053
	lens.fov=52.
	lens.make_current()
	game.hud.hide()
	hero.hide()
	var light_box:=world.soundings
	var live:=GameData.flags.has("soundings")
	var buoy:=light_box.floats[6]
	var point:=buoy.global_position
	for entry in [["sun_track",17.713,1],["cross_sea",17.771,0],["rain_track",16.817,4]]:
		set_atmosphere(entry[1],entry[2])
		lens.position=Vector3(-288.39,4.674,94.374)
		var sun:=world.sun_node.global_basis.z
		lens.look_at(lens.position+Vector3(sun.x,-.192,sun.z))
		await picture(entry[0],22)
		expect(world.water.mirror.render_target_update_mode!=SubViewport.UPDATE_DISABLED,"open-water mirror "+entry[0])
		var image:=get_viewport().get_texture().get_image()
		image.resize(200,112,Image.INTERPOLATE_BILINEAR)
		var core:=.0
		var flank:=.0
		var highlights:=0
		for y in range(51,107):
			for x in range(80,120):
				var l:=image.get_pixel(x,y).get_luminance()
				core+=l
				if l>.863:highlights+=1
				flank+=.5*(image.get_pixel(x-72,y).get_luminance()+image.get_pixel(x+72,y).get_luminance())
		print("GLINT ",entry[0]," centre=",core/2240.," margins=",flank/2240.," bright=",highlights)
	set_atmosphere(21.084,0)
	lens.position=Vector3(point.x-5.71,1.586,point.z-3.61)
	lens.look_at(point+Vector3.UP*.396)
	GameData.flags.erase("soundings")
	await picture("dark_marker",19)
	expect(not light_box.spills[6].visible,"indicator and spill off together")
	GameData.flags.soundings=true
	for i in 58:await get_tree().physics_frame
	light_box.period=.117
	light_box._indicate(.0)
	expect(light_box.spills[6].light_energy>3.9 and light_box.spills[7].light_energy<.19,"red flash belongs to the correct bank")
	expect(light_box.spills[6].get_parent()==buoy and buoy.to_local(light_box.spills[6].global_position).distance_to(Vector3.UP*1.4825)<.0001,"light follows the spar")
	await picture("channel_flash",2)
	if not live:GameData.flags.erase("soundings")
	lens.queue_free()
	hero.show()
	hero.camera.current=true
	game.hud.show()

func coastal_station()->void:
	var place:=world.soundings
	var camera:=Camera3D.new()
	camera.near=.044
	camera.fov=61.
	camera.current=true
	add_child(camera)
	var was_live:=GameData.flags.has("soundings")
	game.hud.hide()
	hero.hide()
	var ladder:=place.ladder
	var gradient:=place.global_position.y-world.water_y
	var path:=0
	for j in 15:
		var at:=ladder.to_global(Vector3(.0,1.454,.827+j*.459))
		var floor_hit:=place.get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(at,at-Vector3.UP*1.61,1))
		if floor_hit and absf(floor_hit.position.y-place.global_position.y)<.067:path+=1
	expect(path==15 and is_equal_approx(gradient,.306*12.),"continuous landing and clear threshold")
	var check:=PhysicsShapeQueryParameters3D.new()
	check.shape=SphereShape3D.new()
	check.shape.radius=1.096
	check.collision_mask=1
	var obstructions:=0
	for buoy in place.floats:
		var mark:=buoy.global_position
		check.exclude=[buoy.get_rid()]
		check.transform.origin=mark
		var hits:=place.get_world_3d().direct_space_state.intersect_shape(check,1)
		if not hits.is_empty() or world.height_at(mark.x,mark.z)>=world.water_y-1.323:
			print("BLOCKED MARK ",mark," ",hits)
			obstructions+=1
	expect(obstructions==0 and place.floats.size()==13,"moored buoys clear the seabed, ferry and wreck")
	var cabin:=place.get_node("sea_room").get_child(0) as MeshInstance3D
	var mapped_prints:=0
	for i in cabin.mesh.get_surface_count():
		if cabin.mesh.surface_get_material(i).resource_name not in ["echo","print"]:continue
		var coords:PackedVector2Array=cabin.mesh.surface_get_arrays(i)[Mesh.ARRAY_TEX_UV]
		var area:=Rect2(coords[0],Vector2.ZERO)
		for v in coords:area=area.expand(v)
		if area.get_area()>.316:mapped_prints+=1
	expect(mapped_prints==2,"scope and chart both have primary UV coordinates")
	GameData.flags.erase("soundings")
	for sample in [
		["offshore",11.61,0,Vector3(-9.411,11.863,-51.442),Vector3(-1.,3.09,-.28)],
		["hull_side",12.71,0,Vector3(-10.646,-3.319,-13.661),Vector3(-4.,.026,-3.638)],
		["sea_gate",11.626,0,Vector3(-4.678,1.62,-4.847),Vector3(-4.386,1.531,.407)],
		["deck_davit",15.438,0,Vector3(4.187,1.635,.467),Vector3(7.19,1.381,3.677)],
		["pilot_room",10.863,0,Vector3(-4.77,1.63,.536),Vector3(-1.032,1.124,3.817)],
		["plotting",10.337,0,Vector3(-.765,1.664,2.72),Vector3(.66,.757,4.027)],
		["standby",12.615,0,Vector3(-1.527,1.656,2.511),Vector3(-2.341,1.32,3.611)],
		["radiogram",18.875,0,Vector3(-2.206,1.554,2.867),Vector3(-2.194,1.454,3.721)],
		["storm_watch",15.638,4,Vector3(.087,1.493,3.569),Vector3(-1.026,1.778,-.91)],
		["reflector",12.02,0,Vector3(5.066,7.22,-8.455),Vector3(-1.6,9.611,2.347)],
		["wind_cups",15.72,0,Vector3(-6.781,10.16,5.788),Vector3(-5.371,10.11,4.331)],
		["tidal_lights",19.983,0,Vector3(-24.415,-.016,-20.823),Vector3(.0,2.758,.0)]]:
		if sample[0]=="radiogram":GameData.flags.soundings=true
		set_atmosphere(sample[1],sample[2])
		camera.position=place.to_global(sample[3])
		camera.look_at(place.to_global(sample[4]))
		await picture(sample[0],16)
	var float_at:=place.floats[5].global_position
	camera.position=float_at+Vector3(-3.426,1.226,-.373)
	camera.look_at(float_at+Vector3(.0,.731,.0))
	set_atmosphere(17.553,0)
	await picture("spar",16)
	game.hud.show()
	game.hud.root.hide()
	var chart=game.hud.field_map
	chart.open_at(Vector2(-121.,18.92),.32,Vector2(-126.,21.))
	chart.cursor=GameData.POI.keys().find("soundings")
	var path_to:PackedVector2Array=chart.route_between(chart.player,GameData.POI.soundings.pos)
	expect(path_to.has(GameData.roads[4][-1]) and path_to.size()>=7,"port and swimming leg to the ladder")
	var old_route:PackedVector2Array=chart.route
	chart.route=path_to
	chart.queue_redraw()
	await picture("soundings_map",7)
	chart.route=old_route
	chart.hide()
	game.hud.root.show()
	if not was_live:GameData.flags.erase("soundings")
	camera.queue_free()
	hero.show()
	hero.camera.current=true
	game.hud.show()

func margins()->void:
	# Inspect the braking envelope at fixed distances. No vehicle, input
	# event or physics step is used to obtain the samples.
	var point:=Vector3(-115.,0.,-18.)
	var direction:=Vector3.FORWARD
	var low:=.0
	var high:=45.
	for i in 17:
		var t:=(low+high)*.5
		var test:=point+direction*t
		if world.height_at(test.x,test.z)>=world.water_y-.1:low=t
		else:high=t
	var bank:=point+direction*low
	var misses:=0
	var worst:=.0
	for brake in [11.4,15.72,21.82]:
		var last:=.0
		for i in range(1,117):
			var span:=i*.134
			var at:Vector3=bank-direction*span
			at.y=world.height_at(at.x,at.z)+.033
			var speed:=world.safe_speed(at,direction,33.,brake,1./60.)
			var margin:float=span-(speed*speed/(2.*brake)+speed/60.)
			if speed+.001<last or margin<minf(span,.295):misses+=1
			if span>.46:worst=maxf(worst,absf(margin-.357))
			last=speed
	print("COAST 348 samples misses=",misses," worst error=",worst)
	expect(misses==0 and worst<.032,"controlled approach to the lake")
	var jetty:=Vector3(-269.,2.137,34.2)
	var deck:=world.safe_speed(jetty,Vector3.LEFT,21.,15.72,1./60.)
	var off:=world.safe_speed(jetty+Vector3.RIGHT*.423,Vector3.FORWARD,21.,15.72,1./60.)
	print("DECK same speed request, longitudinal=",deck," transverse=",off)
	expect(deck>20.96 and off<11.42 and off>5.421,"drive across the pier, stop at its side")
	for a in 4:
		var outward:=Vector3.RIGHT.rotated(Vector3.UP,a*PI*.5).round()
		var along:=outward.cross(Vector3.UP)
		var rim:=outward*(GameData.TRAVEL_LIMIT+.073)
		expect(WorldBuilder.shore_motion(rim,outward+along)==along and WorldBuilder.shore_motion(rim,-outward)==-outward,"edge tangent and recovery")
		var spot:=outward*(GameData.TRAVEL_LIMIT-4.)
		spot.y=world.height_at(spot.x,spot.z)
		if spot.y>world.water_y:
			expect(world.safe_speed(spot,outward,24.,15.,1./60.)<11. and world.safe_speed(spot,-outward,24.,15.,1./60.)>23.6,"edge braking in one direction")
	await landscape(289.,-176.,88.,-4.,"quarry_perimeter")
	await landscape(42.,-299.53,184.,-8.,"north_perimeter")
	await landscape(159.,287.,321.,-3.,"dune_perimeter")
	await landscape(-238.,-70.,91.,-12.,"sea_overlook")
	await landscape(-170.,-252.,91.,-7.,"northern_vale")
	await landscape(235.,235.,270.,-1.,"last_dune")

func salt_clearance()->void:
	var crossfall:=.0
	var pitch:=.0
	var walked:=.0
	var blocked:=0
	var clearance:=PhysicsShapeQueryParameters3D.new()
	clearance.shape=BoxShape3D.new()
	clearance.shape.size=Vector3(3.597,2.964,5.423)
	clearance.collision_mask=1
	for i in range(1,GameData.salt_track.size()):
		var start:=GameData.salt_track[i-1]
		var end:=GameData.salt_track[i]
		var direction:=start.direction_to(end)
		var left:=direction.orthogonal()*1.68
		for j in ceili(start.distance_to(end)*2.):
			var p:=start+direction*(.5*j)
			var h:=world.height_at(p.x,p.y)
			var near:=world.height_at(p.x+left.x,p.y+left.y)
			var far:=world.height_at(p.x-left.x,p.y-left.y)
			crossfall=maxf(crossfall,absf(near-far)/3.36)
			pitch=maxf(pitch,absf(world.height_at(p.x+direction.x,p.y+direction.y)-h))
			if walked+.5*j<118.:
				var front:=p+2.68*direction
				var back:=p-2.68*direction
				var dy:=(world.height_at(front.x,front.y)-world.height_at(back.x,back.y))/5.36
				var facing:=Basis.looking_at(Vector3(direction.x,dy,direction.y))
				clearance.transform=Transform3D(facing,Vector3(p.x,maxf(h,maxf(near,far))+1.871,p.y))
				var colliders:=world.get_world_3d().direct_space_state.intersect_shape(clearance,1)
				if colliders:
					if blocked<10:print("HAUL OBSTRUCTION ",p," ",colliders[0].collider.get_path())
					blocked+=1
		walked+=start.distance_to(end)
	print("SALT TRACK pitch ",pitch," crossfall ",crossfall," blocked ",blocked)
	expect(pitch<.32 and crossfall<.143 and blocked==0,"unobstructed sand-track envelope from salt pan")

func salt_track()->void:
	var camera:=Camera3D.new()
	camera.near=.044
	camera.fov=61.
	camera.current=true
	add_child(camera)
	game.hud.hide()
	hero.hide()
	salt_clearance()
	var park:=world.sunworks
	var connected:=GameData.flags.has("solar")
	GameData.flags.erase("solar")
	for road_view in [[Vector2(142.,191.47),Vector2(154.391,204.)],[Vector2(176.3,215.31),Vector2(188.74,219.73)],
			[Vector2(191.567,226.91),Vector2(199.182,235.83)],[Vector2(200.869,235.864),Vector2(217.592,239.835)]]:
		var start:Vector2=road_view[0]
		var end:Vector2=road_view[1]
		camera.position=Vector3(start.x,world.height_at(start.x,start.y)+1.746,start.y)
		camera.look_at(Vector3(end.x,world.height_at(end.x,end.y)+1.317,end.y))
		await picture("haul_%d"%int(start.x),11)
	GameData.flags.solar=true
	for sample in [["storm_beacons",13.541,3,Vector2(153.311,203.515),Vector2(160.42,208.16)],
			["way_home",20.326,0,Vector2(207.083,237.64),Vector2(186.42,230.44)],
			["west_gate",9.574,0,Vector2(152.146,206.882),Vector2(157.16,211.821)],
			["winding",11.638,0,Vector2(206.311,243.184),Vector2(209.125,244.713)]]:
		set_atmosphere(sample[1],sample[2])
		var at:Vector2=sample[3]
		var target:Vector2=sample[4]
		camera.position=Vector3(at.x,world.height_at(at.x,at.y)+1.724,at.y)
		camera.look_at(Vector3(target.x,world.height_at(target.x,target.y)+1.138,target.y))
		await picture(sample[0],14)
		if sample[0] in ["storm_beacons","way_home"]:
			expect(park.hoods.size()==9 and park.hoods[3].visible and park.hoods[3].light_energy>18.,"emergency lighting in low visibility")
		else:expect(not park.hoods[3].visible,"release lights on sunny days")
	if not connected:GameData.flags.erase("solar")
	hero.camera.current=true
	hero.show()
	game.hud.show()
	camera.queue_free()

func solar_views()->void:
	var park:=world.sunworks
	var camera:=Camera3D.new()
	camera.near=.044
	camera.fov=61.
	camera.current=true
	add_child(camera)
	var was_on:=GameData.flags.has("solar")
	game.hud.hide()
	hero.hide()
	GameData.flags.erase("solar")
	var footing:=.0
	for drive in park.drives:
		var hub:=drive.global_position
		footing=maxf(footing,hub.y-world.height_at(hub.x,hub.z))
	print("SOLAR m above sand ",footing)
	expect(footing<10.1,"every mirror pile enters the sand")
	for sample in [
		["red_mesa",9.46,0,Vector3(-7.441,11.284,65.34),Vector3(.0,19.095,.0)],
		["salt_island",11.483,0,Vector3(18.83,10.712,27.164),Vector3(-1.254,4.892,1.161)],
		["garaged",13.392,0,Vector3(-1.728,1.629,10.36),Vector3(.039,2.018,-3.916)],
		["discharge",15.123,0,Vector3(-1.267,1.621,5.361),Vector3(.073,1.544,-1.128)],
		["return_pipes",12.863,0,Vector3(-4.264,2.116,3.799),Vector3(-3.72,4.442,-3.127)],
		["upper_bay",11.603,0,Vector3(-1.312,5.934,.63),Vector3(1.48,5.487,3.217)],
		["isolate",11.34,0,Vector3(.241,5.932,2.722),Vector3(.442,5.584,4.016)],
		["zero_mark",11.34,0,Vector3(.584,5.721,3.334),Vector3(.625,5.631,4.057)],
		["hot_salt",11.34,0,Vector3(.584,5.721,3.334),Vector3(.625,5.631,4.057)],
		["western_light",11.859,0,Vector3(4.451,5.963,7.182),Vector3(-4.86,6.467,28.62)],
		["heliographs",8.02,0,Vector3(-27.82,31.87,57.36),Vector3(.0,12.887,.0)],
		["absorber",13.461,0,Vector3(4.583,38.287,12.415),Vector3(.0,39.622,-1.137)],
		["zero_sun",15.817,3,Vector3(.041,5.948,1.717),Vector3(.619,5.809,5.172)],
		["sand_sunset",17.315,0,Vector3(19.81,13.71,47.21),Vector3(.0,20.685,.0)],
		["cinder",20.445,0,Vector3(.831,5.872,2.344),Vector3(.619,5.612,4.258)]]:
		if sample[0]=="hot_salt":GameData.flags.solar=true
		set_atmosphere(sample[1],sample[2])
		park.align(12.)
		park._indicate(12.)
		camera.position=park.to_global(sample[3])
		camera.look_at(park.to_global(sample[4]))
		await picture(sample[0],13)
		var daylight:bool=GameData.flags.has("solar") and sample[2]==0 and sample[1]<18.
		if daylight:
			var deviation:=.0
			for drive in park.drives:
				var ray:=(-park.sunlight).bounce(drive.global_basis.z)
				deviation=maxf(deviation,ray.angle_to(drive.global_position.direction_to(park.to_global(park.CROWN))))
			print("SOLAR ",sample[0]," facing ",park.aligned," / ",park.drives.size()," error rad ",deviation)
			expect(park.aligned>8 and deviation<.001,"reflections aim at the receiver")
		else:
			expect(park.aligned==0 and park.power==.0,"parked when dark, during a storm or switched off")
	GameData.flags.erase("solar")
	set_atmosphere(10.31,0)
	park.align(12.)
	var panes:=park.panes
	for index in [0,park.drives.size(),park.drives.size()+1]:
		var part:Node3D=panes[index]
		camera.position=part.to_global(Vector3(-1.414,-.36,4.821))
		camera.look_at(part.to_global(park.FACE))
		await picture("silvered_%d"%index,13)
		expect(park.selected==part,"near panel receives reflection pass")
		if park.selected:
			var center:=park.view.lens.unproject_position(part.to_global(park.FACE))/Vector2(park.view.size)
			print("SOLAR sensor ",index," ",center)
			expect(center.distance_to(Vector2(.5,.5))<.026,"tilted glass and reflected eye share the same center")
	game.hud.show()
	game.hud.root.hide()
	var chart=game.hud.field_map
	chart.open_at(Vector2(-121.,18.92),.32,Vector2(-126.,21.))
	chart.cursor=GameData.POI.keys().find("solar")
	var path_to:PackedVector2Array=chart.route_between(chart.player,GameData.POI.solar.pos)
	expect(path_to.has(GameData.POI.desert.pos),"solar plant via the salt pan")
	var old_route:PackedVector2Array=chart.route
	chart.route=path_to
	chart.queue_redraw()
	await picture("solar_chart",7)
	chart.route=old_route
	chart.hide()
	game.hud.root.show()
	if was_on:GameData.flags.solar=true
	hero.camera.current=true
	hero.show()
	camera.queue_free()

func ravine_clearance()->void:
	const Cove=WorldBuilder.Cove
	var hall:=world.get_node("BasaltCove")
	var bad:=0
	var pitch:=.0
	var slope:=.0
	var threshold:=PhysicsShapeQueryParameters3D.new()
	threshold.shape=BoxShape3D.new()
	threshold.shape.size=Vector3(3.752,3.716,5.44)
	threshold.collision_mask=1
	for i in 237:
		var x:=-117.-i*.531
		var z:=Cove.center(x)
		var h:=world.height_at(x,z)
		var next:=Vector2(x-2.72,Cove.center(x-2.72))
		var last:=Vector2(x+2.72,Cove.center(x+2.72))
		var normal:=next.direction_to(last).orthogonal()*1.865
		var a:=world.height_at(x-normal.x,z-normal.y)
		var b:=world.height_at(x+normal.x,z+normal.y)
		var dy:=(world.height_at(next.x,next.y)-world.height_at(last.x,last.y))/next.distance_to(last)
		var forward:=last.direction_to(next)
		pitch=maxf(pitch,absf(dy))
		slope=maxf(slope,absf(a-b)/3.73)
		threshold.transform=Transform3D(Basis.looking_at(Vector3(forward.x,dy,forward.y)),Vector3(x,maxf(h,maxf(a,b))+2.25,z))
		var hits:=world.get_world_3d().direct_space_state.intersect_shape(threshold,1)
		if hits:
			if bad<8:print("COVE BLOCK ",Vector3(x,h,z)," ",hits[0].collider.get_path())
			bad+=1
	print("GLEN walls ",hall.get_child_count()," blocked ",bad," grade ",pitch," crossfall ",slope)
	expect(bad==0 and pitch<.296 and slope<.256,"clear passage to the head of the tidal inlet")
	# A box may clear the terrain even when the bark is visibly floating.
	# Sample the bottom of each half of the actual rendered scan.
	var timber:=world.get_node("Driftwood")
	var seated:=0
	var count:=0
	for part:MeshInstance3D in timber.find_children("*","MeshInstance3D",true,false):
		count+=1
		var base:=INF
		var tip:=INF
		var frame:=part.global_transform
		for i in part.mesh.get_surface_count():
			var verts:PackedVector3Array=part.mesh.surface_get_arrays(i)[Mesh.ARRAY_VERTEX]
			for j in range(0,verts.size(),4):
				var p:=frame*verts[j]
				var gap:=p.y-world.height_at(p.x,p.z)
				if verts[j].x<.0:base=minf(base,gap)
				else:tip=minf(tip,gap)
		if maxf(base,tip)<.032 and minf(base,tip)>-.073:seated+=1
		else:print("DRIFTWOOD ",frame.origin," root ",base," tip ",tip)
	print("TIMBER grounded ",seated,"/",count)
	expect(count>=9 and seated==count,"both ends of stranded trunks meet the bank")

func cut_through()->void:
	var camera:=Camera3D.new()
	camera.near=.043
	camera.fov=63.2
	camera.current=true
	add_child(camera)
	game.hud.hide()
	hero.hide()
	ravine_clearance()
	const Cove=WorldBuilder.Cove
	for sample in [
		["from_the_burn",10.41,0,-122.,.0,1.631,-147.,.0,3.271],
		["catkins",11.64,0,-130.,-5.322,.573,-128.19,-8.36,.36],
		["silver_trunks",10.12,0,-152.44,.665,1.524,-164.33,8.053,4.761],
		["deadfall",13.16,0,-163.106,-1.569,1.372,-165.09,-5.313,.31],
		["driftwood",15.127,0,-202.106,.041,1.472,-207.94,5.357,.819],
		["poplar_fork",12.24,0,-154.14,1.032,1.624,-172.,.0,2.762],
		["fire_line",15.36,0,-179.64,-1.124,1.622,-199.,.0,2.031],
		["colonnade",10.98,0,-199.75,1.002,1.661,-216.,-5.663,3.291],
		["fissures",13.57,0,-210.23,-4.625,1.516,-217.,-9.418,3.381],
		["cold_gate",12.124,0,-221.21,-1.117,1.67,-244.,1.92,1.541],
		["ebb",13.722,0,-241.463,.21,1.696,-261.,.07,1.623],
		["tide_cut",11.141,0,-259.56,1.267,3.147,-239.,1.864,2.717],
		["outer_stacks",17.03,0,-282.,3.473,8.456,-263.,13.879,3.],
		["blind_head",10.507,0,-282.,7.31,32.674,-221.,-.51,6.613],
		["after_rain",11.585,4,-226.68,.94,1.713,-204.,-4.83,2.824],
		["seaward",17.354,0,-229.54,1.381,2.438,-268.,.1,2.626]]:
		var x:float=sample[3]
		var z:float=Cove.center(x)+sample[4]
		var tx:float=sample[6]
		var tz:float=Cove.center(tx)+sample[7]
		camera.position=Vector3(x,maxf(world.height_at(x,z),world.water_y)+sample[5],z)
		camera.look_at(Vector3(tx,maxf(world.height_at(tx,tz),world.water_y)+sample[8],tz))
		set_atmosphere(sample[1],sample[2])
		await picture(sample[0],13)
	hero.camera.current=true
	hero.show()
	game.hud.show()
	camera.queue_free()

func cabin_clearance()->void:
	var boat:=world.petrel
	var query:=PhysicsShapeQueryParameters3D.new()
	query.collision_mask=1
	query.shape=CapsuleShape3D.new()
	query.shape.radius=.343
	query.shape.height=1.806
	var blocked:=0
	var path:=[Vector3(-6.862,0,3.318),Vector3(-6.86,0,1.361),Vector3(-6.144,0,.017),
		Vector3(-4.918,0,.0),Vector3(-4.274,0,.0),Vector3(-2.039,0,.0),Vector3(-.363,.0,.14)]
	var space:=world.get_world_3d().direct_space_state
	for i in path.size()-1:
		for j in 12:
			var p:Vector3=path[i].lerp(path[i+1],float(j)/12.)
			query.transform=Transform3D(Basis.IDENTITY,boat.to_global(p+Vector3.UP*1.039))
			var hits:=space.intersect_shape(query,1)
			if hits:
				if blocked<7:print("BOAT BLOCK ",p," ",hits[0].collider.get_path())
				blocked+=1
	print("PETREL cabin obstructions ",blocked)
	expect(blocked==0,"pilot ladder to eyecup standing clearance")

func petrel_views()->void:
	var boat:=world.petrel
	var camera:=Camera3D.new()
	camera.near=.043
	camera.fov=61.2
	camera.current=true
	add_child(camera)
	cabin_clearance()
	var space:=world.get_world_3d().direct_space_state
	game.hud.hide()
	hero.hide()
	for shot in [
		["petrel",10.436,0,Vector3(7.279,1.74,33.581),Vector3(.136,1.655,.312)],
		["dive_planes",12.761,0,Vector3(23.578,3.316,6.96),Vector3(4.831,1.19,1.24)],
		["flank",11.361,0,Vector3(-17.782,-1.309,8.07),Vector3(-3.72,.447,.01)],
		["spindrift",16.528,0,Vector3(13.33,1.602,-13.126),Vector3(.419,1.538,0.)],
		["survey_vessel",13.654,4,Vector3(-24.938,3.283,7.362),Vector3(-1.273,1.548,.321)],
		["coming_aboard",12.01,0,Vector3(-7.5,-1.868,7.351),Vector3(-6.84,-.779,4.37)],
		["hatchway",11.11,0,Vector3(-8.365,1.658,1.163),Vector3(-3.21,1.361,.145)],
		["chart_room",10.538,0,Vector3(-4.201,1.637,.087),Vector3(-.82,1.366,-.019)],
		["breathing_air",10.366,0,Vector3(-1.903,1.581,.446),Vector3(-2.973,1.444,-1.201)],
		["survey_log",11.736,0,Vector3(-2.21,1.81,-.587),Vector3(-2.666,1.031,1.331)],
		["prism_grips",13.667,0,Vector3(-1.426,1.697,.852),Vector3(.711,1.572,.0)],
		["padded_rim",11.282,0,Vector3(-.334,1.734,.172),Vector3(.631,1.547,.087)],
		["portlight",16.917,0,Vector3(-1.318,1.64,.931),Vector3(-1.317,1.616,1.637)],
		["red_watch",22.766,0,Vector3(-9.027,1.628,.172),Vector3(-2.244,1.526,.471)],
		["wavecrest",17.469,0,Vector3(5.024,-.444,22.141),Vector3(.141,1.728,-.711)]]:
		set_atmosphere(shot[1],shot[2])
		camera.position=boat.to_global(shot[3])
		camera.look_at(boat.to_global(shot[4]))
		await picture(shot[0],13)
	set_atmosphere(12.428,0)
	game.hud.show()
	var glass:Variant=game.hud.spyglass
	var home:Node3D=glass.barrel
	var marks:Array=glass.sights
	glass.aim(boat.prism,boat.sights)
	glass.lens.make_current()
	game.hud.root.hide()
	glass.show()
	for i in boat.sights.size():
		glass._align(i)
		var at:Vector3=glass.lens.global_position
		var ray:Vector3=boat.sights[i][2]-at
		var hit:=space.intersect_ray(PhysicsRayQueryParameters3D.create(at,at+ray*1.2,1))
		glass.measure()
		expect(hit and absf(at.distance_to(hit.position)-glass.metres)<.01 and absf(glass.metres-ray.length())<17.,"first visible surface at notch "+str(i))
		print("PERISCOPE ",i," ",ray.length()," ",glass.metres," ",hit.collider.get_path() if hit else "horizon")
		expect(glass.landmark()==boat.sights[i][0],"prism heading at notch "+str(i))
		await picture(["listening_mast","smokestacks","high_cabins"][i],18)
	glass.hide()
	glass.aim(home,marks)
	hero.camera.current=true
	hero.show()
	game.hud.root.show()
	camera.queue_free()

func inlet_clearance()->void:
	var boat:=world.petrel
	var route:=boat.approach()
	var chart:Control=game.hud.field_map
	var line:PackedVector2Array=chart.route_between(GameData.POI.works.pos,GameData.POI.petrel.pos)
	expect(line.size()>=route.size(),"route via the dry ravine and boarding ladder")
	var space:=world.get_world_3d().direct_space_state
	var query:=PhysicsShapeQueryParameters3D.new()
	query.collision_mask=1
	var hull:=BoxShape3D.new()
	hull.size=Vector3(3.752,3.716,5.44)
	var swimmer:=CapsuleShape3D.new()
	swimmer.height=1.806
	swimmer.radius=.343
	var blocked:=0
	var tested:=0
	var pitch:=.0
	var bank:=.0
	var last:CollisionObject3D=null
	for i in route.size()-2:
		var start:=route[i]
		var end:=route[i+1]
		var forward:=start.direction_to(end)
		var side:=forward.orthogonal()*1.827
		var count:=maxi(1,ceili(start.distance_to(end)*1.6))
		for j in count:
			var p:=start.lerp(end,float(j)/count)
			var at:=world.height_at(p.x,p.y)
			var high:=world.height_at(p.x+side.x,p.y+side.y)
			var low:=world.height_at(p.x-side.x,p.y-side.y)
			var front:=p+2.72*forward
			var rear:=p-2.72*forward
			var slope:=(world.height_at(front.x,front.y)-world.height_at(rear.x,rear.y))/5.44
			if p.x< -241.:
				query.shape=swimmer
				var h:=maxf(at,world.water_y-preload("res://scripts/swimming.gd").DRAFT)
				query.transform=Transform3D(Basis.IDENTITY,Vector3(p.x,h+1.034,p.y))
			else:
				pitch=maxf(pitch,absf(slope))
				bank=maxf(bank,absf(high-low)/3.654)
				query.shape=hull
				query.transform=Transform3D(Basis.looking_at(Vector3(forward.x,slope,forward.y)),Vector3(p.x,maxf(at,maxf(high,low))+2.25,p.y))
			tested+=1
			var hits:=space.intersect_shape(query,1)
			if not hits:continue
			if hits[0].collider!=last or blocked%9==0:
				last=hits[0].collider
				print("BAY BLOCK ",p," ",last.get_path()," ",last.shape_owner_get_owner(last.shape_find_owner(hits[0].shape)).global_position)
			blocked+=1
	print("BAY ROUTE samples ",tested," blocked ",blocked," grade ",pitch," crossfall ",bank)
	expect(blocked==0 and pitch<.223 and bank<.165,"clear line from the plant to the yellow ladder")
	var ladder:=preload("res://scripts/ladder.gd").new()
	ladder.locate(boat.rail,world.water_y)
	query.shape=swimmer
	var steps:=0
	for n in 38:
		var p:=ladder.sample((ladder.height+ladder.STEP_OVER)*n/37.)
		query.transform=Transform3D(Basis.IDENTITY,p+Vector3.UP*.908)
		if space.intersect_shape(query,1):steps+=1
	print("PETREL ladder blocked ",steps)
	var station:=preload("res://scripts/ladder.gd").approach(world.soundings.ladder)
	# Also test the dry side. A course may reach both ladders in open
	# water but still run into the harbour office or a beached container.
	var pier:Vector2=GameData.roads[4][-1]
	var outbound:PackedVector2Array=chart.route_between(pier,GameData.POI.soundings.pos)
	var landward:PackedVector2Array=chart.route_between(Vector2(-266.,22.8),pier)
	expect(outbound.has(station),"course leaves the road for the weather station")
	for course:PackedVector2Array in [outbound,landward]:
		var ashore:=0
		var snags:=0
		for i in course.size()-1:
			var start:=course[i]
			if start==station:break
			var end:=course[i+1]
			var count:=ceili(start.distance_to(end)*3.)
			for j in count:
				var p:=start.lerp(end,float(j)/count)
				var y:=maxf(world.height_at(p.x,p.y),world.water_y-preload("res://scripts/swimming.gd").DRAFT)
				query.transform=Transform3D(Basis.IDENTITY,Vector3(p.x,y+1.034,p.y))
				ashore+=1
				var hit:=space.intersect_shape(query,1)
				if hit:
					if snags<3:print("SHORE BLOCK ",p," ",hit[0].collider.get_path())
					snags+=1
		print("SHORE ROUTE from ",course[0]," samples ",ashore," blocked ",snags)
		expect(snags==0 and ashore>0,"pass the harbour office from "+str(course[0]))
	var from_boat:=route[-2]
	var from_post:=station
	for pair in [["petrel","soundings"],["soundings","petrel"]]:
		var trip:PackedVector2Array=chart.route_between(GameData.POI[pair[0]].pos,GameData.POI[pair[1]].pos)
		expect(trip.has(from_boat) and trip.has(from_post) and trip.size()<13,"plot both boarding points from "+pair[0])
		var ramp:=from_post if pair[1]=="soundings" else from_boat
		var approach:=ramp+Vector2(.0,-26. if pair[1]=="soundings" else 26.)
		var last_leg:PackedVector2Array=chart.route_between(approach,GameData.POI[pair[1]].pos)
		expect(last_leg.has(ramp),"preserve the final turn towards the ladder at "+pair[1])
	for start in [from_boat,from_post]:
		var finish:=from_post if start==from_boat else from_boat
		var course:PackedVector2Array=chart.route_between(start,finish)
		var distance:=.0
		var depth:=INF
		var rocks:=0
		var samples:=0
		for i in course.size()-1:
			var length:=course[i].distance_to(course[i+1])
			distance+=length
			var count:=maxi(1,ceili(length*2.))
			var normal:=course[i].direction_to(course[i+1]).orthogonal()
			for j in count:
				var centre:=course[i].lerp(course[i+1],float(j)/count)
				for edge:float in [-1.15,.0,1.15]:
					var p:=centre+normal*edge
					depth=minf(depth,world.water_y-world.height_at(p.x,p.y))
					for surface:float in [-.31,.31]:
						samples+=1
						var y:=world.water_y-preload("res://scripts/swimming.gd").DRAFT+surface
						query.transform=Transform3D(Basis.IDENTITY,Vector3(p.x,y+.909,p.y))
						var hits:=space.intersect_shape(query,1)
						if hits:
							if rocks<6:print("WATERWAY ",p," ",hits[0].collider.get_path())
							rocks+=1
		print("OFFSHORE ",start," depth ",depth," length ",distance," samples ",samples," obstructions ",rocks)
		expect(distance<194. and depth>1.41 and rocks==0,"navigable open water at both ladder feet")
	expect(steps==0,"ladder rungs and upper landing fit an adult")

func inlet_route()->void:
	inlet_clearance()
	var chart:Control=game.hud.field_map
	await landscape(-37.731,-191.053,-9.,-4.,"yard_run")
	await landscape(-37.731,-217.56,51.,-2.,"downstream")
	await landscape(-81.,-234.,85.,-4.,"ash_cut")
	await landscape(-237.,WorldBuilder.Cove.center(-237.),81.,-4.,"last_turn")
	await landscape(-246.67,-260.7,91.,-2.,"swim_line")
	chart.open_at(GameData.POI.works.pos,0.,GameData.POI.works.pos)
	for i in chart.entries.size():
		if chart.entries[i].id=="petrel":
			chart.cursor=i
			break
	chart.queue_redraw()
	await picture("inlet_chart")
	chart.hide()

func region_check()->void:
	for id in GameData.POI:
		var point:Vector2=GameData.POI[id].pos
		var region:=Journey.region(Vector3(point.x,9.,point.y))
		expect(region.id==id and region.name==GameData.POI[id].name and region.side=="","centre of "+id)
	var mine:=WorldBuilder.Mine.ORIGIN-Vector3.UP*WorldBuilder.Mine.DEPTH
	expect(Journey.region(mine).id=="mine" and Journey.region(WorldBuilder.Mine.ORIGIN).id=="lado","surface and mine at the same coordinates")
	var saved:={"foot":[mine.x,mine.y,mine.z],"tank":[-150.,9.,85.],"in_tank":false}
	expect(Journey.saved_region(saved).id=="mine","on foot without a bike record")
	saved.in_tank=true
	expect(Journey.saved_region(saved).id=="lado","parked hero location ignored in tank")
	saved.in_tank=false
	saved.bike={"riding":true,"x":-25.,"y":8.,"z":20.}
	expect(Journey.saved_region(saved).id=="camp","rider uses motorcycle position")
	expect(Journey.region(Vector3(175.,9.,20.)).side=="北  45 米","direction outside town")
	var photos:=0
	for id in GameData.POI.keys()+["mine"]:
		var path:="res://assets/guide/dispatch/%s.jpg"%id
		if not ResourceLoader.exists(path):
			expect(false,"missing regional print "+path)
			continue
		var item:Texture2D=load(path)
		var ready_photo:=item!=null and item.get_size()==Vector2(768,432)
		expect(ready_photo,"area photo "+id)
		if ready_photo:photos+=1
	print("REGIONS photos=",photos," required=",GameData.POI.size()+1)

func regional_prints()->void:
	game.hud.hide()
	for view in [
			["lado",-153.9,76.14,92.,4.,10.733],
			["camp",-48.,29.,310.,5.,15.183],
			["bobu",165.,55.,69.,7.,11.34],
			["terminal",167.,-91.,256.,11.,15.19],
			["airfield",206.27,67.912,-93.2,9.,11.74],
			["oasis",-120.,-120.,185.,-3.,9.149]]:
		set_atmosphere(view[5],0)
		await landscape(view[1],view[2],view[3],view[4],"evidence_"+view[0])
		store_print(view[0])
	var camera:=Camera3D.new()
	camera.near=.052
	add_child(camera)
	camera.make_current()
	hero.hide()
	for shot in [
			["ferry",world.city.port,Vector3(5.316,1.817,-64.591),Vector3(-.3,-.073,-87.47),17.713,47.],
			["solar",world.sunworks,Vector3(-7.441,11.284,65.34),Vector3(.0,19.095,.0),9.46,49.],
			["soundings",world.soundings,Vector3(-17.931,5.84,-23.668),Vector3(-1.,4.29,-.28),14.34,46.5],
			["petrel",world.petrel,Vector3(-24.938,3.283,7.362),Vector3(-1.273,1.548,.321),11.382,54.6]]:
		set_atmosphere(shot[4],1 if shot[0]=="ferry" else 0)
		camera.position=shot[1].to_global(shot[2])
		camera.look_at(shot[1].to_global(shot[3]))
		camera.fov=shot[5]
		await picture("evidence_"+shot[0],22)
		store_print(shot[0])
	camera.queue_free()
	hero.camera.current=true
	hero.show()
	var mine:=world.mine
	var start:=mine.platform.to_global(Vector3(.0,.0,-28.783))
	hero.activate_at(start,-.526,true)
	mine.step(.0,hero)
	# Photograph the haulage road with the station lights running.
	var lit:=mine.standby[-1].visible
	for lamp in mine.standby:lamp.visible=true
	hero.cam_pitch=-.125
	await picture("evidence_mine",24)
	store_print("mine")
	for lamp in mine.standby:lamp.visible=lit
	hero.activate_at(Vector3(-148.,4.,85.),PI)
	mine.step(.0,hero)
	game.hud.show()

func collimator_plates()->void:
	var held:String=GameData.equipped.hand
	var kit:Dictionary=GameData.inventory.hand.duplicate()
	var was_visible:bool=game.hud.visible
	game.hud.show()
	hero.first_person=true
	hero.activate_at(Vector3(-126.,0.,20.),.094)
	hero.cam_pitch=-.079
	GameData.weapon_drawn=true
	hero.ads_t=1.
	hero._camera(.25,Vector3(cos(hero.cam_yaw),0.,-sin(hero.cam_yaw)))
	var rig=hero.weapon
	for key in ["rifle","rail_p"]:
		GameData.acquire("hand",key)
		GameData.equip("hand",key)
		rig._select(key)
		rig.drawn=1.
		rig._camera_mode(true)
		rig.show()
		rig.kick=0.
		rig.pose(.0,false,.0)
		await picture("collimator_"+key,17)
		var view:=get_viewport().get_texture().get_image()
		var center:=Vector2i(view.get_size()*.5)
		var lit:=view.get_pixelv(center)
		print("OPTIC ",key," centre ",lit)
		expect(lit.r-lit.g>.16 if key=="rifle" else lit.g-lit.r>.16,key+" at sight ray")
		rig.kick=.106
		rig.pose(.0,false,.0)
		await picture("raised_"+key,12)
		# Even at peak kick a part of the lens can still cover the ray.
		# Move the stock four centimetres off the cheek without turning
		# down the emitter. An overlay drawn in the HUD would still show.
		rig.global_position+=hero.camera.global_basis.x*.04
		await picture("off_axis_"+key,18)
		var bare:=get_viewport().get_texture().get_image().get_pixelv(center)
		print("OPTIC ",key," off axis ",bare)
		expect(bare.r-bare.g<.16 if key=="rifle" else bare.g-bare.r<.16,key+" leaves eye line")
	rig.stow()
	GameData.equip("hand",held)
	GameData.inventory.hand=kit
	rig._select(held)
	GameData.weapon_drawn=false
	hero.ads_t=0.
	game.hud.visible=was_visible

func trade_plates()->void:
	var was_visible:bool=game.hud.visible
	game.hud.hide()
	var lens:=Camera3D.new()
	add_child(lens)
	lens.make_current()
	hero.hide()
	for worker in world.residents.walkers:
		if worker.dog:continue
		var role:String=worker.character.name
		var pose=worker.character.find_children("*","SkeletonModifier3D",true,false)[0]
		set_atmosphere(18.954 if role=="collier" else 10.292,0)
		worker.show()
		var side:float=pose.hand_sign
		# Keep the camera on the tool side. The dock crew use the quay's
		# working height, other workers stand on the street below their spawn.
		var pos:Vector3=worker.position
		var ground:Dictionary=worker._floor_at(pos)
		if ground:worker.position.y=ground.position.y
		lens.fov=43.
		lens.position=worker.to_global(Vector3(1.125*side,1.512,1.923))
		lens.look_at(worker.to_global(Vector3(.067*side,1.036,.094)))
		await picture("occupation_"+role,17)
		expect(pose.tool.is_visible_in_tree(),"daily work "+role)
		if role in ["mary","salvor"]:
			set_atmosphere(10.292,4)
			await picture("shower_"+role,18)
			expect(world._garments.size()>hero.swim.cloth.size(),"workers have separate clothing")
			for layer in world._garments:
				if not is_equal_approx(layer.get_shader_parameter("weather"),.82):
					expect(false,"bad rain setting "+layer.resource_name)
					break
			set_atmosphere(10.292,0)
		if role in ["collier","salvor","baker","machinist"]:
			var focus:Vector3=pose.tool.global_position
			lens.position=worker.to_global(Vector3(.945*side,1.278,1.152))
			lens.fov=34.7
			lens.look_at(focus+Vector3(0,.102 if role=="machinist" else -.109,0))
			await picture("tool_"+role,16)
		worker.position=pos
	lens.queue_free()
	hero.camera.current=true
	hero.show()
	game.hud.visible=was_visible

func track_views()->void:
	var tank:TankController=game.tank
	var camera:=Camera3D.new()
	camera.near=.052
	camera.fov=46.
	add_child(camera)
	camera.make_current()
	game.hud.hide()
	hero.hide()
	# Aim down the bank across both tracks, clear of the bare road and
	# the tank's own long afternoon shadow at its normal parking spot.
	set_atmosphere(10.344,0)
	var saved:=tank.transform
	tank.position=Vector3(-119.712,world.height_at(-119.712,14.116)+.05,14.116)
	tank.rotation.y=.092
	tank.park_tracks()
	var eye:=tank.to_global(Vector3(-.426,2.766,10.426))
	eye.y=world.height_at(eye.x,eye.z)+3.562
	camera.position=eye
	camera.look_at(tank.to_global(Vector3(.027,.056,4.81)))
	await picture("before_treads",22)
	var unmarked:=get_viewport().get_texture().get_image()
	for side:float in [-1.,1.]:
		for j in range(10):
			var p:=tank.to_global(Vector3(side*1.332,0.,(11-j)*tank.tread.STRIDE))
			var q:=tank.to_global(Vector3(side*1.332,0.,(10-j)*tank.tread.STRIDE))
			p.y=world.height_at(p.x,p.z)
			q.y=world.height_at(q.x,q.z)
			tank.tread._mark(p,q)
	await picture("pasture_treads",17)
	var stamped:=get_viewport().get_texture().get_image()
	# Sample the two rubber pads on every shoe, plus untouched soil just
	# outside the track. The CPU pressure map alone cannot verify a decal.
	for side:float in [-1.,1.]:
		var differences:=[.0,.0]
		var n:=0
		for i in 26:
			for v in [-1.,1.]:
				for j in 2:
					var x:float=side*1.332+v*(.144 if j==0 else .601)
					var p:=tank.to_global(Vector3(x,.0,(19.5+i)*tank.tread.STRIDE/6.))
					p.y=world.height_at(p.x,p.z)
					var px:=Vector2i(camera.unproject_position(p))
					if not Rect2i(Vector2i.ZERO,unmarked.get_size()).has_point(px):continue
					var before:=unmarked.get_pixelv(px).get_luminance()
					var after:=stamped.get_pixelv(px).get_luminance()
					differences[j]+=before-after
					if j==0:n+=1
		expect(n>=48 and differences[0]-differences[1]>.024*n,"six visible contact patches per metre on lane "+str(side))
		print("IMPRINT lane=",side," samples=",n," pads=",differences[0]/maxi(1,n)," verge=",differences[1]/maxi(1,n))
	var trail:=world.grass_trail
	var at:=tank.to_global(Vector3(1.332,.0,4.45))
	var cell:=Vector2i((Vector2(at.x,at.z)/trail.CELL).floor())-trail.corner
	expect(trail.map.get_pixelv(cell).b>.95,"a crushed strip beneath the right track")
	eye=tank.to_global(Vector3(2.201,.0,6.667))
	eye.y=world.height_at(eye.x,eye.z)+1.163
	camera.position=eye
	at.y=world.height_at(at.x,at.z)+.105
	camera.fov=53.
	camera.look_at(at)
	await picture("bent_grass",14)
	trail.advance(20.1)
	expect(trail.map.get_pixelv(cell).b<.01,"grass recovers while the soil remains marked")
	await picture("pasture_rest",19)
	tank.transform=saved
	tank.park_tracks()
	camera.queue_free()
	hero.camera.current=true
	hero.show()
	game.hud.show()

func coast_watch_clearance()->void:
	var city:=world.city
	var space:=world.get_world_3d().direct_space_state
	var pivot:=city.binoculars.global_position
	for i in city.bearings.size():
		var subject:Vector3=city.bearings[i][2]
		var look:=Basis.looking_at(pivot.direction_to(subject))
		var start:=pivot-look.z*.426
		var distance:=start.distance_to(subject)
		for dx in [-.08,.0,.08]:
			for dy in [-.05,.0,.05]:
				var end:=start+look*Vector3(dx,dy,-1.)*distance*1.12
				var hit:=space.intersect_ray(PhysicsRayQueryParameters3D.create(start,end,1))
				if not dx and not dy:
					var path:=String(hit.collider.get_path()) if hit else "horizon"
					var metres:=start.distance_to(hit.position) if hit else INF
					print("BINOCULARS ",i," ",path," ",metres)
					expect(absf(distance-metres)<7. and path.contains(["sky_footings","relief_bus","coaster"][i]),"sightline "+path)
				else:
					expect(not hit or start.distance_to(hit.position)>3.,"clear of sill and railing "+str(i))

func coast_watch_plates()->void:
	var hall:=world.city.hotel
	game.hud.hide()
	set_atmosphere(9.461,0)
	await still(hall,"check_in",Vector3(-5.068,.051,6.992),Vector3(-8.017,1.207,5.424))
	await still(hall,"brass_keys",Vector3(-10.817,.116,4.201),Vector3(-11.236,1.752,5.479))
	set_atmosphere(20.361,0)
	await still(hall,"guest_book",Vector3(-7.752,.004,6.537),Vector3(-7.036,1.281,5.274))
	set_atmosphere(9.461,0)
	await still(hall,"brass_scale",Vector3(-11.102,7.486,7.182),Vector3(-11.677,9.08,7.925))
	await still(hall,"room_with_view",Vector3(-12.946,7.564,6.023),Vector3(-11.682,8.934,7.89))
	game.hud.show()
	var scope=game.hud.spyglass
	var home:Node3D=scope.barrel
	var marks:Array=scope.sights
	scope.aim(world.city.binoculars,world.city.bearings)
	scope.lens.make_current()
	game.hud.root.hide()
	scope.show()
	for i in scope.sights.size():
		scope._align(i)
		scope.measure()
		expect(scope.landmark()==scope.sights[i][0],"hotel binoculars train on a landmark")
		await picture(["hotel_wheel","hotel_bus","hotel_wreck"][i],18)
	scope.hide()
	scope.aim(home,marks)
	hero.camera.make_current()
	game.hud.root.show()


func studio_plates()->void:
	var b:=world.city.gallery
	var studio=game.hud.studio
	set_atmosphere(14.134,0)
	game.hud.hide()
	await still(b,"plate_camera",Vector3(-10.311,.065,-.853),Vector3(-11.832,1.549,.354))
	await still(b,"bellows_detail",Vector3(-12.237,.119,-.589),Vector3(-11.763,1.767,.036))
	await still(b,"bulb",Vector3(-12.861,-.669,-1.955),Vector3(-12.194,.221,-2.876))
	game.hud.show()
	hero.activate_at(b.to_global(Vector3(-10.456,.122,-2.544)),b.rotation.y,true)
	game.hud.root.hide()
	studio.sit()
	for p in [1,0,2]:
		studio.pose=p
		if p==1:
			await game.capture_frame()
			await game.capture_frame()
			check_face(studio.view.get_camera_3d(),"first studio portrait")
		var label:String=["studio_side","full_face","studio_away"][p]
		await picture(label,19)
		check_face(studio.view.get_camera_3d(),label)
		print("MODEL ",p," grip=",hero.pose.grip_error," shoes=",hero.pose.sole_error)
	var press:=InputEventKey.new()
	press.keycode=KEY_ENTER
	press.pressed=true
	studio.navigate(press)
	for i in 90:
		if studio.proof or studio.shutter<.0:break
		await get_tree().process_frame
	await picture("printing_out",64)
	expect(studio.proof!=null,"silver image on the plate")
	if studio.proof:
		var small:Image=studio.negative.duplicate()
		small.resize(studio.PRINT.x,studio.PRINT.y,Image.INTERPOLATE_LANCZOS)
		studio.hang(Marshalls.raw_to_base64(small.get_data()))
		expect(studio.frame.visible,"plate is mounted")
	studio.leave()
	await still(b,"shop_print",Vector3(-10.754,.136,7.949),Vector3(-10.771,1.179,6.251))
	await still(b,"arcade_print",Vector3(-8.397,.121,10.731),Vector3(-11.365,1.894,6.214))
	game.hud.root.show()


func iris_plates()->void:
	var hall:=world.city.hotel
	var eye:=hero.camera
	var saved:=eye.attributes
	game.hud.hide()
	var entries:=[
		["quay_day",world,Vector3(-247.,world.height_at(-247.,11.),11.),Vector3(-280.2,6.21,-11.)],
		["port_day",hall,Vector3(-.684,.013,3.706),Vector3(-6.763,1.317,4.606)],
		["upper_day",hall,Vector3(-12.472,7.564,6.54),Vector3(-11.628,9.109,7.914)],
		["port_night",hall,Vector3(-.684,.013,3.706),Vector3(-6.763,1.317,4.606)],
	]
	for entry in entries:
		set_atmosphere(21.748 if entry[0]=="port_night" else 10.8,0)
		eye.attributes=null
		await still(entry[1],entry[0]+"_fixed",entry[2],entry[3])
		var base:=midtones()
		eye.attributes=saved
		await picture(entry[0]+"_adapt",32)
		var adjusted:=midtones()
		var ratio:=adjusted/maxf(.001,base)
		print("IRIS ",entry[0]," fixed ",base," auto ",adjusted," ratio ",ratio)
		expect(ratio>.964 and ratio<1.49,"bounded eye adaptation "+entry[0])
		if entry[0]=="quay_day" or entry[0]=="port_night":
			expect(ratio<1.091,"preserve sky and night "+entry[0])
	game.hud.show()
	set_atmosphere(10.8,0)

func midtones()->float:
	var img:=get_viewport().get_texture().get_image()
	img.resize(112,63,Image.INTERPOLATE_BILINEAR)
	var value:=.0
	for y in range(9,54):
		for x in range(16,96):value+=img.get_pixel(x,y).get_luminance()
	return value/3600.


func stills(sets:PackedStringArray)->void:
	var cameras:={"towns":across_street,"forest":forest,"south":south,
		"city":old_city,"boulevard":traffic,"marsh":lakeside,"rim":faults,
		"headlands":headlands,"grid":transmission,"canyon":ravine_views,
		"skyline":boundary,
		"district":blocks,
		"guild":lamp_bearer,
		"stock":shelf_stock,
		"placement":furniture_review,
		"orchard":orchard_views,
		"approach":coastal_approach,
		"foundations":floors,
		"backstage":backstage,
		"turnpike":highway_views,
		"verge":verge_view,
		"coach":coach_views,
		"exchange":receiving_views,
		"funfair":funfair,
		"northroad":northern_road,
		"stockade":loading_apron,
		"machinery":elevator_views,
		"lockup":pumping_baths,
		"afterword":east_frames,
		"stores":arsenal_yard,
		"mane":black_armour,
		"warrants":wanted_board,
		"lighting":shadow_views,
		"vault":vault_frames,
		"sightline":uniform_views,
		"dossier":field_prints,
		"chart":dispatch_views,
		"pad":control_plates,
		"aperture":water_aperture,
		"footfall":footfall_frames,
		"ranger":ranger_views,
		"portrait":portrait_views,
		"salt":salt_light,
		"cupola":cupola_views,
		"shelter":shelter_views,
		"swimming":swimming_views,
		"sumps":sump_photos,
		"rungs":ladder_photos,
		"nickel":vehicle_materials,
		"armor":armor_views,
		"bogies":suspension_views,
		"fumes":tailpipe_views,
		"gust":weather_views,
		"summit":summit_views,
		"runoff":spray_views,
		"lens":lens_views,
		"tides":water_contacts,
		"glints":glint_views,
		"soundings":coastal_station,
		"limits":margins,
		"haul":salt_track,
		"solar":solar_views,
		"cove":cut_through,
		"petrel":petrel_views,
		"inlet":inlet_route,
		"postcards":regional_prints,
		"collimator":collimator_plates,
		"trades":trade_plates,
		"tracks":track_views,
		"seaglass":coast_watch_plates,
		"contact":studio_plates,
		"iris":iris_plates,
		"inn":inn_grounds}
	if sets.is_empty() or DisplayServer.get_name()=="headless":
		push_error("A photo set and a rendering display driver are required")
		game.close_game(1)
		return
	for code in sets:
		if not cameras.has(code):
			push_error("Unknown photo set "+code)
			game.close_game(1)
			return
	var batches:=game.find_children("*","MultiMeshInstance3D",true,false)
	var count:=0
	var singles:=0
	for batch:MultiMeshInstance3D in batches:
		count+=batch.multimesh.instance_count
		if batch.multimesh.instance_count==1:singles+=1
	print("INSTANCES ",count," in ",batches.size()," batches, ",singles," singles")
	still_camera=true
	GameData.in_tank=false
	hero.camera.current=true
	hero.first_person=true
	for code in sets:
		hero.swim.wet_line=-1.
		for mat in hero.swim.cloth:mat.set_shader_parameter("wet_line",-1.)
		print("PHOTO SET ",code)
		set_atmosphere(10.8,0)
		await cameras[code].call()
	print("PHOTOS failures=",failures)
	game.close_game(1 if failures else 0)

func roof_trip()->void:
	var wheel:=world.city.garden
	var shop:=world.city.store
	var apron:Node3D=shop.get_node("receiving")
	hero.activate_at(apron.to_global(Vector3(-6.872,.108,5.62)),apron.global_rotation.y,true)
	await picture("main_ward")
	if not await walk_segment(apron,-6.957,-2.022,"rear door behind the stretcher"):return
	expect(absf(shop.to_local(hero.position).y)<.169,"hospital floor")
	if not await walk_segment(apron,-6.943,4.026,"back across the threshold"):return
	if not await walk_segment(apron,-2.446,3.868,"reach the fire stair"):return
	hero.cam_pitch=.224
	await picture("climb_to_music")
	if not await walk_segment(apron,7.733,3.894,"street to second floor"):return
	expect(absf(shop.to_local(hero.position).y-4.846)<.113,"second storey landing")
	if not await walk_segment(apron,7.734,1.48,"turn on steel landing"):return
	if not await walk_segment(apron,7.762,-2.109,"concert hall from the outside"):return
	hero.cam_pitch=.018
	hero.cam_yaw=-.888
	await picture("back_of_stage")
	if not await walk_segment(apron,7.744,1.488,"return to second floor landing"):return
	if not await walk_segment(apron,-2.268,1.485,"upper stair"):return
	expect(absf(shop.to_local(hero.position).y-9.509)<.113,"roof elevation")
	hero.cam_pitch=.141
	if not await walk_segment(wheel,5.116,4.454,"enter the funfair"):return
	await picture("top_storey")
	if not await walk_segment(wheel,4.821,5.324,"round the rail"):return
	if not await walk_segment(wheel,.023,5.597,"front of the boarding stand"):return
	if not await walk_segment(wheel,.014,.037,"step into the observation car"):return
	await picture("stillness")
	tap_use()
	expect(not wheel.riding and not world.north.lamps.visible,"disconnect at the substation")
	var station:Node3D=world.north.station
	hero.activate_at(station.to_global(Vector3(.06,.108,1.772)),station.rotation.y,true)
	await picture("garden_breaker")
	tap_use()
	for i in 57:await get_tree().physics_frame
	expect(world.north.lamps.visible and world.north.bulbs.emission_energy_multiplier>2.,"power to the roof")
	set_atmosphere(17.824,4)
	hero.activate_at(wheel.to_global(Vector3(.0,.474,1.729)),wheel.global_rotation.y,true)
	await picture("admit_one")
	tap_use()
	expect(not wheel.riding,"no boarding from the platform")
	if not await walk_segment(wheel,.0,.01,"enter between the wooden seats"):return
	hero.cam_yaw=.0
	hero.cam_pitch=-.128
	hero.first_person=false
	tap_use()
	expect(wheel.riding and world.occupied_lift()==wheel,"latch and lock passenger movement")
	if not wheel.riding:return
	for i in 144:await get_tree().physics_frame
	expect(wheel.latch.is_inside_tree() and wheel.rolling.playing and absf(wheel.gate.rotation.y)<.003,"door shut before motion")
	expect(hero.close_view(),"inside passenger view")
	tap_use(KEY_F)
	tap_use(KEY_E)
	tap_use(KEY_SPACE)
	expect(wheel.riding and not GameData.in_tank,"ride interlocks")
	var highest:=.0
	var min_normal:=1.
	var crossed:=false
	for i in 1980:
		await get_tree().physics_frame
		if not wheel.riding:break
		var car:Node3D=wheel.cars[0]
		highest=maxf(highest,wheel.to_local(hero.position).y)
		min_normal=minf(min_normal,car.global_basis.y.y)
		if highest>=10.428 and not crossed:
			crossed=true
			await picture("light_across_the_pines",6)
			hero.cam_yaw=2.373
			await picture("revolving_city",6)
	expect(highest>10.414 and min_normal>.988,"one full turn, level suspended car")
	expect(not wheel.riding and world.occupied_lift()==null and not wheel.rolling.playing,"safe return to landing")
	expect(absf(wheel.gate.rotation.y+PI*.5)<.01 and not hero.first_person,"open latch and keep preferred view")
	hero.first_person=true
	if not await walk_segment(wheel,.02,5.561,"leave the cabin"):return
	if not await walk_segment(wheel,5.053,5.548,"walk back to roof stairs"):return
	hero.cam_pitch=-.316
	if not await walk_segment(apron,-2.286,1.491,"outer landing above the street"):return
	if not await walk_segment(apron,7.781,1.492,"descend to the concert hall"):return
	if not await walk_segment(apron,7.686,3.867,"cross landing to street stair"):return
	if not await walk_segment(apron,-2.482,3.891,"back to the passenger coach"):return
	expect(absf(shop.to_local(hero.position).y)<.171,"returned to apron")

func check_cell(closed:bool)->void:
	var site:=world.fort
	var space:=site.get_world_3d().direct_space_state
	# A projectile fits through the central gap. A person does not.
	var person:=PhysicsShapeQueryParameters3D.new()
	person.shape=hero.capsule.shape
	person.collision_mask=1
	for x:float in [-.68,.0,.68]:
		person.transform=site.jail.global_transform.translated_local(site.CELL+Vector3(x,.973,.0))
		var hits:=space.intersect_shape(person,1)
		var blocked:bool=not hits.is_empty() and hits[0].collider==site.shutter
		expect(blocked if closed else hits.is_empty(),"standing clearance at the cell gate "+str(x))
	for x:float in [-.0823,.0,.0823]:
		var sight:=PhysicsRayQueryParameters3D.create(site.jail.to_global(Vector3(x,1.2,3.041)),
			site.jail.to_global(Vector3(x,1.2,.464)),1)
		var hit:=space.intersect_ray(sight)
		if closed and x!=.0:
			expect(hit.get("collider")==site.shutter and world.contact_material(hit)==&"steel","round strikes a vertical bar")
		else:
			expect(hit.is_empty(),"clear line between bars")

func granary()->void:
	var site:=world.fort
	var guard:=game.combat.mane as CombatSystem.BlackMane
	var combat:=game.combat as CombatSystem
	var sun:=GameData.time_of_day
	var sky:=GameData.weather_index
	var gold:=GameData.gold
	var bell:=site.leaves[0]
	for item in world.interactables:
		if item.action in ["fort_aid","fort_gold"]:site.collect(item)
	expect(not GameData.ampoules and GameData.gold==gold,"cannot collect through a closed compound")
	check_cell(true)
	var stairs:=site.to_global(Vector3(8.33,.038,24.421))
	hero.activate_at(stairs,PI,true)
	GameData.flags.boss_shark=true
	site.hit_gate(true)
	combat._damage_enemy(guard.encounter,guard.encounter.hp)
	for i in 137:await get_tree().physics_frame
	expect(absf(bell.rotation.y-site.SWING)<.002,"gates open fully")
	check_cell(false)
	expect(not guard.active and not guard.lamp.light_energy and guard.collision_layer==1,"wreck is solid and cold")
	expect(GameData.gold==gold+GameData.ENEMIES.mane.gold,"bounty credited")
	gold=GameData.gold
	await walk_segment(site,8.33,36.771,"climb the grain elevator bridge")
	await picture("guard_walk")
	expect(absf(site.to_local(hero.position).y-6.083)<.13,"boots on top of the gate")
	await walk_segment(site,8.33,24.467,"descend into the yard")
	expect(absf(site.to_local(hero.position).y)<.137,"return to the apron")
	var stock:=GameData.capsules
	for bay:Node3D in [site.packing,site.repair]:
		var medical:=bay==site.packing
		var action:="fort_aid" if medical else "fort_gold"
		var x:=-3.58 if medical else .01
		hero.activate_at(bay.to_global(Vector3(x,.029,7.493)),bay.global_rotation.y,true)
		await picture("packing_entrance" if medical else "garage_entrance")
		await walk_segment(bay,x,3.932,"through the door "+action)
		await walk_segment(bay,-1.628 if medical else .942,3.043 if medical else 3.721,"approach "+action)
		var nearest=game._find_nearest_interactable()
		expect(nearest!=null and nearest.action==action,"clear access to "+action)
		hero.cam_pitch=-.721
		tap_use()
		for i in 51:await get_tree().physics_frame
		await picture("open_"+action)
		tap_use()
		expect(GameData.flags.has(action) and nearest!=null and nearest.get("lid")!=null and nearest.lid.rotation.x< -1.7,"open once "+action)
		await walk_segment(bay,x,4.169,"withdraw from "+action)
		await walk_segment(bay,x,6.841,"leave "+action)
	expect(GameData.gold==gold+2000 and GameData.ampoules==3,"one delivery payment and three ampoules")
	GameData.hero_hp=GameData.hero_mhp-61
	tap_use(KEY_3)
	expect(GameData.hero_hp==GameData.hero_mhp and GameData.ampoules==3 and GameData.capsules==stock-1,"a graze uses a capsule")
	GameData.hero_hp=GameData.hero_mhp-191
	tap_use(KEY_3)
	tap_use(KEY_3)
	expect(GameData.hero_hp==GameData.hero_mhp and GameData.ampoules==2 and GameData.capsules==stock-1,"one ampoule for severe wounds")
	hero.activate_at(site.jail.to_global(Vector3(0,.02,9.438)),.0,true)
	await picture("jail_approach")
	await walk_segment(site.jail,.0,3.967,"enter the old wash house")
	await walk_segment(site.jail,.0,-.743,"walk through the open bars")
	await walk_segment(site.jail,.0,-3.229,"reach the window")
	var near=game._find_nearest_interactable()
	expect(near!=null and near.action=="ribbon","examine the fabric")
	var before:=hero.position
	tap_use()
	var east=game.hud.east
	await picture("recovering",48)
	expect(east.visible and game.hud.modal_open and east.lens.current and not hero.visible,"start the closing scene")
	for i in 430:
		if not east.visible or east.elapsed>east.CUT+1.:break
		await get_tree().physics_frame
	expect(site.ribbon.get_parent()==game.tank.turret and east.attached,"the actual ribbon travels to the antenna")
	await picture("on_the_aerial")
	for i in 820:
		if not east.visible:break
		await get_tree().physics_frame
	expect(not game.hud.modal_open and not east.visible and hero.visible and hero.camera.current,"natural end restores the foot camera")
	expect(is_equal_approx(world.last_hour,sun) and GameData.weather_index==sky and before.distance_to(hero.position)<.084,"the cutaway leaves weather and place intact")
	tap_use()
	expect(not game.hud.modal_open and GameData.flags.has("ribbon"),"no second ribbon")
	await walk_segment(site.jail,.0,7.73,"walk back outside")

func visit_mirror_field()->void:
	var park:=world.sunworks
	var broken:=park.panes[park.drives.size()] as Node3D
	var fixture:=broken.global_transform
	set_atmosphere(11.238,0)
	hero.activate_at(park.to_global(Vector3(.0,.144,11.218)),park.rotation.y,true)
	if not await walk_segment(park,.0,4.876,"under the roller door"):return
	if not await walk_segment(park,-4.251,4.862,"turn at the pressure gauge"):return
	if not await walk_segment(park,-4.251,-3.866,"iron stair past the salt tank"):return
	expect(absf(park.to_local(hero.position).y-park.CONTROL)<.196,"upper landing at control-room level")
	if not await walk_segment(park,-1.44,-3.79,"past the broken windows"):return
	if not await walk_segment(park,-1.44,1.586,"control-room door"):return
	if not await walk_segment(park,-.192,2.796,"at the field switch"):return
	hero.cam_pitch=-.164
	hero.cam_yaw=park.global_rotation.y+PI
	var item=game._find_nearest_interactable()
	expect(item!=null and item.action=="solar","operate the switch from the front")
	tap_use()
	for j in 334:await get_tree().physics_frame
	expect(GameData.flags.has("solar") and park.power>.372 and park.vent.emitting,"real-time acquisition and steam vent")
	expect(broken.global_transform.is_equal_approx(fixture),"collapsed mirrors remain disconnected")
	await picture("acquired")
	if not await walk_segment(park,.21,1.423,"step around the operator chair"):return
	if not await walk_segment(park,4.441,1.455,"walk down the switchboard"):return
	if not await walk_segment(park,4.441,7.061,"west balcony"):return
	hero.cam_yaw=park.rotation.y-PI+.413
	hero.cam_pitch=.044
	await picture("after_the_rains")
	if not await walk_segment(park,4.441,1.435,"back past the chair"):return
	if not await walk_segment(park,.06,1.443,"turn past the chart"):return
	if not await walk_segment(park,-.25,2.721,"return to the bus switch"):return
	set_atmosphere(11.423,3)
	for j in 283:await get_tree().physics_frame
	expect(not park.vent.emitting and park.power==.0 and park.aligned==0 and park.lever.rotation.x<-.63,"automatic stow with switch closed")
	set_atmosphere(12.2,0)
	for j in 327:await get_tree().physics_frame
	expect(park.power>.29,"recover after sandstorm")
	tap_use()
	for j in 299:await get_tree().physics_frame
	expect(not GameData.flags.has("solar") and park.power==.0 and park.lever.rotation.x>.63,"return to neutral and disconnect")
	if not await walk_segment(park,-1.451,1.421,"back to the door"):return
	if not await walk_segment(park,-1.451,-3.864,"clear the partition"):return
	if not await walk_segment(park,-4.252,-3.855,"back to the stair head"):return
	if not await walk_segment(park,-4.252,4.847,"down to the drain tank"):return
	if not await walk_segment(park,.0,4.895,"back below the gate"):return
	if not await walk_segment(park,.0,10.726,"out onto the service lane"):return
	expect(absf(park.to_local(hero.position).y)<.146,"no snag at shutter sill")

func board_from_shore(launch:Vector2,destination:Vector2,rail:Node3D)->bool:
	var book=game.hud.field_map
	hero.activate_at(Vector3(launch.x,0.,launch.y),.0)
	hero.first_person=false
	hero.cam_pitch=-.114
	for j in 36:await get_tree().physics_frame
	tap_use(KEY_N)
	if book.page!=0:tap_use(KEY_LEFT)
	for idx in book.entries.size():
		if book.entries[book.cursor].pos==destination:break
		tap_use(KEY_DOWN)
	tap_use(KEY_ENTER)
	var line:PackedVector2Array=book.route.duplicate()
	var ramp:=preload("res://scripts/ladder.gd").approach(rail)
	expect(not book.visible and line.has(ramp) and line.has(destination),"chart the boarding route with the navigation keys")
	if not line.has(ramp):return false
	var entered:=false
	for point in line:
		if point==destination:break
		var from:=Vector2(hero.position.x,hero.position.z)
		var track:=point-from
		if track.length()<.67:continue
		hero.cam_yaw=atan2(-track.x,-track.y)
		await walk_to(func():return (point-Vector2(hero.position.x,hero.position.z)).dot(track.normalized())<.387,ceili(track.length()*54.)+74)
		if hero.swim.active:entered=true
		var offset:=point.distance_to(Vector2(hero.position.x,hero.position.z))
		if offset>1.1:
			print("MISSED BUOY LEG ",point," stopped at ",hero.position)
			await picture("channel_blocked",6)
			break
	expect(entered and hero.swim.active and rail.global_position.distance_to(hero.position)<5.68,"swim the marked passage from shore")
	hero.cam_yaw=rail.global_rotation.y+PI
	await walk_to(func():return rail.to_local(hero.position).z> -1.192,141)
	await picture("on_station",9)
	var at:=Vector2(hero.position.x,hero.position.z)
	expect(not book.goal.is_empty() and book.waypoint(at)==ramp,"both instruments still point to the yellow ladder in the water")
	tap_use()
	for j in 36:await get_tree().physics_frame
	expect(hero.ladder.active and hero.ladder.rail==rail,"board at the seaward gate")
	if not hero.ladder.active:return false
	await walk_to(func():return not hero.ladder.active,489)
	expect(hero.is_on_floor() and absf(rail.to_local(hero.position).y)<.14,"step over the coaming")
	await get_tree().physics_frame
	expect(book.goal.is_empty() and book.route.is_empty(),"complete course only once safely on deck")
	return true

func board_petrel()->void:
	var boat:=world.petrel
	var start:=boat.approach()[-8]
	if not await board_from_shore(start,GameData.POI.petrel.pos,boat.rail):return
	var hud:HudController=game.hud
	for p in [Vector2(-6.862,1.331),Vector2(-6.11,.039),Vector2(-4.261,.0),Vector2(-2.312,.0),Vector2(-.491,.0)]:
		if not await walk_segment(boat,p.x,p.y,"through open pressure door"):return
	var item=game._find_nearest_interactable()
	expect(item!=null and item.action=="spyglass" and item.optic==boat.prism,"stand behind the prism handles")
	if not item:return
	var here:=hero.position
	hero.cam_pitch=-.017
	hero.cam_yaw=boat.rotation.y-PI*.5
	await picture("periscope_grip",12)
	expect(SoundEngine.beds.bilge.volume_db> -11. and SoundEngine.beds.surf.volume_db< -11.,"pressure hull muffles exterior breakers")
	tap_use()
	var scope=hud.spyglass
	expect(scope.visible and scope.lens.current and scope.barrel==boat.prism,"see through the masthead")
	if not scope.visible:return
	for i in 3:
		if i:tap_use(KEY_RIGHT)
		await picture("petrel_notch_%d"%i,16)
		expect(scope.landmark()==boat.sights[i][0] and scope.metres>120.,"resolve sea bearing "+str(i))
	tap_use(KEY_RIGHT)
	tap_use(KEY_ENTER)
	expect(hud.field_map.goal.get("id")=="soundings" and here.distance_to(hero.position)<.021 and hero.camera.current,"plot a heading and restore the bridge camera")
	for p in [Vector2(-3.884,.0),Vector2(-5.804,.0),Vector2(-6.862,.862),Vector2(-6.862,3.312)]:
		if not await walk_segment(boat,p.x,p.y,"back to the sea ladder"):return
	tap_use()
	for i in 32:await get_tree().physics_frame
	expect(hero.ladder.active and not hero.ladder.from_water,"mount rail from the deck")
	if not hero.ladder.active:return
	await walk_to(func():return not hero.ladder.active,350,KEY_S)
	await picture("off_petrel",22)
	expect(hero.swim.active and not hero.ladder.active,"drop into the open water")
	expect(SoundEngine.beds.bilge.volume_db< -18. and SoundEngine.beds.surf.volume_db> -7.,"back in the breakers")

func swim_to_station()->void:
	var post:=world.soundings
	if not await board_from_shore(GameData.roads[4][-1],GameData.POI.soundings.pos,post.ladder):return
	if not await walk_segment(post,-4.68,1.388,"pass the storm door"):return
	if not await walk_segment(post,-1.874,2.813,"reach the isolator"):return
	var panel=game._find_nearest_interactable()
	expect(panel!=null and panel.action=="soundings","only the local desk responds")
	hero.cam_pitch=-.196
	hero.cam_yaw=post.rotation.y+PI
	tap_use()
	for j in 58:await get_tree().physics_frame
	var direction:=post.receiver.global_basis.z
	var sweep:Vector2=post.display.get_shader_parameter("beam")
	expect(GameData.flags.has("soundings") and post.power>.98 and Vector2(direction.x,direction.z).distance_to(sweep)<.0001,"align sweep with the driven aerial")
	await picture("live_watch",22)
	set_atmosphere(21.3,0)
	for j in 4:await get_tree().physics_frame
	expect(post.spills.size()==13 and post.spills[5].visible and post.spills[5].get_parent()==post.floats[5],"buoy lamps follow the tide after dark")
	tap_use()
	for j in 58:await get_tree().physics_frame
	expect(not GameData.flags.has("soundings") and post.power==.0 and post.lights[0].emission_energy_multiplier==.0 and not post.spills[5].visible,"kill power to every lamp")
	set_atmosphere(10.8,0)
	tap_use()
	if not await walk_segment(post,-4.68,1.091,"leave the chart table"):return
	if not await walk_segment(post,-4.68,-4.331,"clear the open door"):return
	# Pass the ends of the three deck pipes before turning in between
	# the mooring post and the stair rail.
	if not await walk_segment(post,7.367,-4.331,"past the pipe rack"):return
	for aim in [[9.121,-3.344],[9.121,-1.689],[1.942,-1.7],[1.924,1.382]]:
		if not await walk_segment(post,aim[0],aim[1],"take the outside stair"):return
	expect(absf(post.to_local(hero.position).y-post.DECK)<.14,"weather deck reached on foot")
	hero.cam_yaw=post.rotation.y+PI*.53
	hero.cam_pitch=.729
	await picture("sky_rail",13)
	# At the edge of the platform the railing is between the shoulder
	# camera and the mast. Check the same look from the player's eyes.
	tap_use(KEY_V)
	var target:=post.receiver.global_position+Vector3.UP*.76
	var ray:=target-hero.position-Vector3.UP*1.632
	hero.cam_yaw=atan2(-ray.x,-ray.z)
	hero.cam_pitch=atan2(ray.y,Vector2(ray.x,ray.z).length())
	await picture("sky_dish",19)
	var frame:=get_viewport().get_visible_rect().grow(-83.)
	expect(hero.first_person and not hero.camera.is_position_behind(target) and frame.has_point(hero.camera.unproject_position(target)),"look up at the working dish from inside the rail")

func _ready() -> void:
	var args:=OS.get_cmdline_user_args()
	if args.has("--clearance"):
		await get_tree().physics_frame
		salt_clearance()
		ravine_clearance()
		await haul_clearance()
		mill_clearance()
		cabin_clearance()
		inlet_clearance()
		coast_watch_clearance()
		region_check()
		print("CLEARANCE failures=",failures)
		game.close_game(1 if failures else 0)
		return
	if args.has("--photos"):
		await stills(args.slice(args.find("--photos")+1))
		return
	if args.has("--roads"):
		await road_check()
		print("ROADS failures=",failures)
		game.close_game(1 if failures else 0)
		return
	if OS.get_cmdline_user_args().has("--maps"):
		await maps()
		print("MAPS failures=",failures)
		game.close_game(1 if failures else 0)
		return
	var towns := OS.get_cmdline_user_args().has("--towns")
	var walk := OS.get_cmdline_user_args().has("--walk")
	var pier := OS.get_cmdline_user_args().has("--pier")
	var weather:=OS.get_cmdline_user_args().has("--weather")
	var desert:=OS.get_cmdline_user_args().has("--south")
	var outposts:=OS.get_cmdline_user_args().has("--frontier")
	var people:=OS.get_cmdline_user_args().has("--people")
	if not towns and not walk and not pier and not weather and not desert and not outposts and not people:
		await picture("lookout",65)
	GameData.in_tank = false
	hero.camera.current = true
	hero.first_person = true
	if args.has("--heliostat"):
		await visit_mirror_field()
		print("HELIOSTAT failures=",failures)
		game.close_game(1 if failures else 0)
		return
	if args.has("--submarine"):
		await board_petrel()
		print("SUBMARINE failures=",failures)
		game.close_game(1 if failures else 0)
		return
	if args.has("--buoys"):
		await swim_to_station()
		print("BUOYS failures=",failures)
		game.close_game(1 if failures else 0)
		return
	if OS.get_cmdline_user_args().has("--bakery"):
		await bakery_walk()
		print("BAKERY failures=",failures)
		game.close_game(1 if failures else 0)
		return
	if OS.get_cmdline_user_args().has("--spring"):
		await spring_walk()
		print("SPRING failures=",failures)
		game.close_game(1 if failures else 0)
		return
	if OS.get_cmdline_user_args().has("--weaver"):
		await weaver_walk()
		print("WEAVER failures=",failures)
		game.close_game(1 if failures else 0)
		return
	if OS.get_cmdline_user_args().has("--cover"):
		await cover_photo()
		print("COVER failures=",failures)
		game.close_game(1 if failures else 0)
		return
	if OS.get_cmdline_user_args().has("--yards"):
		await machine_yard()
		print("YARDS failures=",failures)
		game.close_game(1 if failures else 0)
		return
	if OS.get_cmdline_user_args().has("--mine"):
		await underground_walk()
		print("MINE failures=",failures)
		game.close_game(1 if failures else 0)
		return
	if OS.get_cmdline_user_args().has("--rounds"):
		await rounds()
		await passing_in_town()
		print("ROUNDS failures=",failures)
		game.close_game(1 if failures else 0)
		return
	if OS.get_cmdline_user_args().has("--voices"):
		await conversations()
		print("VOICES failures=",failures)
		game.close_game(1 if failures else 0)
		return
	if OS.get_cmdline_user_args().has("--city"):
		await old_city()
		print("CITY failures=",failures)
		game.close_game(1 if failures else 0)
		return
	if OS.get_cmdline_user_args().has("--hotel"):
		await hotel_walk()
		print("HOTEL failures=",failures)
		game.close_game(1 if failures else 0)
		return
	if OS.get_cmdline_user_args().has("--tram"):
		await tram_line()
		print("TRAM failures=",failures)
		game.close_game(1 if failures else 0)
		return
	if OS.get_cmdline_user_args().has("--arcade"):
		await gallery()
		print("ARCADE failures=",failures)
		game.close_game(1 if failures else 0)
		return
	if OS.get_cmdline_user_args().has("--post"):
		await post_office()
		print("POST failures=",failures)
		game.close_game(1 if failures else 0)
		return
	if OS.get_cmdline_user_args().has("--press"):
		await printworks()
		print("PRESS failures=",failures)
		game.close_game(1 if failures else 0)
		return
	if OS.get_cmdline_user_args().has("--mirror"):
		await barber_mirror()
		print("MIRROR failures=",failures)
		game.close_game(1 if failures else 0)
		return
	if OS.get_cmdline_user_args().has("--studio"):
		await photographers()
		print("STUDIO failures=",failures)
		game.close_game(1 if failures else 0)
		return
	if OS.get_cmdline_user_args().has("--keel"):
		await tavern()
		print("KEEL failures=",failures)
		game.close_game(1 if failures else 0)
		return
	if OS.get_cmdline_user_args().has("--boulevard"):
		await traffic()
		print("BOULEVARD failures=",failures)
		game.close_game(1 if failures else 0)
		return
	if OS.get_cmdline_user_args().has("--coast"):
		await coast_walk()
		print("COAST failures=",failures)
		game.close_game(1 if failures else 0)
		return
	if OS.get_cmdline_user_args().has("--bell"):
		await watch_bell()
		print("BELL failures=",failures)
		game.close_game(1 if failures else 0)
		return
	if OS.get_cmdline_user_args().has("--tide"):
		await tide()
		print("TIDE failures=",failures)
		game.close_game(1 if failures else 0)
		return
	if OS.get_cmdline_user_args().has("--marsh"):
		await lakeside()
		print("MARSH failures=",failures)
		game.close_game(1 if failures else 0)
		return
	if OS.get_cmdline_user_args().has("--lantern"):
		await tower_walk()
		print("LANTERN failures=",failures)
		game.close_game(1 if failures else 0)
		return
	if OS.get_cmdline_user_args().has("--spillway"):
		await spillcheck()
		print("SPILLWAY failures=",failures)
		game.close_game(1 if failures else 0)
		return
	if OS.get_cmdline_user_args().has("--instruments"):
		await dial_check()
		print("INSTRUMENTS failures=",failures)
		game.close_game(1 if failures else 0)
		return
	if OS.get_cmdline_user_args().has("--rim"):
		await faults()
		print("RIM failures=",failures)
		game.close_game(1 if failures else 0)
		return
	if OS.get_cmdline_user_args().has("--airlift"):
		await freighter()
		print("AIRLIFT failures=",failures)
		game.close_game(1 if failures else 0)
		return
	if OS.get_cmdline_user_args().has("--headlands"):
		await headlands()
		print("HEADLANDS failures=",failures)
		game.close_game(1 if failures else 0)
		return
	if OS.get_cmdline_user_args().has("--grid"):
		await transmission()
		print("GRID failures=",failures)
		game.close_game(1 if failures else 0)
		return
	if OS.get_cmdline_user_args().has("--plates"):
		await manual_plates()
		print("PLATES failures=",failures)
		game.close_game(1 if failures else 0)
		return
	if OS.get_cmdline_user_args().has("--ambulance"):
		await ward()
		print("AMBULANCE failures=",failures)
		game.close_game(1 if failures else 0)
		return
	if OS.get_cmdline_user_args().has("--materials"):
		await contact_surfaces()
		print("MATERIALS failures=",failures)
		game.close_game(1 if failures else 0)
		return
	if OS.get_cmdline_user_args().has("--cider"):
		await ice_house()
		print("CIDER failures=",failures)
		game.close_game(1 if failures else 0)
		return
	if OS.get_cmdline_user_args().has("--stars"):
		await navigator()
		print("STARS failures=",failures)
		game.close_game(1 if failures else 0)
		return
	if OS.get_cmdline_user_args().has("--bearings"):
		await optical_axis()
		print("BEARINGS failures=",failures)
		game.close_game(1 if failures else 0)
		return
	if OS.get_cmdline_user_args().has("--performance"):
		await scene_cost()
		print("PERFORMANCE failures=",failures)
		game.close_game(1 if failures else 0)
		return
	if OS.get_cmdline_user_args().has("--watch"):
		await armourer()
		print("WATCH failures=",failures)
		game.close_game(1 if failures else 0)
		return
	if OS.get_cmdline_user_args().has("--loft"):
		await service_lift()
		print("LOFT failures=",failures)
		game.close_game(1 if failures else 0)
		return
	if OS.get_cmdline_user_args().has("--dispatch"):
		await dispatch()
		print("DISPATCH failures=",failures)
		game.close_game(1 if failures else 0)
		return
	if OS.get_cmdline_user_args().has("--foundry"):
		await foundry()
		print("FOUNDRY failures=",failures)
		game.close_game(1 if failures else 0)
		return
	if OS.get_cmdline_user_args().has("--ward"):
		await medic()
		print("WARD failures=",failures)
		game.close_game(1 if failures else 0)
		return
	if OS.get_cmdline_user_args().has("--exchange"):
		await courtyard()
		print("EXCHANGE failures=",failures)
		game.close_game(1 if failures else 0)
		return
	if OS.get_cmdline_user_args().has("--pressure"):
		await washroom()
		print("PRESSURE failures=",failures)
		game.close_game(1 if failures else 0)
		return
	if OS.get_cmdline_user_args().has("--canyon"):
		await ravine_views()
		print("CANYON failures=",failures)
		game.close_game(1 if failures else 0)
		return
	if OS.get_cmdline_user_args().has("--tramway"):
		await ore_line()
		print("TRAMWAY failures=",failures)
		game.close_game(1 if failures else 0)
		return
	if OS.get_cmdline_user_args().has("--mill"):
		await mill_walk()
		print("MILL failures=",failures)
		game.close_game(1 if failures else 0)
		return
	if OS.get_cmdline_user_args().has("--garden"):
		await roof_trip()
		print("GARDEN failures=",failures)
		game.close_game(1 if failures else 0)
		return
	if OS.get_cmdline_user_args().has("--granary"):
		await granary()
		print("GRANARY failures=",failures)
		game.close_game(1 if failures else 0)
		return
	if OS.get_cmdline_user_args().has("--cinema"):
		await cinema_walk()
		print("CINEMA failures=",failures)
		game.close_game(1 if failures else 0)
		return
	if OS.get_cmdline_user_args().has("--boarding"):
		await boarding()
		print("BOARDING failures=",failures)
		game.close_game(1 if failures else 0)
		return
	if OS.get_cmdline_user_args().has("--quarry"):
		await quarry()
		print("QUARRY failures=",failures)
		game.close_game(1 if failures else 0)
		return
	if OS.get_cmdline_user_args().has("--patrol"):
		await patrol()
		print("PATROL failures=",failures)
		game.close_game(1 if failures else 0)
		return
	if OS.get_cmdline_user_args().has("--machinery"):
		await machinery()
		print("MACHINERY failures=",failures)
		game.close_game(1 if failures else 0)
		return
	if OS.get_cmdline_user_args().has("--works"):
		await works()
		print("WORKS failures=",failures)
		game.close_game(1 if failures else 0)
		return
	if OS.get_cmdline_user_args().has("--night"):
		await nightfall()
		print("NIGHT failures=",failures)
		game.close_game(1 if failures else 0)
		return
	if OS.get_cmdline_user_args().has("--rooms"):
		await interiors()
		print("ROOMS failures=",failures)
		game.close_game(1 if failures else 0)
		return
	if OS.get_cmdline_user_args().has("--forest"):
		await forest()
		print("FOREST failures=",failures)
		game.close_game(1 if failures else 0)
		return
	if people:
		await residents()
		print("PEOPLE failures=",failures)
		game.close_game(1 if failures else 0)
		return
	if outposts:
		await frontier()
		await canteen()
		print("FRONTIER failures=",failures)
		game.close_game(1 if failures else 0)
		return
	if desert:
		await south()
		print("SOUTH failures=",failures)
		game.close_game(1 if failures else 0)
		return
	if weather:
		await weather_check()
		print("WEATHER failures=",failures)
		game.close_game(1 if failures else 0)
		return
	if pier:
		await wharf()
		print("PIER failures=",failures)
		game.close_game(1 if failures else 0)
		return
	if walk:
		await upstairs()
		print("WALK failures=",failures)
		game.close_game(1 if failures else 0)
		return
	if towns:
		await across_street()
		print("TOWNS failures=",failures)
		game.close_game(1 if failures else 0)
		return
	await shore("reservoir",-120,-26,9,-6,0)
	await shore("cascade",-89,-29,33,-14,1)
	await shore("cascade_rain",-89,-29,33,-14,4)
	await shore("bank",-120,-28,12,-32,0)
	await shore("cargo",-256,2,62,.081,0)
	await shore("strand",-265,-1,48,5,0)
	await shore("surf",-270,11,98,-8,0)
	await shore("west",-265,11,65,-7,1)
	await shore("rain",-270,11,81,-13,4)
	print("SURVEY failures=",failures)
	game.close_game(1 if failures else 0)
