extends Control

## The relief and the paper notebook use one set of landmarks and one
## road planner. A cancelled visit must leave the active course untouched.
signal closed
const FieldMap:=preload("res://scripts/field_map.gd")
const CENTRE:=Vector3(-3.578,5.892,1.274)
const SCALE:=2.72/GameData.WORLD_SIZE
const RELIEF:=2.43
const INK:=Color("#f5edd9")
const DIM:=Color("#bfbbb0")
const GILT:=Color("#efb958")
var digits:Font=load("res://assets/fonts/BarlowSemiCondensed-SemiBold.ttf")
var chart:FieldMap
var room:Node3D
var lens:=Camera3D.new()
var pins:Array[Node3D]=[]
var silk:=MeshInstance3D.new()
var highlight:=MeshInstance3D.new()
var distance:=.0
var selected:=-1
var pressed:=-1

func setup(notes:FieldMap)->void:
	chart=notes
	hide()
	set_anchors_and_offsets_preset(PRESET_FULL_RECT)
	resized.connect(_align)
	var world:=notes.world
	room=world.get_node("Bobu/exchange")
	var hills:=MeshInstance3D.new()
	hills.mesh=world.get_node("TerrainMesh").mesh
	hills.name="Relief"
	hills.position=CENTRE
	hills.scale=Vector3.ONE*SCALE
	hills.extra_cull_margin=66.
	hills.visibility_range_end=23.
	var skin:=ShaderMaterial.new()
	skin.shader=preload("res://shaders/relief.gdshader")
	skin.set_shader_parameter("chart",notes.terrain)
	skin.set_shader_parameter("grain",load("res://assets/textures/rust_coarse_01/roughness.jpg"))
	skin.set_shader_parameter("sea",world.water_y)
	skin.set_shader_parameter("span",GameData.WORLD_SIZE)
	skin.set_shader_parameter("height_scale",RELIEF)
	hills.material_override=skin
	room.add_child(hills)
	for poi in GameData.POI.values():
		var pin:=world._place_structure(room,"route_pin",_model(poi.pos),.0,false)
		pin.get_child(0).visibility_range_end=22.
		pins.append(pin)
	var metal:=StandardMaterial3D.new()
	metal.albedo_color=GILT
	metal.cull_mode=BaseMaterial3D.CULL_DISABLED
	metal.metallic=.51
	metal.roughness=.41
	metal.emission_enabled=true
	metal.emission=Color("#ffa229")
	metal.emission_energy_multiplier=1.347
	var eyelet:=TorusMesh.new()
	eyelet.inner_radius=.081
	eyelet.outer_radius=.099
	eyelet.rings=32
	eyelet.ring_segments=7
	highlight.mesh=eyelet
	for item in [silk,highlight]:
		item.material_override=metal
		item.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		room.add_child(item)
		item.hide()
	lens.projection=Camera3D.PROJECTION_ORTHOGONAL
	lens.cull_mask&=~(FootController.BODY_LAYER|FootController.HANDS_LAYER)
	lens.near=.021
	lens.far=8.
	room.add_child(lens)
	world.interactables.append({"action":"relief","on_foot":true,
		"pos":room.to_global(Vector3(CENTRE.x,4.838,CENTRE.z)),
		"radius":2.841,"label":"查看商队沙盘"})

func _model(pos:Vector2)->Vector3:
	var h:=maxf(.0,chart.world.height_at(pos.x,pos.y)-chart.world.water_y)
	return CENTRE+Vector3(pos.x,h*RELIEF,pos.y)*SCALE

func _origin()->Vector2:
	return ((size-Vector2(1600,900))*.5).round()

func _align()->void:
	if not visible or not room:return
	var units:=3.791/900.
	lens.size=size.y*units
	lens.rotation.x=-1.241
	lens.position=CENTRE+lens.basis.z*1.286+Vector3(.972,.0,.0)
	queue_redraw()

func inspect(at:Vector3)->void:
	chart.player=Vector2(at.x,at.z)
	chart.select_page(0)
	show()
	lens.make_current()
	_align()
	Input.mouse_mode=Input.MOUSE_MODE_VISIBLE
	pressed=-1
	selected=-1
	_select(maxi(0,GameData.POI.keys().find(chart.goal.get("id","lado"))))

func dismiss()->void:
	hide()
	silk.hide()
	highlight.hide()

func _select(i:int)->void:
	i=posmod(i,pins.size())
	if selected==i:return
	selected=i
	highlight.position=pins[i].position+Vector3.UP*.027
	highlight.show()
	var trip:=chart.route_between(chart.player,chart.entries[i].pos)
	distance=.0
	var thread:=ImmediateMesh.new()
	for j in range(1,trip.size()):
		var start:=trip[j-1]
		var end:=trip[j]
		var length:=start.distance_to(end)
		if length<.001:continue
		distance+=length
		var across:=start.direction_to(end).orthogonal()*.0086
		var segments:=ceili(length/1.25)
		thread.surface_begin(Mesh.PRIMITIVE_TRIANGLE_STRIP)
		for k in segments+1:
			var anchor:=_model(start.lerp(end,float(k)/segments))+Vector3.UP*.017
			for side in [-1,1]:
				thread.surface_set_normal(Vector3.UP)
				thread.surface_add_vertex(anchor+Vector3(across.x,.0,across.y)*side)
		thread.surface_end()
	silk.mesh=thread
	silk.show()
	queue_redraw()

func _row(i:int)->Rect2:
	var stride:=mini(39,floori(485./maxi(1,pins.size())))
	return Rect2(1093,149+stride*i,439,stride-2)

func _hit(point:Vector2)->int:
	var pos:=point-_origin()
	if Rect2(1093,785,439,59).has_point(pos):return -2
	if Rect2(30,786,165,60).has_point(pos):return -3
	for j in pins.size():
		if _row(j).has_point(pos):return j
	var best:=34.
	var result:=-1
	for j in pins.size():
		var screen:=lens.unproject_position(pins[j].global_position+Vector3.UP*.092)
		var d:=point.distance_to(screen)
		if d<best:
			best=d
			result=j
	return result

func _commit()->void:
	chart.cursor=selected
	chart.select()
	GameData.toast("已抵达目的地" if chart.goal.is_empty() else "已标记　"+chart.goal.title)

func _input(event:InputEvent)->void:
	if not visible:return
	get_viewport().set_input_as_handled()
	if event is InputEventKey and event.pressed:
		match event.keycode:
			KEY_W,KEY_UP,KEY_A,KEY_LEFT:_select(selected-1)
			KEY_S,KEY_DOWN,KEY_D,KEY_RIGHT:_select(selected+1)
			KEY_ENTER,KEY_KP_ENTER:_commit()
			KEY_ESCAPE,KEY_E,KEY_M,KEY_TAB:closed.emit()
	if event is InputEventMouseMotion:
		mouse_default_cursor_shape=CURSOR_POINTING_HAND if _hit(event.position)!=-1 else CURSOR_ARROW
	if event is InputEventMouseButton:
		if event.pressed:
			match event.button_index:
				MOUSE_BUTTON_WHEEL_UP:_select(selected-1)
				MOUSE_BUTTON_WHEEL_DOWN:_select(selected+1)
				MOUSE_BUTTON_RIGHT:closed.emit()
				MOUSE_BUTTON_LEFT:pressed=_hit(event.position)
		elif event.button_index==MOUSE_BUTTON_LEFT and pressed==_hit(event.position):
			if pressed==-2:_commit()
			elif pressed==-3:closed.emit()
			elif pressed>=0:_select(pressed)
			pressed=-1

func _text(x:float,y:float,caption:String,px:int,col:=INK,w:=-1.,align:=HORIZONTAL_ALIGNMENT_LEFT,font:Font=ThemeDB.fallback_font)->void:
	draw_string(font,Vector2(x,y),caption,align,w,px,col)

func _draw()->void:
	if not visible or selected<0:return
	var entry:Dictionary=chart.entries[selected]
	draw_set_transform(_origin())
	draw_rect(Rect2(1056,-size.y,552+size.x,3*size.y),Color("#151915f1"))
	draw_rect(Rect2(1056,-size.y,3.,size.y*3.),Color("#ac8552"))
	_text(1093,78,"商队沙盘",37)
	_text(1094,122,"点选铜旗或用滚轮切换",18,DIM)
	_text(1387,119,"%02d   /   %02d"%[selected+1,pins.size()],21,GILT,132,HORIZONTAL_ALIGNMENT_RIGHT,digits)
	var dark:=Color("#242219")
	for i in pins.size():
		var y:=_row(i).position.y
		var lit:=i==selected
		if lit:draw_rect(_row(i),GILT)
		else:draw_line(Vector2(1095,_row(i).end.y+1.),Vector2(1530,_row(i).end.y+1.),Color("#ddd3ae22"))
		_text(1107,y+25,"%02d"%(i+1),20,dark if lit else GILT,-1,HORIZONTAL_ALIGNMENT_LEFT,digits)
		_text(1154,y+25,chart.entries[i].title,19,dark if lit else INK)
		if chart.goal.get("id")==chart.entries[i].id:_text(1457,y+25,"已标记",16,dark if lit else DIM)
	_text(1094,661,"预计路程",18,DIM)
	_text(1263,664,"%d m"%roundi(distance),31,GILT,256,HORIZONTAL_ALIGNMENT_RIGHT,digits)
	draw_multiline_string(ThemeDB.fallback_font,Vector2(1094,706),entry.note,HORIZONTAL_ALIGNMENT_LEFT,429,19,3,DIM)
	draw_rect(Rect2(1093,785,439,59),GILT)
	_text(1121,822,"A" if GameData.pad.using else "ENTER",21,dark,-1,HORIZONTAL_ALIGNMENT_LEFT,digits)
	_text(1258,823,"标记路线",22,dark)
	draw_rect(Rect2(34,787,151,57),Color("#14170fde"))
	_text(54,824,"B     返回" if GameData.pad.using else "Esc    返回",20)
