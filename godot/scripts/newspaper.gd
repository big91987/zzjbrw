extends Control

## Print once. The sheaf in the machine, the loose pages in the street
## and the close-up all use the same edition, including its fold lines.
const SIZE:=Vector2i(1200,1658)
const INK:=Color("#342e26")
const SEAL:=Color("#934330")
const PULP:=Color("#e3d1ac")
var print_atlas:Texture2D=load("res://assets/print/print.png")
var print_room:=SubViewport.new()
var sheet:=Control.new()
const READING_SCALE:=1.831
var magnification:=1.
var offset:=.0

func setup(stock:StandardMaterial3D)->void:
	set_anchors_and_offsets_preset(PRESET_FULL_RECT)
	mouse_filter=Control.MOUSE_FILTER_IGNORE
	print_room.size=SIZE
	print_room.disable_3d=true
	print_room.render_target_update_mode=SubViewport.UPDATE_ONCE
	add_child(print_room)
	print_room.add_child(sheet)
	sheet.size=Vector2(SIZE)
	sheet.draw.connect(_typeset)
	stock.albedo_texture=print_room.get_texture()
	hide()

func _line(x:float,y:float,copy:String,pts:int,ink:=INK)->void:
	sheet.draw_string(get_theme_default_font(),Vector2(x,y),copy,HORIZONTAL_ALIGNMENT_LEFT,-1,pts,ink)

func _column(x:float,y:float,lines:Array,pts:=32)->void:
	for row in lines:
		_line(x,y,row,pts)
		y+=pts*1.461

func _rule(x:float,y:float,end:float,weight:float)->void:
	sheet.draw_line(Vector2(x,y),Vector2(end,y),INK,weight)

func _typeset()->void:
	sheet.draw_rect(Rect2(Vector2.ZERO,SIZE),PULP)
	_rule(52.,49.,1148.,7.)
	_rule(52.,65.,1148.,2.)
	_line(56,122,"第三十九卷",33)
	_line(56,174,"第  １６９  期",26)
	_line(992,122,"六月十七日",31)
	_line(1037,174,"定价三角",26)
	_line(256,201,"灰 港 晨 报",123)
	_line(294,251,"G R E Y    H A R B O U R    M O R N I N G    P O S T",25)
	sheet.draw_set_transform(Vector2(904,156),-.114,Vector2(.783,.783))
	sheet.draw_rect(Rect2(-66,-49,134,107),SEAL,false,6.)
	sheet.draw_rect(Rect2(-56,-39,114,87),SEAL,false,2.)
	_line(-48,22,"号外",48,SEAL)
	sheet.draw_set_transform(Vector2.ZERO)
	_rule(52,282,1148,4)
	_rule(52,296,1148,2)
	_line(59,397,"东街地陷　电车全线停驶",92)
	_line(67,474,"城东铁路今晨增开最后一班客车，持票乘客请从北门出城",42,SEAL)
	_rule(52,518,1148,5)
	var src:=Vector2(print_atlas.get_size())/4.
	var photo:=Rect2(62,558,411,501)
	sheet.draw_texture_rect_region(print_atlas,photo,Rect2(Vector2(.049,2.135)*src,src*Vector2(.902,.742)),Color("#dbc6a4"))
	sheet.draw_rect(photo,INK,false,4.)
	_line(69,1108,"上月摄于东站　　本报记者  陈远",25)
	_line(519,599,"夜班司机拉响警铃",53)
	_column(523,667,[
		"　　今日凌晨，电车刚过百货公司，",
		"司机苏望听见车下传来一阵滚雷声。",
		"「我连拉三下铃，后面的人就往前",
		"头跑。等跳下车，轨道已经翘到了",
		"半空。」车上十二人均已脱险。",
		"　　东街水管破裂，坑内水位仍在",
		"上涨。市民请勿在停靠站等车。",
		"　　钟声响过六下，末班列车就要",
		"发车。站长说，找不到家人的小孩",
		"请留在站台，自己别往桥上走。"],33)
	_rule(52,1153,1148,4)
	sheet.draw_line(Vector2(604,1179),Vector2(604,1557),INK,2.)
	_line(64,1237,"邮局通告",49)
	_line(647,1237,"寻人　投递员陈勇",49)
	_column(66,1305,[
		"　　停电期间，挂号包裹照常领取。",
		"请到二楼分拣台，顺时针摇动手轮。",
		"听到铃声后，下楼到柜台取件。",
		"　　如无人值守，请将回执压在黄铜",
		"夹子下面。沿途各镇投递另行通知。"],29)
	_column(645,1305,[
		"　　灰港至拉多邮路，穿油布外套，",
		"骑墨绿摩托，车尾皮包上有铜扣。",
		"见过他的人，请到拉多镇北巷的面包",
		"房捎个信。他说要带我看七点那场。",
		"　　　　　　　　　　　妻　柳素云"],29)
	_rule(52,1567,1148,6)
	_line(64,1618,"灰港晨报馆　港西电车街十二号　　　　　　编辑室在二层　　　轮转机房承印",28)
	# Fine horizontal stock fibres and two creases, in paper coordinates.
	var rng:=RandomNumberGenerator.new()
	rng.seed=18947
	for i in 5112:
		var p:=Vector2(rng.randf()*SIZE.x,rng.randf()*SIZE.y)
		sheet.draw_line(p,p+Vector2(rng.randf_range(1.,19.),rng.randf_range(-2.,2.)),Color(.284,.135,.093,rng.randf_range(.014,.095)),1.)
	for i in range(32):
		var opacity:=pow(1.-float(i)/32.,3.)*.17
		sheet.draw_line(Vector2(0,827+i),Vector2(1200,829+i),Color(.241,.151,.012,opacity))
		sheet.draw_line(Vector2(0,824-i),Vector2(1200,826-i),Color(1.,.961,.83,opacity))
		sheet.draw_line(Vector2(598-i,0),Vector2(600-i,1658),Color(.261,.141,.087,opacity*.69))

func unfold()->void:
	magnification=1.
	offset=0.
	show()
	queue_redraw()

func page_rect()->Rect2:
	var fit:=minf((size.y-95.)/SIZE.y,(size.x-60.)/SIZE.x)
	var paper:=Vector2(SIZE)*minf(fit*magnification,(size.x-60.)/SIZE.x)
	var travel:=maxf(.0,paper.y-(size.y-95.))
	return Rect2(Vector2((size.x-paper.x)*.5,32.-travel*offset),paper)

func _toggle()->void:
	magnification=READING_SCALE if magnification==1. else 1.
	offset=.0

func navigate(event:InputEvent)->bool:
	var move:=0.
	if event is InputEventKey and event.pressed:
		match event.keycode:
			KEY_ESCAPE,KEY_TAB,KEY_E:return true
			KEY_ENTER,KEY_SPACE,KEY_Z:
				if not event.echo:_toggle()
			KEY_UP,KEY_W:move=-.174
			KEY_DOWN,KEY_S:move=.174
	elif event is InputEventMouseButton and event.pressed:
		match event.button_index:
			MOUSE_BUTTON_LEFT:_toggle()
			MOUSE_BUTTON_RIGHT:return true
			MOUSE_BUTTON_WHEEL_DOWN:move=.121
			MOUSE_BUTTON_WHEEL_UP:move=-.121
	elif event is InputEventPanGesture:
		move=.05*preload("res://scripts/player_camera.gd").zoom_steps(event)
	elif event is InputEventMagnifyGesture:
		if not is_finite(event.factor) or event.factor<=.0:return false
		# Keep the line under the pointer in place until the page ends.
		var before:=page_rect()
		var row:=clampf((event.position.y-before.position.y)/before.size.y,.0,1.)
		magnification=clampf(magnification*event.factor,1.,READING_SCALE)
		var height:=page_rect().size.y
		var travel:=height-(size.y-95.)
		offset=clampf((32.+row*height-event.position.y)/travel,.0,1.) if travel>.01 else .0
	else:return false
	if move!=0.:
		if magnification==1.:magnification=READING_SCALE
		offset=clampf(offset+move,0.,1.)
	queue_redraw()
	return false

func _draw()->void:
	draw_rect(Rect2(Vector2.ZERO,size),Color("#101415c9"))
	var rect:=page_rect()
	draw_rect(Rect2(rect.position+Vector2(8,9),rect.size),Color("#130d0b99"))
	draw_texture_rect(print_room.get_texture(),rect,false)
	draw_rect(Rect2(0,size.y-51.,size.x,51.),Color("#0d1113ee"))
	draw_string(get_theme_default_font(),Vector2(0.,size.y-18.),"A　缩放　　　　↑ ↓　翻阅　　　　B　放回原处" if GameData.pad.using else "空格 / 单击 / 捏合　缩放　　　　W S / 滚轮 / 双指滑动　翻阅　　　　E　放回原处",HORIZONTAL_ALIGNMENT_CENTER,size.x,20,Color("#f7e8c4"))
