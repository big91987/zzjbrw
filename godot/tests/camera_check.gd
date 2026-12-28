extends SceneTree

# Sample only the shipping lens math. No scene, real-time clock or input.
const Lens:=preload("res://scripts/player_camera.gd")
var failures:=0

func _initialize()->void:
	var lens:=Lens.new()
	var peak:=.0
	var frames:=0
	for hz:int in [30,60,120,240]:
		var dt:=1./hz
		var pending:=Vector2.ZERO
		var travelled:=Vector2.ZERO
		var sweep:=Vector2(1.13,-.39)
		for tick in hz:
			if tick<hz/2.:pending+=sweep*(2.*dt)
			var rest:=Lens.pan_remainder(pending,dt)
			if absf(rest.x)>deg_to_rad(1.451) or absf(rest.y)>deg_to_rad(.621):failures+=1
			var applied:=pending-rest
			if applied.x<.0 or applied.y>.0:failures+=1
			travelled+=applied
			pending=rest
		if pending!=Vector2.ZERO or travelled.distance_to(sweep)>.00001:failures+=1
	for rate in [Vector2(4.,1.5),Vector2(5.61,1.895)]:
		for hz:int in [30,60,120,240]:
			var dt:=1./hz
			for start in [-179.,-13.,31.,179.]:
				for heading in [-179.,-.5,28.,179.]:
					var course:=Vector2(deg_to_rad(heading),-.134)
					var look:=Vector2(deg_to_rad(start),.269)
					var held:=lens.follow_vehicle(dt,false,look,course,rate)
					if held!=look:failures+=1
					for frame in 3*hz:
						var before:=look
						look=lens.follow_vehicle(dt,true,look,course,rate)
						var speed:=rad_to_deg(absf(angle_difference(before.x,look.x)))*hz
						if (frame==0 and speed>1.) or speed>154.01:failures+=1
						if absf(angle_difference(look.x,course.x))>absf(angle_difference(before.x,course.x))+.00001:failures+=1
						if look.y>before.y or look.y<course.y-.00001:failures+=1
						peak=maxf(speed,peak)
						frames+=1
					if absf(angle_difference(look.x,course.x))>.001 or absf(look.y-course.y)>.007:failures+=1
	var lenses:=0
	for wide in range(49,76):
		for focus in range(9,wide+1):
			# A small movement at the reticle should cover equal screen space.
			var shift:=tan(Lens.turn_scale(wide,focus))/tan(deg_to_rad(focus*.5))
			var ordinary:=tan(.00235)/tan(deg_to_rad(wide*.5))
			if absf(shift/ordinary-1.)>.00001:failures+=1
			lenses+=1
	# Equal gestures may be reported as one event or many. Work in the
	# units received from the OS rather than counting callbacks.
	var pinch:=InputEventMagnifyGesture.new()
	var scroll:=InputEventPanGesture.new()
	var gestures:=0
	for parts in [1,2,7,31,90]:
		var sum:=.0
		pinch.factor=pow(1.6,1./parts)
		for i in parts:sum+=Lens.zoom_steps(pinch)
		if absf(sum+log(1.6)/log(Lens.ZOOM_FACTOR))>.0001:failures+=1
		pinch.factor=1./1.6
		if absf(sum+Lens.zoom_steps(pinch))>.0001:failures+=1
		scroll.delta=Vector2(.03,-1.5)/parts
		var travel:=.0
		for i in parts:travel+=Lens.zoom_steps(scroll)
		if absf(travel+1.5)>.0001:failures+=1
		gestures+=parts*2+1
	scroll.delta=Vector2(4.,-.39)
	if Lens.zoom_steps(scroll)!=.0:failures+=1
	for invalid in [.0,-1.,NAN,INF]:
		pinch.factor=invalid
		if Lens.zoom_steps(pinch)!=.0:failures+=1
	lens.free()
	print("CAMERA failures=",failures," frames=",frames," peak_deg_per_sec=",peak," lenses=",lenses," gesture_samples=",gestures+5)
	quit(1 if failures else 0)
