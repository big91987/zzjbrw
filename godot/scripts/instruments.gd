extends Control

## A north-up chart stays aligned to the street even when the driver looks
## behind. Only the marker and view ray rotate independently of each other.
var digits:Font=load("res://assets/fonts/BarlowSemiCondensed-SemiBold.ttf")
const FieldMap:=preload("res://scripts/field_map.gd")
const Mine:=preload("res://scripts/mine.gd")
const WHITE:=Color("#fff8e5")
const SOFT:=Color("#e3ded0")
const AMBER:=Color("#ffca66")
const RED:=Color("#ff7157")
const BLUE:=Color("#91e7da")
const INK:=Color("#0e1819d8")
const RADIUS:=80.
const CENTER:=Vector2(117.,-114.)
var face:=FontVariation.new()
var tank:TankController
var foot:FootController
var combat:CombatSystem
var field:FieldMap
var screen:=ShaderMaterial.new()
var aboard:=false
var smoke:=GradientTexture2D.new()
var here:=Vector2.ZERO
var range_m:=48.
var below:=false
var echo_hp:=.0
var echo_sp:=.0

var show_weapon_key:=false

func setup(w:WorldBuilder,atlas:FieldMap,t:TankController,f:FootController,c:CombatSystem)->void:
	tank=t
	foot=f
	combat=c
	field=atlas
	echo_hp=GameData.hero_hp
	echo_sp=GameData.tank_sp
	face.base_font=get_theme_default_font()
	face.variation_embolden=.43
	mouse_filter=MOUSE_FILTER_IGNORE
	set_anchors_and_offsets_preset(PRESET_FULL_RECT)
	smoke.gradient=Gradient.new()
	smoke.gradient.colors=PackedColorArray([Color("#070b0eca"),Color("#0b11125a"),Color("#0b111200")])
	smoke.gradient.offsets=PackedFloat32Array([.0,.54,1.])
	smoke.width=144
	smoke.height=74
	smoke.fill=GradientTexture2D.FILL_RADIAL
	smoke.fill_from=Vector2(.5,.5)
	smoke.fill_to=Vector2(.998,.5)
	var map:=TextureRect.new()
	map.texture=atlas.terrain
	map.texture_repeat=CanvasItem.TEXTURE_REPEAT_DISABLED
	map.expand_mode=TextureRect.EXPAND_IGNORE_SIZE
	map.mouse_filter=MOUSE_FILTER_IGNORE
	map.show_behind_parent=true
	map.material=screen
	add_child(map)
	map.set_anchors_preset(PRESET_BOTTOM_LEFT)
	map.offset_left=CENTER.x-RADIUS
	map.offset_right=CENTER.x+RADIUS
	map.offset_top=CENTER.y-RADIUS
	map.offset_bottom=CENTER.y+RADIUS
	screen.shader=preload("res://shaders/dial_map.gdshader")
	w.wall_plan.generate_mipmaps()
	w.mine_plan.generate_mipmaps()
	screen.set_shader_parameter("walls",ImageTexture.create_from_image(w.wall_plan))
	screen.set_shader_parameter("tunnels",ImageTexture.create_from_image(w.mine_plan))
	screen.set_shader_parameter("tunnel_center",Mine.PLAN_CENTER)
	screen.set_shader_parameter("tunnel_span",Mine.PLAN_SIZE)
	screen.set_shader_parameter("world_size",GameData.WORLD_SIZE)
	w.wall_plan=null
	w.mine_plan=null
	refresh(.0)

func refresh(dt:float)->void:
	var p:=tank.position if GameData.in_tank else foot.position
	here=Vector2(p.x,p.z)
	below=Mine.underground(p)
	var v:=absf(tank.speed if GameData.in_tank else foot.bike.speed)
	var riding:=GameData.in_tank or foot.bike.occupied
	show_weapon_key=not GameData.pad.using or GameData.pad.y_for_weapon()
	var meters:=lerpf(48.,111.,smoothstep(3.,29.,v)) if riding else (21. if below else 32.)
	range_m=lerpf(range_m,meters,1.-exp(-dt*2.35))
	screen.set_shader_parameter("origin",here)
	screen.set_shader_parameter("extent",range_m*2.)
	screen.set_shader_parameter("underground",below)
	# A short trailing segment makes a hit readable in a moving vehicle.
	echo_hp=maxf(GameData.hero_hp,echo_hp-dt*GameData.hero_mhp*.306)
	echo_sp=maxf(GameData.tank_sp,echo_sp-dt*GameData.tank_msp*.306)
	queue_redraw()

func _text(at:Vector2,label:String,px:int,col:=WHITE,align:=HORIZONTAL_ALIGNMENT_LEFT,font:Font=digits)->void:
	var p:=at
	if align!=HORIZONTAL_ALIGNMENT_LEFT:
		var width:=font.get_string_size(label,HORIZONTAL_ALIGNMENT_LEFT,-1,px).x
		p.x-=width*(.5 if align==HORIZONTAL_ALIGNMENT_CENTER else 1.)
	p=p.round()
	draw_string_outline(font,p+Vector2(0,1),label,HORIZONTAL_ALIGNMENT_LEFT,-1,px,3,Color("#05090ac4",col.a*.71))
	draw_string(font,p,label,HORIZONTAL_ALIGNMENT_LEFT,-1,px,col)

func _caption(at:Vector2,label:String,px:int,col:=WHITE,align:=HORIZONTAL_ALIGNMENT_LEFT)->void:
	_text(at,label,px,col,align,face)

func _key(at:Vector2,label:String,wide:=21.,active:=true)->void:
	if GameData.pad.using:
		var keys:={"N":"View","F1":"↑","Q":"RB","Z":"Y","R":"LB" if GameData.in_tank else "RB",
			"3":"" if GameData.in_tank else "↓","4":"↓" if GameData.in_tank else ""}
		label=keys.get(label,label)
		if label.is_empty():return
		if label=="View":wide=36.
	var rect:=Rect2(at-Vector2(wide*.5,10.),Vector2(wide,20.))
	draw_rect(rect,INK)
	draw_rect(rect,Color(WHITE,.72 if active else .35),false,1.)
	_text(at+Vector2(0,5.5),label,15,WHITE if active else Color(SOFT,.6),HORIZONTAL_ALIGNMENT_CENTER,face if label in ["↑","↓","右键"] else digits)

func _wash(center:Vector2,width:float,height:float,strength:=.79)->void:
	var span:=Vector2(width,height)
	draw_texture_rect(smoke,Rect2(center-span,span*2),false,Color(Color.WHITE,strength))

func _weather(p:Vector2)->void:
	var weather:=GameData.weather_index
	var night:=field.world.night>.452
	if weather==4:
		for i in 3:
			draw_circle(p+Vector2((i-1)*6,-3 if i!=1 else -7),5.,SOFT,true,-1,true)
			var q:=p+Vector2(i*7-7,4)
			draw_line(q,q+Vector2(-3,6),BLUE,2.05,true)
	elif weather==2 or weather==3:
		for i in 4:
			var q:=p+Vector2(-11 if i%2==0 else -7,i*5-7.5)
			draw_line(q,q+Vector2(18.-float(i==3)*6,0),AMBER if weather==3 else WHITE,2.14,true)
	elif night:
		var arc:=PackedVector2Array()
		var offset:=Vector2(6,-4)
		var angle:=offset.angle()
		var half:=acos(offset.length()/20.84)
		for i in 25:arc.append(p+Vector2.from_angle(angle+half+(TAU-half*2.)*i/24.)*10.42)
		for i in range(1,17):arc.append(p+offset+Vector2.from_angle(angle-PI+half*(1.-2.*i/17.))*10.42)
		draw_colored_polygon(arc,WHITE)
		draw_circle(p+Vector2(6,-6),1.91,AMBER)
	else:
		draw_arc(p,5.61,.0,TAU,24,AMBER,2.24,true)
		for i in 8:
			var v:=Vector2.from_angle(i*PI*.25)
			draw_line(p+v*9.,p+v*12.7,AMBER,2.07,true)

func _clock()->void:
	_wash(Vector2(88,37),288.,96.)
	_wash(Vector2(size.x*.5,21),327.,66.,.56)
	var m:=floori(GameData.time_of_day*60.)
	_text(Vector2(36,56),"%02d:%02d"%[floori(m/60.),m%60],37)
	draw_line(Vector2(126,33),Vector2(126,56),Color(WHITE,.56),1.6)
	_weather(Vector2(152,44))
	var status:String=GameData.WEATHERS[GameData.weather_index]
	if GameData.weather_index<2 and field.world.night>.452:status="晴夜"
	_caption(Vector2(175,51),status,17)
	_caption(Vector2(37,83),"红狼",16,SOFT)
	_text(Vector2(78,83),"LV %02d"%GameData.hero_lv,18,AMBER)
	draw_line(Vector2(126,69),Vector2(126,83),Color(WHITE,.48),1.6)
	var amount:="%d G"%GameData.gold
	_text(Vector2(143,83),amount,19,AMBER)
	var x:=159.+digits.get_string_size(amount,HORIZONTAL_ALIGNMENT_LEFT,-1,19).x
	_caption(Vector2(x,83),"击破",14,SOFT)
	_text(Vector2(x+36,83),str(GameData.kills),18)

# Clip to a disk before drawing. Clamping both endpoints draws false routes
# along the rim for roads that are entirely behind the character.
func _road(p:Vector2,path:PackedVector2Array,guidance:=false)->void:
	for i in range(1,path.size()):
		var a:=(path[i-1]-here)*(RADIUS/range_m)
		var d:=(path[i]-path[i-1])*(RADIUS/range_m)
		var span:=d.length()
		if span<.001:continue
		d/=span
		var mid:=-a.dot(d)
		var inner:=RADIUS-2.5
		var sq:=inner*inner-(a+d*mid).length_squared()
		if sq<=0.:continue
		var half:=sqrt(sq)
		var start:=maxf(0.,mid-half)
		var end:=minf(span,mid+half)
		if start>=end:continue
		var u:=p+a+d*start
		var v:=p+a+d*end
		if guidance and field.goal.get("id")=="pin":
			draw_dashed_line(u,v,INK,4.74,6.,true,true)
			draw_dashed_line(u,v,AMBER,2.62,6.,true,true)
		elif guidance:
			draw_line(u,v,Color("#593119"),4.74,true)
			draw_line(u,v,AMBER,2.62,true)
		else:
			var thickness:=clampf(4.668*RADIUS/range_m,2.,10.)
			draw_line(u,v,Color("#1a2222a8"),thickness+1.4,true)
			draw_line(u,v,Color("#d8cead7c"),thickness,true)

func _marker(p:Vector2,at:Vector2,front:=false)->void:
	var v:=(at-here)*(RADIUS/range_m)
	if v.length()>RADIUS-5. or v.length()<8.:return
	var q:=p+v
	draw_circle(q,5.7,INK,true,-1.,true)
	if front:
		draw_rect(Rect2(q-Vector2.ONE*3.,Vector2.ONE*6),BLUE)
		draw_line(q,q+Vector2(0,-5),BLUE,1.83)
	else:
		draw_line(q-Vector2(3,0),q+Vector2(3,0),BLUE,1.8,true)
		for dir in [-1.,1.]:draw_arc(q+Vector2(dir*3,0),1.99,.0,TAU,9,BLUE,1.42,true)

func _chart()->void:
	var p:=Vector2(0.,size.y)+CENTER
	draw_arc(p,RADIUS+1.,0.,TAU,112,INK,4.,true)
	draw_arc(p,RADIUS+1.,0.,TAU,112,Color(WHITE,.63),1.17,true)
	for i in 24:
		var d:=Vector2.UP.rotated(TAU*i/24.)
		draw_line(p+d*79.,p+d*(73. if i%6==0 else 76.),Color(WHITE,.67),1.63,true)
	_text(p+Vector2(0,-89),"N",16,WHITE,HORIZONTAL_ALIGNMENT_CENTER)
	draw_colored_polygon(PackedVector2Array([p+Vector2(0,-72),p+Vector2(4,-80),p+Vector2(-4,-80)]),AMBER)
	var yaw:=tank.yaw if GameData.in_tank else (foot.bike.rotation.y if foot.bike.occupied else foot.yaw)
	var lens:=tank.camera.heading() if GameData.in_tank else foot.camera.heading()
	var angle:=-lens-PI*.5
	var cone:=PackedVector2Array([p])
	for i in 13:cone.append(p+Vector2.from_angle(angle-.514+i*.0857)*71.)
	draw_colored_polygon(cone,Color(BLUE,.189))
	if below:
		var back:=Vector2(Mine.ORIGIN.x,Mine.ORIGIN.z)
		_pin(p,back)
	else:
		for road in GameData.roads:_road(p,road)
		if GameData.flags.has("soundings") and here.x< -178.:
			var channel:=field.world.soundings
			for j in channel.floats.size():
				var buoy:=channel.floats[j].global_position
				var off:=(Vector2(buoy.x,buoy.z)-here)*(RADIUS/range_m)
				if off.length()>RADIUS-6.:continue
				draw_circle(p+off,3.64,INK,true,-1,true)
				draw_circle(p+off,2.56,Color("#ef5938"),true,-1,true)
				if channel.lights[j%3].emission_energy_multiplier>3.:
					draw_circle(p+off,5.3,WHITE,false,1.4,true)
		for item in field.world.interactables:
			if not item.has("building"):continue
			var door:Vector3=item.building.to_global(Vector3(0,0,item.door+.74))
			var v:=(Vector2(door.x,door.z)-here)*(RADIUS/range_m)
			if v.length()<RADIUS-7.:
				draw_circle(p+v,2.98,INK,true,-1,true)
				draw_circle(p+v,1.73,WHITE,true,-1,true)
		if not field.goal.is_empty():
			_road(p,field.route,true)
			_pin(p,field.waypoint(here))
		if not GameData.in_tank:_marker(p,Vector2(tank.position.x,tank.position.z),true)
		if not foot.bike.occupied:_marker(p,Vector2(foot.bike.position.x,foot.bike.position.z))
		for e in combat.enemies:
			if not e.alive or (e.kind=="shark" and not e.node.model.visible) or e.kind=="mane" and not GameData.flags.has("breach"):continue
			var at:Vector3=e.node.position
			var v:=(Vector2(at.x,at.z)-here)*(RADIUS/range_m)
			if v.length()>RADIUS-6.:continue
			var r:=4.45 if e.cfg.boss else 3.52
			draw_circle(p+v,r+1.43,INK,true,-1,true)
			draw_circle(p+v,r,RED,true,-1,true)
	var fwd:=Vector2.UP.rotated(-yaw)
	var side:=fwd.orthogonal()
	var arrow:=PackedVector2Array([p+fwd*10.28,p-fwd*6.+side*6.2,p-fwd*3.2,p-fwd*6.-side*6.2])
	draw_colored_polygon(arrow,BLUE)
	arrow.append(arrow[0])
	draw_polyline(arrow,INK,1.5,true)
	draw_arc(p,67.,angle-.48,angle+.48,16,BLUE,2.,true)

func _pin(p:Vector2,pos:Vector2)->void:
	var v:=(pos-here)*(RADIUS/range_m)
	var q:=p+v.limit_length(RADIUS-6.)
	var diamond:=PackedVector2Array([q+Vector2(0,-7),q+Vector2(5,0),q+Vector2(0,7),q+Vector2(-5,0)])
	draw_colored_polygon(diamond,AMBER)
	diamond.append(diamond[0])
	draw_polyline(diamond,INK,1.39,true)

func _meter(at:Vector2,health:bool)->void:
	var count:=GameData.hero_hp if health else GameData.tank_sp
	var capacity:=GameData.hero_mhp if health else GameData.tank_msp
	var ratio:=float(count)/capacity
	var after:=(echo_hp if health else echo_sp)/capacity
	var ink:=RED if health else WHITE
	var p:=at+Vector2(9,-7)
	if health:
		draw_rect(Rect2(p-Vector2(3.25,8.8),Vector2(6.5,17.6)),ink)
		draw_rect(Rect2(p-Vector2(8.8,3.25),Vector2(17.6,6.5)),ink)
	else:
		var path:=PackedVector2Array()
		for q in [Vector2(-8,-6),Vector2(0,-9),Vector2(8,-6),Vector2(7,3),Vector2(0,10),Vector2(-7,3)]:
			path.append(p+q)
		draw_colored_polygon(path,ink)
		draw_line(p-Vector2(0,5),p+Vector2(0,5),INK,1.67)
	_text(at+Vector2(73,1),str(count),27,ink if ratio>.23 else AMBER,HORIZONTAL_ALIGNMENT_RIGHT)
	var start:=at+Vector2(84,-12)
	draw_rect(Rect2(start-Vector2.ONE*1.5,Vector2(166,13)),INK)
	draw_rect(Rect2(start,Vector2(163,10)),Color("#d4e3e434"))
	draw_rect(Rect2(start,Vector2(163.*after,10)),AMBER)
	if ratio>0.:draw_rect(Rect2(start,Vector2(163.*ratio,10)),ink)
	for j in range(1,5):
		var q:=start+Vector2(163.*j/5.,0)
		draw_line(q,q+Vector2(0,10),INK,1.59)
	if count!=capacity:_text(at+Vector2(255,-1),str(capacity),17,Color(SOFT,.89))

func _status()->void:
	var p:=Vector2(216.,size.y-118.)
	_wash(p+Vector2(110,26),222.,114.,.83)
	_meter(p,true)
	_meter(p+Vector2(0,32),false)
	p.y+=66.
	_key(p+Vector2(11,0),"3")
	if GameData.ampoules>0:
		_caption(p+Vector2(29,6),"药",14,SOFT)
		_text(p+Vector2(49,7),"%d +%d"%[GameData.capsules,GameData.ampoules],18,Color("#ffc887"))
	else:
		_caption(p+Vector2(32,6),"胶囊",14,SOFT)
		_text(p+Vector2(67,7),str(GameData.capsules),19,WHITE if GameData.capsules else RED)
	_key(p+Vector2(105,0),"4",21.,GameData.in_tank)
	_caption(p+Vector2(126,6),"装甲包",14,SOFT if GameData.in_tank else Color(SOFT,.73))
	_text(p+Vector2(175,7),str(GameData.armor_packs),19,WHITE if GameData.armor_packs else RED)
	_key(p+Vector2(217,0),"N")
	_caption(p+Vector2(237,6),"地图",14,SOFT)

func _lamp(p:Vector2)->void:
	draw_arc(p,6.13,-PI*.5,PI*.5,13,BLUE,1.8,true)
	draw_line(p-Vector2(0,6),p+Vector2(0,6),BLUE,1.8,true)
	for i in [-1,0,1]:
		var q:=p+Vector2(-3,i*4.)
		draw_line(q,q+Vector2(-8,2),BLUE,1.71,true)

# Screen up is the view, the blue nose is the hull and the gold line is
# the working barrel. Clear the extra instrument once they agree again.
func _bearing(p:Vector2)->void:
	var heading:=tank.camera.heading()
	var hull_angle:=angle_difference(tank.yaw,heading)
	var gun_angle:=angle_difference(tank.yaw+tank.turret_yaw,heading)
	var alpha:=smoothstep(.087,.29,maxf(absf(hull_angle),absf(gun_angle)))
	if alpha<=.0:return
	var nose:=Vector2.UP.rotated(hull_angle)
	var gun:=Vector2.UP.rotated(gun_angle)
	var side:=nose.orthogonal()
	var dark:=Color(INK,INK.a*alpha)
	var blue:=Color(BLUE,alpha)
	draw_circle(p,30.,dark,true,-1.,true)
	draw_circle(p,30.,Color(WHITE,.42*alpha),false,1.2,true)
	draw_line(p+Vector2.UP*27.,p+Vector2.UP*34.,Color(WHITE,alpha),2.,true)
	if is_finite(tank.drive_heading):
		var a:=-PI*.5+hull_angle
		var b:=a-angle_difference(tank.yaw,tank.drive_heading)
		if absf(b-a)>.035:draw_arc(p,27.,minf(a,b),maxf(a,b),48,blue,2.3,true)
	for i in [-1.,1.]:
		var track:=p+side*9.*float(i)
		draw_line(track-nose*12.,track+nose*12.,blue,3.2,true)
	draw_line(p-nose*12.,p+nose*12.,Color(BLUE,.53*alpha),11.,true)
	draw_colored_polygon(PackedVector2Array([p+nose*23.,p+nose*15.+side*7.,p+nose*15.-side*7.]),blue)
	draw_line(p,p+gun*22.,dark,5.,true)
	draw_line(p,p+gun*22.,Color(AMBER,alpha),2.6,true)
	draw_circle(p,6.,dark,true,-1.,true)
	draw_circle(p,4.,Color(AMBER,alpha),true,-1.,true)

func _dial(p:Vector2)->void:
	var rover:=GameData.in_tank
	var speed:=tank.speed if rover else foot.bike.speed
	var kmh:=absf(speed)*3.6
	var gear:="N" if kmh<.94 else ("R" if speed<0 else str(tank.gear if rover else foot.bike.gear))
	var start:=PI*.748
	var sweep:=PI*1.504
	var v:=clampf(kmh/120.,0.,1.)
	draw_arc(p,60.,start,start+sweep,64,Color("#101515d4"),7.,true)
	draw_arc(p,60.,start,start+sweep,64,Color("#fff8e587"),3.2,true)
	if v>.001:draw_arc(p,60.,start,start+sweep*v,48,AMBER,4.28,true)
	for i in 25:
		var d:=Vector2.from_angle(start+sweep*i/24.)
		var big:=i%4==0
		draw_line(p+d*(49. if big else 54.),p+d*57.,WHITE if i<=18 else RED,2. if big else 1.,true)
	var ray:=Vector2.from_angle(start+sweep*v)
	draw_line(p+ray*47.,p+ray*63.,AMBER,3.4,true)
	_text(p+Vector2(0,10),"%d"%roundi(kmh),46,WHITE,HORIZONTAL_ALIGNMENT_CENTER)
	_text(p+Vector2(0,31),"km/h",17,SOFT,HORIZONTAL_ALIGNMENT_CENTER)
	_text(p+Vector2(0,-23),gear,18,AMBER,HORIZONTAL_ALIGNMENT_CENTER)
	if (tank.hull.lights[0].visible if rover else foot.bike.lamp.visible):
		_lamp(p+Vector2(25,-26))
	if rover:
		_bearing(p-Vector2(0,109))
		var t:=p+Vector2(-49,58)
		var ink:=RED if tank.boost_locked else (AMBER if tank.is_boosting else BLUE)
		draw_rect(Rect2(t-Vector2.ONE,Vector2(109,8)),INK)
		for i in 9:
			var portion:=clampf(9.*GameData.boost/GameData.boost_max-i,.0,1.)
			if portion>0.:draw_rect(Rect2(t+Vector2(12*i,0),Vector2(10.*portion,6)),ink)
		draw_colored_polygon(PackedVector2Array([t+Vector2(-7,-5),t+Vector2(-15,4),t+Vector2(-11,4),t+Vector2(-14,12),t+Vector2(-5,1),t+Vector2(-10,1)]),ink)

func _ammo(p:Vector2)->void:
	var rover:=GameData.in_tank
	if not rover and foot.ladder.active:
		_caption(p+Vector2(0,-9),"检修梯",19,WHITE,HORIZONTAL_ALIGNMENT_RIGHT)
		_key(p+Vector2(-67,19),"LS" if GameData.pad.using else "W S",40.)
		_caption(p+Vector2(0,25),"上下",16,SOFT,HORIZONTAL_ALIGNMENT_RIGHT)
		return
	if not rover and not foot.swim.free_hands():
		var face_pad:=GameData.pad.using
		_caption(p+Vector2(0,-9),"游泳" if foot.swim.active else "涉水",19,WHITE,HORIZONTAL_ALIGNMENT_RIGHT)
		_key(p+Vector2(-67,19),"LS" if face_pad else "Shift",31. if face_pad else 47.)
		_caption(p+Vector2(0,25),"加速",16,SOFT,HORIZONTAL_ALIGNMENT_RIGHT)
		return
	if not rover and not GameData.weapon_drawn:
		if foot.focus<.1 and not foot.vault.active:
			_key(p+Vector2(-133,40),"LT" if GameData.pad.using else "右键",38.)
			_caption(p+Vector2(-108,46),"观察",15,SOFT)
			if show_weapon_key:
				_key(p+Vector2(-51,40),"Z")
				_caption(p+Vector2(0,46),"拔枪",15,SOFT,HORIZONTAL_ALIGNMENT_RIGHT)
		return
	var weapon:=GameData.get_gun() if rover else GameData.get_hand_wpn()
	var special:=rover and tank.iron_loaded
	var rounds:=1 if special else (GameData.gun_ammo if rover else GameData.hand_ammo)
	var reload:float=tank.cd_main/weapon.cd if rover else foot.weapon.reload_left/weapon.reload
	var color:=RED if rounds==0 else (AMBER if reload>.0 else WHITE)
	_caption(p+Vector2(0,-54),"铁头弹" if special else weapon.name,17,AMBER if special else SOFT,HORIZONTAL_ALIGNMENT_RIGHT)
	_text(p+Vector2(-58,0),"%02d"%rounds,49,color,HORIZONTAL_ALIGNMENT_RIGHT)
	draw_line(p+Vector2(-41,-27),p+Vector2(-50,0),Color(WHITE,.79),1.68,true)
	_text(p,"1" if special else str(weapon.ammo),27,SOFT,HORIZONTAL_ALIGNMENT_RIGHT)
	var bar:=p+Vector2(-143,11)
	draw_rect(Rect2(bar-Vector2.ONE,Vector2(145,6)),INK)
	draw_rect(Rect2(bar,Vector2(143.*clampf(1.-reload,.0,1.),4)),color)
	p.y+=40.
	if rover:
		_key(p+Vector2(-134,0),"Q")
		_caption(p+Vector2(-114,6),"机枪",15,SOFT)
		_key(p+Vector2(-57,0),"R")
		_text(p+Vector2(-37,7),"%d/%d"%[GameData.se_ammo,GameData.get_se().ammo],19,RED if GameData.se_ammo==0 else (AMBER if tank.cd_se>.0 else WHITE))
		if tank.cd_se>.0:
			draw_rect(Rect2(p+Vector2(-68,14),Vector2(68.*clampf(1.-tank.cd_se/GameData.get_se().cd,0.,1.),2.)),AMBER)
		if tank.barrel_blocked:_caption(p+Vector2(0,-123),"炮口受阻",17,RED,HORIZONTAL_ALIGNMENT_RIGHT)
	elif reload>.0:
		_caption(p+Vector2(0,6),"装填中",16,AMBER,HORIZONTAL_ALIGNMENT_RIGHT)
	elif foot.weapon.blocked:
		_caption(p+Vector2(0,6),"枪口受阻",16,RED,HORIZONTAL_ALIGNMENT_RIGHT)
	else:
		if show_weapon_key:
			_key(p+Vector2(-130,0),"Z")
			_caption(p+Vector2(-110,6),"收枪",15,SOFT)
		_key(p+Vector2(-51,0),"R")
		_caption(p+Vector2(0,6),"装填",15,color,HORIZONTAL_ALIGNMENT_RIGHT)

func _draw()->void:
	if not tank:return
	if aboard:
		_chart()
		return
	_clock()
	_status()
	_chart()
	if foot.boarding.active:return
	var riding:=GameData.in_tank or foot.bike.occupied
	var p:=size-Vector2(42,91)
	if riding:
		_wash(p-Vector2(59 if not GameData.in_tank else 136,10),165. if not GameData.in_tank else 285.,122.)
		_dial(p-Vector2(55,12))
	else:
		_wash(p-Vector2(62,12),192.,118.)
		if foot.torch.visible:_lamp(p-Vector2(10,88))
	if not foot.bike.occupied:
		_ammo(p-Vector2(159 if GameData.in_tank else 0,0))
