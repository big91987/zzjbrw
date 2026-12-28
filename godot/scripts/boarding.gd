extends RefCounted

## Ground approach, footholds on the skirt, and two moving hatches. Keep the
## last playable position until the transfer finishes so a save is always safe.
var active:=false
var entering:=false
var phase:=.0
var side:=1.
var actor:FootController
var tank:TankController
var door:Node3D
var route:=Curve3D.new()
var landing:=Vector3.ZERO
var elapsed:=.0
var duration:=1.834
var walk_time:=.0
var turret_target:=.0
var angle:=.0
var facing:=.0
var view_angle:=.0
var steps:Array[Vector3]=[Vector3.ZERO,Vector3.ZERO]
var grips:Array[Vector3]=[Vector3.ZERO,Vector3.ZERO]

func _floor(at:Vector3)->Vector3:
	var ray:=PhysicsRayQueryParameters3D.create(at+Vector3.UP*.97,at-Vector3.UP*1.42,1)
	var hit:=tank.get_world_3d().direct_space_state.intersect_ray(ray)
	if not hit or hit.normal.y<cos(actor.floor_max_angle):return Vector3.INF
	if hit.position.y<actor.world.water_y-.03 or maxf(absf(at.x),absf(at.z))>GameData.TRAVEL_LIMIT:return Vector3.INF
	return hit.position

func _approach(sign_x:float)->bool:
	route.clear_points()
	landing=actor.position if entering else _floor(tank.to_global(Vector3(sign_x*2.85,0,.0)))
	if not landing.is_finite():return false
	var start:=tank.to_local(landing)
	var course:Array[Vector3]=[landing]
	# Round the track ends from the nose or the rear. Do not let an approach
	# from the opposite flank take a shortcut through the hull.
	if start.x*sign_x<1.988:
		var end:=3.177 if start.z>0. else -3.177
		if start.x*sign_x< -1.98 and absf(start.z)<3.065:
			course.append(_floor(tank.to_global(Vector3(-2.282*sign_x,0,end))))
		elif absf(start.z)<2.976:return false
		course.append(_floor(tank.to_global(Vector3(2.292*sign_x,0,end))))
	course.append(_floor(tank.to_global(Vector3(sign_x*2.238,0,-.146))))
	if Vector3.INF in course:return false
	var space:=tank.get_world_3d().direct_space_state
	var probe:=PhysicsShapeQueryParameters3D.new()
	var body:=CapsuleShape3D.new()
	body.height=1.775
	body.radius=.331
	probe.shape=body
	probe.collision_mask=actor.collision_mask | 64
	probe.exclude=[tank.get_rid(),actor.get_rid()]
	for pt in course:
		if route.point_count:
			var prev:=route.get_point_position(route.point_count-1)
			if absf(pt.y-prev.y)>.3+prev.distance_to(pt)*.377:return false
			probe.motion=pt-prev
			if space.cast_motion(probe)[0]<.998:return false
		probe.motion=Vector3.ZERO
		probe.transform=Transform3D(Basis.IDENTITY,pt+Vector3.UP*1.028)
		if space.intersect_shape(probe,1):return false
		route.add_point(pt)
	# Check headroom continuously from the handrail to the raised cupola.
	probe.transform.origin=tank.to_global(Vector3(1.943*sign_x,2.242,-.146))
	probe.motion=tank.to_global(Vector3(.435*sign_x,3.208,-.184))-probe.transform.origin
	if space.intersect_shape(probe,1) or space.cast_motion(probe)[0]<.998:return false
	side=sign_x
	return true

func begin(rider:FootController,vehicle:TankController)->bool:
	actor=rider
	tank=vehicle
	entering=not GameData.in_tank
	var flank:=(1. if tank.to_local(rider.position).x>=0. else -1.) if entering else 1.
	if not _approach(flank) and not _approach(-flank):return false
	walk_time=route.get_baked_length()/5.29
	# The pod overhangs the starboard rail of the turret. Turn that side
	# clear before stepping up. Use the other hatch with the gun aft.
	var astern:=cos(tank.turret_yaw)<0.
	var loader:=(side>0.)!=astern
	turret_target=(PI if astern else .0) - (.753 if loader else .0)
	door=tank.hull.hatches[int(loader)]
	duration=1.455 if GameData.pad.sprint() else 1.871
	phase=.0 if entering else 1.
	elapsed=.0
	active=true
	tank.speed=.0
	tank.steering=.0
	tank.velocity=Vector3.ZERO
	angle=actor.cam_yaw if entering else tank.cam_yaw
	# Keep the operator in sight from the nearer end of the hull.
	var quadrant:=absf(angle_difference(tank.yaw,angle))
	view_angle=tank.yaw+side*clampf(quadrant,.881,2.272)
	facing=actor.yaw if entering else tank.yaw+side*PI*.5
	if not entering:actor.activate_at(landing,angle,true)
	if entering:GameData.weapon_drawn=false
	actor.torch.hide()
	actor.velocity=Vector3.ZERO
	actor.capsule.disabled=true
	actor.weapon.stow()
	actor.set_close_view(false)
	actor.camera.probe.exclude=[tank.get_rid()]
	actor.camera.current=true
	actor._play_clip("Idle_Loop")
	_position(.0)
	_view()
	return true

func step(dt:float)->void:
	elapsed+=dt
	var last:=phase
	phase=clampf((elapsed-walk_time)/duration if entering else 1.-elapsed/duration,.0,1.)
	# A round can hit the exposed operator until their head is below the rim.
	GameData.in_tank=phase>.909
	# Once both hands are on the hull, stow the barrel over the deck.
	# Leaving it at the hatch angle blocks the walk past the tracks.
	var target:=turret_target
	if not entering:
		var parked:=PI if cos(turret_target)<.0 else .0
		target=lerpf(parked,turret_target,smoothstep(.0,.35,phase))
	tank.turret_yaw=rotate_toward(tank.turret_yaw,target,dt*2.828)
	tank.turret.rotation.y=tank.turret_yaw
	door.rotation.x=1.79*smoothstep(.428,.626,phase)*(1.-smoothstep(.862,.998,phase))
	if (last<=.42 and phase>.42) or (last>=.987 and phase<.987):
		SoundEngine.play_at("unlatch",door.global_position,-10.7)
	if (last<.972 and phase>=.972) or (last>.449 and phase<=.449):
		SoundEngine.play_at("dog_lock",door.global_position,-10.2)
	for t in [.114,.247,.352,.459,.58,.691]:
		if (phase>=t)!=(last>=t):
			SoundEngine.play_at("rung",actor.model_root.global_position,-12.8,.19)
	_position(dt)
	_view(dt)
	if elapsed>=duration+walk_time:
		_complete()

func _position(dt:float)->void:
	var root:=actor.model_root
	var yaw:=tank.yaw+side*PI*.5
	var via:=route.get_baked_length()
	var end:=route.get_point_position(route.point_count-1)
	if phase<=.0:
		var advance:=clampf(elapsed if entering else duration+walk_time-elapsed,.0,walk_time)
		var u:=advance*5.29
		var at:=route.sample_baked(u)
		var tangent:=route.sample_baked(minf(u+.34,via))-route.sample_baked(maxf(.0,u-.18))
		if via>.961:
			yaw=lerp_angle(atan2(-tangent.x,-tangent.z),yaw,smoothstep(via-.603,via,u))
			actor.speed=4.713
			actor.reverse=not entering
			actor._play_clip("Jog_Fwd_Loop")
		facing=rotate_toward(facing,yaw,dt*13.67)
		root.global_transform=Transform3D(Basis(Vector3.UP,facing),at)
		root.visible=true
		return
	actor.speed=0.
	actor.reverse=false
	actor._play_clip("Idle_Loop")
	root.visible=phase<.943
	facing=rotate_toward(facing,yaw,dt*13.67)
	var hull:=tank.hull
	var rim:=tank.turret.to_global(Vector3(door.position.x,door.position.y-.031,.136))
	var up:=hull.global_basis.y
	var left:=(Basis(Vector3.UP,yaw)*Vector3.LEFT)
	var away:=tank.basis.x*side
	var loader:=door.position.x>0.
	var apron:=hull.to_global(Vector3(side*1.624,1.552,-.146))
	var iron:=tank.turret.to_global(Vector3(1.079,.465,-1.197) if loader else Vector3(-1.242,.465,.214))
	var edge:=tank.turret.to_global(Vector3(.749,.844,-.446) if loader else Vector3(-.943,.848,.169))
	# Keep the hips outboard of each riser until both feet have cleared it.
	var lift:=end.lerp(hull.to_global(Vector3(side*2.124,.852,-.146)),smoothstep(.042,.281,phase))
	lift=lift.lerp(apron+away*.145,smoothstep(.236,.462,phase))
	lift=lift.lerp(iron+away*.037,smoothstep(.42,.593,phase))
	lift=lift.lerp(edge,smoothstep(.535,.695,phase))
	lift=lift.lerp(rim,smoothstep(.641,.758,phase))-up*2.076*smoothstep(.708,.983,phase)
	root.global_transform=Transform3D(Basis(Vector3.UP,facing),lift)
	for i in 2:
		var lateral:=left*(1. if i==0 else -1.)
		var rail:=hull.to_global(Vector3(1.699*side,1.677,-.146))+lateral*.252
		var seam:=iron+up*.294-away*.197+lateral*.179
		var hand:=rail.lerp(seam,smoothstep(.136+i*.051,.313+i*.054,phase))
		var lip:=rim+lateral*.361+up*.024
		hand=hand.lerp(lip,smoothstep(.417+i*.046,.554+i*.057,phase))
		# Brace on the fixed grab before catching the gas-assisted lid.
		var handle:=door.to_global(Vector3(.0,-.065,-.235))
		if (i==0)==loader:
			var catch:=smoothstep(.518,.659,phase)*(1.-smoothstep(.72,.803,phase))
			hand=hand.lerp(handle,catch)
		grips[i]=hand.lerp(lift+up*1.157+lateral*.251,smoothstep(.869,.956,phase))
		var soil:=end+lateral*.146+up*.112
		var rung:=hull.to_global(Vector3(side*1.966,.598+i*.587,-.146))+lateral*.168
		var tread:=apron+lateral*.142+up*.11+away*.038
		var cheek:=iron+lateral*.127+up*.103+away*.046
		var roof:=edge+lateral*.118+up*.116
		var inside:=lift+up*.127+lateral*.104
		var boot:=_step(soil,rung,.003+i*.083,.114+i*.133,up,.093)
		boot=_step(boot,tread,.174+i*.132,.352+i*.107,up,.153)
		boot=_step(boot,cheek,.374+i*.105,.503+i*.077,up,.157)
		boot=_step(boot,roof,.54+i*.061,.631+i*.061,up,.105)
		steps[i]=_step(boot,inside,.642+i*.067,.731+i*.058,up,.189)

func _step(a:Vector3,b:Vector3,start:float,stop:float,up:Vector3,height:float)->Vector3:
	var t:=smoothstep(start,stop,phase)
	return a.lerp(b,t)+up*(4.*t*(1.-t)*height)

func _view(dt:=.0)->void:
	var from_foot:=smoothstep(.0,minf(walk_time+.369,.638),elapsed if entering else duration+walk_time-elapsed)
	var to_driver:=smoothstep(.728,1.,phase)
	var pivot:=actor.cam_pivot
	var origin:=actor.position+Vector3.UP*1.632
	if not actor.first_person:origin+=Basis(Vector3.UP,angle).x*actor.shoulder*.423
	var at:=actor.model_root.global_position+Vector3.UP*1.178
	at=at.lerp(tank.hull.to_global(Vector3(.847*side,2.794,-.043)),.178+.562*smoothstep(.018,.638,phase))
	var cab:=tank.position+Vector3.UP*(3.04+tank.hull.position.y)
	if tank.view!=TankController.View.CHASE:cab=tank.viewing_port()
	pivot.position=origin.lerp(at,from_foot).lerp(cab,to_driver)
	var pitched:=clampf(actor.cam_pitch,-.83,.44) if entering else tank.cam_pitch
	var pitch:=lerpf(lerpf(actor.cam_pitch,-.286-.172*smoothstep(.36,.726,phase),from_foot),pitched,to_driver)
	pivot.rotation=Vector3(pitch,lerp_angle(angle,view_angle,from_foot*(1.-to_driver)),0.)
	var initial:=.017 if actor.first_person else actor.cam_dist
	var final:=.001 if tank.view!=TankController.View.CHASE else tank.cam_dist
	actor.camera.fov=lerpf(lerpf(GameData.prefs.values.foot_fov,51.,from_foot),tank.port_fov() if tank.view!=TankController.View.CHASE else tank.chase_fov(),to_driver)
	actor.camera.frame(lerpf(lerpf(initial,4.097,from_foot),final,to_driver),dt)
	actor.set_close_view((actor.first_person and from_foot<.214) or actor.camera.position.z<.585)

func _reset()->void:
	active=false
	door.rotation.x=.0
	actor.capsule.disabled=false
	actor.model_root.transform=Transform3D(Basis(Vector3.UP,actor.yaw),Vector3.ZERO)
	actor.model_root.visible=true
	actor.camera.probe.exclude=[]
	actor.camera.frame(.017 if actor.first_person else actor.cam_dist)
	actor.set_close_view(actor.first_person)
	actor.weapon.stow()

func _complete()->void:
	_reset()
	GameData.in_tank=entering
	if entering:
		tank.cam_yaw=angle
		tank.cam_pitch=clampf(actor.cam_pitch,-.83,.44)
		tank.cam_pivot.transform=actor.cam_pivot.transform
		tank.camera.frame(.001 if tank.view!=TankController.View.CHASE else tank.cam_dist)
		tank.camera.current=true
		actor.deactivate()
	else:
		actor.activate_at(landing,angle,true)
		actor.camera.current=true
	GameData.notify_stats()

func cancel()->void:
	if not active:return
	_reset()
	if GameData.in_tank:
		actor.deactivate()
		tank.camera.current=true
	else:
		actor.activate_at(landing,angle,true)
		actor.camera.current=true
