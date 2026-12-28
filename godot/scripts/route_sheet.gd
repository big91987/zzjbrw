extends Control

## The route sheet and the night clerk's register record the same July evening.
## The last punch belongs to the paper in the player's inventory.
var paper_texture:Texture2D=load("res://assets/textures/beige_wall_001/albedo.jpg")
const INK:=Color("#243938")
const BLUE:=Color("#294562")
const SEAL:=Color("#933723")
const STAMP:=Color("#9b442ed5")
const RULE:=Color("#475550af")
const GOLD:=Color("#ffdb90")
var elapsed:=.0
var punch:=false
var guest_book:=false

func _ready()->void:
	set_anchors_and_offsets_preset(PRESET_FULL_RECT)
	mouse_filter=Control.MOUSE_FILTER_IGNORE
	set_process(false)
	hide()

func read_register()->void:
	guest_book=true
	punch=false
	_unfold()

func read(bus)->void:
	guest_book=false
	punch=GameData.flags.get("last_bus",false) and not GameData.flags.has("ticket")
	if punch:
		GameData.flags.ticket=true
		bus.clip_ticket()
	_unfold()

func _unfold()->void:
	elapsed=0.
	show()
	set_process(true)
	queue_redraw()

func _process(dt:float)->void:
	elapsed+=dt
	queue_redraw()
	if not visible or elapsed>1.27:set_process(false)

func _type(x:float,y:float,copy:String,px:int,color:=INK)->void:
	draw_string(get_theme_default_font(),Vector2(x,y),copy,HORIZONTAL_ALIGNMENT_LEFT,-1,px,color)

func _stock(rect:Rect2,color:Color)->void:
	draw_rect(Rect2(rect.position+Vector2(8,13),rect.size),Color("#130e09aa"))
	draw_rect(rect,color)
	draw_texture_rect(paper_texture,rect,false,Color(1.,.969,.844,.436))
	var rng:=RandomNumberGenerator.new()
	rng.seed=237839
	for i in 127:
		var y:=rng.randf_range(1.,rect.size.y)
		var p:=rect.position+Vector2(rng.randf()*rect.size.x,y)
		draw_line(p,p+Vector2(minf(rect.end.x-p.x,rng.randf_range(5.,143.)),.02),Color("#7d6e440e"),1.)

func _log()->void:
	_stock(Rect2(0,0,754,491),Color("#eeddbc"))
	_type(39,56,"北 岸 客 运",23)
	_type(245,63,"行  车  路  单",36)
	_type(549,55,"Nº   008 371",22,SEAL)
	draw_line(Vector2(32,83),Vector2(722,83),INK,2.8)
	draw_line(Vector2(32,88),Vector2(722,88),INK,1.2)
	_type(41,127,"车号　027　　　　驾驶员　林川　　　　乘务员　何平",22)
	draw_rect(Rect2(34,147,682,145),RULE,false,2.)
	for x in [277,434,572]:
		draw_line(Vector2(x,148),Vector2(x,291),RULE,1.4)
	for i in 3:
		var line:Array=[["停靠站","到站","上车","下车"],["北岸家属区","16:42","37","—"],["灰港北口","18:16","—","37"]][i]
		for j in 4:
			_type([56,315,481,625][j],180+48*i,line[j],22,BLUE if i else INK)
		if i<2:draw_line(Vector2(34,195+i*48),Vector2(716,195+i*48),RULE,1.3)
	_type(38,338,"交班记事",19)
	_type(47,379,"按了三声喇叭，妈才从楼里出来。她非要买票。",22,BLUE)
	_type(47,416,"我让她坐我后头，替我看着那块松了的玻璃。",22,BLUE)
	_type(411,458,"林川",23,BLUE)
	# One long horizontal crease on the carbon copy.
	draw_line(Vector2(.0,244),Vector2(751,248),Color("#895e3d42"),2.)
	draw_line(Vector2(.0,247),Vector2(751,251),Color("#ffffff59"),2.)

func _month_pass()->void:
	_stock(Rect2(0,0,311,238),Color("#c7d6bb"))
	draw_rect(Rect2(11,13,289,213),INK,false,2.)
	_type(26,50,"通勤月票",25)
	_type(189,48,"第 027 号",16,SEAL)
	draw_line(Vector2(21,66),Vector2(290,66),INK,1.7)
	_type(26,97,"北岸　　往返　　灰港",20,BLUE)
	for i in 10:
		var p:=Vector2(51+52*(i%5),134+50*floorf(i/5.))
		draw_rect(Rect2(p-Vector2(26,25),Vector2(52,50)),RULE,false,1.)
		_type(p.x-11,p.y+6,"%02d"%(i+1),18)
		if i==9 and not GameData.flags.get("ticket",false):continue
		var d:=Vector2(6.*cos(i*6.21),8.*sin(i*2.85))
		var radius:=11.
		if i==9 and punch:radius*=smoothstep(.105,.135,elapsed)
		draw_circle(p+d,radius+1.,Color("#efdfb7"))
		draw_circle(p+d-Vector2(.5,.9),radius,Color("#231f1b"))

func _register()->void:
	# Open the volume at the same page and ticket visible under the lamp.
	draw_rect(Rect2(-29,-21,948,586),Color("#3e1916"))
	draw_rect(Rect2(-23,-15,936,574),Color("#8c583a"),false,2.)
	for left in [0,447]:
		for edge in [9,5,0]:
			draw_rect(Rect2(left+edge,edge,448,536),Color("#b39875"))
			draw_rect(Rect2(left+edge,edge,448,536),INK,false,1.)
		_stock(Rect2(left,0,447,535),Color("#f2e1bc"))
		for j in range(10):
			draw_line(Vector2(left+32,132+41*j),Vector2(left+414,132+41*j),Color("#45524773"),1.)
		draw_line(Vector2(left+31,89),Vector2(left+414,89),SEAL,2.)
		draw_line(Vector2(left+31,94),Vector2(left+414,94),SEAL,1.)
	for j in 28:
		var a:=1.-float(j)/28.
		draw_line(Vector2(446-j,0),Vector2(446-j,535),Color(.14,.08,.03,a*a*.34))
		draw_line(Vector2(447+j,0),Vector2(447+j,535),Color(.14,.08,.03,a*a*.43))
	_type(36,62,"海 景 饭 店",30)
	_type(306,64,"七 月 六 日",18,SEAL)
	_type(480,62,"夜 班 交 接 簿",28)
	_type(738,64,"第  07  页",18,SEAL)
	_type(38,125,"18:29     北岸来车　027",21,SEAL)
	_type(38,166,"下车三十七人。毯子不够，",22,BLUE)
	_type(38,207,"把三楼空房的被子都抱下来。",22,BLUE)
	_type(38,289,"19:10     厨房多留一份面。",21,SEAL)
	_type(38,330,"林师傅还在北口，拿胶布粘",22,BLUE)
	_type(38,371,"那块玻璃。他妈坐在门边等。",22,BLUE)
	_type(38,453,"谁换班谁记得给她倒热水。",22,BLUE)
	_type(481,125,"22:40     何平来还车钥匙。",21,SEAL)
	_type(481,166,"三楼靠海那间能看见车。",22,BLUE)
	_type(481,207,"望远镜借给老太太了，明早收。",22,BLUE)
	_type(481,289,"23:15     林师傅回来了。",21,SEAL)
	_type(481,330,"面坨了，娘俩还是分着吃了。",22,BLUE)
	_type(481,371,"老太太说，欠的那碗先记着。",22,BLUE)
	_type(682,458,"夜班　桂枝",23,BLUE)
	draw_line(Vector2(867,0),Vector2(867,514),Color("#862719"),10.)
	draw_line(Vector2(870,0),Vector2(870,514),Color("#bc6335"),2.)

func _draw()->void:
	var lift:=smoothstep(.0,.357,elapsed)
	var k:=minf(size.x/1182.,size.y/753.)
	var center:=size*.5
	var offset:=center-k*Vector2(456,275-36.*(1.-lift))
	draw_rect(Rect2(Vector2.ZERO,size),Color(.041,.064,.077,.719*lift))
	draw_set_transform(offset,-.024,Vector2.ONE*k)
	if guest_book:_register()
	else:_driver_copy(offset,k,lift)
	draw_set_transform(Vector2.ZERO)
	var caption:="收好路单" if not punch else "月票的最后一格，终于有了剪口。"
	if guest_book:caption="海景饭店　·　夜班交接簿"
	draw_string(get_theme_default_font(),Vector2(0,size.y-72.*k),caption,HORIZONTAL_ALIGNMENT_CENTER,size.x,roundi(22*k),GOLD)
	draw_string(get_theme_default_font(),Vector2(0,size.y-36.*k),"B   放回原处" if GameData.pad.using else "E   放回原处",HORIZONTAL_ALIGNMENT_CENTER,size.x,roundi(18*k),Color.WHITE)

func _driver_copy(offset:Vector2,k:float,lift:float)->void:
	_log()
	draw_set_transform(offset+k*Vector2(633,288),-.154,Vector2.ONE*k)
	draw_arc(Vector2.ZERO,63.,0.,TAU,80,STAMP,4.,true)
	draw_arc(Vector2.ZERO,58.,0.,TAU,80,STAMP,1.7,true)
	draw_line(Vector2(-48,-23),Vector2(48,-23),STAMP,2.)
	draw_line(Vector2(-48,19),Vector2(48,19),STAMP,2.)
	_type(-42,7,"全员到站",21,STAMP)
	_type(-24,42,"灰港",20,STAMP)
	if GameData.flags.has("last_bus"):
		var rise:=smoothstep(.21,.513,elapsed) if punch else lift
		draw_set_transform(offset+k*Vector2(563,339+66.*(1.-rise)),.084,Vector2.ONE*k)
		_month_pass()
