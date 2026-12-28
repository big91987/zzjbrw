extends SubViewport

## The field manual and orthographic review use the equipped player model.
## This world is local to the page and is released when the reader leaves.
var actor
var subject:=Node3D.new()
var lens:=Camera3D.new()
var angle:=-.62
var elevation:=.0
var distance:=.0
var framing:=.0
var mood:=1

func _ready()->void:
	own_world_3d=true
	gui_disable_input=true
	size=Vector2i(1344,960)
	msaa_3d=Viewport.MSAA_4X
	transparent_bg=true
	var env:=Environment.new()
	env.background_mode=Environment.BG_COLOR
	env.background_color=Color.WHITE
	env.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color=Color(.96,.965,1.)
	env.ambient_light_energy=.52
	env.reflected_light_source=Environment.REFLECTION_SOURCE_DISABLED
	find_world_3d().environment=env
	add_child(lens)
	lens.projection=Camera3D.PROJECTION_ORTHOGONAL
	lens.current=true
	for light in [[Vector3(2.1,3.6,-4.),2.29,Color(1.,.946,.89)],[Vector3(-2.,1.,-1.),.38,Color(.81,.9,1.)],[Vector3(-1.,2.,4.),2.1,Color(1.,.88,.76)]]:
		var sun:=DirectionalLight3D.new()
		add_child(sun)
		sun.light_energy=light[1]
		sun.light_color=light[2]
		sun.look_at(-light[0])
	add_child(subject)
	actor=load("res://scripts/foot_controller.gd").new()
	subject.add_child(actor)
	actor.add_child(actor.feet.trail)
	actor._fit_driver()
	actor.pose.active=false
	actor.anim_player.callback_mode_process=AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL
	actor.weapon.stow()
	actor.show()
	subject.rotation.y=angle
	_process(.0)

func _process(dt:float)->void:
	# Resample the idle clip before adding the gaze. Otherwise each small
	# adjustment would accumulate on the preview's previous pose.
	actor.anim_player.advance(dt)
	var rig=actor.pose
	rig.portrait_turn=INF if mood==1 else sin(angle)*.561
	actor.cam_yaw=-sin(angle)*.201
	rig.portrait_mood=float(mood-1)
	rig.time+=dt
	rig._wind(dt)
	rig._expression(dt,true)
	var smile:float=rig.face.get_blend_shape_value(rig.shapes.Smile)
	var knit:float=rig.face.get_blend_shape_value(rig.shapes.Knit)
	rig._turn(rig.bones.Neck,Vector3.UP,rig.head_turn-.155*sin(subject.rotation.y)*smile)
	rig._turn(rig.bones.Head,Vector3.RIGHT,.097*(knit-.58)-.054*smile+.009*cos(rig.breath_phase))
	rig._turn(rig.bones.Head,Vector3.BACK,rig.head_tilt+.068*smile)
	rig._clear_collar()
	# Turn and dolly around the character; the game camera keeps its pose.
	var follow:=1.-exp(-dt*15.)
	subject.rotation.y=lerp_angle(subject.rotation.y,angle,follow)
	framing=lerpf(framing,distance,follow)
	lens.size=lerpf(.469,2.07,framing)
	# Orbit the average head position in the idle stance. Tracking the
	# current bone would move the whole frame on every breath.
	var close:=subject.transform*Vector3(.033,1.686,-.138)
	var centre:=close.lerp(Vector3(.0,.93,.0),framing)
	lens.position=centre+Vector3(0.,4.*sin(elevation),-4.*cos(elevation))
	lens.look_at(centre)

func turn(delta:Vector2)->void:
	angle=wrapf(angle+delta.x,-PI,PI)
	elevation=clampf(elevation+delta.y,-.34,.44)
