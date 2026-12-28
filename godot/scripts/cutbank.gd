extends RefCounted

## Cut face of the street washout. Each course follows an actual contour
## of the collision mesh, including the diagonal through every terrain cell.
const SLICES:=286
const COURSES:=62

static func expose(world:WorldBuilder,gravel:Array)->void:
	var rng:=RandomNumberGenerator.new()
	rng.seed=1476
	var grain:=FastNoiseLite.new()
	grain.seed=42465
	grain.frequency=.935
	grain.fractal_octaves=3
	var face:=SurfaceTool.new()
	face.begin(Mesh.PRIMITIVE_TRIANGLES)
	var ledge:float=GameData.POI.oldcity.height
	for i in SLICES:
		var radial:=Vector2.from_angle(i*TAU/SLICES)
		var ray:=radial*GameData.COLLAPSE_RADII
		var inner:=.253
		for j in COURSES:
			var h:=lerpf(world.water_y-1.042,ledge-.049,float(j)/(COURSES-1))
			var lo:=inner
			var hi:=1.38
			for step in 10:
				var radius:=(lo+hi)*.5
				var p:=GameData.COLLAPSE+ray*radius
				if world.height_at(p.x,p.y)<h:lo=radius
				else:hi=radius
			inner=lo
			var q:=GameData.COLLAPSE+ray*hi
			var bedding:=h+.262*sin(q.x*.41+.407*q.y)+.077*cos(q.y*2.13)
			var seam:=grain.get_noise_3d(q.x*.628,bedding*4.35,q.y*.618)
			var lumps:=grain.get_noise_3d(q.x*2.07,h*2.194,q.y*1.816)
			var relief:=clampf(.111+seam*.11+lumps*.076,.023,.183)
			relief*=smoothstep(.029,.534,ledge-h)
			q-=radial*relief
			var pos:=Vector3(q.x,h,q.y)
			face.set_uv(Vector2(bedding,ledge-h))
			face.set_color(Color(.61+.347*lumps+.246*seam,.5+.5*seam,.5+.5*lumps))
			face.add_vertex(pos)
			if j==0:continue
			var a:=i*COURSES+j-1
			var b:=((i+1)%SLICES)*COURSES+j-1
			face.add_index(a)
			face.add_index(a+1)
			face.add_index(b)
			face.add_index(b)
			face.add_index(a+1)
			face.add_index(b+1)
			if h<world.water_y-.13 or h>ledge-.243:continue
			# Coarse sections of the old road base and isolated fragments
			# caught on the limestone shelves below the historic high water.
			var fill:=smoothstep(ledge-2.466,ledge-1.547,bedding)
			var bench:=clampf((seam+.113)*1.846,.0,1.)
			if rng.randf()>.0092+.089*bench+.044*fill:continue
			var size:=rng.randf_range(.084,.341)*(.571+bench*.618+fill*.447)
			var axis:=world.normal_at(q.x,q.y,.438)
			var basis:=world._align_to_normal(axis,rng.randf()*TAU)
			world.Landforms.scatter(gravel,pos,basis,size)
	face.generate_normals()
	var wall:=MeshInstance3D.new()
	wall.name="ExposedBeds"
	wall.mesh=face.commit()
	wall.visibility_range_end=96.
	wall.visibility_range_end_margin=8.
	var mat:=ShaderMaterial.new()
	mat.shader=preload("res://shaders/cutbank.gdshader")
	mat.set_shader_parameter("waterline",world.water_y)
	for key in ["rock","scree","dirt"]:
		for channel in ["alb","nor"]:
			var name:="tex_%s_%s"%[key,channel]
			mat.set_shader_parameter(name,world.terrain_mat.get_shader_parameter(name))
	world._finishes.cutbank=mat
	wall.material_override=mat
	world.add_child(wall)
