extends CharacterBody3D
class_name TankController

var world: WorldBuilder
var combat: Node

const Scout = preload("res://scripts/scout.gd")
var exhaust:=preload("res://scripts/exhaust.gd").new()
var parked_time:=0.
var hull: Scout
var turret: Node3D
var gun_pivot: Node3D
var barrel_node: Node3D
var muzzle_main: Marker3D
var muzzle_mg: Marker3D
var muzzle_se: Marker3D
var muzzle_light: OmniLight3D
var steering := 0.0
# A world heading survives a glance, a lagging gun and a moving chassis.
# Only a new forward press or a deliberate pan picks another bearing.
var drive_heading:=INF
var free_look := 0.0
var orbit:=false
# Inspection belongs to the camera alone. The gun, the next W press and
# the saved journey all keep the underlying bearing.
var orbit_offset:=Vector2.ZERO
var service_view:=.0
enum View {CHASE, OPTICS, CUPOLA}
const SIGHT_MIN:=9.
const SIGHT_MAX:=31.
var view:=View.CHASE
var sight_fov:=17.
var active_cam:=false
var secondary_shot:=0
var braking_last:=false
var auto_brake:=false
var tread=preload("res://scripts/tread_marks.gd").new()
var zoom := 0.0
var kick := 0.0
var boost_locked := false


var cam_pivot: Node3D
const PlayerCamera:=preload("res://scripts/player_camera.gd")
var camera:PlayerCamera

var speed: float = 0.0
var lateral_speed:=.0
const GEARS:=[0.,5.47,10.14,16.22,23.19,34.]
var gear:=1
var revs:=.0
var impact_speed:=0.
var impact:=preload("res://scripts/vehicle_impact.gd").new()
const CRUISE_SPEED:=24./3.6
const REVERSE_SPEED:=4.
const BOOST_SPEED:=33.
var yaw: float = PI * 0.25
const TRAVERSE_SPEED:=deg_to_rad(70.)
const TRAVERSE_ACCEL:=deg_to_rad(360.)
const ELEVATION_SPEED:=deg_to_rad(38.)
const ELEVATION_ACCEL:=deg_to_rad(230.)
var turret_yaw: float = 0.0
var turret_rate:=.0
var gun_pitch: float = 0.0
var elevation_rate:=.0
var recoil: float = 0.0
var recoil_vel: float = 0.0
var is_boosting: bool = false

var cam_yaw: float = 0.0
var cam_pitch: float = -0.085
var cam_dist: float = 9.55
var shake_t: float = 0.0
var shake_amp: float = 0.0

var barrel_blocked := false
var iron_loaded:=false
var aim_world_point: Vector3 = Vector3.ZERO
var gun_impact_point: Vector3 = Vector3.ZERO

var cd_main: float = 0.0
var cd_mg: float = 0.0
var cd_se: float = 0.0
var muzzle_flash_t: float = 0.0
var wake_distance:=0.

func setup(w: WorldBuilder, c: Node, spawn_pos: Vector2, start_yaw: float) -> void:
	world = w
	combat = c
	yaw = start_yaw
	cam_yaw = start_yaw
	turret_yaw = 0.0
	position = Vector3(spawn_pos.x, world.height_at(spawn_pos.x, spawn_pos.y) + 0.05, spawn_pos.y)
	collision_layer = 2
	collision_mask = 9 | 16 | Courier.LAYER
	floor_max_angle = deg_to_rad(46.0)
	floor_snap_length = 0.6

	var col := CollisionShape3D.new()
	# Chamfered leading and trailing edges ride over low thresholds in either gear.
	var sh := ConvexPolygonShape3D.new()
	var points := PackedVector3Array()
	for side in [-1,1]:
		for end in [-1,1]:
			points.append(Vector3(1.54*side,0.0,2.05*end))
			points.append(Vector3(1.69*side,0.34,2.68*end))
			points.append(Vector3(1.69*side,1.48,2.68*end))
			points.append(Vector3(1.19*side,2.54,1.29*end))
	sh.points = points
	col.shape = sh
	add_child(col)

	_build_tank_mesh()
	_build_camera()
	tread.setup(world,false,hull.materials)
	exhaust.setup(hull,world,true)
	park_tracks()

func clear_drive()->void:
	drive_heading=INF
	steering=.0
	turret_rate=.0
	elevation_rate=.0
	orbit_offset=Vector2.ZERO
	orbit=false

func park_tracks()->void:
	clear_drive()
	lateral_speed=.0
	# Re-sample after a spawn or a restored parking position. The second
	# reading uses the horizontal locations of the tilted wheel banks.
	for i in 2:hull.tracks.settle(hull,world,1.,.0,.0,true)
	hull.tracks.advance(.0,.0)
	parked_time=0.

func _build_tank_mesh() -> void:
	hull = Scout.new()
	add_child(hull)
	turret = hull.turret
	gun_pivot = hull.gun
	barrel_node = hull.barrel
	muzzle_mg=hull.muzzle_mg
	muzzle_se=hull.muzzle_se
	muzzle_main=hull.muzzle_main
	rotation.y = yaw
	add_child(tread)
	muzzle_light = OmniLight3D.new()
	muzzle_light.position = Vector3(0.0, 0.0, -.18)
	muzzle_light.light_color = Color("#ffae44")
	muzzle_light.light_energy = 0.0
	muzzle_light.omni_range = 22.0
	muzzle_main.add_child(muzzle_light)

func _build_camera() -> void:
	cam_pivot = Node3D.new()
	cam_pivot.name = "TankCamPivot"
	cam_pivot.top_level = true
	add_child(cam_pivot)

	camera=PlayerCamera.new(9 | 16)
	camera.attributes=world.eyes
	camera.fov = GameData.prefs.values.drive_fov
	camera.near = 0.15
	camera.far = 2600.0
	cam_pivot.add_child(camera)
	camera.position.z=cam_dist
	cam_pivot.position = position + Vector3.UP * 3.18
	cam_pivot.rotation = Vector3(cam_pitch,cam_yaw,0)

func handle_mouse_motion(rel: Vector2) -> void:
	if GameData.pad.glance():return
	rel=GameData.prefs.pointer(rel,true,zoom)
	free_look = 1.6
	var wide:float=GameData.prefs.values.drive_fov
	var lens:=port_fov() if view!=View.CHASE and not GameData.pad.orbit() else chase_fov(false)
	var sens:=PlayerCamera.turn_scale(wide,lens)
	if GameData.pad.orbit():
		orbit_offset.x=wrapf(orbit_offset.x-rel.x*sens,-PI,PI)
		orbit_offset.y=clampf(cam_pitch+orbit_offset.y-rel.y*sens,-.83,.44)-cam_pitch
		return
	cam_yaw -= rel.x * sens
	if rel.x!=.0 and is_finite(drive_heading):
		drive_heading=cam_yaw
	cam_pitch = clampf(cam_pitch - rel.y * sens, -0.83, 0.44)

func toggle_view(mode:View)->void:
	view=View.CHASE if view==mode else mode
	active_cam=false

func sight_active()->bool:
	return view==View.OPTICS or (view==View.CUPOLA and zoom>.575)

func viewing_port()->Vector3:
	var eyepiece:=Vector3(-.032,1.046,-.832)
	if view==View.CUPOLA:
		eyepiece=Vector3(-.269,1.214,-.616).lerp(eyepiece,zoom)
	return turret.to_global(eyepiece)

func chase_fov(with_motion:=true)->float:
	var bonus:float=absf(speed)*.22*GameData.prefs.values.motion*.01 if with_motion else .0
	return lerpf(GameData.prefs.values.drive_fov+bonus,32.,zoom)

func port_fov()->float:
	return lerpf(61. if view==View.CUPOLA else 41.,sight_fov,zoom)

func handle_zoom(delta: float) -> void:
	if view!=View.CHASE:
		sight_fov=clampf(sight_fov+delta*4.,SIGHT_MIN,SIGHT_MAX)
	else:
		cam_dist = clampf(cam_dist + delta, 5.5, 16.0)

func add_shake(amp: float, dur: float) -> void:
	shake_amp = maxf(shake_amp,amp) if shake_t>.0 else amp
	shake_t = maxf(shake_t, dur)

func step_tank(dt: float, active: bool) -> void:
	cd_main = maxf(0.0, cd_main - dt)
	cd_mg = maxf(0.0, cd_mg - dt)
	cd_se = maxf(0.0, cd_se - dt)

	if muzzle_flash_t > 0.0:
		muzzle_flash_t -= dt
		muzzle_light.light_energy = maxf(0.0, muzzle_flash_t * 55.0)

	# 炮管后坐弹簧
	recoil_vel += (-recoil * 105.0 - recoil_vel * 15.0) * dt
	recoil = clampf(recoil + recoil_vel * dt, 0.0, 0.60)
	barrel_node.position.z = recoil

	var throttle := 0.0
	var steer := 0.0
	var braking := active and GameData.pad.braking()
	var rear:=active and GameData.pad.glance()
	var inspecting:=active and GameData.pad.orbit()
	if not inspecting and orbit_offset!=Vector2.ZERO:
		# Ease back without dragging the gun through the panorama. Re-enter
		# the optical sight only after the chase camera is facing forwards.
		var gap:=orbit_offset.length()
		var step:=minf(deg_to_rad(405.)*dt,gap*(1.-exp(-19.*dt)))
		orbit_offset=orbit_offset.move_toward(Vector2.ZERO,step)
		if orbit_offset.length_squared()<.000006:orbit_offset=Vector2.ZERO
	orbit=inspecting or orbit_offset!=Vector2.ZERO
	var aiming := active and not orbit and GameData.pad.aim()
	var driver_view:=active and view!=View.CHASE and not orbit
	var auxiliary:=active and not orbit and GameData.pad.fire(&"mg")
	hull.barrel_spin(dt,auxiliary)
	if active:
		var axis:=GameData.pad.movement()
		throttle=-axis.y
		steer=-axis.x
		if GameData.pad.looking_around():free_look=maxf(free_look,.68)
		if not orbit and GameData.pad.center_view():
			free_look = 0.0
			cam_yaw = lerp_angle(cam_yaw,yaw,1.0-exp(-12.0*dt))
			cam_pitch = lerpf(cam_pitch,-0.105,1.0-exp(-9.0*dt))
	var view_drive:bool=GameData.prefs.values.view_drive==1
	var guide:=view_drive and throttle>.0 and not braking
	var manual:=absf(steer)>.1 or (not orbit and GameData.pad.center_view())
	var offset:=.0
	if not guide:
		if is_finite(drive_heading) and not steer:steering=.0
		drive_heading=INF
	elif not manual:
		if is_inf(drive_heading):
			drive_heading=yaw if inspecting else cam_yaw
		offset=angle_difference(yaw,drive_heading)
		# Once a pivot has begun, don't alternate tracks at the 180° seam.
		if absf(offset)>PI-.032 and absf(steering)>.1:offset=signf(steering)*absf(offset)
		steer=clampf(offset*4.8,-1.,1.)
		# Turn on the tracks first. Blend in traction as the nose comes around.
		throttle*=1.-smoothstep(deg_to_rad(12.),deg_to_rad(63.),absf(offset))
		if throttle==.0 and absf(speed)>.01:braking=true
	var stop_lights:=braking or speed*throttle<-.41
	var boost_requested:=GameData.pad.sprint() and throttle>.0
	if GameData.boost>=32. and not boost_requested:
		boost_locked = false
	is_boosting=boost_requested and not braking and absf(offset)<.38 and not boost_locked
	var target := (BOOST_SPEED if is_boosting else CRUISE_SPEED) if throttle>0 else (-REVERSE_SPEED if throttle<0 else 0.0)
	target*=absf(throttle)
	var accel := 12.5 if is_boosting else 6.6
	if speed * throttle < 0:
		accel = 19.0
	elif throttle == 0:
		accel = 6.4
	if braking or not active:
		accel = 26.0
		target = 0
	# The suspension gives a stable grade across all twelve wheel contacts.
	# Gravity opposes the uphill pull. At rest the transmission holds the tank.
	var grade:=-hull.basis.z.y
	var grip:float=tread.grip
	var previous_speed := speed
	if throttle!=.0 and not braking and speed*throttle>=.0:
		# Cruise holds the requested pace across changes of grade and grit.
		# Traction still limits how fast we can reach it, turn and stop.
		if is_boosting:target*=lerpf(.29,1.,grip)
		accel=accel*grip-5.4*grade*signf(target-speed)
	else:
		accel=accel*grip+5.4*grade*signf(speed)
	var linear_rate:=maxf(2.,accel)
	if not braking and not is_boosting and throttle>0. and speed>=.0:
		linear_rate=minf(linear_rate,maxf(.46,absf(target-speed)*6.))
	speed = move_toward(speed,target,linear_rate*dt)
	steering = move_toward(steering,steer,dt*(5.0 if steer else 7.5))
	var rate := lerpf(1.58,0.58,smoothstep(3.0,28.0,absf(speed)))
	# Preserve pivot turns. At road speed the tracks can only exert so
	# much lateral force, and the chassis carries momentum out of the turn.
	rate=minf(rate,12.67*grip/maxf(1.,absf(speed)))
	var turn:=steering*rate*dt
	if guide and not manual:
		if turn*offset<.0:turn=.0
		if absf(turn)>=absf(offset):
			turn=offset
			steering=.0
	elif speed<-.4:
		turn=-turn
	yaw+=turn
	if guide and manual:
		# Releasing a steering key must not undo a bend the driver just took.
		drive_heading=yaw
	if view_drive and manual and not GameData.pad.center_view() and not orbit and not aiming and not driver_view and not GameData.pad.looking_around() and GameData.prefs.values.follow:
		cam_yaw+=turn
	# Hold the world bearing through a pivot, including during a glance.
	if active:
		turret_yaw=wrapf(turret_yaw-turn,-PI,PI)
		turret.rotation.y=turret_yaw
	if not active or orbit:
		turret_rate=.0
		elevation_rate=.0
	rotation.y = yaw
	var forward := -basis.z
	var start := position
	lateral_speed=(lateral_speed+speed*sin(turn))*exp(-dt*9.1*grip*grip)
	lateral_speed=clampf(lateral_speed,-absf(speed)*.119,absf(speed)*.119)
	var travel:=forward*speed+basis.x*lateral_speed
	var requested:=travel.length()
	var course:=travel.normalized()
	var safe:=world.safe_speed(start,course,requested,21.82*grip,dt)
	safe=world.residents.make_way(self,course,safe,21.82*grip,dt)
	auto_brake=safe<requested-.0001
	if auto_brake:
		var fraction:=safe/requested
		speed*=fraction
		lateral_speed*=fraction
		travel*=fraction
		stop_lights=true
		braking=true
		is_boosting=false
	GameData.boost = clampf(GameData.boost + dt * (-24.0 if is_boosting else 12.0),0,GameData.boost_max)
	if GameData.boost <= 0:boost_locked=true
	if stop_lights!=braking_last:
		hull.brakes(stop_lights)
		braking_last=stop_lights
	velocity = travel + Vector3.UP * (velocity.y-24.0*dt if not is_on_floor() else .0)
	impact_speed=speed
	move_and_slide()
	var obstructed:=impact.step(self,travel,dt,combat.effects)
	var dist := (position-start).dot(forward)
	if obstructed and absf(dist)<absf(speed*dt)*0.95:
		speed=clampf(dist/dt,minf(speed,.0),maxf(speed,.0))
		lateral_speed=.0
	if position.y<world.water_y+.57:
		wake_distance+=absf(dist)
		if wake_distance>1.523:
			for side in [-1.,1.]:
				var contact:Vector3=position+basis.x*side*1.42+forward*signf(speed)*1.89
				if world.height_at(contact.x,contact.z)<=world.water_y+.03:
					world.water.splash(contact,clampf(absf(speed)*.071,.18,.77))
			wake_distance=0.
	if not is_zero_approx(turn) or start.distance_squared_to(position)>1.e-8 or not is_on_floor():
		parked_time=0.
	if parked_time<.87:
		var nod:=clampf((speed-previous_speed)/dt*.00179,-.057,.043)
		var bank:=-turn*speed/dt*.0034
		hull.tracks.settle(hull,world,dt,nod+impact.tilt.x,bank+impact.tilt.y,is_on_floor())
		hull.tracks.advance(dist,turn)
		parked_time+=dt
	# Shift with hysteresis. The tachometer and engine loop use the same state.
	var rolling:=absf(speed)
	if gear<GEARS.size()-1 and rolling>GEARS[gear]:
		gear+=1
		if active and throttle>.41:GameData.pad.pulse(.084,.314,.083)
	elif gear>1 and rolling<GEARS[gear-1]-.935:gear-=1
	revs=clampf(inverse_lerp(GEARS[gear-1],GEARS[gear],rolling),.0,1.)
	var power:=.0 if braking else throttle
	if throttle>0. and not is_boosting:power*=lerpf(.31,1.,smoothstep(.0,1.7,target-speed))
	exhaust.step(dt,GameData.in_tank,maxf(absf(power),.423*absf(steering)),revs)
	SoundEngine.drive(dt,self,power,maxf(absf(dist),absf(turn)*1.43)/dt)
	tread.advance(dt,hull.global_transform,dist,turn,is_on_floor() and position.y>world.water_y+.022)
	if not active:
		active_cam=false
		zoom=0.
		return
	free_look = maxf(free_look-dt,0)
	var follow:bool=GameData.prefs.values.follow and not GameData.pad.looking_around() and not orbit and not driver_view and free_look<=0 and not aiming and speed>1.5 and not GameData.pad.fire() and not GameData.pad.center_view()
	var follow_yaw:=drive_heading if is_finite(drive_heading) else yaw
	var angles:=camera.follow_vehicle(dt,follow,Vector2(cam_yaw,cam_pitch),Vector2(follow_yaw,-.117),Vector2(4.,1.5))
	cam_yaw=angles.x
	cam_pitch=angles.y
	zoom = lerpf(zoom,float(aiming),1.0-exp(-14.0*dt))
	kick = move_toward(kick,0.0,dt*0.092)
	shake_t = maxf(shake_t-dt,0)
	var vibration := shake_t*shake_amp*.003*float(GameData.prefs.values.motion)
	var anchor:=position+Vector3.UP*(3.04+hull.position.y)
	# The rear check is a cut to the other side of the hull. Never turn
	# the turret, alter the stored aim or sweep the camera through the cab.
	if rear:
		free_look=maxf(free_look,.813)
		cam_pivot.position=anchor
		cam_pivot.rotation=Vector3(-.226,yaw+PI,.0)
		camera.fov=GameData.prefs.values.drive_fov+5.
		camera.frame(cam_dist+.579,.0,anchor)
		active_cam=false
		return
	var look_yaw:=cam_yaw+orbit_offset.x
	var pivot:=anchor+Vector3(sin(look_yaw),0,cos(look_yaw))*-zoom*1.95
	# Look below the gantry at the side being worked on. The player keeps
	# control of the lens angles, including free look, throughout the repair.
	var service:=world.garage.vehicle==self and not world.garage.returning
	var assist:=float(GameData.prefs.values.motion)*.01 if service and not driver_view and not aiming else .0
	service_view=lerpf(service_view,assist,1.-exp(-dt*3.671))
	pivot+=(basis.x*1.338-Vector3.UP*1.04)*service_view
	if driver_view:
		cam_pivot.position=viewing_port()
		anchor=turret.global_position+Vector3.UP*.462
	else:
		cam_pivot.position=cam_pivot.position.lerp(pivot,1.0-exp(-22.0*dt)) if active_cam else pivot
	var shock:=impact.tilt*float(GameData.prefs.values.motion)*(.00151 if driver_view else .0036)
	cam_pivot.rotation=Vector3(clampf(cam_pitch+orbit_offset.y,-.83,.44)+kick+sin(shake_t*73)*vibration+shock.x,look_yaw,shock.y)
	camera.fov=port_fov() if driver_view else chase_fov()
	var back:=.001 if driver_view else lerpf(cam_dist*(1.-.462*service_view)+absf(speed)*.034,1.3,zoom)
	camera.frame(back,dt if active_cam else .0,anchor)
	active_cam=true
	if not orbit:
		lay_gun(dt)
		if GameData.pad.fire() and cd_main<=.0:
			GameData.pad.consume(&"gun")
			_fire_main()
		if auxiliary and cd_mg<=.0:
			GameData.pad.consume(&"mg")
			_fire_mg()
		if GameData.pad.fire(&"se") and cd_se<=.0:
			GameData.pad.consume(&"se")
			_fire_se()

# Start braking when the remaining angle equals the stopping distance.
# Land exactly on small corrections instead of hunting around the sight.
static func _motor_rate(gap:float,rate:float,top:float,accel:float,dt:float)->float:
	var target:=signf(gap)*minf(top,sqrt(2.*accel*absf(gap)))
	var next:=move_toward(rate,target,accel*dt)
	if absf(next*dt)>=absf(gap) and next*gap>=.0:return gap/dt
	return next

func lay_gun(dt:float)->void:
	aim_world_point = combat.sight(camera)
	var local := hull.to_local(aim_world_point)-turret.position
	var gap:=angle_difference(turret_yaw,atan2(-local.x,-local.z))
	if absf(gap)>PI-.02 and absf(turret_rate)>.01:gap=signf(turret_rate)*absf(gap)
	turret_rate=_motor_rate(gap,turret_rate,TRAVERSE_SPEED,TRAVERSE_ACCEL,dt)
	turret_yaw=wrapf(turret_yaw+turret_rate*dt,-PI,PI)
	turret.rotation.y = turret_yaw
	var delta := aim_world_point-gun_pivot.global_position
	var velocity_at_muzzle:float=GameData.get_gun().speed
	var extension:=maxf(0.,-muzzle_main.position.z-recoil)
	var aim:=delta
	# Correct drop for the actual distance from the end of this barrel.
	for i in 3:
		var t:=maxf(0.,aim.length()-extension)/velocity_at_muzzle
		aim=delta+Vector3.UP*0.5*CombatSystem.GRAVITY*t*t
	aim=turret.global_basis.inverse()*aim
	var elevation:=clampf(atan2(aim.y,Vector2(aim.x,aim.z).length()),-.17,.42)
	elevation_rate=_motor_rate(elevation-gun_pitch,elevation_rate,ELEVATION_SPEED,ELEVATION_ACCEL,dt)
	gun_pitch=clampf(gun_pitch+elevation_rate*dt,-.17,.42)
	gun_pivot.rotation.x = gun_pitch
	var launch := -muzzle_main.global_basis.z*velocity_at_muzzle
	var obstacle: Dictionary = combat.trace(turret.global_position+Vector3.UP*0.4,muzzle_main.global_position,true)
	barrel_blocked = not obstacle.is_empty()
	var hit:Dictionary=obstacle if barrel_blocked else combat.predict_impact(muzzle_main.global_position,launch)
	gun_impact_point=hit.position
	iron_loaded=not barrel_blocked and world.fort.accepts_round(hit.get("collider"))

func _fire_main() -> void:
	if barrel_blocked:
		GameData.toast("炮口受阻，请后退或转向")
		cd_main = 0.35
		return
	if not iron_loaded and GameData.gun_ammo <= 0:
		GameData.toast("主炮弹药耗尽！回拉多镇维修车库免费补给。")
		cd_main = 0.6
		return
	var g := GameData.get_gun()
	if not iron_loaded:GameData.gun_ammo -= 1
	cd_main = g["cd"]
	recoil = 0.50
	muzzle_flash_t = 0.16
	add_shake(0.36, 0.30)
	GameData.pad.pulse(.427,1.,.226)
	SoundEngine.play_sfx("rail_p" if GameData.equipped.gun=="rail_t" else "cannon", -2.0, 0.05)
	kick = 0.031
	free_look = 1.75
	combat.spawn_shell(muzzle_main.global_position,-muzzle_main.global_basis.z*float(g.speed),g["atk"],g["splash"],true,iron_loaded)
	GameData.notify_stats()

func _fire_mg() -> void:
	if combat.trace(turret.global_position+Vector3.UP*0.4,muzzle_mg.global_position,true):
		cd_mg = 0.1
		return
	var m := GameData.get_mg()
	cd_mg = m["cd"]
	GameData.pad.pulse(.472,.093,.061)
	SoundEngine.play_sfx("mg", -8.0, 0.09)
	var m_pos := muzzle_mg.global_position
	if GameData.equipped.mg=="twin":
		m_pos+=muzzle_mg.global_basis.x*.073*(1 if secondary_shot%2 else -1)
	elif GameData.equipped.mg=="vulcan":
		m_pos+=muzzle_mg.global_basis.y*.082
	secondary_shot+=1
	var ahead := -muzzle_mg.global_basis.z
	var wish := (aim_world_point-m_pos).normalized()
	var base_dir := wish if ahead.dot(wish)>0.96 else ahead
	var dir := (base_dir + Vector3(randf_range(-0.012, 0.012), randf_range(-0.012, 0.012), 0.0)).normalized()
	combat.spawn_bullet(m_pos, dir * 145.0, m["atk"], true)

func _fire_se() -> void:
	if GameData.se_ammo <= 0:
		GameData.toast("S-E 追踪火箭已打光！")
		cd_se = 0.8
		return
	var s := GameData.get_se()
	var launches:=PackedVector3Array()
	for i in int(s.cnt):
		var port:=Vector3.ZERO
		if s.cnt==3:port.y=.222*(i-1)
		if s.cnt==5:port=Vector3(sin(TAU*i/5.),cos(TAU*i/5.),0.)*.179
		var start:=muzzle_se.to_global(port)
		var mount:=turret.global_position+Vector3.UP*.412
		if combat.trace(mount,start,true) or combat.trace(start,start-muzzle_se.global_basis.z*.63,true):
			GameData.toast("发射架前有遮挡")
			cd_se=.35
			return
		launches.append(start)
	GameData.se_ammo -= 1
	cd_se = s["cd"]
	add_shake(0.24, 0.24)
	GameData.pad.pulse(.63,.514,.16)
	SoundEngine.play_sfx("missile", -3.0, 0.07)
	var cnt: int = s["cnt"]
	for i in range(cnt):
		var spread := (float(i) - float(cnt - 1) * 0.5) * 0.20
		var dir := (-muzzle_se.global_transform.basis.z + muzzle_se.global_transform.basis.x * spread + Vector3(0, 0.30, 0)).normalized()
		combat.spawn_missile(launches[i], dir * 36.0, s["atk"], s["splash"])
	GameData.notify_stats()

