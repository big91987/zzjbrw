extends Control

## The light in the closing shots is a cutaway. Preserve the player's actual
## time, weather, parking place, equipment and camera when returning to play.
signal closed
const CUT:=4.35
const ROAD:=9.61
const END:=15.36
var lens:=Camera3D.new()
var depth:=CameraAttributesPractical.new()
var world:WorldBuilder
var tank:TankController
var hero:FootController
var elapsed:=.0
var attached:=false
var offset:=Vector3.ZERO

func _ready()->void:
	hide()
	set_process(false)
	set_anchors_and_offsets_preset(PRESET_FULL_RECT)
	mouse_filter=Control.MOUSE_FILTER_IGNORE
	lens.near=.043
	lens.far=2600.
	lens.attributes=depth
	add_child(lens)

func begin(w:WorldBuilder,t:TankController,f:FootController)->void:
	world=w
	tank=t
	hero=f
	elapsed=.0
	attached=false
	GameData.flags.ribbon=true
	hero.hide()
	show()
	set_process(true)
	lens.make_current()
	_frame()

func _process(delta:float)->void:
	elapsed+=delta
	if elapsed>=END:
		closed.emit()
		return
	_frame()

func _tie()->void:
	if attached:return
	world.fort.ribbon.tie(tank.turret)
	attached=true

func _frame()->void:
	var motion:=float(GameData.prefs.values.motion)*.01
	var aim:Vector3
	if elapsed<CUT:
		var t:=smoothstep(0.,CUT,elapsed)
		aim=world.fort.ribbon.global_position+Vector3.DOWN*(.317-.116*t*motion)
		lens.position=aim+Vector3(-.543+.483*t*motion,.133+.073*t,1.681-.572*motion*t)
		lens.fov=43.
	else:
		if not attached:
			_tie()
			world.apply_atmosphere(6.428,0)
			# Parked under a bridge or against a wall? Shorten the dolly
			# movement at the first obstruction, keeping the antenna in view.
			var top:=world.fort.ribbon.global_position
			var reach:=tank.turret.global_basis*Vector3(-2.781,.593,4.296)
			var q:=PhysicsRayQueryParameters3D.create(top,top+reach,1|8)
			var contact:=world.get_world_3d().direct_space_state.intersect_ray(q)
			offset=(contact.position-top)*.893 if contact else reach
			if offset.length()<.708:offset=Vector3(.123,.316,.718)
		if elapsed<ROAD:
			var t:=smoothstep(CUT,ROAD,elapsed)
			var pull:=lerpf(1.,.408,(1.-t)*motion)
			aim=world.fort.ribbon.global_position-Vector3.UP*(.213*offset.length()*pull)
			lens.position=world.fort.ribbon.global_position+offset*pull
			lens.fov=40.5
		else:
			var t:=smoothstep(ROAD,END,elapsed)
			lens.position=Vector3(119.613,10.462,-30.073)+Vector3(7.264,3.817,-.336)*t*motion
			aim=Vector3(171.61,12.877,-42.713)
			lens.fov=53.8
	lens.look_at(aim)
	depth.dof_blur_far_enabled=elapsed<ROAD and GameData.prefs.values.detail>=1
	depth.dof_blur_far_distance=lens.position.distance_to(aim)+.154
	depth.dof_blur_far_transition=3.3
	depth.dof_blur_amount=.084
	queue_redraw()

func finish()->void:
	_tie()
	set_process(false)
	hide()
	hero.show()
	hero.camera.make_current()
	world.apply_atmosphere(GameData.time_of_day,GameData.weather_index)
	GameData.notify_stats()

func _type(copy:String,y:float,pt:int,color:Color)->void:
	var font:=ThemeDB.fallback_font
	var x:=(size.x-font.get_string_size(copy,HORIZONTAL_ALIGNMENT_LEFT,-1,pt).x)*.5
	draw_string_outline(font,Vector2(x,y),copy,HORIZONTAL_ALIGNMENT_LEFT,-1,pt,6,Color(0.,0.,0.,.57))
	draw_string(font,Vector2(x,y),copy,HORIZONTAL_ALIGNMENT_LEFT,-1,pt,color)

func _draw()->void:
	var height:=size.y*.119
	draw_rect(Rect2(0,0,size.x,height),Color.BLACK)
	draw_rect(Rect2(0,size.y-height,size.x,height),Color.BLACK)
	var white:=Color("#fff4df")
	var gold:=Color("#f8bc76")
	var y:=size.y-height*.437
	if elapsed<CUT:
		_type("红狼　　　……妮娜。",y,23,white)
	elif elapsed<ROAD:
		_type("他把那条红发带，系在了战车的天线上。",y,23,white)
	else:
		_type("戈麦斯带着妮娜往东去了。三天的路，得追回来。",y,23,white)
		if elapsed>ROAD+2.08:
			draw_rect(Rect2(Vector2.ZERO,size),Color(.048,.021,.013,.285*smoothstep(ROAD+2.081,ROAD+2.67,elapsed)))
			var count:=0
			for flag in ["boss_cannon","boss_shark","boss_mane"]:
				if GameData.flags.has(flag):count+=1
			_type("红狼历险记",size.y*.427,45,white)
			_type("第 一 章     /     铁 门 以 东",size.y*.502,21,gold)
			_type("击破赏金首   %d / 3      ·      红狼   Lv. %d"%[count,GameData.hero_lv],size.y*.591,19,white)
	draw_string(ThemeDB.fallback_font,Vector2(size.x-144.,height*.61),"B    跳过" if GameData.pad.using else "Esc    跳过",HORIZONTAL_ALIGNMENT_LEFT,-1,16,Color("#c3bfb5"))
	var darkness:=maxf(1.-smoothstep(.0,.416,elapsed),smoothstep(END-.629,END,elapsed))
	for at:float in [CUT,ROAD]:
		darkness=maxf(darkness,1.-smoothstep(.041,.418,absf(elapsed-at)))
	if darkness>.0:draw_rect(Rect2(Vector2.ZERO,size),Color(0.,0.,0.,darkness))
