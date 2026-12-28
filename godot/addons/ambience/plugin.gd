@tool
extends EditorPlugin

# A checkout may update just the .ogg.import settings. Godot can keep
# the old stream when the original recording's checksum hasn't changed.
# Wait for the first scan to finish before requesting any new imports.
const FOLDER:="res://assets/ambience"

func _enter_tree()->void:
	EditorInterface.get_resource_filesystem().sources_changed.connect(_check_loops,CONNECT_ONE_SHOT)

func _matches(path:String)->bool:
	var settings:=ConfigFile.new()
	if settings.load(path+".import")!=OK:return false
	var clip:=ResourceLoader.load(path,"AudioStreamOggVorbis",ResourceLoader.CACHE_MODE_IGNORE) as AudioStreamOggVorbis
	return clip!=null and clip.loop==settings.get_value("params","loop",false) and is_equal_approx(
		clip.loop_offset,settings.get_value("params","loop_offset",.0))

func _check_loops(_changed:bool)->void:
	var stale:=PackedStringArray()
	for file in DirAccess.get_files_at(FOLDER):
		if not file.ends_with(".ogg"):continue
		var path:=FOLDER.path_join(file)
		if not _matches(path):stale.append(path)
	if stale.is_empty():return
	print("Reimporting audio with stale loop settings: ",stale)
	EditorInterface.get_resource_filesystem().reimport_files(stale)
	for path in stale:
		if not _matches(path):push_error("Could not refresh audio loop settings for "+path)
