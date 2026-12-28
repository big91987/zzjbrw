extends RefCounted

## A 51.2 m square follows ground contacts in whole texel increments.
## RG stores the lay of the stems, B the pressure, A the instant of contact.
## Premultiplication keeps the direction and time correct along a soft edge.
const SIZE:=256
const CELL:=.2
const LIFE:=20.
var map:=Image.create(SIZE,SIZE,false,Image.FORMAT_RGBAF)
var texture:ImageTexture
var plants:Array[ShaderMaterial]=[]
var corner:=-Vector2i.ONE*(SIZE>>1)
var focus:=Vector2.ZERO
var clock:=.0
var last:=-LIFE
var dirty:=false

func bind(material:ShaderMaterial)->void:
	if not texture:texture=ImageTexture.create_from_image(map)
	material.set_shader_parameter("grass_press",texture)
	plants.append(material)

func _centre(at:Vector2)->void:
	var middle:=Vector2i((at/CELL).floor())
	var half:=Vector2i.ONE*(SIZE>>1)
	var shift:=middle-(corner+half)
	# Align the storage to texels, but fade around the path in world space.
	# Recentring the backing image must never restart or erase the far edge.
	if shift.abs().x<17 and shift.abs().y<17:return
	var bounds:=Rect2i(0,0,SIZE,SIZE)
	var keep:=bounds.intersection(Rect2i(shift,bounds.size))
	var image:=Image.create(SIZE,SIZE,false,Image.FORMAT_RGBAF)
	if keep.has_area():image.blit_rect(map,keep,keep.position-shift)
	corner+=shift
	map=image

func press(start:Vector3,end:Vector3,radius:float,pressure:float)->void:
	var a:=Vector2(start.x,start.z)
	var b:=Vector2(end.x,end.z)
	var dir:=a.direction_to(b)
	if dir.is_zero_approx():return
	# A pair of tracks straddles one path. A small dead band prevents
	# the outer fade from oscillating when they stamp alternate frames.
	if clock-last>=LIFE or b.distance_squared_to(focus)>144.:
		focus=b
	else:
		focus=b+(focus-b).limit_length(1.48)
	_centre(focus)
	var low:=Vector2i(((a.min(b)-Vector2.ONE*radius)/CELL).floor())-corner
	var high:=Vector2i(((a.max(b)+Vector2.ONE*radius)/CELL).floor())-corner
	for y in range(maxi(0,low.y),mini(SIZE,high.y+1)):
		for x in range(maxi(0,low.x),mini(SIZE,high.x+1)):
			var p:=(Vector2(corner)+Vector2(x+.5,y+.5))*CELL
			var edge:=p-Geometry2D.get_closest_point_to_segment(p,a,b)
			var strength:=pressure*(1.-smoothstep(radius*.5,radius,edge.length()))
			if strength<.006:continue
			var old:=map.get_pixel(x,y)
			if old.b>strength and old.a/old.b>clock-.84:continue
			var lay:=(dir+edge*(.833/radius)).normalized()
			map.set_pixel(x,y,Color(lay.x*strength,lay.y*strength,strength,clock*strength))
	last=clock
	dirty=true

func advance(dt:float)->void:
	if clock-last>=LIFE:return
	clock+=dt
	if dirty and texture:
		texture.update(map)
		for mat in plants:mat.set_shader_parameter("grass_focus",focus)
		dirty=false
	var region:=Vector4(corner.x*CELL,corner.y*CELL,1./(SIZE*CELL),clock)
	if clock-last>=LIFE:
		region.z=.0
		map.fill(Color(0.,0.,0.,0.))
		clock=.0
		last=-LIFE
	for mat in plants:mat.set_shader_parameter("grass_region",region)
