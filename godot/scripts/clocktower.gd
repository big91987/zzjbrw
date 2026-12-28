extends Node3D

## The brass hands follow game time. The escapement is animated on the
## seconds of the actual sound recording even when daylight is held still.
const FRAME:=Vector3(0,5.019,4.661)
const PULL:=Vector3(-1.401,6.193,3.274)
const YOKE:=Vector3(0,12.782,3.681)
var hands:Array[Node3D]=[]
var rim:Array[Node3D]=[]
var pinion:Node3D
var pendulum:Node3D
var rope:Node3D
var bell:Node3D
var clapper:Node3D
var ticking:=AudioStreamPlayer3D.new()
var chime:=AudioStreamPlayer3D.new()
var stroke:=-1.
var previous:=-1.
var beat:=.0

func build(world:WorldBuilder)->void:
	world._place_structure(self,"dispatch_archive",Vector3.ZERO,.0)
	var works:=world._place_structure(self,"clock_frame",FRAME,PI)
	for x in [-.684,.684]:
		rim.append(world._place_structure(works,"striking_gear",Vector3(x,1.459,.552),.0,false))
	pinion=world._place_structure(works,"escape_pinion",Vector3(0,1.459,.552),.0,false)
	pendulum=world._place_structure(works,"pendulum",Vector3(0,1.997,.846),.0,false)
	rope=world._place_structure(self,"bell_rope",PULL,.0,false)
	bell=world._place_structure(self,"salvage_bell",YOKE,.0,false)
	clapper=world._place_structure(bell,"clapper",Vector3(0,-.197,0),.0,false)
	for i in 4:
		var dial:=Node3D.new()
		add_child(dial)
		dial.position=Vector3(0,9.273,3.681)
		dial.rotation.y=i*PI*.5
		hands.append(world._place_structure(dial,"clock_hour",Vector3(0,0,2.211),.0,false))
		hands.append(world._place_structure(dial,"clock_minute",Vector3(0,0,2.259),.0,false))
	add_child(ticking)
	ticking.position=FRAME+Vector3(0,1.46,-.71)
	ticking.stream=load("res://assets/ambience/escapement.ogg")
	ticking.unit_size=1.943
	ticking.max_distance=10.5
	ticking.volume_db=-11.
	add_child(chime)
	chime.stream=load("res://assets/ambience/town_bell.ogg")
	chime.position=YOKE+Vector3.DOWN*1.15
	chime.unit_size=14.
	chime.volume_db=-2.
	chime.max_distance=134.
	world._room_lamps(self,[Vector3(-3.246,7.177,-1.511),Vector3(1.818,7.177,-2.108),
		Vector3(.147,7.153,3.213),Vector3(3.85,3.097,3.067)],Color("#ffe1b9"))
	world.interactables.append({"action":"chime","pos":to_global(Vector3(-1.248,5.019,3.096)),
		"radius":2.121,"on_foot":true,"label":"拉响钟楼的铜钟"})
	set_dials(GameData.time_of_day)

func set_dials(hour:float)->void:
	for i in hands.size():
		hands[i].rotation.z=-hour*TAU/(12. if i%2==0 else 1.)
	if previous>=0. and floori(previous)!=floori(hour) and fposmod(hour-previous,24.)<.08:
		pull()
	previous=hour

func pull()->void:
	if stroke<0.:stroke=.0

func _process(dt:float)->void:
	if not is_instance_valid(rope):return
	if stroke>=.0:
		var before:=stroke
		stroke+=dt
		rope.position.y=PULL.y-.247*pow(sin(PI*minf(stroke/.913,1.)),2.)
		var swing:=minf(1.,stroke/.491)*exp(-maxf(0.,stroke-.59)*1.061)
		bell.rotation.x=.459*sin(3.733*stroke)*swing
		clapper.rotation.x=-.59*sin(3.733*stroke-.29)*swing
		if before<.39 and stroke>=.39:chime.play()
		if stroke>5.251:
			bell.rotation.x=.0
			clapper.rotation.x=.0
			stroke=-1.
	var camera:=get_viewport().get_camera_3d()
	if not camera or camera.global_position.distance_squared_to(ticking.global_position)>196.:
		# The mechanism keeps time outside earshot. Avoid decoding an
		# inaudible loop on the far side of the map.
		if ticking.playing:ticking.stop()
		beat=fposmod(beat+dt,48.)
		return
	if not ticking.playing:ticking.play(fposmod(beat,8.))
	# Keep turning forwards across the eight-second audio loop. Each of
	# the exposed gears returns to its exact pose after 48 beats.
	var clock:=ticking.get_playback_position()+AudioServer.get_time_since_last_mix()
	beat=fposmod(beat+wrapf(clock-beat,-4.,4.),48.)
	var second:=beat-.36
	var phase:=second-floorf(second)
	var tick:=floorf(second)+smoothstep(.0,.143,phase)
	# One tooth every tick. Opposing 48-tooth wheels engage a 24-tooth pinion.
	pinion.rotation.z=-tick*TAU/24.
	for gear in rim:gear.rotation.z=(tick+.5)*TAU/48.
	pendulum.rotation.z=.186*cos(second*PI)
