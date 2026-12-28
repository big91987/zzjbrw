extends RefCounted

## One cycle is two steps. Each heel strike freezes a point on the actual
## ground. The rig, the camera, the boot impression and the sound all use it.
var profile:=PackedVector2Array()
var ankle_height:=.0
var phase:=.0
var span:=.72
var duty:=.52
var jog:=.0
var sprint:=.0
var blend:=.0
var planted:=[false,false]
var release:=[Vector3.ZERO,Vector3.ZERO]
var floor_at:=[Transform3D.IDENTITY,Transform3D.IDENTITY]
var ankle:=[Transform3D.IDENTITY,Transform3D.IDENTITY]
var trail:=preload("res://scripts/bootprints.gd").new()

# Lower envelope of the actual shoe mesh in the ankle sagittal plane.
# A rounded toe rolls from one point to another as the heel rises.
func fit(mesh:Mesh,rest:Vector3)->void:
	ankle_height=rest.y
	var section:=PackedVector2Array()
	for i in mesh.get_surface_count():
		var vertices:PackedVector3Array=mesh.surface_get_arrays(i)[Mesh.ARRAY_VERTEX]
		for v in vertices:
			if v.y<ankle_height*.51:section.append(Vector2(v.z-rest.z,v.y))
	profile=Geometry2D.convex_hull(section)

func reset()->void:
	phase=.872
	blend=.0
	planted.fill(false)
	release.fill(Vector3.ZERO)

func cadence(speed:float)->void:
	jog=smoothstep(2.26,3.92,speed)
	sprint=smoothstep(4.14,7.1,speed)
	span=.414+.386*smoothstep(.0,1.86,speed)+.531*jog+.655*sprint
	# A walk has double support. At a run both boots spend time in flight.
	duty=.521-.241*jog-.091*sprint

func clip_position(clip:String,reverse:bool)->float:
	var start:=.0
	if reverse:
		start=.497 if clip=="Walk_Loop" else (.273 if clip=="Jog_Fwd_Loop" else .239)
	return fposmod(start+(-phase if reverse else phase),1.)

func _fraction(i:int)->float:
	return fposmod(phase+.5*i,1.)

# Horizontal displacement under the ankle in the direction of travel.
# A constant velocity during stance keeps the planted boot still. The turn
# at each end of the swing passes through the heel and the ball of the foot.
func reach(p:float)->float:
	if p<=duty:return (duty-2.*p)*span
	var u:=(p-duty)/(1.-duty)
	# The shoe continues behind the hip after toe-off, then recovers
	# underneath the knee. Decelerate just before the next contact.
	return -duty*span*cos(PI*u)-(.039+jog*.123+sprint*.126)*(1.51-u)*sin(TAU*u)

func pose_at(ground:Transform3D,p:float,reverse:bool)->Transform3D:
	var swing:=clampf((p-duty)/(1.-duty),.0,1.)
	var press:=clampf(p/duty,.0,1.)
	var rise:=sin(PI*swing)
	var recovery:=swing+(.076+.424*jog+.241*sprint)*swing*(1.-swing)
	var lift:=(.078+.093*jog+.112*sprint)*sin(PI*recovery)**2
	var roll:=.206*smoothstep(.734,1.,press)-.139*(1.-smoothstep(.0,.213,press))
	if swing>0.:
		roll=lerpf(.206,-.139,swing)+(.251+.411*jog+.242*sprint)*rise*(1.63-1.41*swing)
	if reverse:roll*=-.481
	# Rotate about the part of the outsole still in contact, not the ankle.
	var pivot:=Vector3(0.,0.,.156 if roll>.0 else -.058)
	var turn:=Basis(Vector3.RIGHT,roll)
	var contact:=INF
	var normal:=Vector2(turn.z.y,turn.y.y)
	for point in profile:contact=minf(contact,point.dot(normal))
	var origin:=pivot+turn*(Vector3.UP*ankle_height-pivot)
	origin.y=ankle_height*turn.y.y-contact+lift+.0011
	return ground*Transform3D(turn,origin)

func sample(actor:FootController,dt:float,sprinting:bool)->void:
	var walking:=actor.is_on_floor() and actor.speed>.109
	blend=move_toward(blend,smoothstep(.065,.591,actor.speed) if walking else .0,dt*(9.15 if walking else 7.38))
	if not walking:
		if blend==.0:reset()
		return
	cadence(actor.speed)
	var last:=phase
	phase=fposmod(phase+dt*actor.speed/(2.*span),1.)
	var motion:=actor.get_real_velocity()
	var course:=Vector3(motion.x,0.,motion.z).normalized()
	var angle:=actor.yaw+(actor.strafe if GameData.weapon_drawn or actor.first_person else .0)
	var facing:=Vector3.FORWARD.rotated(Vector3.UP,angle)
	var left:=Vector3.UP.cross(facing)
	var space:=actor.get_world_3d().direct_space_state
	for i in 2:
		var p:=_fraction(i)
		var side:=1. if i==0 else -1.
		var at:=actor.position+course*reach(p)+left*((.105+.047*actor.crouch)*side)
		var strike:=p<fposmod(last+.5*i,1.)
		var hold:=p<=duty
		var sole:Transform3D=floor_at[i]
		# A change in stride length moves the ideal contact fore/aft. Keep
		# the real heel in place until toe-off, then recover the offset
		# through the swing. A sharp turn or a ledge can break contact.
		var miss:=at-sole.origin
		var anchored:bool=planted[i] and not strike and absf(miss.y)<.256 and absf(miss.dot(left))<.217 and actor.position.distance_squared_to(sole.origin)<.562**2
		if not hold or not anchored:
			if hold:release[i]=Vector3.ZERO
			elif planted[i]:release[i]=(-miss.slide(Vector3.UP)).limit_length(.304) if anchored else Vector3.ZERO
			at+=release[i]*(1.-smoothstep(.0,.42,(p-duty)/(1.-duty)))
			var ray:=PhysicsRayQueryParameters3D.create(at+Vector3.UP*.362,at-Vector3.UP*.492,1|8|16)
			var hit:=space.intersect_ray(ray)
			var up:=Vector3.UP
			if hit and hit.normal.y>.565:
				at.y=clampf(hit.position.y,at.y-.274,at.y+.317)
				up=hit.normal
			var toes:=facing.rotated(Vector3.UP,.062*side).slide(up).normalized()
			sole=Transform3D(Basis(up.cross(toes),up,toes),at)
			floor_at[i]=sole
			if strike and hit:
				var surface:=actor.world.contact_material(hit)
				if surface==&"water":actor.world.water.splash(hit.position,.147+.143*smoothstep(.0,.532,actor.swim.depth)+.179*actor.run_fraction)
				if surface in [&"earth",&"sand"]:
					trail.press(sole,i,surface)
					actor.world.grass_trail.press(at-toes*.139,at+toes*.161,.238,.628)
				SoundEngine.footstep(surface,(-15. if sprinting else -19.5)-actor.crouch*5.)
		planted[i]=hold
		ankle[i]=pose_at(sole,p,actor.reverse)
