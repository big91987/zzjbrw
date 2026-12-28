extends MeshInstance3D

const GLASS:=Vector2(5.44,1.92)
const MirrorView:=preload("res://scripts/mirror_view.gd")
var view:=MirrorView.new()
var silver:=ShaderMaterial.new()

func install(world:WorldBuilder)->void:
	name="BevelledMirror"
	position=Vector3(-.524,2.021,-2.107)
	layers=Courier.MIRRORS
	cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mesh=QuadMesh.new()
	mesh.size=GLASS
	view.name="BarberReflection"
	add_child(view)
	view.install(world)
	silver.shader=preload("res://shaders/silver.gdshader")
	silver.set_shader_parameter("mirror",view.get_texture())
	silver.set_shader_parameter("patina",load("res://assets/textures/rust_coarse_01/roughness.jpg"))
	material_override=silver
	set_process(DisplayServer.get_name()!="headless")

func _process(_dt:float)->void:
	var camera:=get_viewport().get_camera_3d()
	if not camera:return
	var eye:=camera.get_camera_transform().origin
	var local:=to_local(eye)
	var live:=local.z>.071 and local.length_squared()<18.5*18.5 and absf(local.y)<2.724
	if live:live=MirrorView.in_frame(camera.get_frustum(),global_transform,GLASS)
	if live!=(view.render_target_update_mode!=SubViewport.UPDATE_DISABLED):
		silver.set_shader_parameter("live",live)
	if not live:
		view.render_target_update_mode=SubViewport.UPDATE_DISABLED
		return
	var unit:int=[7,10,14,18][GameData.prefs.values.detail]
	if local.z>5.4:unit=maxi(7,unit>>1)
	view.reflect_in(global_transform,eye,GLASS,24*unit)
