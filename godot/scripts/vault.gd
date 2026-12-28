extends RefCounted

## Sprint vaults use the actual barrier and landing. Never move a player onto
## an untested floor, through an occupied ledge or inside a closing door.
const RISE:=.287
const PUSH:=.742
const TOP:=1.417
var phase:=-1.
var active:bool:
	get:return phase>=0.
var duration:=.0
var start:=Vector3.ZERO
var up:=Vector3.ZERO
var across:=Vector3.ZERO
var end:=Vector3.ZERO
var forward:=Vector3.FORWARD
var grips:=[Vector3.ZERO,Vector3.ZERO]
var material:StringName
var height:=.0

func _surface(space:PhysicsDirectSpaceState3D,point:Vector3)->Dictionary:
	return space.intersect_ray(PhysicsRayQueryParameters3D.create(
		point+Vector3.UP*TOP,point-Vector3.UP*.765,1))

func plan(actor:FootController,travel:Vector3)->bool:
	var space:=actor.get_world_3d().direct_space_state
	var p:=actor.position
	var chest:=p+Vector3.UP*.496
	var front:=space.intersect_ray(PhysicsRayQueryParameters3D.create(chest,chest+travel*1.684,1))
	if not front or front.collider is AnimatableBody3D or -travel.dot(front.normal)<.539:return false
	var distance:=chest.distance_to(front.position)
	var lateral:=Vector3.UP.cross(travel)
	# Inspect the top at the palms separately. A narrow post, wire or
	# broken section must not carry the character's weight.
	var border:=p+travel*distance
	var lip:=_surface(space,border+travel*.108)
	if not lip or lip.collider!=front.collider or lip.normal.y<.766:return false
	var rise:float=lip.position.y-p.y
	if rise<.524 or rise>1.363:return false
	var high:=rise
	for i in 2:
		var point:=border+travel*.091+lateral*(.299 if i==0 else -.299)
		var support:=_surface(space,point)
		if not support or support.collider!=front.collider or support.normal.y<.709:return false
		if absf(support.position.y-lip.position.y)>.121:return false
		high=maxf(high,support.position.y-p.y)
		grips[i]=support.position+Vector3.UP*.057
	var depth:=.0
	for n in range(1,11):
		var beyond:=n*.136
		var top:=_surface(space,border+travel*beyond)
		if not top:return false
		if top.position.y-p.y<.257:
			depth=beyond
			break
		high=maxf(high,top.position.y-p.y)
	if depth<=.0 or high-rise>.173:return false
	var landing:=_surface(space,border+travel*(depth+1.123))
	if not landing or landing.collider is AnimatableBody3D or landing.normal.y<.887:return false
	if landing.position.y-p.y>.236 or landing.position.y-p.y<-.531:return false
	if maxf(absf(landing.position.x),absf(landing.position.z))>GameData.TRAVEL_LIMIT:return false
	if not actor.world.dry_footing(landing.position):return false
	start=p
	forward=travel
	height=high
	up=p+forward*maxf(.0,distance-.417)+Vector3.UP*(height+.092)
	across=border+forward*(depth+.412)+Vector3.UP*(height+.092)
	end=landing.position+Vector3.UP*.027
	duration=clampf(.443+.109*height+.062*start.distance_to(end),.641,.886)
	# Sweep the standing capsule over the trajectory before committing.
	# The tucked pose fits inside that envelope. Recheck every live step.
	var probe:=actor.global_transform
	for j in range(1,15):
		var at:=sample(j/14.)
		if actor.test_move(probe,at-probe.origin):return false
		probe.origin=at
	material=actor.world.contact_material(lip)
	return true

func sample(t:float)->Vector3:
	if t<RISE:
		var f:=t/RISE
		var next:=start.lerp(up,f)
		next.y=lerpf(start.y,up.y,f*(2.-f))
		return next
	if t<PUSH:
		var f:=(t-RISE)/(PUSH-RISE)
		# The shoulders pass over the planted hands at the same time
		# for a narrow railing and a deep row of grain sacks.
		var advance:=up.distance_to(across)
		var glide:=.18*f+(.82*f*f*(3.-2.*f))
		var distance:=.794*f+(advance-.794)*glide*glide
		return up+forward*distance+Vector3.UP*.057*sin(f*PI)
	var falling:=(t-PUSH)/(1.-PUSH)
	var last:=across.lerp(end,falling)
	last.y=lerpf(across.y,end.y,falling*falling)
	return last

func fold()->float:
	return smoothstep(.016,.292,phase)*(1.-smoothstep(.542,.971,phase))

func begin(actor:FootController)->void:
	phase=.0
	actor.jump_buffer=.0
	actor.ground_time=.0
	actor.last_grounded=start
	actor.feet.reset()
	actor.ads_t=.0
	actor.focus=.0
	actor.yaw=atan2(-forward.x,-forward.z)
	actor.model_root.rotation.y=actor.yaw
	actor.velocity=Vector3.ZERO
	actor.stride=Vector3.ZERO
	actor.weapon.stow()
	actor._play_clip("Idle_Loop")
	actor._plant_foot(-13.)

func step(actor:FootController,dt:float)->void:
	var prior:=phase
	phase=minf(1.,phase+dt/duration)
	var step_to:=sample(phase)
	var blocked:=actor.move_and_collide(step_to-actor.position)
	if prior<RISE and phase>=RISE:SoundEngine.footstep(material,-21.)
	actor.speed=0.
	if blocked or phase>=1.:
		# A moving object may enter the lane after the initial clearance check.
		# Resume gravity at the point of contact rather than snapping to the end.
		phase=-1.
		actor.velocity=Vector3.DOWN*.7
		if not blocked:
			actor.stride=forward*3.212
			actor.land=.757
			actor._plant_foot(-11.)
		actor.move_and_slide()

