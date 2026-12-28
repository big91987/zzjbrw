extends Control

## One live atlas for the receiver, three mechanical dials and four displays.
## The UV islands on the model leave a six-pixel gutter around every cell.
const IVORY:=Color("#fff2c2")
const GREEN:=Color("#abf7c0")
const FAINT:=Color("#71a589")
const AMBER:=Color("#ffbd62")
const RED:=Color("#ff6144")
const DECK:=Color("#101e1c")
const PIVOT:=Vector2(120,120)
const Instruments:=preload("res://scripts/instruments.gd")
var gauges:Instruments

func _cell(id:int,aspect:=1.)->void:
	draw_set_transform(Vector2(id%4*240,0 if id<4 else 240),.0,Vector2(1.,aspect))

func _type(p:Vector2,s:String,px:int,ink:Color=IVORY,chinese:=false,limit:=221.)->void:
	var font:Font=gauges.face if chinese else gauges.digits
	var measure:=font.get_string_size(s,HORIZONTAL_ALIGNMENT_LEFT,-1,px)
	if measure.x>limit:
		px=floori(px*limit/measure.x)
		measure=font.get_string_size(s,HORIZONTAL_ALIGNMENT_LEFT,-1,px)
	var offset:=Vector2(-measure.x,font.get_ascent(px)-font.get_descent(px))*.5
	draw_string(font,p+offset,s,HORIZONTAL_ALIGNMENT_LEFT,-1,px,ink)

func _scale(id:int,end:int,divisions:int,unit:String)->void:
	_cell(id)
	draw_circle(PIVOT,116,Color("#171d1c"))
	var hot:=.825 if id==2 else .133
	if id!=1:
		var start:=-132.+264.*hot if id==2 else -132.
		var stop:=132. if id==2 else -132.+264.*hot
		draw_arc(PIVOT,100.,deg_to_rad(start-90.),deg_to_rad(stop-90.),37,RED,8.,true)
	for i in divisions*5+1:
		var f:=float(i)/(divisions*5.)
		var d:=Vector2.UP.rotated(deg_to_rad(264.*f-132.))
		var major:=i%5==0
		var ink:=RED if (id==2 and f>=hot) or (id==3 and f<hot) else IVORY
		draw_line(PIVOT+d*99.,PIVOT+d*(81. if major else 91.),ink,3.31 if major else 1.61,true)
		if major:_type(PIVOT+d*66.,str(roundi(f*end)),23 if id!=3 else 22,ink)
	_type(PIVOT+Vector2(0,38),unit,18,IVORY)
	var tank:=gauges.tank
	if id==1:
		var gear:="N" if absf(tank.speed)<.261 else ("R" if tank.speed<.0 else str(tank.gear))
		_type(PIVOT+Vector2(0,71),gear,30,AMBER)
	elif id==2:
		_type(PIVOT+Vector2(0,65),"×100",18,FAINT)
	else:
		_type(PIVOT+Vector2(0,67),"%" if not tank.boost_locked else "!",26,RED if tank.boost_locked else GREEN)

func _health(y:float,id:String,value:int,cap:int)->void:
	var fill:=float(value)/cap
	var color:=RED if fill<.236 else (AMBER if fill<.482 else GREEN)
	_type(Vector2(44,y),id,28,FAINT)
	_type(Vector2(154,y-2),"%03d"%value,42,color)
	for i in 19:
		var count:=clampf(fill*19.-i,.0,1.)
		var box:=Rect2(20.+i*10.67,y+22.,8.73,6.84)
		draw_rect(box,Color("#243c34"))
		box.size.x*=count
		draw_rect(box,color)

func _gun()->void:
	var tank:=gauges.tank
	var weapon:=GameData.get_gun()
	var rounds:=1 if tank.iron_loaded else GameData.gun_ammo
	var cap:int=1 if tank.iron_loaded else weapon.ammo
	var ink:=RED if not rounds or tank.barrel_blocked else (AMBER if tank.cd_main>.0 else GREEN)
	_cell(5,1.75)
	_type(Vector2(120,31),"炮口受阻" if tank.barrel_blocked else ("铁头弹" if tank.iron_loaded else weapon.name),27,ink,true,213.)
	_type(Vector2(91,80),"%02d"%rounds,59,ink)
	_type(Vector2(161,87),"/  %02d"%cap,30,FAINT)
	draw_rect(Rect2(16,114,208,8),Color("#293b33"))
	draw_rect(Rect2(16,114,208.*clampf(1.-tank.cd_main/weapon.cd,.0,1.),8),ink)
	_cell(7,6.41176)
	var lb:="LB" if GameData.pad.using else "R"
	var rb:="RB" if GameData.pad.using else "Q"
	_type(Vector2(58,18),rb+"  MG",22,FAINT)
	var round_ink:=RED if GameData.se_ammo==0 else (AMBER if tank.cd_se>.0 else IVORY)
	_type(Vector2(167,18),lb+"   SE   %02d"%GameData.se_ammo,22,round_ink)

func _draw()->void:
	if not gauges:return
	draw_rect(Rect2(0,0,960,480),DECK)
	_scale(1,120,6,"km/h")
	_scale(2,40,8,"RPM")
	_scale(3,100,4,"BOOST")
	_cell(4,1.784615)
	_health(32.,"SP",GameData.tank_sp,GameData.tank_msp)
	_health(94.,"HP",GameData.hero_hp,GameData.hero_mhp)
	_gun()
	_cell(6,4.28125)
	var minutes:=floori(GameData.time_of_day*60.)
	_type(Vector2(66,28),"%02d:%02d"%[floori(minutes/60.),minutes%60],39,AMBER)
	var label:String=GameData.WEATHERS[GameData.weather_index]
	if GameData.weather_index<2 and gauges.tank.world.night>.452:label="晴夜"
	_type(Vector2(175,28),label,26,IVORY,true,101.)
