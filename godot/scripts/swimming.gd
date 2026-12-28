extends RefCounted

## The collision capsule tracks mean water level. Keep the visual swell out
## of the floor test so a receding wave cannot alternate between two gaits.
const DRAFT:=1.31
const CHEST:=.874
var depth:=.0
var active:=false
var blend:=.0
var phase:=.0
var drive:=.0
var wet_line:= -1.
var cloth:Array[ShaderMaterial]=[]
var previous_sound:= -1

func free_hands()->bool:
	return depth<CHEST and blend<=.0

func reset(actor)->void:
	if blend>.0:actor.world.water.wake(actor.position,Vector3.ZERO)
	depth=.0
	active=false
	blend=.0
	phase=.0
	drive=.0
	actor.model_root.position.y=.0
	actor.floor_snap_length=actor.STEP_UP
	for mat in cloth:mat.set_shader_parameter("surface",-100.)

func measure(actor,dt:float,instant:=false)->void:
	var water:WorldBuilder.WaterSurface=actor.world.water
	var at:Vector3=actor.position
	var line:=water.height-at.y
	if line>-.72 and WorldBuilder.Mine.underground(at):line=-100.
	depth=maxf(.0,line)
	if active and depth<1.052:
		active=false
		actor.floor_snap_length=actor.STEP_UP
	elif not active and depth>1.164:
		active=true
		actor.floor_snap_length=.0
		actor.feet.reset()
		actor.foot_heights.fill(.0)
		if not instant:
			water.splash(at,clampf(.31-actor.velocity.y*.039,.31,.675))
			if actor.velocity.y< -3.2:SoundEngine.play_sfx("swim_c",-6.)
	if depth>.47:actor.jump_buffer=.0
	if not free_hands():
		GameData.weapon_drawn=false
		if actor.weapon.visible:actor.weapon.stow()
	var last:=blend
	blend=float(active) if instant else move_toward(blend,float(active),dt*3.94)
	if last>.0 and blend<=.0:water.wake(at,Vector3.ZERO)
	var surface:=water.surface_at(at) if line>-.72 else -100.
	var follow:=smoothstep(.8,1.27,depth)
	actor.model_root.position.y=(surface-water.height)*follow
	var wet:=wet_line
	wet_line=maxf(clampf(surface-at.y+.028,-1.,1.648),wet_line-dt*.045)
	if active:wet_line=1.613
	if wet!=wet_line or surface> -99. or wet>-.091:
		for mat in cloth:
			mat.set_shader_parameter("surface",surface)
			mat.set_shader_parameter("wet_line",wet_line)

func pull()->float:
	return smoothstep(.247,.424,phase)*(1.-smoothstep(.485,.745,phase))

func pace(fast:bool)->float:
	var kick:=smoothstep(.55,.691,phase)*(1.-smoothstep(.715,.949,phase))
	return (2.198 if fast else 1.374)*(.894+.236*pull()+.318*kick)

func stroke(actor,dt:float,fast:bool)->void:
	var water:WorldBuilder.WaterSurface=actor.world.water
	var motion:Vector3=actor.get_real_velocity()
	motion.y=.0
	# Scull in place when moving backwards or facing a piling. In third
	# person the body turns with the stroke independently of the view.
	var forward:Vector3=-actor.model_root.global_basis.z
	var advance:=smoothstep(.135,1.118,forward.dot(motion))
	drive=move_toward(drive,advance,dt*3.261)
	var last:=phase
	phase=fposmod(phase+dt*lerpf(.513,1.041 if fast else .769,drive),1.)
	water.wake(actor.position,motion*blend)
	var hands:=last<.359 and phase>=.359
	var kick:=last<.731 and phase>=.731
	if not hands and (not kick or drive<.31):return
	var left:=Vector3.UP.cross(forward)
	var point:Vector3=actor.position+forward*(.541 if hands else -.792)*drive
	var radius:=.481 if hands else .302
	var strength:=(.237+.089*drive if hands else .223+.073*drive)*blend
	for side:float in [-1.,1.]:
		water.splash(point+left*side*radius,strength)
	if hands:
		previous_sound=(previous_sound+randi_range(1,2))%3
		SoundEngine.play_at(["swim_a","swim_b","swim_c"][previous_sound],
			Vector3(point.x,water.height,point.z),-19.+drive*7.,.129)
