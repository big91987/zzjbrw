extends MeshInstance3D

## Both ends of Nina's scarf are tied through the same loop. Integrate in
## world space so the cloth lags when the turret slews or the driver brakes.
const SEGMENTS:=14
const PIN:=Vector3(-.902,2.719,.963)
const WIDTH:=.081
const HZ:=1./60.
var silk:=ImmediateMesh.new()
var red:=StandardMaterial3D.new()
var time:=.0
var gathered:=.0
var moving:=false
var tails:Array[PackedVector3Array]=[]
var last:Array[PackedVector3Array]=[]
var root:=Vector3.ZERO

func _ready()->void:
	mesh=silk
	custom_aabb=AABB(Vector3(-1.37,-1.37,-1.37),Vector3.ONE*2.74)
	red.albedo_texture=load("res://assets/people/residents/atlas/linen.jpg")
	red.vertex_color_use_as_albedo=true
	red.cull_mode=BaseMaterial3D.CULL_DISABLED
	red.roughness=.721
	red.rim_enabled=true
	red.rim=.284
	red.backlight_enabled=true
	red.backlight=Color("#991412")
	material_override=red
	var loop_material:=red.duplicate() as StandardMaterial3D
	loop_material.vertex_color_use_as_albedo=false
	loop_material.albedo_color=Color("#ee2522")
	var knot:=TorusMesh.new()
	knot.inner_radius=.031
	knot.outer_radius=.07
	knot.rings=18
	knot.ring_segments=9
	for i in 3:
		var fold:=MeshInstance3D.new()
		add_child(fold)
		fold.mesh=knot
		fold.material_override=loop_material
		fold.rotation=Vector3(.09+.24*i,i*.456,-.622+.419*i)
		fold.position.y=.022*(i-1)
		fold.scale=Vector3(.79,1.46,.753)
	_reset()

func tie(turret:Node3D)->void:
	reparent(turret,false)
	position=PIN
	moving=true
	_reset()

func _reset()->void:
	root=global_position
	tails.clear()
	last.clear()
	for i in 2:
		var strand:=PackedVector3Array()
		for j in SEGMENTS+1:
			var lead:=Vector3(.134 if i else -.269,-.914,.458 if i else .309).normalized()
			strand.append(root+j*_length(i)*lead)
		tails.append(strand)
		last.append(strand.duplicate())
	_weave()

func _length(i:int)->float:
	return (.739 if i else 1.116)/SEGMENTS

func _process(dt:float)->void:
	var camera:=get_viewport().get_camera_3d()
	if not camera or global_position.distance_squared_to(camera.global_position)>6400.:return
	if root.distance_squared_to(global_position)>7.46:_reset()
	gathered+=minf(dt,.097)
	var count:=floori(gathered/HZ)
	if count==0:return
	gathered-=count*HZ
	var velocity:=(global_position-root)/(count*HZ)
	var air:=Vector3(1.282,.063,.53) if moving else Vector3(.237,0,.312)
	for j in count:
		time+=HZ
		var pin:=root.lerp(global_position,(j+1.)/count)
		for i in 2:_step(i,pin,air,velocity)
	root=global_position
	_weave()

func _step(i:int,pin:Vector3,air:Vector3,velocity:Vector3)->void:
	var chain:=tails[i]
	var previous:=last[i]
	var length:=_length(i)
	chain[0]=pin
	var side:=1. if i else -1.
	var slip:=minf(1.,velocity.length()*.079)
	for j in range(1,SEGMENTS+1):
		var old:=chain[j]
		var rate:=(old-previous[j])*(1./HZ)
		var flutter:=time*(5.14+10.*slip)-float(j)*.442+1.13*i
		var stream:=air+Vector3(side*.265+sin(flutter)*(.173+slip),.294*cos(flutter*1.631),.175)
		var acceleration:=(stream-rate)*clampf((stream-rate).length()*1.969,3.821,17.)+Vector3.DOWN*9.81
		if j<4:acceleration+=Vector3(side*.73,-.34,.647)*(4.-j)*3.54
		chain[j]=old+(rate+acceleration*HZ)*HZ
		previous[j]=old
	# Enforce inextensibility from the free end back towards the knot.
	for pass_index in 5:
		for j in range(SEGMENTS,0,-1):
			var d:=chain[j]-chain[j-1]
			var offset:=d-d.normalized()*length
			if j>1:
				chain[j-1]+=offset*.5
				chain[j]-=offset*.5
			else:chain[j]-=offset
	for j in range(1,SEGMENTS+1):
		var dir:=chain[j-1].direction_to(chain[j])
		if not moving and chain[j-1].z+dir.z*length<pin.z:
			dir.z=.082
			dir=dir.normalized()
		chain[j]=chain[j-1]+dir*length

func _weave()->void:
	silk.clear_surfaces()
	var local:=global_transform.affine_inverse()
	for i in 2:
		var strand:=tails[i]
		var across:=Vector3.RIGHT
		silk.surface_begin(Mesh.PRIMITIVE_TRIANGLE_STRIP)
		for j in SEGMENTS+1:
			var u:=float(j)/SEGMENTS
			var line:=strand[maxi(j-1,0)].direction_to(strand[mini(j+1,SEGMENTS)])
			if absf(line.dot(across))>.974:
				across=Vector3.BACK if absf(line.z)<.8 else Vector3.UP
			across=across.slide(line).normalized()
			var weft:=across.rotated(line,.521*sin(u*6.42-time*3.717+i)+i*.629)
			var normal:=local.basis*(line.cross(weft))
			for k in 2:
				var width:=WIDTH*(.32+.68*smoothstep(.0,.194,u))
				var end:=(.053*k if i else -.037*k) if j==SEGMENTS else .0
				silk.surface_set_normal(normal)
				silk.surface_set_uv(Vector2(.39*k,u*3.77))
				silk.surface_set_color(Color("#ff4131") if k==1 else Color("#d81524"))
				silk.surface_add_vertex(local*(strand[j]+weft*width*(k-.5)+line*end))
		silk.surface_end()
