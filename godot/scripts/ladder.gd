extends RefCounted

## The origin of the steelwork is the head of the ladder. Negative Z is
## the water side, so the same contacts hold on the way up and back down.
const PITCH:=.306
const STANDOFF:=.446
const STEP_OVER:=1.344
var active:=false
var rail:Node3D
var height:=.0
var travel:=.0
var speed:=.0
var mount:=.0
var approaching:=.0
var starting_point:=Vector3.ZERO
var from_water:=false
var yaw:=.0

static func approach(structure:Node3D)->Vector2:
	# Enough space to line up before the last kick into the low rung.
	var p:=structure.to_global(Vector3(.0,.0,-1.521))
	return Vector2(p.x,p.z)

static func install(world:WorldBuilder,structure:Node3D)->void:
	var deck:=structure.to_global(Vector3(.0,.041,STEP_OVER-STANDOFF))
	var pool:=structure.to_global(Vector3(.0,.0,-.724))
	pool.y=world.water_y-preload("res://scripts/swimming.gd").DRAFT
	for low in [true,false]:
		world.interactables.append({"action":"ladder","on_foot":true,"pos":pool if low else deck,
			"label":"攀上检修梯" if low else "沿梯下到水面","radius":1.164 if low else 1.013,
			"rail":structure,"low":low})

func locate(structure:Node3D,water_y:float)->void:
	rail=structure
	height=rail.global_position.y-water_y+preload("res://scripts/swimming.gd").DRAFT
	yaw=atan2(-rail.global_basis.z.x,-rail.global_basis.z.z)

func sample(distance:float)->Vector3:
	var along:=maxf(.0,distance-height)
	var rise:=minf(.0,distance-height)
	var high_step:=.046+.096*sin(PI*along/STEP_OVER)
	return rail.to_global(Vector3(.0,rise+high_step,along-STANDOFF))

func saved_landing()->Vector3:
	return sample(height+STEP_OVER if travel>height*.5 else .0)

func begin(actor:FootController,item:Dictionary)->bool:
	if active or actor.vault.active or actor.crouch>.14:return false
	locate(item.rail,actor.world.water_y)
	from_water=item.low
	var at:=rail.to_local(actor.position)
	if (from_water and (at.z>-.112 or not actor.swim.active)) or (not from_water and (at.z<.05 or not actor.is_on_floor())):return false
	travel=.0 if from_water else height+STEP_OVER
	var destination:=sample(travel)
	# The complete capsule has to fit on the near side, between the two
	# uprights, and over the deck. Neither a rock nor a parked bike is ignored.
	var frame:=actor.global_transform
	if actor.test_move(frame,destination-actor.position):return false
	for segment in [[.0,height],[height,height+STEP_OVER]]:
		frame.origin=sample(segment[0])
		if actor.test_move(frame,sample(segment[1])-frame.origin):return false
	active=true
	mount=.0
	approaching=clampf(.186+actor.position.distance_to(destination)*.206,.221,.518)
	starting_point=actor.position
	speed=.0
	actor.swim.reset(actor)
	actor.feet.reset()
	actor.enter_lift()
	actor.last_grounded=sample(travel)
	actor.ads_t=.0
	actor.focus=.0
	actor.run_fraction=.0
	actor.speed=.0
	actor.air=.0
	actor.land=.0
	actor._play_clip("Idle_Loop")
	SoundEngine.play_at("rung",destination+Vector3.UP,-15.)
	return true

func release(actor:FootController)->void:
	if not active:return
	active=false
	actor.ground_time=.0
	actor.jump_buffer=.0
	actor.velocity=Vector3.DOWN*.223
	actor.last_grounded=saved_landing()
	actor.swim.measure(actor,.0,true)
	actor.feet.reset()
	if travel>=height:actor.land=.381
	elif travel<.853:actor.world.water.splash(actor.position,.425)
	SoundEngine.play_at("rung",actor.position+Vector3.UP,-15.8)

func step(actor:FootController,dt:float)->void:
	var last:=travel
	var movement:=GameData.pad.movement()
	var target:Vector3
	var end:=height+STEP_OVER
	if mount<1.:
		mount=minf(1.,mount+dt/approaching)
		var k:=smoothstep(.0,1.,mount)
		target=starting_point.lerp(sample(travel),k)
		actor.yaw=lerp_angle(actor.yaw,yaw,k)
		actor.model_root.rotation.y=actor.yaw
		actor.cam_yaw=lerp_angle(actor.cam_yaw,yaw,1.-exp(-dt*9.73))
		actor.cam_pitch=lerpf(actor.cam_pitch,.041 if from_water else -.291,1.-exp(-dt*7.9))
	else:
		# Commit to the first pair of rungs and the final step over
		# the deck. Everywhere else the player can stop or reverse.
		var input:=-movement.y
		if from_water and travel<.551 and input>=.0:input=1.
		if not from_water and travel>height-.405 and input<=.0:input=-1.
		if travel>height-.034 and speed>.0:input=1.
		if travel<.211 and speed<.0:input=-1.
		var rate:=1.92 if GameData.pad.sprint() else 1.162
		speed=move_toward(speed,input*rate,dt*6.974)
		travel=clampf(travel+dt*speed,.0,end)
		target=sample(travel)
		if floori(minf(last,height)/PITCH)!=floori(minf(travel,height)/PITCH):
			SoundEngine.play_at("rung",actor.position+Vector3.UP*.7,-15.133,.154)
		if last<height and travel>=height:SoundEngine.footstep(&"steel",-15.7)
		if last>height and travel<=height:SoundEngine.play_at("rung",actor.position,-13.07)
	var hit:=actor.move_and_collide(target-actor.position)
	if hit and actor.position.distance_to(target)>.009:
		# A vehicle may have moved onto the exit after the climb began.
		# Allow the player to go down again, never snap through the vehicle.
		if mount<1. or absf(travel-last)<.0001:
			release(actor)
			return
		travel=last
		speed=.0
	if mount>=1. and ((travel>=end and speed>.0) or (travel<=.0 and speed<.0)):
		release(actor)

func amount()->float:
	return smoothstep(.0,1.,mount)*(1.-smoothstep(height-.138,height+.871,travel))

# The upper limb and the opposite boot move together. The other pair
# remain planted in world space for one complete rung of movement.
func pressure(side:int)->float:
	var pull:=fposmod(minf(travel,height)/PITCH-side,2.)
	var opened:=smoothstep(.0,.193,pull)*(1.-smoothstep(.757,1.,pull))
	return amount()*lerpf(.861,.057,opened)

func hold(side:int,hand:bool)->Vector3:
	var station:=minf(travel,height)/PITCH
	var offset:=float(side if hand else 1-side)
	var start:=floorf((station-offset)*.5)*2.+offset
	var u:=smoothstep(.044,.947,station-start)
	var rung:=start+2.*u+(5. if hand else .0)
	var lift:=sin(PI*u)
	var y:=rung*PITCH-height-.039
	var s:=1. if side==0 else -1.
	var handrail:=smoothstep(-.104,.243,y)
	if hand:
		return Vector3(lerpf(.211,.436,handrail)*s,minf(y+.0322,.947),-.087-.108*lift)
	return Vector3(s*(.171+.079*lift),y+.099+.047*lift,-.179-.13*lift)
