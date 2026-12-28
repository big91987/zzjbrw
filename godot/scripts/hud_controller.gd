extends CanvasLayer
class_name HudController

## 行驶与徒步共用的状态栏、罗盘、地图、准星和城镇交互。

var world: WorldBuilder
var tank: TankController
var foot: FootController
var combat: CombatSystem

var cupola:=preload("res://scripts/cupola.gd").new()
var instruments:=preload("res://scripts/instruments.gd").new()
var compass: Control
var feedback: Control
var aimed_at:Dictionary={}
var hit_time:=0.
var hurt_time:=0.
var incoming:=Vector3.ZERO
var passing:=Vector2.ZERO
var pass_time:=.0
var kill_hit:=false
var lbl_perf: Label
var prompt_panel: PanelContainer
var prompt_lbl: Label
var prompt_key:Label
var crosshair: Control
var banner_box: PanelContainer
var banner_title: Label
var banner_sub: Label
var banner_t: float = 0.0
var toast_lbl: Label
var toast_t: float = 0.0

var gun_reticle: Control
var counter:=preload("res://scripts/counter.gd").new()
signal modal_closed
var modal_open:=false:
	set(value):
		if value==modal_open:return
		modal_open=value
		GameData.pad.reset_pointer()
const FieldMap := preload("res://scripts/field_map.gd")
var field_map := FieldMap.new()
var root:=Control.new()
var conversation:=preload("res://scripts/conversation.gd").new()
var guide:=preload("res://scripts/field_manual.gd").new()
var arsenal:=preload("res://scripts/arsenal.gd").new()
var paper:=preload("res://scripts/newspaper.gd").new()
var east:=preload("res://scripts/trail_east.gd").new()
var sheet:=preload("res://scripts/route_sheet.gd").new()
var dispatch:=preload("res://scripts/dispatch_board.gd").new()
var survey_table:=preload("res://scripts/survey_table.gd").new()
var studio:=preload("res://scripts/studio.gd").new()
var spyglass:=preload("res://scripts/spyglass.gd").new()

func setup(w: WorldBuilder, t: TankController, f: FootController, c: CombatSystem) -> void:
	world = w
	tank = t
	foot = f
	combat = c
	_build_ui()
	add_child(field_map)
	add_child(conversation)
	add_child(paper)
	add_child(sheet)
	add_child(east)
	east.closed.connect(close_modal)
	add_child(studio)
	add_child(spyglass)
	add_child(counter)
	counter.closed.connect(close_modal)
	counter.picked.connect(_pick)
	add_child(guide)
	guide.closed.connect(close_modal)
	add_child(arsenal)
	arsenal.closed.connect(close_modal)
	paper.setup(world._finishes.edition)
	field_map.setup(world,foot.bike)
	add_child(survey_table)
	survey_table.setup(field_map)
	survey_table.closed.connect(close_modal)
	field_map.chosen.connect(close_modal)
	instruments.setup(world,field_map,tank,foot,combat)
	add_child(dispatch)
	dispatch.closed.connect(close_modal)
	dispatch.plotted.connect(mark_location)
	dispatch.setup(world,field_map.terrain,instruments.screen.get_shader_parameter("walls"))
	studio.setup(world,foot)
	spyglass.setup(world)
	combat.hit_confirmed.connect(_hit)
	combat.hurt.connect(_hurt)
	combat.near_miss.connect(_near_miss)
	GameData.banner_requested.connect(show_banner)
	GameData.toast_requested.connect(show_toast)

func _style_box(bg: Color, border: Color, rad: int = 8) -> StyleBoxFlat:
	var sb := StyleBoxFlat.new()
	sb.bg_color = bg
	sb.border_color = border
	sb.set_border_width_all(1)
	sb.set_corner_radius_all(rad)
	sb.content_margin_left = 12
	sb.content_margin_right = 12
	sb.content_margin_top = 8
	sb.content_margin_bottom = 8
	return sb

func _build_ui() -> void:
	root.set_anchors_preset(Control.PRESET_FULL_RECT)
	root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(root)

	root.add_child(cupola)
	root.add_child(instruments)

	# 2. 顶部居中：罗盘 + 目标指引（参考图风格）
	compass=Control.new()
	compass.set_anchors_preset(Control.PRESET_CENTER_TOP)
	compass.offset_left=-300
	compass.offset_right=300
	compass.offset_top=12
	compass.offset_bottom=98
	compass.mouse_filter=Control.MOUSE_FILTER_IGNORE
	compass.draw.connect(_draw_bearing)
	root.add_child(compass)

	lbl_perf=Label.new()
	lbl_perf.set_anchors_preset(Control.PRESET_TOP_RIGHT)
	lbl_perf.offset_left=-245
	lbl_perf.offset_right=-32
	lbl_perf.offset_top=29
	lbl_perf.horizontal_alignment=HORIZONTAL_ALIGNMENT_RIGHT
	lbl_perf.add_theme_font_size_override("font_size",15)
	lbl_perf.add_theme_color_override("font_color",Color("#d5e5e2"))
	lbl_perf.add_theme_color_override("font_shadow_color",Color.BLACK)
	root.add_child(lbl_perf)
	lbl_perf.hide()

	# 5. 中央瞄准镜 + 坦克世界级炮口真实收敛环
	crosshair = Control.new()
	crosshair.set_anchors_preset(Control.PRESET_CENTER)
	crosshair.custom_minimum_size = Vector2(40, 40)
	crosshair.offset_left = -20
	crosshair.offset_top = -20
	crosshair.mouse_filter = Control.MOUSE_FILTER_IGNORE
	crosshair.draw.connect(_draw_crosshair)
	root.add_child(crosshair)

	gun_reticle = Control.new()
	gun_reticle.set_anchors_preset(Control.PRESET_FULL_RECT)
	gun_reticle.mouse_filter = Control.MOUSE_FILTER_IGNORE
	gun_reticle.draw.connect(_draw_gun_reticle)
	root.add_child(gun_reticle)

	feedback=Control.new()
	feedback.set_anchors_preset(Control.PRESET_FULL_RECT)
	feedback.mouse_filter=Control.MOUSE_FILTER_IGNORE
	feedback.draw.connect(_draw_feedback)
	root.add_child(feedback)

	prompt_panel=PanelContainer.new()
	prompt_panel.set_anchors_preset(Control.PRESET_CENTER_BOTTOM)
	prompt_panel.offset_top=-183
	prompt_panel.offset_bottom=-137
	prompt_panel.offset_left=-120
	prompt_panel.offset_right=120
	prompt_panel.grow_horizontal=Control.GROW_DIRECTION_BOTH
	prompt_panel.add_theme_stylebox_override("panel",_style_box(Color(.044,.048,.042,.9),Color.TRANSPARENT,3))
	prompt_panel.hide()
	root.add_child(prompt_panel)
	var row:=HBoxContainer.new()
	row.add_theme_constant_override("separation",14)
	prompt_panel.add_child(row)
	var keycap:=PanelContainer.new()
	keycap.custom_minimum_size=Vector2(36,36)
	var fill:=StyleBoxFlat.new()
	fill.bg_color=Color("#ffc552")
	fill.set_corner_radius_all(3)
	keycap.add_theme_stylebox_override("panel",fill)
	row.add_child(keycap)
	prompt_key=Label.new()
	prompt_key.horizontal_alignment=HORIZONTAL_ALIGNMENT_CENTER
	prompt_key.add_theme_color_override("font_color",Color("#1e221f"))
	prompt_key.add_theme_font_size_override("font_size",21)
	keycap.add_child(prompt_key)
	prompt_lbl=Label.new()
	prompt_lbl.size_flags_horizontal=Control.SIZE_EXPAND_FILL
	prompt_lbl.add_theme_font_size_override("font_size",19)
	prompt_lbl.add_theme_color_override("font_color",Color("#fff5df"))
	row.add_child(prompt_lbl)

	# 7. 顶部横幅提示（区域/Boss/升级）
	banner_box = PanelContainer.new()
	banner_box.set_anchors_preset(Control.PRESET_CENTER_TOP)
	banner_box.offset_left = -260
	banner_box.offset_right = 260
	banner_box.offset_top = 109
	banner_box.offset_bottom = 186
	banner_box.add_theme_stylebox_override("panel", _style_box(Color(0.06, 0.05, 0.07, 0.80), Color("#f2b84b"), 10))
	banner_box.visible = false
	root.add_child(banner_box)

	var bv := VBoxContainer.new()
	banner_box.add_child(bv)
	banner_title = Label.new()
	banner_title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	banner_title.add_theme_font_size_override("font_size", 24)
	bv.add_child(banner_title)
	banner_sub = Label.new()
	banner_sub.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	banner_sub.add_theme_font_size_override("font_size", 14)
	banner_sub.add_theme_color_override("font_color", Color("#e8dcc8"))
	bv.add_child(banner_sub)

	# 8. 底部操作栏 & Toast
	toast_lbl = Label.new()
	toast_lbl.set_anchors_preset(Control.PRESET_BOTTOM_WIDE)
	# Leave room above the controls for the date of a resumed journey.
	toast_lbl.offset_top = -112
	toast_lbl.offset_bottom = -50
	toast_lbl.vertical_alignment = VERTICAL_ALIGNMENT_BOTTOM
	toast_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	toast_lbl.add_theme_font_size_override("font_size", 17)
	toast_lbl.add_theme_font_override("font",instruments.face)
	toast_lbl.add_theme_constant_override("outline_size",5)
	toast_lbl.add_theme_color_override("font_outline_color",Color("#171811a9"))
	toast_lbl.add_theme_color_override("font_color", Color("#ffebbe"))
	toast_lbl.add_theme_color_override("font_shadow_color", Color(0, 0, 0, 0.9))
	root.add_child(toast_lbl)

func _caption(surface:Control, midpoint:Vector2, caption:String, px:int, color:Color) -> void:
	var font:Font=instruments.face
	if caption.rstrip("°").is_valid_int():font=instruments.digits
	var where:=(midpoint-Vector2(font.get_string_size(caption,HORIZONTAL_ALIGNMENT_LEFT,-1,px).x*.5,0)).round()
	surface.draw_string_outline(font,where,caption,HORIZONTAL_ALIGNMENT_LEFT,-1,px,3,Color(0.,0.,0.,.66*color.a))
	surface.draw_string(font,where,caption,HORIZONTAL_ALIGNMENT_LEFT,-1,px,color)

func _draw_bearing() -> void:
	if modal_open: return
	var c:=compass.size.x*.5
	var yaw:=tank.camera.heading() if GameData.in_tank else foot.camera.heading()
	var bearing:=wrapf(-rad_to_deg(yaw),0.,360.)
	var main:=roundi(bearing/5.)
	var headings:=["北","东北","东","东南","南","西南","西","西北"]
	for j in range(main-13,main+14):
		var shift:=(j*5.-bearing)*4.35
		var fade:=1.-smoothstep(163.,265.,absf(shift))
		if fade<.012: continue
		var x:=c+shift
		var length:=10 if j%3==0 else 4
		var a:=Vector2(x,26.)
		var b:=Vector2(x,26.+length)
		compass.draw_line(a,b,Color(0.,0.,0.,.63*fade),3.1,true)
		compass.draw_line(a,b,Color(1.,.963,.863,fade),1.6,true)
		if j%9==0:
			_caption(compass,Vector2(x,20),headings[floori(wrapi(j,0,72)/9.)],18,Color("#fff7e5",fade))
		elif j%3==0 and absf(shift)>38:
			_caption(compass,Vector2(x,18),str(wrapi(j*5,0,360)),15,Color("#fff2d8",fade*.94))
	compass.draw_colored_polygon(PackedVector2Array([Vector2(c,30),Vector2(c-6,40),Vector2(c+6,40)]),Color("#ffca59"))
	_caption(compass,Vector2(c,58),"%03d°"%wrapi(roundi(bearing),0,360),20,Color("#ffda78"))
	if field_map.goal.is_empty(): return
	var source:=tank.position if GameData.in_tank else foot.position
	var here:=Vector2(source.x,source.z)
	var dest:Vector2=field_map.waypoint(here)
	var delta:=dest-here
	if delta.length_squared()<1.:return
	var angle:=wrapf(atan2(delta.x,-delta.y)+yaw,-PI,PI)
	var p:=Vector2(c+clampf(rad_to_deg(angle)*4.35,-263.,263.),31)
	var diamond:=PackedVector2Array([p-Vector2(0,8),p+Vector2(6,0),p+Vector2(0,8),p-Vector2(6,0)])
	compass.draw_colored_polygon(diamond,Color("#ffbc42"))
	diamond.append(diamond[0])
	compass.draw_polyline(diamond,Color("#523921"),1.6,true)
	var label:String=field_map.goal.title if dest==field_map.goal.pos else "登乘黄梯"
	_caption(compass,Vector2(c,80),"%s    %d m"%[label,roundi(delta.length())],16,Color("#ffe5a1"))

func _hit(dead: bool) -> void:
	hit_time=.23
	kill_hit=dead

func _near_miss(direction:Vector3,amount:float)->void:
	var camera:=get_viewport().get_camera_3d()
	if not camera or amount<=.01:return
	var relative:=camera.global_basis.inverse()*direction
	passing=Vector2(relative.x,-relative.y).normalized()*amount
	pass_time=.24

func _hurt(threat:Vector3) -> void:
	pass_time=.0
	hurt_time=1.27
	incoming=Vector3(threat.x,0.,threat.z).normalized()

func _draw_feedback() -> void:
	if modal_open: return
	var middle:=feedback.size*.5
	if pass_time>.0 and hurt_time<.86 and not passing.is_zero_approx():
		# A peripheral shadow on the passing side. Reserve the red arrow for
		# actual injuries. Do not move the sight or the player's aiming ray.
		var strength:float=passing.length()*smoothstep(.0,.212,pass_time)*GameData.prefs.values.motion*.01
		var shade:=Color(.037,.041,.045,.385*strength)
		var clear:=Color(shade,.0)
		var axis:=passing.normalized()
		var edge:=middle+axis*middle/maxf(absf(axis.x),absf(axis.y))
		var tangent:=axis.orthogonal()
		var along:=tangent*middle.y*.94
		var inset:=axis*middle.y*.445
		var points:=PackedVector2Array([edge-along,edge+axis*32.,edge+along,edge-inset])
		feedback.draw_polygon(points,PackedColorArray([clear,shade,clear,clear]))
	if hurt_time>0. and not incoming.is_zero_approx():
		var yaw:=tank.camera.heading() if GameData.in_tank else foot.camera.heading()
		var relative:=incoming.rotated(Vector3.UP,-yaw)
		var angle:=atan2(relative.z,relative.x)
		var fade:=smoothstep(0.,.83,hurt_time)
		var radius:=minf(middle.y*.31,134.)
		feedback.draw_arc(middle,radius,angle-.35,angle+.35,30,Color("#310706",.55*fade),7.,true)
		feedback.draw_arc(middle,radius,angle-.34,angle+.34,30,Color("#ff5036",fade),3.8,true)
		var tip:=Vector2.from_angle(angle)
		var edge:=middle+tip*(radius+3.)
		feedback.draw_colored_polygon(PackedVector2Array([edge-tip.orthogonal()*9.,edge+tip*9.,edge+tip.orthogonal()*9.]),Color("#ff5036",fade))
	if hurt_time>.9:
		var alpha:=(hurt_time-.9)/.37
		for side in [0,1,2,3]:
			var axis:=Vector2.RIGHT.rotated(side*PI*.5)
			var start:=middle+axis*middle
			var back:=axis.orthogonal()*middle
			var points:=PackedVector2Array([start-back,start+back,start+back-axis*94.,start-back-axis*94.])
			var red:=Color("#e12c14",.28*alpha)
			var clear:=Color(red,0.)
			feedback.draw_polygon(points,PackedColorArray([red,red,clear,clear]))
	if hit_time>0:
		var fade:=smoothstep(0.,.14,hit_time)
		var col:=Color("#fa5637" if kill_hit else "#fff8d6",fade)
		for i in 4:
			var v:=Vector2.RIGHT.rotated((i+.5)*PI*.5)
			feedback.draw_line(middle+v*8,middle+v*(14.+hit_time*41.),col,2.6,true)
	var encounter:=false
	if not banner_box.visible:
		var at:=tank.position if GameData.in_tank else foot.position
		for e in combat.enemies:
			if not e.alive or not e.cfg.boss:continue
			if e.kind=="mane" and not combat.mane.active:continue
			if e.kind=="shark":
				if e.node.hunts==0 or at.distance_to(e.home_position)>68.:continue
			elif at.distance_to(e.node.position)>81.:continue
			var caption:String=e.cfg.name
			var danger:=Color("#d85632")
			if e.kind=="shark" and not e.node.targetable:
				caption+="    /    潜沙"
				danger=Color("#dca75f")
			elif e.kind=="mane":
				var boss:=combat.mane
				if boss.repairing>0.:
					caption+="    /    抢修中　击中车尾油箱打断    %.1f"%boss.repairing
					danger=Color("#a7cd92")
				elif boss.warning>0.:
					var arm:="双联机炮" if boss.automatic else ("主炮锁定" if boss.warning<=boss.COMMIT else "主炮瞄准")
					caption+="    /    %s    %.1f"%[arm,boss.warning]
					danger=Color("#ffb94b")
				elif boss.overdrive:
					caption+="    /    引擎过载"
			_caption(feedback,Vector2(middle.x,111),caption,18,Color("#fff1d6"))
			feedback.draw_rect(Rect2(middle.x-156,120,312,7),Color(.064,.038,.027,.76))
			feedback.draw_rect(Rect2(middle.x-155,121,310.*e.hp/e.mhp,5),danger)
			encounter=true
			break
	if not encounter and not banner_box.visible:
		var location:=tank.position if GameData.in_tank else foot.position
		var edge:=GameData.TRAVEL_LIMIT-maxf(absf(location.x),absf(location.z))
		var stopping:=tank.auto_brake if GameData.in_tank else (foot.bike.occupied and foot.bike.auto_brake)
		if edge<3.7 or stopping:
			var message:="前方有障碍   /   辅助制动" if stopping and edge>4. else "已到勘测边界，请折返"
			if foot.swim.active and location.x< -250.:message="外海急流，请沿浮标返回"
			_caption(feedback,Vector2(middle.x,111),message,17,Color("#ffd48a"))
	if aimed_at and aimed_at.alive and not encounter:
		var origin:=Vector2(middle.x,feedback.size.y-87.)
		var ratio:=float(aimed_at.hp)/maxf(aimed_at.mhp,1)
		_caption(feedback,origin,aimed_at.cfg.name,17,Color("#fff1d6"))
		feedback.draw_rect(Rect2(origin+Vector2(-96,8),Vector2(192,6)),Color(.071,.059,.052,.67))
		feedback.draw_rect(Rect2(origin+Vector2(-95,9),Vector2(190.*ratio,4)),Color("#eb7154"))

func _draw_crosshair() -> void:
	if foot.boarding.active or foot.vault.active or modal_open or (not GameData.in_tank and not GameData.weapon_drawn) or (GameData.in_tank and (tank.orbit or tank.sight_active())):return
	var c:=Vector2(20,20)
	var col:=Color(1,.94,.78,.86)
	if not GameData.in_tank:
		if foot.weapon.reload_left>0.:
			var ratio:float=foot.weapon.reload_left/GameData.get_hand_wpn().reload
			crosshair.draw_arc(c,16.,-PI*.5,TAU*(1.-ratio)-PI*.5,44,col,2.5,true)
			return
		if foot.weapon.blocked:
			crosshair.draw_arc(c,9.,.0,TAU,23,Color("#ffb062"),2.,true)
			crosshair.draw_line(c-Vector2.ONE*6.,c+Vector2.ONE*6.,Color("#ffb062"),2.,true)
			return
		if foot.weapon.first and foot.ads_t>.891:return
	var gap:=6. if GameData.in_tank else (6.+foot.weapon.kick*192.+foot.speed*1.2-2.*foot.ads_t)
	if not GameData.in_tank and GameData.equipped.hand=="shotgun":
		gap+=19.-foot.ads_t*8.
		crosshair.draw_arc(c,gap-.5,0,TAU,44,col,1.2,true)
	elif GameData.in_tank:
		crosshair.draw_arc(c,4.,0,TAU,24,col,1.2,true)
	for i in 4:
		var d:=Vector2.RIGHT.rotated(i*PI*.5)
		crosshair.draw_line(c+d*gap,c+d*(gap+10.),Color(0.,0.,0.,.53),3.,true)
		crosshair.draw_line(c+d*gap,c+d*(gap+10.),col,1.5,true)
	crosshair.draw_circle(c,1.8,Color("#ff5038"))

func _scope(can_fire:bool,turning:bool)->void:
	var board:=gun_reticle
	var c:=board.size*.5
	var ink:=Color("#e4f5d3",.92)
	var shade:=Color("#13201a",.82)
	var reticle:=Color("#ffbc58" if not can_fire or turning else "#fa5842")
	var focal:=c.y/tan(deg_to_rad(tank.camera.fov)*.5)
	var angular_step:=20. if tank.camera.fov>25. else 10.
	var tick:=focal*angular_step*.001
	var spread:=clampi(floori(c.x*.44/tick),3,17)
	for sign_x in [-1,1]:
		var line:=Vector2(sign_x,0)
		var a:=c+line*23.
		var b:=c+line*(spread*tick)
		board.draw_line(a,b,shade,3.,true)
		board.draw_line(a,b,ink,1.,true)
		for j in range(1,spread+1):
			if j*tick<24.:continue
			var anchor:=c+line*(j*tick)
			var height:=Vector2.DOWN*(9.5 if j%5==0 else 4.38)
			board.draw_line(anchor-height,anchor+height,shade,2.8,true)
			board.draw_line(anchor-height,anchor+height,ink,1.,true)
			if j%5==0:_caption(board,anchor+Vector2.DOWN*29.,str(roundi(j*angular_step)),13,ink)
		for k in range(3):
			var point:=c+line*c.x*.601+Vector2.DOWN*(k-1)*49.
			board.draw_line(point,point+line*19.,ink,1.5,true)
		var half:=Vector2(9*sign_x,8)
		board.draw_line(c+Vector2.UP,c+half,shade,4.6,true)
		board.draw_line(c+Vector2.UP,c+half,reticle,2.46,true)
	var dist:=tank.aim_world_point.distance_to(tank.camera.global_position)
	var readout:="▶  %03d m"%roundi(dist) if dist<319.81 else "▶  — — —"
	var status:="就绪" if can_fire else ("炮口受阻" if tank.barrel_blocked else ("无弹" if GameData.gun_ammo==0 and not tank.iron_loaded else "%.1f s"%tank.cd_main))
	if can_fire and turning:status="转向中"
	var zoom:=tan(deg_to_rad(28.5))/tan(deg_to_rad(tank.camera.fov*.5))
	var y:=c.y*.426
	_caption(board,c+Vector2(0,y),readout,21,ink)
	_caption(board,c+Vector2(-c.x*.32,y),"× %.1f    %+.1f°"%[zoom,rad_to_deg(tank.gun_pitch)],17,ink)
	_caption(board,c+Vector2(c.x*.32,y),status,17,ink if can_fire and not turning else reticle)

# Keep a bearing close to the sight when the impact ring is far away or
# behind the camera. A mark at six o'clock means the gun is pointing aft.
func _barrel_bearing(angle:float)->void:
	var alpha:=smoothstep(deg_to_rad(3.),deg_to_rad(12.),absf(angle))
	if alpha<=.0:return
	var center:=gun_reticle.size*.5
	var nose:=Vector2.UP.rotated(angle)
	var p:=center+nose*34.
	var side:=nose.orthogonal()
	var amber:=Color("#ffc15e",alpha)
	var dark:=Color("#20180f",alpha*.84)
	var mark:=PackedVector2Array([p+side*5.,p+nose*7.,p-side*5.])
	gun_reticle.draw_arc(center,34.,angle-PI*.5-.35,angle-PI*.5+.35,19,dark,4.,true)
	gun_reticle.draw_arc(center,34.,angle-PI*.5-.35,angle-PI*.5+.35,19,amber,2.,true)
	gun_reticle.draw_polyline(mark,dark,5.,true)
	gun_reticle.draw_polyline(mark,amber,2.5,true)

func _draw_gun_reticle() -> void:
	if foot.boarding.active or not GameData.in_tank or modal_open or not tank.camera or tank.orbit:
		return
	var can_fire := not tank.barrel_blocked and tank.cd_main <= 0.05 and (GameData.gun_ammo>0 or tank.iron_loaded)
	if tank.iron_loaded:
		_caption(gun_reticle,gun_reticle.size*.5+Vector2(0,-51),"铁头弹   /   破门",18,Color("#ffcf78"))
	var barrel:=tank.muzzle_main.global_basis.z
	var angle:=angle_difference(atan2(barrel.x,barrel.z),tank.camera.heading())
	if tank.sight_active():_scope(can_fire,absf(angle)>deg_to_rad(3.))
	_barrel_bearing(angle)
	if tank.gun_impact_point == Vector3.ZERO:
		return
	if tank.camera.is_position_behind(tank.gun_impact_point):
		return
	var sp := tank.camera.unproject_position(tank.gun_impact_point)
	if tank.sight_active() and can_fire and sp.distance_to(gun_reticle.size*.5)<11.:return
	var col := Color("#e6f2cc",0.86) if can_fire else Color("#ffae40", 0.72)
	gun_reticle.draw_arc(sp, 14.0 if can_fire else 20.0, 0.0, TAU, 28, col, 1.8, true)
	gun_reticle.draw_circle(sp, 2.2, col)

func step_hud(dt: float, nearest_prompt: String,key:="E") -> void:
	cupola.display(instruments,GameData.in_tank and tank.camera.current and not foot.boarding.active
		and not modal_open and not tank.orbit and tank.view==TankController.View.CUPOLA and tank.zoom<.898)
	instruments.refresh(dt)
	crosshair.queue_redraw()
	gun_reticle.queue_redraw()

	var pos := tank.position if GameData.in_tank else foot.position
	field_map.update_course(Vector2(pos.x,pos.z))
	hit_time=maxf(0.,hit_time-dt)
	hurt_time=maxf(0.,hurt_time-dt)
	pass_time=maxf(0.,pass_time-dt)
	aimed_at={}
	if not foot.boarding.active and not (GameData.in_tank and tank.orbit) and ((tank.zoom if GameData.in_tank else foot.ads_t)>.36 or (GameData.in_tank and tank.sight_active())):
		var lens:=tank.camera if GameData.in_tank else foot.camera
		var hit:=combat.trace(lens.global_position,lens.global_position-lens.global_basis.z*320.,true)
		if hit.has("enemy"): aimed_at=hit.enemy
	compass.queue_redraw()
	feedback.queue_redraw()
	if lbl_perf.visible:
		var fps := Engine.get_frames_per_second()
		var ms := 1000.0 / maxf(float(fps), 1.0)
		var vram_mb := Performance.get_monitor(Performance.RENDER_VIDEO_MEM_USED) / (1024.0 * 1024.0)
		lbl_perf.text = "%d FPS · %.1f ms\nVRAM %.0f MB · Forward+" % [fps, ms, vram_mb]

	if nearest_prompt != "" and not modal_open:
		prompt_panel.visible = true
		prompt_lbl.text = nearest_prompt
		prompt_key.text=("Y" if key=="F" else "X") if GameData.pad.using else key
	else:
		prompt_panel.visible = false

	if banner_t > 0.0:
		banner_t -= dt
		if banner_t <= 0.0:
			banner_box.visible = false

	if toast_t > 0.0:
		toast_t -= dt
		toast_lbl.modulate.a = clampf(toast_t * 1.5, 0.0, 1.0)
	else:
		toast_lbl.text = ""

func show_banner(title: String, sub: String, col: Color = Color("#ffd050")) -> void:
	banner_title.text = title
	banner_title.add_theme_color_override("font_color", col)
	banner_sub.text = sub
	banner_box.visible = true
	banner_t = 3.6

func show_toast(msg: String) -> void:
	toast_lbl.text = msg
	toast_t = 3.2

func open_talk(speaker)->void:
	modal_open=true
	root.hide()
	conversation.begin(speaker,foot)

func open_counter(item:Dictionary)->void:
	modal_open=true
	root.hide()
	if item.action in ["inn","shop_item","souk"]:
		for person:Node in item.building.get_children():
			if person.is_in_group("Residents"):
				conversation.at_counter(person,foot)
				break
	counter.open(item)

func _pick(id:String)->void:
	if id=="night":
		world.apply_atmosphere(GameData.time_of_day,GameData.weather_index)
		SoundEngine.play_sfx("chime")
		close_modal()
		show_banner("早上七点","你休息了一晚。生命、装甲和弹药都已补满。")
		return
	mark_location({"cannon":"pass","shark":"desert","mane":"fort"}[id])

func mark_location(location:String)->void:
	field_map.player=Vector2(foot.position.x,foot.position.z)
	field_map.vehicle=Vector2(tank.position.x,tank.position.z)
	if location.is_empty():
		spyglass.measure()
		if spyglass.can_mark():
			field_map.mark(spyglass.point)
			close_modal()
			show_toast("已标记观测点  %d 米"%roundi(spyglass.metres))
	elif field_map.focus(location):
		var title:String=field_map.entries[field_map.cursor].title
		field_map.select()
		show_toast("已标记  "+title)

func open_guide()->void:
	modal_open=true
	root.hide()
	guide.open(0 if GameData.in_tank else (2 if foot.bike.occupied else 1))

func open_map() -> void:
	modal_open = true
	var pos:=tank.position if GameData.in_tank else foot.position
	field_map.open_at(Vector2(pos.x,pos.z),tank.camera.heading() if GameData.in_tank else foot.camera.heading(),Vector2(tank.position.x,tank.position.z))

func open_paint()->void:
	modal_open=true
	root.hide()
	arsenal.open_paint(tank)

func open_arsenal(heading:String,rows:Array,buying:bool)->void:
	modal_open=true
	root.hide()
	arsenal.open(heading,rows,buying,tank.hull.stores)

func close_modal() -> void:
	if studio.visible:
		studio.leave()
		root.show()
	if dispatch.visible:
		dispatch.hide()
		foot.camera.make_current()
		root.show()
	if east.visible:
		east.finish()
		root.show()
	if survey_table.visible:
		survey_table.dismiss()
		foot.camera.make_current()
		root.show()
	if spyglass.visible:
		spyglass.hide()
		foot.camera.make_current()
		root.show()
	if counter.visible:
		counter.hide()
		if conversation.lens.current:conversation.finish(foot)
		root.show()
	if guide.visible:
		guide.hide()
		root.show()
	if arsenal.visible:
		arsenal.dismiss()
		root.show()
	if sheet.visible:
		sheet.hide()
		root.show()
	if paper.visible:
		paper.hide()
		root.show()
	if conversation.visible:
		conversation.finish(foot)
		root.show()
	field_map.hide()
	modal_open = false
	modal_closed.emit()
