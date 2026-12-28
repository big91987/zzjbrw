extends TextureRect

## The glass is aligned to the real turret camera. Render the things closer
## than the glass in their own viewport so they never hit the near clip or
## appear in lake reflections, mirrors or shadow maps of the world.
const Instruments:=preload("res://scripts/instruments.gd")
const DialPlate:=preload("res://scripts/cupola_panel.gd")
const TRAVEL:=Vector2(-1.587,.718)
const CYCLE:=Vector2(2.282,3.174)
const APERTURE:=57.
var tank:TankController
var gauges:Instruments
var room:SubViewport
var atlas:SubViewport
var readout:DialPlate
var lens:Camera3D
var sky:DirectionalLight3D
var fill:OmniLight3D
var blade:Node3D
var needles:Array[Node3D]=[]
var coating:={}
var rain:ShaderMaterial
var wetness:=.0
var clock:=.0
var seconds:=.0
var tilt:=Vector2.ZERO
var last_speed:=.0
var detail:=-1

func _ready()->void:
	mouse_filter=MOUSE_FILTER_IGNORE
	expand_mode=EXPAND_IGNORE_SIZE
	set_anchors_and_offsets_preset(PRESET_FULL_RECT)
	set_process(false)
	hide()

func _finish(id:String,source:Color)->Material:
	if id=="print":
		var card:=StandardMaterial3D.new()
		card.albedo_texture=load("res://assets/print/print.png")
		card.roughness=.663
		card.cull_mode=BaseMaterial3D.CULL_DISABLED
		return card
	var mat:=ShaderMaterial.new()
	if id=="panel":
		mat.shader=preload("res://shaders/cupola_panel.gdshader")
		mat.set_shader_parameter("display",atlas.get_texture())
	elif id=="glass":
		mat.shader=preload("res://shaders/sight_glass.gdshader")
	else:
		mat.shader=preload("res://shaders/cupola_steel.gdshader")
		var leather:=id in ["leather","pad"]
		var metal:=id in ["brass","gunmetal","aluminium","gold"]
		var enamel:=id in ["coating","green","black","vermilion","orange"]
		mat.set_shader_parameter("paint",source)
		mat.set_shader_parameter("metal",.702 if metal else (.271 if enamel else .037))
		mat.set_shader_parameter("enamel",enamel)
		mat.set_shader_parameter("indicator",id in ["on","caution","empty"])
		mat.set_shader_parameter("ridges",load("res://assets/textures/leather_red_02/normal.jpg") if leather else load("res://assets/textures/rust_coarse_01/normal.jpg"))
		mat.set_shader_parameter("hide",leather)
		mat.set_shader_parameter("light",1.47 if id in ["lamp","needle"] else .0)
		mat.set_shader_parameter("pitting",load("res://assets/textures/rust_coarse_01/roughness.jpg"))
		mat.set_shader_parameter("patina",load("res://assets/textures/leather_red_02/albedo.jpg") if leather else load("res://assets/textures/rust_coarse_01/albedo.jpg"))
	return mat

func _build()->void:
	room=SubViewport.new()
	room.gui_disable_input=true
	room.own_world_3d=true
	room.transparent_bg=true
	add_child(room)
	atlas=SubViewport.new()
	atlas.disable_3d=true
	atlas.gui_disable_input=true
	atlas.size=Vector2i(1920,960)
	atlas.size_2d_override=Vector2i(960,480)
	atlas.size_2d_override_stretch=true
	room.add_child(atlas)
	readout=DialPlate.new()
	atlas.add_child(readout)
	readout.gauges=gauges
	var shell:Node3D=(load("res://assets/cupola.glb") as PackedScene).instantiate()
	room.add_child(shell)
	for part:MeshInstance3D in shell.get_children():
		for i in part.mesh.get_surface_count():
			var src:=part.mesh.surface_get_material(i) as StandardMaterial3D
			var id:=src.resource_name
			if not coating.has(id):coating[id]=_finish(id,src.albedo_color)
			part.set_surface_override_material(i,coating[id])
	blade=shell.get_node("Blade")
	for id in ["Speed","Tach","Reserve"]:needles.append(shell.get_node(NodePath(id)))
	rain=ShaderMaterial.new()
	rain.shader=preload("res://shaders/cupola_rain.gdshader")
	rain.set_shader_parameter("travel",TRAVEL)
	rain.set_shader_parameter("cycle",CYCLE)

	lens=Camera3D.new()
	lens.near=.019
	lens.far=1.98
	lens.environment=Environment.new()
	lens.environment.background_mode=Environment.BG_CLEAR_COLOR
	lens.environment.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
	lens.environment.ambient_light_color=Color("#c1d6ed")
	lens.environment.reflected_light_source=Environment.REFLECTION_SOURCE_DISABLED
	room.add_child(lens)
	sky=DirectionalLight3D.new()
	sky.directional_shadow_mode=DirectionalLight3D.SHADOW_ORTHOGONAL
	sky.directional_shadow_max_distance=.91
	sky.shadow_bias=.035
	sky.shadow_normal_bias=.397
	room.add_child(sky)
	fill=OmniLight3D.new()
	fill.position=Vector3(.287,-.423,-.338)
	fill.light_color=Color("#ffae71")
	fill.omni_range=1.31
	fill.omni_attenuation=.784
	room.add_child(fill)
	texture=room.get_texture()
	resized.connect(_fit)
	_fit()

func _fit()->void:
	if size.y<=.0 or not room:return
	var aspect:=size.aspect()
	var height:=minf(1305.,get_viewport().get_visible_rect().size.y)
	room.size=Vector2i(roundi(height*aspect),roundi(height))
	# Keep the whole bank of dials on narrow monitors, too.
	lens.fov=rad_to_deg(2.*atan(tan(deg_to_rad(APERTURE*.5))*maxf(1.,1.777778/aspect)))
	detail=GameData.prefs.values.detail
	GameData.prefs.apply_viewport(room)
	if detail>=2:room.msaa_3d=Viewport.MSAA_2X
	sky.shadow_enabled=detail>0

func display(panel:Instruments,active:bool)->void:
	if active==visible:return
	if not room:
		gauges=panel
		tank=gauges.tank
		_build()
	visible=active
	set_process(active)
	var mode:=SubViewport.UPDATE_ALWAYS if active else SubViewport.UPDATE_DISABLED
	atlas.render_target_update_mode=mode
	room.render_target_update_mode=mode
	# Move the existing chart. Its route, doors and contacts are identical
	# in both views and only one chart is ever drawn.
	gauges.aboard=active
	if active:
		gauges.reparent(atlas,false)
		gauges.set_anchors_and_offsets_preset(PRESET_TOP_LEFT)
		gauges.position=Vector2(3,-6)
		gauges.size=Vector2(240,240)
		last_speed=tank.speed
		tilt=Vector2.ZERO
		if GameData.weather_index==4 and not SoundEngine.covered:wetness=1.
		_update(.0)
	else:
		gauges.reparent(get_parent(),false)
		get_parent().move_child(gauges,get_index()+1)
		gauges.set_anchors_and_offsets_preset(PRESET_FULL_RECT)
		material=null
	gauges.queue_redraw()

func _process(dt:float)->void:
	_update(dt)

func _update(dt:float)->void:
	if detail!=GameData.prefs.values.detail:_fit()
	seconds+=dt
	var jolt:=tank.shake_amp*tank.shake_t
	var speed:=absf(tank.speed)
	var movement:float=GameData.prefs.values.motion*.01
	var acceleration:=clampf((tank.speed-last_speed)/maxf(.0083,dt),-26.,23.)
	var drift:=Vector2(tank.steering*tank.speed*.000342,acceleration*.000389)
	tilt=tilt.lerp(drift,1.-exp(-dt*6.19))
	last_speed=tank.speed
	var bump:=.000076*speed+.004*jolt
	var bob:=tilt+Vector2(sin(36.7*seconds)*bump*.383,cos(28.3*seconds)*bump)
	lens.position=Vector3(bob.x*movement,bob.y*movement,-.28*smoothstep(.0,.795,tank.zoom)+tank.recoil*.046*movement)
	modulate.a=1.-smoothstep(.398,.898,tank.zoom)
	var ratios:=Vector3(speed*3.6/120.,(713.+2325.*tank.revs+float(tank.gear>1)*557.)/4000.,GameData.boost/GameData.boost_max)
	for i in 3:
		var angle:=deg_to_rad(132.-264.*clampf(ratios[i],.0,1.))
		needles[i].rotation.z=lerpf(needles[i].rotation.z,angle,1.-exp(-dt*14.7)) if dt>.0 else angle
	var danger:=GameData.tank_sp<=GameData.tank_msp*.216 or GameData.hero_hp<=GameData.hero_mhp*.23
	var disabled:=tank.barrel_blocked or (GameData.gun_ammo==0 and not tank.iron_loaded)
	coating.on.set_shader_parameter("light",1.292 if not disabled and tank.cd_main<=.0 else .0)
	coating.caution.set_shader_parameter("light",1.836 if tank.boost_locked or tank.cd_main>.0 else .0)
	coating.empty.set_shader_parameter("light",2.424 if danger or disabled else .0)
	readout.queue_redraw()
	_light()
	_wipe(dt)

func _light()->void:
	var sun:=tank.world.sun_node
	var shine:=clampf(sun.light_energy*.487,.0,1.)*(1.-tank.world.night)
	var bearing:=tank.camera.global_basis.inverse()*sun.global_basis.z
	var open:=.207 if SoundEngine.covered else 1.
	lens.environment.ambient_light_energy=(.094+.653*shine)*open
	sky.rotation=Vector3(-.841,bearing.x*.986,.0)
	sky.light_color=Color("#bbd6ef").lerp(sun.light_color,.733*shine)
	sky.light_energy=(.163+shine*(1.562+maxf(bearing.z,.0)*.864))*open
	fill.light_energy=.089+.041*tank.world.night+maxf(tank.muzzle_flash_t,.0)*18.

func _wipe(dt:float)->void:
	var falling:=GameData.weather_index==4 and not SoundEngine.covered
	wetness=move_toward(wetness,float(falling),dt*(.921 if falling else .374))
	if wetness>.134 or (clock>.0 and clock<CYCLE.x):
		var before:=clock
		clock=fposmod(clock+dt,CYCLE.y)
		if dt>.0 and (before==.0 or clock<before or (before<CYCLE.x*.5 and clock>=CYCLE.x*.5)):
			SoundEngine.play_sfx("wiper",-17.6,.013)
	else:
		clock=.0
	var phase:=clampf(clock/CYCLE.x,.0,1.)
	blade.rotation.z=lerpf(TRAVEL.x,TRAVEL.y,.5-.5*cos(TAU*phase))
	if wetness<=.0:
		material=null
		return
	material=rain
	var height:=2.*tan(deg_to_rad(lens.fov*.5))*(lens.position.z-blade.position.z)
	rain.set_shader_parameter("pane_size",Vector2(size.aspect(),-1.)*height)
	rain.set_shader_parameter("pane_origin",Vector2(lens.position.x-blade.position.x,lens.position.y-blade.position.y))
	rain.set_shader_parameter("clock",seconds)
	rain.set_shader_parameter("phase_time",clock)
	rain.set_shader_parameter("wetness",wetness)
