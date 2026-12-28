extends Node3D

## The weather volume follows the current camera. Roofs occlude precipitation
## through a local height field updated only when the player moves a few metres.
const WaterSurface:=preload("res://scripts/water_surface.gd")
const EFFECTS_LAYER := 1 << 17
const WIND:=Vector2(.186,.061)
var rain: GPUParticles3D
var dust: GPUParticles3D
var roofs: GPUParticlesCollisionHeightField3D
var plume_texture: Texture2D
var hearth: OmniLight3D
var kiln:OmniLight3D
var time:=0.
var anchor:=Vector3.INF
var previous_eye:=Vector3.INF
var observer:=Vector3.ZERO

func setup(town: Node3D, stop: Node3D, water: WaterSurface) -> void:
	var noise:=FastNoiseLite.new()
	noise.seed=804
	noise.frequency=.062
	noise.fractal_octaves=4
	var image:=noise.get_seamless_image(192,192)
	image.generate_mipmaps()
	plume_texture=ImageTexture.create_from_image(image)
	var square:=Vector3(GameData.POI.lado.pos.x,GameData.POI.lado.height,GameData.POI.lado.pos.y-2.5)
	hearth=OmniLight3D.new()
	hearth.position=square+Vector3.UP*.796
	hearth.light_color=Color("#ff873f")
	hearth.omni_range=5.7
	add_child(hearth)
	_plume(square+Vector3.UP*.463,.485,.565,.48,Color.WHITE,1.68,true)
	_plume(square+Vector3.UP*.864,.819,2.17,.76,Color("#87786d"),.109)
	_plume(square+Vector3.UP*1.457,.392,1.679,.45,Color("#f4eee3"),.134)
	_plume(town.get_node("inn").to_global(Vector3(-4.55,9.938,-3.841)),1.18,5.67,.862,Color("#c9c6bc"),.118)
	_plume(town.get_node("shop_tank").to_global(Vector3(-6.914,11.834,-2.846)),2.64,8.8,1.485,Color("#65584d"),.174)
	_plume(stop.to_global(Vector3(3.717,6.984,-2.71)),1.11,6.19,.942,Color("#a1968a"),.174)
	_plume(stop.to_global(Vector3(2.721,1.773,-2.64)),.328,1.33,.394,Color("#f0fffb"),.143)
	var oven:=town.get_node("bakehouse") as Node3D
	_plume(oven.to_global(Vector3(1.024,11.711,-3.689)),1.181,7.932,.817,Color("#b3aaa1"),.173)
	kiln=OmniLight3D.new()
	kiln.light_color=Color("#ff731f")
	kiln.position=oven.to_global(Vector3(1.024,1.471,-2.805))
	kiln.omni_range=3.454
	kiln.distance_fade_enabled=true
	kiln.distance_fade_begin=18.
	add_child(kiln)
	_plume(kiln.position+Vector3(0,-.171,-.478),.232,.459,.384,Color.WHITE,1.774,true)
	rain=_precipitation(false,water)
	dust=_precipitation(true,water)

func _plume(at: Vector3, diameter: float, seconds: float, rise: float, tint: Color, opacity: float, hot:=false, active:=true)->GPUParticles3D:
	var plume:=GPUParticles3D.new()
	plume.position=at
	plume.amount=28 if hot else 51
	plume.lifetime=seconds
	plume.emitting=active
	plume.preprocess=seconds if active else .0
	plume.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	plume.transform_align=GPUParticles3D.TRANSFORM_ALIGN_Z_BILLBOARD
	var limit:=diameter*3+seconds*rise*2.
	plume.visibility_aabb=AABB(Vector3.ONE*(-limit),Vector3.ONE*limit*2.)
	plume.visibility_range_end=246. if diameter>1. else 66.
	plume.visibility_range_end_margin=8.
	var pm:=ParticleProcessMaterial.new()
	pm.emission_shape=ParticleProcessMaterial.EMISSION_SHAPE_SPHERE
	pm.emission_sphere_radius=diameter*(.27 if hot else .132)
	pm.direction=Vector3(.154,1.,-.069)
	pm.initial_velocity_min=rise*.73
	pm.initial_velocity_max=rise*1.41
	pm.gravity=Vector3(.23,.039,-.014)
	pm.spread=17.
	pm.scale_min=.63
	pm.scale_max=1.3
	plume.process_material=pm
	var quad:=QuadMesh.new()
	quad.size=Vector2(diameter,diameter*(1.72 if hot else 1.))
	var mat:=ShaderMaterial.new()
	mat.shader=preload("res://shaders/plume.gdshader")
	mat.set_shader_parameter("noise_tex",plume_texture)
	mat.set_shader_parameter("tint",tint)
	mat.set_shader_parameter("opacity",opacity)
	mat.set_shader_parameter("burning",hot)
	quad.material=mat
	plume.draw_pass_1=quad
	add_child(plume)
	return plume

func _precipitation(sand: bool, water:WaterSurface)->GPUParticles3D:
	var particles:=GPUParticles3D.new()
	particles.name="BlowingSand" if sand else "Rain"
	particles.layers=EFFECTS_LAYER
	particles.emitting=false
	var half:=Vector3(21,10 if sand else 18,21)
	particles.amount=6120 if sand else 20736
	particles.lifetime=3.
	particles.explosiveness=1.
	particles.fixed_fps=60
	particles.interpolate=false
	particles.preprocess=.034
	particles.collision_base_size=.029
	particles.local_coords=false
	particles.visibility_aabb=AABB(-half,half*2.).grow(3.)
	particles.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var pm:=ShaderMaterial.new()
	pm.shader=preload("res://shaders/precipitation.gdshader")
	pm.set_shader_parameter("dust",sand)
	pm.set_shader_parameter("drift",WIND)
	pm.set_shader_parameter("half_size",half)
	pm.set_shader_parameter("bed_height",water.mats[0].get_shader_parameter("bed_height"))
	pm.set_shader_parameter("sea_level",water.height)
	pm.set_shader_parameter("desert",GameData.POI.desert.pos)
	pm.set_shader_parameter("terrain_size",GameData.WORLD_SIZE)
	particles.process_material=pm
	var card:=QuadMesh.new()
	var mat:=ShaderMaterial.new()
	mat.shader=preload("res://shaders/airborne.gdshader")
	mat.set_shader_parameter("dust",sand)
	mat.set_shader_parameter("noise_tex",plume_texture)
	card.material=mat
	particles.draw_pass_1=card
	add_child(particles)
	particles.hide()
	return particles

func set_weather(kind: String, night:float) -> void:
	if not rain: return
	var wet:=kind=="阴雨"
	var sandy:=kind=="沙暴"
	if wet or sandy:
		if not roofs:
			roofs=GPUParticlesCollisionHeightField3D.new()
			roofs.size=Vector3(58,63,58)
			roofs.resolution=GPUParticlesCollisionHeightField3D.RESOLUTION_256
			roofs.heightfield_mask=1 | (1 << 16)
			roofs.cull_mask=EFFECTS_LAYER
			add_child(roofs)
			anchor=Vector3.INF
			previous_eye=Vector3.INF
	elif roofs:
		roofs.queue_free()
		roofs=null
	for emitter:GPUParticles3D in [rain,dust]:
		var active:=wet if emitter==rain else sandy
		emitter.visible=active
		if active and not emitter.emitting:emitter.restart()
		emitter.emitting=active
		emitter.draw_pass_1.material.set_shader_parameter("night",night)
	if roofs:_follow_view(0.)

func _follow_view(dt:float) -> void:
	var camera:=get_viewport().get_camera_3d()
	if not camera: return
	var p:=camera.global_position
	var open_air:=not WorldBuilder.Mine.underground(p)
	rain.visible=rain.emitting and open_air
	dust.visible=dust.emitting and open_air
	if p.distance_squared_to(anchor)>22.:
		anchor=p
		roofs.position=p+Vector3.UP*6.8
	if dt>0.:
		var shift:=p-previous_eye
		# Do not turn camera cuts or a save reload into a gust of wind.
		if shift.length_squared()>pow(.45+dt*53.,2):
			observer=Vector3.ZERO
		else:
			observer=observer.lerp((shift/dt).limit_length(44.),1.-exp(-dt*24.))
		previous_eye=p
	var emitter:=rain if rain.emitting else dust
	emitter.position=p
	emitter.draw_pass_1.material.set_shader_parameter("observer",observer)

func _process(dt: float) -> void:
	kiln.light_energy=3.74+.424*sin(time*15.471)+.659*cos(time*21.821)
	time+=dt
	if hearth:
		hearth.light_energy=1.55+.29*sin(time*7.73)+.197*sin(time*11.427)+.163*sin(time*17.871)
	if roofs: _follow_view(dt)
