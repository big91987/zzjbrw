extends Control

## Contact prints at the guild and the pilot's paper chart share one survey.
## Every road, building outline and pin comes from the playable world.
signal closed
signal plotted(place:String)
const PLATES:=["works","quay","oldcity","fort","pass","desert"]
const TURN:=[-.056,.037,-.024,.032,-.054,.064]
const SHEET:=Vector2(2136,1152)
const PRINT:=Vector2(414,306)
const MAP:=Rect2(536,44,1064,1064)
const BOARD:=Vector2(3.96,2.14)
const INK:=Color("#362d25")
const PAPER:=Color("#efdfbb")
const RED:=Color("#9e311f")
const BLUE:=Color("#285b65")
const GOLD:=Color("#ffcd62")
var lens:=Camera3D.new()
var board:=MeshInstance3D.new()
var selected:=0
var pressed:=-1
var paper_ink:=ShaderMaterial.new()
var face:Font=ThemeDB.fallback_font

func setup(world:WorldBuilder,terrain:Texture2D,walls:Texture2D)->void:
	hide()
	set_anchors_and_offsets_preset(PRESET_FULL_RECT)
	resized.connect(_align)
	paper_ink.shader=preload("res://shaders/dispatch.gdshader")
	paper_ink.set_shader_parameter("fibres",load("res://assets/textures/rust_coarse_01/roughness.jpg"))
	var room:=world.get_node("LadoTown/bounty") as Node3D
	room.add_child(board)
	board.name="SurveyChart"
	board.mesh=_paper(BOARD)
	board.material_override=paper_ink
	board.position=Vector3(0,2.17,-4.5)
	room.add_child(lens)
	lens.position=board.position+Vector3(0,.0,2.69)
	lens.near=.047
	lens.far=6.4
	lens.cull_mask&=~(FootController.BODY_LAYER|FootController.HANDS_LAYER)
	world.interactables.append({"action":"dispatch_board","on_foot":true,"label":"查看公会侦察照",
		"pos":room.to_global(Vector3(.0,.462,-4.326)),"radius":3.44})
	_pin_photos()
	var table:=MeshInstance3D.new()
	table.name="CoastalChart"
	table.mesh=_paper(Vector2.ONE*1.149)
	table.position=Vector3(-2.116,5.326,-2.59)
	table.rotation.x=-PI*.5
	world.get_node("Bobu/souk").add_child(table)
	if DisplayServer.get_name()=="headless":return
	# Rasterise once. Keep the mipmapped prints, never a live second view.
	var press:=SubViewport.new()
	press.size=Vector2i(SHEET)
	press.disable_3d=true
	press.gui_disable_input=true
	press.render_target_update_mode=SubViewport.UPDATE_ONCE
	var landscape:=Sprite2D.new()
	landscape.texture=terrain
	landscape.position=MAP.get_center()
	landscape.scale=MAP.size/terrain.get_size()
	var levels:=PackedFloat32Array()
	levels.resize(world.ground_vertices.size())
	for i in levels.size():levels[i]=world.ground_vertices[i].y
	var heights:=Image.create_from_data(world.GRID+1,world.GRID+1,false,Image.FORMAT_RF,levels.to_byte_array())
	var relief:=ShaderMaterial.new()
	relief.shader=preload("res://shaders/survey_atlas.gdshader")
	relief.set_shader_parameter("elevation",ImageTexture.create_from_image(heights))
	relief.set_shader_parameter("sea",world.water_y)
	relief.set_shader_parameter("buildings",walls)
	landscape.material=relief
	press.add_child(landscape)
	# Canvas draw commands retain RIDs. Keep the original images alive
	# through the end of the frame or only the card stock will be printed.
	var pictures:Array[Texture2D]=[]
	for id in PLATES:pictures.append(load("res://assets/guide/dispatch/%s.jpg"%id))
	var page:=Node2D.new()
	page.draw.connect(_print_sheet.bind(page,pictures))
	press.add_child(page)
	world.add_child(press)
	await RenderingServer.frame_post_draw
	if not is_instance_valid(press):return
	var stock:=press.get_texture().get_image()
	stock.generate_mipmaps()
	paper_ink.set_shader_parameter("plates",ImageTexture.create_from_image(stock))
	table.material_override=paper_ink.duplicate()
	table.material_override.set_shader_parameter("folded",true)
	press.queue_free()

func _paper(extent:Vector2)->QuadMesh:
	var sheet:=QuadMesh.new()
	sheet.size=extent
	sheet.subdivide_width=80
	sheet.subdivide_depth=44
	return sheet

func _location(metres:Vector2)->Vector2:
	return MAP.get_center()+metres*MAP.size/GameData.WORLD_SIZE

func _center(i:int)->Vector2:
	return Vector2(244. if i<3 else SHEET.x-244.,192+384*(i%3))

func _plate_point(i:int,offset:Vector2)->Vector2:
	return _center(i)+offset.rotated(TURN[i])

func _local(at:Vector2,z:=.0)->Vector3:
	var uv:=(at/SHEET-Vector2.ONE*.5)*BOARD
	return Vector3(uv.x,-uv.y,z)

func _print_sheet(page:Node2D,pictures:Array[Texture2D])->void:
	for x in [0,1644]:page.draw_rect(Rect2(x,0,492,1152),Color("#bba681"))
	for x in [492,1600]:page.draw_rect(Rect2(x,0,44,1152),PAPER)
	for y in [0,1108]:page.draw_rect(Rect2(536,y,1064,44),PAPER)
	for j in range(1,8):
		var x:=MAP.position.x+j*133.
		var y:=MAP.position.y+j*133.
		page.draw_line(Vector2(x,44),Vector2(x,1108),Color(INK,.43),1.5,true)
		page.draw_line(Vector2(536,y),Vector2(1600,y),Color(INK,.43),1.5,true)
	for road in GameData.roads:
		var points:=PackedVector2Array()
		for at in road:points.append(_location(at))
		page.draw_polyline(points,Color("#593d28"),8.,true)
		page.draw_polyline(points,Color("#f5e7c6"),4.,true)
	page.draw_rect(MAP,INK,false,3.)
	page.draw_rect(MAP.grow(9.),INK,false,1.5)
	for i in 8:
		var x:=MAP.position.x+(float(i)+.5)*133.
		var y:=MAP.position.y+(float(i)+.5)*133.
		page.draw_string(face,Vector2(x-12,30),String.chr(65+i),HORIZONTAL_ALIGNMENT_CENTER,24,17,INK)
		page.draw_string(face,Vector2(501,y+7),str(i+1),HORIZONTAL_ALIGNMENT_CENTER,20,17,INK)
	_rose(page,Vector2(1504,1007))
	page.draw_rect(Rect2(563,64,331,63),PAPER)
	page.draw_rect(Rect2(566,67,325,57),INK,false,2.)
	page.draw_string(face,Vector2(578,108),"西陆公路勘测图",HORIZONTAL_ALIGNMENT_CENTER,300,36,INK)
	for j in 4:
		page.draw_rect(Rect2(581+j*41.563,1058,41.563,9),INK if j%2==0 else PAPER)
	page.draw_string(face,Vector2(580,1090),"0           50         100 m",HORIZONTAL_ALIGNMENT_LEFT,-1,20,INK)
	for key in GameData.POI:
		var at:=_location(GameData.POI[key].pos)
		page.draw_circle(at,10,PAPER)
		page.draw_circle(at,8.,INK)
		var label:String=GameData.POI[key].name.split(" · ")[0]
		var top:bool=key in ["bobu","quay","oasis","fort","camp"]
		var dx:=-59. if key=="airfield" else -93.
		if key=="ferry":dx=-94.
		if key=="soundings":dx=-31.
		var base:=at+Vector2(dx,-19 if top else 37)
		page.draw_string_outline(face,base,label,HORIZONTAL_ALIGNMENT_CENTER,186,23,6,PAPER)
		page.draw_string(face,base,label,HORIZONTAL_ALIGNMENT_CENTER,186,23,INK)
	for i in PLATES.size():
		var edge:=Rect2(-PRINT*.5,PRINT)
		page.draw_set_transform(_center(i),TURN[i])
		page.draw_rect(Rect2(edge.position+Vector2(6,8),PRINT),Color(INK,.48))
		page.draw_rect(edge,Color("#f9efd7"))
		page.draw_rect(edge,Color(INK,.41),false,1.6)
		page.draw_texture_rect(pictures[i],Rect2(-191,-136,382,215),false)
		page.draw_string(face,Vector2(-184,128),"%02d"%[i+1],HORIZONTAL_ALIGNMENT_LEFT,-1,36,RED)
		var label:String=GameData.POI[PLATES[i]].name.split(" · ")[0]
		page.draw_string(face,Vector2(-98,125),label,HORIZONTAL_ALIGNMENT_LEFT,-1,31,INK)
		var strip:=Rect2(-48,-166,104,42)
		page.draw_rect(strip,Color("#d7bd84a1"))
	page.draw_set_transform(Vector2.ZERO)

func _rose(page:Node2D,center:Vector2)->void:
	page.draw_circle(center,61.,Color(PAPER,.866))
	for r in [39.,57.,62.]:page.draw_arc(center,r,.0,TAU,72,INK,1.7,true)
	for j in 8:
		var axis:=Vector2.UP.rotated(j*TAU/8.)
		var tip:=center+axis*(74. if j%2==0 else 38.)
		var p:=center+axis.orthogonal()*9.
		page.draw_colored_polygon(PackedVector2Array([center,p,tip]),RED if j==0 else INK)
		page.draw_colored_polygon(PackedVector2Array([center,2.*center-p,tip]),PAPER)
	page.draw_string(face,center+Vector2(-12.,-78.),"N",HORIZONTAL_ALIGNMENT_CENTER,24,23,INK)


func _pin_photos()->void:
	var twine:=CylinderMesh.new()
	twine.top_radius=.0042
	twine.bottom_radius=.0042
	twine.height=1.
	twine.radial_segments=7
	var head:=SphereMesh.new()
	head.radius=.018
	head.height=.034
	head.radial_segments=12
	head.rings=7
	var knots:Array[Transform3D]=[]
	var threads:Array[Transform3D]=[]
	var colours:Array[Color]=[]
	var dyes:Array[Color]=[]
	for i in PLATES.size():
		var colour:=Color("#296471") if i<3 else Color("#b12511")
		var start:=_local(_plate_point(i,Vector2(181 if i<3 else -181,-122)),.021)
		var finish:=_local(_location(GameData.POI[PLATES[i]].pos),.021)
		for point in [start,finish]:
			knots.append(Transform3D(Basis.IDENTITY,point))
			colours.append(colour)
		var a:=start
		for step in range(1,9):
			var t:=step/8.
			var b:=start.lerp(finish,t)+Vector3.DOWN*.027*sin(t*PI)
			var direction:=a.direction_to(b)
			var frame:=Basis(direction.cross(Vector3.BACK),b-a,Vector3.BACK)
			threads.append(Transform3D(frame,(a+b)*.5))
			dyes.append(colour)
			a=b
	_batch(head,knots,colours,.283)
	_batch(twine,threads,dyes,.874)

func _batch(mesh:PrimitiveMesh,poses:Array[Transform3D],tints:Array[Color],rough:float)->void:
	var surface:=StandardMaterial3D.new()
	surface.vertex_color_use_as_albedo=true
	surface.roughness=rough
	mesh.material=surface
	var set3d:=MultiMesh.new()
	set3d.transform_format=MultiMesh.TRANSFORM_3D
	set3d.use_colors=true
	set3d.mesh=mesh
	set3d.instance_count=poses.size()
	for i in poses.size():
		set3d.set_instance_transform(i,poses[i])
		set3d.set_instance_color(i,tints[i].srgb_to_linear())
	var batch:=MultiMeshInstance3D.new()
	batch.multimesh=set3d
	batch.visibility_range_end=24.
	board.add_child(batch)

func _align()->void:
	if not visible or size.x<1.:return
	var height:=maxf(2.88,4.69*size.y/size.x)
	lens.fov=rad_to_deg(2.*atan(.5*height/2.69))
	queue_redraw()

func inspect()->void:
	show()
	lens.make_current()
	pressed=-1
	var target:="pass"
	if GameData.flags.has("boss_cannon"):target="desert"
	if GameData.flags.has("boss_shark"):target="fort"
	if GameData.flags.has("ribbon"):target="oldcity"
	selected=PLATES.find(target)
	_align()

func _screen(p:Vector2)->Vector2:
	return lens.unproject_position(board.to_global(_local(p)))

func _plate_at(p:Vector2)->int:
	var top_left:=_screen(Vector2.ZERO)
	var at:=(p-top_left)*SHEET/(_screen(SHEET)-top_left)
	for i in PLATES.size():
		var point:=(at-_center(i)).rotated(-TURN[i])
		if Rect2(-PRINT*.5,PRINT).has_point(point):return i
		if _location(GameData.POI[PLATES[i]].pos).distance_to(at)<31.:return i
	return -1

func _input(event:InputEvent)->void:
	if not visible:return
	get_viewport().set_input_as_handled()
	if event is InputEventKey and event.pressed:
		match event.keycode:
			KEY_W,KEY_UP:selected=posmod(selected-1,6)
			KEY_S,KEY_DOWN:selected=(selected+1)%6
			KEY_A,KEY_LEFT,KEY_D,KEY_RIGHT:selected=(selected+3)%6
			KEY_ENTER,KEY_KP_ENTER:plotted.emit(PLATES[selected])
			KEY_ESCAPE,KEY_E,KEY_TAB:closed.emit()
		queue_redraw()
	elif event is InputEventMouseMotion:
		var choice:=_plate_at(event.position)
		mouse_default_cursor_shape=CURSOR_POINTING_HAND if choice>=0 else CURSOR_ARROW
		if choice>=0 and choice!=selected:
			selected=choice
			queue_redraw()
	elif event is InputEventMouseButton:
		if event.button_index==MOUSE_BUTTON_LEFT:
			var choice:=_plate_at(event.position)
			if event.pressed:pressed=choice
			else:
				if choice>=0 and choice==pressed:plotted.emit(PLATES[choice])
				pressed=-1
		elif event.button_index==MOUSE_BUTTON_RIGHT and event.pressed:closed.emit()

func _report(id:String)->String:
	var state:=GameData.flags
	match id:
		"fort":
			if state.has("ribbon"):return "后窗的布条已经系到了战车天线上。"
			if state.has("boss_mane"):return "牢门开了。去旧浴场的后窗看看。"
			if state.has("breach"):return "黑鬃掉头很慢，趁它抢修时打后面的油管。"
			if state.has("boss_shark"):return "对准两座粮仓之间的铁门，主炮会装入铁头弹。"
			return "普通炮弹打不穿这扇铁门。运弹车最后一次发报是在红沙公路。"
		"desert":
			return "盐滩上的车队没能等到救援。" if state.has("boss_shark") else "沿公路找侧翻的运弹车，留意脚下翻动的沙子。"
		"pass":
			return "东山口已经打通，岔路通往灰谷东站和波布镇。" if state.has("boss_cannon") else "巨炮仍守着东山口。开阔处不要停车。"
		"quay":
			return "铜叶轮已找回。风车井在波布镇。" if state.has("pump") else "货轮搁浅后，工人把铜叶轮卸在了栈桥西端。"
		"works":
			return "北岸重新送电了。去看一看灰港屋顶的摩天轮。" if state.has("power") else "从拾荒者营地沿东堤往北，变电所还能送电。"
		_:return "高楼倒向了旧街。铜穹顶的邮局还在营业。"

func _draw()->void:
	if not visible or not lens.current:return
	var tint:=Color("#171b1cec")
	var unit:=minf(size.x/1600.,size.y/900.)
	var edge:=PRINT*.5+Vector2.ONE*7.
	for x in [-1,1]:
		for y in [-1,1]:
			var corner:=edge*Vector2(x,y)
			var points:=PackedVector2Array()
			for p in [corner-Vector2(x*55,0),corner,corner-Vector2(0,y*55)]:
				points.append(_screen(_plate_point(selected,p)))
			draw_polyline(points,Color("#15100db2"),7.*unit,true)
			draw_polyline(points,GOLD,3.5*unit,true)
	var id:String=PLATES[selected]
	var here:=_screen(_location(GameData.POI[id].pos))
	draw_arc(here,19.*unit,.0,TAU,48,Color("#301509"),5.*unit,true)
	draw_arc(here,19.*unit,.0,TAU,48,GOLD,2.7*unit,true)
	draw_set_transform(Vector2(size.x*.5,size.y),.0,Vector2.ONE*unit)
	draw_rect(Rect2(-794,-99,1588,89),tint)
	draw_rect(Rect2(-794,-99,5,89),GOLD)
	draw_string(face,Vector2(-767,-60),GameData.POI[id].name,HORIZONTAL_ALIGNMENT_LEFT,286,25,GOLD)
	draw_string(face,Vector2(-767,-29),_report(id),HORIZONTAL_ALIGNMENT_LEFT,969,21,Color("#fff3d9"))
	draw_string(face,Vector2(99,-42),"方向键  选照片      A  标记路线      B  离开" if GameData.pad.using else "方向键  选照片      Enter  标记路线      E  离开",HORIZONTAL_ALIGNMENT_RIGHT,655,21,Color("#f0dfc2"))

