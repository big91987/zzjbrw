extends Node3D

## The two cars share a haul rope. One is always available on each island
## platform. Both side gates and both cabin doors must clear before departure.
const Ridge:=preload("res://scripts/slag_ridge.gd")
const RAIL:=3.15
const HANGER:=4.612
const PIN:=4.017
const GATE:=1.521
const TRAVEL:=16.642
const RAMP:=2.98
const END:=2.*GATE+TRAVEL
var lower:Node3D
var upper:Node3D
var cars:Array[Node3D]=[]
var doors:Array[Node3D]=[]
var guards:Array[Node3D]=[]
var grips:Array[Node3D]=[]
var controls:Array[Dictionary]=[]
var wheels:Array[Node3D]=[]
var latches:Array[AudioStreamPlayer3D]=[]
var rolling:=AudioStreamPlayer3D.new()
var passenger:Node3D
var riding:bool:
	get:return passenger!=null
var clock:=.0
var at_top:=false
var start:=Vector3.ZERO

func build(world:WorldBuilder)->void:
	name="OreLine"
	position=Ridge.ORIGIN
	rotation.y=Ridge.YAW
	lower=world._place_structure(self,"valley_house",Vector3.ZERO,.0)
	upper=world._place_structure(self,"high_landing",Vector3(Ridge.RUN,Ridge.RISE,.0),PI)
	for post in [1,2]:
		var x:float=Ridge.SUPPORTS[post]
		world._place_structure(self,"short_trestle" if post==1 else "long_trestle",Vector3(x,Ridge.line_height(x),0.),0.)
	for station in [lower,upper]:
		for side in [-1,1]:
			var fence:=world._place_structure(station,"platform_gate",Vector3(0,Ridge.DECK,side*1.799),0.)
			guards.append(fence)
		var drum:=world._place_structure(station,"turn_sheave",Vector3(-4.135,Ridge.DECK+HANGER,0.),0.,false)
		wheels.append(drum)
		world._room_lamps(station,[Vector3(2.966,Ridge.DECK+3.273,.461),Vector3(-2.664,Ridge.DECK+2.906,-.459)],Color("#ffc387"))
	world._room_lamps(lower,[Vector3(-6.713,7.112,.0),Vector3(-1.043,2.956,-3.313)],Color("#ffe6ba"))
	world._room_lamps(upper,[Vector3(-8.132,6.606,2.563),Vector3(-9.615,4.696,6.585)],Color("#e3eceb"))
	_cables(world)
	for i in 2:
		var car:=world.moving_structure(self,"red_tram" if i==0 else "green_tram",Vector3.ZERO,PI*i)
		cars.append(car)
		for direction in [-1,1]:
			var leaf:=world._place_structure(car,"slide_stripe" if i==0 else "slide_teal",Vector3(direction*.357,.0,1.308),0.)
			doors.append(leaf)
		var pivot:=world._place_structure(car,"trolley_grip",Vector3.UP*PIN,0.,false)
		grips.append(pivot)
		var lamp:=OmniLight3D.new()
		lamp.position=Vector3(0,2.037,.0)
		lamp.omni_range=2.452
		lamp.light_energy=.823
		lamp.light_color=Color("#fde6bb")
		car.add_child(lamp)
		var gate:=AudioStreamPlayer3D.new()
		car.add_child(gate)
		gate.stream=load("res://assets/ambience/folding_gate.ogg")
		gate.unit_size=3.774
		gate.max_distance=40.
		gate.position=Vector3(0,1.712,1.072)
		latches.append(gate)
		var station:={"action":"rope","on_foot":true,"radius":1.553,"cab":i}
		controls.append(station)
		world.interactables.append(station)
	rolling.stream=load("res://assets/ambience/tram_rollers.ogg")
	rolling.max_distance=48.
	rolling.unit_size=5.621
	add_child(rolling)
	dock(false)

func _cables(world:WorldBuilder)->void:
	# Four fluted spans are one draw call. Sample the same curve as the rollers.
	var st:=SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for side in [-1.,1.]:
		for radius in [.044,.024]:
			var z:float=side*(RAIL if radius>.04 else RAIL+.139)
			var h:=HANGER if radius>.04 else HANGER-.213
			var last:=PackedVector3Array()
			for k in 125:
				var x:=lerpf(-4.135,Ridge.RUN+4.135,k/124.)
				var elevation:=Ridge.line_height(clampf(x,0.,Ridge.RUN))
				var points:=PackedVector3Array()
				for i in 6:
					var a:=i*TAU/6.
					points.append(Vector3(x,elevation+h+sin(a)*radius,z+cos(a)*radius))
				if k>0:
					for i in 6:
						var nxt:=(i+1)%6
						for p in [last[i],last[nxt],points[i],points[i],last[nxt],points[nxt]]:st.add_vertex(p)
				last=points
	st.generate_normals()
	st.index()
	var rigging:=MeshInstance3D.new()
	rigging.mesh=st.commit()
	rigging.material_override=world._finishes.iron
	add_child(rigging)

func _position(x:float,open:float)->void:
	for i in 2:
		var t:=x if i==0 else Ridge.RUN-x
		var pitch:=atan2(Ridge.line_height(t+.02)-Ridge.line_height(t-.02),.04)
		cars[i].position=Vector3(t,Ridge.line_height(t),RAIL*(2*i-1))
		grips[i].rotation.z=pitch*(1.-2.*i)
		# The joint lies below the track. Keep the rollers seated as the
		# slope changes over a trestle.
		grips[i].position.y=HANGER-(HANGER-PIN)/cos(pitch)
		for k in 2:
			doors[i*2+k].position.x=(2*k-1)*(.357+.766*open)
		wheels[i].rotation.y=(x/RAIL)
	for n in guards.size():
		var active:=(n%2==1)==(x>Ridge.RUN*.5)
		guards[n].position.y=Ridge.DECK+2.329*(open if active else .0)

func dock(red_above:bool)->void:
	at_top=red_above
	passenger=null
	_position(Ridge.RUN if at_top else .0,1.)
	for i in 2:
		controls[i].pos=cars[i].global_position
		controls[i].label="乘索道下山" if (i==0)==at_top else "乘索道去赤岭选矿厂"
	rolling.stop()

func use(hero:FootController,i:int)->void:
	if riding:return
	var car:=cars[i]
	var point:=car.to_local(hero.position)
	if not hero.is_on_floor() or absf(point.y)>.209 or point.z>.793 or point.z<-.59 or absf(point.x)>1.132:
		GameData.toast("进车厢站稳后再拉动开关")
		return
	start=point
	clock=.0
	hero.enter_lift()
	passenger=car
	for gate in latches:gate.play()

func saved_landing()->Vector3:
	var station:=upper if passenger.position.x>Ridge.RUN*.5 else lower
	return station.to_global(Vector3(0,Ridge.DECK+.05,.0))

func restore(pos:Vector3)->void:
	# A parked passenger can have saved in either car. Locate it by the
	# track and station instead of storing a second copy of the haul state.
	var point:=to_local(pos)
	var high:=point.x>Ridge.RUN*.5
	var stop:=Vector3(Ridge.RUN,Ridge.RISE+Ridge.DECK,0) if high else Vector3.UP*Ridge.DECK
	if absf(point.x-stop.x)<2. and absf(point.y-stop.y)<.79 and absf(point.z)>1.43 and absf(point.z)<4.41:
		dock((point.z<.0)==high)

func step(dt:float,hero:FootController)->void:
	if not passenger:return
	var previous:=clock
	clock+=dt
	var t:=clampf(clock-GATE,.0,TRAVEL)
	# Constant cruise between two equal acceleration ramps.
	var ramp:=minf(t,TRAVEL-t)
	var speed:=minf(1.,ramp/RAMP)
	var run:=(ramp*.5*speed if ramp<RAMP else ramp-.5*RAMP)/(TRAVEL-RAMP)
	if t>TRAVEL*.5:run=1.-run
	var gap:=1.-smoothstep(.151,GATE-.058,clock)+smoothstep(END-GATE+.093,END-.101,clock)
	_position((1.-run if at_top else run)*Ridge.RUN,gap)
	var seat:=start.lerp(Vector3(0,.026,.04),smoothstep(.0,.668,clock))
	hero.ride_to(passenger.to_global(seat),dt)
	rolling.global_position=passenger.global_position+Vector3.UP*2.819
	rolling.volume_linear=.017+speed*.621
	rolling.pitch_scale=.611+.459*speed
	if previous<GATE and clock>=GATE:rolling.play()
	if previous<END-GATE and clock>=END-GATE:
		for gate in latches:gate.play()
	if clock>=END:
		dock(not at_top)
		hero.leave_lift()
