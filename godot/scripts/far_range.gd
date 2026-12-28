extends RefCounted

## The far slopes start at the exact outer vertices of the playable square.
## Each spoke runs out to a common radial distance, so there is neither a
## circular gap at the four sides nor a second surface over the corners.
const RINGS:=82
const HORIZON:=1790.

static func build(world:WorldBuilder)->ArrayMesh:
	var cells:=WorldBuilder.GRID
	var stride:=cells+1
	var perimeter:=cells*4
	var points:=PackedVector3Array()
	var normals:=PackedVector3Array()
	var triangles:=PackedInt32Array()
	points.resize((RINGS+1)*perimeter)
	normals.resize(points.size())
	triangles.resize(RINGS*perimeter*6)
	for i in cells:
		points[i]=world.ground_vertices[i*stride+cells]
		points[cells+i]=world.ground_vertices[cells*stride+cells-i]
		points[2*cells+i]=world.ground_vertices[(cells-i)*stride]
		points[3*cells+i]=world.ground_vertices[i]
	for column in perimeter:
		var edge:=points[column]
		var anchor:=Vector2(edge.x,edge.z)
		var ray:=anchor.normalized()*HORIZON-anchor
		var reach:=ray.length()
		var next:=(column+1)%perimeter
		for ring in range(1,RINGS+1):
			var at:=ring*perimeter+column
			var t:=pow(float(ring)/RINGS,1.565)
			var xz:=anchor+ray*t
			var height:=_height(world,xz,reach*t,edge.y)
			points[at]=Vector3(xz.x,height,xz.y)
			var side:=ring*perimeter+next
			var start:=(at-perimeter)*6
			triangles[start]=at-perimeter
			triangles[start+1]=at
			triangles[start+2]=side
			triangles[start+3]=at-perimeter
			triangles[start+4]=side
			triangles[start+5]=side-perimeter
	for ring in RINGS+1:
		var base:=ring*perimeter
		for i in perimeter:
			var index:=base+i
			var along:=points[base+(i+1)%perimeter]-points[base+(i+perimeter-1)%perimeter]
			var slope:=points[index+perimeter if ring<RINGS else index]-points[index-perimeter if ring else index]
			normals[index]=along.cross(slope).normalized()
	var arrays:=[]
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX]=points
	arrays[Mesh.ARRAY_NORMAL]=normals
	arrays[Mesh.ARRAY_INDEX]=triangles
	var mesh:=ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,arrays)
	return mesh

static func _height(world:WorldBuilder,p:Vector2,d:float,border:float)->float:
	# Wind cuts a chain of shelves in the south. In the north the same
	# fault rises into high cirques cut by several long, dark valleys.
	var broad:=world.noise_base.get_noise_2dv(p*.816)
	var rock:=world.noise_detail.get_noise_2dv(p*.874)
	var folds:=world.noise_ridge.get_noise_2d(p.x*.927+p.y*.286,p.y*.78+rock*3.6)
	var arid:=smoothstep(-132.,461.,p.y+p.x*.371)
	var northern:=smoothstep(-133.,-774.,p.y+p.x*.051)
	var shoulder:=1.-smoothstep(26.,168.,absf(d-132.+broad*79.+rock*24.))
	var foothill:=maxf(2.,20.+broad*18.+rock*7.4+folds*8.)
	foothill+=shoulder*(23.+21.*folds+8.*rock)
	var table:=smoothstep(-.188,.11,broad+folds*.126)
	var shelf:=22.+42.*table+33.*smoothstep(.22,.33,broad+.241*folds)+rock*8.1
	var mid:=lerpf(46.+43.*folds+57.*broad+rock*11.,shelf,arid)
	var h:=lerpf(foothill,mid,smoothstep(147.,461.,d))
	var fault:=p.y+.14*p.x+149.*sin(p.x*.0046)
	var divide:=1.-smoothstep(87.,531.,absf(fault+1056.))
	var massif:=world.noise_base.get_noise_2d(p.x*.457+115.,p.y*.389)
	var spine:=world.noise_ridge.get_noise_2d(p.x*.412+p.y*.154,p.y*.427)
	var summit:=maxf(.0,.388+massif*.761+spine*.419+broad*.206)
	var peaks:=77.+summit*(95.+northern*97.+divide*84.)+folds*37.1+rock*16.3
	var mesa:=84.+65.*table+56.*smoothstep(.184,.269,broad+.166*folds)+rock*11.
	peaks=lerpf(peaks,mesa,arid*.752)
	h+=smoothstep(347.,904.,d)*(peaks-mid*.779)
	# Progressively drown the north/south headlands into open water. The
	# coast must stay west of the sea mesh's inland edge at every latitude.
	var shore:=-253.+27.*broad-absf(p.y)*.084+43.*sin(p.y*.0097)
	var seaward:=smoothstep(minf(-217.,shore),shore-98.,p.x)
	return lerpf(border,lerpf(h,-27.,seaward),smoothstep(0.,78.,d))

