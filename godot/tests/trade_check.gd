extends SceneTree

## Static samples of the actual workers. No map, controller or running game.
var failures:=0
var poses:=0

func _initialize()->void:
	check.call_deferred()

func check()->void:
	var kit:Node3D=load("res://scripts/weapon_rig.gd").prepared_kit("res://assets/trades.glb")
	var people:={}
	for piece:MeshInstance3D in kit.get_children():
		var role:=String(piece.name).get_slice("_",0)
		if people.has(role):failures+=1
		people[role]=true
		var actor:Node3D=load("res://assets/people/residents/%s.gltf"%role).instantiate()
		root.add_child(actor)
		CharAnimator.resident(actor,role in ["mary","baker","weaver","irrigator"])
		var rig=actor.find_children("*","SkeletonModifier3D",true,false)[0]
		rig.active=false
		var clothes:=CharAnimator.dress([rig.face])
		if clothes.size()!=4:
			push_error("Missing rain material on "+role+" count="+str(clothes.size()))
			failures+=1
		var skins:=0
		for layer in clothes:
			if layer.get_shader_parameter("skin"):skins+=1
			# ShaderMaterial returns null for an untouched shader default.
			# Swimming writes an explicit waterline only on the driver.
			var line:Variant=layer.get_shader_parameter("wet_line")
			if not layer.get_shader_parameter("cloth") is Texture2D or (line!=null and line>=.0):
				push_error("Missing fabric or standing in water: "+role+" "+layer.resource_name)
				failures+=1
		if skins!=1:failures+=1
		kit.remove_child(piece)
		rig.carry(piece)
		inspect(actor,rig,piece)
		actor.free()
	kit.free()
	if people.size()!=9:failures+=1
	print("TRADES failures=",failures," workers=",people.size()," poses=",poses)
	quit(1 if failures else 0)

func inspect(actor:Node3D,rig,piece:MeshInstance3D)->void:
	var skel:Skeleton3D=rig.skeleton
	var player:AnimationPlayer=actor.get_node("UALAnimPlayer")
	var mesh:=piece.mesh
	var points:=PackedVector3Array()
	var cells:={}
	for i in mesh.get_surface_count():
		for p:Vector3 in mesh.surface_get_arrays(i)[Mesh.ARRAY_VERTEX]:
			var cell:=Vector3i((p/.018).floor())
			if cells.has(cell):continue
			cells[cell]=true
			points.append(p)
	var leg:=String(skel.get_bone_name(rig.arm.c)).right(2)
	var hip:=skel.find_bone("UpperLeg"+leg)
	var knee:=skel.find_bone("LowerLeg"+leg)
	var clearance:=INF
	var error:=.0
	var separation:=.0
	var angle:=.0
	for clip in ["Idle_Loop","Walk_Loop","Idle_Talking_Loop","Jog_Fwd_Loop"]:
		player.play(clip,0.)
		for i in 30:
			player.seek(i*player.current_animation_length/30.,true)
			rig._carry(player.current_animation_length/30.)
			var hand:=skel.get_bone_global_pose(rig.arm.c)
			var elbow:=skel.get_bone_global_pose(rig.arm.b)
			var rest:=skel.get_bone_global_rest(rig.arm.c)
			var wrist:=hand.basis*rest.basis.inverse()
			var grip:Vector3=hand.origin+wrist*rig.grasp
			angle=maxf(angle,elbow.origin.direction_to(hand.origin).angle_to(wrist*Vector3.RIGHT*rig.hand_sign))
			error=maxf(error,rig.reach_error)
			separation=maxf(separation,grip.distance_to(piece.position))
			var a:=skel.get_bone_global_pose(hip).origin
			var b:=skel.get_bone_global_pose(knee).origin
			for point in points:
				var probe:=piece.transform*point
				var leg_point:=Geometry3D.get_closest_point_to_segment(probe,a,b)
				clearance=minf(clearance,probe.distance_to(leg_point))
			poses+=1
	print("CARRY ",piece.name," grip_mm=",separation*1000.," reach_mm=",error*1000.," thigh_mm=",clearance*1000.," wrist_deg=",rad_to_deg(angle))
	# 100 mm thigh envelope including work trousers, one cm reach
	# allowance, 1 mm grip contact and less than 60° wrist flexion.
	if clearance<.1 or error>.01 or separation>.001 or angle>PI/3.:failures+=1
