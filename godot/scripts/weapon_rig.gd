extends Node3D

## One weapon and grip frame shared by both shoulder cameras and the driver rig.
const FIT := {
	"revolver":{"front":-.259,"height":.047,"sight":.0825,"action":"Cylinder"},
	"shotgun":{"front":-.716,"height":.05,"sight":.091,"action":"Pump","stock":"ShotgunStock"},
	"rifle":{"front":-.608,"height":.043,"sight":.129,"action":"Magazine","stock":"RifleStock"},
	"rail_p":{"front":-.705,"height":.058,"sight":.149,"action":"Cell","stock":"CoilStock"}
}
var actor
var combat
var body:MeshInstance3D
var gun:Node3D
var action:Node3D
var flash:=OmniLight3D.new()
var flame:=MeshInstance3D.new()
var id:=""
var cycle:=0.
var reload_left:=0.
var kick:=0.
var kick_speed:=0.
var slide:=0.
var drawn:=0.
var close_wall:=0.
var blocked:=false
var muzzle:=Vector3.ZERO
var aim_point:=Vector3.ZERO
var hands:=[Vector3.ZERO,Vector3.ZERO]
var round_index:=0
var time:=0.
var recoil_pitch:=0.
var pumped:=true
var emptied:=0
var grip_indices:Array[int]=[]
var holster:Node3D
# Fractions of a draw. The left palm meets the gun once it clears the belt.
const TAKE_GRIP:=.258
const BRACE:=.756
const ON_TARGET:=.82
var wobble:=Vector2.ZERO
var first:=false
var full_size:=Node3D.new()

static func prepared_kit(path:="res://assets/field_kit.glb")->Node3D:
	var kit:=(load(path) as PackedScene).instantiate()
	var materials:={}
	for part in kit.get_children():
		for index in part.mesh.get_surface_count():
			var src:StandardMaterial3D=part.mesh.surface_get_material(index)
			var key:=src.resource_name
			if part.name=="Goggles" and key in ["ruby","visor"]:
				var lens:=ShaderMaterial.new()
				lens.shader=preload("res://shaders/goggles.gdshader")
				lens.set_shader_parameter("ruby",key=="ruby")
				part.set_surface_override_material(index,lens)
				continue
			if key=="optic":
				if not materials.has(key):
					var glass:=ShaderMaterial.new()
					glass.shader=preload("res://shaders/sight_glass.gdshader")
					materials[key]=glass
				part.set_surface_override_material(index,materials[key])
				continue
			if not materials.has(key):
				var m:=ShaderMaterial.new()
				m.shader=preload("res://shaders/kit.gdshader")
				var steel:=key in ["nickel","silver","brass","copper","gunmetal","blued","charcoal","visor"]
				m.set_shader_parameter("base",src.albedo_color)
				m.set_shader_parameter("metal",.714 if key=="silver" else .871 if steel else (.398 if key in ["red","patina","ruby"] else .037))
				m.set_shader_parameter("polish",.163 if key in ["visor","skyglass","lampglass","ruby"] else (.336 if steel else (.481 if key=="wood" else .767)))
				m.set_shader_parameter("enamel",.257 if key in ["blued","wood","patina","skyglass","ruby"] else 0.)
				m.set_shader_parameter("walnut",key in ["wood","ebony"])
				m.set_shader_parameter("checkering",key=="ebony")
				m.set_shader_parameter("light",{"glow":2.3,"bead":2.3,"wick":3.6,"lampglass":1.78}.get(key,.0))
				m.set_shader_parameter("scuffs",load("res://assets/textures/rust_coarse_01/roughness.jpg"))
				if key in ["hide","leather","oxblood","wood","ebony"]:
					m.set_shader_parameter("fibers",load("res://assets/textures/leather_red_02/albedo.jpg") if key in ["hide","leather","oxblood"] else load("res://assets/textures/walnut_veneer/albedo.jpg"))
					if key in ["hide","leather","oxblood"]:
						m.set_shader_parameter("leather",true)
						m.set_shader_parameter("hide_relief",load("res://assets/textures/leather_red_02/normal.jpg"))
						m.set_shader_parameter("hide_gloss",load("res://assets/textures/leather_red_02/roughness.jpg"))
				else:m.set_shader_parameter("fibers",load("res://assets/people/residents/atlas/linen.jpg"))
				materials[key]=m
			part.set_surface_override_material(index,materials[key])
	return kit

static func stock_rack(shop:Node3D)->void:
	# All displayed weapons include their working grips, stocks and actions.
	var kit:=prepared_kit()
	var guns:=[["shotgun","rifle","shotgun"],["rail_p","rifle","rail_p"],["rifle","shotgun","rifle"]]
	for i in 3:
		for j in 3:
			var x:float=(i-1)*1.668-.129
			_display(kit,shop,guns[i][j],Vector3(x,1.461+j*.548,-3.232))
	for side in [-1.,1.]:
		for j in 3:
			_display(kit,shop,"revolver",Vector3(side*3.436-.109,1.395+j*.504,-3.227))
	kit.free()

static func exchange_stock(shop:Node3D,stores:Dictionary)->void:
	var kit:=prepared_kit()
	for h in [1.52,2.21]:
		_display(kit,shop,"rail_p",Vector3(-4.316,h,-4.383))
	kit.free()
	for spec in [["rail_t",Vector3(-2.582,2.623,-4.147),-PI*.5],["swarm",Vector3(4.317,2.523,-4.16),-2.281]]:
		var sample:=MeshInstance3D.new()
		sample.mesh=stores[spec[0]]
		sample.name=spec[0]
		sample.position=spec[1]
		sample.rotation.y=spec[2]
		sample.visibility_range_end=28.
		sample.visibility_range_end_margin=2.
		shop.add_child(sample)
		sample.set_instance_shader_parameter("raised",1.67)

static func _display(kit:Node3D,shop:Node3D,key:String,at:Vector3)->void:
	var mount:=display_model(kit,key)
	shop.add_child(mount)
	mount.position=at
	mount.rotation.y=-PI*.5
	for part in mount.get_children():
		part.visibility_range_end=18.
		part.visibility_range_end_margin=2.

static func display_model(kit:Node3D,key:String)->Node3D:
	var mount:=Node3D.new()
	for part_name in [key,FIT[key].action,FIT[key].get("stock","")]:
		if not part_name:continue
		var part:=kit.get_node(part_name).duplicate() as MeshInstance3D
		mount.add_child(part)
		if part_name=="Cylinder":part.position=Vector3(0,.031,-.027)
	return mount

func setup(owner_body,skel:Skeleton3D,driver:MeshInstance3D)->void:
	actor=owner_body
	combat=actor.combat
	body=driver
	for side in [".L",".R"]:
		var shape:=body.find_blend_shape_by_name("Grip"+side)
		assert(shape>=0)
		grip_indices.append(shape)
	var kit:=prepared_kit()
	var worn:={"Head":"BrowPlate","Chest":"Goggles","UpperArm.L":"ShoulderCord","UpperArm.R":"SleeveBadge","LowerArm.R":"Bracer","Hips":"Belt","LowerLeg.R":"Knee","LowerLeg.L":"Knee"}
	for bone in worn:
		var socket:=BoneAttachment3D.new()
		skel.add_child(socket)
		socket.bone_name=bone
		var accessory:=kit.get_node(worn[bone]).duplicate() as MeshInstance3D
		if worn[bone] in ["ShoulderCord","SleeveBadge","Bracer"]:
			# The armour was fitted over sleeves in the outstretched bind pose.
			accessory.basis=skel.get_bone_global_rest(skel.find_bone(bone)).basis.inverse()
		socket.add_child(accessory)
		if bone=="Hips":
			# Same revolver as in the hand. Match the holster in build_field_kit.
			holster=display_model(kit,"revolver")
			accessory.add_child(holster)
			var leather:=Transform3D(Basis(Vector3.RIGHT,-.197)*Basis(Vector3.BACK,-.079),Vector3(-.201,-.084,.004))
			holster.transform=leather*Transform3D(Basis(Vector3.UP,PI)*Basis(Vector3.RIGHT,-PI*.5),Vector3(-.007,.123,-.042))
	for part in kit.get_children():
		if part.name in worn.values():continue
		part.owner=null
		part.reparent(self,false)
		part.hide()
	kit.free()
	# First-person mesh scale is chosen for the sights. The same moving
	# parts at body scale must still be visible to other cameras.
	full_size.top_level=true
	add_child(full_size)
	for part in get_children():
		if part is MeshInstance3D and not part.name.ends_with("Sleeve"):
			var copy:=part.duplicate() as MeshInstance3D
			copy.layers=actor.BODY_LAYER
			full_size.add_child(copy)
			actor.body_shadow(copy)
	flash.omni_range=3.9
	add_child(flash)
	var spark:=SphereMesh.new()
	spark.height=.169
	spark.radius=.052
	spark.radial_segments=10
	spark.rings=4
	var hot:=StandardMaterial3D.new()
	hot.shading_mode=BaseMaterial3D.SHADING_MODE_UNSHADED
	hot.emission_enabled=true
	hot.emission_energy_multiplier=5.7
	spark.material=hot
	flame.mesh=spark
	flame.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	flame.rotation.x=PI*.5
	add_child(flame)
	_select(GameData.equipped.hand)
	stow()

func _select(key:String)->void:
	if gun:
		_reticle(0.)
		gun.hide()
	if action:action.hide()
	id=key
	gun=get_node(id)
	action=get_node(FIT[id].action)
	flash.light_color=Color("#8de9fc" if id=="rail_p" else "#ffb867")
	flame.mesh.material.emission=flash.light_color
	reload_left=0.
	drawn=0.
	_camera_mode(first)

func set_grip(left:float,right:float)->void:
	body.set_blend_shape_value(grip_indices[0],left)
	body.set_blend_shape_value(grip_indices[1],right)

func _reticle(brightness:float)->void:
	if id=="rifle" or id=="rail_p":
		var mark:=Vector2.RIGHT if id=="rifle" else Vector2.DOWN
		gun.set_instance_shader_parameter(&"reticle",mark*brightness)

func _camera_mode(enabled:bool)->void:
	if not enabled:_reticle(0.)
	first=enabled
	full_size.visible=enabled
	var holding:=drawn>=TAKE_GRIP
	var supporting:=drawn>=BRACE
	gun.visible=holding
	action.visible=holding
	$Grip.visible=holding
	$Support.visible=supporting and id!="revolver"
	$Brace.visible=supporting and id=="revolver"
	holster.visible=id=="revolver" and not holding
	set_grip(float(supporting),float(holding))
	for key in FIT:
		if FIT[key].has("stock"):get_node(FIT[key].stock).visible=holding and not enabled and id==key
	$GripSleeve.visible=enabled and holding
	$SupportSleeve.visible=enabled and $Support.visible
	$BraceSleeve.visible=enabled and $Brace.visible
	for part in get_children():
		if part is MeshInstance3D:
			part.layers=actor.HANDS_LAYER if enabled else 1
			if part==flame:continue
			part.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF if enabled else GeometryInstance3D.SHADOW_CASTING_SETTING_ON
	for part in full_size.get_children():
		part.visible=get_node(NodePath(part.name)).visible or (holding and FIT[id].get("stock")==part.name)

func stow()->void:
	_reticle(0.)
	hide()
	pumped=true
	drawn=0.
	reload_left=0.
	kick=0.
	kick_speed=0.
	recoil_pitch=0.
	blocked=false
	close_wall=0.
	flash.light_energy=0.
	flame.hide()
	if body:_camera_mode(first)

func reload()->void:
	if id!=GameData.equipped.hand:_select(GameData.equipped.hand)
	if not GameData.weapon_drawn or reload_left>0. or GameData.hand_ammo==GameData.get_hand_wpn().ammo:return
	reload_left=GameData.get_hand_wpn().reload
	SoundEngine.play_sfx("click",-6.)

func motion(delta:Vector2)->void:
	wobble=(wobble+delta*.00049).limit_length(.041)

func step(dt:float,sprint:bool)->void:
	cycle=maxf(.0,cycle-dt)
	if id!=GameData.equipped.hand:_select(GameData.equipped.hand)
	# Holstering can interrupt a reload between extraction and refill.
	if id=="revolver":emptied=mini(emptied,GameData.get_hand_wpn().ammo-GameData.hand_ammo)
	if GameData.weapon_drawn:
		# A deliberate quick shot still fits within the trigger buffer.
		drawn=move_toward(drawn,1.,dt*(5.43 if GameData.pad.fire() else 2.53))
	else:
		if not visible:return
		reload_left=.0
		drawn=move_toward(drawn,.0,dt*2.66)
		if drawn==.0:
			stow()
			return
	show()
	var fp:bool=actor.close_view()
	var supported:bool=$Support.visible or $Brace.visible
	if fp!=first or gun.visible!=(drawn>=TAKE_GRIP) or supported!=(drawn>=BRACE):
		_camera_mode(fp)
	time+=dt
	var w:=GameData.get_hand_wpn()
	if reload_left>0.:
		var previous:=reload_left
		reload_left=maxf(0.,reload_left-dt)
		if previous>w.reload*.291 and reload_left<=w.reload*.291:SoundEngine.play_sfx("click",-4.,.08)
		if id=="revolver" and previous>w.reload*.637 and reload_left<=w.reload*.637:
			var count:int=w.ammo-GameData.hand_ammo-emptied
			if count>0:
				combat.effects.spent.toss($ShortCase,global_transform,actor.velocity,count)
				emptied+=count
		if reload_left==0.:
			if id=="revolver":emptied=0
			GameData.hand_ammo=w.ammo
			GameData.notify_stats()
	var stage:float=1.-reload_left/w.reload
	var changing:=smoothstep(.0,.23,stage)*(1.-smoothstep(.72,1.,stage))
	var take_out:=smoothstep(.16,.394,stage)*(1.-smoothstep(.549,.75,stage))
	var shot:float=clampf(1.-cycle/w.cd,.0,1.)
	slide=.104*maxf(0.,sin((shot-.139)*PI*1.419)) if id=="shotgun" else 0.
	match id:
		"rifle","rail_p":
			action.position=Vector3(.006,-.231,.072)*take_out
			action.rotation.z=take_out*.23
		"revolver":
			action.position=Vector3(-.073*take_out,.031,-.027)
			action.rotation.z=(round_index+take_out*1.5)*TAU/6.
		"shotgun":
			action.position.z=slide
	var reach:=smoothstep(.0,.2,stage)*(1.-smoothstep(.73,.938,stage))
	if id=="revolver":
		$Brace.position=reach*Vector3(-.048,.026,-.031)+take_out*Vector3(-.022,-.101,.0)
		$BraceSleeve.position=$Brace.position
	else:
		var load_shift:=Vector3(-.009,-.038,.124)*reach
		if id=="shotgun":
			load_shift+=Vector3(.0,-.018,.016)*sin(reach*PI)
		else:
			load_shift+=Vector3(.0,-.191,.061)*take_out
		$Support.position=load_shift+Vector3.BACK*slide
		$SupportSleeve.position=$Support.position
	kick_speed+=(-kick*278.-kick_speed*23.)*dt
	kick=clampf(kick+kick_speed*dt,0.,.118)
	recoil_pitch=lerpf(recoil_pitch,0.,1.-exp(-14.7*dt))
	wobble=wobble.lerp(Vector2.ZERO,1.-exp(-10.69*dt))
	flame.visible=cycle>.0 and shot*w.cd<.046
	flash.light_energy=maxf(0.,1.-shot*w.cd/.076)*3.2 if cycle>0. else .0

	if flame.visible:flame.scale=Vector3.ONE*maxf(.147,1.117-shot*w.cd*17.8)
	pose(dt,changing,shot)
	if id=="shotgun" and not pumped and shot>.336:
		pumped=true
		combat.effects.spent.toss($RedCase,global_transform,actor.velocity)
	if blocked:GameData.pad.consume(&"hand")
	if GameData.weapon_drawn and GameData.pad.fire() and cycle<=.0 and reload_left==0. and drawn>=ON_TARGET and not sprint and not blocked:
		GameData.pad.consume(&"hand")
		if GameData.hand_ammo<=0:reload()
		else:_shoot(w)

func pose(dt:float,changing:float,shot:float)->void:
	var lens:Camera3D=actor.camera
	var head:=lens.global_position
	var frame:Basis=actor.cam_pivot.global_basis
	var sidearm:=id=="revolver"
	var ads:float=actor.ads_t*(1.-changing)
	var drop:=1.-smoothstep(TAKE_GRIP,ON_TARGET,drawn)
	var params:Dictionary=FIT[id]
	var from_chest:=Vector3(actor.position.x,actor.eye_height-.19,actor.position.z)
	var grip:Vector3=from_chest+frame.x*.118+frame*Vector3(0.,-.089+ads*.108,-.414 if sidearm else -.289)
	aim_point=combat.sight(lens)
	var aim:Basis=frame
	if not first and grip.distance_to(aim_point)>1.08:
		aim=Basis.looking_at(aim_point-grip,Vector3.UP)
	var tip:=Vector3(0.,params.height,params.front)
	var origin:Vector3=grip+aim*tip
	var q:=PhysicsRayQueryParameters3D.create(from_chest,origin,1|2|8)
	var obstacle:=get_world_3d().direct_space_state.intersect_ray(q)
	blocked=not obstacle.is_empty() or (aim_point-origin).dot(-aim.z)<.039
	close_wall=lerpf(close_wall,float(blocked),1.-exp(-21.*dt))
	# Carry across the chest between shots. Release the low-ready pose
	# immediately for a hip shot, and let the gun settle after recoil.
	var carry:=.0
	if not GameData.pad.fire():
		carry=lerpf(.43,.74,actor.run_fraction)*smoothstep(.37,3.77,actor.speed)*(1.-ads)*(1.-changing)*smoothstep(.53,.99,shot)
	var lowered:=maxf(drop,maxf(close_wall,carry))
	var bob:float=clampf(actor.speed/6.4,0.,1.)*(1.-ads*.959)
	var swing:=Vector3(sin(actor.gait)*.019*bob*(1.+.42*actor.run_fraction),-.015*sin(actor.gait*2.)*bob+.00144*sin(time*2.611)*(1.-ads),0.)
	var swerve:=Vector3(wobble.y*.41,-wobble.x*.47,-wobble.x*.6)*(1.-ads)
	var twist:=Vector3(kick*1.59-.65*lowered+.453*changing,-.52*lowered+.99*carry+.626*changing,-.628*changing-.21*lowered)+swerve
	var offset:=Vector3(-changing*.074,-.119*lowered-.066*changing,kick+.096*lowered)
	# A sprint carries the shoulders forward. Leave forearm room between
	# the grip and the chest even at the bottom of a stride.
	offset+=Vector3(.0,-.081,-.197)*carry
	var held:=Transform3D(aim*Basis.from_euler(twist),grip+aim*offset+swing*.551)
	if drawn<ON_TARGET:
		var low:Transform3D=actor.model_root.global_transform
		low.origin=from_chest+low.basis*Vector3(.224,-.268,-.283)
		low.basis*=Basis.from_euler(Vector3(-1.124,.247,-.098))
		if sidearm:
			# Pull the muzzle clear of the leather before swinging forward.
			low=holster.global_transform
			low.origin+=low.basis.z*.207*smoothstep(TAKE_GRIP,.533,drawn)
		var swing_out:=smoothstep(.398 if sidearm else TAKE_GRIP,ON_TARGET,drawn)
		held=low.interpolate_with(held,swing_out)
		if sidearm:
			held.origin+=actor.model_root.global_basis*Vector3(.151,.0,-.055)*(4.*swing_out*(1.-swing_out))
	if first:
		# A compact first-person model keeps the rear sights in the camera's
		# near field. World collision and bullet travel still use the full length.
		var rest:=Vector3(.182 if sidearm else .176,-.197 if sidearm else -.219,-.492 if sidearm else -.391)
		var target:=Vector3(0.,-float(params.sight),-.401 if sidearm else -.334)
		var pos:=rest.lerp(target,ads)+swing+Vector3(-.036*changing,-.134*lowered+.047*changing,kick+.074*lowered-.105*changing)
		pos+=Vector3(.156,-.338,.015)*drop
		var scale_factor:=.637
		global_transform=Transform3D(frame*Basis.from_euler(twist).scaled(Vector3.ONE*scale_factor),head+frame*pos*scale_factor)
		_reticle(smoothstep(.882,.968,ads)*(1.-lowered) if not blocked and reload_left<=.0 else 0.)
		full_size.global_transform=held
		full_size.get_node(NodePath(action.name)).transform=action.transform
		full_size.get_node("Brace").position=$Brace.position
		full_size.get_node("Support").position=$Support.position
	else:
		global_transform=held
	hands[0]=held*(Vector3(-.064,-.072,.077 if sidearm else -.166)+($Brace.position if sidearm else $Support.position))
	hands[1]=held*Vector3(.042,-.071,.092)
	if drawn<BRACE:
		var waiting:Vector3=from_chest+actor.model_root.global_basis*Vector3(-.154,-.181,-.267)
		hands[0]=waiting.lerp(hands[0],smoothstep(.492,BRACE,drawn))
	flash.position=tip+Vector3.FORWARD*.057
	flame.position=tip+Vector3.FORWARD*.072
	muzzle=origin

func _shoot(w:Dictionary)->void:
	cycle=w.cd
	GameData.hand_ammo-=1
	round_index+=1
	kick_speed+=w.kick*41.
	recoil_pitch=w.kick*(.374 if actor.ads_t>.5 else .548)
	if id=="shotgun":GameData.pad.pulse(.615,.769,.149)
	elif id=="rifle":GameData.pad.pulse(.421,.15,.068)
	else:GameData.pad.pulse(.461,.32,.102)
	flash.light_energy=4.6
	flame.show()
	var direction:=muzzle.direction_to(aim_point)
	if id=="shotgun":
		pumped=false
		# One centre pellet and a deterministic fan. Total close damage matches the shop.
		for i in 9:
			var a:=i*2.399963+round_index*.81
			var off:=Vector3(cos(a),sin(a),0.)*sqrt(i/8.)*lerpf(.095,.052,actor.ads_t)
			var d:Vector3=(direction+actor.cam_pivot.global_basis*off).normalized()
			combat.spawn_bullet(muzzle,d*w.velocity,8+int(i<6),true)
		SoundEngine.play_sfx("shotgun",-3.2,.067)
	else:
		if id=="rifle":combat.effects.spent.toss($LongCase,global_transform,actor.velocity)
		combat.spawn_bullet(muzzle,direction*w.velocity,w.atk,true)
		SoundEngine.play_sfx("pistol" if id=="revolver" else id,-5.,.073)
	GameData.notify_stats()
