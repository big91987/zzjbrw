extends Camera3D

## Resolve the lens before aiming or firing, on the same physics tick as
## the turn. Sweep straight from the subject to the final lens, so swapping
## shoulders cannot take the boom around the far side of a door jamb.
var probe:=PhysicsShapeQueryParameters3D.new()
var clearance:=SphereShape3D.new()
var reach:=INF
var follow_time:=.0

# A wheel click, a two-finger scroll and a pinch all move the same lens.
# Keep fractional motion. A pinch followed by its inverse should cancel
# regardless of how many events the trackpad delivered in between.
const ZOOM_FACTOR:=1.127
static func zoom_steps(event:InputEvent)->float:
	if event is InputEventPanGesture:
		var shift:Vector2=event.delta
		if shift.is_finite() and absf(shift.y)>absf(shift.x):return shift.y
	elif event is InputEventMagnifyGesture:
		if is_finite(event.factor) and event.factor>.0:return -log(event.factor)/log(ZOOM_FACTOR)
	elif event is InputEventMouseButton and event.pressed:
		if event.button_index==MOUSE_BUTTON_WHEEL_UP:return -1.
		if event.button_index==MOUSE_BUTTON_WHEEL_DOWN:return 1.
	return .0

# Account only for optical magnification. FOV expansion from running and
# acceleration is a visual effect and must not change the distance to turn.
const TURN_SCALE:=.00235
static func turn_scale(wide:float,focused:float)->float:
	return TURN_SCALE*tan(deg_to_rad(focused*.5))/tan(deg_to_rad(wide*.5))

# Leave only a small fraction of a third-person pan for the next tick.
# A fast sweep must not build up seconds of late motion. The caller applies
# the difference before locomotion, ray casting and firing share the view.
static func pan_remainder(turn:Vector2,dt:float)->Vector2:
	var limit:=Vector2(deg_to_rad(1.45),deg_to_rad(.62))
	var rest:=(turn*exp(-dt*74.)).clamp(-limit,limit)
	return Vector2.ZERO if rest.length_squared()<1.e-9 else rest

# Let the player take over immediately. On release, ease into following
# the hull and limit how quickly a large over-the-shoulder look can unwind.
func follow_vehicle(dt:float,allowed:bool,look:Vector2,course:Vector2,rate:Vector2)->Vector2:
	if not allowed:
		follow_time=.0
		return look
	var elapsed:=dt*smoothstep(.0,.41,follow_time+dt*.5)
	follow_time=minf(follow_time+dt,.41)
	var turn:=angle_difference(look.x,course.x)*(1.-exp(-rate.x*elapsed))
	var limit:=deg_to_rad(154.)*elapsed
	return Vector2(look.x+clampf(turn,-limit,limit),lerpf(look.y,course.y,1.-exp(-rate.y*elapsed)))

func _init(mask:=1)->void:
	probe.shape=clearance
	probe.collision_mask=mask
	probe.margin=.004

func heading()->float:
	return atan2(global_basis.z.x,global_basis.z.z)

func frame(distance:float,dt:=.0,subject:=Vector3.INF)->void:
	var mount:=get_parent_node_3d().global_transform
	var anchor:=subject if subject.is_finite() else mount.origin
	var offset:=mount.origin+mount.basis.z*distance-anchor
	var length:=offset.length()
	if dt<=.0:reach=INF
	if length<=.019:
		position=Vector3.BACK*distance
		reach=INF
		return
	# Enclose every corner of the near plane, including wide FOV on a bike.
	var bounds:=get_viewport().get_visible_rect().size
	var aspect:=bounds.x/maxf(1.,bounds.y)
	var half_y:=tan(deg_to_rad(fov*.5))
	var radius:=maxf(.129,near*sqrt(1.+half_y*half_y*(1.+aspect*aspect))+.026)
	if absf(clearance.radius-radius)>.002:clearance.radius=radius
	probe.transform=Transform3D(Basis.IDENTITY,anchor)
	probe.motion=offset
	var limit:=get_world_3d().direct_space_state.cast_motion(probe)[0]*length
	# Retract now. Only damp the return after a collision, never a mouse
	# turn, a change of magnification, or a deliberate first-person cut.
	if reach<limit and dt>.0:
		reach=lerpf(reach,limit,1.-exp(-dt*10.713))
	else:
		reach=limit
	if length-reach<.003:
		reach=INF
		position=Vector3.BACK*distance
	else:
		global_position=anchor+offset*(reach/length)
