extends Node

## 引擎按负载和履带运行速度独立混音。停车后，怠速声留在战车的位置。
## 枪炮、命中和爆炸追随声源，气候和室内外底噪使用立体声环境层。

var muted: bool = false

var _idle:=AudioStreamPlayer3D.new()
var _diesel:=AudioStreamPlayer.new()
var _chain:=AudioStreamPlayer.new()
var _load:=0.
var _sfx_pool: Array[AudioStreamPlayer] = []
var _pool_idx: int = 0
var _streams := {}
var beds:={}
var _bed_gain:={}
var _sample_in:=0.
var _positional:Array[AudioStreamPlayer3D]=[]
var _next_emitter:=0
# The exterior mix passes through the armour. Radio, controls, the
# wiper motor and shots fired by the driver stay on the listener side.
const OUTSIDE:=&"Outside"
var _outside_bus:=-1
var shell_filter:=AudioEffectLowPassFilter.new()
var enclosure:=.0
var covered:=false
const ROOM:=&"Room"
var _room_bus:=-1
var room:=AudioEffectReverb.new()
var _room_gain:=.0
var last_step:=0

func _ready() -> void:
	_outside_bus=AudioServer.get_bus_count()
	AudioServer.add_bus()
	AudioServer.set_bus_name(_outside_bus,OUTSIDE)
	shell_filter.resonance=.377
	shell_filter.cutoff_hz=19500.
	AudioServer.add_bus_effect(_outside_bus,shell_filter)
	AudioServer.set_bus_effect_enabled(_outside_bus,0,false)
	_room_bus=AudioServer.get_bus_count()
	AudioServer.add_bus()
	AudioServer.set_bus_name(_room_bus,ROOM)
	AudioServer.set_bus_send(_room_bus,OUTSIDE)
	room.wet=.0
	room.dry=1.
	room.predelay_msec=21.
	room.predelay_feedback=.107
	room.spread=.872
	AudioServer.add_bus_effect(_room_bus,room)
	AudioServer.set_bus_effect_enabled(_room_bus,0,false)
	for tread in ["stone","boards","steel","earth","sand","water"]:
		for i in 4:
			var key:="step_%s_%d"%[tread,i]
			_streams[key]=load("res://assets/ambience/%s.ogg"%key)
	_streams["cannon"] = load("res://assets/ambience/ordnance.ogg")
	_streams["explosion"] = load("res://assets/ambience/blast.ogg")
	for name_key in ["hit","click","chime","iron_gate","breach","shear","rangefinder","unlatch","dog_lock","rung",
			"shutter","pistol","rifle","shotgun","rail_p","mg","missile","flyby","overflight","fork_strike","hull_strike","brass","flake","splinter","ricochet","air_line","swatch","wiper","swim_a","swim_b","swim_c"]:
		_streams[name_key]=load("res://assets/ambience/%s.ogg"%name_key)

	_idle.stream=load("res://assets/ambience/diesel.ogg")
	_idle.attenuation_model=AudioStreamPlayer3D.ATTENUATION_DISABLED
	_idle.max_db=0.
	_diesel.stream=load("res://assets/ambience/under_load.ogg")
	_chain.stream=load("res://assets/ambience/track_drive.ogg")
	for voice in [_idle,_diesel,_chain]:
		add_child(voice)
		voice.bus=OUTSIDE
		voice.volume_db=-78.
		if AudioServer.get_driver_name()!="Dummy":voice.play()

	for i in range(14):
		var p := AudioStreamPlayer.new()
		add_child(p)
		_sfx_pool.append(p)

	for layer in ["wind","surf","lake","night","dunes","rain","mill","drift","bilge"]:
		var bed:=AudioStreamPlayer.new()
		add_child(bed)
		bed.bus=OUTSIDE
		bed.stream=load("res://assets/ambience/%s.ogg"%layer)
		bed.volume_db=-78.
		beds[layer]=bed
		_bed_gain[layer]=0.
		if AudioServer.get_driver_name()!="Dummy":bed.play()
	for i in 10:
		var emitter:=AudioStreamPlayer3D.new()
		emitter.bus=OUTSIDE
		emitter.unit_size=11.
		emitter.max_distance=161.
		emitter.max_db=-1.7
		emitter.attenuation_filter_cutoff_hz=6500.
		emitter.attenuation_filter_db=-12.
		emitter.panning_strength=1.47
		add_child(emitter)
		_positional.append(emitter)

func route_exterior(scene:Node)->void:
	for emitter:AudioStreamPlayer3D in scene.find_children("*","AudioStreamPlayer3D",true,false):
		emitter.bus=OUTSIDE

# Only nearby physical sounds excite the room. Keep the weather, radio,
# notifications and the driver's controls on their own buses.
func _room_at(world:WorldBuilder,ear:Vector3)->void:
	var space:=world.get_world_3d().direct_space_state
	var ray:=PhysicsRayQueryParameters3D.create(ear,ear+Vector3.UP*9.36,1)
	var roof:=space.intersect_ray(ray)
	covered=not roof.is_empty()
	_room_gain=.0
	if not covered or GameData.in_tank:return
	# Sample the room, not the direction the camera happens to face. Open
	# doors and breaches remove paths. Timber absorbs more than steel.
	var span:=ear.distance_to(roof.position)
	var wood:=int(world.contact_material(roof)==&"boards")
	var count:=1
	var strength:=.0
	for i in 6:
		var a:=TAU*i/6.+.211
		var axis:=Vector3(cos(a),.036,sin(a))
		ray.to=ear+axis*13.
		var hit:=space.intersect_ray(ray)
		if not hit:continue
		var distance:=ear.distance_to(hit.position)
		var material:=world.contact_material(hit)
		var surface:=.621 if material==&"boards" else (1. if material==&"steel" else .858)
		wood+=int(material==&"boards")
		span+=distance
		count+=1
		strength+=surface*(1.-.462*smoothstep(4.,13.,distance))*absf(axis.dot(hit.normal))
	var timber:=float(wood)/count
	room.room_size=.266+.427*smoothstep(.436,8.91,span/count)
	room.damping=.363+.447*timber
	_room_gain=.031+.269*strength/6.

func soundscape(world,at:Vector3,dt:float,active:bool,enclosed:bool)->void:
	var target_seal:=float(enclosed)
	if enclosure!=target_seal:
		var open:=enclosure==.0
		enclosure=move_toward(enclosure,target_seal,dt*5.41)
		shell_filter.cutoff_hz=19500.*pow(.087,enclosure)
		if open or enclosure==.0:AudioServer.set_bus_effect_enabled(_outside_bus,0,enclosure>.0)
	_sample_in-=dt
	if _sample_in<=0.:
		_sample_in=.088
		_room_at(world,at+Vector3.UP*1.48)
		var outside:=.251 if covered else 1.
		var coastal:=1.-smoothstep(4.,59.,world.coast_distance(at.x,at.z))
		var radius:=((Vector2(at.x,at.z)-GameData.WATER_CENTER)/GameData.WATER_RADIUS).length()
		var pit:=((Vector2(at.x,at.z)-GameData.QUARRY)/Vector2(26.,41.)).length()
		var bank:=1.-smoothstep(.98,1.498,minf(pit,radius))
		var sand:=smoothstep(69.,155.,at.z)*smoothstep(-34.,69.,at.x)
		var storm:=1. if GameData.weather_index==3 else 0.
		var rain:=1. if GameData.weather_index==4 else 0.
		var evening:=smoothstep(5.56,7.47,absf(GameData.time_of_day-12.))
		var garage:Node3D=world.get_node("LadoTown/garage")
		var shop:Node3D=world.get_node("LadoTown/shop_tank")
		var closest:=minf(at.distance_to(garage.global_position),at.distance_to(shop.global_position))
		_bed_gain.wind=(.226+.182*storm+.048*rain)*(1.-.469*evening)*(1.-.57*coastal)*outside
		_bed_gain.surf=.674*coastal*outside
		_bed_gain.lake=.539*bank*outside
		_bed_gain.rain=.512*rain*(.413+.587*outside)
		_bed_gain.night=.184*evening*(1.-storm)*(1.-rain)*outside
		_bed_gain.dunes=(.239*sand+.52*storm)*outside
		_bed_gain.mill=.413*(1.-smoothstep(3.,16.,closest))
		_bed_gain.bilge=world.petrel.hull_gain(at,covered)
		var underground:=1.-smoothstep(-12.,3.,at.y) if WorldBuilder.Mine.underground(at) else .0
		_bed_gain.drift=.568*underground
		for layer in beds:
			if layer!="drift":_bed_gain[layer]*=1.-underground
	var was_dry:=room.wet==.0
	room.wet=move_toward(room.wet,_room_gain,dt*.684)
	if was_dry!=(room.wet==.0):
		AudioServer.set_bus_effect_enabled(_room_bus,0,room.wet>.0)
	var vehicle:=.773 if GameData.in_tank else 1.
	var master:=vehicle*(1. if active else .292)*(1.-.384*enclosure)
	for layer in beds:
		var bed:AudioStreamPlayer=beds[layer]
		var target:float=master*_bed_gain[layer]
		var volume:=lerpf(db_to_linear(bed.volume_db),target,1.-exp(-2.92*dt))
		bed.volume_db=maxf(-78.,linear_to_db(volume))

func play_at(key:String,at:Vector3,db:float,pitch_var:=.08)->void:
	if muted or AudioServer.get_driver_name()=="Dummy":return
	var player:=_positional[_next_emitter]
	_next_emitter=(_next_emitter+1)%_positional.size()
	player.bus=ROOM if key in ["brass","splinter","ricochet","flake"] else OUTSIDE
	player.stream=_streams[key]
	player.global_position=at
	player.volume_db=db
	player.pitch_scale=randf_range(1.-pitch_var,1.+pitch_var)
	player.play()

func toggle_mute() -> void:
	muted = not muted
	AudioServer.set_bus_mute(0, muted)

func drive(dt:float,tank,throttle:=.0,tread_speed:=.0,paused:=false)->void:
	# A steering pivot drives opposite tracks even at zero forward speed.
	# The engine can still rev against an obstacle with the treads stopped.
	var rolling:float=absf(tank.speed)
	var pilot:=GameData.in_tank and not paused
	var request:=maxf(absf(throttle),.423*absf(tank.steering)) if pilot else .0
	_load=lerpf(_load,request,1.-exp(-dt*(7.8 if request>_load else 3.62)))
	var ramp:=1.-exp(-dt*10.)
	var boost:=float(tank.is_boosting and pilot)
	var pitch:=.687+.239*_load+.256*float(tank.revs)+.078*boost
	_diesel.pitch_scale=lerpf(_diesel.pitch_scale,pitch,ramp)
	_chain.pitch_scale=lerpf(_chain.pitch_scale,.536+.0348*minf(tread_speed,32.),ramp)
	_idle.position=tank.position+Vector3.UP*1.27+tank.basis.z*1.33
	_idle.panning_strength=lerpf(_idle.panning_strength,.0 if GameData.in_tank else 1.31,ramp)
	_idle.pitch_scale=lerpf(_idle.pitch_scale,.952+.213*_load+.125*clampf(rolling*.158,0.,1.),ramp)
	var idle:=.439*(1.-.868*_load) if tank.exhaust.running else .0
	if not GameData.in_tank:
		var listener:=get_viewport().get_camera_3d()
		if listener:idle*=1.-smoothstep(2.,23.,listener.global_position.distance_to(_idle.position))
		if covered:idle*=.628
	if paused:idle*=.192
	var load_gain:=(.568*_load+.137*boost+.092*smoothstep(.41,9.,rolling)) if pilot else .0
	var chain_gain:=(.193+.215*smoothstep(1.,24.,tread_speed))*smoothstep(.2,2.7,tread_speed)
	_idle.volume_linear=lerpf(_idle.volume_linear,maxf(idle,.0001),ramp)
	_diesel.volume_linear=lerpf(_diesel.volume_linear,maxf(load_gain,.0001),ramp)
	_chain.volume_linear=lerpf(_chain.volume_linear,maxf(chain_gain,.0001),ramp)

func play_sfx(name_key: String, vol_db: float = -4.0, pitch_var: float = 0.06) -> void:
	if muted or AudioServer.get_driver_name()=="Dummy" or not _streams.has(name_key):
		return
	var p: AudioStreamPlayer = _sfx_pool[_pool_idx]
	_pool_idx = (_pool_idx + 1) % _sfx_pool.size()
	p.bus=ROOM if name_key.begins_with("step_") or name_key in ["shutter","pistol","rifle","shotgun","rail_p"] else &"Master"
	p.stream = _streams[name_key]
	p.volume_db = vol_db
	p.pitch_scale = randf_range(1.0 - pitch_var, 1.0 + pitch_var)
	p.play()

func stop_all() -> void:
	for voice in [_idle,_diesel,_chain]:voice.stop()
	for bed in beds.values():bed.stop()
	for source in _positional:source.stop()
	for player in _sfx_pool:
		player.stop()


func footstep(material:StringName,db:float)->void:
	last_step=(last_step+randi_range(1,3))%4
	play_sfx("step_%s_%d"%[material,last_step],db,.088)
