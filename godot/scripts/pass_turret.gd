extends RefCounted

## Both barrels share the geared base. Each shell leaves the end of the
## barrel that actually recoils, after a visible and audible lock warning.
const SPEED:=54.
const ALERT:=1.04
var mount:Node3D
var dish:Node3D
var guns:Array[MeshInstance3D]=[]
var next:=0
var extension:=0.
var settle:=Vector2.ZERO
var lamp:=OmniLight3D.new()
var lock_on:=false

func setup(model:Node3D)->void:
	mount=model.get_node("Turret")
	for key in ["West","East"]:
		var gun:=model.get_node(key) as MeshInstance3D
		gun.reparent(mount,false)
		guns.append(gun)
	dish=model.get_node("Finder")
	dish.reparent(mount,false)
	dish.position=Vector3(0,4.535,1.838)
	extension=-guns[0].mesh.get_aabb().position.z+.033
	lamp.position=Vector3(0,3.589,-1.722)
	lamp.light_color=Color("#ff481a")
	lamp.light_energy=0.
	lamp.omni_range=6.48
	mount.add_child(lamp)
	mount.rotation.y=1.876

func step(e:Dictionary,dt:float,target:Vector3,combat:Node)->void:
	var pivot:=mount.global_position+Vector3.UP*1.63
	var delta:=target-pivot
	var distance:=Vector2(delta.x,delta.z).length()
	dish.rotation.y+=dt*1.823
	for i in guns.size():
		settle[i]=move_toward(settle[i],0.,dt*1.81)
		guns[i].position.z=-2.17+settle[i]
	if distance>92.:
		mount.rotation.y=rotate_toward(mount.rotation.y,1.876,dt*.441)
		for gun in guns:gun.rotation.x=move_toward(gun.rotation.x,.101,dt*.317)
		lamp.light_energy=0.
		lock_on=false
		return
	var slide:=guns[next]
	var side:=slide.position.x
	var desired:=atan2(-delta.x,-delta.z)+asin(clampf(side/maxf(distance,1.),-1.,1.))
	mount.rotation.y=rotate_toward(mount.rotation.y,desired,dt*.91)
	var shaft:=target-slide.global_position
	var run:=Vector2(shaft.x,shaft.z).length()
	var elevated:=shaft.y
	for i in 3:
		var flight:=maxf(Vector2(run,elevated).length()-extension,0.)/SPEED
		elevated=shaft.y+.5*combat.GRAVITY*flight*flight
	var elevation:=atan2(elevated,run)
	for gun in guns:
		gun.rotation.x=move_toward(gun.rotation.x,clampf(elevation,-.263,.576),dt*.682)
	var bore:=-slide.global_basis.z
	var muzzle:=slide.global_position+bore*extension
	var space:=mount.get_world_3d().direct_space_state
	var walls:=1 if GameData.in_tank else 3
	var ready:=shaft.length()>extension+1.06 and absf(angle_difference(mount.rotation.y,desired))<.043 and absf(slide.rotation.x-elevation)<.034
	e.cd-=dt
	if not ready or space.intersect_ray(PhysicsRayQueryParameters3D.create(pivot,target,walls)) or space.intersect_ray(PhysicsRayQueryParameters3D.create(slide.global_position,muzzle,walls)):
		e.cd=maxf(e.cd,.201)
		lamp.light_energy=0.
		lock_on=false
		return
	if e.cd>ALERT:return
	if not lock_on:
		SoundEngine.play_at("rangefinder",pivot,-7.5,.03)
		lock_on=true
		e.cd=ALERT
	lamp.light_energy=6.611+5.232*sin((ALERT-e.cd)*31.)
	if e.cd>0.:return
	SoundEngine.play_at("cannon",muzzle,-1.)
	combat.spawn_shell(muzzle,bore*SPEED,e.cfg.atk,6.,false)
	settle[next]=.732
	next=1-next
	lamp.light_energy=0.
	lock_on=false
	e.cd=3.2

func collapse(node:Node3D)->void:
	lamp.light_energy=0.
	# The lift drops beneath the closed highway hatch. Release the traffic
	# collider immediately so a driver close to the wreck can back out.
	for child in node.get_children():
		if child is StaticBody3D:
			child.collision_layer=0
	var fall:=node.create_tween()
	fall.set_parallel(true)
	fall.tween_property(node,"position:y",node.position.y-10.43,1.747).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN)
	fall.tween_property(mount,"rotation:z",.353,1.537)
	for gun in guns:fall.tween_property(gun,"rotation:x",-.157,.764)
	fall.chain().tween_callback(node.queue_free)
