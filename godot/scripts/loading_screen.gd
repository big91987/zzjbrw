extends CanvasLayer

## Track actual resource requests. Hold references until scene construction
## finishes, then let the buildings, materials and residents own what they use.
var cover_photo:Texture2D=load("res://assets/start/overlook.png")
const PAPER:=Color("#f5edd6")
const BRASS:=Color("#f5b649")
var surface:=Control.new()
var shade:=GradientTexture2D.new()
var horizon:=GradientTexture2D.new()
var region:="绿 洲 水 库     /     西 岸"
var chapter:="前往绿洲水库"
var progress:=.0
var pending:=PackedStringArray()
var retained:Array[Resource]=[]

func _ready()->void:
	layer=32
	add_child(surface)
	surface.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	shade.gradient=Gradient.new()
	shade.gradient.offsets=PackedFloat32Array([.0,.21,.49,.72,1.])
	shade.gradient.colors=PackedColorArray([Color("#090d0ef2"),Color("#141718ad"),Color("#14161742"),Color("#11151700"),Color("#17131309")])
	shade.fill_to=Vector2.RIGHT
	horizon.gradient=Gradient.new()
	horizon.gradient.offsets=PackedFloat32Array([0.,.59,.83,1.])
	horizon.gradient.colors=PackedColorArray([Color("#14171820"),Color("#0d141300"),Color("#0b11134d"),Color("#080d0ffa")])
	horizon.fill_to=Vector2.DOWN
	surface.draw.connect(_draw)
	surface.resized.connect(surface.queue_redraw)

func _draw()->void:
	var panel:=surface
	var area:=Rect2(Vector2.ZERO,panel.size)
	var ratio:=minf(cover_photo.get_width()/area.size.x,cover_photo.get_height()/area.size.y)
	var crop:=area.size*ratio
	panel.draw_texture_rect_region(cover_photo,area,Rect2((cover_photo.get_size()-crop)*.5,crop))
	panel.draw_texture_rect(shade,area,false)
	panel.draw_texture_rect(horizon,area,false)
	var face:=panel.get_theme_default_font()
	var inset:=area.size.x*.064
	var title:=Vector2(inset,area.size.y*.367)
	var stamp:=title-Vector2(0,131)
	for i in 4:
		var p:=stamp+Vector2(i*12,0)
		panel.draw_line(p,p+Vector2(7,-18),Color("#e54d31"),7,true)
	panel.draw_string(face,stamp+Vector2(69,-1),region,HORIZONTAL_ALIGNMENT_LEFT,-1,18,PAPER)
	panel.draw_string_outline(face,title,"红狼历险记",HORIZONTAL_ALIGNMENT_LEFT,-1,91,3,PAPER)
	panel.draw_string(face,title,"红狼历险记",HORIZONTAL_ALIGNMENT_LEFT,-1,91,PAPER)
	var y:=area.size.y-72.
	var span:=area.size.x-2.*inset
	panel.draw_string(face,Vector2(inset,y-22),chapter,HORIZONTAL_ALIGNMENT_LEFT,-1,21,PAPER)
	panel.draw_string(face,Vector2(inset,y-22),"%d %%"%roundi(progress*100.),HORIZONTAL_ALIGNMENT_RIGHT,span,20,BRASS)
	if progress>.94 and progress<1.:
		panel.draw_string(face,Vector2(inset,y+32),"首次运行时，显卡准备场景可能需要几分钟。",HORIZONTAL_ALIGNMENT_LEFT,span,16,PAPER)
	panel.draw_rect(Rect2(inset,y,span,4),Color("#f0e3bd42"))
	panel.draw_rect(Rect2(inset,y,span*progress,4),BRASS)

func _request(folder:String,extensions:Array,recursive:=true)->void:
	for file in ResourceLoader.list_directory(folder):
		var path:=folder.path_join(file)
		if file.ends_with("/"):
			# GLTFs bring their own maps. In editor builds list_directory()
			# can still return folders excluded from import and export.
			if recursive and file!="textures/" and not FileAccess.file_exists(path.path_join(".gdignore")):
				_request(path,extensions)
		elif file!="ao.jpg" and path.get_extension() in extensions and not ResourceLoader.has_cached(path):
			if ResourceLoader.load_threaded_request(path)==OK:pending.append(path)

func begin(record:Dictionary)->void:
	# The dummy renderer can race when several imported meshes allocate
	# RIDs. Headless checks use the same resources, read on the main thread.
	if DisplayServer.get_name()=="headless":return
	if not record.is_empty():
		var place:=Journey.saved_region(record)
		region="接 续 行 程     /     "+place.name
		if place.side!="":region+="    "+place.side
	if not await show_progress("前往绿洲水库" if record.is_empty() else "读取上次行程",.0):return
	_request("res://assets/textures/",["jpg","png"])
	_request("res://assets/lado/",["glb"])
	_request("res://assets/print/",["png"])
	_request("res://assets/models/",["gltf"])
	_request("res://assets/landforms/",["gltf"])
	_request("res://assets/people/residents/",["gltf"])
	_request("res://assets/",["glb"],false)

func show_progress(label:String,fraction:float)->bool:
	if get_parent()._closing:return false
	if chapter!=label:print_verbose("World stage ",label," / ",Time.get_ticks_msec()," ms")
	chapter=label
	progress=fraction
	if DisplayServer.get_name()=="headless":return true
	surface.queue_redraw()
	# A minimized or fully occluded window stops presenting frames. Keep
	# streaming on the main loop even if the progress panel isn't visible.
	await get_tree().process_frame
	return not get_parent()._closing

# Show the renderer the nearby materials from every side before a first turn.
# Only move the render pivot under the opaque cover, never the gun or controls.
func prepare_views(pivot:Node3D)->void:
	var original:=pivot.basis
	# A narrow or tall window needs overlap. At the saved view, do a final
	# pass with the real pitch and let the temporal history settle under cover.
	var start:=pivot.rotation.y
	for i in 8:
		pivot.rotation=Vector3(-.117,start-i*TAU/8.,.0)
		if not await show_progress("准备场景光照",.96+i*.004):break
	pivot.basis=original
	await show_progress("准备场景光照",.992)
	# In Godot 4.7 the specialization counter counts requests, not completed
	# pipelines. Yield behind those requests on the same low priority queue.
	# This is a queue marker, not a GPU fence. Keep drawing the restored view.
	var queued:=Time.get_ticks_msec()
	var marker:=WorkerThreadPool.add_task(func():pass,false,"Local material queue")
	var seconds:=0
	while not WorkerThreadPool.is_task_completed(marker):
		await get_tree().process_frame
		var elapsed:=floori((Time.get_ticks_msec()-queued)*.001)
		if elapsed>seconds:
			seconds=elapsed
			chapter=("正在退出" if get_parent()._closing else "准备场景光照")+"    ·    %d 秒"%seconds
			surface.queue_redraw()
	WorkerThreadPool.wait_for_task_completion(marker)
	print("MATERIAL queue ms=",Time.get_ticks_msec()-queued)

func collect()->void:
	var total:=pending.size()
	var report:=Time.get_ticks_msec()+3000
	while not pending.is_empty():
		for index in range(pending.size()-1,-1,-1):
			var path:=pending[index]
			if ResourceLoader.load_threaded_get_status(path)==ResourceLoader.THREAD_LOAD_IN_PROGRESS:continue
			var resource:=ResourceLoader.load_threaded_get(path)
			if resource:retained.append(resource)
			pending.remove_at(index)
		if not pending.is_empty():
			if Time.get_ticks_msec()>report:
				print_verbose("Waiting on ",pending.size()," resources including ",pending[0])
				report=Time.get_ticks_msec()+3000
			if not await show_progress("读取旧城与荒原",.802-.272*pending.size()/total):return

func _exit_tree()->void:
	# Balance in-flight requests if the window is closed during loading.
	for path in pending:
		ResourceLoader.load_threaded_get(path)
	pending.clear()
