extends AnimatableBody3D

## A moored packet boat. Both decks and the steps move with the same hull.
const BERTH:=Vector3(0.,-6.282,-87.57)
var clock:=0.
const Gull:=preload("res://scripts/harbour_gull.gd")
const BELL:=Vector3(9.302,5.106,1.487)
var birds:Array[Gull]=[]
var bell:Node3D
var pull:Dictionary
var toll:AudioStreamPlayer3D
var calls:AudioStreamPlayer3D
var hawsers:Array[Node3D]=[]
const FAIRLEADS:=[Vector3(-12.33,.807,3.874),Vector3(11.52,.807,3.648)]
var elapsed:=-1.
var flock_age:=-1.

# Local axes match the lines plan in tools/paddler.py, +X forward,
# +Z facing the quay. Each pair is one frame and its half-beam at draft.
const FRAMES:=[Vector2(-14.,3.34),Vector2(-10.,3.79),Vector2(-6.,3.81),Vector2(-2.,3.81),
	Vector2(2.,3.81),Vector2(6.,3.81),Vector2(10.,3.63),Vector2(14.,2.61)]
const PIN:=BERTH+Vector3(4.924,.077,6.263)
const ROLLERS:=Vector3(4.924,.077,3.731)
const RESPONSE:=Vector3(3.16,1.814,2.248)
var water:WorldBuilder.WaterSurface
var gangway:AnimatableBody3D
var trim:=Vector3.ZERO
var rate:=Vector3.ZERO

# Integrate the incident surface across each frame with a three-point
# Gauss rule, then fit height, roll and pitch to the whole waterplane.
# A wave under the stern should not raise the bow by the same amount.
func displacement(quay:Transform3D)->Vector3:
	var mass:=.0
	var mx:=.0
	var mxx:=.0
	var mz2:=.0
	var my:=.0
	var mxy:=.0
	var mzy:=.0
	for section:Vector2 in FRAMES:
		var x:=section.x
		var half:=section.y
		var arm:=half*sqrt(.6)
		var keel:=quay*(BERTH+Vector3.RIGHT*x)
		var across:=quay.basis.z*arm
		var outer:=water.surface_at(keel-across)
		var inner:=water.surface_at(keel+across)
		var mean:=((inner+outer)*5.+water.surface_at(keel)*8.)/18.-water.height
		mass+=half
		mx+=half*x
		mxx+=half*x*x
		mz2+=half*arm*arm*10./18.
		my+=half*mean
		mxy+=half*mean*x
		mzy+=half*arm*(inner-outer)*5./18.
	var pitch:=(mxy-my*mx/mass)/(mxx-mx*mx/mass)
	return Vector3((my-pitch*mx)/mass,-mzy/mz2,pitch)

func settle(dt:float,load_line:Vector3)->void:
	# Exact critically damped response while the sampled load is held.
	# The mooring reins in roll. Short crests pass beneath the long keel.
	var target:=load_line*Vector3(1.,.72,1.)
	var error:=trim-target
	var carry:=rate+error*RESPONSE
	var decay:=Vector3(exp(-dt*RESPONSE.x),exp(-dt*RESPONSE.y),exp(-dt*RESPONSE.z))
	trim=target+(error+carry*dt)*decay
	rate=(rate-carry*RESPONSE*dt)*decay
	transform=Transform3D(Basis.from_euler(Vector3(trim.y,0.,trim.z)),BERTH+Vector3.UP*trim.x)
	# The pin stays at the pier, the other end rolls on the ship's deck.
	var bearing:=transform*ROLLERS-PIN
	gangway.rotation.x=atan2(bearing.y,-bearing.z)

func build(world:WorldBuilder)->void:
	name="WestFerry"
	# Disable physics interpolation before the very first transform. Otherwise
	# an unseen ship starts at the tunnel mouth until the camera approaches it.
	sync_to_physics=false
	position=BERTH
	water=world.water
	gangway=world.moving_structure(get_parent_node_3d(),"gangway",PIN)
	# Light travels with each handrail. Keep the source just inside the
	# cage so the solid post doesn't swallow the pool on the ramp.
	for side in [-1.,1.]:
		var lamp:=OmniLight3D.new()
		lamp.position=Vector3(side*.989,1.353,-.101 if side<.0 else -2.431)
		lamp.light_color=Color("#ffc076")
		lamp.omni_range=3.846
		lamp.omni_attenuation=1.078
		lamp.light_energy=3.162
		lamp.light_size=.082
		lamp.distance_fade_enabled=true
		lamp.distance_fade_begin=21.
		lamp.distance_fade_length=11.
		gangway.add_child(lamp)
	for model in ["paddle_hull","promenade","bridge_house"]:
		var part:=world._place_structure(self,model,Vector3.ZERO,.0)
		var body:=part.get_node_or_null("zz_solid") as StaticBody3D
		if body:
			for shape in body.get_children():
				shape.reparent(self,false)
			body.free()
	world._room_lamps(self,[Vector3(8.178,5.351,.0),Vector3(-8.776,2.331,0.),Vector3(7.681,2.393,.0)],Color("ffe1ab"))

	for i in FAIRLEADS.size():
		hawsers.append(world._place_structure(self,"hawser",FAIRLEADS[i],.0,false))
	_tie_up()
	bell=world._place_structure(self,"watch_bell",BELL,.0,false)
	pull={"action":"bell","on_foot":true,"pos":to_global(Vector3(9.026,3.079,1.411)),"radius":1.527,"label":"拉响值班钟"}
	world.interactables.append(pull)
	toll=AudioStreamPlayer3D.new()
	add_child(toll)
	toll.stream=load("res://assets/ambience/watch_bell.ogg")
	toll.position=BELL
	toll.pitch_scale=.873
	toll.volume_db=-6.241
	toll.max_distance=53.
	toll.unit_size=5.31
	calls=AudioStreamPlayer3D.new()
	add_child(calls)
	calls.stream=load("res://assets/ambience/gulls.ogg")
	calls.unit_size=11.7
	calls.volume_db=-8.671
	calls.max_distance=88.
	for at in [Vector3(10.586,4.155,-2.721),Vector3(10.586,4.155,-.263),Vector3(10.586,4.155,1.321),
			Vector3(10.586,4.155,3.261),Vector3(10.516,5.874,-2.351),Vector3(10.616,5.874,1.512),
			Vector3(10.616,5.874,.081)]:
		var gull:=Gull.new()
		add_child(gull)
		gull.setup(at,birds.size())
		birds.append(gull)

func _tie_up()->void:
	for i in hawsers.size():
		var fixed:=get_parent_node_3d().to_global(Vector3(-7.056 if i==0 else 7.056,-6.017,-80.77))
		var line:=hawsers[i]
		line.look_at(fixed)
		line.scale.z=line.global_position.distance_to(fixed)/6.

func ring_watch()->void:
	if elapsed>=.0:return
	elapsed=.0
	if AudioServer.get_driver_name()!="Dummy":toll.play()
	if flock_age<0.:
		flock_age=.0
		if AudioServer.get_driver_name()!="Dummy":calls.play()

func _physics_process(delta:float)->void:
	var camera:=get_viewport().get_camera_3d()
	if not camera or global_position.distance_squared_to(camera.global_position)>158.*158.:
		return
	clock+=delta
	settle(delta,displacement(get_parent_node_3d().global_transform))
	_tie_up()
	pull.pos=to_global(Vector3(9.026,3.079,1.411))
	if elapsed>=.0:
		elapsed+=delta
		bell.rotation.z=.739*sin(4.631*elapsed+.138)*minf(1.,elapsed*12.81)*exp(-maxf(0.,elapsed-.931)*1.67)
		if elapsed>4.61:
			elapsed=-1.
			bell.rotation.z=.0
	if flock_age>=.0:
		flock_age+=delta
		if flock_age>19.:flock_age=-1.
	if flock_age>=.0 or camera.global_position.distance_squared_to(global_position)<88.*88.:
		for bird in birds:bird.pose(clock,flock_age)
		if calls.playing:calls.position=birds[2].position
