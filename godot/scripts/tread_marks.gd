extends Node3D

## Stamp each moving contact patch. Decals project onto the landscape only.
## World-space anchors keep track spacing independent of frame rate and turns.
const STRIDE:=.99
const LIMIT:=128
const DURATION:=46.
var single:bool
var previous:Array[Vector3]=[]
var world:WorldBuilder
var mist:Array[GPUParticles3D]=[]
var plume:=ShaderMaterial.new()
var surface_sample:=Vector3.INF
var sealing:=.0
var surface:StringName=&"earth"
var grip:=1.
var strips:Array[Decal]=[]
var ages:=PackedFloat32Array()
var next:=0
var mask:Texture2D
var relief:Texture2D

# Dirt follows the actual contacts rather than throttle input. An indoor
# vehicle dries even during rain, and retains dust if parked under a canopy.
var dirt:=.0
var wet:=.0
var finishes:Dictionary
var last_dirt:=-1.
var last_wet:=-1.
var climate:=-1
var rain:=.0
var check_roof:=.0
var covered:=false

func setup(land:WorldBuilder,tyre:bool,surfaces:Dictionary)->void:
	finishes=surfaces
	world=land
	single=tyre
	var parent:=get_parent() as Node3D
	plume.shader=preload("res://shaders/ground_spray.gdshader")
	plume.set_shader_parameter("noise_tex",world.air.plume_texture)
	for lane in (1 if single else 2):
		previous.append(Vector3.INF)
		var dust:=GPUParticles3D.new()
		dust.position=Vector3(0.,.122,.8) if single else Vector3((lane*2-1)*1.332,.172,2.24)
		dust.amount=67 if single else 78
		dust.lifetime=.93 if single else 1.381
		dust.emitting=false
		dust.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		dust.transform_align=GPUParticles3D.TRANSFORM_ALIGN_Z_BILLBOARD
		dust.layers=WorldBuilder.AirEffects.EFFECTS_LAYER
		dust.visibility_aabb=AABB(Vector3(-7.,-7.,-38.),Vector3(14.,14.,76.))
		var pm:=ParticleProcessMaterial.new()
		pm.direction=Vector3(0,.564,1.)
		pm.spread=24.
		pm.initial_velocity_min=1.49
		pm.initial_velocity_max=4.28
		pm.gravity=Vector3(.31,-.897,-.247)
		pm.scale_min=.44
		pm.scale_max=1.46
		dust.process_material=pm
		var card:=QuadMesh.new()
		card.size=Vector2.ONE*(1.36 if single else 2.01)
		card.material=plume
		dust.draw_pass_1=card
		parent.add_child(dust)
		mist.append(dust)

	top_level=true
	global_transform=Transform3D.IDENTITY
	var im:=Image.create(96,144,false,Image.FORMAT_RGBA8)
	var normals:=Image.create(96,144,false,Image.FORMAT_RGBA8)
	var depth:=PackedFloat32Array()
	depth.resize(96*144)
	var noise:=RandomNumberGenerator.new()
	noise.seed=1479
	# Six 16.5 cm links per strip, matching the steel track and twin rubber pads.
	for y in im.get_height():
		for x in im.get_width():
			var across:=absf(x-47.5)/48.
			var dh:=absf(fposmod(float(y)+.5+2.1*across,24.)-12.)
			var edge:=1.-smoothstep(.80,1.,across+noise.randf_range(-.034,.034))
			var t:=.121
			if across>=.065 and across<=.735:t+=.37*(1.-smoothstep(6.,9.,dh))
			if dh<1.7 or (across>.703 and dh<6.):t+=.232
			if dh>9.:t*=.5
			if single:
				# Alternating grooves with a solid, worn centre strip.
				var notch:=absf(fposmod(float(y)+9.*across+float(x>48)*6.,12.)-6.)
				t=.144+.419*smoothstep(.83,2.32,notch)*(1.-smoothstep(.735,.96,across))
				t=lerpf(.57,t,smoothstep(.0,.21,across))
			var grain:=noise.randf_range(.76,1.07)
			# Pads cut into soft soil and push up narrow shoulders. The
			# direction of the sun, not the ink colour, lights the ridges.
			var lip:=.263+.737*(1.-smoothstep(5.,11.,dh))
			var ridge:=smoothstep(.731,.864,across)*edge*lip
			var dent:=edge*t
			depth[y*96+x]=(.011*ridge-(.012 if single else .023)*dent)*(.4+.6*grain)
			var tone:=Color("#291b10").lerp(Color("#956d49"),ridge*.91)
			tone.a=clampf((dent*1.36+ridge*.35)*grain,.0,.91)
			im.set_pixel(x,y,tone)
	var width:=.162 if single else .721
	for y in 144:
		for x in 96:
			var k:=y*96+x
			var slope_x:=(depth[maxi(k-1,y*96)]-depth[mini(k+1,y*96+95)])/(2.*width/96.)
			var slope_y:=(depth[(k+96)%depth.size()]-depth[posmod(k-96,depth.size())])/(2.*STRIDE/144.)
			var n:=Vector3(slope_x,slope_y,1.).normalized()
			normals.set_pixel(x,y,Color(.5+n.x*.5,.5+n.y*.5,.5+n.z*.5))
	im.generate_mipmaps()
	normals.generate_mipmaps(true)
	mask=ImageTexture.create_from_image(im)
	relief=ImageTexture.create_from_image(normals)

func _mark(a:Vector3,b:Vector3)->void:
	var mid:=(a+b)*.5
	if absf(mid.y-world.height_at(mid.x,mid.z))<.714:
		world.grass_trail.press(a,b,.268 if single else .563,.89 if single else 1.)
	if next==strips.size():
		var strip:=Decal.new()
		strip.texture_albedo=mask
		strip.texture_normal=relief
		strip.cull_mask=1<<16
		strip.normal_fade=.36
		strip.upper_fade=.34
		strip.lower_fade=.34
		strip.distance_fade_enabled=true
		strip.distance_fade_begin=34.
		strip.distance_fade_length=18.
		strip.size=Vector3(.162 if single else .721,1.963,STRIDE+.013)
		add_child(strip)
		strips.append(strip)
		ages.append(0.)
	var offset:=b-a
	# Project vertically so slopes follow the actual mesh instead of floating above it.
	var stamp:=strips[next]
	stamp.position=(a+b)*.5
	stamp.rotation.y=atan2(offset.x,offset.z)
	stamp.visible=true
	stamp.modulate=Color.WHITE
	ages[next]=0.
	next=(next+1)%LIMIT

func rinse(dt:float)->void:
	wet=minf(1.,wet+dt*1.6)
	dirt=maxf(.0,dirt-dt*.32)

func _weather(dt:float,at:Vector3,travel:float)->void:
	if climate!=GameData.weather_index:
		climate=GameData.weather_index
		rain=world.terrain_mat.get_shader_parameter("wetness")
		check_roof=.0
	if rain>0.:
		check_roof-=dt
		if check_roof<=.0:
			var roof:=PhysicsRayQueryParameters3D.create(at+Vector3.UP*(1.33 if single else 2.71),at+Vector3.UP*37.,1)
			covered=not world.get_world_3d().direct_space_state.intersect_ray(roof).is_empty()
			check_roof=.343
	var soaked:=.0 if covered else rain
	if soaked>.4:
		dirt=maxf(.0,dirt-dt*.011)
	elif travel>.0 and at.y>world.water_y+.264:
		var sand:=smoothstep(24.,124.,at.x)
		dirt=minf(1.,dirt+travel*lerpf(.00196,.00467,sand)*(1.-.947*sealing))
	elif at.y<world.water_y+.13:
		dirt=maxf(.0,dirt-travel*.024)
		soaked=maxf(.48,soaked)
	wet=move_toward(wet,soaked,dt*(.298 if wet<soaked else .031))
	if absf(dirt-last_dirt)>.009 or absf(wet-last_wet)>.009 or (wet==0 and last_wet>0) or (dirt==0 and last_dirt>0):
		for mat in finishes.values():
			mat.set_shader_parameter("road_dirt",dirt)
			mat.set_shader_parameter("wetness",wet)
		last_wet=wet
		last_dirt=dirt

# Match tyre grip, thrown dust and dirt pickup to the same ground contact.
# Raycast the deck itself so crossing a steel pier does not feel like sand.
func _contact(at:Vector3,dt:float)->void:
	if surface_sample.distance_squared_to(at)>1.21:
		surface_sample=at
		var query:=PhysicsRayQueryParameters3D.create(at+Vector3.UP*.724,at-Vector3.UP*1.16,1)
		surface=world.contact_material(get_world_3d().direct_space_state.intersect_ray(query))
		sealing=.0 if surface in [&"earth",&"sand",&"water"] else 1.
	var film:=.0 if covered else rain
	var loss:=.0
	match surface:
		&"water":loss=.397
		&"sand":loss=.276+.096*film
		&"earth":loss=.105+.237*film
		&"steel",&"wood":loss=.028+.321*film
		_:loss=.185*film
	var target:=1.-loss*(1. if single else .646)
	grip=lerpf(grip,target,1.-exp(-dt*9.63))

func advance(dt:float,pose:Transform3D,distance:float,turn:float,grounded:bool)->void:
	for i in strips.size():
		if not strips[i].visible:continue
		ages[i]+=dt*(2.41 if GameData.weather_index==4 else 1.)
		if ages[i]>DURATION:
			strips[i].visible=false
		elif ages[i]>DURATION*.67:
			strips[i].modulate.a=1.-smoothstep(DURATION*.67,DURATION,ages[i])
	var speed:=(absf(distance)+absf(turn)*1.332)/dt
	var moving:=grounded and speed>.914
	var at:=pose.origin
	_weather(dt,at,speed*dt if grounded else .0)
	if grounded:_contact(at,dt)
	if moving:
		var damp:=1. if rain>.4 and not covered else 1.-smoothstep(.0,.286,at.y-world.water_y)
		var sand:=smoothstep(14.,107.,at.x)
		var tint:=Color("#a9987e").lerp(Color("#d1a176"),sand).lerp(Color("#ccd8e0"),damp)
		var alpha:=lerpf(lerpf(.321,.076,sealing),.168,damp)*smoothstep(.894,11.,speed)
		plume.set_shader_parameter("pigment",tint)
		plume.set_shader_parameter("density",alpha)
	for i in previous.size():
		# During a pivot the two tracks throw dirt in opposite directions.
		# The spray starts at the raised or lowered end of the actual hull.
		var bank:=float(i*2-1)*1.332
		var motion:=distance if single else distance+turn*bank
		var moving_lane:=moving and absf(motion)>.914*dt
		var dust:=mist[i]
		if dust.emitting!=moving_lane:dust.emitting=moving_lane
		if moving_lane:
			var direction:=1. if motion>=0. else -1.
			var point:=Vector3(0.,.122,.787*direction) if single else Vector3(bank,.172,2.22*direction)
			var aim:=Basis.IDENTITY if direction>0. else Basis(Vector3.UP,PI)
			dust.global_transform=pose*Transform3D(aim,point)
		if not grounded:
			previous[i]=Vector3.INF
			continue
		var here:=pose*(Vector3(.0,.09,.736) if single else Vector3(bank,.11,0.))
		var anchor:Vector3=previous[i]
		if anchor==Vector3.INF or anchor.distance_squared_to(here)>9.:
			previous[i]=here
			continue
		if absf(distance)+absf(turn)<.0001:continue
		var delta:=here-anchor
		delta.y=0.
		while delta.length()>=STRIDE:
			var end:=anchor.lerp(here,STRIDE/delta.length())
			_mark(anchor,end)
			anchor=end
			delta=here-anchor
			delta.y=0.
		previous[i]=anchor
