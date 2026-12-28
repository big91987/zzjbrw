@tool
extends EditorPlugin

# Only the opted-in .jpg.import files use this importer. New photographs
# still use Godot's higher-priority texture importer. Exported games use
# ordinary ImageTexture resources and need no editor plug-in.
var importer:=DataMap.new()

func _enter_tree()->void:
	add_import_plugin(importer)

func _exit_tree()->void:
	remove_import_plugin(importer)

class DataMap extends EditorImportPlugin:
	func _get_importer_name()->String:return "redwolf.data_map"
	func _get_visible_name()->String:return "PBR surface channels"
	func _get_recognized_extensions()->PackedStringArray:return ["jpg"]
	func _get_save_extension()->String:return "res"
	func _get_resource_type()->String:return "ImageTexture"
	func _get_priority()->float:return .01
	func _get_import_order()->int:return 0
	func _get_preset_count()->int:return 1
	func _get_preset_name(_i:int)->String:return "Lossless data"
	func _get_import_options(_path:String,_preset:int)->Array[Dictionary]:return []
	func _get_option_visibility(_path:String,_name:StringName,_options:Dictionary)->bool:return true

	func _import(path:String,destination:String,_options:Dictionary,_platforms:Array[String],_generated:Array[String])->Error:
		var image:=Image.new()
		var err:=image.load_jpg_from_buffer(FileAccess.get_file_as_bytes(path))
		if err!=OK:return err
		var normal:=path.ends_with("/normal.jpg") or "_nor_gl_" in path.get_file()
		if not normal and not path.ends_with("/roughness.jpg"):return ERR_INVALID_DATA
		# Forward+ recovers the normal's third component from XY. Scalar
		# roughness is read from red. Preserve the sampled bytes at every LOD.
		image.convert(Image.FORMAT_RG8 if normal else Image.FORMAT_R8)
		err=image.generate_mipmaps()
		if err!=OK:return err
		var texture:=ImageTexture.create_from_image(image)
		return ResourceSaver.save(texture,destination+".res",ResourceSaver.FLAG_COMPRESS)

