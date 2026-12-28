extends Control

## A short conversation at a shop counter or the guild notice board. A
## single input event can pay for one item only, even with key repeat on.
signal closed
signal picked(id:String)
var wrappers:Texture2D=load("res://assets/print/wrapper.png")
var posters:Texture2D=load("res://assets/print/print.png")
var mane_photo:Texture2D=load("res://assets/guide/mane.jpg")
var digits:Font=load("res://assets/fonts/BarlowSemiCondensed-SemiBold.ttf")
const GLINT:=Color("#ffca6b")
const PAPER:=Color("#f7f0e1")
const CLOUD:=Color("#c3cdc9")
const RUST:=Color("#fba17a")
const INK:=Color("#121b1b")
const RULE:=Color("#eff0d03c")
const WIDTH:=624.
const EXIT:=Rect2(24,566,152,59)
const TITLES:={"bounty":"猎人公会","radio":"东线水务局"}
const NOTES:={
	"shop_item":["拉多镇    /    杂货铺","胶囊带着走。装甲片重，回车上再拆封。"],
	"souk":["波布镇    /    集市","这批药是昨夜到的，没在沙子里晒过。"],
	"inn":["拉多镇    /    柜台","楼上靠窗那间空着。车钥匙留下，天亮前给你修好。"],
	"bounty":["拉多镇    /    通缉令","选一张通缉令，把地点标在地图上。"],
	"radio":["山口哨所    /    值班录音","第四盘磁带     ·     下行车道"]}
var face:=FontVariation.new()
var fade:=GradientTexture2D.new()
var action:=""
var title:=""
var rows:Array[String]=[]
var index:=0
var hover:=-1
var pressed:=-1
var feedback:=""

func _ready()->void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	face.base_font=get_theme_default_font()
	face.variation_embolden=.447
	fade.width=256
	fade.height=4
	fade.gradient=Gradient.new()
	fade.gradient.colors=PackedColorArray([Color("#11161900"),Color("#060909e8")])
	resized.connect(queue_redraw)
	hide()

func open(item:Dictionary)->void:
	action=item.action
	title=TITLES.get(action,item.label)
	feedback=""
	hover=-1
	pressed=-1
	index=0
	rows.clear()
	match action:
		"bounty":
			rows.assign(["cannon","shark","mane"])
			for i in rows.size():
				if not GameData.flags.has("boss_"+rows[i]):
					index=i
					break
		"radio":pass
		_:rows.assign(GameData.OFFERS[action].keys())
	show()
	queue_redraw()

func origin()->Vector2:
	return Vector2(size.x*.746-WIDTH*.5,size.y*.5-326.).round()

func rect(i:int)->Rect2:
	if action=="bounty":return Rect2(36,191+i*124,WIDTH-72,112)
	return Rect2(36,208+i*153,WIDTH-72,135)

func _zone(p:Vector2)->int:
	if EXIT.has_point(p):return rows.size()
	for i in rows.size():
		if rect(i).has_point(p):return i
	return -1

func _select(i:int)->void:
	if rows.is_empty():return
	index=posmod(i,rows.size())
	feedback=""
	queue_redraw()

func _choose()->void:
	if rows.is_empty():
		closed.emit()
		return
	var id:=rows[index]
	if action=="bounty":
		picked.emit(id)
		return
	var cost:int=GameData.OFFERS[action][id]
	if not GameData.pay_at_counter(action,id):
		feedback="还差 %d G"%(cost-GameData.gold)
	elif id=="night":
		picked.emit(id)
	else:
		SoundEngine.play_sfx("click")
		feedback="已购入   "+("回复胶囊" if id=="capsule" else "装甲包")+"   × 1"
	queue_redraw()

func _input(event:InputEvent)->void:
	if not visible or not event is InputEventKey:return
	get_viewport().set_input_as_handled()
	if not event.pressed or event.echo:return
	match event.keycode:
		KEY_ESCAPE,KEY_F1,KEY_TAB:closed.emit()
		KEY_W,KEY_UP:_select(index-1)
		KEY_S,KEY_DOWN:_select(index+1)
		KEY_ENTER,KEY_KP_ENTER,KEY_SPACE:_choose()

func _gui_input(event:InputEvent)->void:
	if not visible or not event is InputEventMouse:return
	var hit:=_zone(event.position-origin())
	if hover!=hit:
		hover=hit
		if hit>=0 and hit<rows.size():_select(hit)
		mouse_default_cursor_shape=CURSOR_POINTING_HAND if hover>=0 else CURSOR_ARROW
		queue_redraw()
	if event is InputEventMouseButton:
		if event.pressed:
			match event.button_index:
				MOUSE_BUTTON_LEFT:pressed=hit
				MOUSE_BUTTON_WHEEL_UP:_select(index-1)
				MOUSE_BUTTON_WHEEL_DOWN:_select(index+1)
		elif event.button_index==MOUSE_BUTTON_LEFT:
			if hit>=0 and pressed==hit:
				if hit==rows.size():closed.emit()
				else:
					index=hit
					_choose()
			pressed=-1

func _text(x:float,y:float,s:String,px:int,tint:=PAPER,w:=-1.,font:Font=ThemeDB.fallback_font)->void:
	draw_string(font,Vector2(x,y),s,HORIZONTAL_ALIGNMENT_RIGHT if w>=0 else HORIZONTAL_ALIGNMENT_LEFT,w,px,tint)

func _card(i:int)->void:
	var area:=rect(i)
	var sel:=i==index
	draw_rect(area,Color("#ffd073") if sel else Color("#e5ebdf14"))
	var ink:=INK if sel else PAPER
	var note:=Color("#503e22") if sel else CLOUD
	var p:=area.position
	var key:=rows[i]
	var label:=""
	var cost:=""
	var detail:=""
	var count:=""
	var atlas:=wrappers
	var slot:=13
	match key:
		"shark","cannon","mane":
			var cfg:Dictionary=GameData.ENEMIES[key]
			var solved:bool=GameData.flags.get("boss_"+key,false)
			label=cfg.name.trim_prefix("赏金首 · ")
			match key:
				"shark":detail="红沙盐滩    /    绕开迎面扑来的沙脊"
				"cannon":detail="东山口    /    留意雷达的警报声"
				"mane":detail="灰谷东站以北    /    旧粮仓"
			cost="%d G"%cfg.gold
			count="已结案，赏金已付" if solved else "标记路线    →"
			atlas=posters
			slot=1 if key=="shark" else 0
			if key=="mane" and not solved:
				if GameData.flags.has("breach"):count="瞄准车尾两只带黄箍的油箱"
				elif GameData.flags.has("boss_shark"):count="用铁头弹轰开粮仓铁门"
				else:count="运弹车被沙鲨吞了，先去找铁头弹"
		"night":
			label="住到早上七点"
			detail="恢复生命和装甲，补足全部弹药"
			count="一晚    /    含整备费"
			atlas=posters
			slot=9
		"capsule":
			label="回复胶囊"
			detail="恢复 80 点生命     /     徒步时按 ↓" if GameData.pad.using else "恢复 80 点生命     /     按 3 使用"
			count="已携带    %d"%GameData.capsules
		"armor":
			label="装甲包"
			detail="修补 250 点装甲    /    上车后按 ↓" if GameData.pad.using else "修补 250 点装甲    /    上车后按 4"
			count="已携带    %d"%GameData.armor_packs
			slot=15
	if cost.is_empty():cost="%d G"%GameData.OFFERS[action][key]
	var cell:=atlas.get_size()*.25
	var source:=Rect2((Vector2(slot%4,floori(slot*.25))+Vector2.ONE*.021)*cell,cell*.958)
	var compact:=action=="bounty"
	var margin:=11. if compact else 13.
	var portrait:=Rect2(p+Vector2.ONE*margin,Vector2.ONE*(area.size.y-2.*margin))
	if key=="mane":draw_texture_rect(mane_photo,portrait,false)
	else:draw_texture_rect_region(atlas,portrait,source)
	var x:=portrait.end.x+21.
	var baseline:=p.y+(34. if compact else 40.)
	_text(x,baseline,label,24,ink,-1,face)
	_text(434,baseline,cost,25,ink,133,digits)
	_text(x,p.y+(66. if compact else 78.),detail,18,note)
	_text(x,p.y+(94. if compact else 111.),count,17,note)

func _draw()->void:
	draw_texture_rect(fade,Rect2(size.x*.33,0,size.x*.67,size.y),false)
	draw_set_transform(origin())
	draw_rect(Rect2(0,0,WIDTH,641),Color("#101a1ae9"))
	draw_rect(Rect2(36,31,4,19),GLINT)
	_text(52,48,NOTES[action][0],17,GLINT)
	_text(35,109,title,35,PAPER,-1,face)
	if action not in ["bounty","radio"]:
		_text(360,105,"%d G"%GameData.gold,31,GLINT,223,digits)
	draw_line(Vector2(36,131),Vector2(588,131),RULE)
	_text(36,172,NOTES[action][1],19,CLOUD)
	for i in rows.size():_card(i)
	if action=="radio":
		for i in 93:
			var h:float=5.+38.*absf(sin(.83*i)*sin(.143*i))*sin(PI*i/93.)
			draw_line(Vector2(36+i*6,267-h),Vector2(36+i*6,267+h),GLINT,2.)
		_text(35,372,"……第六次呼叫波布。最后一辆运水车进弯了，",22)
		_text(35,408,"先放他们过去。",22)
		_text(35,478,"别接备用电！那门炮还在认战前的通行码。",22)
		_text(35,539,"［录音结束，卷轴空转。］",18,CLOUD)
	if feedback:
		_text(36,550,feedback,19,RUST if feedback.begins_with("还差") else GLINT)
	draw_line(Vector2(36,566),Vector2(588,566),RULE)
	var back:=GLINT if hover==rows.size() else PAPER
	_text(36,612,"B" if GameData.pad.using else "ESC",20,back,-1,digits)
	_text(79,612,"返回",18,back)
	var confirm:="标记" if action=="bounty" else ("入住" if action=="inn" else "购买")
	if rows.size()>1:_text(240,612,"↑ ↓     选择" if GameData.pad.using else "W / S     选择",17,CLOUD)
	if rows:_text(368,612,("A     " if GameData.pad.using else "Enter     ")+confirm,18,GLINT,218)
