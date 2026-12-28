extends Control

## One inventory, two actions. Inspection is read-only until Enter or the
## separate action button commits a purchase or a loadout change.
signal closed
const Display:=preload("res://scripts/weapon_display.gd")
const Lens:=preload("res://scripts/player_camera.gd")
var digits:Font=load("res://assets/fonts/BarlowSemiCondensed-SemiBold.ttf")
const BONE:=Color("#f8f3e5")
const MUTED:=Color("#aebcb9")
const INK:=Color("#101819")
const AMBER:=Color("#f1b94e")
const JADE:=Color("#93d7bf")
const RED:=Color("#f5977c")
const RULE:=Color("#f2eed331")
const SPREAD:=Vector2(1600,900)
const VIEW:=Rect2(567,206,964,355)
const PAINT_VIEW:=Rect2(547.,202.,984.,492.)
const ROWS:=7
const APPLY:=Rect2(1112,781,403,66)
const EXIT:=Rect2(67,786,166,57)
const PREVIOUS:=Rect2(391,779,58,64)
const NEXT:=Rect2(450,779,58,64)
var stage:Display
var paint_target:TankController
var face:=FontVariation.new()
var shade:=GradientTexture2D.new()
var focus_glow:=GradientTexture2D.new()
var stock:Array
var title:=""
var shop:=false
var cursor:=0
var first:=0
var compare:=false
var dragging:=false
var pressed:=""
var pointer:=Vector2(-1,-1)
var spin:=Vector2.ZERO

func _ready()->void:
	hide()
	set_anchors_and_offsets_preset(PRESET_FULL_RECT)
	face.base_font=ThemeDB.fallback_font
	face.variation_embolden=.297
	shade.gradient=Gradient.new()
	shade.gradient.offsets=PackedFloat32Array([.0,.326,.57,1.])
	shade.gradient.colors=PackedColorArray([Color("#0a1012fa"),Color("#10191bf6"),Color("#141e20ed"),Color("#111817ef")])
	shade.fill_to=Vector2.RIGHT
	focus_glow.gradient=Gradient.new()
	focus_glow.gradient.colors=PackedColorArray([Color("#c4dcda5f"),Color("#77a4a300")])
	focus_glow.fill=GradientTexture2D.FILL_RADIAL
	focus_glow.fill_from=Vector2(.5,.5)
	focus_glow.fill_to=Vector2(1.,.5)
	focus_glow.width=392
	focus_glow.height=224
	resized.connect(queue_redraw)
	set_process(false)

func open_paint(tank:TankController)->void:
	paint_target=tank
	var finishes:=[]
	for id in GameData.COATS:finishes.append(["paint",id])
	open("调漆间",finishes,false,tank.hull.stores)

func open(heading:String,rows:Array,buying:bool,stores:Dictionary)->void:
	if stage==null:
		stage=Display.new()
		add_child(stage)
		stage.build(stores)
	stock=rows
	shop=buying
	title=heading
	first=0
	compare=false
	dragging=false
	pressed=""
	pointer=Vector2(-1,-1)
	spin=Vector2.ZERO
	show()
	if paint_target:
		stage.show_vehicle()
		_select(GameData.COATS.keys().find(GameData.flags.get("coat","red")))
	else:_select(0)
	set_process(true)

func dismiss()->void:
	set_process(false)
	stage.rest()
	paint_target=null
	hide()

func _origin()->Vector2:
	return ((size-SPREAD)*.5).round()

func _row(index:int)->Rect2:
	return Rect2(69.,163.+(index-first)*82.,433.,77.)

func _select(index:int)->void:
	cursor=posmod(index,stock.size())
	first=clampi(first,maxi(0,cursor-ROWS+1),cursor)
	compare=false
	dragging=false
	spin=Vector2.ZERO
	if paint_target and stage.id!="" and stage.id!=stock[cursor][1]:SoundEngine.play_sfx("swatch",-12.)
	stage.present(stock[cursor][1])
	queue_redraw()

func _reference(held:bool)->void:
	if held==compare:return
	var entry:Array=stock[cursor]
	var current:String=GameData.flags.get("coat","red") if paint_target else GameData.equipped[entry[0]]
	if current==entry[1]:return
	compare=held
	stage.present(current if held else entry[1],false)
	queue_redraw()

func _accept()->void:
	if compare:return
	var kind:String=stock[cursor][0]
	var id:String=stock[cursor][1]
	if paint_target:
		if GameData.flags.get("coat","red")==id:return
		if id=="red":GameData.flags.erase("coat")
		else:GameData.flags.coat=id
		paint_target.hull.coat(id)
		paint_target.tread.dirt=.0
		SoundEngine.play_sfx("air_line",-7.)
		closed.emit()
		GameData.toast("已换装　"+GameData.COATS[id][0])
		return
	if shop:
		if GameData.inventory[kind].has(id):return
		if not GameData.purchase(kind,id):
			queue_redraw()
			return
	else:
		if GameData.equipped[kind]==id:return
		GameData.equip(kind,id)
	SoundEngine.play_sfx("click")
	closed.emit()
	GameData.toast("已装备　"+GameData.CATALOG[kind][id].name)

func _notification(what:int)->void:
	if what==NOTIFICATION_APPLICATION_FOCUS_OUT and visible and stage and not stock.is_empty():
		pressed=""
		dragging=false
		spin=Vector2.ZERO
		_reference(false)

func _input(event:InputEvent)->void:
	if not visible or not event is InputEventKey:return
	get_viewport().set_input_as_handled()
	if event.keycode==KEY_SHIFT:
		_reference(event.pressed or Input.is_mouse_button_pressed(MOUSE_BUTTON_RIGHT))
		return
	if not event.pressed:return
	if event.echo and event.keycode not in [KEY_W,KEY_S,KEY_UP,KEY_DOWN]:return
	if paint_target and event.keycode in range(KEY_1,KEY_1+stock.size()):
		_select(event.keycode-KEY_1)
		return
	match event.keycode:
		KEY_ESCAPE, KEY_TAB, KEY_F1:closed.emit()
		KEY_ENTER, KEY_KP_ENTER:_accept()
		KEY_W,KEY_UP:_select(cursor-1)
		KEY_S,KEY_DOWN:_select(cursor+1)
		KEY_HOME:_select(0)
		KEY_END:_select(stock.size()-1)
		KEY_PAGEUP:_select(maxi(0,cursor-ROWS))
		KEY_PAGEDOWN:_select(mini(stock.size()-1,cursor+ROWS))
		KEY_R:
			spin=Vector2.ZERO
			stage.reset_pose()

func _process(dt:float)->void:
	if GameData.pad.using and GameData.pad.neutral:
		var pad:=GameData.pad
		_reference(pad.lt>.25)
		if pad.right:
			spin=Vector2.ZERO
			stage.turn(pad.right*dt*324.)
			return
	var turn:=float(Input.is_key_pressed(KEY_D))-float(Input.is_key_pressed(KEY_A))
	if turn!=.0:
		stage.turn(Vector2.RIGHT*turn*dt*251.)
	elif not dragging and spin.length_squared()>.04:
		stage.turn(spin*dt)
		spin*=exp(-dt*10.872)

func _zone(p:Vector2)->String:
	if EXIT.has_point(p):return "exit"
	if APPLY.has_point(p):return "apply"
	if (PAINT_VIEW if paint_target else VIEW).has_point(p):return "view"
	if PREVIOUS.has_point(p):return "prev"
	if NEXT.has_point(p):return "next"
	for i in range(first,mini(stock.size(),first+ROWS)):
		if _row(i).has_point(p):return str(i)
	return ""

func _gui_input(event:InputEvent)->void:
	if not visible:return
	if event is InputEventGesture:
		if _zone(event.position-_origin())=="view":
			stage.magnify(pow(Lens.ZOOM_FACTOR,-Lens.zoom_steps(event)))
		return
	if not event is InputEventMouse:return
	var last:=_zone(pointer)
	pointer=event.position-_origin()
	var zone:=_zone(pointer)
	if zone!=last:queue_redraw()
	mouse_default_cursor_shape=CURSOR_DRAG if dragging else (CURSOR_POINTING_HAND if zone else CURSOR_ARROW)
	if event is InputEventMouseMotion:
		if dragging:
			stage.turn(event.relative)
			spin=event.velocity.limit_length(1651.)
		return
	if not event is InputEventMouseButton:return
	if event.button_index==MOUSE_BUTTON_RIGHT:
		_reference(event.pressed or Input.is_key_pressed(KEY_SHIFT))
		return
	if event.button_index in [MOUSE_BUTTON_WHEEL_UP,MOUSE_BUTTON_WHEEL_DOWN] and event.pressed:
		var up:bool=event.button_index==MOUSE_BUTTON_WHEEL_UP
		if zone=="view":stage.magnify(Lens.ZOOM_FACTOR if up else 1./Lens.ZOOM_FACTOR)
		else:_select(clampi(cursor+(-1 if up else 1),0,stock.size()-1))
		return
	if event.button_index!=MOUSE_BUTTON_LEFT:return
	if event.pressed:
		pressed=zone
		if zone=="view":
			if event.double_click:
				spin=Vector2.ZERO
				stage.reset_pose()
			else:dragging=true
		return
	dragging=false
	var click:=zone==pressed
	pressed=""
	if not click:return
	if zone.is_valid_int():_select(zone.to_int())
	elif zone=="apply":_accept()
	elif zone=="exit":closed.emit()
	elif zone=="prev":_select(cursor-1)
	elif zone=="next":_select(cursor+1)

func _say(p:Vector2,msg:String,px:int,col:=BONE,w:=-1.,align:=HORIZONTAL_ALIGNMENT_LEFT,font:Font=ThemeDB.fallback_font)->void:
	draw_string(font,p.round(),msg,align,w,px,col)

func _number(at:Vector2,msg:String,px:int,col:=BONE,w:=-1.,align:=HORIZONTAL_ALIGNMENT_LEFT)->void:
	_say(at,msg,px,col,w,align,digits)

func _key(at:Vector2,text:String,width:float,tint:=BONE)->void:
	draw_rect(Rect2(at-Vector2(0,20),Vector2(width,28)),Color(tint,.576),false,1.)
	_say(at+Vector2(0,1),text,16,tint,width,HORIZONTAL_ALIGNMENT_CENTER,digits)

func _mark(pos:Vector2)->void:
	# Three differently seated cartridges in a steel clip.
	for i in 3:
		var at:=pos+Vector2(i*14,-4*int(i==1))
		draw_colored_polygon(PackedVector2Array([at+Vector2(0,5),at+Vector2(5,-5),
			at+Vector2(10,5),at+Vector2(10,24),at+Vector2(0,24)]),AMBER)
		draw_rect(Rect2(at+Vector2(0,27),Vector2(10,5)),AMBER)

func _entry(index:int)->void:
	var kind:String=stock[index][0]
	var id:String=stock[index][1]
	var item:Dictionary=GameData.CATALOG[kind][id]
	var owned:bool=GameData.inventory[kind].has(id)
	var active:bool=GameData.equipped[kind]==id
	var row:=_row(index)
	var p:=row.position
	var lit:=cursor==index
	var title_ink:=INK if lit else BONE
	var small:=Color("#49381d") if lit else MUTED
	if lit:
		draw_rect(row,AMBER)
		draw_rect(Rect2(p,Vector2(115,77)),Color("#0a141649"))
		var x:=row.end.x
		draw_colored_polygon(PackedVector2Array([Vector2(x,p.y+27.),Vector2(x+9,p.y+39),Vector2(x,p.y+51.)]),AMBER)
	elif row.has_point(pointer):draw_rect(row,Color("#dce9ec18"))
	else:draw_line(p+Vector2(0.,79),p+Vector2(row.size.x,79),RULE)
	draw_texture_rect_region(stage.sheet.get_texture(),Rect2(p+Vector2(4,11),Vector2(108,54)),stage.icons[id])
	_say(p+Vector2(129,34),item.name,20,title_ink,197,HORIZONTAL_ALIGNMENT_LEFT,face)
	_say(p+Vector2(129,60),GameData.SLOT_NAMES[kind],16,small)
	if active or (owned and shop):
		_say(p+Vector2(314,46),"使用中" if active else "已入库",17,small if lit else JADE,98,HORIZONTAL_ALIGNMENT_RIGHT)
	elif shop:
		_number(p+Vector2(301,47),"%d G"%item.price,23,title_ink if lit else AMBER,111,HORIZONTAL_ALIGNMENT_RIGHT)
	elif item.has("ammo"):
		_number(p+Vector2(305,47),"%d / %d"%[GameData.inventory[kind][id],item.ammo],23,title_ink,107,HORIZONTAL_ALIGNMENT_RIGHT)
	else:_say(p+Vector2(304,46),"无限",17,small,108,HORIZONTAL_ALIGNMENT_RIGHT)

func _measure(slot:String,model:Dictionary,current:Dictionary)->void:
	var specs:=[["atk","单次伤害","",0],["cd","发射间隔"," s",2],["ammo","弹仓容量","",0]]
	if slot=="hand":specs.append(["reload","装填时间"," s",2])
	elif slot=="mg":specs.append(["rpm","每分钟射速","",0])
	else:specs.append(["splash","爆炸半径"," m",1])
	for i in specs.size():
		var spec:Array=specs[i]
		var key:String=spec[0]
		var label:String=spec[1]
		var at:=Vector2(584.+241.*i,664)
		if key=="atk" and slot=="se":label="齐射伤害"
		_say(at,label,17,MUTED)
		if key=="ammo" and not model.has(key):
			_say(at+Vector2(0,41),"无限供弹",25,BONE)
			continue
		var high:=0.
		var value:=.0
		var reference:=.0
		for data:Dictionary in GameData.CATALOG[slot].values():
			var sample:float=roundf(60./data.cd) if key=="rpm" else data[key]
			if key=="atk":sample*=data.get("cnt",1)
			high=maxf(high,sample)
			if data==model:value=sample
			if data==current:reference=sample
		var precision:int=spec[3]
		var text:=String.num(value,precision)+str(spec[2])
		if slot=="se" and key=="atk" and model.cnt>1:text="%d × %d"%[model.atk,model.cnt]
		_number(at+Vector2(0,41),text,31)
		var diff:=value-reference
		var color:=JADE if (diff<.0)==(key in ["reload","cd"]) else RED
		if absf(diff)>.001:
			_number(at+Vector2(103,40),("+" if diff>.0 else "")+String.num(diff,precision),21,color,99,HORIZONTAL_ALIGNMENT_RIGHT)
		var y:=at.y+56.
		var x:=at.x
		var a:=x+203.*reference/high
		var b:=x+203.*value/high
		draw_line(Vector2(x,y),Vector2(x+203,y),RULE,5.)
		draw_line(Vector2(x,y),Vector2(minf(a,b),y),BONE,5.)
		if absf(diff)>.001:
			draw_line(Vector2(a,y),Vector2(b,y),color,5.)
			draw_line(Vector2(a,y-6),Vector2(a,y+6),BONE,2.)

func _bench()->void:
	var center:=VIEW.get_center()
	draw_texture_rect(focus_glow,VIEW.grow_individual(78.,103.,78.,72.),false)
	for i in range(-14,15):
		var x:=center.x+32.*i
		draw_line(Vector2(x,223),Vector2(x,533),Color("#def6e40c"))
	for j in range(-4,5):
		var y:=center.y+j*32.
		draw_line(Vector2(580,y),Vector2(1515,y),Color("#def6e40c"))
	draw_arc(center,140.,0.,TAU,156,Color("#e2f2df23"),1.,true)
	draw_arc(center,120.,0.,TAU,156,Color("#e2f2df11"),1.,true)
	for j in 64:
		var d:=Vector2.from_angle(j*TAU/64)
		draw_line(center+d*140.,center+d*(132. if j%4==0 else 136.),Color("#e2f2df46"),1.,true)
	for x in [585.,1511.]:
		for y in [234.,523.]:
			draw_line(Vector2(x-7,y),Vector2(x+7,y),MUTED,1.)
			draw_line(Vector2(x,y-7),Vector2(x,y+7),MUTED,1.)
	var plate:=stage.get_texture()
	draw_texture_rect(plate,Rect2(VIEW.position+Vector2(-2,13),VIEW.size),false,Color("#010a0a45"))
	draw_texture_rect(plate,VIEW,false)

func _draw()->void:
	if not visible or not stage:return
	draw_texture_rect(shade,Rect2(Vector2.ZERO,size),false)
	draw_set_transform(_origin())
	if paint_target:
		_draw_paint()
		return
	_mark(Vector2(74,51))
	_say(Vector2(137,80),title,37,BONE,-1,HORIZONTAL_ALIGNMENT_LEFT,face)
	_say(Vector2(1205,73),"持有金",18,MUTED,172,HORIZONTAL_ALIGNMENT_RIGHT)
	_number(Vector2(1377,78),"%d G"%GameData.gold,34,AMBER,137,HORIZONTAL_ALIGNMENT_RIGHT)
	draw_line(Vector2(70,110),Vector2(1516,110),RULE,2.)
	_say(Vector2(71,144),"可购装备" if shop else "随身与车载",19,MUTED)
	_number(Vector2(313,144),"%02d   /   %02d"%[cursor+1,stock.size()],20,MUTED,186,HORIZONTAL_ALIGNMENT_RIGHT)
	for index in range(first,mini(stock.size(),first+ROWS)):_entry(index)
	if stock.size()>ROWS:
		var top:=163.+first*568./stock.size()
		draw_rect(Rect2(521,163,2,568),RULE)
		draw_rect(Rect2(521,top,2,568.*ROWS/stock.size()),AMBER)
	var kind:String=stock[cursor][0]
	var key:String=stock[cursor][1]
	var equipped:String=GameData.equipped[kind]
	var current:Dictionary=GameData.CATALOG[kind][equipped]
	var model:Dictionary=GameData.CATALOG[kind][stage.id]
	var active:=key==equipped
	var owned:bool=GameData.inventory[kind].has(key)
	_say(Vector2(584,150),GameData.SLOT_NAMES[kind]+"    /    "+("实装对照" if compare else "武器检视"),18,JADE if compare else AMBER)
	_say(Vector2(582,197),model.name,38,BONE,604,HORIZONTAL_ALIGNMENT_LEFT,face)
	_say(Vector2(1084,150),"现用    "+current.name,19,MUTED,429,HORIZONTAL_ALIGNMENT_RIGHT)
	if model.has("ammo") and GameData.inventory[kind].has(stage.id):
		_say(Vector2(1084,190),"余弹    %d / %d"%[GameData.inventory[kind][stage.id],model.ammo],18,BONE,429,HORIZONTAL_ALIGNMENT_RIGHT)
	_bench()
	_say(Vector2(585,572),model.desc,21,BONE)
	_say(Vector2(585,608),"右摇杆旋转      ← →  缩放      X  复位" if GameData.pad.using else "拖动旋转     滚轮或捏合缩放     R  复位",17,MUTED)
	if not active:_say(Vector2(1062,608),"松开返回" if compare else "按住 LT 对照现用武器" if GameData.pad.using else "按住右键或 Shift 对照现用武器",17,JADE if compare else MUTED,450,HORIZONTAL_ALIGNMENT_RIGHT)
	draw_line(Vector2(583,632),Vector2(1514,632),RULE)
	_measure(kind,model,current)
	_actions(active,owned,model.price if shop else 0)

func _actions(active:bool,owned:bool,price:int)->void:
	draw_line(Vector2(70,752),Vector2(1516,752),RULE)
	var color:=AMBER if EXIT.has_point(pointer) else BONE
	_key(Vector2(69,821),"B" if GameData.pad.using else "ESC",47,color)
	_say(Vector2(132,824),"返回",20,color)
	_say(Vector2(273,822),"切换涂装" if paint_target else "切换武器",18,MUTED)
	for rect in [PREVIOUS,NEXT]:
		var c:Vector2=rect.get_center()+Vector2(0.,4.)
		if rect.has_point(pointer):draw_rect(rect.grow(-9),RULE)
		var sign_x:=1. if rect==PREVIOUS else -1.
		draw_polyline(PackedVector2Array([c+Vector2(sign_x*4,-9.),c-Vector2(sign_x*5,0.),c+Vector2(sign_x*4,9.)]),BONE,2.,true)
	var disabled:=owned if shop else active
	var shortfall:int=price-GameData.gold if shop else 0
	var can:=not disabled and not compare and shortfall<=0
	var action:="购买并装备   %d G"%price if shop else ("确认喷涂" if paint_target else "换上这件装备")
	if compare:action="对照中"
	elif disabled:action="正在使用" if active else "已入库"
	elif shortfall>0:action="余额不足"
	var fill:=Color("#ffda86") if APPLY.has_point(pointer) else AMBER
	draw_rect(APPLY,fill if can else Color("#76817a3f"))
	if can:_key(Vector2(1143,820),"A" if GameData.pad.using else "ENTER",68,INK)
	_say(Vector2(1230 if can else 1112,823),action,23,INK if can else MUTED,258. if can else APPLY.size.x,HORIZONTAL_ALIGNMENT_CENTER,face)
	if not compare:
		var note:=""
		if paint_target:note="右摇杆旋转      ← →  缩放      X  复位" if GameData.pad.using else "拖动旋转     滚轮或捏合缩放     R  复位"
		elif shortfall>0 and not disabled:note="还差 %d G"%shortfall
		elif not disabled and shop:note="购入后剩余   %d G"%(GameData.gold-price)
		elif disabled and shop and not active:note="可从装备库换装"
		_say(Vector2(584,823),note,20,RED if shortfall>0 and not disabled else MUTED)

func _swatch(pos:Vector2,spec:Array)->void:
	# Three enamel strips crimped onto a punched sample card.
	draw_rect(Rect2(pos,Vector2(127,55)),Color("#ddd6c5"))
	var ends:=[0,62,92,111]
	for i in 3:
		var base:=pos+Vector2(4,4)
		var top:=8. if i else 0.
		var bottom:=0. if i==2 else 8.
		draw_colored_polygon(PackedVector2Array([base+Vector2(ends[i]+top,0),
			base+Vector2(ends[i+1]+bottom,0),base+Vector2(ends[i+1],47),
			base+Vector2(ends[i],47)]),Color(spec[[2,4,5][i]]))
	draw_rect(Rect2(pos+Vector2(4,4),Vector2(111,6)),Color("#ffffff2a"))
	draw_circle(pos+Vector2(121,27),2.79,INK,true,-1.,true)

func _draw_paint()->void:
	# Accordion of fan-deck leaves.
	for i in 4:
		draw_set_transform(_origin()+Vector2(88.,84.),-.78+i*.492)
		draw_rect(Rect2(-6,-38,12,41),INK)
		draw_rect(Rect2(-5,-37,10,39),AMBER)
	draw_set_transform(_origin())
	draw_circle(Vector2(88,84),2.5,INK)
	_say(Vector2(137,80),title,37,BONE,-1,HORIZONTAL_ALIGNMENT_LEFT,face)
	_say(Vector2(526,60),"实装武器",16,MUTED,988,HORIZONTAL_ALIGNMENT_RIGHT)
	var guns:=PackedStringArray()
	for kind in ["gun","mg","se"]:guns.append(GameData.CATALOG[kind][GameData.equipped[kind]].name)
	_say(Vector2(546,89),"    /    ".join(guns),20,BONE,968,HORIZONTAL_ALIGNMENT_RIGHT)
	draw_line(Vector2(70,110),Vector2(1516,110),RULE,2.)
	_say(Vector2(71,144),"漆样",19,MUTED)
	_number(Vector2(313,144),"%02d   /   %02d"%[cursor+1,stock.size()],20,MUTED,186,HORIZONTAL_ALIGNMENT_RIGHT)
	var applied:String=GameData.flags.get("coat","red")
	for i in stock.size():
		var id:String=stock[i][1]
		var coating:Array=GameData.COATS[id]
		var row:=_row(i)
		var pos:=row.position
		var selected:=i==cursor
		var colour:=INK if selected else BONE
		var label:=Color("#49381d") if selected else MUTED
		if selected:draw_rect(row,AMBER)
		elif row.has_point(pointer):draw_rect(row,Color("#dce9ec18"))
		else:draw_line(pos+Vector2(0.,79),pos+Vector2(row.size.x,79),RULE)
		_number(pos+Vector2(12,47),str(i+1),19,label)
		_swatch(pos+Vector2(37,11),coating)
		_say(pos+Vector2(185,34),coating[0],21,colour,-1,HORIZONTAL_ALIGNMENT_LEFT,face)
		_say(pos+Vector2(185,60),coating[1],16,label)
		if applied==id:_say(pos+Vector2(313,47),"使用中",17,label if selected else JADE,98,HORIZONTAL_ALIGNMENT_RIGHT)
	var info:Array=GameData.COATS[stage.id]
	var active:bool=stock[cursor][1]==applied
	_say(Vector2(74,696),"数字键 1 – 6   选择漆样",17,MUTED)
	_say(Vector2(74,728),"确认后整车换漆，老巴克不收工钱。",17,MUTED)
	_say(Vector2(564,148),"实车对照" if compare else "整车试色",18,JADE if compare else AMBER)
	_say(Vector2(562,194),info[0],38,BONE,-1,HORIZONTAL_ALIGNMENT_LEFT,face)
	_say(Vector2(1084,151),"现用    "+GameData.COATS[applied][0],19,MUTED,429,HORIZONTAL_ALIGNMENT_RIGHT)
	draw_texture_rect(focus_glow,PAINT_VIEW.grow_individual(32,153,52,119),false)
	var frame:=PAINT_VIEW
	for corner in [frame.position,Vector2(frame.end.x,frame.position.y),Vector2(frame.position.x,frame.end.y),frame.end]:
		draw_line(corner-Vector2(7,0),corner+Vector2(7,0),MUTED)
		draw_line(corner-Vector2(0,7),corner+Vector2(0,7),MUTED)
	draw_texture_rect(stage.get_texture(),Rect2(frame.position+Vector2(-5,13),frame.size),false,Color("#02070541"))
	draw_texture_rect(stage.get_texture(),frame,false)
	if not active:_say(Vector2(1062,728),"松开返回" if compare else "按住 LT 对照现用漆色" if GameData.pad.using else "按住右键或 Shift 对照现用漆色",17,JADE if compare else MUTED,450,HORIZONTAL_ALIGNMENT_RIGHT)
	_actions(active,true,0)
