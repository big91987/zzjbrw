extends Node

## The two slots have independent backups. The optional contact print is
## stored along with the same journey, never in a shared external file.
## An ordinary scene reload reconstructs shops, actors, loot and collision.
const Studio:=preload("res://scripts/studio.gd")
const AUTO:="road"
const MANUAL:="journal"
const COUNTERS:=["hero_lv","hero_exp","hero_hp","gold","kills","tank_sp","capsules","ampoules","armor_packs","weather_index"]
const FLAGS:={
	"ore":["bucket","carried","spent"],"casting":[true],"watch":[true],"soundings":[true],"solar":[true],
	"breach":[true],"boss_mane":[true],"ribbon":[true],"fort_aid":[true],"fort_gold":[true],
	"boss_cannon":[true],"boss_shark":[true],"bread":[true],"pharmacy":[true],"power":[true],"last_bus":[true],"ticket":[true],"beacon":[true],"reserve":[true],"flight":[true],
	"mail":["desk","bag","received"],"baggage":["key","open","collected"],"pump":["cargo","restored"]
}
var folder:="user://"
var testing:=false
var initial:Dictionary
var requested:Variant
var notice:=""

func _ready()->void:
	initial=_stats()
	var args:=OS.get_cmdline_user_args()
	testing=OS.get_cmdline_args().has("--script") or args.has("--survey") or args.has("--drive-check") or args.has("--startup-check") or args.has("--capture-shots")
	if testing:
		# Never read or overwrite a player's progress from a QA run.
		folder=""
		if args.has("--journey") or args.has("--vaulting") or args.has("--heading") or args.has("--handling"):
			folder="user://check_%d_%d/"%[OS.get_process_id(),Time.get_ticks_usec()]
			if DirAccess.make_dir_absolute(folder)!=OK:
				folder=""
				push_error("Cannot create isolated save directory")

	GameData.prefs.read(folder)

func _stats()->Dictionary:
	var data:={"flags":GameData.flags,"inventory":GameData.inventory,"equipped":GameData.equipped,
		"boost":GameData.boost,"time_of_day":GameData.time_of_day}
	for key in COUNTERS:data[key]=GameData.get(key)
	return data.duplicate(true)

func _number(v:Variant,lo:float,hi:float)->bool:
	return (v is int or v is float) and is_finite(v) and v>=lo and v<=hi

func _valid(data:Variant)->bool:
	if not data is Dictionary or data.get("version")!=1:return false
	if not data.get("stats") is Dictionary or not data.get("when") is String:return false
	if data.has("portrait"):
		if not data.portrait is String or Studio.pixels(data.portrait).is_empty():return false
	var stats:Dictionary=data.stats
	if not stats.has("ampoules"):stats.ampoules=0
	for key in COUNTERS:
		if not _number(stats.get(key),0.,2147483647.) or int(stats[key])!=stats[key]:return false
		stats[key]=int(stats[key])
	if stats.hero_lv<18 or stats.hero_lv>10000 or stats.hero_hp<1 or stats.hero_hp>210+(stats.hero_lv-18)*16:return false
	if stats.tank_sp>GameData.tank_msp or stats.weather_index>=GameData.WEATHERS.size():return false
	if not _number(stats.get("boost"),0.,GameData.boost_max) or not _number(stats.get("time_of_day"),0.,24.):return false
	if not stats.get("flags") is Dictionary:return false
	for flag in stats.flags:
		if flag=="coat" and stats.flags[flag] is String and GameData.COATS.has(stats.flags[flag]):continue
		if not FLAGS.has(flag) or stats.flags[flag] not in FLAGS[flag]:return false
	if stats.flags.has("ore") and not stats.flags.has("reserve"):return false
	if stats.ampoules>3 or stats.ampoules>0 and not stats.flags.has("fort_aid"):return false
	if stats.flags.has("breach") and not stats.flags.has("boss_shark"):return false
	if not stats.flags.has("breach") and (stats.flags.has("boss_mane") or stats.flags.has("fort_aid") or stats.flags.has("fort_gold")):return false
	if stats.flags.has("ribbon") and not stats.flags.has("boss_mane"):return false
	if stats.flags.has("breach")!=data.has("mane"):return false
	if data.has("mane"):
		var guard=data.mane
		if not guard is Dictionary or not guard.get("repair_used") is bool:return false
		if not _number(guard.get("x"),-31.25,31.25) or not _number(guard.get("z"),-37.5,37.5):return false
		for key in ["yaw","turret"]:
			if not _number(guard.get(key),-TAU,TAU):return false
		if not _number(guard.get("hp"),0.,GameData.ENEMIES.mane.hp) or int(guard.hp)!=guard.hp:return false
		guard.hp=int(guard.hp)
		if stats.flags.has("boss_mane")!=(guard.hp==0):return false
		if not _number(guard.get("repairing"),.0,2.362):return false
		if guard.repairing>0. and (not guard.repair_used or guard.hp==0):return false
	if stats.flags.has("ticket") and not stats.flags.has("last_bus"):return false
	if (stats.flags.has("last_bus") or stats.flags.has("beacon")) and not stats.flags.has("power"):return false
	if not stats.get("inventory") is Dictionary or not stats.get("equipped") is Dictionary:return false
	for kind in GameData.CATALOG:
		var stock=stats.inventory.get(kind)
		if not stock is Dictionary or not stock.has(stats.equipped.get(kind)):return false
		for id in stock:
			if not GameData.CATALOG[kind].has(id):return false
			var cap:int=GameData.CATALOG[kind][id].get("ammo",-1)
			if not _number(stock[id],mini(cap,0),cap) or int(stock[id])!=stock[id]:return false
			stock[id]=int(stock[id])
	if not data.has("view") and data.get("optics") is bool:
		data.view="OPTICS" if data.optics else "CHASE"
	if not data.get("view") is String or not TankController.View.has(data.view):return false
	if data.has("sight_fov") and not _number(data.sight_fov,TankController.SIGHT_MIN,TankController.SIGHT_MAX):return false
	for key in ["in_tank","lamp","torch","first_person","drawn","cycle","crouched"]:
		if not data.get(key) is bool:return false
	for key in ["tank_dirt","bike_dirt"]:
		if not _number(data.get(key,.0),.0,1.):return false
	for key in ["tank","foot"]:
		var at=data.get(key)
		if not at is Array or at.size()!=7:return false
		for v in at:
			if not _number(v,-10000.,10000.):return false
		if absf(at[0])>GameData.HALF_WORLD or absf(at[2])>GameData.HALF_WORLD:return false
		if at[1]<-5. and (key!="foot" or not WorldBuilder.Mine.on_level(Vector3(at[0],at[1],at[2]))):return false
		if at[1]>132. or absf(at[5])>FootController.PITCH_LIMIT+.001 or at[6]<1. or at[6]>32.:return false
	if data.has("bike"):
		var bike=data.bike
		if not bike is Dictionary or not bike.get("riding") is bool or not bike.get("lamp") is bool:return false
		if data.in_tank and bike.riding:return false
		if not _number(bike.get("yaw"),-TAU,TAU) or not _number(bike.get("distance"),2.,9.):return false
		if not _number(bike.get("y"),-5.,132.):return false
		if not _number(bike.get("odometer",0.),0.,1.e12):return false
		for key in ["x","z"]:
			if not _number(bike.get(key),-GameData.HALF_WORLD,GameData.HALF_WORLD):return false
	# Array membership in Godot distinguishes ints from floats. JSON converts
	# both to floats, whereas the shoulder is initially assigned in code.
	if data.get("destination")=="pin":
		if not data.get("pin") is Array or data.pin.size()!=2:return false
		for n in data.pin:
			if not _number(n,-GameData.TRAVEL_LIMIT,GameData.TRAVEL_LIMIT):return false
	return data.get("destination") is String and _number(data.get("shoulder"),-1.,1.) and absf(data.shoulder)==1.

func _read(path:String)->Dictionary:
	if not FileAccess.file_exists(path):return {}
	var file:=FileAccess.open(path,FileAccess.READ)
	if not file or file.get_length()>65536:return {}
	var document:=JSON.new()
	if document.parse(file.get_as_text())!=OK or not _valid(document.data):return {}
	return document.data

func read_slot(slot:String)->Dictionary:
	if folder.is_empty():return {}
	var path:=folder+slot+".json"
	var data:=_read(path)
	if data.is_empty():
		data=_read(path+".bak")
		if not data.is_empty():data.recovered=true
	return data

# Derive region and bearing from the actual saved actor. Older records
# and recovered copies have the same coordinates, so no thumbnail or slot
# metadata can get out of sync with the journey on disk.
func region(at:Vector3)->Dictionary:
	if WorldBuilder.Mine.underground(at) and at.y<1.42:
		return {"id":"mine","name":"南井","side":"井下矿道"}
	var p:=Vector2(at.x,at.z)
	var closest:=""
	var near:=INF
	for id in GameData.POI:
		var distance:=p.distance_to(GameData.POI[id].pos)
		if distance<near:
			closest=id
			near=distance
	var place:Dictionary=GameData.POI[closest]
	var side:=""
	if near>place.radius:
		var delta:Vector2=p-place.pos
		var compass:=posmod(roundi(atan2(delta.x,-delta.y)*4./PI),8)
		side="%s  %d 米"%[["北","东北","东","东南","南","西南","西","西北"][compass],roundi(near)]
	return {"id":closest,"name":place.name,"side":side}

func saved_region(data:Dictionary)->Dictionary:
	var bike:Dictionary=data.get("bike",{})
	if bike.get("riding",false):return region(Vector3(bike.x,bike.y,bike.z))
	var point:Array=data.tank if data.in_tank else data.foot
	return region(Vector3(point[0],point[1],point[2]))

func _pose(actor,at:Vector3)->Array:
	return [at.x,at.y,at.z,wrapf(actor.yaw,-PI,PI),wrapf(actor.cam_yaw,-PI,PI),actor.cam_pitch,actor.cam_dist]

func save(game,slot:String)->bool:
	if folder.is_empty():return false
	var hero:FootController=game.foot
	var tank:TankController=game.tank
	var bike:Courier=game.bike
	var foot_pos:=hero.position
	if not hero.swim.active and (hero.vault.active or not hero.is_on_floor()) and hero.last_grounded!=Vector3.INF:foot_pos=hero.last_grounded
	if hero.ladder.active:foot_pos=hero.ladder.saved_landing()
	var lift=game.world.occupied_lift()
	if lift:foot_pos=lift.saved_landing()
	var data:={"version":1,"when":Time.get_datetime_string_from_system(false,true),
		"tank_dirt":tank.tread.dirt,"bike_dirt":bike.tread.dirt,
		"stats":_stats(),"tank":_pose(tank,tank.position),"foot":_pose(hero,foot_pos),
		"bike":{"x":bike.position.x,"y":bike.position.y,"z":bike.position.z,"yaw":bike.rotation.y,
			"riding":bike.occupied,"lamp":bike.lamp.visible,"distance":bike.camera_distance,"odometer":bike.odometer},
		"in_tank":GameData.in_tank,"drawn":GameData.weapon_drawn,"cycle":game.cycle_time,
		"lamp":tank.hull.lights[0].visible,"torch":hero.torch.visible,"first_person":hero.first_person,
		"crouched":hero.crouch>.01,"view":TankController.View.find_key(tank.view),"sight_fov":tank.sight_fov,"shoulder":hero.shoulder,
		"destination":game.hud.field_map.goal.get("id","")}
	if game.hud.studio.portrait!="":data.portrait=game.hud.studio.portrait
	if data.destination=="pin":
		var at:Vector2=game.hud.field_map.goal.pos
		data.pin=[at.x,at.y]
	if GameData.flags.has("breach"):data.mane=game.combat.mane.record()
	if not _valid(data):return false
	var path:=folder+slot+".json"
	var tmp:=path+".tmp"
	var file:=FileAccess.open(tmp,FileAccess.WRITE)
	if not file:return false
	file.store_string(JSON.stringify(data,"",true,true))
	file.flush()
	var ok:=file.get_error()==OK
	file.close()
	if not ok or _read(tmp).is_empty():return false
	# Do not replace the last good backup with a damaged primary file.
	if not _read(path).is_empty():
		if DirAccess.copy_absolute(path,path+".bak.tmp")!=OK:return false
		if DirAccess.rename_absolute(path+".bak.tmp",path+".bak")!=OK:return false
	return DirAccess.rename_absolute(tmp,path)==OK

func begin()->Dictionary:
	notice=""
	var data:Dictionary
	if requested!=null:
		data=requested
		requested=null
	else:
		data=read_slot(AUTO)
		if data.is_empty():data=read_slot(MANUAL)
	if data.get("recovered",false):notice="已从上一次完整记录恢复行程"
	elif not data.is_empty():notice="已接续行程   "+data.when
	elif not folder.is_empty() and FileAccess.file_exists(folder+AUTO+".json"):notice="记录无法读取，已从水库出发"
	var stats:Dictionary=data.get("stats",initial).duplicate(true)
	for key in initial:GameData.set(key,stats[key])
	GameData.hero_mhp=210+(GameData.hero_lv-18)*16
	GameData.in_tank=true
	GameData.weapon_drawn=false
	return data

func _landing(actor:CharacterBody3D,collider:CollisionShape3D,pos:Vector3,lift:float)->Vector3:
	# Also used after a map update. A floor can be a pier, an upstairs room
	# or a platform above a lake. Terrain height alone cannot relocate a player.
	# Old saves could be parked in the valley before the grain yard was built.
	if not GameData.flags.has("breach") and actor.world.fort.inside(pos):return Vector3.INF
	var space:=actor.get_world_3d().direct_space_state
	var ground:=space.intersect_ray(PhysicsRayQueryParameters3D.create(
		pos+Vector3.UP*.42,pos-Vector3.UP*1.67,1))
	var submerged:bool=actor is FootController and pos.y<actor.world.water_y and not WorldBuilder.Mine.underground(pos)
	if submerged:
		# Keep the world position on a lake. An empty downward ray is
		# expected where the bottom is beyond the reach of a standing man.
		var afloat:float=actor.world.water_y-actor.swim.DRAFT
		if pos.y<afloat-.8 or actor.world.height_at(pos.x,pos.z)>actor.world.water_y+.051:return Vector3.INF
		pos.y=afloat
		if ground:pos.y=maxf(pos.y,ground.position.y)
	else:
		if not ground or ground.normal.y<.52:return Vector3.INF
		if ground.position.y<.57 and not (actor is FootController and WorldBuilder.Mine.on_level(pos)):return Vector3.INF
		# A moving deck need not be at exactly the phase saved last night.
		if actor is FootController and ground.collider is AnimatableBody3D:
			pos.y=ground.position.y
	var q:=PhysicsShapeQueryParameters3D.new()
	q.shape=collider.shape
	q.collision_mask=actor.collision_mask
	# The bike will be validated against the restored tank after this.
	if actor is TankController:q.collision_mask&=~Courier.LAYER
	q.transform=Transform3D(actor.basis,pos+Vector3.UP*lift)*collider.transform
	return pos if space.intersect_shape(q,1).is_empty() else Vector3.INF

func prepare_landing(world:WorldBuilder,data:Dictionary)->void:
	if not data.in_tank and not data.get("bike",{}).get("riding",false):
		var at:Array=data.foot
		var start:=Vector3(at[0],at[1],at[2])
		if WorldBuilder.Mine.on_level(start):world.mine.dock(true)
		world.ropeway.restore(start)
		# physics_frame fires before the step. Let the cabin complete a
		# full tick before looking for the floor at its new station.
		await get_tree().physics_frame
	await get_tree().physics_frame

func restore(game,data:Dictionary)->void:
	if data.is_empty():return
	if data.has("portrait"):game.hud.studio.hang(data.portrait)
	var tank:TankController=game.tank
	var foot:FootController=game.foot
	var at:Array=data.tank
	var parked:=Vector3(at[0],at[1],at[2])
	var initial_yaw:=tank.yaw
	tank.rotation.y=at[3]
	parked=_landing(tank,tank.get_child(0),parked,.16)
	if parked.is_finite():
		tank.position=parked+Vector3.UP*.026
		tank.yaw=at[3]
		tank.cam_yaw=at[4]
		tank.cam_pitch=at[5]
		tank.cam_dist=at[6]
		tank.view=TankController.View[data.view]
		tank.sight_fov=data.get("sight_fov",tank.sight_fov)
	else:
		tank.rotation.y=initial_yaw
		notice="停车位置已被占用，战车已移至水库西岸"
	tank.park_tracks()
	tank.tread.dirt=data.get("tank_dirt",.0)
	game.bike.tread.dirt=data.get("bike_dirt",.0)
	tank.hull.set_lights(data.lamp)
	tank.cam_pivot.position=tank.position+Vector3.UP*3.04
	tank.cam_pivot.rotation=Vector3(tank.cam_pitch,tank.cam_yaw,0)
	tank.camera.frame(.001 if tank.view!=TankController.View.CHASE else tank.cam_dist)
	game.cycle_time=data.cycle
	foot.torch.visible=data.torch
	foot.first_person=data.first_person
	foot.shoulder=data.shoulder
	foot.shoulder_blend=data.shoulder
	var bike:Courier=game.bike
	if data.has("bike"):
		var state:Dictionary=data.bike
		bike.odometer=state.get("odometer",.0)
		var place:=Vector3(state.x,state.y,state.z)
		bike.rotation.y=state.yaw
		place=_landing(bike,bike.get_child(0),place,.094)
		if place.is_finite():
			bike.position=place+Vector3.UP*.02
			bike.camera_distance=state.distance
			bike.set_lamp(state.lamp)
			if state.riding:
				GameData.in_tank=false
				foot.activate_at(place,state.yaw,true)
				foot.camera.current=true
				bike.mount(true)
				foot.cam_yaw=data.foot[4]
				foot.cam_pitch=data.foot[5]
		else:
			bike.home()
			notice="原停车点不再安全，摩托已送回拉多维修车库"
	if not data.in_tank and not data.get("bike",{}).get("riding",false):
		at=data.foot
		var start:=Vector3(at[0],at[1],at[2])
		foot.activate_at(start,at[3],true)
		if data.crouched:foot._crouch(1.,true)
		var deck:=_landing(foot,foot.capsule,start,.04)
		if deck.is_finite():
			foot.position.y=deck.y+.05
			foot.cam_yaw=at[4]
			foot.cam_pitch=at[5]
			foot.cam_dist=at[6]
			foot.swim.measure(foot,.0,true)
			GameData.weapon_drawn=data.drawn and foot.swim.free_hands()
			GameData.in_tank=false
			foot.camera.current=true
		else:
			game.world.mine.dock(false)
			foot.deactivate()
			notice="落脚点已被占用，已返回战车"
	game.hud.field_map.restore_course(data.destination,tank.position,foot.position,data.get("pin",[]) if data.destination=="pin" else [])
	GameData.notify_stats()
