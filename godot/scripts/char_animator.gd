extends RefCounted
class_name CharAnimator

## 将重采样好的 30fps UAL 骨骼动画 JSON (anim_men.json / anim_women.json)
## 构建为 Godot 4 的 AnimationLibrary，支持跨片段融合。

static var _lib_cache := {}

static func resident(actor:Node3D,female:bool,state:="Idle_Loop")->void:
	actor.add_to_group("Residents")
	var player:=attach_animations(actor,female)
	if not player or not player.has_animation(state):
		push_error("Missing pose for "+actor.name)
		return
	var seed_phase:=float(hash(actor.name)%403)/403.
	player.play(state)
	player.seek(seed_phase*player.current_animation_length,true)
	player.speed_scale=.867+seed_phase*.26
	for item in actor.find_children("*","MeshInstance3D",true,false):
		if item.get_blend_shape_count()>0:
			var gaze:=preload("res://scripts/resident.gd").new()
			_find_skeleton(actor).add_child(gaze)
			gaze.setup(item,hash(actor.name))
		item.visibility_range_end=114.
		item.visibility_range_end_margin=8.

# Keep the full figure and the cut-down first-person pieces on the same
# fabric. The player's waterline must never migrate onto a bystander's coat.
static func dress(parts:Array,hunter:=false)->Array[ShaderMaterial]:
	var fabrics:={}
	var clothing:Array[ShaderMaterial]=[]
	for part:MeshInstance3D in parts:
		for i in part.mesh.get_surface_count():
			var m:=part.get_active_material(i) as StandardMaterial3D
			if not m:continue
			var key:=m.resource_name
			var layer:=["Hunter skin","Hunter eyes","Hunter ink","Hunter hair"].find(key)
			if hunter and (key.contains("suit") or key in ["Field wear","shoes_riding"]):layer=4
			if layer>=0:
				if not fabrics.has(m):
					var portrait:=ShaderMaterial.new()
					portrait.resource_name=key
					portrait.shader=preload("res://shaders/hunter.gdshader")
					portrait.set_shader_parameter("layer",layer)
					if layer==4 and m.albedo_texture:
						portrait.set_shader_parameter("woven",true)
						portrait.set_shader_parameter("linen",m.albedo_texture)
					if layer in [0,3,4]:
						var edge:=ShaderMaterial.new()
						edge.shader=preload("res://shaders/hunter_edge.gdshader")
						edge.set_shader_parameter("width",{0:.00149,3:.00171,4:.00138}[layer])
						portrait.next_pass=edge
					fabrics[m]=portrait
					clothing.append(portrait)
				part.set_surface_override_material(i,fabrics[m])
				continue
			var skin:=key.ends_with("_male") or key.ends_with("_female")
			var shoes:=key.begins_with("shoes")
			if not (skin or shoes or key.contains("suit") or key=="Field wear"):continue
			if not fabrics.has(m):
				var mat:=ShaderMaterial.new()
				mat.resource_name=key
				mat.shader=preload("res://shaders/wet_cloth.gdshader")
				mat.set_shader_parameter("cloth",m.albedo_texture)
				mat.set_shader_parameter("dye",m.albedo_color)
				if m.normal_enabled:mat.set_shader_parameter("grain",m.normal_texture)
				if m.ao_enabled:mat.set_shader_parameter("occlusion",m.ao_texture)
				mat.set_shader_parameter("skin",skin)
				var uptake:=.097 if skin else (.237 if shoes else .409)
				mat.set_shader_parameter("finish",Vector4(m.normal_scale if m.normal_enabled else .0,
					.611 if skin else m.roughness,m.metallic,uptake))
				fabrics[m]=mat
				clothing.append(mat)
			part.set_surface_override_material(i,fabrics[m])
	return clothing

static func attach_animations(character_root: Node3D, is_women: bool = false) -> AnimationPlayer:
	var skel := _find_skeleton(character_root)
	if not skel:
		return null

	var json_path := "res://assets/people/anim_women.json" if is_women else "res://assets/people/anim_men.json"
	var skel_rel := String(character_root.get_path_to(skel))
	var cache_key := json_path + "|" + skel_rel

	var lib: AnimationLibrary = _lib_cache.get(cache_key)
	if lib == null:
		lib = _build_library(json_path, skel, skel_rel)
		if lib:
			_lib_cache[cache_key] = lib
	if lib == null:
		return null

	var ap := AnimationPlayer.new()
	ap.name = "UALAnimPlayer"
	character_root.add_child(ap)
	ap.add_animation_library("", lib)
	ap.playback_default_blend_time = 0.16
	if ap.has_animation("Idle_Loop"):
		ap.play("Idle_Loop")
	return ap

static func _build_library(json_path: String, skel: Skeleton3D, skel_rel: String) -> AnimationLibrary:
	if not FileAccess.file_exists(json_path):
		return null
	var f := FileAccess.open(json_path, FileAccess.READ)
	if not f:
		return null
	var parsed = JSON.parse_string(f.get_as_text())
	if not (parsed is Dictionary):
		return null

	var lib := AnimationLibrary.new()
	for clip_name in parsed:
		var clip: Dictionary = parsed[clip_name]
		var dur: float = float(clip.get("dur", 1.0))
		var fps: float = float(clip.get("fps", 30.0))
		var bones_dict: Dictionary = clip.get("bones", {})

		var anim := Animation.new()
		anim.length = maxf(dur, 0.1)
		anim.loop_mode = Animation.LOOP_LINEAR if String(clip_name).ends_with("Loop") else Animation.LOOP_NONE

		for bname in bones_dict:
			if bname == "hipsT":
				continue
			var b_idx := skel.find_bone(bname)
			if b_idx < 0:
				continue
			var frames: Array = bones_dict[bname]
			if frames.is_empty():
				continue
			var tr_idx := anim.add_track(Animation.TYPE_ROTATION_3D)
			anim.track_set_path(tr_idx, NodePath("%s:%s" % [skel_rel, bname]))
			anim.track_set_interpolation_type(tr_idx, Animation.INTERPOLATION_LINEAR)
			for fi in range(frames.size()):
				var qarr: Array = frames[fi]
				var q := Quaternion(float(qarr[0]), float(qarr[1]), float(qarr[2]), float(qarr[3])).normalized()
				var t := float(fi) / maxf(fps, 1.0)
				anim.rotation_track_insert_key(tr_idx, t, q)

		# 仅使用纯四元数骨骼旋转轨迹，避免不同 GLB 的 Hips 局部尺度差异导致拉长腿部
		lib.add_animation(clip_name, anim)
	return lib

static func _find_skeleton(node: Node) -> Skeleton3D:
	if node is Skeleton3D:
		return node as Skeleton3D
	for c in node.get_children():
		var found := _find_skeleton(c)
		if found:
			return found
	return null
