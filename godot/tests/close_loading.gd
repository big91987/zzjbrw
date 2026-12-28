extends SceneTree

## Close through the game's ordinary window notification, during a resource
## request or a covered render. Never dispatch an OS event or read a slot.
func _initialize()->void:
	check.call_deferred()

func check()->void:
	var game=load("res://scenes/main.tscn").instantiate()
	root.add_child(game)
	await process_frame
	var requests:Node
	for layer in game.get_children():
		if layer.get_script()==load("res://scripts/loading_screen.gd"):
			requests=layer
	if not requests or requests.pending.is_empty() or game._playing or not game.world:
		push_error("Expected the first geometry stage with active resource requests")
		quit(1)
		return
	var views:=OS.get_cmdline_user_args().has("--close-materials")
	if views:
		# Interrupt a side view. A successful exit must also restore the camera.
		while not game._playing:
			if game._preparing_views and absf(angle_difference(game.tank.cam_yaw,game.tank.cam_pivot.rotation.y))>.1:break
			await process_frame
		if game._playing:
			push_error("Expected a covered view before control was handed over")
			quit(1)
			return
	var pending:int=requests.pending.size()
	var children:int=game.world.get_child_count()
	# A slow frame can exhaust the entire shutdown timer in the same tick.
	# Observe actual teardown, after the loading layer drains its requests.
	# tree_exiting fires before the children are freed from memory.
	game.tree_exiting.connect(func():
		if not game._closing or game._playing or game._preparing_views or game.world.get_child_count()!=children or (not views and game.combat):
			push_error("Loading continued after a close request")
		elif not requests.pending.is_empty():
			push_error("Threaded resource requests left outstanding on exit")
		elif views:
			if not is_equal_approx(game.tank.cam_yaw,game.tank.cam_pivot.rotation.y):
				push_error("Closing left a temporary view active")
			else:print("CLOSE MATERIALS failures=0")
		else:
			print("CLOSE LOADING failures=0 requested=",pending," outstanding=0")
	,CONNECT_ONE_SHOT)
	game.notification(Node.NOTIFICATION_WM_CLOSE_REQUEST)
