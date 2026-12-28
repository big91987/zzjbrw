extends "res://scripts/limb_ik.gd"

## Add contact and aiming to the sampled locomotion clips on the fitted driver.
var actor
var bones:={}
var arm_lengths:=[]
var leg_lengths:=[]
var eye_shift:=Vector2.ZERO
var head_turn:=.0
var head_tilt:=.0
var body_yaw:=0.
var time:=0.
var blink_time:=2.
var face:MeshInstance3D
var blink:= -1
var shapes:={}
var squint:=.0
var exertion:=.0
var breath_phase:=.0
var next_glance:=1.71
var fixation:=Vector2.ZERO
var previous_view:=Vector2.ZERO
var still_for:=.0
const MOODS:=["冷峻","自然","浅笑"]
var portrait_mood:=.0
var trail:= -1
var gust:= -1
var airflow:=.0
var curl:Array[int]=[]
var jacket_curl:Array[int]=[]
var tilt:=0.
var soles:=[0.,0.]
var ground_bias:=0.
var grip_error:=0.
var sole_error:=.0
var portrait_turn:=INF

func setup(driver,mesh:MeshInstance3D)->void:
	actor=driver
	skeleton=get_skeleton()
	face=mesh
	blink=mesh.find_blend_shape_by_name("Blink")
	for key in ["Squint","Knit","BrowUp","Smile","Press","JawOpen"]:
		shapes[key]=mesh.find_blend_shape_by_name(key)
		assert(shapes[key]>=0,"Missing face shape "+key)
	skeleton.skeleton_updated.connect(_face_axes)
	trail=mesh.find_blend_shape_by_name("Trail")
	gust=mesh.find_blend_shape_by_name("Gust")
	for i in skeleton.get_bone_count():
		bones[skeleton.get_bone_name(i)]=i
	for side in [".L",".R"]:
		curl.append(mesh.find_blend_shape_by_name("Curl"+side))
		jacket_curl.append(actor.jacket.find_blend_shape_by_name("Curl"+side))
		arm_lengths.append(_limb(["UpperArm","LowerArm","Hand"],side))
		leg_lengths.append(_limb(["UpperLeg","LowerLeg","Foot"],side))

# Read the result after the locomotion clip, head tracking and IK.
# The mesh's own transform then takes both axes into the current camera.
func _face_axes()->void:
	var head:=skeleton.get_bone_global_pose(bones.Head).basis*skeleton.get_bone_global_rest(bones.Head).basis.inverse()
	face.set_instance_shader_parameter("face_right",head.x)
	face.set_instance_shader_parameter("face_forward",head.z)

func _turn(index:int,axis:Vector3,amount:float)->void:
	var p:=skeleton.get_bone_global_pose(index)
	p.basis=Basis(axis,amount)*p.basis
	skeleton.set_bone_global_pose(index,p)

func _look_yaw(limit:float)->float:
	# Once the camera looks back at the rider, bring the gaze ahead.
	# Either side of the +/- PI seam must give the same relaxed pose.
	var offset:=angle_difference(actor.yaw,actor.cam_yaw)
	return clampf(offset,-limit,limit)*(1.-smoothstep(PI*.5,deg_to_rad(165.),absf(offset)))

func _expression(dt:float,free:bool)->void:
	var seated:=is_finite(portrait_turn)
	var riding:bool=actor.bike and actor.bike.occupied
	var aim:float=actor.ads_t if free and not seated else .0
	var study:float=actor.focus if free and not seated else .0
	var drawn:float=actor.weapon.drawn if free and not seated else .0
	var recoil:float=smoothstep(.0,.067,actor.weapon.kick)*drawn
	var impact:float=maxf(recoil,actor.land if free and not seated else .0)
	var speed:float=actor.speed if free and not seated else .0
	var wind:float=smoothstep(4.,16.,absf(actor.bike.speed)) if riding else .0
	var effort:=smoothstep(2.8,6.84,speed)
	if actor.swim.active:effort=.38+.37*actor.swim.drive
	# Exertion fades after braking. The jaw lags the first fast strides
	# and settles across several breaths instead of snapping shut.
	exertion=lerpf(exertion,effort,1.-exp(-dt*(2.23 if effort>exertion or seated else .63)))
	breath_phase=fmod(breath_phase+dt*(1.48+4.43*exertion),TAU)
	var exhale:=smoothstep(-.75,.98,sin(breath_phase))
	var calm:float=(1.-drawn)*(1.-study)*(1.-exertion)*(1.-wind)
	var target:=Vector2.ZERO
	if seated:
		target.x=-portrait_turn*4.2
	elif free or riding:
		target=Vector2(_look_yaw(.81)*4.67,clampf(actor.cam_pitch*3.1,-2.33,2.33))
	# Short fixations separated by holds. Let the eyes acquire a point
	# before the neck catches up. Never scan over the player's gun sight.
	if time>=next_glance:
		var glance:=randf_range(-1.,1.)
		fixation=Vector2(glance*2.21,randf_range(-.78,.52)) if absf(glance)>.34 else Vector2.ZERO
		next_glance=time+randf_range(.56,1.66) if fixation!=Vector2.ZERO else time+randf_range(1.14,2.74)
	var motion:=absf(angle_difference(previous_view.x,actor.cam_yaw))+absf(previous_view.y-actor.cam_pitch)
	previous_view=Vector2(actor.cam_yaw,actor.cam_pitch)
	still_for=still_for+dt if motion<.12*dt else .0
	var glance_weight:=calm*smoothstep(.31,.76,still_for) if free and not seated else .0
	target+=fixation*glance_weight
	target.y+=.42+.52*aim
	eye_shift=eye_shift.move_toward(eye_shift.lerp(target,1.-exp(-23.*dt)),dt*13.7)
	face.set_instance_shader_parameter("eye_shift",eye_shift)
	# Eyes settle on the point before the head catches up. This modifies
	# only the visible skeleton, never the camera or the weapon transform.
	var follow:=_look_yaw(.657)*.67 if free and not seated else .0
	head_turn=lerpf(head_turn,follow+.023*fixation.x*glance_weight,1.-exp(-dt*(12.6+12.*aim)))
	head_tilt=lerpf(head_tilt,-.0135*fixation.x*glance_weight,1.-exp(-dt*5.84))

	if time>blink_time+.15:blink_time=time+randf_range(2.203,5.151)+1.68*aim
	var t:=time-blink_time
	var closed:=1.-smoothstep(.016,.066 if t<.0 else .119,absf(t))
	var listen:=smoothstep(.15,1.73,absf(eye_shift.x))*glance_weight
	var half_smile:=maxf(.0,portrait_mood) if seated else .0
	var stern:=maxf(.0,-portrait_mood) if seated else .0
	var press:=.29+.22*drawn+.36*aim+.68*stern-.52*half_smile-.21*exertion-.17*listen
	var knit:=.58+.12*drawn+.25*aim+.16*study+.39*stern-.32*half_smile-.17*listen
	var squeeze:=.115+.43*aim+.21*study+.22*wind+.18*exertion+.48*impact+.245*half_smile+.294*stern
	var lift:=.045+.38*listen+.12*exertion+.068*exhale*calm+.361*half_smile
	var jaw:=exertion*(.23+.51*exhale)*(1.-.88*aim) if not seated else .0
	squint=lerpf(squint,clampf(squeeze,.0,1.),1.-exp(-dt*19.))
	# Keep the eyelids on the same closing arc even during recoil.
	var narrow:=squint*(1.-closed)
	face.set_blend_shape_value(blink,closed)
	face.set_blend_shape_value(shapes.Squint,narrow)
	face.set_instance_shader_parameter("lid_shadow",.26*narrow+.65*closed)
	for part in [blink,shapes.Squint]:
		actor.silhouette.set_blend_shape_value(part,face.get_blend_shape_value(part))
	# The eyes find their mark first. The brow relaxes before the mouth
	# uncoils into a smile. Keep jaw timing tied to the breathing cycle.
	var brow:=1.-exp(-dt*14.2)
	var lips:=1.-exp(-dt*10.7)
	_morph(shapes.Knit,knit,brow)
	_morph(shapes.BrowUp,lift,brow)
	_morph(shapes.Smile,.72*half_smile+.059*calm*exhale,1.-exp(-dt*6.83))
	_morph(shapes.Press,press,lips)
	_morph(shapes.JawOpen,jaw,lips)
	actor.silhouette.set_blend_shape_value(shapes.JawOpen,face.get_blend_shape_value(shapes.JawOpen))

func _morph(index:int,amount:float,blend:float)->void:
	face.set_blend_shape_value(index,lerpf(face.get_blend_shape_value(index),clampf(amount,.0,1.),blend))

func _wind(dt:float)->void:
	# Use the same wind on the visible hair and hem, the reflection and
	# the shadow. Fade it out when the wearer enters the water.
	var speed:float=absf(actor.bike.speed) if actor.bike and actor.bike.occupied else actor.speed
	var wind:float=smoothstep(.38,7.4,speed)*(1.-actor.swim.blend)
	airflow=lerpf(airflow,wind,1.-exp(-dt*7.2))
	var ripple:=.49+.26*sin(time*6.67)+.24*cos(time*9.24+airflow*sin(actor.gait))
	for skin in [face,actor.silhouette]:
		skin.set_blend_shape_value(trail,airflow)
		skin.set_blend_shape_value(gust,ripple*(.36+.64*airflow))

func _process_modification_with_delta(delta:float)->void:
	if not actor or not actor.visible:return
	var free:bool=not (actor.boarding.active or actor.vault.active or actor.swim.blend>.0 or (actor.bike and actor.bike.occupied))
	var closing:=.39+.83*smoothstep(.85,4.69,actor.speed) if free else .0
	for i in 2:
		var grip:int=actor.weapon.grip_indices[i]
		var covered:=face.get_blend_shape_value(grip)
		actor.silhouette.set_blend_shape_value(grip,covered)
		var pressure:float=actor.ladder.pressure(i) if actor.ladder.active else closing*(1.-covered)
		face.set_blend_shape_value(curl[i],pressure)
		actor.jacket.set_blend_shape_value(jacket_curl[i],pressure)
		actor.silhouette.set_blend_shape_value(curl[i],pressure)
	var dt:=clampf(delta,0.,.084)
	time+=dt
	_wind(dt)
	_expression(dt,free)
	if is_finite(portrait_turn):
		_portrait()
		return
	if actor.vault.active:
		_vault(actor.vault)
		return
	if actor.boarding.active:
		_climb(actor.boarding)
		return
	if actor.bike and actor.bike.occupied:
		_ride(actor.bike)
		return
	if actor.ladder.active:
		_rungs(actor.ladder)
		return
	if actor.swim.blend>.0:
		_swim(actor.swim)
		return
	var aiming:=GameData.weapon_drawn
	var lower:float=actor.crouch
	var spin:float=actor.strafe if aiming or actor.first_person else .0
	body_yaw=lerpf(body_yaw,spin,1.-exp(-14.3*dt))
	var airborne:float=actor.air
	var sway:float=actor.sway
	var walk=actor.feet
	var weight:float=walk.blend
	# These retargeted clips were recorded in a low combat stance. Measure
	# the current spine so blending clips can't add a second forward lean.
	if weight>.0:
		var spine:=skeleton.get_bone_global_pose(bones.Neck).origin-skeleton.get_bone_global_pose(bones.Hips).origin
		var pitch:=atan2(spine.z,spine.y)
		var lean:float=.068+.117*walk.jog+.117*walk.sprint+.019*cos(actor.gait*2.)
		var balance:float=(lean-pitch)*weight*(1.-lower*.81)
		_turn(bones.Hips,Vector3.RIGHT,balance)
		_turn(bones.Torso,Vector3.BACK,atan2(spine.x,spine.y)*weight*(.58+.42*walk.jog))
		var shoulders:=skeleton.get_bone_global_pose(arm_lengths[0].a).origin-skeleton.get_bone_global_pose(arm_lengths[1].a).origin
		_turn(bones.Chest,Vector3.UP,atan2(shoulders.z,shoulders.x)*weight*walk.jog*(.84 if aiming else .53))
		_turn(bones.Neck,Vector3.RIGHT,-balance*.69)
	_turn(bones.Hips,Vector3.UP,body_yaw)
	_turn(bones.Abdomen,Vector3.UP,-body_yaw*.49)
	_turn(bones.Chest,Vector3.UP,-body_yaw*.51)
	_turn(bones.Torso,Vector3.RIGHT,.224*lower)
	_turn(bones.Chest,Vector3.BACK,sway)
	var hip:=skeleton.get_bone_global_pose(bones.Hips)
	var feet:Array[Vector3]=[]
	var low:=INF
	for i in 2:
		var foot:=skeleton.get_bone_global_pose(leg_lengths[i].c)
		var rest:=skeleton.get_bone_global_rest(leg_lengths[i].c)
		var placed:=foot*rest.affine_inverse()
		var heel:=placed*Vector3(rest.origin.x,.0,rest.origin.z-.052)
		var toe:=placed*Vector3(rest.origin.x,.0,rest.origin.z+.142)
		var sole:=minf(heel.y,toe.y)
		low=minf(low,sole)
		feet.append(foot.origin)
		soles[i]=sole
	var base:=clampf(-low,-.123,.032)
	ground_bias=lerpf(ground_bias,base,1.-exp(-dt*15.))
	var drop:=ground_bias
	sole_error=.0
	var shoes:Array[Transform3D]=[]
	if weight>.0:
		var local:=skeleton.global_transform.affine_inverse()
		# The pelvis follows the supporting leg. At heel strike the straight
		# knee puts a hard upper bound on its height, including on stairs.
		# The low point of a run is mid-stance. In a walk it's the short
		# double-support interval between the two single-leg balances.
		var support:float=cos(actor.gait*2.-TAU*walk.duty*walk.jog)
		var height:float=.909-.032*walk.jog-(.033+.011*walk.jog+.008*walk.sprint)*support
		var stride_drop:float=height-hip.origin.y
		for i in 2:
			var shoe:Transform3D=local*walk.ankle[i]
			shoes.append(shoe)
			var thigh:=skeleton.get_bone_global_pose(leg_lengths[i].a).origin
			var reach:float=leg_lengths[i].upper+leg_lengths[i].lower-.006
			var delta_ankle:=thigh-shoe.origin
			var available:=sqrt(maxf(.0,reach*reach-delta_ankle.x**2-delta_ankle.z**2))
			stride_drop=minf(stride_drop,available-delta_ankle.y)
		drop=lerpf(drop,maxf(-.247,stride_drop),weight)
	hip.origin.y+=drop-.449*lower-.092*airborne-.079*actor.land
	hip.origin.z-=.108*lower
	skeleton.set_bone_global_pose(bones.Hips,hip)
	for i in 2:
		var side:=1. if i==0 else -1.
		var lift:=maxf(.0,float(soles[i])-low)
		var offset:float=actor.foot_heights[i] if actor.is_on_floor() else .0
		var goal:=feet[i]+Vector3(.034*side*lower,offset+ground_bias,.059*lower)
		goal.y=maxf(goal.y,feet[i].y-soles[i]+offset+minf(.01,lift))
		goal+=Vector3(0.,.164,.096*side)*airborne
		if weight>.0:goal=goal.lerp(shoes[i].origin,weight)
		var error:=_solve(leg_lengths[i],goal,Vector3(.215*side,0.,1.).rotated(Vector3.UP,body_yaw))
		if weight>.0:
			var index:int=leg_lengths[i].c
			var placed:=skeleton.get_bone_global_pose(index)
			var aligned:=shoes[i].basis*skeleton.get_bone_global_rest(index).basis
			placed.basis=placed.basis.slerp(aligned.orthonormalized(),weight).orthonormalized()
			skeleton.set_bone_global_pose(index,placed)
			if walk.planted[i]:sole_error=maxf(sole_error,error)
	var look:float=actor.cam_pitch
	# Keep the eyes on the path instead of inheriting the full rotation
	# of the shoulders. Look independently when orbiting a stationary rider.
	var gaze:=head_turn
	var forward:=skeleton.get_bone_global_pose(bones.Head).basis*skeleton.get_bone_global_rest(bones.Head).basis.inverse().z
	var neck_pitch:=asin(clampf(forward.y,-1.,1.))*.883-look*(.536 if aiming else .306)-.17*lower
	var right:=Vector3.RIGHT.rotated(Vector3.UP,gaze)
	_turn(bones.Neck,Vector3.UP,gaze-atan2(forward.x,forward.z)*.847)
	_turn(bones.Neck,right,neck_pitch*.52)
	_turn(bones.Head,right,neck_pitch*.48+.044+.0085*cos(breath_phase))
	_turn(bones.Head,Vector3.BACK,head_tilt)
	if weight>.0:
		# The chest rocks with each footfall. Keep the eyes near the horizon.
		var head:=skeleton.get_bone_global_pose(bones.Head).basis*skeleton.get_bone_global_rest(bones.Head).basis.inverse()
		_turn(bones.Head,head.z.normalized(),-atan2(head.x.y,head.y.y)*.63*weight)
	grip_error=0.
	var drawn:float=actor.weapon.drawn
	if free and drawn<actor.weapon.BRACE and weight*(1.-lower)>.001:
		_swing(walk,weight*(1.-lower))
	if drawn>.0 and actor.weapon.visible:
		# Reach from the live arm swing. On the return stroke the support
		# hand leaves first, and the gun hand follows the grip to the belt.
		_turn(bones.Chest,Vector3.RIGHT,-look*.296*smoothstep(.393,.927,drawn))
		for i in 2:
			var wrist:Vector3=skeleton.to_local(actor.weapon.hands[i])
			var bend:=Vector3(.77 if i==0 else -.77,-1.,-.453)
			# With the grip beside the hip, a lowered elbow is almost on
			# the shoulder-to-wrist line. Keep the elbow behind the grip
			# until it passes the chest, especially on a forward lean.
			if i==1:
				var extension:=wrist.z-skeleton.get_bone_global_pose(arm_lengths[i].a).origin.z
				bend=Vector3(-.632,-.078,-1.28).lerp(bend,smoothstep(.052,.308,extension))
			var reach:=smoothstep(.071,.437,drawn) if i==0 else smoothstep(.0,actor.weapon.TAKE_GRIP,drawn)
			if reach<=.0:continue
			var err:=_solve(arm_lengths[i],wrist,bend,reach)
			if reach==1.:grip_error=maxf(grip_error,err)
	_clear_collar()

func _clear_collar()->void:
	# The lapels rise beside the neck. Only lift the chin as it nears the
	# folded edge, after both the animation and aiming have turned the chest.
	var chest:=skeleton.get_bone_global_pose(bones.Chest)
	var head:=skeleton.get_bone_global_pose(bones.Head)
	var chin:=chest.affine_inverse()*(head*Vector3(.0,-.062,.094))
	var height:=.349+.054*smoothstep(.03,.10,absf(chin.x))
	var overlap:=height-chin.y
	if overlap<=.0:return
	var lift:=overlap*8.2*smoothstep(.0,.013,overlap)
	var axis:=head.basis.x.normalized()
	_turn(bones.Neck,axis,-lift*.53)
	_turn(bones.Head,axis,-lift*.47)

func _swing(walk,weight:float)->void:
	# Mirror the legs with a bent elbow on the drive and an open elbow
	# behind the hip. Reference the planted step, even across clip changes.
	for i in 2:
		var arm:Dictionary=arm_lengths[i]
		var side:=1. if i==0 else -1.
		var pump:=cos(actor.gait+PI*i-TAU*(.483-.121*walk.jog))
		var upper:float=-.215-.225*walk.jog+(.324+.419*walk.jog+.201*walk.sprint)*pump
		var fore:float=upper+.529+1.079*walk.jog+(.083+.207*walk.jog)*pump
		var shoulder:=skeleton.get_bone_global_pose(arm.a).origin
		var wrist:Vector3=shoulder+Vector3.DOWN.rotated(Vector3.LEFT,upper)*arm.upper+Vector3.DOWN.rotated(Vector3.LEFT,fore)*arm.lower
		wrist.x=side*(.245-.043*walk.jog-(.009+.066*walk.jog)*pump)
		_solve(arm,wrist,Vector3(.383*side,-.64,-1.),weight)
		# Thumb up on the drive. The palm faces the ribs as it passes
		# the belt, even if retargeting has twisted the elbow.
		var hand:=skeleton.get_bone_global_pose(arm.c)
		var fingers:=skeleton.get_bone_global_pose(arm.b).origin.direction_to(hand.origin)*side
		var back:=Vector3(side,.0,.13).slide(fingers).normalized()
		var aligned:=Basis(fingers,back,fingers.cross(back))*skeleton.get_bone_global_rest(arm.c).basis
		hand.basis=hand.basis.slerp(aligned,weight*.929).orthonormalized()
		skeleton.set_bone_global_pose(arm.c,hand)

func _portrait()->void:
	# The turn belongs to the shoulders. The feet stay on the rug and
	# the pneumatic release. Keep the sitter's gaze close to the lens.
	var hip:=skeleton.get_bone_global_pose(bones.Hips)
	hip.origin=Vector3(0.,.691,-.029)
	hip.basis=skeleton.get_bone_global_rest(bones.Hips).basis
	skeleton.set_bone_global_pose(bones.Hips,hip)
	_turn(bones.Torso,Vector3.UP,portrait_turn*.41)
	_turn(bones.Chest,Vector3.UP,portrait_turn*.59)
	_turn(bones.Neck,Vector3.UP,-portrait_turn*.72)
	_turn(bones.Head,Vector3.RIGHT,-.129)
	grip_error=.0
	sole_error=.0
	for i in 2:
		var side:=1. if i==0 else -1.
		var boot:=Vector3(.226,.081,.336) if i==0 else Vector3(-.441,.308,.351)
		sole_error=maxf(sole_error,_solve(leg_lengths[i],boot,Vector3(.254*side,.157,1.)))
		var ankle:int=leg_lengths[i].c
		var shoe:=skeleton.get_bone_global_pose(ankle)
		shoe.basis=Basis(Vector3.UP,side*.128)*Basis(Vector3.RIGHT,.0 if i==0 else .291)*skeleton.get_bone_global_rest(ankle).basis
		skeleton.set_bone_global_pose(ankle,shoe)
		var knee:=skeleton.get_bone_global_pose(leg_lengths[i].b).origin
		var wrist:=Vector3(.186*side,.788,.216).lerp(knee+Vector3(.0,.15,-.15),.419)
		grip_error=maxf(grip_error,_solve(arm_lengths[i],wrist,Vector3(.891*side,-.625,-.838)))
		var hand:int=arm_lengths[i].c
		var palm:=skeleton.get_bone_global_pose(hand)
		palm.basis=Basis(Vector3.RIGHT,.392)*Basis(Vector3.UP,-1.532*side)*skeleton.get_bone_global_rest(hand).basis
		skeleton.set_bone_global_pose(hand,palm)
		face.set_blend_shape_value(curl[i],.22)
	actor.weapon.set_grip(.0,.0)

func _rungs(move)->void:
	var grip:float=move.amount()
	var rhythm:float=PI*move.travel/move.PITCH
	var hip:=skeleton.get_bone_global_pose(bones.Hips)
	var stand:=skeleton.get_bone_global_rest(bones.Hips)
	hip.origin=hip.origin.lerp(Vector3(.016*sin(rhythm),.852+.008*sin(2.*rhythm),.051),grip)
	hip.basis=hip.basis.slerp(stand.basis,grip)
	skeleton.set_bone_global_pose(bones.Hips,hip)
	_turn(bones.Torso,Vector3.RIGHT,-.039*grip)
	_turn(bones.Chest,Vector3.UP,-.081*grip*cos(rhythm))
	_turn(bones.Neck,Vector3.RIGHT,-.106*grip)
	_turn(bones.Head,Vector3.RIGHT,-.119*grip)
	grip_error=.0
	sole_error=.0
	for i in 2:
		var side:=1. if i==0 else -1.
		var hand:Dictionary=arm_lengths[i]
		var foot:Dictionary=leg_lengths[i]
		var hold:Vector3=move.hold(i,true)
		var high:=smoothstep(1.207,1.78,hold.y-move.travel+move.height)
		var shoulder_joint:int=bones["Shoulder.L" if i==0 else "Shoulder.R"]
		_turn(shoulder_joint,Vector3.BACK,side*(.089+.532*high)*grip)
		_turn(shoulder_joint,Vector3.UP,-side*.389*grip)
		var aim:=skeleton.to_local(move.rail.to_global(hold))
		var boot:=skeleton.to_local(move.rail.to_global(move.hold(i,false)))
		grip_error=maxf(grip_error,_solve(hand,aim,Vector3(.646*side,-.931,-.338),grip))
		sole_error=maxf(sole_error,_solve(foot,boot,Vector3(.67*side,.1,.823),grip))
		var knuckle:=skeleton.get_bone_global_pose(hand.c)
		var turn:=smoothstep(.0,.266,hold.y)
		# The grip runs obliquely under the knuckles, from the heel of
		# the index finger to the second joint of the little finger.
		var palm:=(Basis(Vector3.BACK,side*turn*PI*.5)*Basis(Vector3.RIGHT,-.254)
			*Basis(Vector3.BACK,side*.266)*Basis(Vector3.UP,-side*(PI*.5+.303)))
		knuckle.basis=knuckle.basis.slerp(palm*skeleton.get_bone_global_rest(hand.c).basis,grip)
		skeleton.set_bone_global_pose(hand.c,knuckle)
		var ankle:=skeleton.get_bone_global_pose(foot.c)
		ankle.basis=ankle.basis.slerp(Basis(Vector3.RIGHT,.063)*skeleton.get_bone_global_rest(foot.c).basis,grip)
		skeleton.set_bone_global_pose(foot.c,ankle)

func _swim(stroke)->void:
	# Head-up breaststroke. Widen the hands, fold them under the sternum
	# and recover while the heels whip back. A stationary swimmer sculls.
	var t:float=stroke.phase
	var drive:float=stroke.drive
	var amount:float=stroke.blend
	var pull:float=stroke.pull()
	var open:=smoothstep(.074,.308,t)*(1.-smoothstep(.329,.532,t))
	var bend:=smoothstep(.252,.451,t)*(1.-smoothstep(.525,.742,t))
	var gather:=smoothstep(.302,.56,t)*(1.-smoothstep(.597,.772,t))
	var kick:=smoothstep(.492,.65,t)*(1.-smoothstep(.658,.844,t))
	var bob:=sin(TAU*t)
	var hip:=skeleton.get_bone_global_pose(bones.Hips)
	var angle:=lerpf(.131,1.158-.226*pull,drive)
	var rest:=skeleton.get_bone_global_rest(bones.Hips)
	hip.basis=hip.basis.slerp(Basis(Vector3.RIGHT,angle)*rest.basis,amount)
	hip.origin=hip.origin.lerp(Vector3(.0,lerpf(.827+.027*bob,1.118-.024*pull,drive),-.143*drive),amount)
	skeleton.set_bone_global_pose(bones.Hips,hip)
	for bone in [bones.Abdomen,bones.Torso,bones.Chest,bones.Neck,bones.Head]:
		var q:=skeleton.get_bone_pose_rotation(bone)
		skeleton.set_bone_pose_rotation(bone,q.slerp(skeleton.get_bone_rest(bone).basis.get_rotation_quaternion(),amount))
	_turn(bones.Chest,Vector3.RIGHT,-.156*angle*amount)
	_turn(bones.Neck,Vector3.RIGHT,-.501*angle*amount)
	_turn(bones.Head,Vector3.RIGHT,-.271*angle*amount)
	for i in 2:
		var side:=1. if i==0 else -1.
		var arm:Dictionary=arm_lengths[i]
		var upper:=skeleton.get_bone_global_pose(arm.a).origin
		var scull:=Vector3(side*(.236+.15*bob),-.114+.049*cos(t*TAU),.218+.125*cos(t*TAU))
		var catch:=Vector3(side*(-.112+.403*open-.021*bend),-.072-.171*bend-.081*open,.488-.298*bend-.142*open)
		_solve(arm,upper+scull.lerp(catch,drive),Vector3(side,-.423,-.261),amount)
		var hand:=skeleton.get_bone_global_pose(arm.c)
		var sweep:=lerpf(.416*bob,.571*open-.356*bend,drive)
		var palm:=Basis(Vector3.UP,side*(sweep-PI*.5))*Basis(Vector3.BACK,-side*(.117+.283*pull))
		hand.basis=hand.basis.slerp(palm*skeleton.get_bone_global_rest(arm.c).basis,amount)
		skeleton.set_bone_global_pose(arm.c,hand)
		var leg:Dictionary=leg_lengths[i]
		var thigh:=skeleton.get_bone_global_pose(leg.a).origin
		var tread:=Vector3(side*(.19+.072*bob*side),-.648+.091*side*bob,-.107+.216*side*cos(TAU*t))
		var push:=Vector3(side*(.013+.117*gather+.286*kick),-.274+.167*gather,-.819+.475*gather+.134*kick)
		var heel:=tread.lerp(push,drive)
		var pole:=Vector3(side*(.356+.717*gather),heel.z,-heel.y)
		_solve(leg,thigh+heel,pole,amount)
		var ankle:=skeleton.get_bone_global_pose(leg.c)
		var toes:=Basis(Vector3.UP,side*(.091+.781*gather))*Basis(Vector3.RIGHT,lerpf(.761,2.656-1.72*gather,drive))
		ankle.basis=ankle.basis.slerp(toes*skeleton.get_bone_global_rest(leg.c).basis,amount)
		skeleton.set_bone_global_pose(leg.c,ankle)

func _vault(move)->void:
	# Brace at the measured edge. Draw up the trailing heel while the lead
	# knee clears the lip, then extend the front leg before the landing.
	var t:float=move.phase
	var tuck:float=move.fold()
	var reach:=smoothstep(.016,.302,t)*(1.-smoothstep(.42,.581,t))
	var hip:=skeleton.get_bone_global_pose(bones.Hips)
	hip.origin.y-=tuck*(.791-.291*smoothstep(.412,.543,t))
	hip.origin.z+=tuck*(.043-.171*smoothstep(.342,.555,t))
	skeleton.set_bone_global_pose(bones.Hips,hip)
	_turn(bones.Hips,Vector3.RIGHT,.282*tuck)
	_turn(bones.Torso,Vector3.RIGHT,.742*tuck)
	_turn(bones.Chest,Vector3.RIGHT,.307*tuck)
	_turn(bones.Abdomen,Vector3.BACK,.079*tuck)
	_turn(bones.Neck,Vector3.RIGHT,-.506*tuck)
	_turn(bones.Head,Vector3.RIGHT,-.446*tuck)
	grip_error=.0
	for i in 2:
		var side:=1. if i==0 else -1.
		var lift:=smoothstep(.22,.458,t)
		var draw:=smoothstep(.402+i*.042,.68+i*.058,t)
		var boot:=Vector3(.148*side,-.192+.077*side,-.667+.079*side)
		boot.y+=lift*.293
		boot=boot.lerp(Vector3(.152*side,.173,.048+.183*side),draw)
		boot=boot.lerp(Vector3(.133*side,.097,.371*side),smoothstep(.682,.916,t))
		# Perpendicular in the sagittal plane. A fixed pole flips the
		# kneecap when the heel passes under the pelvis.
		var leg:=boot-skeleton.get_bone_global_pose(leg_lengths[i].a).origin
		var bend:=Vector3(.053*side,leg.z,-leg.y)
		var drive:=smoothstep(.024,.252,t)*(1.-smoothstep(.825,.998,t))
		_solve(leg_lengths[i],boot,bend,drive)
		var ankle:int=leg_lengths[i].c
		var foot:=skeleton.get_bone_global_pose(ankle)
		var toe:=Basis(Vector3.RIGHT,.883-.961*draw)*skeleton.get_bone_global_rest(ankle).basis
		foot.basis=foot.basis.slerp(toe,drive)
		skeleton.set_bone_global_pose(ankle,foot)
		var wrist:=skeleton.to_local(move.grips[i])
		wrist.y+=.086*sin(reach*PI)
		var err:=_solve(arm_lengths[i],wrist,Vector3(side,-.179,-.513),reach)
		if reach>.0:
			# Turn the open palms down over the cap as weight transfers.
			var hand:int=arm_lengths[i].c
			var span:=skeleton.get_bone_global_pose(hand)
			var flat:=Basis(Vector3.RIGHT,.122)*Basis(Vector3.UP,-1.335*side)*skeleton.get_bone_global_rest(hand).basis
			span.basis=span.basis.slerp(flat,smoothstep(.09,.758,reach))
			skeleton.set_bone_global_pose(hand,span)
		grip_error=maxf(grip_error,err*reach)

func _ride(bike:Courier)->void:
	# The frame leans under the rider. Resolve ankles in its frame and wrists
	# in the independently turning bar frame. At rest one boot braces the bike.
	var step:=bike.seated
	var place:=smoothstep(.25,.55,step)
	if place==.0:return
	var sweep:=smoothstep(.364,.876,step)
	var swing:=sin(PI*sweep)
	var seat:=smoothstep(.71,1.,step)
	var hip:=skeleton.get_bone_global_pose(bones.Hips)
	hip.origin=hip.origin.lerp(Vector3(.0,.899,-.191+.034*absf(bike.steering)),seat)
	hip.origin.z+=swing*.058
	skeleton.set_bone_global_pose(bones.Hips,hip)
	var tuck:=smoothstep(8.,32.,absf(bike.speed))
	var twist:=bike.steering*lerpf(.434,.042,tuck)*place-.481*swing*bike.foot_side
	_turn(bones.Torso,Vector3.RIGHT,(.28+tuck*.136+.109*absf(twist))*place+.357*swing)
	_turn(bones.Chest,Vector3.UP,twist)
	_turn(bones.Neck,Vector3.UP,-twist*.62)
	_turn(bones.Neck,Vector3.RIGHT,-.187-.12*tuck)
	_turn(bones.Head,Vector3.UP,_look_yaw(.697)*.72)
	_turn(bones.Head,Vector3.RIGHT,-.147-actor.cam_pitch*.252)
	grip_error=0.
	for i in 2:
		var side:=1. if i==0 else -1.
		var boot:=Vector3(.307*side,.393,-.087)
		if i==0:
			boot=boot.lerp(Vector3(.351,.134,-.219),bike.feet_down)
		var pole:=Vector3(.248*side,.0,1.)
		if step<1.:
			# The lead boot bears the weight. Lift the other heel clear of the
			# rear rack and plant on the outside peg before settling onto the seat.
			var anchored:=side*bike.foot_side<0.
			var point:=bike.to_global(Vector3((.41 if anchored else .713)*bike.foot_side,0.,.164 if anchored else -.146))
			point.y=bike.stand_height+.134
			if anchored:
				boot=skeleton.to_local(point).lerp(boot,smoothstep(.802,1.,step))
			else:
				var start:=bike.to_local(point)
				var stop:=bike.to_local(skeleton.to_global(boot))
				var arc:=start.lerp(stop,sweep)
				arc.y+=swing*.973
				arc.z+=swing*.663
				boot=skeleton.to_local(bike.to_global(arc))
				pole=pole.lerp(Vector3(side,-.589,-.108),swing)
		_solve(leg_lengths[i],boot,pole,place)
		var grip:=Courier.GRIP
		grip.x*=-side
		var wrist:=skeleton.to_local(bike.bars.to_global(grip-Courier.HEAD))
		grip_error=maxf(grip_error,_solve(arm_lengths[i],wrist,Vector3(.961*side,-.843,-.65),place))

func _climb(move)->void:
	var t:float=move.phase
	if t<=.0:return
	var effort:=smoothstep(.0,.112,t)*(1.-smoothstep(.769,.917,t))
	var fold:=effort*(.097+.113*smoothstep(.291,.527,t)+.097*smoothstep(.631,.718,t))
	actor.weapon.set_grip(effort*.754,effort*.754)
	var hip:=skeleton.get_bone_global_pose(bones.Hips)
	hip.origin.y-=fold
	hip.origin.z-=.097*effort
	skeleton.set_bone_global_pose(bones.Hips,hip)
	_turn(bones.Torso,Vector3.RIGHT,.394*effort)
	_turn(bones.Chest,Vector3.RIGHT,.199*effort)
	_turn(bones.Head,Vector3.RIGHT,-.224*effort)
	for i in 2:
		var side:=1. if i==0 else -1.
		_solve(leg_lengths[i],skeleton.to_local(move.steps[i]),Vector3(.431*side,-.273,1.),smoothstep(.0,.072,t))
		_solve(arm_lengths[i],skeleton.to_local(move.grips[i]),Vector3(side,-.888,-.328),smoothstep(.0,.141,t))
