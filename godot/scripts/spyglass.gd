extends Control
const PlayerCamera:=preload("res://scripts/player_camera.gd")

## The optical axis belongs to the instrument. Walking up to it from
## either side must show the same view and preserve the player's own camera.
const AXIS:=Vector3(-4.019,15.639,-1.474)
const GILT:=Color("#d2b779")
const HAIR:=Color("#271b12",.84)
const ZOOMS:=[2.,3.,4.,6.,8.,12.,16.]
var fork:Node3D
var barrel:Node3D
var lens:=Camera3D.new()
# Three notches cut into the azimuth ring by the navigator.
const SIGHTS:=[
	["airfield","迫降场",WorldBuilder.CRASH+Vector3(-.889,4.018,2.144),3],
	["desert","石拱道",Vector3(130.48,14.76,143.),1],
	["pass","东山口",Vector3(105.,12.,-25.),1],
]
var sights:=SIGHTS
var glass:=ShaderMaterial.new()
var notch:=0
var zoom:=3
var dial:=3.
var metres:=-1.
var point:=Vector2.INF
var water:WorldBuilder.WaterSurface
var resample_in:=0.

func setup(world:WorldBuilder)->void:
	water=world.water
	hide()
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter=Control.MOUSE_FILTER_IGNORE
	var shade:=ColorRect.new()
	glass.shader=preload("res://shaders/field_lens.gdshader")
	shade.material=glass
	shade.show_behind_parent=true
	shade.mouse_filter=Control.MOUSE_FILTER_IGNORE
	add_child(shade)
	shade.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	var home_shop:Node3D=world.get_node("Bobu/souk")
	fork=world._place_structure(home_shop,"transit_fork",AXIS,.0,false)
	barrel=world._place_structure(fork,"spyglass",Vector3.ZERO,.0,false)
	barrel.add_child(lens)
	lens.position.z=-.847
	lens.near=.057
	lens.far=2600.
	lens.cull_mask&=~(FootController.HANDS_LAYER|FootController.BODY_LAYER)
	world.interactables.append({"action":"spyglass","label":"使用望远镜","on_foot":true,"radius":1.917,
		"pos":home_shop.to_global(AXIS-Vector3.UP*1.36),"optic":barrel,"sights":SIGHTS})
	_align(0)

func _align(index:int)->void:
	notch=index
	var n:=fork.global_position.direction_to(sights[index][2])
	var e:=Basis.looking_at(n).get_euler()
	fork.global_rotation=Vector3(.0,e.y,.0)
	barrel.rotation.x=e.x
	resample_in=.0
	_zoom(sights[index][3])

func landmark()->String:
	for sight in sights:
		var n:=fork.global_position.direction_to(sight[2])
		if n.dot(-lens.global_basis.z)>cos(deg_to_rad(1.782)):return sight[0]
	return ""

func aim(optic:Node3D,marks:Array)->void:
	if optic==barrel:return
	barrel=optic
	fork=barrel.get_parent()
	sights=marks
	lens.reparent(barrel,false)
	lens.position.z=-.847 if sights==SIGHTS else -.426
	glass.set_shader_parameter("coastal",barrel.name=="coast_watch")
	_align(0)

func begin(item:Dictionary)->void:
	aim(item.optic,item.sights)
	dial=zoom
	show()
	lens.make_current()
	resample_in=.0
	SoundEngine.play_sfx("click",-12.)

func _zoom(index:float)->void:
	dial=clampf(index,0.,ZOOMS.size()-1.)
	zoom=roundi(dial)
	glass.set_shader_parameter("magnification",ZOOMS[zoom])
	lens.fov=rad_to_deg(2.*atan(tan(deg_to_rad(31.))/ZOOMS[zoom]))
	queue_redraw()

func _turn(delta:Vector2)->void:
	fork.rotation.y-=delta.x
	if barrel.name=="coast_watch":
		# The tripod is bolted to the sill. Express yaw about the window's
		# outward normal so the -PI / PI seam cannot flip between stops.
		fork.rotation.y=clampf(fposmod(fork.rotation.y,TAU),PI-1.052,PI+.705)
		barrel.rotation.x=clampf(barrel.rotation.x-delta.y,-.235,.614)
	else:
		barrel.rotation.x=clampf(barrel.rotation.x-delta.y,-.533,.869)
	resample_in=.0
	queue_redraw()

func navigate(event:InputEvent)->bool:
	if event is InputEventMouseMotion:
		var delta:=GameData.pad.mouse_delta(event.screen_relative)
		if delta==Vector2.ZERO:return false
		var motion:=GameData.prefs.pointer(delta,false,1.)
		_turn(motion*(PlayerCamera.TURN_SCALE/ZOOMS[zoom]))
	elif event is InputEventGesture or event is InputEventMouseButton:
		if event is InputEventMouseButton and event.pressed and event.button_index==MOUSE_BUTTON_RIGHT:return true
		var steps:=PlayerCamera.zoom_steps(event)
		if steps!=.0:_zoom((dial if event is InputEventGesture else float(zoom))-steps)
	elif event is InputEventKey and event.pressed and not event.echo:
		match event.keycode:
			KEY_E,KEY_ESCAPE,KEY_TAB:return true
			KEY_EQUAL,KEY_KP_ADD:_zoom(zoom+1)
			KEY_MINUS,KEY_KP_SUBTRACT:_zoom(zoom-1)
			KEY_LEFT:_align(posmod(notch-1,sights.size()))
			KEY_RIGHT:_align(posmod(notch+1,sights.size()))
			KEY_R,KEY_1:_align(0)
			KEY_2:_align(1)
			KEY_3:_align(2)
	return false

func _physics_process(dt:float)->void:
	if not visible:return
	var delta:=Vector2(float(Input.is_key_pressed(KEY_D))-float(Input.is_key_pressed(KEY_A)),
		float(Input.is_key_pressed(KEY_S))-float(Input.is_key_pressed(KEY_W)))
	if GameData.pad.using:delta=GameData.pad.right if GameData.pad.right else GameData.pad.left
	if delta:_turn(delta*dt*1.972/ZOOMS[zoom])
	resample_in-=dt
	if resample_in>0.:return
	resample_in=.117
	measure()

func measure()->void:
	var at:=lens.global_position
	var end:=at-lens.global_basis.z*760.
	var hit:=lens.get_world_3d().direct_space_state.intersect_ray(
		PhysicsRayQueryParameters3D.create(at,end,1|2|Courier.LAYER))
	var surface:Vector3=hit.get("position",end)
	var wave:=water.first_contact(at,surface)
	if wave.is_finite():surface=wave
	if hit or wave.is_finite():
		metres=at.distance_to(surface)
		point=Vector2(surface.x,surface.z)
	else:
		metres=-1.
		point=Vector2.INF
	queue_redraw()

func can_mark()->bool:
	var at:=fork.global_position
	return preload("res://scripts/field_map.gd").within_map(point) and point.distance_to(Vector2(at.x,at.z))>3.

func _label(p:Vector2,copy:String,pt:int,ink:=GILT,align:=HORIZONTAL_ALIGNMENT_CENTER)->void:
	var face:=get_theme_default_font()
	var width:=face.get_string_size(copy,HORIZONTAL_ALIGNMENT_LEFT,-1,pt).x
	if align==HORIZONTAL_ALIGNMENT_CENTER:p.x-=width*.5
	elif align==HORIZONTAL_ALIGNMENT_RIGHT:p.x-=width
	draw_string_outline(face,p.round(),copy,HORIZONTAL_ALIGNMENT_LEFT,-1,pt,3,Color("#0d0f10",.73))
	draw_string(face,p.round(),copy,HORIZONTAL_ALIGNMENT_LEFT,-1,pt,ink)

func _draw()->void:
	if not fork:return
	var c:=size*.5
	var r:=size.y*.471
	var pixels:=c.y/tan(deg_to_rad(lens.fov*.5))
	var step:=.01 if zoom<2 else (.005 if zoom<5 else .002)
	for i in [-1,1]:
		draw_line(c+Vector2(i*6,0),c+Vector2(i*r*.986,0),HAIR,1.3,true)
		draw_line(c+Vector2(0,i*7),c+Vector2(0,i*r*.976),HAIR,1.21,true)
		for j in range(1,ceili(.746*r/(step*pixels))):
			var x:=pixels*tan(step*j)
			var h:=10.5 if j%5==0 else 4.5
			draw_line(c+Vector2(i*x,-h),c+Vector2(i*x,h),HAIR,1.27,true)
			if j%5==0:_label(c+Vector2(i*x,29.),str(roundi(1000.*step*j)),13,Color("#e9d7ac"))
	draw_arc(c,r*.986,.0,TAU,192,GILT,.78,true)
	draw_arc(c,6.,0.,TAU,32,HAIR,1.2,true)
	var heading:=fposmod(-rad_to_deg(fork.global_rotation.y),360.)
	var margin:=maxf(88.,(c.x-r)*.489)
	var mark:=landmark()
	for i in sights.size():
		var color:=GILT if mark==sights[i][0] else Color("#a7a192")
		var key:=("•" if mark==sights[i][0] else " ") if GameData.pad.using else str(i+1)
		_label(Vector2(32,54+i*31),key+"    "+sights[i][1],17,color,HORIZONTAL_ALIGNMENT_LEFT)
	if GameData.pad.using:_label(Vector2(32,156),"←  →    切换方位",15,GILT,HORIZONTAL_ALIGNMENT_LEFT)
	if not mark.is_empty() or can_mark():
		var button:="A    " if GameData.pad.using else "Enter    "
		_label(Vector2(size.x-32,size.y-32),button+("标到地图" if mark else "标记观测点"),17,GILT,HORIZONTAL_ALIGNMENT_RIGHT)
	var mid:=Vector2(margin,c.y)
	_label(mid-Vector2(0,67),"方 位",15)
	_label(mid-Vector2(0,19),"%05.1f°"%heading,28)
	draw_line(mid+Vector2(-53,5),mid+Vector2(53,5),Color(GILT,.46),1.)
	_label(mid+Vector2(0,45),"仰 角",15)
	_label(mid+Vector2(0,91),"%+.1f°"%rad_to_deg(barrel.rotation.x),27)
	mid.x=size.x-margin
	_label(mid-Vector2(0,67),"倍 率",15)
	_label(mid-Vector2(0,19),"× %d"%roundi(ZOOMS[zoom]),28)
	draw_line(mid+Vector2(-53,5),mid+Vector2(53,5),Color(GILT,.46),1.)
	_label(mid+Vector2(0,45),"视 距",15)
	_label(mid+Vector2(0,91),"%d m"%roundi(metres) if metres>.0 else "—",26)
	var turn:="鼠标" if GameData.prefs.values.direct_look else "左键拖动"
	_label(Vector2(32,size.y-61),"右摇杆  转向      LB / RB  变焦" if GameData.pad.using else turn+" / WASD   转向     滚轮 / 捏合   变焦",16,GILT,HORIZONTAL_ALIGNMENT_LEFT)
	_label(Vector2(32,size.y-32),"X   复位     B   离开" if GameData.pad.using else "R   复位     E   离开",16,GILT,HORIZONTAL_ALIGNMENT_LEFT)
