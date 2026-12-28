extends SceneTree

## A missing character can turn half a sentence into boxes on a clean machine.
## Check the shipped typeface directly, independent of desktop font fallback.
func _initialize() -> void:
	var face:=ThemeDB.fallback_font
	var label:=Label.new()
	root.add_child(label)
	var matches:=face==load("res://assets/fonts/NotoSansCJKsc-Regular.otf") and label.get_theme_default_font()==face and label.get_theme_font("font")==face
	label.free()
	if not matches:
		push_error("UI labels and HUD must use the shipped font")
		quit(1)
		return
	var checked:={}
	var missing:=""
	# Exported scripts are bytecode. The pack check supplies its source
	# directory while the actual font and theme still come from the pack.
	var args:=OS.get_cmdline_user_args()
	var folder:="res://scripts" if args.is_empty() else args[0].path_join("scripts")
	for filename in DirAccess.get_files_at(folder):
		if not filename.ends_with(".gd"):continue
		for character in FileAccess.get_file_as_string(folder.path_join(filename)):
			var cp:int=character.unicode_at(0)
			if cp<=127 or checked.has(cp):continue
			checked[cp]=true
			if not face.has_char(cp):missing+=character
	if checked.is_empty():
		push_error("No UI characters to check in "+folder)
		quit(1)
		return
	print(face.get_font_name()," chars=",checked.size()," missing=",missing.length()," ",missing)
	quit(0 if missing.is_empty() else 1)
