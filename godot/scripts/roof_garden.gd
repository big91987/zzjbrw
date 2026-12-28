extends Node3D

## The wheel is stopped with one cabin flush against the boarding edge.
## All nine cars hang from their pins under gravity, independently of the rim.
const CARS:=9
const RADIUS:=5.
const DECK:=.43
const PIN:=2.486
const AXLE:=DECK+PIN+RADIUS
const LATCH:=1.26
const TURN:=30.
const RAMP:=3.8
const END:=2.*LATCH+TURN
var ring:Node3D
var pulley:Node3D
var cars:Array[Node3D]=[]
var gate:AnimatableBody3D
var rolling:=AudioStreamPlayer3D.new()
var latch:=AudioStreamPlayer3D.new()
var riding:=false
var start:=Vector3.ZERO
var elapsed:=.0
var power:Node3D
var lamps:Array[OmniLight3D]=[]

func build(world:WorldBuilder)->void:
	name="RoofGarden"
	position=Vector3(7.337,9.509,-7.922)
	rotation.y=PI
	power=world.north.lamps
	world._place_structure(self,"sky_footings",Vector3.ZERO,.0)
	world._place_structure(self,"ticket_terrace",Vector3.ZERO,.0)
	ring=world._place_structure(self,"sky_ring",Vector3.UP*AXLE,.0,false)
	pulley=world._place_structure(self,"sky_pulley",Vector3(-3.877,.985,-3.596),.0,false)
	for i in CARS:
		var car:=world.moving_structure(self,"sky_car",_center(i*TAU/CARS))
		var door:=world.moving_structure(car,"sky_gate",Vector3(-.628,0.,.919))
		if i==0:gate=door
		var color:String=["stripe","teal","ochre","jade","stripe","marine","ochre","wine","teal"][i]
		for part:MeshInstance3D in car.find_children("*","MeshInstance3D",true,false):
			for k in part.mesh.get_surface_count():
				if part.mesh.surface_get_material(k).resource_name=="stripe":
					if not world._finishes.has(color):color="teal"
					part.set_surface_override_material(k,world._finishes[color])
		_lamp(car,Vector3(.01,1.823,.0),2.146,1.258,"ffce85")
		cars.append(car)
	_lamp(self,Vector3(.19,3.706,2.542),5.862,2.422,"ffd074")
	_lamp(self,Vector3(-4.277,2.361,5.234),4.884,1.754,"f8c787")
	_lamp(self,Vector3(.16,8.281,3.502),8.863,2.263,"d69761")
	_lamp(self,Vector3(1.036,2.996,6.127),4.194,1.226,"ffb760")
	for x in [6.932,11.621]:
		_lamp(get_parent(),Vector3(x,3.323,-16.858),6.193,2.038,"ffdb98")
	power.visibility_changed.connect(_supply)
	_supply()
	gate.rotation.y=-PI*.5
	cars[0].add_child(latch)
	latch.stream=load("res://assets/ambience/folding_gate.ogg")
	latch.position=Vector3(.541,.908,.884)
	latch.unit_size=1.452
	latch.max_distance=12.
	add_child(rolling)
	rolling.position=Vector3(0,AXLE,1.149)
	rolling.max_distance=44.
	rolling.unit_size=5.542
	rolling.stream=load("res://assets/ambience/tram_rollers.ogg")
	world.interactables.append({"pos":to_global(Vector3(0,DECK,.41)),"radius":1.541,
		"action":"garden","label":"乘坐屋顶摩天轮","on_foot":true})

func _lamp(parent:Node3D,at:Vector3,reach:float,watts:float,tint:String)->void:
	var lamp:=OmniLight3D.new()
	lamp.light_energy=watts
	lamp.omni_range=reach
	lamp.omni_attenuation=.835
	lamp.light_color=Color(tint)
	lamp.light_specular=.226
	lamp.distance_fade_enabled=true
	lamp.distance_fade_begin=65.
	lamp.distance_fade_length=17.
	parent.add_child(lamp)
	lamp.position=at
	lamps.append(lamp)

func _supply()->void:
	for lamp in lamps:lamp.visible=power.visible

func _center(angle:float)->Vector3:
	return Vector3(RADIUS*sin(angle),DECK+RADIUS*(1.-cos(angle)),.0)

func board(hero:FootController,hud)->void:
	if riding:return
	if not power.visible:
		hud.show_banner("楼顶游乐场　·　停电","铁闸旁的配电箱没有电。进线标着北岸电厂，变电所在家属楼西边。",Color("#ebcf8c"))
		return
	var point:=cars[0].to_local(hero.position)
	if not hero.is_on_floor() or absf(point.y)>.147 or absf(point.x)>.413 or absf(point.z)>.603:
		hud.show_toast("走进吊厢，在两张木凳中间站稳")
		return
	riding=true
	elapsed=.0
	start=point
	hero.enter_lift()
	latch.play()

func saved_landing()->Vector3:
	# Every trip is a complete circuit. Loading a save returns to its
	# boarding point so a crash mid-turn cannot leave the player in the sky.
	return to_global(Vector3(.0,DECK+.03,.114))

func _rotate(turn:float,velocity:float,accel:float)->void:
	ring.rotation.z=turn
	for i in cars.size():
		var angle:=turn+TAU*i/CARS
		# Apparent gravity of the suspension pin includes tangential and
		# centripetal acceleration. Pivot about the axle, never the floor.
		var x:=RADIUS*(cos(angle)*accel-sin(angle)*velocity*velocity)
		var y:=RADIUS*(sin(angle)*accel+cos(angle)*velocity*velocity)
		var lean:=atan2(-x,9.81+y)
		var car:=cars[i]
		car.rotation.z=lean
		car.position=_center(angle)+Vector3.UP*PIN-car.basis.y*PIN

func step(dt:float,hero:FootController)->void:
	if not riding:return
	var last:=elapsed
	elapsed+=dt
	var t:=clampf(elapsed-LATCH,.0,TURN)
	var ramp:=minf(t,TURN-t)
	var u:=clampf(ramp/RAMP,.0,1.)
	var peak:=TAU/(TURN-RAMP)
	# Half-cosine run-up with continuous acceleration into the cruise.
	var rate:=peak*.5*(1.-cos(PI*u))
	var angle:=peak*(ramp-.5*RAMP if u>=1. else .5*RAMP*(u-sin(PI*u)/PI))
	var accel:=peak*.5*(PI/RAMP)*sin(PI*u)
	if t>TURN*.5:
		angle=TAU-angle
		accel=-accel
	_rotate(angle,rate,accel)
	pulley.rotate_z(rate*(.821/.244)*dt)
	var close:=smoothstep(.127,LATCH-.128,elapsed)-smoothstep(END-LATCH+.137,END-.065,elapsed)
	gate.rotation.y=lerpf(-PI*.5,.0,close)
	if last<LATCH and elapsed>=LATCH:rolling.play()
	if last<END-LATCH and elapsed>=END-LATCH:latch.play()
	rolling.volume_linear=.651*rate/peak
	rolling.pitch_scale=.482+.272*rate/peak
	var offset:=start.lerp(Vector3(-.264,.03,.086),smoothstep(.0,.662,elapsed))
	hero.ride_to(cars[0].to_global(offset),dt,true)
	if elapsed>=END:
		dock()
		hero.leave_lift()

func dock()->void:
	rolling.stop()
	riding=false
	gate.rotation.y=-PI*.5
	_rotate(.0,.0,.0)

