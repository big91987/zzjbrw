extends SubViewport

## An asymmetric camera whose near plane coincides with the glass. The four
## edges of the frame define the frustum, even for a tilted, moving mirror.
var lens:=Camera3D.new()

func install(world:WorldBuilder)->void:
	gui_disable_input=true
	render_target_update_mode=UPDATE_DISABLED
	mesh_lod_threshold=2.2
	positional_shadow_atlas_size=0
	use_hdr_2d=true
	add_child(lens)
	world.water.reflected.cull_mask&=~Courier.MIRRORS
	lens.cull_mask&=~(Courier.MIRRORS|FootController.HANDS_LAYER)
	lens.environment=world.water.reflected.environment
	lens.keep_aspect=Camera3D.KEEP_HEIGHT

# A single plane must reject all four corners to cull a wide mirror.
static func in_frame(frustum:Array[Plane],pane:Transform3D,span:Vector2)->bool:
	for plane in frustum:
		var spread:=absf(plane.normal.dot(pane.basis.x))*span.x+absf(plane.normal.dot(pane.basis.y))*span.y
		if plane.distance_to(pane.origin)>spread*.5:return false
	return true

func reflect_in(pane:Transform3D,eye:Vector3,span:Vector2,pixels:int)->void:
	var image_size:=Vector2i(roundi(span.x/span.y*pixels),pixels)
	if size!=image_size:size=image_size
	var local:=pane.inverse()*eye
	lens.global_transform=pane*Transform3D(Basis(Vector3.UP,PI),Vector3(local.x,local.y,-local.z))
	lens.set_frustum(span.y,Vector2(local.x,-local.y),local.z,284.)
	render_target_update_mode=UPDATE_ALWAYS
