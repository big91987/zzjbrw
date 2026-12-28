extends Control

## This pocket guide opens on the vehicle or foot controls in use. The
## photographs are taken in the same world by tests/survey.gd --plates.
signal closed

const PAPER:=Color("#f3e5c3")
const TEXT:=Color("#242d29")
const MUTE:=Color("#616254")
const RED:=Color("#a43a24")
const RULE:=Color("#52402941")
var digits:Font=load("res://assets/fonts/BarlowSemiCondensed-SemiBold.ttf")
const BOOK:=Vector2(1456,776)
const EXIT:=Rect2(1252,14,177,55)
const TOPICS:=["战车","徒步","摩托","沿途探索","行程记录"]
var plates:Array[Texture2D]=[
	load("res://assets/guide/treads.jpg"),
	load("res://assets/guide/pilot.jpg"),
	load("res://assets/guide/saddle.jpg"),
	load("res://assets/guide/route.jpg"),
	load("res://assets/guide/night.jpg")]
const TITLES:=["红狼战车","下车之后","邮运摩托","沿线见闻","灰港入夜"]
const HINTS:=[
	"炮塔转向需要时间。等炮口的圆环追上准星，再开火。\n前进时保持巡航速度。长按加速会使引擎过热。",
	"空手时走路，拔枪后小跑。疾跑时按跳跃可翻过矮墙。\n贴墙会收低枪口，按 Q 换肩，从掩体另一侧瞄准。",
	"拉多镇的车库旁停着一辆旧邮车。从空旷的一侧上车，\n巡航时车速稳定，按住加速可以赶路。",
	"循着铁轨能找到灰港。去旧邮局看看，那里的分拣机\n还留着一件没送到的挂号信。",
	"每隔 75 秒、正常退出时，行程会自动记录。手动记录\n单独存放，可以从暂停菜单中读取。"]
const BINDINGS:=[
	[["W  S","巡航、倒车","A  D","转向"],["Shift","加速","空格","刹车"],
	 ["鼠标","转镜、指向目标","C","视角回正"],["Alt / Z","按住环视，松开归位","V","切换炮镜"],
	 ["右键","按住瞄准","滚轮 / 捏合","镜距、倍率"],["左键 / J","主炮","中键 / Q","副炮"],
	 ["R","特殊武器","L","前灯"],["F","乘降","Shift + F","加快乘降"],
	 ["H","车长位","4","修补装甲"],["Tab","装备库","N","行车地图"]],
	[["W A S D","移动","Shift","疾跑"],["空格","跳跃","Ctrl / C","按住蹲下"],
	 ["V","第一人称","Q","切换肩位"],["鼠标","环视","滚轮 / 捏合","调整镜距"],
	 ["Z / G","收放武器","R","装填"],["右键","观察、持枪瞄准","左键 / J","拔枪射击"],
	 ["E","交谈、使用","F","乘车"],["Tab","装备库","3","使用回复药"],
	 ["L","头灯","N","地图"]],
	[["E / F","骑上摩托","F","停稳下车"],["W","巡航","S","减速、倒车"],
	 ["A  D","压弯","Shift","加速"],["空格","刹车","L","车灯"],
	 ["鼠标","环视","C","视角回正"],["V","车把视角","滚轮 / 捏合","调整镜距"],
	 ["Alt / Z","按住自由观察","N","地图"],["3","使用回复药","Esc","暂停"]],
	[["N","打开地图","A  D","切换地区"],["W  S","浏览地点","Enter","标记路线"],
	 ["右键","自由标点","退格","清除标记"],["Esc","收起地图","E","交谈、使用"],
	 ["Tab","装备库","W  S","选择装备"],["左键拖动","旋转模型","滚轮 / 捏合","放大、缩小"],
	 ["右键","对照现用装备","R","复位模型"],["Enter","购买或装备","Esc","返回"]],
	[["F5","手动记录","F9","读取行程"],["Esc","暂停与设置","F1","随车手册"],
	 ["1","切换天气","2","调整时间"],["T","昼夜流转","L","开关照明"],
	 ["M","静音","F3","性能显示"],["N","地图","Tab","装备库"]]]
const PAD_BINDINGS:=[
	[["左摇杆","驾驶","按住 LS","推进"],["右摇杆","转动炮塔","按下 RS","切换炮镜"],
	 ["LT","按住瞄准","LT + ↑ ↓","调整倍率"],["RT","主炮","RB","副炮"],
	 ["LB","特殊武器","A","刹车"],["按住 B","自由观察","X","短按使用，按住回正"],
	 ["Y","下车","LS + Y","加快乘降"],["方向键 →","前灯","方向键 ↓","修补装甲"],
	 ["按住 RS","车长位","返回键","行车地图"]],
	[["左摇杆","移动","按住 LS","疾跑"],["A","跳跃、翻越","按住 B","蹲下"],
	 ["右摇杆","环视","按下 RS","切换视角"],["X","交谈、使用","靠近按 Y","乘车"],
	 ["Y","收放武器","RB","装填"],["LT","观察、持枪瞄准","RT","拔枪射击"],
	 ["LB","切换肩位","LT + ↑ ↓","调整镜距"],["方向键 →","头灯","方向键 ↓","回复药"]],
	[["左摇杆","转向","RT","巡航"],["LT","减速、倒车","A","刹车"],
	 ["按住 LS","加速","Y","停稳下车"],["右摇杆","环视","按下 RS","车把视角"],
	 ["按住 B","自由观察","按住 X","视角回正"],["LB / RB","调整镜距","方向键 →","车灯"]],
	[["View","地图","LB / RB","切换地区"],["↑ ↓","选择地点","A","标记路线"],
	 ["右摇杆","移动准星","按下 RS","自由标点"],["X","清除标记","B","返回"],
	 ["方向键 ←","装备库","右摇杆","转动模型"],
	 ["← →","模型缩放","按住 LT","对照装备"],["X","重置视角","A","购买或装备"]],
	[["Menu","暂停与设置","方向键 ↑","操作手册"],["左摇杆","选择项目","← →","调整设置"],
	 ["A","确认","B","保存并返回"],["View","公路地图","方向键 ←","装备库"]]]
var page:=0
var hover:=-1
var pressed:=-1
var face:=FontVariation.new()
const PLATE:=Rect2(39,124,628,471)
const PORTRAIT:=Rect2(39,112,896,640)
const BACK:=Rect2(978,684,420,56)
enum { VIEW=10, DRAG, SELECT }
var model

func _ready()->void:
	face.base_font=get_theme_default_font()
	face.variation_embolden=.518
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	resized.connect(queue_redraw)
	visibility_changed.connect(_drop_model)
	hide()

func open(mode:int)->void:
	page=mode
	hover=-1
	pressed=-1
	show()
	queue_redraw()

func _origin()->Vector2:
	return ((size-BOOK)*.5).round()

func _tab(i:int)->Rect2:
	return Rect2(327.+i*165.,12,158,68)

func _toggle_model()->void:
	if model:
		_drop_model()
	else:
		model=load("res://scripts/hunter_view.gd").new()
		add_child(model)
	pressed=-1
	hover=-1
	queue_redraw()

func _drop_model()->void:
	if not model:return
	model.render_target_update_mode=SubViewport.UPDATE_DISABLED
	model.queue_free()
	model=null
	hover=-1
	pressed=-1
	mouse_default_cursor_shape=CURSOR_ARROW

func _zone(p:Vector2)->int:
	if EXIT.has_point(p):return TOPICS.size()
	for i in TOPICS.size():
		if _tab(i).has_point(p):return i
	if model:
		if PORTRAIT.has_point(p):return DRAG
		for i in 5:
			if _choice(i).has_point(p):return SELECT+i
		if BACK.has_point(p):return VIEW
	elif page==1 and PLATE.has_point(p):return VIEW
	return -1

func _turn(to:int)->void:
	var index:=posmod(to,TOPICS.size())
	if index==page and not model:return
	_drop_model()
	page=index
	SoundEngine.play_sfx("click",-6.)
	queue_redraw()

func _input(event:InputEvent)->void:
	if not visible:return
	if model and event is InputEventGesture:
		if event is InputEventMagnifyGesture:model.distance=clampf(model.distance-log(maxf(.01,event.factor)),.0,1.)
		if event is InputEventPanGesture:model.turn(Vector2(-event.delta.x*.089,event.delta.y*.041))
		get_viewport().set_input_as_handled()
		queue_redraw()
		return
	if not event is InputEventKey:return
	get_viewport().set_input_as_handled()
	if not event.pressed or event.echo:return
	if model:
		match event.keycode:
			KEY_A, KEY_LEFT:model.turn(Vector2(-PI/6.,.0))
			KEY_D, KEY_RIGHT:model.turn(Vector2(PI/6.,.0))
			KEY_W, KEY_UP:model.mood=posmod(model.mood-1,3)
			KEY_S, KEY_DOWN:model.mood=posmod(model.mood+1,3)
			KEY_SPACE, KEY_ENTER:model.distance=1. if model.distance<.5 else .0
			KEY_ESCAPE:_toggle_model()
			KEY_TAB, KEY_F1:closed.emit()
			KEY_1,KEY_2,KEY_3,KEY_4,KEY_5:_turn(event.keycode-KEY_1)
		queue_redraw()
		return
	match event.keycode:
		KEY_ESCAPE, KEY_F1, KEY_TAB:closed.emit()
		KEY_ENTER:
			if page==1:_toggle_model()
		KEY_A, KEY_LEFT, KEY_PAGEUP:_turn(page-1)
		KEY_D, KEY_RIGHT, KEY_PAGEDOWN:_turn(page+1)
		KEY_1,KEY_2,KEY_3,KEY_4,KEY_5:_turn(event.keycode-KEY_1)

func _gui_input(event:InputEvent)->void:
	if not visible or not event is InputEventMouse:return
	var hit:=_zone(event.position-_origin())
	if model and pressed==DRAG and event is InputEventMouseMotion:
		model.turn(event.relative*Vector2(.008,.004))
		return
	if hit!=hover:
		hover=hit
		mouse_default_cursor_shape=CURSOR_DRAG if hit==DRAG else (CURSOR_POINTING_HAND if hit>=0 else CURSOR_ARROW)
		queue_redraw()
	if event is InputEventMouseButton:
		if event.button_index==MOUSE_BUTTON_LEFT:
			if event.pressed:pressed=hit
			else:
				if pressed==hit and hit>=0:
					if hit==TOPICS.size():
						if model:_toggle_model()
						else:closed.emit()
					elif hit==VIEW:_toggle_model()
					elif hit>=SELECT and model:
						if hit<SELECT+2:model.distance=float(hit-SELECT)
						else:model.mood=hit-SELECT-2
						queue_redraw()
					elif hit<TOPICS.size():_turn(hit)
				pressed=-1
		elif event.pressed:
			var step:=int(event.button_index==MOUSE_BUTTON_WHEEL_DOWN)-int(event.button_index==MOUSE_BUTTON_WHEEL_UP)
			if model:
				model.distance=clampf(model.distance+.156*step*event.factor,.0,1.)
				queue_redraw()
			elif step:_turn(page+step)

func _text(p:Vector2,s:String,px:int,color:=TEXT,width:=-1.,align:=HORIZONTAL_ALIGNMENT_LEFT,font:Font=ThemeDB.fallback_font)->void:
	draw_string(font,p,s,align,width,px,color)

# Keep both short and dense chapters between the rule and the footer.
func index_row(i:int,total:int)->Rect2:
	var step:=minf(62.,536./total)
	var top:=roundf(178.+step*i)
	return Rect2(760.,top,648.,roundf(178.+step*(i+1))-top)

func _choice(i:int)->Rect2:
	if i<2:return Rect2(978.+216.*i,337.,204.,54.)
	return Rect2(978.+144.*(i-2),470.,132.,54.)

func _draw_model()->void:
	var pad:=GameData.pad.using
	# Printed registration marks and a warm studio ground behind the
	# transparent viewport. The only moving image here is the live rig.
	draw_rect(PORTRAIT.grow(5),Color("#fffaeb"))
	draw_rect(PORTRAIT,Color("#cabc9e"))
	for i in 35:
		var y:=PORTRAIT.position.y+14.+18.*i
		var width:=27. if i%5==0 else 12.
		draw_line(Vector2(49.,y),Vector2(49.+width,y),RULE,1.5)
		draw_line(Vector2(925.-width,y),Vector2(925.,y),RULE,1.5)
	draw_texture_rect(model.get_texture(),PORTRAIT,false)
	_text(Vector2(978.,166.),"猎人档案",20,RED,285,HORIZONTAL_ALIGNMENT_LEFT,face)
	_text(Vector2(978.,243.),"红狼",54,TEXT,300,HORIZONTAL_ALIGNMENT_LEFT,face)
	for i in 3:
		var x:=1330.+19.*i
		draw_colored_polygon(PackedVector2Array([Vector2(x,243),Vector2(x+18,191),Vector2(x+30,191),Vector2(x+12,243)]),RED)
	draw_line(Vector2(978.,267.),Vector2(1398.,267.),TEXT,2.)
	_text(Vector2(978.,316.),"景别",22,TEXT,150,HORIZONTAL_ALIGNMENT_LEFT,face)
	_text(Vector2(1123.,316.),"A   切换" if pad else "滚轮缩放   /   空格切换",17,MUTE,275,HORIZONTAL_ALIGNMENT_RIGHT)
	_text(Vector2(978.,449.),"神态",22,TEXT,150,HORIZONTAL_ALIGNMENT_LEFT,face)
	_text(Vector2(1123.,449.),"↑ ↓    切换" if pad else "W  /  S    切换",17,MUTE,275,HORIZONTAL_ALIGNMENT_RIGHT)
	for i in 5:
		var rect:=_choice(i)
		var selected:bool=int(roundf(model.distance))==i if i<2 else model.mood==i-2
		var over:=hover==SELECT+i
		draw_rect(rect,RED if over else (TEXT if selected else RULE))
		var label:String=["近景","全身"][i] if i<2 else model.actor.pose.MOODS[i-2]
		_text(rect.position+Vector2(0,35),label,20,PAPER if over or selected else TEXT,rect.size.x,HORIZONTAL_ALIGNMENT_CENTER)
	_text(Vector2(978.,587.),"← →    旋转视角" if pad else "按住左键拖动   /   A、D 旋转",19,TEXT)
	_text(Vector2(978.,625.),"到灰港旧照相馆，可以留一张像。",18,MUTE)
	draw_rect(BACK,RED if hover==VIEW else TEXT,false,2.)
	_text(BACK.position+Vector2(0,37),("B" if pad else "Esc")+"     返回徒步指南",20,RED if hover==VIEW else TEXT,BACK.size.x,HORIZONTAL_ALIGNMENT_CENTER,face)

func _draw()->void:
	draw_rect(Rect2(Vector2.ZERO,size),Color("#040706c8"))
	draw_set_transform(_origin())
	draw_rect(Rect2(Vector2(7,12),BOOK),Color("#08080688"))
	draw_rect(Rect2(Vector2.ZERO,BOOK),PAPER)
	# Fold, trim line and register marks.
	draw_rect(Rect2(0,0,BOOK.x,82),TEXT)
	draw_rect(Rect2(0,82,BOOK.x,5),RED)
	draw_rect(Rect2(704,87,2,689),RULE)
	draw_rect(Rect2(706,87,5,689),Color("#66533b13"))
	draw_rect(Rect2(711,87,2,689),Color("#fff3ce8f"))
	for i in 3:
		var x:=30.+i*10.
		draw_colored_polygon(PackedVector2Array([Vector2(x,55),Vector2(x+11,26),Vector2(x+17,26),Vector2(x+6,55)]),PAPER)
	_text(Vector2(91,52),"随车手册",27,PAPER,201,HORIZONTAL_ALIGNMENT_LEFT,face)
	for i in TOPICS.size():
		var box:=_tab(i)
		if page==i or hover==i:draw_rect(box,Color("#f7e6bb15"))
		var ink:=Color("#ffcc6e") if page==i else PAPER
		if page==i:draw_rect(Rect2(box.position.x,76,box.size.x,6),ink)
		_text(box.position+Vector2(14,38),"%02d"%(i+1),19,ink,29,HORIZONTAL_ALIGNMENT_LEFT,digits)
		_text(box.position+Vector2(48,39),TOPICS[i],20,ink)
	var back:=Color("#ffcc6e") if hover==TOPICS.size() else PAPER
	draw_rect(Rect2(1291,25,56,33),back,false,1.5)
	_text(Vector2(1291,49),"B" if GameData.pad.using else "ESC",20,back,56,HORIZONTAL_ALIGNMENT_CENTER,digits)
	_text(Vector2(1361,49),"返回",19,back)
	if model:
		_draw_model()
		return
	draw_rect(PLATE.grow(5),Color("#fff9e6"))
	draw_texture_rect(plates[page],PLATE,false)
	if page==1:
		var button:=Rect2(431,527,220,51)
		draw_rect(button,RED if hover==VIEW else TEXT)
		_text(button.position+Vector2(0,33),("A" if GameData.pad.using else "Enter")+"    查看 3D 角色",19,PAPER,button.size.x,HORIZONTAL_ALIGNMENT_CENTER,face)
	_text(Vector2(36,660),TITLES[page],34,TEXT,595,HORIZONTAL_ALIGNMENT_LEFT,face)
	var hints:String=HINTS[page]
	if page==0 and GameData.prefs.values.view_drive:
		var forward:="左摇杆向前推" if GameData.pad.using else "按住 W"
		hints=forward+"，车头会转向画面前方。\n金色弧线指向炮口。等落点圆环追上准星再开火。"
	if page==3 and GameData.flags.get("mail")=="received":
		hints="沿街找挂着相片的玻璃橱窗。坐到旧照相馆的圆凳上，\n用脚踏快门给自己留张像，照片会夹在行程记录里。"
	if page==3 and GameData.flags.has("boss_shark"):
		if GameData.flags.has("ribbon"):hints="红发带已经系上天线。两边车间里还留着急救箱和货款。\n重伤时按 3 会优先使用强效回复剂。"
		elif GameData.flags.has("boss_mane"):hints="穿过双烟囱下面的门，沿旧地砖走进牢房。\n在窗栏边按 E，查看妮娜留下的东西。"
		elif GameData.flags.has("breach"):hints="红灯闪起后，横向避开黑鬃的主炮。\n绕向车尾，瞄准黄箍油箱能中断他的抢修。"
		else:hints="从灰谷东站沿公路向北。用主炮对准粮仓铁门，\n出现铁头弹提示后，按左键开火。"
	if not GameData.pad.using and not GameData.prefs.values.direct_look:
		hints=hints.replace("按左键开火","按 J 开火")
	if GameData.pad.using:
		hints=hints.replace("空格"," A ").replace("按 Q","按 LB").replace("按 E","按 X").replace("按 3","按方向键下").replace("左键"," RT ")
		if page==4:hints="LS 和 RS 代表按下左、右摇杆。手动记录和读取在暂停菜单中。\n设置里可以调节摇杆死区和转速。"
	_text(Vector2(38,708),hints.get_slice("\n",0),20)
	_text(Vector2(38,741),hints.get_slice("\n",1),20)
	_text(Vector2(759,155),"操作索引",24,TEXT,203,HORIZONTAL_ALIGNMENT_LEFT,face)
	_text(Vector2(1060,154),"LB   /   RB   翻页" if GameData.pad.using else "A   /   D   翻页     ·     1 – 5   直达",18,MUTE,342,HORIZONTAL_ALIGNMENT_RIGHT)
	draw_line(Vector2(760,178),Vector2(1408,178),TEXT,2.)
	var listing:Array=PAD_BINDINGS[page] if GameData.pad.using else BINDINGS[page]
	for i:int in listing.size():
		var row:Array=listing[i]
		if page==0 and i==0 and GameData.prefs.values.view_drive and not GameData.pad.using:
			row=["W  S","跟随视线、倒车","A  D","手动转向"]
		if not GameData.pad.using and not GameData.prefs.values.direct_look and page<3:
			if row[0]=="鼠标":
				row=["左键拖动","环视",row[2],row[3]]
			elif row[0]=="左键 / J":
				row=["J","主炮",row[2],row[3]]
			elif row[2]=="左键":
				row=[row[0],row[1],"J","拔枪射击"]
		var line:=index_row(i,listing.size())
		var y:=roundf(line.get_center().y)
		for j in 2:
			var x:=line.position.x+339.*j
			var button:=Rect2(x,y-17.,106,35)
			draw_rect(button,TEXT)
			_text(Vector2(x,y+7),row[2*j],17,PAPER,106,HORIZONTAL_ALIGNMENT_CENTER,face)
			_text(Vector2(x+126,y+8),row[2*j+1],20,TEXT)
		draw_line(Vector2(line.position.x,line.end.y),line.end,RULE)
	var footer:="拉多镇猎人公会    /    公路版"
	if page==0 or page==2:footer="先按住 B，再按住 X 回头看" if GameData.pad.using else "按住 X 回头看，松开回到原视角"
	if page<2 and not GameData.pad.using and not GameData.prefs.values.direct_look:
		footer="先按住右键，再按左键开火。也可以直接按 J。"
	_text(Vector2(760,748),footer,17,MUTE)
	_text(Vector2(1246,748),"%02d    /    %02d"%[page+1,TOPICS.size()],22,RED,162,HORIZONTAL_ALIGNMENT_RIGHT,digits)
