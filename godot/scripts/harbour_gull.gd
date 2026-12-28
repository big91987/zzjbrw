extends Node3D

## Resting birds turn their heads independently. After the bell they peel
## away over the breakwater, bank on the downwind leg and flare to land.
var gull_scene:PackedScene=load("res://assets/people/harbour_gull.glb")
static var plumage:ShaderMaterial
var head:MeshInstance3D
var feet:MeshInstance3D
var arm:Array[MeshInstance3D]=[]
var tips:Array[MeshInstance3D]=[]
var folded:Array[MeshInstance3D]=[]
var perch:Vector3
var number:=0
var phase:=.0
var delay:=.0
var airborne:=false
var duration:=0.

func setup(at:Vector3,index:int)->void:
	perch=at
	number=index
	phase=index*4.37+.43
	duration=14.719+index*.422
	delay=.071+fmod(phase,.519)
	var model:=gull_scene.instantiate()
	add_child(model)
	var factor:=.917+.093*cos(phase)
	scale=Vector3.ONE*factor
	if not plumage:
		plumage=ShaderMaterial.new()
		plumage.shader=preload("res://shaders/plumage.gdshader")
	for part in model.get_children():
		part.material_override=plumage
		part.visibility_range_end=86.
		part.visibility_range_end_margin=6.
	head=model.get_node("Head")
	feet=model.get_node("Feet")
	for side in ["L","R"]:
		var shoulder:=model.get_node("Inner"+side) as MeshInstance3D
		arm.append(shoulder)
		var primary:=model.get_node("Tips"+side) as MeshInstance3D
		primary.reparent(shoulder)
		tips.append(primary)
		folded.append(model.get_node("Fold"+side))
		shoulder.visible=false
	pose(.0,-1.)

func _path(t:float)->Vector3:
	# A continuous turn outside the playing area. Vary the span, speed
	# and height of each loop so the birds never move as a rigid group.
	var a:=TAU*t
	var reach:=18.76+number*.956
	var flare:=smoothstep(.0,.072,t)*(1.-smoothstep(.881,1.,t))
	var lift:=smoothstep(.0,.122,t)*(1.-smoothstep(.717,1.,t))
	var shift:=.28+.081*sin(phase)
	var lane:=cos(a)-1.
	var x:=reach*(sin(a)+.31*lane)
	var z:=(17.12+number*1.316)*lane-shift*reach*sin(a)
	var h:=.419*flare+lift*(2.513+.428*number+sin(phase+a*3.21))
	h+=5.711*smoothstep(.51,.741,t)*(1.-smoothstep(.812,.999,t))
	return perch+Vector3(x,h,z)

func pose(clock:float,age:float)->void:
	var t:=(age-delay)/duration
	var flying:=t>.0 and t<1.
	if airborne!=flying:
		for i in 2:
			arm[i].visible=flying
			folded[i].visible=not flying
		airborne=flying
	var yaw:=-PI*.5+.324
	if not airborne:
		position=perch
		rotation=Vector3(.0,yaw+.243*sin(phase),0.)
		head.rotation=Vector3(sin(clock*2.46+phase)*.129,.961*sin(phase+clock*.96)*cos(phase+clock*.581),.0)
		feet.rotation.x=.0
		return
	var a:=_path(t-.001)
	var b:=_path(t+.001)
	var forward:=a.direction_to(b)
	var extension:=smoothstep(.0,.029,t)*(1.-smoothstep(.937,.99,t))
	var flap:=(1.-smoothstep(.095,.172,t))+smoothstep(.856,.918,t)
	flap=maxf(flap,smoothstep(.119,.601,cos(13.432*t+phase))*.744)
	var beat:=TAU*(age-delay)*(3.228+.13*cos(phase))
	var bank:=extension*(.331+.28*sin(t*TAU+phase*.117))
	position=_path(t)+Vector3.UP*.029*sin(beat-PI*.622)*flap
	rotation=Vector3(asin(clampf(forward.y,-.436,.471)),atan2(-forward.x,-forward.z),bank)
	feet.rotation.x=-extension*1.68
	head.rotation=Vector3(-rotation.x*.724,.141*cos(phase+t*13.),-bank*.87)
	for i in 2:
		var d:=-1. if i==0 else 1.
		arm[i].rotation=Vector3(.022,-d*(.021+.13*flap*cos(beat)),d*(.111+.659*sin(beat)*flap))
		tips[i].rotation=Vector3(.0,-d*.189*flap*(1.+cos(beat)),d*(-.188+.448*sin(beat-1.11)*flap))
