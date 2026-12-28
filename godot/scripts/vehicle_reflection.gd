extends Node

## One 90° view per frame, only when the region around a vehicle changes.
## The visible cubemap stays intact until the sixth face has been copied.
## No CPU readbacks. The two HDR textures are owned by this world.
const COACHWORK:=1<<11
const EDGE:=128
const FACES:=[Vector3.RIGHT,Vector3.LEFT,Vector3.UP,Vector3.DOWN,Vector3.FORWARD,Vector3.BACK]
const UP:=[Vector3.UP,Vector3.UP,Vector3.BACK,Vector3.FORWARD,Vector3.UP,Vector3.UP]
var bike:Courier
var tank:TankController
var lens:=Camera3D.new()
var capture:=SubViewport.new()
var surfaces:Array[ShaderMaterial]=[]
var center:=Vector3.ZERO
var climate:=-1
var last_hour:=-8.
var cooldown:=0.
var face:=-1
var active:=false
var front:=TextureCubemapRD.new()
var back:=TextureCubemapRD.new()

func setup(motor:Courier,driver:TankController)->void:
	bike=motor
	tank=driver
	name="VehicleReflection"
	capture.name="PolishedMetal"
	capture.gui_disable_input=true
	capture.use_hdr_2d=true
	capture.use_occlusion_culling=false
	capture.positional_shadow_atlas_size=0
	capture.mesh_lod_threshold=4.9
	capture.size=Vector2i(EDGE,EDGE)
	capture.render_target_update_mode=SubViewport.UPDATE_DISABLED
	add_child(capture)
	lens.cull_mask=1 | (1<<12) | (1<<16)
	lens.near=.071
	lens.far=96.
	lens.fov=90.
	lens.environment=motor.world.water.reflected.environment
	capture.add_child(lens)
	for model in [motor.model,driver.hull]:
		for part:GeometryInstance3D in model.find_children("*","GeometryInstance3D",true,false):
			if part.layers==1:part.layers=COACHWORK
	surfaces.append_array(motor.finishes.values())
	surfaces.append(motor.mirror_glass)
	surfaces.append_array(driver.hull.materials.values())
	set_process(RenderingServer.get_rendering_device()!=null)

func _process(dt:float)->void:
	# A covered window may process several game ticks between draws.
	# Keep both the pending face and the one-shot callback until it renders.
	if face>=6 or RenderingServer.frame_post_draw.is_connected(_drawn):return
	if face<0:
		if GameData.prefs.values.detail<2:
			if active:
				_bind(null)
				climate=-1
			return
		cooldown=maxf(.0,cooldown-dt)
		if cooldown>0.:return
		var cam:=get_viewport().get_camera_3d()
		if not cam:return
		var eyes:=cam.global_position
		var near_bike:=eyes.distance_squared_to(bike.position)
		var near_tank:=eyes.distance_squared_to(tank.position)
		if minf(near_bike,near_tank)>18.*18.:return
		var two_wheels:=near_bike<near_tank
		if absf(bike.speed if two_wheels else tank.speed)>4.117:return
		var at:=bike.position+Vector3.UP*.973 if two_wheels else tank.position+Vector3.UP*1.827
		var changed:=climate!=GameData.weather_index or absf(last_hour-GameData.time_of_day)>.531
		if not changed and at.distance_squared_to(center)<5.37*5.37:return
		center=at
		last_hour=GameData.time_of_day
		climate=GameData.weather_index
		cooldown=.877
		face=0
	lens.transform=Transform3D(Basis.looking_at(FACES[face],UP[face]),center)
	capture.render_target_update_mode=SubViewport.UPDATE_ONCE
	RenderingServer.frame_post_draw.connect(_drawn,CONNECT_ONE_SHOT)

func _drawn()->void:
	if not is_inside_tree():return
	RenderingServer.call_on_render_thread(_copy.bind(capture.get_texture().get_rid(),face,back))
	face+=1

func _copy(source:RID,index:int,buffer:TextureCubemapRD)->void:
	var device:=RenderingServer.get_rendering_device()
	var src:=RenderingServer.texture_get_rd_texture(source)
	var dest:=buffer.texture_rd_rid
	if not dest.is_valid():
		var fmt:=RDTextureFormat.new()
		fmt.texture_type=RenderingDevice.TEXTURE_TYPE_CUBE
		fmt.format=device.texture_get_format(src).format
		fmt.width=EDGE
		fmt.height=EDGE
		fmt.array_layers=6
		fmt.usage_bits=RenderingDevice.TEXTURE_USAGE_SAMPLING_BIT|RenderingDevice.TEXTURE_USAGE_CAN_COPY_TO_BIT
		dest=device.texture_create(fmt,RDTextureView.new())
		buffer.texture_rd_rid=dest
	device.texture_copy(src,dest,Vector3.ZERO,Vector3.ZERO,Vector3(EDGE,EDGE,1),0,0,0,index)
	if index==5:_publish.call_deferred()

func _publish()->void:
	if not is_inside_tree():return
	var previous:=front
	front=back
	back=previous
	_bind(front)
	face=-1

func _bind(texture:TextureCubemapRD)->void:
	active=texture!=null
	for material in surfaces:
		material.set_shader_parameter("surroundings",texture)
		material.set_shader_parameter("reflection_center",Vector4(center.x,center.y,center.z,float(active)))

func _exit_tree()->void:
	if RenderingServer.frame_post_draw.is_connected(_drawn):RenderingServer.frame_post_draw.disconnect(_drawn)
	if active:_bind(null)
	for buffer in [front,back]:
		var handle:RID=buffer.texture_rd_rid
		if handle.is_valid():
			buffer.texture_rd_rid=RID()
			RenderingServer.call_on_render_thread(RenderingServer.get_rendering_device().free_rid.bind(handle))

