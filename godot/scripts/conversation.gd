extends Control

## Frame the speaker where they stand. A wall shortens the camera boom.
## Keep player look, field of view, first person arms and zoom untouched.
const Walker:=preload("res://scripts/street_life.gd").Walker
var speaker:Walker
var lens:=Camera3D.new()
var bounce:=OmniLight3D.new()
var nameplate:=Label.new()
var line:=Label.new()
var focus:=CameraAttributesPractical.new()
var duration:=.0
var orbit:=.0
var exit:=Label.new()

func _ready()->void:
	mouse_filter=Control.MOUSE_FILTER_IGNORE
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	lens.near=.053
	lens.far=2600.
	lens.attributes=focus
	add_child(lens)
	bounce.omni_range=2.29
	bounce.light_color=Color("ffefdf")
	bounce.light_specular=.014
	bounce.hide()
	add_child(bounce)
	var shade:=TextureRect.new()
	var shade_map:=GradientTexture2D.new()
	shade_map.width=4
	shade_map.height=256
	shade_map.fill_from=Vector2(.0,.0)
	shade_map.fill_to=Vector2(.0,1.)
	shade_map.gradient=Gradient.new()
	shade_map.gradient.offsets=PackedFloat32Array([0.,.414,.733,1.])
	shade_map.gradient.colors=PackedColorArray([Color("0c0f1300"),Color("090f144b"),Color("070c11ad"),Color("05090de8")])
	shade.texture=shade_map
	shade.mouse_filter=MOUSE_FILTER_IGNORE
	add_child(shade)
	shade.set_anchors_and_offsets_preset(PRESET_BOTTOM_WIDE)
	shade.offset_top=-361.
	var caption:=VBoxContainer.new()
	add_child(caption)
	caption.set_anchors_and_offsets_preset(PRESET_CENTER_BOTTOM)
	caption.offset_top=-191
	caption.offset_left=-546
	caption.offset_right=546
	caption.add_theme_constant_override("separation",9)
	caption.mouse_filter=MOUSE_FILTER_IGNORE
	for label in [nameplate,line]:
		label.horizontal_alignment=HORIZONTAL_ALIGNMENT_CENTER
		label.add_theme_font_size_override("font_size",23 if label==nameplate else 29)
		label.add_theme_color_override("font_color",Color("faC66e") if label==nameplate else Color("fff9e9"))
		label.add_theme_constant_override("outline_size",6)
		label.add_theme_color_override("font_outline_color",Color("#06070695"))
		label.add_theme_constant_override("line_spacing",7)
		caption.add_child(label)
	line.autowrap_mode=TextServer.AUTOWRAP_WORD_SMART
	refresh_hint()
	exit.add_theme_font_size_override("font_size",18)
	exit.add_theme_color_override("font_color",Color("dfdcd0"))
	add_child(exit)
	exit.set_anchors_and_offsets_preset(PRESET_BOTTOM_RIGHT)
	exit.position-=Vector2(63.,45.)
	set_process(false)
	hide()

func refresh_hint()->void:
	exit.text="B   结束交谈" if GameData.pad.using else "E   结束交谈"

func begin(actor:Walker,hero:FootController)->void:
	refresh_hint()
	speaker=actor
	var text:=actor.words()
	nameplate.text=actor.item.data.name
	line.text=text
	var delta:=hero.global_position-actor.global_position
	orbit=atan2(delta.x,delta.z)
	actor.facing=orbit
	actor.speed=.0
	actor.pause=maxf(.832,actor.pause)
	actor._pose(false,true)
	duration=clampf(float(text.length())*.185,2.,9.4)
	var height:=.438
	if not actor.dog:
		var skel:=CharAnimator._find_skeleton(actor.character)
		height=(skel.get_bone_global_rest(skel.find_bone("Head")).origin.y+.034)
		for modifier in skel.get_children():
			if modifier is SkeletonModifier3D:modifier.speak(duration,actor.animations)
	var eyes:=actor.global_position+Vector3.UP*height
	var offset:=Vector3(sin(orbit),0.,cos(orbit))
	_frame(eyes,offset,hero,actor.dog,false)
	show()
	set_process(true)

func at_counter(person:Node3D,hero:FootController)->void:
	var skel:=CharAnimator._find_skeleton(person)
	var height:=skel.get_bone_global_rest(skel.find_bone("Head")).origin.y+.034
	for modifier in skel.get_children():
		if modifier is SkeletonModifier3D:modifier.speak(2.63,person.get_node("UALAnimPlayer"))
	var eyes:=person.global_position+Vector3.UP*height
	_frame(eyes,person.global_basis.z.normalized(),hero,false,true)

func _frame(eyes:Vector3,offset:Vector3,hero:FootController,animal:bool,counter:bool)->void:
	var focus_point:=eyes-Vector3.UP*(.093 if animal else .183)
	if counter:focus_point.y-=.076
	var point:=eyes+offset*(1.54 if animal else (1.966 if counter else 1.848))+Vector3.UP*(.672 if animal else .109)
	var probe:=PhysicsRayQueryParameters3D.create(eyes,point,1|2|8|16|Courier.LAYER)
	var hit:=hero.get_world_3d().direct_space_state.intersect_ray(probe)
	if hit:point=hit.position-(point-eyes).normalized()*.147
	var distance:=maxf(.52,point.distance_to(focus_point))
	# A broad, diffuse return from the street at chest height. The key
	# light and shadows still come from the sun, shop lights and awnings.
	bounce.global_position=eyes+offset*1.136+Vector3(.15,.244,-.125)
	bounce.light_energy=.522 if GameData.time_of_day>6. and GameData.time_of_day<18.8 else .339
	bounce.show()
	lens.global_position=point
	lens.look_at(focus_point)
	var detail:int=GameData.prefs.values.detail
	focus.dof_blur_far_enabled=detail>=1
	focus.dof_blur_far_distance=distance+.425
	focus.dof_blur_far_transition=3.55
	focus.dof_blur_amount=.098
	var half:=.731 if counter else .556
	lens.fov=clampf(rad_to_deg(2.*atan2(half,distance)),31.,82.)
	if counter:
		var viewport_size:=get_viewport_rect().size
		lens.rotate_object_local(Vector3.UP,-atan2(.436*viewport_size.aspect()*half,distance))
	lens.make_current()
	hero.hide()


func _process(dt:float)->void:
	var turning:=absf(angle_difference(speaker.rotation.y,orbit))
	speaker.rotation.y=rotate_toward(speaker.rotation.y,orbit,minf(7.,2.4+turning*6.)*dt)
	if duration>.0:
		duration-=dt
		if duration<=.0:speaker._pose(false,false)

func finish(hero:FootController)->void:
	hero.camera.make_current()
	hero.show()
	bounce.hide()
	if not speaker:return
	speaker._pose(false,false)
	if not speaker.dog:
		for modifier in CharAnimator._find_skeleton(speaker.character).get_children():
			if modifier is SkeletonModifier3D:modifier.talk_left=0.
	speaker=null
	hide()
	set_process(false)
