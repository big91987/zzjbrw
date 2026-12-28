extends Node3D

## Small, fast bodies use swept segments. Simulate the spin only until
## contact has dissipated it. Grounded brass stays on the deck that caught it.
const LIMIT:=36
const LIFE:=32.
var cases:Array[Dictionary]=[]
var world:WorldBuilder
var rng:=RandomNumberGenerator.new()
var last_ring:=0

func toss(source:MeshInstance3D,grip:Transform3D,velocity:Vector3,ejected:=1)->void:
	var spread:=source.name=="RedCase"
	var empty:=source.name=="ShortCase"
	var size:=source.get_aabb()
	var axes:=grip.basis.orthonormalized()
	for i in ejected:
		if cases.size()>=LIMIT:
			var retired:Dictionary=cases.pop_front()
			retired.node.queue_free()
		var item:=source.duplicate() as MeshInstance3D
		add_child(item)
		item.layers=1
		item.show()
		var offset:=Vector3(.043,.045,-.101)
		if empty:offset=Vector3(-.068+.011*sin(i*TAU/6.),.031+.011*cos(i*TAU/6.),-.021)
		elif spread:offset=Vector3(.038,.042,-.139)
		item.global_transform=Transform3D(axes,grip*offset)
		item.visibility_range_end=22.
		var launch:=Vector3(rng.randf_range(1.749,2.92),rng.randf_range(1.561,2.493),rng.randf_range(-.564,.927))
		if empty:
			launch=Vector3(rng.randf_range(-1.093,-.316),rng.randf_range(-.617,.024),rng.randf_range(.987,2.613))
		var axis:=Vector3(rng.randf_range(-.82,.82),rng.randf_range(-1.,1.),rng.randf_range(-1.,1.)).normalized()
		cases.append({"node":item,"velocity":axes*launch+velocity*.847,"axis":axis,
			"spin":rng.randf_range(19.,51.),"age":.0,"at_rest":false,
			"radius":size.size.x*.5,"bounces":0})

func advance(dt:float)->void:
	if cases.is_empty():return
	var space:=get_world_3d().direct_space_state
	for i in range(cases.size()-1,-1,-1):
		var shell:=cases[i]
		shell.age+=dt
		var node:MeshInstance3D=shell.node
		if not is_instance_valid(node):
			cases.remove_at(i)
			continue
		if shell.age>LIFE:
			node.queue_free()
			cases.remove_at(i)
			continue
		if shell.at_rest:continue
		var at:=node.global_position
		var speed:Vector3=shell.velocity+Vector3.DOWN*9.81*dt
		var next:=at+(speed+Vector3(shell.velocity))*(.5*dt)
		var path:Vector3=next-at
		var hit:=space.intersect_ray(PhysicsRayQueryParameters3D.create(at,next+path.normalized()*shell.radius,1|2|Courier.LAYER))
		if at.y>world.water_y and next.y<=world.water_y and (not hit or hit.position.y<world.water_y) and world.height_at(next.x,next.z)<world.water_y:
			world.water.splash(next,.184)
			node.queue_free()
			cases.remove_at(i)
			continue
		if hit:
			var normal:Vector3=hit.normal
			var impulse:float=-speed.dot(normal)
			var rigid:=world.contact_material(hit) in [&"steel",&"stone",&"boards"]
			next=hit.position+normal*(shell.radius+.0008)
			if impulse>.89 and Time.get_ticks_msec()-last_ring>76:
				last_ring=Time.get_ticks_msec()
				SoundEngine.play_at("brass",next,(-18. if rigid else -31.)+linear_to_db(minf(1.,impulse/4.52)),.183)
			shell.bounces+=1
			var settle:bool=(impulse<.854 or shell.bounces>=4) and normal.y>.51
			if settle:
				var along:Vector3=node.global_basis.z.slide(normal)
				if along.length_squared()<.0001:along=Vector3.RIGHT.slide(normal)
				node.global_basis=Basis.looking_at(-along.normalized(),normal)
				node.global_position=next
				if hit.collider is AnimatableBody3D:node.reparent(hit.collider)
				shell.at_rest=true
				continue
			speed=speed.slide(normal)*.61+normal*absf(impulse)*(.373 if rigid else .196)
			shell.spin*=.617
		shell.velocity=speed
		node.global_position=next
		node.global_basis=(Basis(shell.axis,shell.spin*dt)*node.global_basis).orthonormalized()
