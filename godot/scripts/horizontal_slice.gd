extends RefCounted

## Horizontal section of the actual collision mesh. Used at the shoreline
## for foam and at chest height to read rooms and door openings on the map.
## The same walk projects roof heights onto the ground for the rainfall pass.
static func draw(mask:Image,body:StaticBody3D,height:float,center:=Vector2.ZERO,span:=GameData.WORLD_SIZE,roof:Image=null,wind:=Vector2.ZERO)->void:
	var scale_px:=mask.get_width()/span
	var offset_px:=Vector2.ONE*(span*.5)-center
	var project:=Transform3D(Vector3(scale_px,0,0),Vector3(wind.x*scale_px,1.,wind.y*scale_px),
		Vector3(0,0,scale_px),Vector3(offset_px.x*scale_px-.5,0.,offset_px.y*scale_px-.5))
	for collider in body.get_children():
		if not collider is CollisionShape3D or not collider.shape is ConcavePolygonShape3D:continue
		var vertices:PackedVector3Array=collider.global_transform*collider.shape.get_faces()
		var projected:=project*vertices if roof else PackedVector3Array()
		for i in range(0,vertices.size(),3):
			var a:=vertices[i]
			var b:=vertices[i+1]
			var c:=vertices[i+2]
			if roof and maxf(a.y,maxf(b.y,c.y))>height-.57:
				var p:=projected[i]
				var side_a:=projected[i+1]-p
				var side_b:=projected[i+2]-p
				# A downward ray only hits the upper side of a triangle.
				# Reject edge-on trim before walking any pixel rows.
				var area:=side_a.x*side_b.z-side_b.x*side_a.z
				if area>.004:_rain_depth(roof,p,side_a,side_b,area)
			# Put the vertex alone on its side of the plane first.
			if (b.y<height)==(c.y<height):
				if (a.y<height)==(b.y<height):continue
			elif (a.y<height)==(c.y<height):
				var tmp:=b
				b=a
				a=tmp
			else:
				var tmp:=c
				c=a
				a=tmp
			var u:=a.lerp(b,(height-a.y)/(b.y-a.y))
			var v:=a.lerp(c,(height-a.y)/(c.y-a.y))
			var start:=(Vector2(u.x,u.z)+offset_px)*scale_px
			var stop:=(Vector2(v.x,v.z)+offset_px)*scale_px
			var count:=maxi(1,ceili(start.distance_to(stop)))
			for k in count+1:
				var pixel:=Vector2i(start.lerp(stop,float(k)/count).round())-Vector2i.ONE
				mask.fill_rect(Rect2i(pixel,Vector2i(2,2)),Color.WHITE)


# A light-space depth map, looking along the path of the rain. Sloped roofs,
# storeys, loading bays and holes in a roof retain their actual height. Build
# it during the existing collision walk, outside the frame loop.
static func _rain_depth(image:Image,p:Vector3,u:Vector3,v:Vector3,area:float)->void:
	var t:=p+u
	var s:=p+v
	var dim:=image.get_width()
	var x0:=maxi(0,ceili(minf(p.x,minf(t.x,s.x))))
	var x1:=mini(dim-1,floori(maxf(p.x,maxf(t.x,s.x))))
	var z0:=maxi(0,ceili(minf(p.z,minf(t.z,s.z))))
	var z1:=mini(dim-1,floori(maxf(p.z,maxf(t.z,s.z))))
	if x0>x1 or z0>z1:return
	var dx:=Vector2(v.z,-u.z)/area
	var dz:=Vector2(-v.x,u.x)/area
	var dy:=Vector2(u.y,v.y)
	for z in range(z0,z1+1):
		var q:=dz*(z-p.z)+dx*(x0-p.x)
		for x in range(x0,x1+1):
			if q.x>=-.0001 and q.y>=-.0001 and q.x+q.y<=1.0001:
				var y:=p.y+q.dot(dy)
				if y>image.get_pixel(x,z).r:image.set_pixel(x,z,Color(y,0,0))
			q+=dx

# Thick trunks and boulders use upright cylinder contacts. Solve for the
# highest intersection along the slanted ray, clipped to the post's caps.
static func trunk(image:Image,center:Vector3,radius:float,height:float,wind:Vector2)->void:
	var step:=GameData.WORLD_SIZE/image.get_width()
	var bottom:=center.y-height*.5
	var base:=Vector2(center.x,center.z)+wind*bottom+Vector2.ONE*GameData.HALF_WORLD
	var top:=base+wind*height
	var lo:=((base.min(top)-Vector2.ONE*radius)/step-Vector2.ONE*.5).ceil().max(Vector2.ZERO)
	var hi:=((base.max(top)+Vector2.ONE*radius)/step-Vector2.ONE*.5).floor().min(Vector2.ONE*(image.get_width()-1))
	var k:=maxf(.0000001,wind.length_squared())
	for z in range(int(lo.y),int(hi.y)+1):
		for x in range(int(lo.x),int(hi.x)+1):
			var d:=Vector2(x+.5,z+.5)*step-base
			var along:=d.dot(wind)
			var disc:=along*along-k*(d.length_squared()-radius*radius)
			if disc<.0:continue
			var reach:=sqrt(disc)
			if along+reach<.0 or along-reach>k*height:continue
			var y:=bottom+minf(height,(along+reach)/k)
			if y>image.get_pixel(x,z).r:image.set_pixel(x,z,Color(y,0,0))
