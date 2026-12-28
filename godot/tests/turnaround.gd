extends SceneTree

## Orthographic model review with the equipped in-game mesh. Rotate the
## actor, keeping the pivot, camera, exposure and lighting fixed.
var stage
var lens:Camera3D
var subject:Node3D
var actor
var folder:String
var failures:=0

func _initialize()->void:
	capture.call_deferred()

func prepare()->void:
	stage=load("res://scripts/hunter_view.gd").new()
	root.add_child(stage)
	stage.set_process(false)
	stage.size=Vector2i(1024,1792)
	stage.transparent_bg=false
	stage.render_target_update_mode=SubViewport.UPDATE_DISABLED
	subject=stage.subject
	actor=stage.actor
	actor.pose.portrait_turn=INF
	actor.cam_yaw=.0
	lens=stage.lens
	lens.size=2.04
	lens.position=Vector3(.0,.946,-4.)
	lens.rotation=Vector3(.0,PI,.0)
	actor.anim_player.stop()
	actor.anim_player.active=false
	var skel:Skeleton3D=actor.pose.skeleton
	skel.reset_bone_poses()
	for side in [".L",".R"]:
		var bone:=skel.find_bone("UpperArm"+side)
		var rest:=skel.get_bone_global_rest(bone)
		var angle:float=deg_to_rad(-64.)*signf(rest.origin.x)
		rest.basis=Basis(Vector3.BACK,angle)*rest.basis
		skel.set_bone_global_pose(bone,rest)
	actor.pose.blink_time=INF
	actor.pose.next_glance=INF
	for j in 60:actor.pose._expression(1./60.,true)

func frame(yaw:float)->Image:
	subject.rotation.y=yaw
	stage.render_target_update_mode=SubViewport.UPDATE_ONCE
	await RenderingServer.frame_post_draw
	return stage.get_texture().get_image()

func save_image(image:Image,label:String)->void:
	var path:=folder.path_join(label+".png")
	if image.save_png(path)!=OK:
		push_error("Cannot save "+path)
		failures+=1
	else:print("SAVED_SHOT: ",path)

func check_frame(image:Image,label:String)->void:
	var background:=image.get_pixel(0,0)
	var bounds:=Rect2i(Vector2i(Vector2(stage.size)*.5),Vector2i.ZERO)
	var count:=0
	for y in range(0,stage.size.y,5):
		for x in range(0,stage.size.x,5):
			if absf(image.get_pixel(x,y).get_luminance()-background.get_luminance())<.08:continue
			bounds=bounds.expand(Vector2i(x,y))
			count+=1
	if count<1500 or bounds.size.y<stage.size.y*.89 or not Rect2i(Vector2i.ZERO,stage.size).grow(-9).encloses(bounds):
		push_error("Missing or cropped actor in "+label+" "+str(bounds))
		failures+=1

func head_views()->void:
	# Compare the forehead guard, lid silhouette, profile and hair across
	# builds without changing the expression, light or camera distance.
	stage.size=Vector2i(960,896)
	lens.size=.409
	lens.position.y=1.722
	var sheet:=Image.create_empty(4*stage.size.x,stage.size.y,false,Image.FORMAT_RGB8)
	var angles:=[.0,-.655,-PI*.5,-PI]
	for i in angles.size():
		var yaw:float=angles[i]
		lens.position.x=-.029*sin(yaw)
		var shot:=await frame(yaw)
		shot.convert(Image.FORMAT_RGB8)
		# Both shoulders can leave the image. Keep the entire crown and
		# the swept tips above the collar inside the frame.
		var bounds:=Rect2i(stage.size/2,Vector2i.ZERO)
		for y in range(0,stage.size.y*3/4,4):
			for x in range(0,stage.size.x,4):
				var colour:=shot.get_pixel(x,y)
				if colour.r-colour.g>.18:bounds=bounds.expand(Vector2i(x,y))
		if bounds.size.x<stage.size.x/2 or not Rect2i(Vector2i.ZERO,stage.size).grow(-8).encloses(bounds):
			push_error("Missing or cropped hair in head view "+str(i)+" "+str(bounds))
			failures+=1
		sheet.blit_rect(shot,Rect2i(Vector2i.ZERO,stage.size),Vector2i(i*stage.size.x,0))
	save_image(sheet,"head")

func bust()->void:
	# Keep the shoulder line, head turn and framing identical across builds
	# so the brow plate, coat opening and goggle fit can be compared.
	stage.size=Vector2i(1440,1224)
	var rig=actor.pose
	rig.portrait_mood=-1.
	rig.portrait_turn=.24
	rig._turn(rig.bones.Head,Vector3.UP,-.32)
	rig._turn(rig.bones.Head,Vector3.RIGHT,.13)
	rig._clear_collar()
	for i in 60:rig._expression(1./60.,true)
	lens.size=.896
	lens.position=Vector3(.018,1.512,-4.)
	await frame(-.353)
	save_image(await frame(-.353),"bust")

func expressions()->void:
	# Use the running pose driver rather than hand-setting morph weights.
	# The first row exercises the studio. The second uses field actions.
	var rig=actor.pose
	stage.size=Vector2i(800,896)
	stage.find_world_3d().environment.background_color=Color("#c6b9aa")
	lens.size=.548
	lens.position.y=1.668
	var sheet:=Image.create_empty(2400,1792,false,Image.FORMAT_RGBA8)
	var head:Transform3D=rig.skeleton.get_bone_global_rest(rig.bones.Head)
	head.basis=Basis(Vector3.RIGHT,.085)*head.basis
	rig.skeleton.set_bone_global_pose(rig.bones.Head,head)
	for i in 6:
		var yaw:float=[-.63,.0,.39,-.43,.27,-.75][i]
		rig.portrait_turn=-yaw*.51 if i<3 else INF
		rig.portrait_mood=float(i-1) if i<3 else .0
		actor.cam_yaw=-yaw*.56
		actor.cam_pitch=.094
		actor.ads_t=1. if i==5 else .0
		actor.weapon.drawn=actor.ads_t
		actor.speed=7.1 if i==4 else .0
		rig.blink_time=.0 if i==3 else INF
		for j in (240 if i==5 else 60):rig._expression(1./60.,true)
		lens.position.x=-.089*sin(yaw)
		var shot:=await frame(yaw)
		shot.convert(Image.FORMAT_RGBA8)
		sheet.blit_rect(shot,Rect2i(Vector2i.ZERO,stage.size),Vector2i((i%3)*stage.size.x,(0 if i<3 else stage.size.y)))
	save_image(sheet,"expressions")

func face_luminance(shot:Image,reference:Image=null)->float:
	# The nose, cheeks and eye sockets stay inside this part of the frame.
	var total:=.0
	var samples:=0
	for x in range(140,300,4):
		for y in range(239,355,4):
			var value:=shot.get_pixel(x,y).get_luminance()
			if reference:value=absf(value-reference.get_pixel(x,y).get_luminance())
			total+=value
			samples+=1
	return total/samples

func lighting()->void:
	stage.size=Vector2i(496,512)
	var env:Environment=stage.find_world_3d().environment
	env.background_color=Color("#918376")
	env.ambient_light_energy=.407
	lens.size=.422
	lens.position=Vector3(.0,1.71,-4.)
	var rig=actor.pose
	var skel:Skeleton3D=rig.skeleton
	skel.set_bone_global_pose(rig.bones.Head,skel.get_bone_global_rest(rig.bones.Head))
	actor.ads_t=.0
	actor.weapon.drawn=.0
	actor.speed=.0
	rig.blink_time=INF
	rig.portrait_turn=.14
	rig.portrait_mood=-.56
	rig._turn(rig.bones.Head,Vector3.UP,-.14)
	rig._turn(rig.bones.Head,Vector3.RIGHT,.077)
	rig._clear_collar()
	for i in 67:rig._expression(1./60.,true)
	var keys:Array=stage.find_children("*","DirectionalLight3D",false,false)
	if keys.size()!=3:
		failures+=1
		return
	var sun:DirectionalLight3D=keys[0]
	sun.light_energy=3.4
	keys[1].light_energy=.06
	keys[2].light_energy=.32
	var sheet:=Image.create_empty(496*4,512*2,false,Image.FORMAT_RGB8)
	var darkest:=1.
	var brightest:=.0
	const YAW:=-.38
	for i in 8:
		var a:float=deg_to_rad(-113.+i*33.)
		sun.look_at(-Vector3(sin(a),.723,-cos(a)))
		await frame(YAW)
		var shot:=await frame(YAW)
		shot.convert(Image.FORMAT_RGB8)
		sheet.blit_rect(shot,Rect2i(Vector2i.ZERO,stage.size),Vector2i((i%4)*stage.size.x,floori(float(i)/4.)*stage.size.y))
		var light:=face_luminance(shot)
		darkest=minf(light,darkest)
		brightest=maxf(light,brightest)
		if i==2:
			# Turn the body under a stationary head. At this grazing angle
			# a lighting frame tied to the torso visibly drifts across the face.
			var bone:int=rig.bones.Head
			var head:=skel.get_bone_global_pose(bone)
			var rot:=Transform3D(Basis(Vector3.UP,-.51),Vector3.ZERO)
			skel.set_bone_global_pose(bone,rot*head)
			await frame(YAW+.51)
			var fixed:=await frame(YAW+.51)
			skel.set_bone_global_pose(bone,head)
			var drift:=face_luminance(shot,fixed)
			print("Fixed head mean luminance change ",drift)
			if drift>1./255.:failures+=1
	print("Key light face range ",darkest," .. ",brightest)
	if brightest-darkest<.125 or darkest<.06:failures+=1
	save_image(sheet,"lighting")

func capture()->void:
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--shot-dir="):folder=arg.trim_prefix("--shot-dir=")
	if folder.is_empty() or DirAccess.make_dir_recursive_absolute(folder)!=OK or DisplayServer.get_name()=="headless":
		push_error("Turnaround requires a graphics device and a capture directory")
		quit(1)
		return
	prepare()
	await process_frame
	for i in 3:await frame(0.)
	var sheet:=Image.create_empty(stage.size.x*3,stage.size.y,false,Image.FORMAT_RGBA8)
	var labels:=["front","left","back","right"]
	for i in 4:
		var shot:=await frame(-PI*.5*i)
		shot.convert(Image.FORMAT_RGBA8)
		check_frame(shot,labels[i])
		save_image(shot,labels[i])
		if i<3:sheet.blit_rect(shot,Rect2i(Vector2i.ZERO,stage.size),Vector2i(i*stage.size.x,0))
	save_image(sheet,"turnaround")
	await head_views()
	await bust()
	await expressions()
	await lighting()
	print("TURNAROUND failures=",failures)
	quit(int(failures>0))
