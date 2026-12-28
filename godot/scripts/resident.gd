extends "res://scripts/limb_ik.gd"

## Lightweight facial animation and eye contact layered over the shared body clips.
const PlayerCamera:=preload("res://scripts/player_camera.gd")
var face:MeshInstance3D
var neck:= -1
var head:= -1
var feet:=PackedInt32Array()
var blink:= -1
var greeting:= -1
var lips:= -1
var time:=0.
var next_blink:=2.
var attention:=0.
var look:=Vector2.ZERO
var rng:=RandomNumberGenerator.new()
var talk_left:=0.
var greeted:=false
var gesture_at:=0.
var idle_arms:={}
var lead:=1

# Offset from the middle of the shoulders and inclination of the handle.
# The wrench points up. Buckets hang to the side. The spindle rack rests
# in front of the hip so the worker can see her thread.
const CARRY:={
	"mary":Vector4(.353,-.414,.126,-.066),
	"machinist":Vector4(.241,-.273,.411,-1.078),
	"hunter":Vector4(.218,-.218,.393,-1.069),
	"collier":Vector4(.315,-.381,.286,-.122),
	"baker":Vector4(.342,-.36,.213,-.054),
	"weaver":Vector4(.281,-.285,.363,-.198),
	"irrigator":Vector4(.368,-.446,.115,-.035),
	"drover":Vector4(.37,-.493,.08,-.049),
	"salvor":Vector4(.425,-.372,.254,-.098)
}
var tool:MeshInstance3D
var arm:Dictionary
var hold:Vector4
var hand_sign:=1.
var palm:Basis
var grasp:Vector3
var swing:=.0
var reach_error:=.0

func setup(mesh:MeshInstance3D,seed_value:int)->void:
	face=mesh
	skeleton=get_skeleton()
	var skel:=skeleton
	neck=skel.find_bone("Neck")
	head=skel.find_bone("Head")
	feet=PackedInt32Array([skel.find_bone("Foot.L"),skel.find_bone("Foot.R")])
	blink=face.find_blend_shape_by_name("Blink")
	greeting=face.find_blend_shape_by_name("Welcome")
	lips=face.find_blend_shape_by_name("Speak")
	assert(head>=0 and neck>=0 and blink>=0 and lips>=0 and greeting>=0)
	rng.seed=seed_value
	next_blink=rng.randf_range(.8,4.4)
	lead=-1 if seed_value%2 else 1

func carry(piece:MeshInstance3D)->void:
	tool=piece
	var role:=String(piece.name).get_slice("_",0)
	var side:=String(piece.name).get_slice("_",1)
	hold=CARRY[role]
	hand_sign=1. if side=="L" else -1.
	arm=_limb(["UpperArm","LowerArm","Hand"],"."+side)
	# The fingers close obliquely, from little finger to thumb.
	var axis:=Vector3(.304*hand_sign,.126,1.).normalized()
	var turn:=Basis(Vector3.BACK,-hand_sign*PI*.5)
	palm=Basis(Quaternion(turn*axis,Vector3.BACK))*turn
	grasp=Vector3(.068*hand_sign,-.036,.0)*clampf(arm.lower/.223,.968,1.123)
	piece.owner=null
	skeleton.add_child(piece)
	piece.visibility_range_end=38.
	piece.visibility_range_end_margin=5.
	piece.hide()
	if role=="collier":
		var glow:=OmniLight3D.new()
		glow.position=Vector3(0,-.234,0)
		glow.light_color=Color("#ffb35a")
		glow.omni_range=1.472
		glow.light_energy=.383
		glow.distance_fade_enabled=true
		glow.distance_fade_begin=12.
		glow.distance_fade_length=6.
		piece.add_child(glow)

func _carry(dt:float)->void:
	var shoulder:=skeleton.get_bone_global_pose(arm.a).origin
	var base:=skeleton.get_bone_global_rest(arm.a).origin
	var loose:=skeleton.get_bone_global_pose(arm.c).origin
	# Take the rhythm from the underlying clip. Heavy objects have a short
	# swing and never follow the free hand's conversational gestures.
	var weight:=smoothstep(.301,.476,-hold.y)
	var follow:=clampf(loose.z-shoulder.z-.093,-.26,.26)*lerpf(.094,.353,weight)
	swing=lerpf(swing,follow,1.-exp(-8.17*dt))
	var angle:=hold.w+swing*lerpf(.82,1.68,weight)
	var frame:=Basis(Vector3.UP,-.126*hand_sign)*Basis(Vector3.RIGHT,angle)
	var wrist:=frame*palm
	var centre:=shoulder+Vector3(hold.x*hand_sign-base.x,hold.y+.397*swing*swing,hold.z+swing)
	reach_error=_solve(arm,centre-wrist*grasp,Vector3(hand_sign*.379,-.74,-.613))
	var hand:=skeleton.get_bone_global_pose(arm.c)
	hand.basis=wrist*skeleton.get_bone_global_rest(arm.c).basis
	skeleton.set_bone_global_pose(arm.c,hand)
	tool.transform=Transform3D(frame,hand.origin+wrist*grasp)
	tool.show()

func speak(seconds:float,player:AnimationPlayer)->void:
	talk_left=seconds
	greeted=true
	gesture_at=time
	if idle_arms.is_empty():
		var clip:=player.get_animation("Idle_Loop")
		for idx in clip.get_track_count():
			var path:=clip.track_get_path(idx)
			if path.get_subname_count()!=1:continue
			var bone:=String(path.get_subname(0))
			if bone.get_slice(".",0) in ["UpperArm","LowerArm","Hand"]:
				idle_arms[get_skeleton().find_bone(bone)]=clip.rotation_track_interpolate(idx,.247)

func _gesture(skel:Skeleton3D)->void:
	var phase:=(time-gesture_at)
	var beat:=sin(phase*2.413+1.3*lead)
	for bone:int in idle_arms:
		var side:=1 if skel.get_bone_name(bone).ends_with(".L") else -1
		var bias:=clampf(.461+.286*side*beat-.229*side*lead,.0,.934)
		bias*=smoothstep(.0,.25,phase)*smoothstep(.0,.359,talk_left)
		skel.set_bone_pose_rotation(bone,skel.get_bone_pose_rotation(bone).slerp(idle_arms[bone],bias))

func _process_modification_with_delta(delta:float) -> void:
	if not face or not is_inside_tree():return
	var view:=get_viewport().get_camera_3d()
	if not view:return
	var skel:=get_skeleton()
	var p:=view.global_position
	if view is PlayerCamera:
		p=view.get_parent_node_3d().global_position
	if p.distance_squared_to(skel.global_position)>46.*46.:
		if tool:tool.hide()
		return
	var offset:=skel.to_local(p)-skel.get_bone_global_pose(head).origin
	var range_m:=offset.length()
	var dir:=offset.normalized()
	var facing:=smoothstep(.087,.467,dir.z)*(1.-smoothstep(3.2,6.6,range_m))
	var dt:=minf(float(delta),.091)
	attention=lerpf(attention,facing,1.-exp(-4.4*dt))
	var yaw:=clampf(atan2(dir.x,dir.z),-.941,.941)
	var pitch:=clampf(asin(clampf(dir.y,-1.,1.)),-.27,.414)
	look=look.lerp(Vector2(pitch,yaw)*facing,1.-exp(-7.21*dt))
	time+=dt
	if facing>.83 and not greeted:
		talk_left=rng.randf_range(1.12,2.46)
		greeted=true
	if range_m>5.33:greeted=false
	if time>next_blink+.12:next_blink=time+rng.randf_range(2.09,5.23)
	var shutter:=1.-smoothstep(.009,.086,absf(time-next_blink))
	face.set_blend_shape_value(blink,shutter)
	face.set_blend_shape_value(greeting,.056+attention*(.286+.067*sin(time*3.76)))
	talk_left=maxf(0.,talk_left-dt)
	var voice:=attention*smoothstep(0.,.213,talk_left)*(.18+.101*sin(22.49*time)+.081*sin(14.391*time))
	face.set_blend_shape_value(lips,voice)
	# Allow some motion from the source animation even during a conversation.
	var nod:=sin(time*4.75)*voice*.168
	if talk_left>.0 and not idle_arms.is_empty():_gesture(skel)
	if tool:_carry(dt)
	for bone in [neck,head]:
		var pose:=skel.get_bone_global_pose(bone)
		var rest:=skel.get_bone_global_rest(bone)
		var share:=.36 if bone==neck else 1.
		var target:=Basis.from_euler(Vector3(-look.x*share+nod,look.y*share,0.))*rest.basis
		pose.basis=pose.basis.slerp(target,attention*.834).orthonormalized()
		skel.set_bone_global_pose(bone,pose)
	# Measure both boot soles at the heel and the ball. Imported clips were
	# authored for shorter feet, so the standing contact cannot use a fixed bias.
	var bottom:=INF
	for foot in feet:
		var rest:=skel.get_bone_global_rest(foot)
		var placed:=skel.get_bone_global_pose(foot)*rest.affine_inverse()
		for dz in [-.051,.132]:
			var sole:=placed*Vector3(rest.origin.x,0,rest.origin.z+dz)
			bottom=minf(bottom,sole.y)
	skel.position.y=clampf(-bottom,-.14,.081)
