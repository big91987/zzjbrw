extends SceneTree

## Resolve autoloads and compile the actual game and test scripts before
## starting a long Metal run. No scene is instantiated during this check.
func _initialize()->void:
	check.call_deferred()

func check()->void:
	var count:=0
	var failures:=0
	# Changing the bundle's display title must not hide existing journeys.
	# Compare paths only; never inspect a player's saves.
	if OS.get_name()=="macOS":
		var original:=OS.get_data_dir().path_join("Godot/app_userdata/重装机兵外传 · 红狼历险记 3D (Godot 4)")
		if OS.get_user_data_dir()!=original:
			push_error("The game no longer uses the existing Mac save directory")
			failures+=1
	for folder in ["res://scripts","res://tests"]:
		var previous:=count
		for name in ResourceLoader.list_directory(folder):
			if not name.ends_with(".gd"):continue
			var path:String=folder.path_join(name)
			var code:=ResourceLoader.load(path,"Script") as Script
			if not code or not code.can_instantiate():
				push_error("Cannot load "+path)
				failures+=1
			count+=1
		if count==previous:
			push_error("No scripts in "+folder)
			failures+=1
	print("SCRIPTS failures=",failures," files=",count)
	quit(1 if failures else 0)
