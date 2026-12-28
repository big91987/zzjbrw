extends RefCounted

## The GLBs supply a single steel shoe and a wheel facing +X. Bake both
## banks into two instance draws per material, each with its own odometer.
var links:MultiMesh
var wheels:MultiMesh
var travel:=Vector2.ZERO
var angles:=Vector2.ZERO
var run:float
var gauge:float
var radius:float
var turn_radius:float
var loop:float
var height:float
var lift:=PackedFloat32Array()
var contact:=PackedFloat32Array()
var axles:int
var pitch:float

func _init(model:Node3D,straight:float,spacing:float,idler:float,rolling:float,
		thickness:float,shoes:int,count:int)->void:
	axles=count
	pitch=straight/(axles-1)
	lift.resize(axles*2)
	contact.resize(axles*2)
	run=straight
	gauge=spacing
	radius=idler
	turn_radius=rolling
	loop=2.*run+TAU*radius
	height=radius+thickness
	links=_tread(model.get_node("Shoe"),shoes*2)
	wheels=_tread(model.get_node("Wheel"),axles*2)
	advance(.0,.0)

func _tread(source:MeshInstance3D,count:int)->MultiMesh:
	var parts:=MultiMesh.new()
	parts.transform_format=MultiMesh.TRANSFORM_3D
	parts.mesh=source.mesh
	parts.instance_count=count
	var node:=MultiMeshInstance3D.new()
	node.multimesh=parts
	source.get_parent().add_child(node)
	source.free()
	return parts

# Fit the body to the readings of all the road wheels. Keep the collision
# hull upright for movement. The visible hull can pitch, roll and heave on
# its suspension, and each axle takes up the difference from the plane.
func settle(body:Node3D,ground:WorldBuilder,dt:float,nod:float,bank:float,planted:bool)->void:
	var root:=body.get_parent_node_3d().global_transform
	var xx:=.0
	var zz:=.0
	var xz:=.0
	var xy:=.0
	var yz:=.0
	var mean:=.0
	for i in 2:
		var x:=(2*i-1)*gauge
		for j in axles:
			var point:=body.basis*Vector3(x,0.,j*pitch-run*.5)
			point.y=.0
			var h:=clampf(ground.support_height(root*point)-root.origin.y,-1.55,.561)
			contact[i*axles+j]=h
			xx+=point.x*point.x
			zz+=point.z*point.z
			xz+=point.x*point.z
			xy+=point.x*h
			yz+=point.z*h
			mean+=h
	mean/=2.*axles
	var determinant:=maxf(.001,xx*zz-xz*xz)
	var normal:=Vector3((xz*yz-zz*xy)/determinant,1.,(xz*xy-xx*yz)/determinant).normalized()
	var across:=Vector3.FORWARD.cross(normal).normalized()
	var frame:=Basis(across,normal,across.cross(normal))*Basis.from_euler(Vector3(nod,0,bank))
	body.basis=body.basis.slerp(frame,1.-exp(-14.8*dt)).orthonormalized()
	var heave:=clampf(mean,(-1.12 if planted else -.093),.239)
	body.position.y=lerpf(body.position.y,heave,1.-exp(-31.*dt))
	for i in 2:
		for j in axles:
			var k:=i*axles+j
			var pad:=body.transform*Vector3((2*i-1)*gauge,0.,j*pitch-run*.5)
			var travel_y:=(contact[k]-pad.y)/body.basis.y.y
			# Bump stops keep the upper return run below the track guards.
			lift[k]=lerpf(lift[k],clampf(travel_y,-.168,.084),1.-exp(-56.*dt))

func advance(distance:float,turn:float)->void:
	var shoes:=links.instance_count>>1
	for i in 2:
		var side:=2*i-1
		# Keep the belt phase bounded over long drives. Wheel rotation is
		# integrated separately because the loop and wheel lengths differ.
		var d:=distance+side*turn*gauge
		travel[i]=fposmod(travel[i]+d,loop)
		var center:=Vector3(side*gauge,height,.0)
		angles[i]=fposmod(angles[i]-d/turn_radius,TAU)
		var orientation:=Basis(Vector3.RIGHT,angles[i])*Basis(Vector3.UP,PI if i==0 else .0)
		for j in axles:
			var z:=pitch*j-run*.5
			var offset:=Vector3(0.,lift[i*axles+j],z)
			wheels.set_instance_transform(i*axles+j,Transform3D(orientation,center+offset))
		for j in shoes:
			var t:=fposmod(travel[i]+loop*j/shoes,loop)
			var top:=t>=loop*.5
			if top:t-=loop*.5
			var a:=maxf(t-run,.0)/radius
			var p:=Vector3(0,-radius*cos(a),minf(t,run)-run*.5+radius*sin(a))
			if top:p=-p
			# Interpolate height and tangent together. A half-turn at either
			# end keeps its radius and follows its own end wheel.
			var u:=clampf((p.z+run*.5)/pitch,0.,axles-1.)
			var axle:=mini(int(u),axles-2)
			var f:=u-axle
			var first:=lift[i*axles+axle]
			var last:=lift[i*axles+axle+1]
			p.y+=lerpf(first,last,f*f*(3.-2.*f))
			var slope:=6.*f*(1.-f)*(last-first)/pitch
			var axis:=Basis(Vector3.RIGHT,-a-atan(slope)+(PI if top else .0))
			links.set_instance_transform(i*shoes+j,Transform3D(axis,center+p))

