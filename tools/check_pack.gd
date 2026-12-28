extends SceneTree

## Run outside the source tree, with the signed application's PCK mounted as
## res://. The source supplies only the inventory and expected resource IDs.
var resources:=0
var channels:=0
var recordings:=0
var loops:=0
var extras:=0
var code_files:=0
var failures:=0

func _initialize()->void:
	var source:=OS.get_cmdline_user_args()[-1]
	if not FileAccess.file_exists(source.path_join("project.godot")):
		push_error("Missing source inventory")
		quit(1)
		return
	_scan(source.path_join("assets"),"res://assets")
	for directory in ["scripts","shaders","scenes","tests"]:
		_check_code(source.path_join(directory),"res://"+directory)
	if resources==0 or channels==0 or extras==0 or code_files==0 or recordings==0 or loops==0:
		_missing("Empty pack or inventory")
	print("PACK failures=",failures," imports=",resources," data_maps=",channels," extras=",extras," scripts_shaders_scenes=",code_files," recordings=",recordings," loops=",loops)
	quit(1 if failures else 0)

func _missing(detail:String)->void:
	if failures<10:push_error(detail)
	failures+=1

func _check_code(folder:String,packed:String)->void:
	for file in DirAccess.get_files_at(folder):
		if file.get_extension() not in ["gd","gdshader","gdshaderinc","tscn"]:continue
		if not ResourceLoader.exists(packed.path_join(file)):
			_missing("Missing game code "+packed.path_join(file))
		code_files+=1

func _scan(folder:String,packed:String)->void:
	if FileAccess.file_exists(folder.path_join(".gdignore")):return
	for child in DirAccess.get_directories_at(folder):
		_scan(folder.path_join(child),packed.path_join(child))
	for file in DirAccess.get_files_at(folder):
		var input:=folder.path_join(file)
		if file.get_extension() in ["txt","json"]:
			var raw:=packed.path_join(file)
			if not FileAccess.file_exists(raw) or FileAccess.get_sha256(raw)!=FileAccess.get_sha256(input):
				_missing("Missing or changed data "+raw)
			extras+=1
			continue
		if not file.ends_with(".import"):continue
		var resource:=packed.path_join(file.trim_suffix(".import"))
		var source:=ConfigFile.new()
		if source.load(input)!=OK or not ResourceLoader.exists(resource):
			_missing("Missing resource "+resource)
			continue
		var uid:=ResourceLoader.get_resource_uid(resource)
		if uid==ResourceUID.INVALID_ID or ResourceUID.id_to_text(uid)!=source.get_value("remap","uid",""):
			_missing("Mismatched resource ID "+resource)
		resources+=1
		if file.ends_with(".ogg.import"):
			var clip:=ResourceLoader.load(resource,"AudioStreamOggVorbis",ResourceLoader.CACHE_MODE_IGNORE) as AudioStreamOggVorbis
			if not clip or clip.get_length()<=.0 or clip.loop!=source.get_value("params","loop",false) or not is_equal_approx(
					clip.loop_offset,source.get_value("params","loop_offset",.0)):
				_missing("Missing or incorrect audio loop settings "+resource)
			recordings+=1
			if clip and clip.loop:loops+=1
		elif source.get_value("remap","importer","")=="redwolf.data_map":
			var map:=ResourceLoader.load(resource, "ImageTexture", ResourceLoader.CACHE_MODE_IGNORE) as ImageTexture
			var data:=map.get_image() if map else null
			var expected:=Image.FORMAT_R8 if file=="roughness.jpg.import" else Image.FORMAT_RG8
			if not data or not data.has_mipmaps() or data.get_format()!=expected:
				_missing("Missing surface channels "+resource)
			channels+=1
