extends Control

## A single exposed plate belongs to the current journey. The bellows
## camera only renders the in-game sitter, never the player's display.
const SEAT:=Vector3(-11.843,.128,-3.151)
const LENS:=Vector3(-11.755,1.765,.034)
const PRINT:=Vector2i(180,225)
const PAPER:=Color("#f4e8cd")
const GOLD:=Color("#eba962")
const DIM:=Color("#a1a495")
const POSES:=["朝窗","正面","背光"]
var gallery:Node3D
var sitter:FootController
var frame:=MeshInstance3D.new()
var emulsion:=StandardMaterial3D.new()
var view:SubViewport
var silver:ColorRect
var key_light:SpotLight3D
var saved_pose:Transform3D
var torch_energy:=.0
var held:=false
var pose:=1
var elapsed:=.0
var shutter:=-1.
var proof:ImageTexture
var negative:Image
var portrait:=""

static func pixels(encoded:String)->PackedByteArray:
	# Fixed-size luminance data keeps old save files readable and places
	# an upper bound on memory even when loading a damaged record.
	if encoded.length()*3!=PRINT.x*PRINT.y*4:return PackedByteArray()
	# 40,500 bytes are divisible by three. Neither padding nor whitespace
	# occur in a valid plate. Reject invalid input before calling the decoder.
	if RegEx.create_from_string("[^A-Za-z0-9+/]").search(encoded)!=null:return PackedByteArray()
	var raw:=Marshalls.base64_to_raw(encoded)
	return raw if raw.size()==PRINT.x*PRINT.y else PackedByteArray()

static func print_texture(encoded:String)->ImageTexture:
	var raw:=pixels(encoded)
	if raw.is_empty():return null
	return ImageTexture.create_from_image(Image.create_from_data(PRINT.x,PRINT.y,false,Image.FORMAT_L8,raw))

func setup(world:WorldBuilder,actor:FootController)->void:
	hide()
	mouse_filter=Control.MOUSE_FILTER_IGNORE
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	gallery=world.city.gallery
	sitter=actor
	# The last brass frame leans back in the window facing the street.
	gallery.add_child(frame)
	frame.name="ShopWindowPrint"
	frame.mesh=QuadMesh.new()
	frame.mesh.size=Vector2(.746,1.051)
	frame.rotation.x=-.171
	frame.position=Vector3(-10.787,1.231,6.121)+frame.basis.z*.082
	emulsion.albedo_color=PAPER
	emulsion.roughness=.81
	emulsion.metallic_specular=.217
	frame.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	frame.material_override=emulsion
	frame.hide()
	world.interactables.append({"action":"studio","label":"坐下拍一张肖像","on_foot":true,
		"radius":1.791,"pos":gallery.to_global(SEAT+Vector3(.0,.0,.18))})

func hang(encoded:String)->void:
	var raw:=pixels(encoded)
	if raw.is_empty():return
	var print_image:=Image.create_from_data(PRINT.x,PRINT.y,false,Image.FORMAT_L8,raw)
	portrait=encoded
	# Leave a white paper border above and below the 4:5 picture.
	var mount:=Image.create(PRINT.x+10,268,false,Image.FORMAT_L8)
	mount.fill(Color(.96,.96,.96))
	mount.blit_rect(print_image,Rect2i(Vector2i.ZERO,PRINT),Vector2i(5,14))
	mount.generate_mipmaps()
	emulsion.albedo_texture=ImageTexture.create_from_image(mount)
	frame.show()

func sit()->void:
	saved_pose=sitter.model_root.transform
	held=sitter.weapon.visible
	torch_energy=sitter.torch.light_energy
	sitter.torch.light_energy=.0
	sitter.weapon.hide()
	sitter._play_clip("Idle_Loop")
	sitter.model_root.global_position=gallery.to_global(SEAT)
	sitter.model_root.look_at(gallery.to_global(Vector3(LENS.x,SEAT.y,LENS.z)))
	sitter.pose.portrait_turn=.0
	sitter.pose.portrait_mood=.0
	proof=null
	shutter=-1.
	pose=1
	elapsed=.0
	view=SubViewport.new()
	view.size=PRINT*3
	view.gui_disable_input=true
	view.world_3d=gallery.get_world_3d()
	view.msaa_3d=Viewport.MSAA_2X
	view.render_target_update_mode=SubViewport.UPDATE_ALWAYS
	add_child(view)
	var camera:=Camera3D.new()
	camera.fov=23.8
	camera.near=.09
	camera.far=14.
	camera.cull_mask&=~FootController.HANDS_LAYER
	view.add_child(camera)
	camera.global_position=gallery.to_global(LENS)
	camera.look_at(gallery.to_global(SEAT+Vector3.UP*1.151))
	camera.make_current()
	key_light=SpotLight3D.new()
	gallery.add_child(key_light)
	key_light.position=Vector3(-14.05,2.405,-.944)
	key_light.look_at(gallery.to_global(SEAT+Vector3.UP*1.376))
	key_light.spot_angle=34.
	key_light.spot_range=5.681
	key_light.light_size=.351
	key_light.light_energy=6.18
	key_light.light_color=Color("#ffe3bf")
	key_light.shadow_enabled=true
	key_light.shadow_blur=2.87
	key_light.light_volumetric_fog_energy=.0
	silver=ColorRect.new()
	var stock:=ShaderMaterial.new()
	stock.shader=preload("res://shaders/silver_print.gdshader")
	silver.material=stock
	silver.size=Vector2(view.size)
	silver.hide()
	view.add_child(silver)
	show()
	queue_redraw()

func leave()->void:
	sitter.pose.portrait_turn=INF
	sitter.pose.portrait_mood=.0
	sitter.model_root.transform=saved_pose
	sitter.torch.light_energy=torch_energy
	sitter.weapon.visible=held
	key_light.queue_free()
	view.queue_free()
	proof=null
	negative=null
	hide()

func _process(dt:float)->void:
	if not visible or proof and elapsed>=1.32:return
	elapsed+=dt
	if not proof:
		sitter.pose.portrait_turn=lerpf(sitter.pose.portrait_turn,(pose-1)*.469,1.-exp(-10.*dt))
	if shutter>=.0:
		shutter+=dt
		if shutter>=.465 and not silver.visible:
			silver.show()
			SoundEngine.play_sfx("shutter",-6.,.014)
		elif shutter>=.557 and silver.visible:
			var image:=view.get_texture().get_image()
			if image and not image.is_empty():
				image.convert(Image.FORMAT_L8)
				negative=image
				proof=ImageTexture.create_from_image(negative)
				view.render_target_update_mode=SubViewport.UPDATE_DISABLED
				elapsed=.0
			else:
				silver.hide()
				GameData.toast("相纸未曝光，请重拍")
			shutter=-1.
	queue_redraw()

func navigate(event:InputEvent)->bool:
	if not event is InputEventKey or not event.pressed or event.echo:return false
	if event.keycode in [KEY_ESCAPE,KEY_E,KEY_TAB]:return true
	if shutter>=.0:return false
	if proof:
		if event.keycode in [KEY_R,KEY_BACKSPACE]:
			proof=null
			negative=null
			silver.hide()
			view.render_target_update_mode=SubViewport.UPDATE_ALWAYS
			elapsed=.0
		elif event.keycode in [KEY_ENTER,KEY_SPACE] and elapsed>.481:
			negative.resize(PRINT.x,PRINT.y,Image.INTERPOLATE_LANCZOS)
			hang(Marshalls.raw_to_base64(negative.get_data()))
			GameData.toast("肖像已放进临街橱窗，行程记录也会带上这张照片")
			return true
	elif event.keycode in [KEY_LEFT,KEY_A,KEY_RIGHT,KEY_D]:
		pose=posmod(pose+(-1 if event.keycode in [KEY_LEFT,KEY_A] else 1),POSES.size())
		elapsed=.0
	elif event.keycode in [KEY_UP,KEY_W,KEY_DOWN,KEY_S]:
		var step:=-1 if event.keycode in [KEY_UP,KEY_W] else 1
		sitter.pose.portrait_mood=float(posmod(int(sitter.pose.portrait_mood)+1+step,sitter.pose.MOODS.size())-1)
		elapsed=.0
	elif event.keycode in [KEY_ENTER,KEY_SPACE] and elapsed>.15:
		sitter.pose.blink_time=sitter.pose.time+1.6
		shutter=.0
	queue_redraw()
	return false

func _label(at:Vector2,copy:String,pt:int,color:Color,span:float)->void:
	draw_string(get_theme_default_font(),at.round(),copy,HORIZONTAL_ALIGNMENT_CENTER,span,pt,color)

func _draw()->void:
	if not visible or not view:return
	draw_rect(Rect2(Vector2.ZERO,size),Color("#121615"))
	var h:=floorf(minf(size.y-156.,(size.x-294.)*1.25))
	var center:=Vector2(size.x*.5,size.y*.5-9.)
	var span:=Vector2(h*.8,h)
	var photo:=Rect2((center-span*.5).round(),span)
	var edge:=photo.position.x
	draw_rect(photo.grow(12),Color("#403a2d"))
	draw_rect(photo.grow(11),PAPER if proof else Color("#070b0c"))
	if proof:
		var developed:=smoothstep(.02,1.171,elapsed)
		draw_texture_rect(proof,photo,false,Color(PAPER,developed))
	else:
		draw_texture_rect(view.get_texture(),photo,false)
		for x in [-1.,1.]:
			for y in [-1.,1.]:
				var a:=photo.get_center()+Vector2(x,y)*(span*.5-Vector2.ONE*19.)
				draw_line(a,a-Vector2(23.*x,0.),PAPER,1.65)
				draw_line(a,a-Vector2(.0,23.*y),PAPER,1.65)
		if shutter>=.0:
			var gap:=1.-smoothstep(.329,.506,shutter)
			for half in [0,1]:
				var band:=photo.size.y*.5*(1.-gap)
				draw_rect(Rect2(photo.position+Vector2(.0,(photo.size.y-band)*half),Vector2(photo.size.x,band)),Color("#0b0c0a"))
	_label(Vector2(0,39),"灰 港   /   旧 照 相 馆",20,PAPER,size.x)
	var mid:=photo.get_center().y
	_label(Vector2(0,mid-68.),"坐  姿",15,DIM,edge)
	for i in POSES.size():
		_label(Vector2(0,mid-11.+i*39.),POSES[i],20 if i==pose else 17,GOLD if i==pose else DIM,edge)
	_label(Vector2(0,mid+131.),"表  情",15,DIM,edge)
	_label(Vector2(0,mid+171.),sitter.pose.MOODS[1+int(sitter.pose.portrait_mood)],20,GOLD,edge)
	var right:=photo.end.x
	_label(Vector2(right,mid-68.),"玻 璃 干 版",15,DIM,edge)
	_label(Vector2(right,mid-9.),"4 × 5",27,PAPER,edge)
	_label(Vector2(right,mid+31.),"1/60     f/8",18,DIM,edge)
	_label(Vector2(right,mid+73.),"显影中" if proof and elapsed<1.17 else ("已显影" if proof else "取景中"),17,GOLD,edge)
	var pad:=GameData.pad.using
	var help:="← →   转身       ↑ ↓   表情       A   拍照       B   起身" if pad else "A / D   转身       W / S   表情       Enter   拍照       Esc   起身"
	if proof:help="A   留下照片         X   重拍         B   放弃" if pad else "Enter   留下照片         R   重拍         Esc   放弃"
	_label(Vector2(0,size.y-32),help,18,PAPER,size.x)
