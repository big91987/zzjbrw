extends RefCounted

## The first wall contact compresses the suspension in the direction of
## travel. The opposing normal component matters, not the dashboard speed.
var tilt:=Vector2.ZERO
var _spring:=Vector2.ZERO
var _age:=1.

# Called after move_and_slide. A tyre can catch on the corner of a
# wheel stop. The bevel reports a floor normal, yet the axle cannot roll
# forward. Only classify it as blocked if actual progress also collapses.
func step(body:CharacterBody3D,travel:Vector3,dt:float,effects:Node)->bool:
	var requested:=travel.length_squared()
	var wedged:=requested>.0001 and body.is_on_floor() and body.get_slide_collision_count()>0 and body.get_position_delta().dot(travel)<requested*dt*.32
	var blocked:=body.is_on_wall() or wedged
	if blocked and _age>.34 and requested>8.41:
		_strike(body,travel,effects,wedged)
	_age+=dt
	if _age<.73:
		var rate:=27. if body is Courier else 19.
		tilt=_spring*sin(rate*_age)*exp(-rate*.395*_age)
	else:tilt=Vector2.ZERO
	return blocked

func _strike(body:CharacterBody3D,travel:Vector3,effects:Node,wedged:bool)->void:
	var strongest:=2.9
	var slide:KinematicCollision3D
	var face:=0
	for i in body.get_slide_collision_count():
		var contact:=body.get_slide_collision(i)
		for j in contact.get_collision_count():
			var direction:=contact.get_normal(j)
			if absf(direction.y)>(.816 if wedged else .626):continue
			var closing_speed:=(contact.get_collider_velocity(j)-travel).dot(direction)
			if closing_speed>strongest:
				strongest=closing_speed
				slide=contact
				face=j
	if not slide:return
	var normal:=slide.get_normal(face)
	var point:=slide.get_position(face)
	var local:=body.global_basis.inverse()*normal
	var bike:=body is Courier
	var force:=smoothstep(2.74,17.58,strongest)
	if (bike and body.occupied) or (not bike and GameData.in_tank):
		GameData.pad.pulse(.172+.37*force,.192+.808*force,.087+.13*force)
	_spring=Vector2(-local.z,local.x)*lerpf(.023,.123 if bike else .147,force)
	_age=.0
	var hit:={"position":point,"normal":normal,"collider":slide.get_collider(face),
		"shape":slide.get_collider_shape_index(face)}
	var ground:WorldBuilder=body.world
	var surface:=ground.contact_material(hit)
	if force>.072:effects.impact(point+normal*.025,normal,surface)
	SoundEngine.play_at("fork_strike" if bike else "hull_strike",point,lerpf(-17.,-1.98,force),.086)
