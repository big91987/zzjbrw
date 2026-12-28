extends SubViewport

## The catalogue contact sheet and the inspection view use the same meshes,
## moving parts and material instances as the mounted and carried weapons.
const Kit:=preload("res://scripts/weapon_rig.gd")
const TILE:=Vector2(256,128)
const FRAME:=Vector2i(1272,468)
const COLUMNS:=4
var sheet:SubViewport
var icons:={}
var samples:={}
var object:Node3D
var vehicle:TankController.Scout
var eye:Camera3D
var yaw:=.0
var pitch:=.0
var zoom:=1.
var id:=""

func _light(stage:SubViewport,key:bool)->Camera3D:
	stage.own_world_3d=true
	stage.transparent_bg=true
	stage.render_target_update_mode=SubViewport.UPDATE_DISABLED
	stage.msaa_3d=Viewport.MSAA_4X if key else Viewport.MSAA_2X
	var camera:=Camera3D.new()
	camera.projection=Camera3D.PROJECTION_ORTHOGONAL
	camera.near=.1
	camera.far=21.
	camera.position=Vector3(0,0,8.)
	var env:=Environment.new()
	var sky:=Sky.new()
	sky.sky_material=ProceduralSkyMaterial.new()
	sky.radiance_size=Sky.RADIANCE_SIZE_128
	env.sky=sky
	env.background_mode=Environment.BG_COLOR
	env.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color=Color("#d9edf2")
	env.ambient_light_energy= .673
	env.reflected_light_source=Environment.REFLECTION_SOURCE_SKY
	env.background_energy_multiplier=.487
	env.tonemap_mode=Environment.TONE_MAPPER_ACES
	env.tonemap_exposure= .829
	env.ssao_enabled=key
	env.ssao_radius=.241
	env.ssao_intensity=1.153
	camera.environment=env
	stage.add_child(camera)
	for spec in [[Vector3(-.54,-.583,0.),"#ffe6c6",1.986],
			[Vector3(-.782,2.71,.0),"#adf3ff",2.781],
			[Vector3(.468,.861,0.),"#efc9a1",.516]]:
		var lamp:=DirectionalLight3D.new()
		lamp.rotation=spec[0]
		lamp.light_color=Color(spec[1])
		lamp.light_energy=spec[2]
		lamp.shadow_enabled=key and spec[2]==1.986
		lamp.directional_shadow_mode=DirectionalLight3D.SHADOW_ORTHOGONAL
		lamp.directional_shadow_max_distance=10.
		lamp.shadow_bias=.021
		lamp.shadow_normal_bias=.55
		lamp.light_angular_distance=2.39
		stage.add_child(lamp)
	return camera

func build(stores:Dictionary)->void:
	size=FRAME
	eye=_light(self,true)
	sheet=SubViewport.new()
	add_child(sheet)
	sheet.size=Vector2i(TILE*COLUMNS)
	var camera:=_light(sheet,false)
	camera.size=8.
	var kit:=Kit.prepared_kit()
	for kind in GameData.CATALOG:
		for key:String in GameData.CATALOG[kind]:
			var model:=Node3D.new()
			sheet.add_child(model)
			var mount:=Node3D.new() if kind!="hand" else Kit.display_model(kit,key)
			if kind!="hand":
				var part:=MeshInstance3D.new()
				part.mesh=stores[key]
				mount.add_child(part)
				part.set_instance_shader_parameter("raised",1.67)
			model.add_child(mount)
			var box:=AABB()
			for fragment:MeshInstance3D in mount.get_children():
				var extent:=fragment.transform*fragment.get_aabb()
				box=box.merge(extent) if box.has_volume() else extent
			mount.position=-box.get_center()
			# Preserve measured proportions. The whole assembly is centred
			# before rotation so the cylinder never swings around the muzzle.
			var index:=icons.size()
			var col:=index%COLUMNS
			var row:=floori(float(index)/COLUMNS)
			model.position=Vector3((col-1.5)*4.,(1.5-row)*2.,0.)
			model.rotation=Vector3(.138,1.707,.0)
			model.scale=Vector3.ONE*minf(3.57/box.size.z,1.478/box.size.y)
			icons[key]=Rect2(Vector2(col,row)*TILE,TILE)
			samples[key]=model
	kit.free()
	sheet.render_target_update_mode=SubViewport.UPDATE_ONCE

func reset_pose()->void:
	pitch=.285 if vehicle else .241
	yaw=2.19 if vehicle else 1.852
	zoom=1.
	pose()

func pose()->void:
	if not object:return
	var roll:=.04*cos(pitch)*sin(yaw)
	object.basis=Basis(Vector3.BACK,roll)*Basis(Vector3.RIGHT,pitch)*Basis(Vector3.UP,yaw)
	if vehicle:
		eye.size=5.216/zoom
		eye.position.z=8.1
	else:
		var shape:=samples[id] as Node3D
		var fit:=shape.scale.x
		eye.size=1.676/(fit*zoom)
		eye.position.z=6.8+1./fit
	render_target_update_mode=SubViewport.UPDATE_ONCE

func show_vehicle()->void:
	size=Vector2i(1446,723)
	object=Node3D.new()
	add_child(object)
	# A second chassis has independent paint and primer. The installed
	# cannon, coaxial and launcher come from the current loadout.
	vehicle=TankController.Scout.new()
	object.add_child(vehicle)
	var overhang:=vehicle.turret.position.z+vehicle.gun.position.z+vehicle.muzzle_main.position.z
	vehicle.position=Vector3(0,-1.454,-.5*(overhang+2.713))
	reset_pose()

func present(key:String,reset:=true)->void:
	id=key
	if vehicle:
		vehicle.coat(key)
		pose()
		return
	if object:object.free()
	size=FRAME
	object=samples[key].duplicate()
	object.transform=Transform3D.IDENTITY
	add_child(object)
	if reset:reset_pose()
	else:pose()

func turn(delta:Vector2)->void:
	yaw=wrapf(yaw+delta.x*.009,-PI,PI)
	pitch=clampf(pitch+delta.y*.009,-PI*.498,PI*.498)
	pose()

func magnify(factor:float)->void:
	zoom=clampf(zoom*factor,.66,2.37)
	pose()

func rest()->void:
	id=""
	vehicle=null
	if object:
		object.free()
		object=null
	render_target_update_mode=SubViewport.UPDATE_DISABLED
