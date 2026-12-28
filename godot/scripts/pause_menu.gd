extends CanvasLayer

## Pause owns keyboard and pointer focus while the rest of the scene is frozen.
const INK:=Color("#141814")
const IVORY:=Color("#f6efdb")
const GOLD:=Color("#ecb447")
const MUTED:=Color("#c6c7bd")
const HOME:=[
	["resume","继续行驶","Esc"],["save","记录行程","F5"],["load","读取记录","F9"],
	["settings","操作与画面",""],["fresh","重新出发",""],["quit","保存并退出",""]]
const OPTIONS:=[
	["direct_look","鼠标视角"],["detail","画面质量"],["tank","战车视角灵敏度"],["foot","徒步视角灵敏度"],["aim","瞄准灵敏度"],
	["vertical","鼠标上下灵敏度"],["invert","反转上下视角"],
	["view_drive","战车前进方向"],["follow","行驶时自动回正"],["motion","镜头晃动"],
	["foot_fov","徒步垂直视野"],["drive_fov","载具跟车视野"],["volume","主音量"],
	["rumble","手柄振动"],["stick","右摇杆转速"],["deadzone","摇杆死区"],["reset","恢复默认值"]]
const NOTES:={
	"direct_look":"按住左键环视，右键观察或瞄准。松开后可自由移动指针。",
	"tank":"调整战车和摩托的转镜速度。炮塔会逐渐追上视线。",
	"foot":"调整徒步转镜速度。第三人称略有缓冲，第一人称直接跟手。",
	"detail":"调整渲染精度和倒影。精细和极高会开启间接光照与自动曝光。",
	"aim":"按住右键时，在常规灵敏度的基础上调整转速。",
	"vertical":"单独调节上下转速。数值越小，越容易稳住地平线。",
	"view_drive":"跟随视线时，按 W 车头自动转向画面前方。A / D 手动转向，S 倒车。",
	"follow":"行驶时镜头逐渐回到行进方向。随时可按 C 看向车头。",
	"motion":"调低步行起伏、落地震动和加速时的视野变化。",
	"foot_fov":"改变徒步视野。举枪时视野收窄，转速随倍率降低。",
	"drive_fov":"改变战车跟车视野。摩托车跟车视野会再宽 4°，车内视角独立。",
	"rumble":"调节开火、受击、撞车和换挡的手柄振动。设为零可关闭。",
	"stick":"调整手柄环视速度。小幅推杆时仍能精细瞄准。",
	"deadzone":"提高死区可以减少摇杆松手后的漂移。",
	"reset":"恢复操作、画面和音量设置，不影响行程记录。"}
var game
var screen:=Control.new()
var shade:=GradientTexture2D.new()
var mode:="home"
var cursor:=0
var rows:Array
var info:=""
var manual:Dictionary
var prefs:=GameData.prefs
var entry_height:=53.
var origin:=Vector2.ZERO
var span:=539.
var location:=""

func _ready()->void:
	game=get_parent()
	layer=12
	process_mode=PROCESS_MODE_ALWAYS
	visible=false
	add_child(screen)
	screen.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	shade.gradient=Gradient.new()
	shade.gradient.offsets=PackedFloat32Array([.0,.34,.635,1.])
	shade.gradient.colors=PackedColorArray([Color("#0c1215f9"),Color("#0f161bee"),Color("#11161674"),Color("#0d111224")])
	shade.fill_to=Vector2.RIGHT
	screen.draw.connect(_draw)
	screen.resized.connect(screen.queue_redraw)

func open(page:="home")->void:
	if visible:return
	var player:Vector3=game.tank.position if GameData.in_tank else game.foot.position
	var place:=Journey.region(player)
	location=place.name
	if place.side!="":location+="    "+place.side
	manual=Journey.read_slot(Journey.MANUAL)
	var automatic:=Journey.read_slot(Journey.AUTO)
	GameData.pad.stop_pulse()
	get_tree().paused=true
	game.hud.hide()
	show()
	GameData.pad.reset_pointer()
	if page=="load" and manual.is_empty() and automatic.is_empty():
		_show_page("home",2)
		info="还没有可读取的行程。"
	else:_show_page(page)

func _show_page(page:String,selection:=0)->void:
	mode=page
	cursor=selection
	info=""
	match page:
		"home":rows=HOME
		"settings":rows=OPTIONS
		"load":
			rows=[]
			for slot in [Journey.MANUAL,Journey.AUTO]:
				var data:=Journey.read_slot(slot)
				if data.is_empty():continue
				var name_tag:="手动记录" if slot==Journey.MANUAL else "自动记录"
				var place:=Journey.saved_region(data)
				var path:="res://assets/guide/dispatch/%s.jpg"%place.id
				var view:Texture2D=load(path) if ResourceLoader.exists(path) else null
				var portrait:=Journey.Studio.print_texture(data.get("portrait",""))
				rows.append([slot,name_tag,data.when+("  ·  备份" if data.has("recovered") else ""),data,view,portrait])
			if rows.is_empty():
				_show_page("home",2)
				info="还没有可读取的行程。"
				return
			rows.append(["back","返回","Esc"])
			info="恢复到记录时的位置，未记录的进度将丢失。"
		"fresh":
			rows=[["back","取消","Esc"],["begin","从水库重新出发",""]]
			info="新的行程将替换自动记录。手动记录会保留。"
		"failed":
			rows=[["back","返回游戏","Esc"],["leave","直接退出",""]]
			info="写入失败，请检查磁盘空间。直接退出会丢失未记录的进度。"
	screen.queue_redraw()

func resume()->void:
	hide()
	get_tree().paused=false
	game.hud.show()
	GameData.pad.reset_pointer()

func back()->void:
	if mode in ["home","failed"]:
		resume()
		return
	var item:={"settings":3,"fresh":4,"load":2}
	var save_ok:=mode!="settings" or prefs.save(Journey.folder)
	_show_page("home",item[mode])
	if not save_ok:info="本次设置已生效，未能写入磁盘。"

func _restart(data:Dictionary)->void:
	Journey.requested=data
	game._playing=false
	game.set_physics_process(false)
	game.set_process_unhandled_input(false)
	get_tree().paused=false
	hide()
	get_tree().reload_current_scene.call_deferred()

func _choose(direction:=1)->void:
	var action:String=rows[cursor][0]
	if mode=="settings":
		prefs.change(action,direction)
		if action=="volume" and SoundEngine.muted:SoundEngine.toggle_mute()
		# Sensitivity, pointer mode and lens changes are read by the player.
		# Do not reconfigure the render targets for an input-only change.
		if action in ["detail","volume","reset"]:prefs.apply(game.world)
		if action in ["foot_fov","drive_fov","motion","reset"]:
			_preview_view()
		screen.queue_redraw()
		return
	match action:
		"resume":resume()
		"save":
			if Journey.save(game,Journey.MANUAL):
				resume()
				game.hud.show_toast("已记录当前行程    ·    在暂停菜单中读取" if GameData.pad.using else "已记录当前行程    ·    F9  读取")
			else:info="无法记录行程，请检查磁盘可用空间。"
		"settings","fresh","load":_show_page(action)
		Journey.MANUAL,Journey.AUTO:
			var data:=Journey.read_slot(action)
			if data.is_empty():info="记录已损坏，无法继续读取。"
			else:_restart(data)
		"begin":_restart({})
		"quit":
			if Journey.save(game,Journey.AUTO):
				game._playing=false
				game.close_game()
			else:_show_page("failed")
		"leave":
			game._playing=false
			game.close_game()
		"back":back()
	screen.queue_redraw()

func _preview_view()->void:
	# Preview on the paused camera without advancing a controller tick.
	if GameData.in_tank:
		if game.tank.view==TankController.View.CHASE or game.tank.orbit:
			game.tank.camera.fov=game.tank.chase_fov()
	elif game.bike.occupied:
		game.foot.camera.fov=game.bike.ride_fov()
	elif not game.foot.boarding.active:
		game.foot.camera.fov=game.foot.view_angle(game.foot.close_view())

func _hit(point:Vector2)->int:
	var row:=floori((point.y-origin.y)/entry_height)
	if row<0 or row>=rows.size() or point.x<origin.x or point.x>origin.x+span:return -1
	return row

func _input(event:InputEvent)->void:
	if not visible:return
	get_viewport().set_input_as_handled()
	if event is InputEventKey and event.pressed:
		if event.echo and event.keycode not in [KEY_LEFT,KEY_RIGHT,KEY_UP,KEY_DOWN]:return
		match event.keycode:
			KEY_ESCAPE:back()
			KEY_UP,KEY_W:cursor=wrapi(cursor-1,0,rows.size())
			KEY_DOWN,KEY_S:cursor=wrapi(cursor+1,0,rows.size())
			KEY_LEFT,KEY_A:
				if mode=="settings":_choose(-1)
			KEY_RIGHT,KEY_D:
				if mode=="settings":_choose()
			KEY_ENTER,KEY_KP_ENTER,KEY_SPACE:_choose()
			KEY_F5:
				if mode=="home":
					cursor=1
					_choose()
			KEY_F9:
				if mode=="home":_show_page("load")
	elif event is InputEventMouseMotion:
		var index:=_hit(event.position)
		if index<0 or index==cursor:return
		cursor=index
	elif event is InputEventMouseButton and event.pressed:
		if event.button_index==MOUSE_BUTTON_RIGHT:
			back()
			return
		var index:=_hit(event.position)
		if index<0:return
		cursor=index
		if event.button_index==MOUSE_BUTTON_LEFT:
			_choose(-1 if event.position.x<origin.x+span-112 else 1)
		elif mode=="settings":
			if event.button_index==MOUSE_BUTTON_WHEEL_UP:_choose()
			elif event.button_index==MOUSE_BUTTON_WHEEL_DOWN:_choose(-1)
	screen.queue_redraw()

func _text(at:Vector2,line:String,px:int,tint:Color,width:=-1.,align:=HORIZONTAL_ALIGNMENT_LEFT)->void:
	screen.draw_string(screen.get_theme_default_font(),at,line,align,width,px,tint)

func _preview(data:Dictionary,photo:Texture2D,portrait:Texture2D=null)->void:
	# Area photographs come from the field guide. Clock, vehicle, armour
	# and money are read from the selected file, never the current game.
	var place:=Journey.saved_region(data)
	var sheet_width:=minf(632.,screen.size.x-span-2.*origin.x-96.)
	if sheet_width<420.:return
	var at:=Vector2(screen.size.x-origin.x-sheet_width,origin.y-54.)
	var height:=(sheet_width-20.)*.5625 if photo else 0.
	var sheet:=Rect2(at,Vector2(sheet_width,height+183.))
	screen.draw_rect(Rect2(sheet.position+Vector2(7,8),sheet.size),Color("#090d106a"))
	screen.draw_rect(sheet,Color("#10191bf4"))
	var image:=Rect2(at+Vector2(10,10),Vector2(sheet_width-20.,height))
	if photo:
		screen.draw_texture_rect(photo,image,false)
		screen.draw_rect(image,Color("#e2d5b976"),false,1.)
		if portrait:
			var corner:=image.end-Vector2(21.,17.)
			var paper:=Vector2(.36,.45)*image.size.y
			var card:=Rect2(corner-paper,paper)
			screen.draw_rect(Rect2(card.position+Vector2(3,5),card.size).grow(7),Color("#0d0e0fb0"))
			screen.draw_rect(card.grow(6),IVORY)
			screen.draw_texture_rect(portrait,card,false,Journey.Studio.PAPER)
	var x:=at.x+26.
	var base:=image.end.y
	var width:=sheet_width-52.
	var status:Dictionary=data.stats
	var minutes:=floori(status.time_of_day*60.)%1440
	var clock:="%02d:%02d    ·    %s"%[floori(minutes/60.),minutes%60,GameData.WEATHERS[int(status.weather_index)]]
	var vehicle:="红狼战车" if data.in_tank else ("邮运摩托" if data.get("bike",{}).get("riding",false) else "徒步")
	_text(Vector2(x,base+44),place.name,28,IVORY)
	_text(Vector2(x,base+43),place.side,17,GOLD,width,HORIZONTAL_ALIGNMENT_RIGHT)
	_text(Vector2(x,base+79),vehicle+"      /      "+clock,18,MUTED)
	screen.draw_line(Vector2(x,base+102),Vector2(x+width,base+102),Color("#d2c5a557"),1.)
	var index:=0
	for stat in [["生命",status.hero_hp],["装甲",status.tank_sp],["金币",status.gold]]:
		var start:=Vector2(x+index*width/3.,base+143.)
		_text(start,stat[0],17,GOLD)
		_text(start+Vector2(49,1),str(int(stat[1])),22,IVORY)
		index+=1

func _draw()->void:
	var size:=screen.size
	entry_height=minf(53.,(size.y*.757-142.)/rows.size())
	origin=Vector2(size.x*.064,size.y*.243)
	var top:=origin-Vector2(0,64)
	screen.draw_texture_rect(shade,Rect2(Vector2.ZERO,size),false)
	var heading:String={"home":"暂停","settings":"操作与画面","load":"读取行程","fresh":"重新出发","failed":"记录失败"}[mode]
	_text(top,heading,44,IVORY)
	_text(top-Vector2(0,73),"%s     /     %02d:%02d     /     %s"%[location,int(GameData.time_of_day),int(GameData.time_of_day*60.)%60,GameData.WEATHERS[GameData.weather_index]],17,GOLD)
	screen.draw_line(top+Vector2(0,34),top+Vector2(span,34),Color("#ddd4bd59"),1.)
	for i in rows.size():
		var option:Array=rows[i]
		var key:String=option[0]
		var label:String=option[1]
		var selected:=cursor==i
		var p:=origin+Vector2(0,i*entry_height+roundf((entry_height-53.)*.5))
		if selected:screen.draw_rect(Rect2(origin+Vector2(0,i*entry_height),Vector2(span,entry_height-5)),GOLD)
		if key=="resume" and not GameData.in_tank:label="继续探索"
		_text(p+Vector2(19,32),label,21,INK if selected else IVORY)
		var value:=""
		if mode!="settings":
			value=option[2]
			if GameData.pad.using:value="B" if value=="Esc" else ("" if value in ["F5","F9"] else value)
		elif key!="reset":
			match key:
				"view_drive":value="跟随视线" if prefs.values.view_drive else "沿车头"
				"direct_look":value="直接转动" if prefs.values.direct_look else "按住拖动"
				"detail":value=["性能","均衡","精细","极高"][prefs.values.detail]
				"follow","invert":value="开启" if prefs.values[key] else "关闭"
				"foot_fov","drive_fov":value="%d°"%prefs.values[key]
				_:value="%d %%"%prefs.values[key]
			if selected:
				_text(p+Vector2(span-163,31),"‹",25,INK)
				_text(p+Vector2(span-29,31),"›",25,INK)
		if mode=="settings":
			_text(p+Vector2(span-147,31),value,18,INK if selected else MUTED,112,HORIZONTAL_ALIGNMENT_CENTER)
		else:
			_text(p+Vector2(25,31),value,18,INK if selected else MUTED,span-49,HORIZONTAL_ALIGNMENT_RIGHT)
	if mode=="load" and rows[cursor][0]!="back":
		_preview(rows[cursor][3],rows[cursor][4],rows[cursor][5])
	var desc:=info
	if mode=="home" and desc.is_empty():
		desc="离开时自动记录。选「记录行程」可单独保存一份。" if GameData.pad.using else "离开时自动记录。F5 可以单独保存一份行程。"
		if cursor==1 and not manual.is_empty():desc="替换手动记录    "+manual.when
	if mode=="settings":
		desc=NOTES.get(rows[cursor][0],"")
		if rows[cursor][0]=="direct_look" and prefs.values.direct_look:
			desc="移动鼠标转镜，左键开火。按住右键，空手观察，持枪瞄准。"
		if GameData.pad.using:
			if rows[cursor][0]=="view_drive":desc="跟随视线时，左摇杆向前推，车头自动转向画面前方。"
			if rows[cursor][0]=="aim":desc="按住 LT 时，在常规灵敏度的基础上调整转速。"
			if rows[cursor][0]=="follow":desc="关闭后可随时环顾四周。按住 X 仍能主动回正视角。"
	_text(origin+Vector2(0,rows.size()*entry_height+42),desc,17,MUTED)
	var hint:="↑ ↓    选择         回车    确认         Esc    返回"
	if mode=="settings":hint="↑ ↓    选择         ← →   调整         Esc    保存并返回"
	if GameData.pad.using:
		hint="左摇杆  选择     A  确认     B  返回" if mode!="settings" else "方向键  选择和调整     B  保存并返回"
	_text(Vector2(origin.x,size.y-62),hint,17,IVORY)
