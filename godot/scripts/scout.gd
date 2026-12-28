extends Node3D

const Tracks:=preload("res://scripts/tracked_drive.gd")
var tracks:Tracks
var turret: Node3D
var hatches:Array[Node3D]=[]
var gun: Node3D
var barrel: MeshInstance3D

var coax:=MeshInstance3D.new()
var launcher:=MeshInstance3D.new()
var muzzle_main:=Marker3D.new()
var muzzle_mg:=Marker3D.new()
var muzzle_se:=Marker3D.new()
var stores:={}
var materials:={}
var lights:Array[SpotLight3D]=[]
var spin:=.0
var braking:=false

func _ready() -> void:
	var model := (load("res://assets/scout.glb") as PackedScene).instantiate()
	add_child(model)
	for part in model.get_children():
		# A wheel or a belt needs its material on the mesh, not just an
		# instance override. Keep the cached GLB untouched across reloads.
		var mesh:=part.mesh.duplicate() as Mesh
		part.mesh=mesh
		for i in mesh.get_surface_count():
			var src := mesh.surface_get_material(i) as StandardMaterial3D
			if src == null: continue
			var key := src.resource_name
			if not materials.has(key):
				materials[key]=lamp_lens(key,src.albedo_color) if key in ["lamp","tail"] else steel(key,src.albedo_color)
			mesh.surface_set_material(i, materials[key])
		if part.name not in ["Turret","Chassis","Wheel","Shoe","Commander","Loader"]:
			stores[String(part.name)]=mesh
			part.free()
	turret = model.get_node("Turret")
	turret.position = Vector3(0,1.67,-0.31)
	for id in ["Commander","Loader"]:
		var cover:=model.get_node(NodePath(id)) as MeshInstance3D
		cover.reparent(turret,false)
		cover.set_instance_shader_parameter("raised",1.67)
		hatches.append(cover)
	gun = Node3D.new()
	turret.add_child(gun)
	gun.position = Vector3(0,0.414,-1.271)
	barrel=MeshInstance3D.new()
	gun.add_child(barrel)
	barrel.add_child(muzzle_main)
	turret.add_child(coax)
	coax.position=Vector3(-.712,.40,-1.396)
	coax.add_child(muzzle_mg)
	turret.add_child(launcher)
	launcher.position=Vector3(1.451,.731,.702)
	launcher.rotation.x=.165
	launcher.add_child(muzzle_se)
	for part in [turret,barrel,coax,launcher]:
		part.set_instance_shader_parameter("raised",1.67)
	_install()
	coat(GameData.flags.get("coat","red"))
	GameData.stats_changed.connect(_install)
	for side in [-1.,1.]:
		var light:=SpotLight3D.new()
		add_child(light)
		light.position=Vector3(side*1.32,1.26,-2.77)
		light.rotation=Vector3(-.082,-.052*side,0)
		light.light_color=Color("#ffe9b7")
		light.spot_range=51.
		light.spot_angle=24.
		light.spot_angle_attenuation=2.3
		light.spot_attenuation=.73
		light.light_energy=17.4
		light.shadow_enabled=true
		light.shadow_bias=.044
		light.visible=false
		lights.append(light)
	tracks=Tracks.new(model,4.26,1.332,.429,.389,.065,68,6)
	set_lights(false)

static func lamp_lens(key:String,tint:Color)->ShaderMaterial:
	var lens:=ShaderMaterial.new()
	lens.shader=preload("res://shaders/vehicle_lamp.gdshader")
	lens.set_shader_parameter("base",tint)
	lens.set_shader_parameter("signal_light",key in ["tail","turn"])
	lens.set_shader_parameter("glow",.75 if key=="tail" else .0)
	return lens

static func steel(key:String,tint:Color)->ShaderMaterial:
	var mat:=ShaderMaterial.new()
	mat.shader=preload("res://shaders/armor.gdshader")
	mat.set_shader_parameter("base",tint)
	mat.set_shader_parameter("metal",.74 if key in ["steel","iron","copper"] else (.23 if key in ["paint","oxide"] else .03))
	mat.set_shader_parameter("enamel",key in ["paint","oxide","olive"])
	mat.set_shader_parameter("glass",key in ["lamp","tail","lens","coil"])
	mat.set_shader_parameter("optic",key=="lens")
	if key in ["webbing","sand","canvas"]:
		mat.set_shader_parameter("woven",true)
		mat.set_shader_parameter("weave",load("res://assets/people/residents/atlas/linen.jpg"))
	mat.set_shader_parameter("glow",.75 if key=="tail" else (2.15 if key=="coil" else .0))
	mat.set_shader_parameter("grit",load("res://assets/textures/rust_coarse_01/roughness.jpg"))
	mat.set_shader_parameter("pits",load("res://assets/textures/rust_coarse_01/albedo.jpg"))
	mat.set_shader_parameter("wash",load("res://assets/textures/rusty_painted_metal/albedo.jpg"))
	mat.set_shader_parameter("dust",load("res://assets/textures/brown_mud_dry/albedo.jpg"))
	return mat

static func enamel(material:ShaderMaterial,id:String,primer:=false)->void:
	var spec:Array=GameData.COATS[id]
	material.set_shader_parameter("base",Color(spec[3 if primer else 2]))
	material.set_shader_parameter("pattern",spec[6])
	material.set_shader_parameter("undercoat",Color(spec[4]))
	material.set_shader_parameter("highlight",Color(spec[5]))

func coat(id:String)->void:
	enamel(materials.paint,id)
	enamel(materials.oxide,id,true)

func _install()->void:
	# Measure from the mesh, so a longer replacement also needs more clearance.
	if barrel.mesh!=stores[GameData.equipped.gun]:
		barrel.mesh=stores[GameData.equipped.gun]
		muzzle_main.position.z=barrel.mesh.get_aabb().position.z-.018
	if coax.mesh!=stores[GameData.equipped.mg]:
		coax.mesh=stores[GameData.equipped.mg]
		muzzle_mg.position.z=coax.mesh.get_aabb().position.z-.012
		coax.rotation.z=0.
		spin=0.
	if launcher.mesh!=stores[GameData.equipped.se]:
		launcher.mesh=stores[GameData.equipped.se]
		muzzle_se.position.z=launcher.mesh.get_aabb().position.z-.022

func set_lights(on:bool)->void:
	for light in lights:light.visible=on
	materials.lamp.set_shader_parameter("glow",4.21 if on else .016)
	brakes(braking)

func brakes(on:bool)->void:
	braking=on
	materials.tail.set_shader_parameter("glow",2.937 if on else (.623 if lights[0].visible else .024))

func barrel_spin(dt:float,fire:bool)->void:
	if GameData.equipped.mg=="vulcan":
		spin=move_toward(spin,43.4 if fire else 0.,dt*(278. if fire else 78.))
		coax.rotate_z(spin*dt)
