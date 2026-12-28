extends Node3D

## Bullet pits use a recessed normal and a raised fracture lip. Heavy
## impacts scorch a wider area. Only terrain and solid structures receive
## projections, so a passing character never carries a wall mark away.
const LIMIT:=96
const SIDE:=128
const SOIL:=1<<16
const MASONRY:=1<<12
var marks:Array[Decal]=[]
var age:=PackedFloat32Array()
var paints:Array[Texture2D]=[]
var bumps:Array[Texture2D]=[]
var next:=0
var rng:=RandomNumberGenerator.new()

func _ready()->void:
	rng.seed=604412
	_texture(false)
	_texture(true)

func _texture(blast:bool)->void:
	var soot:=Image.create(SIDE,SIDE,false,Image.FORMAT_RGBA8)
	var dent:=Image.create(SIDE,SIDE,false,Image.FORMAT_RGBA8)
	var relief:=PackedFloat32Array()
	relief.resize(SIDE*SIDE)
	var noise:=FastNoiseLite.new()
	noise.seed=2912
	noise.frequency=.123
	noise.fractal_octaves=5
	for y in SIDE:
		for x in SIDE:
			var p:=Vector2(x+.5,y+.5)*(2./SIDE)-Vector2.ONE
			var rough:=noise.get_noise_2d(x,y)
			var speck:=rng.randf()
			var spoke:=noise.get_noise_2d(p.normalized().x*78.,p.normalized().y*78.)
			var d:=maxf(.0,p.length()*(1.+spoke*.213)+.161*rough)
			var lip:=1.-smoothstep(.013,.116,absf(d-.279))
			var clarity:=1.-smoothstep(.539,.964,p.length())
			var opacity:=1.-smoothstep(.389,.584,d)
			var chips:=smoothstep(.131,.473,rough+.254*(speck-.49))
			var base:=Color(.062,.049,.041)
			var h:=-1.728*(1.-smoothstep(.049,.239,d))+.387*lip
			if blast:
				var sheet:=1.-smoothstep(.182,.897,d+.296*rough)
				var streak:=smoothstep(.062,.623,spoke-.116*speck)
				opacity=clampf(sheet*.887+.53*streak+.144*rough,.0,1.)
				base=Color("#1a1512").lerp(Color("#5e4634"),chips*.819)
				h=h*.517+.137*streak
			else:
				var rim:=smoothstep(.174,.278,d)*(1.-smoothstep(.267,.473,d))
				base=base.lerp(Color("#b19478"),rim*(.732+.255*speck))
				var crack:=smoothstep(.279,.516,spoke)*smoothstep(.218,.339,d)
				base=base.darkened(crack*.577)
				opacity=clampf(opacity*.981+chips*.898+crack*.83,0.,1.)
				h+=.359*chips-.214*crack
			base.a=opacity*clarity
			soot.set_pixel(x,y,base)
			relief[y*SIDE+x]=h*clarity+rough*.11+speck*.039
	for y in SIDE:
		for x in SIDE:
			var i:=y*SIDE+x
			var n:=Vector3(0,0,1)
			if x>0 and x<SIDE-1 and y>0 and y<SIDE-1:
				n=Vector3(relief[i-1]-relief[i+1],relief[i+SIDE]-relief[i-SIDE],.456).normalized()
			dent.set_pixel(x,y,Color(.5+.5*n.x,.5+.5*n.y,.5+.5*n.z))
	soot.generate_mipmaps()
	dent.generate_mipmaps(true)
	paints.append(ImageTexture.create_from_image(soot))
	bumps.append(ImageTexture.create_from_image(dent))

func stamp(hit:Dictionary,blast:float)->void:
	var body:=hit.get("collider") as StaticBody3D
	if not body or body.collision_layer&1==0 or not hit.has("normal"):return
	var n:Vector3=hit.normal
	if n.length_squared()<.9:return
	var host:=body.get_parent()
	var mask:=MASONRY
	if host is MeshInstance3D:
		mask=host.layers&(SOIL|MASONRY)
	elif not body is AnimatableBody3D and body.name!="zz_solid":return
	if mask==0:return
	if next==marks.size():
		var decal:=Decal.new()
		decal.normal_fade=.56
		decal.upper_fade=.26
		decal.lower_fade=.29
		decal.distance_fade_enabled=true
		decal.distance_fade_length=13.
		add_child(decal)
		marks.append(decal)
		age.append(.0)
	var mark:=marks[next]
	# A mark on a moving door stays with that leaf until the slot is reused.
	var anchor:Node3D=self
	if body is AnimatableBody3D:anchor=body
	if mark.get_parent()!=anchor:mark.reparent(anchor,false)
	var heavy:=int(blast>.0)
	var diameter:=rng.randf_range(.142,.211) if not heavy else clampf(blast*.89,1.48,6.21)
	var depth:=minf(.38,diameter*.39) if mask==MASONRY else diameter*.696
	mark.texture_albedo=paints[heavy]
	mark.texture_normal=bumps[heavy]
	mark.cull_mask=mask
	mark.distance_fade_begin=42. if heavy else 16.
	mark.size=Vector3(diameter,depth,diameter*rng.randf_range(.887,1.08))
	var along:=Vector3.UP if absf(n.y)<.93 else Vector3.RIGHT
	var across:=along.cross(n).normalized().rotated(n,rng.randf_range(.0,TAU))
	mark.global_transform=Transform3D(Basis(across,n,across.cross(n)),hit.position)
	mark.modulate=Color.WHITE
	mark.show()
	age[next]=0.
	next=(next+1)%LIMIT

func advance(dt:float)->void:
	for i in marks.size():
		var mark:=marks[i]
		if not mark.visible:continue
		var lifetime:=146. if mark.size.x>1. else 56.
		age[i]+=dt*(1.893 if GameData.weather_index==4 else 1.)
		if age[i]>lifetime:mark.hide()
		elif age[i]>lifetime*.764:mark.modulate.a=1.-smoothstep(lifetime*.764,lifetime,age[i])
