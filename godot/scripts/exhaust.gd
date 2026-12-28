extends RefCounted

## World-space emissions follow the actual outlets on the sprung chassis.
## Warmth falls slower than it rises, including while the vehicle is parked.
var outlets:Array[GPUParticles3D]=[]
var flow:=ShaderMaterial.new()
var soot:=ShaderMaterial.new()
var world:WorldBuilder
var diesel:=false
var running:=false
var heat:=.0
var load_factor:=.0
var afterrun:=.0
var weather:=-1
var last_night:=-1.

func setup(body:Node3D,land:WorldBuilder,heavy:bool)->void:
	world=land
	diesel=heavy
	flow.shader=preload("res://shaders/exhaust_flow.gdshader")
	flow.set_shader_parameter("diesel",diesel)
	soot.shader=preload("res://shaders/exhaust.gdshader")
	soot.set_shader_parameter("noise_tex",world.air.plume_texture)
	var card:=QuadMesh.new()
	card.size=Vector2.ONE*(1.054 if diesel else .514)
	card.material=soot
	for side in [-1.,1.]:
		var emitter:=GPUParticles3D.new()
		emitter.name="LeftExhaust" if side<0. else "RightExhaust"
		emitter.emitting=false
		emitter.amount=47 if diesel else 31
		emitter.fixed_fps=45
		emitter.lifetime=1.613 if diesel else 1.06
		emitter.local_coords=false
		emitter.visibility_aabb=AABB(Vector3(-16.,-4.,-29.),Vector3(32.,13.,80.))
		emitter.visibility_range_end=56.
		emitter.visibility_range_end_margin=4.
		emitter.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		emitter.layers=WorldBuilder.AirEffects.EFFECTS_LAYER
		emitter.process_material=flow
		emitter.draw_pass_1=card
		if diesel:
			emitter.position=Vector3(side*.785,.946,2.795)
		else:
			emitter.position=Vector3(side*.225,.358,1.019)
			emitter.rotation=Vector3(-.181,-.091*side,0.)
		body.add_child(emitter)
		outlets.append(emitter)

func step(dt:float,ignition:bool,throttle:float,revs:float)->void:
	if ignition:
		afterrun=4.57 if diesel else 0.
	else:
		afterrun=maxf(0.,afterrun-dt)
	var on:=ignition or afterrun>0.
	if on!=running:
		running=on
		for port in outlets:port.emitting=on
	if not running:
		heat=maxf(.0,heat-dt*.011)
		load_factor=.0
		return
	load_factor=lerpf(load_factor,clampf(absf(throttle),.0,1.),1.-exp(-dt*7.8))
	heat=minf(1.,heat+dt*(.078+.23*load_factor))
	if weather!=GameData.weather_index or absf(last_night-world.night)>.014:
		weather=GameData.weather_index
		last_night=world.night
		var wind:=WorldBuilder.AirEffects.WIND*(22.3 if weather==3 else (6.2 if weather==4 else 1.612))
		flow.set_shader_parameter("wind",Vector3(wind.x,0.,wind.y))
		soot.set_shader_parameter("brightness",lerpf(1.,.087,world.night))
	var moisture:=1. if weather==4 or weather==2 else .14+world.night*.53
	flow.set_shader_parameter("engine",Vector4(load_factor,revs,1.-heat,moisture))

