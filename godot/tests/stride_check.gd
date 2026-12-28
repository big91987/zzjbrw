extends SceneTree

## Static skinning and contact inspection. Sample the shipping clips on
## the driver rig without a game, a camera, simulated input or a physics tick.
var failures:=0

func _initialize()->void:
	check.call_deferred()

func check()->void:
	var actor=load("res://scripts/foot_controller.gd").new()
	root.add_child(actor)
	root.add_child(actor.feet.trail)
	actor._fit_driver()
	var rig=actor.pose
	rig.active=false
	var skeleton:Skeleton3D=rig.skeleton
	var soles:=[PackedVector3Array(),PackedVector3Array()]
	var boots:Mesh=actor.boots.mesh
	var skin:Skin=actor.boots.skin
	for index in boots.get_surface_count():
		var data:=boots.surface_get_arrays(index)
		var vertices:PackedVector3Array=data[Mesh.ARRAY_VERTEX]
		var weights:PackedFloat32Array=data[Mesh.ARRAY_WEIGHTS]
		var joints:PackedInt32Array=data[Mesh.ARRAY_BONES]
		for k in vertices.size():
			var v:=vertices[k]
			if v.y>.022:continue
			var side:=int(v.x<0.)
			var ankle:int=rig.leg_lengths[side].c
			var rigid:=.0
			for j in 4:
				var bind:=joints[k*4+j]
				var name_in_skin:=skin.get_bind_name(bind)
				if name_in_skin==skeleton.get_bone_name(ankle) or (name_in_skin.is_empty() and skin.get_bind_bone(bind)==ankle):
					rigid+=weights[k*4+j]
			if rigid<.998:failures+=1
			soles[side].append(v)
	for side in 2:
		if soles[side].size()<32:failures+=1
	print("Outsole vertices ",soles[0].size()," / ",soles[1].size()," non-rigid ",failures)
	var walk=actor.feet
	var animation:AnimationPlayer=actor.anim_player
	var total:=0
	for clip in [["Walk_Loop",actor.WALK_SPEED],["Jog_Fwd_Loop",3.9],["Sprint_Loop",7.1]]:
		actor.speed=clip[1]
		animation.play(clip[0],0.)
		walk.blend=1.
		walk.cadence(clip[1])
		for grade:float in [-.32,.0,.32]:
			var floor_normal:=Vector3(.0,1.,grade).normalized()
			var toes:=Vector3.FORWARD.slide(floor_normal).normalized()
			var basis:=Basis(floor_normal.cross(toes),floor_normal,toes)
			var lean:=.0
			var inclination:=.0
			var nod:=.0
			var hand_gap:=INF
			var swing:=[INF,-INF]
			var low:=INF
			var high:=-INF
			var pivot_travel:=.0
			var planted:=0
			for reverse:bool in [true,false]:
				var locks:=[Vector3.INF,Vector3.INF]
				for frame in 64:
					total+=1
					walk.phase=float(frame)/64.
					skeleton.reset_bone_poses()
					animation.seek(animation.current_animation_length*walk.clip_position(clip[0],reverse),true)
					for i in 2:
						var p:float=walk._fraction(i)
						var forward:float=walk.reach(p)*(-1. if reverse else 1.)
						var at:=Vector3(-.105 if not i else .105,forward*grade,-forward)
						var plane:=Transform3D(basis,at)
						walk.planted[i]=p<=walk.duty
						walk.ankle[i]=walk.pose_at(plane,p,reverse)
					rig._process_modification_with_delta(.0166667)
					if grade==.0 and not reverse:
						var spine:=skeleton.get_bone_global_pose(rig.bones.Neck).origin-skeleton.get_bone_global_pose(rig.bones.Hips).origin
						lean=maxf(lean,absf(rad_to_deg(atan2(spine.z,spine.y))))
						var head:=skeleton.get_bone_global_pose(rig.bones.Head).basis*skeleton.get_bone_global_rest(rig.bones.Head).basis.inverse()
						inclination=maxf(inclination,absf(rad_to_deg(atan2(head.x.y,head.y.y))))
						nod=maxf(nod,absf(rad_to_deg(asin(clampf(head.z.y,-1.,1.)))))
						for i in 2:
							var knee:=skeleton.get_bone_global_pose(rig.leg_lengths[i].b).origin
							var wrist:=skeleton.get_bone_global_pose(rig.arm_lengths[i].c).origin
							var shoulder:=skeleton.get_bone_global_pose(rig.arm_lengths[i].a).origin
							hand_gap=minf(hand_gap,wrist.distance_to(knee))
							swing[0]=minf(swing[0],wrist.z-shoulder.z)
							swing[1]=maxf(swing[1],wrist.z-shoulder.z)
					for i in 2:
						if not walk.planted[i]:
							locks[i]=Vector3.INF
							continue
						planted+=1
						var joint:int=rig.leg_lengths[i].c
						var ankle:=skeleton.get_bone_global_pose(joint)
						var model:=skeleton.global_transform*ankle*skeleton.get_bone_global_rest(joint).affine_inverse()
						var bottom:=INF
						for v:Vector3 in soles[i]:
							bottom=minf(bottom,floor_normal.dot(model*v))
						low=minf(low,bottom)
						high=maxf(high,bottom)
						var distance_now:float=walk.phase*2.*walk.span*(-1. if reverse else 1.)
						var world_pos:=skeleton.to_global(ankle.origin)+Vector3(0.,distance_now*grade,-distance_now)
						if not locks[i].is_finite():locks[i]=world_pos
						pivot_travel=maxf(pivot_travel,(world_pos-locks[i]).slide(floor_normal).length())
			print("%s slope %+.2f   sole %.4f .. %.4f   ankle %.4f   support %d"%[clip[0],grade,low,high,pivot_travel,planted])
			if planted<45 or low<-.002 or high>.004 or pivot_travel>.039:failures+=1
			if grade==.0:
				var spm:float=60.*actor.speed/walk.span
				print("Gait %s steps/min %.1f lean %.1f deg hand/knee %.3f swing %.3f..%.3f"%[clip[0],spm,lean,hand_gap,swing[0],swing[1]])
				print("Gaze %s pitch %.1f roll %.1f deg"%[clip[0],nod,inclination])
				if nod>9. or inclination>6.:failures+=1
				if hand_gap<.15 or lean>23. or swing[0]>-.072 or swing[1]<.137 or spm>226.:failures+=1
				if clip[0]=="Walk_Loop" and (lean>8. or spm>149.):failures+=1
	actor.speed=.0
	print("Sampled poses ",total)
	sleeve_fit(actor,rig)
	blink_poses(rig)
	orbit_poses(actor,rig)
	expression_poses(actor,rig)
	collar_poses(actor,rig)
	studio_poses(actor,rig,soles)
	swim_poses(actor,rig)
	ladder_poses(actor,rig,soles)
	print("STRIDE failures=",failures)
	quit(1 if failures else 0)

func sleeve_fit(actor,rig)->void:
	# Test the fitted jacket and the actual accessory surfaces in bind
	# space. Cloth inside the two straps must stay on the same bone.
	var skel:Skeleton3D=rig.skeleton
	var mesh:ArrayMesh=rig.face.mesh
	var skin:Skin=rig.face.skin
	var cloth:Array
	for j in mesh.get_surface_count():
		if mesh.surface_get_material(j).resource_name.contains("suit"):
			cloth=mesh.surface_get_arrays(j)
	if cloth.is_empty():
		failures+=1
		return
	var points:PackedVector3Array=cloth[Mesh.ARRAY_VERTEX]
	var joints:PackedInt32Array=cloth[Mesh.ARRAY_BONES]
	var weights:PackedFloat32Array=cloth[Mesh.ARRAY_WEIGHTS]
	for fit in [["UpperArm.R","SleeveBadge",.113,.151,.0],["LowerArm.R","Bracer",.164,.231,.028]]:
		var bone:=skel.find_bone(fit[0])
		var rest:=skel.get_bone_global_rest(bone)
		var kit:MeshInstance3D=actor.model_root.find_child(fit[1],true,false)
		var faces:PackedVector3Array=rest*kit.transform*kit.mesh.get_faces()
		var band:=TriangleMesh.new()
		for vertex in faces.size():faces[vertex]*=1000.
		band.create_from_faces(faces)
		var count:=0
		var outside:=0
		var loose:=0
		for k in points.size():
			var p:=points[k]
			var d:=rest.origin.x-p.x
			if d<fit[2] or d>fit[3]:continue
			var axis:=rest.origin+Vector3(-d,.0,fit[4])
			if not band.intersect_segment(p*1000.,axis*1000.+axis.direction_to(p)*123.):outside+=1
			var rigid:=.0
			for q in 4:
				var bind:=joints[k*4+q]
				var joint:=skin.get_bind_name(bind)
				if joint==fit[0] or (joint.is_empty() and skin.get_bind_bone(bind)==bone):
					rigid+=weights[k*4+q]
			if rigid<.998:loose+=1
			count+=1
		print(fit[1]," sleeve points=",count," outside=",outside," loose=",loose)
		if count<24 or outside+loose>0:failures+=1

func blink_poses(rig)->void:
	# Test the imported blend shape from three viewing angles. Matching lash
	# edges alone cannot detect an iris protruding through the closed lid.
	var mesh:ArrayMesh=rig.face.mesh
	var skin:=-1
	var eyes:=-1
	for j in mesh.get_surface_count():
		match mesh.surface_get_material(j).resource_name:
			"Hunter skin":skin=j
			"Hunter eyes":eyes=j
	if min(skin,eyes,rig.blink)<0:
		failures+=1
		return
	var rest:=mesh.surface_get_arrays(skin)
	var open:PackedVector3Array=rest[Mesh.ARRAY_VERTEX]
	var shut:PackedVector3Array=mesh.surface_get_blend_shape_arrays(skin)[rig.blink][Mesh.ARRAY_VERTEX]
	var faces:PackedInt32Array=rest[Mesh.ARRAY_INDEX]
	var eye:=mesh.surface_get_arrays(eyes)
	var vertices:PackedVector3Array=eye[Mesh.ARRAY_VERTEX]
	var uv:PackedVector2Array=eye[Mesh.ARRAY_TEX_UV]
	var iris:Array[PackedVector3Array]=[PackedVector3Array(),PackedVector3Array()]
	for j in vertices.size():
		if uv[j].distance_to(Vector2(.5,.5))<.146:
			iris[int(vertices[j].x>.0)].append(vertices[j]*1000.)
	if mini(iris[0].size(),iris[1].size())<16:
		failures+=1
		return
	# Test in mm. At world scale the thin eyelid triangles fall below
	# the engine's ray/triangle intersection tolerance.
	for fraction:float in [.0,.5,1.]:
		var points:=PackedVector3Array()
		points.resize(faces.size())
		for j in faces.size():
			var k:=faces[j]
			points[j]=open[k].lerp(shut[k],fraction)*1000.
		var lids:=TriangleMesh.new()
		lids.create_from_faces(points)
		var visible:=PackedFloat32Array()
		for pupil in iris:
			for angle:float in [-.72,.0,.72]:
				var count:=0
				var view:=Vector3(sin(angle),.0,cos(angle))
				for p in pupil:
					if not lids.intersect_segment(p+view*250.,p):count+=1
				var ratio:=float(count)/pupil.size()
				visible.append(ratio)
				if fraction==.0 and ratio<.82:failures+=1
				if fraction==.5 and (ratio<.08 or ratio>.69):failures+=1
				if fraction==1. and count!=0:failures+=1
		print("Blink ",fraction," visible iris ",visible)

func orbit_poses(actor,rig)->void:
	# One full orbit at a fixed point in the idle clip isolates the motion
	# of the neck and eyes from breathing and the motion of the shoulders.
	var skel:Skeleton3D=rig.skeleton
	var player:AnimationPlayer=actor.anim_player
	player.play("Idle_Loop",.0)
	actor.feet.blend=.0
	var rest:=skel.get_bone_global_rest(rig.bones.Head).basis.inverse()
	var last:=.0
	var neck_step:=.0
	var eye_step:=.0
	for degrees in range(0,361,2):
		actor.cam_yaw=actor.yaw+deg_to_rad(degrees)
		skel.reset_bone_poses()
		player.seek(.2,true)
		var prior:float=rig.eye_shift.x
		rig._process_modification_with_delta(1./60.)
		var forward:Vector3=(skel.get_bone_global_pose(rig.bones.Head).basis*rest).z
		var heading:=atan2(forward.x,forward.z)
		if degrees>0:
			neck_step=maxf(neck_step,absf(angle_difference(last,heading)))
			eye_step=maxf(eye_step,absf(prior-rig.eye_shift.x))
		if degrees==90 or degrees==270:
			var side:=1. if degrees==90 else -1.
			if heading*side<.3 or rig.eye_shift.x*side<2.:failures+=1
		if degrees==180 and (absf(heading)>.07 or absf(rig.eye_shift.x)>.25):failures+=1
		last=heading
	actor.cam_yaw=actor.yaw
	print("Orbit 2 deg   largest head step %.3f deg   iris step %.3f mm"%[rad_to_deg(neck_step),eye_step])
	if rad_to_deg(neck_step)>2. or eye_step>.25:failures+=1

func expression_poses(actor,rig)->void:
	var face:MeshInstance3D=rig.face
	var mesh:ArrayMesh=face.mesh
	var skull:Vector3=rig.skeleton.get_bone_global_rest(rig.bones.Head).origin
	# Inspect the actual imported lip loops. Both start closed and the
	# lower lip must move away from the upper lip in three dimensions.
	var separation:=.0
	for j in mesh.get_surface_count():
		if mesh.surface_get_material(j).resource_name!="Hunter skin":continue
		var rest:PackedVector3Array=mesh.surface_get_arrays(j)[Mesh.ARRAY_VERTEX]
		var jaw:PackedVector3Array=mesh.surface_get_blend_shape_arrays(j)[rig.shapes.JawOpen][Mesh.ARRAY_VERTEX]
		var gap:=[INF,-INF]
		for k in rest.size():
			var p:=rest[k]-skull
			if absf(p.x)>.003 or absf(p.y+.024)>.001 or p.z<.09:continue
			gap[0]=minf(gap[0],jaw[k].y)
			gap[1]=maxf(gap[1],jaw[k].y)
		separation=gap[1]-gap[0]
	if separation<.009 or separation>.016:failures+=1
	rig.next_glance=INF
	rig.blink_time=INF
	rig.fixation=Vector2.ZERO
	for hz in [30,60,120]:
		var dt:=1./float(hz)
		# A change of expression must pass through a relaxed brow before
		# the smile reaches the cheeks. Compare at the same time, not tick.
		rig.portrait_turn=.0
		rig.portrait_mood=-1.
		for tick in hz:rig._expression(dt,true)
		if face.get_blend_shape_value(rig.shapes.Knit)<.9:failures+=1
		rig.portrait_mood=1.
		for tick in roundi(.1*hz):rig._expression(dt,true)
		var brow:=face.get_blend_shape_value(rig.shapes.Knit)
		var smile:=face.get_blend_shape_value(rig.shapes.Smile)
		for tick in hz:rig._expression(dt,true)
		print("Portrait %d Hz    100 ms knit %.3f smile %.3f"%[hz,brow,smile])
		if brow>.5 or smile<.28 or smile>.432 or face.get_blend_shape_value(rig.shapes.Smile)<.69:failures+=1
		rig.portrait_turn=INF
		rig.portrait_mood=.0
		actor.weapon.drawn=1.
		actor.ads_t=1.
		for tick in hz:rig._expression(dt,true)
		if face.get_blend_shape_value(rig.shapes.Squint)<.44 or face.get_blend_shape_value(rig.shapes.Knit)<.84:failures+=1
		rig.blink_time=rig.time
		rig._expression(dt,true)
		if face.get_blend_shape_value(rig.blink)<.999 or face.get_blend_shape_value(rig.shapes.Squint)>.001:failures+=1
		rig.blink_time=INF
		actor.weapon.drawn=.0
		actor.ads_t=.0
		actor.speed=7.1
		var peak:=.0
		for tick in 2*hz:
			rig._expression(dt,true)
			peak=maxf(peak,face.get_blend_shape_value(rig.shapes.JawOpen))
		actor.speed=.0
		rig._expression(dt,true)
		var recovery:=face.get_blend_shape_value(rig.shapes.JawOpen)
		for tick in 7*hz:rig._expression(dt,true)
		var relaxed:=face.get_blend_shape_value(rig.shapes.JawOpen)
		print("Expression %d Hz    lip gap %.2f mm   running %.3f   stop %.3f   rest %.3f"%[hz,1000.*separation,peak,recovery,relaxed])
		if peak<.45 or recovery<.14 or relaxed>.025:failures+=1

func collar_poses(actor,rig)->void:
	# In the chest's bind frame the upper collar and goggles are rigid.
	# Cast out from inside the skull to both jaw shapes, allowing 2 mm
	# beyond the skin for the outline. Like blink_poses, work in mm.
	var skel:Skeleton3D=rig.skeleton
	var head:=skel.get_bone_global_rest(rig.bones.Head)
	var chest:=skel.get_bone_global_rest(rig.bones.Chest)
	var faces:=PackedVector3Array()
	var samples:=PackedVector3Array()
	var mesh:Mesh=rig.face.mesh
	for j in mesh.get_surface_count():
		var part:=mesh.surface_get_arrays(j)
		var p:PackedVector3Array=part[Mesh.ARRAY_VERTEX]
		match mesh.surface_get_material(j).resource_name:
			"Field wear":
				# Coincident edges must share weights when a sleeve moves.
				var seams:={}
				var joints:PackedInt32Array=part[Mesh.ARRAY_BONES]
				var weights:PackedFloat32Array=part[Mesh.ARRAY_WEIGHTS]
				for k in p.size():
					if p[k].y<head.origin.y-.21 or p[k].z<.04 or absf(p[k].x)>.19:continue
					var bind:=[joints.slice(k*4,k*4+4),weights.slice(k*4,k*4+4)]
					if seams.has(p[k]) and seams[p[k]]!=bind:failures+=1
					seams[p[k]]=bind
				var indices:PackedInt32Array=part[Mesh.ARRAY_INDEX]
				for k in range(0,indices.size(),3):
					if absf(p[indices[k]].x)>.24:continue
					var high:=maxf(p[indices[k]].y,maxf(p[indices[k+1]].y,p[indices[k+2]].y))
					if high<head.origin.y-.158:continue
					for n in 3:faces.append(p[indices[k+n]]*1000.)
			"Hunter skin":
				var jaw:PackedVector3Array=mesh.surface_get_blend_shape_arrays(j)[rig.shapes.JawOpen][Mesh.ARRAY_VERTEX]
				var uv:PackedVector2Array=part[Mesh.ARRAY_TEX_UV]
				for k in range(0,p.size(),7):
					var v:=p[k]-head.origin
					if uv[k].y<.2 or v.y>.01 or v.z<.012:continue
					samples.append(p[k])
					samples.append(jaw[k])
	if faces.is_empty() or samples.is_empty():
		failures+=1
		return
	var glasses:MeshInstance3D=actor.model_root.find_child("Goggles",true,false)
	for v in glasses.mesh.get_faces():faces.append(chest*glasses.transform*v*1000.)
	var collar:=TriangleMesh.new()
	collar.create_from_faces(faces)
	var data=root.get_node("GameData")
	var hits:=0
	var count:=0
	for clip in ["Idle_Loop","Pistol_Idle_Loop"]:
		data.weapon_drawn=clip=="Pistol_Idle_Loop"
		actor.weapon.drawn=float(data.weapon_drawn)
		actor.ads_t=actor.weapon.drawn
		actor.anim_player.play(clip,.0)
		for frame in 6:
			actor.crouch=1. if frame>=3 else .0
			for pitch:float in [-actor.PITCH_LIMIT,-.96,-.58,.0,actor.PITCH_LIMIT]:
				actor.cam_pitch=pitch
				for yaw:float in [-.66,-.42,-.25,.0,.25,.42,.66]:
					actor.cam_yaw=actor.yaw+yaw
					rig.head_turn=rig._look_yaw(.657)*.67
					skel.reset_bone_poses()
					actor.anim_player.seek(actor.anim_player.current_animation_length*(frame%3)/3.,true)
					rig._process_modification_with_delta(1./60.)
					var to_chest:=chest*skel.get_bone_global_pose(rig.bones.Chest).affine_inverse()
					var pose:=to_chest*skel.get_bone_global_pose(rig.bones.Head)*head.affine_inverse()
					var origin:=pose*(head.origin+Vector3(.0,.0,.046))*1000.
					for sample in samples:
						var point:=pose*sample*1000.
						if collar.intersect_segment(origin,point+origin.direction_to(point)*2.):
							hits+=1
							break
					count+=1
	print("Collar poses=",count," obstructed=",hits," jaw samples=",samples.size())
	if hits:failures+=1
	data.weapon_drawn=false
	actor.weapon.drawn=.0
	actor.ads_t=.0
	actor.crouch=.0
	actor.cam_pitch=.0
	actor.cam_yaw=actor.yaw

func studio_poses(actor,rig,soles)->void:
	var skel:Skeleton3D=rig.skeleton
	var player:AnimationPlayer=actor.anim_player
	player.play("Idle_Loop",.0)
	var reach:=.0
	var ground:=INF
	var pedal:=INF
	var wrist_gap:=INF
	var positions:=0
	# The little brass pedal is 45 cm to the sitter's right. Measure the
	# boot against its real sloping top, not a convenient horizontal plane.
	var mount:=Transform3D(Basis(Vector3.UP,.0277),Vector3(-11.843,.128,-3.151))
	var release:=Transform3D(Basis(Vector3.UP,.316)*Basis(Vector3.RIGHT,.31),
		Vector3(-12.294,.318,-2.753))
	for step in range(-4,5):
		rig.portrait_turn=step*.469/4.
		for i in 24:
			positions+=1
			skel.reset_bone_poses()
			player.seek(player.current_animation_length*i/24.,true)
			rig._portrait()
			reach=maxf(reach,maxf(rig.sole_error,rig.grip_error))
			for side in 2:
				var knee:=skel.get_bone_global_pose(rig.leg_lengths[side].b).origin
				var wrist:=skel.get_bone_global_pose(rig.arm_lengths[side].c).origin
				wrist_gap=minf(wrist_gap,wrist.distance_to(knee))
				if i!=0:continue
				var ankle:int=rig.leg_lengths[side].c
				var boot:=mount*skel.get_bone_global_pose(ankle)*skel.get_bone_global_rest(ankle).affine_inverse()
				for v:Vector3 in soles[side]:
					var p:=boot*v
					if not side:ground=minf(ground,p.y-.128)
					else:
						var local:=release.affine_inverse()*p
						if absf(local.x)<.101 and absf(local.z)<.14:pedal=minf(pedal,local.y-.021)
	print("STUDIO poses=",positions," reach=",reach," palm=",wrist_gap," sole=",ground," pedal=",pedal)
	if reach>.007 or wrist_gap<.102 or absf(ground)>.012 or absf(pedal)>.012:failures+=1
	rig.portrait_turn=INF

func swim_poses(actor,rig)->void:
	var skeleton:Skeleton3D=rig.skeleton
	var anim:AnimationPlayer=actor.anim_player
	anim.play("Idle_Loop",.0)
	actor.swim.blend=1.
	for propulsion:float in [.0,.5,1.]:
		var low:=INF
		var high:=-INF
		var largest:=.0
		var span:=.0
		actor.swim.drive=propulsion
		for sample in 96:
			var t:=sample/96.
			skeleton.reset_bone_poses()
			anim.seek(anim.current_animation_length*t,true)
			actor.swim.phase=t
			rig._swim(actor.swim)
			var head:=skeleton.get_bone_global_pose(rig.bones.Head)
			low=minf(low,head.origin.y-actor.swim.DRAFT)
			high=maxf(high,head.origin.y-actor.swim.DRAFT)
			for segment:Dictionary in rig.arm_lengths+rig.leg_lengths:
				var a:=skeleton.get_bone_global_pose(segment.a)
				var b:=skeleton.get_bone_global_pose(segment.b)
				var c:=skeleton.get_bone_global_pose(segment.c)
				if not c.is_finite() or absf(c.basis.determinant()-1.)>.002:failures+=1
				largest=maxf(largest,absf(a.origin.distance_to(b.origin)-segment.upper))
				largest=maxf(largest,absf(b.origin.distance_to(c.origin)-segment.lower))
			var left:=skeleton.get_bone_global_pose(rig.arm_lengths[0].c).origin
			var right:=skeleton.get_bone_global_pose(rig.arm_lengths[1].c).origin
			span=maxf(span,left.x-right.x)
			if left.x-right.x<.041:failures+=1
		print("Swim %.1f   head above surface %.3f .. %.3f   maximum span %.3f   limb error %.5f"%[propulsion,low,high,span,largest])
		if low<.095 or high>.374 or largest>.001 or span<.816:failures+=1

func ladder_poses(actor,rig,soles)->void:
	var place:=Node3D.new()
	root.add_child(place)
	place.position=Vector3(-140.25,9.282,207.12)
	var climb=actor.ladder
	climb.locate(place,.8)
	climb.mount=1.
	actor.model_root.rotation.y=climb.yaw
	var skeleton:Skeleton3D=rig.skeleton
	var animation:AnimationPlayer=actor.anim_player
	var palm:=.0
	var toe:=.0
	var worst:=.0
	var worst_arm:=.0
	var worst_boot:=.0
	# Include the nose, hair and brow plate in the head's swept volume.
	var plate:MeshInstance3D=actor.model_root.find_child("BrowPlate",true,false)
	var head:=PackedVector3Array()
	var bind_head:=skeleton.get_bone_global_rest(rig.bones.Head).affine_inverse()
	for j in rig.face.mesh.get_surface_count():
		var vertices:PackedVector3Array=rig.face.mesh.surface_get_arrays(j)[Mesh.ARRAY_VERTEX]
		for p in vertices:
			if p.y>1.564:head.append(bind_head*p)
	if head.size()<1000:failures+=1
	for j in plate.mesh.get_surface_count():
		head.append_array(plate.transform*plate.mesh.surface_get_arrays(j)[Mesh.ARRAY_VERTEX])
	var hands:=grips(actor,rig)
	var boot_gap:=[INF,-INF]
	var headroom:=INF
	var nearest:=INF
	var farthest:=-INF
	for step_number in 384:
		climb.travel=step_number*climb.PITCH/12.
		actor.position=climb.sample(climb.travel)
		skeleton.reset_bone_poses()
		animation.seek(fposmod(step_number*.034,animation.current_animation_length),true)
		rig._rungs(climb)
		var transfer:=place.global_transform.affine_inverse()*skeleton.global_transform
		if climb.travel<climb.height-1.211:
			var cap:=transfer*skeleton.get_bone_global_pose(rig.bones.Head)
			for point in cap*head:
				var dy:float=fposmod(point.y+.039+climb.PITCH*.5,climb.PITCH)-climb.PITCH*.5
				headroom=minf(headroom,sqrt(point.z*point.z+dy*dy)-.018)
		if rig.grip_error>palm:
			palm=rig.grip_error
			worst_arm=climb.travel
		if rig.sole_error>toe:
			toe=rig.sole_error
			worst_boot=climb.travel
		if climb.travel>=climb.height-.18:continue
		# While one side swings the other hand must still meet a rung.
		var anchor:=INF
		for i in 2:
			var seat:Vector3=climb.hold(i,false)
			if seat.z>-.1791:
				var foot:int=rig.leg_lengths[i].c
				var plant:=transfer*skeleton.get_bone_global_pose(foot)*skeleton.get_bone_global_rest(foot).affine_inverse()
				var gap:=INF
				for point in plant*soles[i]:
					var dy:float=point.y-seat.y+.099
					gap=minf(gap,sqrt(point.z*point.z+dy*dy)-.018)
				boot_gap[0]=minf(boot_gap[0],gap)
				boot_gap[1]=maxf(boot_gap[1],gap)
			var p:Vector3=climb.hold(i,true)
			if p.y>-.071:continue
			if climb.pressure(i)>.86 and p.z>-.0871:
				var bind:int=rig.arm_lengths[i].c
				var wrist:=transfer*skeleton.get_bone_global_pose(bind)*skeleton.get_bone_global_rest(bind).affine_inverse()
				var gap:=INF
				for point in wrist*hands[i]:
					var dy:=point.y-p.y+.0322
					gap=minf(gap,sqrt(dy*dy+point.z*point.z)-.018)
				nearest=minf(nearest,gap)
				farthest=maxf(farthest,gap)
			var offset:=absf(fposmod(p.y+.0068+.5*climb.PITCH,climb.PITCH)-.5*climb.PITCH)
			anchor=minf(anchor,offset+absf(p.z+.087))
		if anchor<INF and climb.travel<climb.height-1.872:worst=maxf(worst,anchor)
	print("Ladder   reach %.4f at %.3f    foot %.4f at %.3f    support %.4f"%[palm,worst_arm,toe,worst_boot,worst])
	print("Ladder   face clearance %.5f    palm gap %.5f .. %.5f"%[headroom,nearest,farthest])
	if nearest<-.003 or farthest>.003 or headroom<.018:failures+=1
	print("Ladder   boot gap %.5f .. %.5f"%boot_gap)
	if boot_gap[0]<-.002 or boot_gap[1]>.002:failures+=1
	if palm>.002 or toe>.002 or worst>.002:failures+=1
	place.free()

func grips(actor,rig)->Array[PackedVector3Array]:
	var result:Array[PackedVector3Array]=[PackedVector3Array(),PackedVector3Array()]
	var mesh:ArrayMesh=actor.jacket.mesh
	for side in 2:
		if rig.curl[side]<0 or rig.jacket_curl[side]<0:
			failures+=1
			continue
		for j in mesh.get_surface_count():
			if not mesh.surface_get_material(j).resource_name.ends_with("_male"):continue
			var open:PackedVector3Array=mesh.surface_get_arrays(j)[Mesh.ARRAY_VERTEX]
			var closed:PackedVector3Array=mesh.surface_get_blend_shape_arrays(j)[rig.jacket_curl[side]][Mesh.ARRAY_VERTEX]
			for i in open.size():
				if (open[i].x if side==0 else -open[i].x)<absf(rig.skeleton.get_bone_global_rest(rig.arm_lengths[side].c).origin.x)-.002:continue
				result[side].append(open[i].lerp(closed[i],.861))
		if result[side].size()<500:failures+=1
	return result
