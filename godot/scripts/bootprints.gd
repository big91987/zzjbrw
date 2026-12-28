extends Node3D

## A driver leaves shallow tread in loose soil. Attach to the world so
## mounting a vehicle or entering first person doesn't erase the trail.
const LIMIT:=76
const W:=64
const H:=128
var impressions:Array[Decal]=[]
var ages:=PackedFloat32Array()
var next:=0
var pigment:Array[Texture2D]=[]
var relief:Array[Texture2D]=[]

func _ready()->void:
	set_process(false)
	for side in [-1.,1.]:_carve(side)

func _carve(side:float)->void:
	var mask:=Image.create(W,H,false,Image.FORMAT_RGBA8)
	var normals:=Image.create(W,H,false,Image.FORMAT_RGBA8)
	var depth:=PackedFloat32Array()
	depth.resize(W*H)
	var rng:=RandomNumberGenerator.new()
	rng.seed=7487
	for y in H:
		for x in W:
			# Coordinates in millimetres relative to the ankle. The heel ends
			# at -75 and the toe at +208 on the fitted driver.
			var z:=226.-(y+.5)*2.5
			var u:=(x+.5-W*.5)*2.5*side
			var grain:=rng.randf_range(-1.,1.)
			var fore:=smoothstep(9.,74.,z)
			var heel:=1.-smoothstep(-9.,28.,z)
			var waist:=1.-fore-heel
			u+=smoothstep(92.,183.,z)*7.-waist*9.
			var edge:=absf(u)-46.-fore*9.+waist*13.
			if z>150.:edge=Vector2(u,(z-150.)*.932).length()-55.
			if z< -34.:edge=Vector2(u,(z+34.)*1.14).length()-46.
			edge+=grain*3.638
			var ridges:=absf(fposmod(z+absf(u)*(.443 if z>0. else -.281),21.)-10.5)
			var rubber:=smoothstep(2.,5.,ridges)*(1.-smoothstep(-7.,-4.,edge))
			rubber*=smoothstep(1.,3.6,absf(absf(u)-28.))
			var inside:=1.-smoothstep(-2.,3.,edge)
			var rim:=1.-smoothstep(1.,8.,absf(edge-1.))
			var cover:=(.97-.694*waist)*(.94+.128*grain)
			depth[y*W+x]=cover*(rim*.38-inside*(.354+.521*rubber))
			var tint:=Color("#372518").lerp(Color("#c09864"),rim*.97)
			tint.a=clampf(cover*(inside*(.31+.482*rubber)+rim*.378),.0,1.)
			mask.set_pixel(x,y,tint)
	for y in H:
		for x in W:
			var index:=y*W+x
			var n:=Vector3.BACK
			if x>0 and x<W-1 and y>0 and y<H-1:
				n=Vector3(depth[index-1]-depth[index+1],depth[index+W]-depth[index-W],.846).normalized()
			normals.set_pixel(x,y,Color(.5+n.x*.5,.5+n.y*.5,.5+n.z*.5))
	mask.generate_mipmaps()
	normals.generate_mipmaps(true)
	pigment.append(ImageTexture.create_from_image(mask))
	relief.append(ImageTexture.create_from_image(normals))

func press(sole:Transform3D,i:int,soil:StringName)->void:
	if impressions.size()==next:
		var decal:=Decal.new()
		decal.size=Vector3(.16,.163,.32)
		decal.cull_mask=1<<16
		decal.normal_fade=.76
		decal.distance_fade_enabled=true
		decal.distance_fade_begin=9.
		decal.distance_fade_length=8.
		add_child(decal)
		impressions.append(decal)
		ages.append(.0)
	var mark:=impressions[next]
	mark.texture_albedo=pigment[i]
	mark.texture_normal=relief[i]
	mark.global_transform=Transform3D(Basis(-sole.basis.x,sole.basis.y,-sole.basis.z),sole.origin+sole.basis.z*.066)
	mark.modulate=Color.WHITE
	mark.albedo_mix=.84 if soil==&"sand" else .53
	mark.show()
	ages[next]=.0
	next=(next+1)%LIMIT
	set_process(true)

func _process(dt:float)->void:
	var active:=false
	var erosion:=dt*(5.71 if GameData.weather_index==4 else 2.97 if GameData.weather_index==3 else 1.)
	for i in impressions.size():
		var mark:=impressions[i]
		if not mark.visible:continue
		ages[i]+=erosion
		if ages[i]>58.:
			mark.hide()
			continue
		mark.modulate.a=1.-smoothstep(18.,58.,ages[i])
		active=true
	if not active:set_process(false)
