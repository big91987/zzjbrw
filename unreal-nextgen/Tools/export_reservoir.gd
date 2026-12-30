extends SceneTree

# Capture authored meshes, material inputs and actual placements after world generation.
# All streams use Godot metres, right-handed with -Z forward. The UE boundary converts
# to centimetres exactly once. Each offset below is a byte offset into its own stream.
var game
var world
var out_dir:String
var geometry:FileAccess
var poses:FileAccess
var driver:FileAccess
var models:Array=[]
var materials:Dictionary={}
var material_ids:Dictionary={}
var errors:=0

func _initialize()->void:
	build.call_deferred()

func fail(what:String)->void:
	printerr("EXPORT ERROR ",what)
	errors+=1

func write_json(file:String, data:Variant)->void:
	var f:=FileAccess.open(out_dir.path_join(file),FileAccess.WRITE)
	if not f:
		fail("Cannot write "+file)
		return
	f.store_string(JSON.stringify(data,"\t",true,true))
	f.close()

func pack(stream:FileAccess, data:PackedByteArray)->int:
	var pos:=stream.get_position()
	if not stream.store_buffer(data):fail("Write failed for "+stream.get_path())
	return pos

func matrix(t:Transform3D)->PackedFloat32Array:
	return PackedFloat32Array([t.basis.x.x,t.basis.x.y,t.basis.x.z,
		t.basis.y.x,t.basis.y.y,t.basis.y.z,t.basis.z.x,t.basis.z.y,t.basis.z.z,
		t.origin.x,t.origin.y,t.origin.z])

func style(kind:String, color:=Color.WHITE, metal:=0., rough:=.73, scale_uv:=1., maps:={})->Dictionary:
	var rgb:=color.srgb_to_linear()
	return {"type":kind,"tint":[rgb.r,rgb.g,rgb.b],"metal":metal,"rough":rough,"scale":scale_uv,"textures":maps}

func path_of(t:Texture2D)->String:
	return t.resource_path.trim_prefix("res://assets/") if t else ""

func assets_root()->String:
	var script_dir:String=(get_script() as Script).resource_path.get_base_dir()
	return script_dir.path_join("../../godot/assets").simplify_path()

func asset_exists(rel:String)->bool:
	if rel.is_empty():return false
	return FileAccess.file_exists("res://assets/"+rel) or FileAccess.file_exists(assets_root().path_join(rel))

func clean_id(raw:String)->String:
	var out:=""
	for i in raw.length():
		var c:=raw.unicode_at(i)
		if (c>=48 and c<=57) or (c>=65 and c<=90) or (c>=97 and c<=122) or c==95:
			out+=char(c)
	return out if not out.is_empty() else "Asset"

func bedrock_style(color:Color, metal:float, rough:float, mode_z:float, diff:String, norm:String, arm:String)->Dictionary:
	return style("Bedrock",color,metal,rough,mode_z,{
		"Diffuse":diff,
		"NormalMap":norm,
		"ARM":arm,
		"Talus":"textures/rock_ground_02/albedo.jpg",
		"Strata":"textures/cliff_side/albedo.jpg",
		"Fissure":"textures/cliff_side/normal.jpg"
	})

func patina_style(color:Color, metal:float, rough:float, scale_uv:float, diff:String, norm:String, grain:String, worn:String="textures/chipped_concrete/albedo.jpg")->Dictionary:
	var sub:=worn if not worn.is_empty() else "textures/chipped_concrete/albedo.jpg"
	return style("Patina",color,metal,rough,scale_uv,{
		"Diffuse":diff,
		"NormalMap":norm,
		"Grain":grain,
		"Worn":sub,
		"Rust":"textures/rust_coarse_01/roughness.jpg"
	})

func material(m:Material, role:String)->Dictionary:
	match role:
		"terrain":
			var tex:={}
			var layers:={
				"Grass":"sparse_grass",
				"Earth":"red_laterite_soil_stones",
				"Rock":"aerial_rocks_02",
				"Beach":"coast_sand_rocks_02",
				"Road":"road_damaged",
				"Cliff":"cliff_side",
				"Forest":"leaf_scattered_gravel"
			}
			for key in layers:
				var folder:String=layers[key]
				tex[key]="textures/"+folder+"/albedo.jpg"
				tex[key+"N"]="textures/"+folder+"/normal.jpg"
			tex["Grain"]="textures/red_laterite_soil_stones/roughness.jpg"
			return style("Terrain",Color.WHITE,0.,.83,1.,tex)
		"mountain":
			return style("Range",Color.WHITE,0.,.92,1.,{
				"Rock":"textures/rock_ground_02/albedo.jpg",
				"RockN":"textures/rock_ground_02/normal.jpg",
				"Cliff":"textures/cliff_side/albedo.jpg",
				"CliffN":"textures/cliff_side/normal.jpg"
			})
		"lake":return style("Reservoir",Color.WHITE,0.,.02)
		"sky":
			var sky:=style("Sky",Color.WHITE,0.,1.,1.,{"Panorama":"hdri/kloofendal_38d_partly_cloudy_puresky_2k.hdr"})
			var sun:Vector3=world.sun_node.global_basis.z
			sky.tint=[sun.x,sun.y,sun.z]
			return sky
	if m is StandardMaterial3D:
		if m.has_meta("disk_diff"):
			return bedrock_style(m.albedo_color,m.metallic,m.roughness,0.35,
				str(m.get_meta("disk_diff")),str(m.get_meta("disk_norm")),str(m.get_meta("disk_arm")))
		if m.transparency in [BaseMaterial3D.TRANSPARENCY_ALPHA,BaseMaterial3D.TRANSPARENCY_ALPHA_DEPTH_PRE_PASS]:
			return style("Glass",Color(.962,.979,.971),0.,clampf(m.roughness,.08,.35),.5)
		if m.albedo_texture:
			var diff:=path_of(m.albedo_texture)
			if asset_exists(diff):
				if m.transparency==BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR:
					var folder_dir:String=diff.get_base_dir()
					var asset_key:String=folder_dir.trim_suffix("/textures").get_file()
					for suf:String in ["_alpha_2k.png","_alpha_1k.png","_alpha.png"]:
						var cand:String=folder_dir+"/"+asset_key+suf
						if asset_exists(cand):
							return style("Fern",m.albedo_color,0.,.83,1.,{"Diffuse":diff,"Cutout":cand})
				var norm:=path_of(m.normal_texture)
				var grain:=path_of(m.roughness_texture)
				var scale_x:float=m.uv1_scale.x if m.uv1_scale.x>0. else 1.
				if not asset_exists(norm) or not asset_exists(grain):
					return style("Canvas",m.albedo_color,m.metallic,m.roughness,scale_x,{
						"Diffuse":diff,
						"Bump":"textures/concrete_panels/normal.jpg"
					})
				if not m.uv1_triplanar and (diff.begins_with("models/") or diff.begins_with("landforms/")):
					var is_arm:bool="_arm_" in grain.to_lower()
					var mode_z:float=(1.0 if role in ["landform","rock"] else 0.35) if is_arm else 0.10
					return bedrock_style(m.albedo_color,m.metallic,m.roughness,mode_z,diff,norm,grain)
				return patina_style(m.albedo_color,m.metallic,m.roughness,scale_x,diff,norm,grain)
		return style("Solid",m.albedo_color,m.metallic,m.roughness)
	if not m is ShaderMaterial:return style("Solid",Color("#736657"))
	var kind=m.shader.resource_path.get_file().get_basename()
	match kind:
		"aged_surface":
			return patina_style(m.get_shader_parameter("tint"),m.get_shader_parameter("metal"),.74,
				m.get_shader_parameter("scale"),
				path_of(m.get_shader_parameter("finish")),
				path_of(m.get_shader_parameter("bumps")),
				path_of(m.get_shader_parameter("gloss")),
				path_of(m.get_shader_parameter("worn")))
		"wall_paint":
			return patina_style(Color.WHITE,0.,.82,.36,
				"textures/peeling_painted_wall/albedo.jpg",
				"textures/peeling_painted_wall/normal.jpg",
				"textures/peeling_painted_wall/roughness.jpg",
				"textures/red_brick_plaster_patch_02/albedo.jpg")
		"bronze":
			return patina_style(Color("#7a5c38"),.82,.36,.85,
				"textures/rusty_painted_metal/albedo.jpg",
				"textures/rusty_painted_metal/normal.jpg",
				"textures/rusty_painted_metal/roughness.jpg")
		"cupola_steel","pressure_hull","silver":
			return patina_style(Color("#73797f"),.86,.32,.75,
				"textures/rusty_metal_sheet/albedo.jpg",
				"textures/rusty_metal_sheet/normal.jpg",
				"textures/rusty_metal_sheet/roughness.jpg")
		"window":return style("Glass",Color(.946,.973,.958),0.,.11,.5)
		"heliostat":return style("Heliostat",Color(.82,.87,.89),.93,.09)
		"armor":
			var enamel:bool=bool(m.get_shader_parameter("enamel"))
			return style("Armor",m.get_shader_parameter("base"),m.get_shader_parameter("metal"),
				.35 if enamel else .59,1. if enamel else 0.,{
				"Dust":"textures/brown_mud_dry/albedo.jpg",
				"Grain":"textures/rust_coarse_01/roughness.jpg",
				"Oxide":"textures/rust_coarse_01/albedo.jpg",
				"PlateN":"textures/rust_coarse_01/normal.jpg",
				"Wash":"textures/rusty_painted_metal/albedo.jpg"})
		"kit":return style("Solid",m.get_shader_parameter("base"),m.get_shader_parameter("metal"),m.get_shader_parameter("polish"))
		"vehicle_lamp":return style("Solid",m.get_shader_parameter("base"),.18,.21)
		"goggles":return style("Solid",Color("#ab1713") if m.get_shader_parameter("ruby") else Color("#363b42"),.45,.14)
		"wet_cloth":return style("Cloth")
		"hunter":return style(["Face","Eyes","Ink","Hair","Cloth"][int(m.get_shader_parameter("layer"))])
		"foliage":
			var autumn=path_of(m.get_shader_parameter("branches")).ends_with("apple.jpg")
			return style("Leaves",Color("#ffbc68") if autumn else Color("#cee4db"),0.,.83,1.,
				{"Diffuse":path_of(m.get_shader_parameter("branches")),"Cutout":path_of(m.get_shader_parameter("opacity"))})
		"understory":return style("Fern",Color.WHITE,0.,.83,1.,
			{"Diffuse":path_of(m.get_shader_parameter("albedo_tex")),"Cutout":path_of(m.get_shader_parameter("coverage"))})
		"aspen":
			return patina_style(Color("#f2efde"),0.,.91,.64,
				"textures/pine_bark/albedo.jpg",
				"textures/pine_bark/normal.jpg",
				"textures/pine_bark/roughness.jpg",
				"textures/bark_brown_01/albedo.jpg")
		"meadow":
			return style("Grass",Color.WHITE,0.,.86,1.,{
				"Blade":"textures/sparse_grass/albedo.jpg",
				"BladeN":"textures/sparse_grass/normal.jpg"
			})
		"marsh":return style("Rush")
		"sluice":return style("Spillway")
		"bedrock":
			var b_diff:=path_of(m.get_shader_parameter("diffuse"))
			var b_norm:=path_of(m.get_shader_parameter("detail"))
			var b_arm:=path_of(m.get_shader_parameter("arm"))
			var rim_p=m.get_shader_parameter("rim")
			var b_rim:bool=bool(rim_p) if rim_p!=null else false
			if asset_exists(b_diff) and asset_exists(b_norm) and asset_exists(b_arm):
				return bedrock_style(Color.WHITE,0.,.82,2.0 if b_rim else 1.0,b_diff,b_norm,b_arm)
			return patina_style(Color("#a79b88"),0.,.83,.68,
				"textures/rock_ground_02/albedo.jpg",
				"textures/rock_ground_02/normal.jpg",
				"textures/rock_ground_02/roughness.jpg",
				"textures/dark_rock/albedo.jpg")
		"sandstone":
			return patina_style(Color("#a79b88"),0.,.83,.68,
				"textures/rock_ground_02/albedo.jpg",
				"textures/rock_ground_02/normal.jpg",
				"textures/rock_ground_02/roughness.jpg",
				"textures/dark_rock/albedo.jpg")
		_:
			for key in ["base","tint","color"]:
				var c=m.get_shader_parameter(key)
				if c is Color:return style("Solid",c)
			return style("Solid",Color("#63594a"),.35,.62)

func mat_name(m:Material,role:String)->String:
	var spec:=material(m,role)
	var key:=JSON.stringify(spec)
	if not material_ids.has(key):
		var label:String=spec.type+"_%03d"%materials.size()
		materials[label]=spec
		material_ids[key]=label
	return material_ids[key]

func discharge(mat:ShaderMaterial)->Dictionary:
	var opening:float=clampf(mat.get_shader_parameter("opening"),0.,1.)
	return {"span":4.107,"speed":2.866+opening*1.176,
		"drop":2.937+opening*.596,"depth":.102+opening*.596}

# The source tuft stores a root, a bent centre line and a pigment seed per
# shoot. Keep those anchors. Split a broad silhouette into the leader and
# younger leaves from the same crown, with a continuous tangent along the arc.
func meadow_blades(source:Array)->Array:
	var points:PackedVector3Array=source[Mesh.ARRAY_VERTEX]
	var uv:PackedVector2Array=source[Mesh.ARRAY_TEX_UV]
	var chart:PackedVector2Array=source[Mesh.ARRAY_TEX_UV2]
	var indices:PackedInt32Array=source[Mesh.ARRAY_INDEX]
	if indices.is_empty() or indices.size()%9 or uv.size()!=points.size() or chart.size()!=points.size():
		fail("Missing source meadow ribbons")
		return source
	var st:=SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var cursor:=0
	for j in range(0,indices.size(),9):
		var i:=indices[j]
		var last:=indices[j+8]
		var foot:=chart[i]
		var anchor:=Vector3(foot.x,0.,foot.y)
		var reach:=points[last]-anchor
		if uv[i].y>.01 or uv[last].y<.99 or reach.y<.01 or foot.distance_to(chart[last])>.001:
			fail("Invalid root or tip in meadow ribbon")
			return source
		var span:=points[i].distance_to(points[indices[j+1]])
		var radial:=Vector3(reach.x,0.,reach.z)
		var heading:=radial.normalized()
		var slant:=atan2(radial.length(),reach.y)
		var pigment:=uv[i].x
		var rng:=RandomNumberGenerator.new()
		rng.seed=hash(Vector3(foot.x,pigment,foot.y))
		for leaf in (3 if pigment>.24 else 2):
			var leader:=leaf==0
			var yaw:=0. if leader else rng.randf_range(.82,2.62)*(1. if leaf==1 else -1.)
			var toward:=heading.rotated(Vector3.UP,yaw)
			var across:=toward.cross(Vector3.UP)
			var start_angle:=.055 if leader else rng.randf_range(.16,.52)
			var arc:=2.*(slant-start_angle) if leader else rng.randf_range(1.04,1.94)
			var length_m:=reach.length()*arc/(2.*sin(.5*arc)) if leader else reach.length()*rng.randf_range(.55,.97)
			var twist:=rng.randf_range(-1.12,1.12)
			var half_width:=span*(.22 if leader else rng.randf_range(.132,.201))
			var age:=clampf(pigment+rng.randf_range(-.17,.17),0.,1.)
			var segments:=4 if leader else 3
			for k in range(segments+1):
				var t:=float(k)/segments
				var theta:=start_angle+t*arc
				var centre:=anchor+(Vector3.UP*(sin(theta)-sin(start_angle))+toward*(cos(start_angle)-cos(theta)))*(length_m/arc)
				centre.y-=.016*(1.-t)
				var tangent:=Vector3.UP*cos(theta)+toward*sin(theta)
				var side:=across.rotated(tangent,twist*t*t)
				var width:=half_width*(1.-.83*pow(t,1.68))
				for sign_x in ([0.] if k==segments else [-1.,1.]):
					st.set_uv(Vector2(.5+.5*sign_x,t))
					st.set_uv2(foot)
					st.set_color(Color(age,maxf(0.,centre.y),length_m,1.))
					st.set_normal(tangent.cross(side))
					st.add_vertex(centre+side*(sign_x*width))
				if k>0:
					for offset in ([-2,-1,0] if k==segments else [-2,-1,1,-2,1,0]):
						st.add_index(cursor+offset)
				cursor+=1 if k==segments else 2
	return st.commit_to_arrays()

func surface(mesh:Mesh, index:int, mat:Material, role:String, stream:FileAccess)->Dictionary:
	var a:=mesh.surface_get_arrays(index)
	if role=="grass":a=meadow_blades(a)
	var vertices:PackedVector3Array=a[Mesh.ARRAY_VERTEX]
	var n:=vertices.size()
	var normals:PackedVector3Array=a[Mesh.ARRAY_NORMAL] if a[Mesh.ARRAY_NORMAL]!=null else PackedVector3Array()
	if normals.size()!=n:
		fail("Missing normals on "+role+" "+mesh.resource_name)
		normals.resize(n)
	var tex:PackedVector2Array=a[Mesh.ARRAY_TEX_UV] if a[Mesh.ARRAY_TEX_UV]!=null else PackedVector2Array()
	var aux:PackedVector2Array=a[Mesh.ARRAY_TEX_UV2] if a[Mesh.ARRAY_TEX_UV2]!=null else PackedVector2Array()
	var colors:PackedColorArray=a[Mesh.ARRAY_COLOR] if a[Mesh.ARRAY_COLOR]!=null else PackedColorArray()
	var inds:PackedInt32Array=a[Mesh.ARRAY_INDEX] if a[Mesh.ARRAY_INDEX]!=null else PackedInt32Array()
	if inds.is_empty():
		inds.resize(n)
		for j in n:inds[j]=j
	if colors.is_empty():
		colors.resize(n)
		colors.fill(Color.WHITE)
	tex.resize(n)
	aux.resize(n)
	var label:=mat_name(mat,role)
	if role=="spill":
		# The source mesh is a horizontal plane. Its shader bends it over
		# the sill. Bake the ballistic path, then animate only surface chop.
		var flow:=discharge(mat)
		var speed:float=flow.speed
		for j in n:
			var edge:=tex[j].y-.267
			var t:=maxf(.0,edge)*1.203
			var flight:=t+minf(.0,edge)*2.437
			vertices[j]=Vector3((tex[j].x-.5)*flow.span*(1.-.074*t),flow.drop-4.905*t*t,flight*speed)
			normals[j]=Vector3(0.,speed,9.81*t).normalized()
			aux[j]=Vector2(flight,vertices[j].y)
	if role=="fern":
		for j in n:aux[j].x=vertices[j].y
	var has_authored_uv:bool=a[Mesh.ARRAY_TEX_UV]!=null and a[Mesh.ARRAY_TEX_UV].size()==n
	var non_triplanar_std:bool=(mat is StandardMaterial3D) and not mat.uv1_triplanar and has_authored_uv
	var project:bool=materials[label].type in ["Patina","Armor","Canvas","Glass","Heliostat"]
	if project or role in ["terrain","lake","mountain"]:
		for j in n:
			var v:=vertices[j]
			if role=="lake":
				var p:Vector3=world.water.lake.global_transform*v
				tex[j]=Vector2(p.x,p.z)
				aux[j]=Vector2(p.y-world.height_at(p.x,p.z),0.)
			elif role=="terrain":
				tex[j]=Vector2(v.x,v.z)
				aux[j]=Vector2(minf(64.,aux[j].x),v.y-world.water_y)
			elif role=="mountain":
				tex[j]=Vector2(v.x+v.z*.43,-v.y+v.z*.617)
				aux[j]=Vector2(v.y,normals[j].y)
			elif materials[label].type=="Heliostat":
				tex[j]=Vector2(v.x,v.y)
				aux[j]=Vector2(v.x+v.z*.71,v.y)
			elif materials[label].type=="Armor":
				# Procedural armour often has a UV channel filled with a single
				# point. Match the source shader's continuous part-local chart.
				tex[j]=Vector2(v.x+.873*v.z,-v.y-.653*v.z)
				aux[j]=Vector2(v.z,v.y)
				var d:=normals[j].abs()
				var weight:=d*d*d*d*d
				weight/=maxf(weight.x+weight.y+weight.z,.001)
				colors[j].b=weight.x
				colors[j].a=weight.y
			elif has_authored_uv and (role=="tree" or non_triplanar_std):
				aux[j]=Vector2(v.x+v.z*.71,v.y)
			else:
				var d:=normals[j].abs()
				tex[j]=Vector2(v.x,v.z) if d.y>maxf(d.x,d.z) else Vector2(v.z if d.x>d.z else v.x,-v.y)
				aux[j]=Vector2(v.x+v.z*.71,v.y)
	var pos:=pack(stream,vertices.to_byte_array())
	pack(stream,normals.to_byte_array())
	pack(stream,tex.to_byte_array())
	pack(stream,aux.to_byte_array())
	pack(stream,colors.to_byte_array())
	pack(stream,inds.to_byte_array())
	return {"offset":pos,"vertices":n,"indices":inds.size(),"material":label}

func model(id:String,role:String,mesh:Mesh,node:MeshInstance3D=null,sections:Array=[])->Dictionary:
	var parts:=[]
	for j in (sections if not sections.is_empty() else range(mesh.get_surface_count())):
		var mat=node.get_active_material(j) if node else mesh.surface_get_material(j)
		parts.append(surface(mesh,j,mat,role,geometry))
	var record:={"id":id,"role":role,"parts":parts}
	if role=="spill":record["flow"]=discharge(node.get_active_material(0))
	models.append(record)
	return record

func place(record:Dictionary, transforms:PackedFloat32Array, end:=0.)->void:
	record.poses=pack(poses,transforms.to_byte_array())
	record.count=floori(transforms.size()/12.)
	record.cull=end

func fixed(id:String,role:String,node:MeshInstance3D)->void:
	# Keep translucent windows off the opaque Nanite structure. Export each
	# group in stream order, at exactly the same placement as the source.
	var body:=[]
	var panels:=[]
	if role=="building":
		for j in node.mesh.get_surface_count():
			if material(node.get_active_material(j),role).type=="Glass":
				panels.append(j)
			else:body.append(j)
	var pose:=matrix(node.global_transform)
	if panels.is_empty() or not body.is_empty():
		place(model(id,role,node.mesh,node,body),pose)
	if not panels.is_empty():
		place(model(id+"_Glazing","glazing",node.mesh,node,panels),pose)

func surroundings()->void:
	fixed("Watershed","terrain",world.get_node("TerrainMesh"))
	fixed("Horizon","mountain",world.get_node("DistantMountains"))
	fixed("Lake","lake",world.water.lake)
	var dome:=SphereMesh.new()
	dome.radius=2350.
	dome.height=4700.
	dome.radial_segments=96
	dome.rings=48
	dome.flip_faces=true
	place(model("Sky","sky",dome),matrix(Transform3D.IDENTITY))
	var core_roots:Array=[world.get_node("OldWorld/causeway"),world.get_node("OldWorld/NorthShore"),world.get_node("LadoTown")]
	var roots:Array=core_roots.duplicate()
	for extra_path in ["OldWorld","Landmarks"]:
		var extra_node=world.get_node_or_null(extra_path)
		if extra_node:roots.append(extra_node)
	for extra_member in [world.ropeway,world.sunworks,world.petrel]:
		if extra_member and extra_member is Node3D:roots.append(extra_member)
	var visited:={}
	var used:={}
	var prop_batches:={}
	var landform_batches:={}
	for r_idx in roots.size():
		var base:Node3D=roots[r_idx]
		var is_extra_root:bool=r_idx>=core_roots.size()
		for node:MeshInstance3D in base.find_children("*","MeshInstance3D",true,false):
			var nid:=node.get_instance_id()
			if visited.has(nid):continue
			if not is_extra_root:visited[nid]=true
			if not node.mesh or not node.is_visible_in_tree() or node.cast_shadow==GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY:continue
			if "colonly" in node.name.to_lower():continue
			var source:=node.mesh.resource_path.get_slice("::",0)
			if source.is_empty():
				var cur:Node=node
				while cur and source.is_empty():
					source=cur.scene_file_path
					cur=cur.get_parent()
			var mat=node.get_active_material(0)
			var spill:bool=mat is ShaderMaterial and mat.shader.resource_path.ends_with("/sluice.gdshader")
			var is_landform:bool=source.begins_with("res://assets/landforms/")
			var is_scan_model:bool=source.begins_with("res://assets/models/")
			if not spill and not is_landform and not is_scan_model and not source.begins_with("res://assets/lado/"):continue
			var gp:=node.global_position
			if is_extra_root:
				if absf(gp.x)>365. or absf(gp.z)>365.:continue
				visited[nid]=true
			var raw_base:=source.get_file().get_basename().trim_suffix("_1k").trim_suffix("_2k").trim_suffix("_4k")
			var id:="Spillway" if spill else clean_id(raw_base.to_pascal_case())
			if id=="Tenants":continue
			var sz:=node.get_aabb().get_longest_axis_size()
			if base.name=="LadoTown" and gp.z>155.:continue
			if is_landform:
				var m0_id:=str(node.get_active_material(0).get_instance_id()) if node.get_active_material(0) else "0"
				var m1_id:=str(node.get_active_material(1).get_instance_id()) if node.mesh.get_surface_count()>1 and node.get_active_material(1) else "0"
				var lkey:=str(node.mesh.get_instance_id())+":"+m0_id+":"+m1_id
				if not landform_batches.has(lkey):
					landform_batches[lkey]={"id":id,"mesh":node.mesh,"node":node,"items":PackedFloat32Array()}
				var larr:PackedFloat32Array=landform_batches[lkey].items
				larr.append_array(matrix(node.global_transform))
				landform_batches[lkey].items=larr
				continue
			var is_micro:bool=is_scan_model or (id in ["Inventory","Supplies","Press","Sacks","Dormitory"]) or ((base.name=="LadoTown" or is_extra_root) and sz<6.5)
			if is_micro:
				if sz<0.38:continue
				var pmat_id:=str(mat.get_instance_id()) if mat else "0"
				var pkey:=str(node.mesh.get_instance_id())+":"+pmat_id
				if not prop_batches.has(pkey):
					prop_batches[pkey]={"id":id,"mesh":node.mesh,"node":node,"items":PackedFloat32Array(),"size":sz}
				var arr:PackedFloat32Array=prop_batches[pkey].items
				arr.append_array(matrix(node.global_transform))
				prop_batches[pkey].items=arr
				continue
			used[id]=used.get(id,0)+1
			fixed(id+"_%02d"%used[id],"spill" if spill else "building",node)
	for lkey in landform_batches:
		var entry:Dictionary=landform_batches[lkey]
		var base_id:String=entry.id
		used[base_id]=used.get(base_id,0)+1
		place(model(base_id+"_%02d"%used[base_id],"landform",entry.mesh,entry.node),entry.items,0.)
	for pkey in prop_batches:
		var entry:Dictionary=prop_batches[pkey]
		var base_id:String=entry.id
		used[base_id]=used.get(base_id,0)+1
		var cull_m:float=160. if float(entry.size)<2.5 else 290.
		place(model(base_id+"_%02d"%used[base_id],"prop",entry.mesh,entry.node),entry.items,cull_m)
	export_plan3_kit()
	woodland()

func load_kit_node(scene_key:String)->Node3D:
	var res_path:String="res://assets/models/%s/%s_1k.gltf"%[scene_key,scene_key]
	if scene_key.begins_with("namaqualand_") or scene_key.begins_with("rock_face_") or scene_key=="coastal_cliff_01":
		res_path="res://assets/landforms/%s/%s.gltf"%[scene_key,scene_key]
	if ResourceLoader.exists(res_path):
		var ps:PackedScene=world._find_model_scene(scene_key)
		return ps.instantiate() as Node3D if ps else null
	var script_dir:String=(get_script() as Script).resource_path.get_base_dir()
	var assets_dir:String=script_dir.path_join("../../godot/assets").simplify_path()
	var rel_gltf:String="models/%s/%s_1k.gltf"%[scene_key,scene_key]
	var abs_gltf:String=assets_dir.path_join(rel_gltf)
	if not FileAccess.file_exists(abs_gltf):
		return null
	var parsed=JSON.parse_string(FileAccess.get_file_as_string(abs_gltf))
	if not (parsed is Dictionary):
		return null
	var mat_slots:Array=[]
	var g_mats:Array=parsed.get("materials",[])
	var g_texs:Array=parsed.get("textures",[])
	var g_imgs:Array=parsed.get("images",[])
	for mi in g_mats.size():
		var gm:Dictionary=g_mats[mi]
		var pbr:Dictionary=gm.get("pbrMetallicRoughness",{})
		var bc:Dictionary=pbr.get("baseColorTexture",{})
		var mr:Dictionary=pbr.get("metallicRoughnessTexture",{})
		var nt:Dictionary=gm.get("normalTexture",{})
		var slot:Dictionary={}
		if bc.has("index") and mr.has("index") and nt.has("index"):
			var di:int=int(g_texs[int(bc["index"])]["source"])
			var ai:int=int(g_texs[int(mr["index"])]["source"])
			var ni:int=int(g_texs[int(nt["index"])]["source"])
			var base_folder:String="models/"+scene_key+"/"
			slot={"diff":base_folder+str(g_imgs[di]["uri"]),"arm":base_folder+str(g_imgs[ai]["uri"]),"norm":base_folder+str(g_imgs[ni]["uri"])}
		mat_slots.append(slot)
		gm.erase("normalTexture")
		gm.erase("occlusionTexture")
		gm.erase("emissiveTexture")
		pbr.erase("baseColorTexture")
		pbr.erase("metallicRoughnessTexture")
	parsed.erase("textures")
	parsed.erase("images")
	parsed.erase("samplers")
	var doc:=GLTFDocument.new()
	var state:=GLTFState.new()
	if doc.append_from_buffer(JSON.stringify(parsed).to_utf8_buffer(),abs_gltf,state,0)!=OK:
		return null
	var s_mats:Array=state.get_materials()
	for mi in mini(mat_slots.size(),s_mats.size()):
		var slot:Dictionary=mat_slots[mi]
		var sm:Material=s_mats[mi]
		if slot.has("diff"):
			sm.set_meta("disk_diff",slot["diff"])
			sm.set_meta("disk_arm",slot["arm"])
			sm.set_meta("disk_norm",slot["norm"])
	return doc.generate_scene(state) as Node3D

func export_kit_piece(id:String, role:String, scene_key:String, match_sub:String, pivot_name:String, at_xz:Vector2, yaw_rad:float, use_bedrock:bool=false)->void:
	var inst:Node3D=load_kit_node(scene_key)
	if not inst:
		fail("Missing Plan 3 kit scene "+scene_key)
		return
	world.add_child(inst)
	inst.global_transform=Transform3D.IDENTITY
	var matches:Array=[]
	var pivot_xf:=Transform3D.IDENTITY
	var found_pivot:=false
	for child:MeshInstance3D in inst.find_children("*","MeshInstance3D",true,false):
		if not child.mesh or "colonly" in child.name.to_lower():continue
		if not match_sub.is_empty() and not (match_sub in child.name):continue
		matches.append(child)
		if not pivot_name.is_empty() and child.name==pivot_name:
			pivot_xf=child.global_transform
			found_pivot=true
	if not found_pivot and not match_sub.is_empty() and matches.size()>0:
		pivot_xf=(matches[0] as Node3D).global_transform
	var inv_pivot:Transform3D=pivot_xf.affine_inverse()
	var combined:=ArrayMesh.new()
	for child:MeshInstance3D in matches:
		var rel:Transform3D=inv_pivot*child.global_transform
		var n_basis:Basis=rel.basis.inverse().transposed()
		var is_ident:bool=rel.is_equal_approx(Transform3D.IDENTITY)
		for s in child.mesh.get_surface_count():
			var arr:Array=child.mesh.surface_get_arrays(s).duplicate(true)
			if not is_ident:
				var verts:PackedVector3Array=arr[Mesh.ARRAY_VERTEX]
				var norms:PackedVector3Array=arr[Mesh.ARRAY_NORMAL]
				for k in verts.size():
					verts[k]=rel*verts[k]
				if norms!=null and norms.size()==verts.size():
					for k in norms.size():
						norms[k]=(n_basis*norms[k]).normalized()
					arr[Mesh.ARRAY_NORMAL]=norms
				arr[Mesh.ARRAY_VERTEX]=verts
				arr[Mesh.ARRAY_TANGENT]=null
			combined.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,arr)
			var surf_mat:Material=child.get_active_material(s)
			if use_bedrock:
				if s==0 and world._finishes.has(scene_key):
					surf_mat=world._finishes[scene_key]
				elif s==1 and world._finishes.has(scene_key+"_rim"):
					surf_mat=world._finishes[scene_key+"_rim"]
			combined.surface_set_material(combined.get_surface_count()-1,surf_mat)
	world.remove_child(inst)
	inst.free()
	if combined.get_surface_count()==0:
		fail("Empty Plan 3 kit mesh "+id)
		return
	var h:float=world.height_at(at_xz.x,at_xz.y)
	var anchor:=Transform3D(Basis(Vector3.UP,yaw_rad),Vector3(at_xz.x,h,at_xz.y))
	place(model(id,role,combined),matrix(anchor),290. if role=="prop" else 0.)

func export_plan3_kit()->void:
	export_kit_piece("RefBarrel_01","prop","Barrel_01","","",Vector2(-166.5,38.0),.2)
	export_kit_piece("RefPropane_01","prop","propane_tank","","",Vector2(-165.4,38.4),.7)
	export_kit_piece("RefBarrier_01","prop","concrete_road_barrier","","",Vector2(-164.0,36.2),.15)
	export_kit_piece("RefCrate_01","prop","old_military_crate","_a","old_military_crate_a",Vector2(-167.4,39.1),.4)
	export_kit_piece("RefGenerator_01","prop","portable_generator","","portable_generator",Vector2(-168.5,39.6),-.35)
	export_kit_piece("RefCompressor_01","prop","old_military_compressor","","",Vector2(-170.2,40.2),.55)
	export_kit_piece("RefCar_01","prop","covered_car","","covered_car",Vector2(-173.0,41.5),.28)
	export_kit_piece("RefFortWall_01","building","modular_fort_01","wall_thick_straight_01","modular_fort_01_wall_thick_straight_01",Vector2(-176.5,35.0),.1)
	export_kit_piece("RefFortTower_01","building","modular_fort_01","tower_round","modular_fort_01_tower_round",Vector2(-181.0,33.5),.0)
	export_kit_piece("RefPipe_01","prop","modular_industrial_pipes_01","pipe01","modular_industrial_pipes_01_pipe01",Vector2(-169.5,37.2),.9)
	export_kit_piece("RefTrunk_01","prop","dead_tree_trunk","","",Vector2(-161.5,35.2),1.1)
	export_kit_piece("RefStump_01","prop","tree_stump_01","","",Vector2(-160.2,36.8),.5)
	export_kit_piece("RefMossRock_01","rock","rock_moss_set_01","rock01","rock_moss_set_01_rock01",Vector2(-159.0,34.5),.3)
	export_kit_piece("RefMossRock_02","rock","rock_moss_set_01","rock03","rock_moss_set_01_rock03",Vector2(-157.8,35.6),1.7)
	export_kit_piece("RefCliff_01","landform","rock_face_01","rock_face_01_0","rock_face_01_0",Vector2(-188.0,26.0),-.8,true)
	export_kit_piece("RefCliff_02","landform","namaqualand_cliff_01","namaqualand_cliff_01_0","namaqualand_cliff_01_0",Vector2(-194.0,18.0),-1.1,true)

func woodland()->void:
	var batches:={}
	for m in world.get_children():
		if not m is MultiMeshInstance3D:continue
		var mesh:Mesh=m.multimesh.mesh
		var mat:=mesh.surface_get_material(0)
		var role:=""
		if mat is ShaderMaterial:
			match mat.shader.resource_path.get_file().get_basename():
				"foliage","aspen":role="tree"
				"meadow":role="grass"
				"marsh":role="rush"
				"understory":role="fern"
				"bedrock","sandstone":role="rock"
		elif mat is StandardMaterial3D and mat.albedo_texture:
			var ap:String=mat.albedo_texture.resource_path
			if "pine_bark" in ap or "quiver_tree" in ap:role="tree"
			elif "aerial_rocks" in ap or "rock_moss" in ap or "namaqualand_" in ap:role="rock"
			elif "tree_stump" in ap or "dry_branches" in ap:role="prop"
		if role.is_empty():continue
		if not batches.has(mesh):batches[mesh]={"role":role,"items":PackedFloat32Array(),"distance":m.visibility_range_end}
		var items:PackedFloat32Array=batches[mesh].items
		for i in m.multimesh.instance_count:
			var t:Transform3D=m.global_transform*m.multimesh.get_instance_transform(i)
			var p:=t.origin
			var visible:=p.x> -340. and p.x<340. and p.z<300. and p.z> -340.
			if role=="rock":visible=p.x> -315. and p.x<315. and p.z> -315. and p.z<260.
			elif role in ["fern","grass"]:visible=p.x> -252. and p.x<18. and p.z> -150. and p.z<108.
			if not visible:continue
			items.append_array(matrix(t))
		batches[mesh].items=items
	for mesh in batches:
		var entry:Dictionary=batches[mesh]
		if entry.items.is_empty():continue
		var label:String=entry.role.capitalize()+"_%03d"%models.size()
		place(model(label,entry.role,mesh),entry.items,entry.distance)

func vehicle()->Dictionary:
	var tank=game.tank
	var hull=tank.hull
	for node:MeshInstance3D in hull.find_children("*","MeshInstance3D",true,false):
		if not node.mesh or not node.visible:continue
		var role:="body"
		var pivot:Node3D=hull
		if hull.gun.is_ancestor_of(node):
			role="gun";pivot=hull.gun
		elif node==hull.turret or hull.turret.is_ancestor_of(node):
			role="turret";pivot=hull.turret
		var part:=model(node.mesh.resource_name.to_pascal_case(),role,node.mesh,node)
		part.mount=Array(matrix(pivot.global_transform.affine_inverse()*node.global_transform))
	var track=hull.tracks
	model("Tread","shoe",track.links.mesh)
	model("Wheel","wheel",track.wheels.mesh)
	return {"turret":Array(matrix(hull.turret.transform)),"gun":Array(matrix(hull.gun.transform)),
		"length":track.run,"halfGauge":track.gauge,"radius":track.radius,"wheelRadius":track.turn_radius,
		"height":track.height,"shoes":track.links.instance_count>>1,"axles":track.axles,
		"cruise":tank.CRUISE_SPEED,"reverse":tank.REVERSE_SPEED,"boost":tank.BOOST_SPEED,
		"spawn":Array(matrix(tank.global_transform)),"camera":Array(matrix(tank.camera.global_transform)),
		"fov":tank.camera.fov,"boom":tank.cam_dist,"yaw":tank.yaw,"pitch":tank.cam_pitch,"viewYaw":tank.cam_yaw}

func hunter()->Dictionary:
	var hero=game.foot
	var sk:Skeleton3D=hero.pose.skeleton
	var body:MeshInstance3D=sk.get_node("Outfit")
	var skin:Skin=body.skin
	var shapes:Array=[]
	var rig:Array=[]
	for j in skin.get_bind_count():
		var b:=sk.find_bone(skin.get_bind_name(j))
		if b<0:
			fail("Missing driver bone")
			return {}
		rig.append([b,skin.get_bind_pose(j)])
	for j in body.mesh.get_surface_count():
		var part:=surface(body.mesh,j,body.get_active_material(j),"hunter",driver)
		var a:=body.mesh.surface_get_arrays(j)
		var bind:PackedInt32Array=a[Mesh.ARRAY_BONES]
		var weights:PackedFloat32Array=a[Mesh.ARRAY_WEIGHTS]
		if bind.size()!=part.vertices*4 or weights.size()!=bind.size():fail("Bone weights")
		part.joints=pack(driver,bind.to_byte_array())
		part.weights=pack(driver,weights.to_byte_array())
		var morphs:=body.mesh.surface_get_blend_shape_arrays(j)
		if morphs.size() and materials[part.material].type in ["Face","Eyes","Ink"]:
			var blink:PackedVector3Array=morphs[body.find_blend_shape_by_name("Blink")][Mesh.ARRAY_VERTEX]
			if body.mesh.blend_shape_mode==Mesh.BLEND_SHAPE_MODE_NORMALIZED:
				for k in blink.size():blink[k]-=a[Mesh.ARRAY_VERTEX][k]
			part.blink=pack(driver,blink.to_byte_array())
		shapes.append(part)
	# Keep rigid pieces on the authored sockets. Include the revolver in its holster.
	for socket:BoneAttachment3D in sk.find_children("*","BoneAttachment3D",true,false):
		for obj:MeshInstance3D in socket.find_children("*","MeshInstance3D",true,false):
			if not obj.mesh or not obj.visible or obj.cast_shadow==GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY:continue
			if obj.name=="BodyShadow":continue
			var bone:=sk.find_bone(socket.bone_name)
			if bone<0:fail("Unknown socket bone");continue
			var tid:=rig.size()
			rig.append([bone,socket.global_transform.affine_inverse()*obj.global_transform])
			for j in obj.mesh.get_surface_count():
				var part:=surface(obj.mesh,j,obj.get_active_material(j),"hunter",driver)
				part.rigid=tid
				part.item=str(obj.name)
				shapes.append(part)
	var ap:AnimationPlayer=hero.anim_player
	var root_local:Transform3D=hero.model_root.global_transform.affine_inverse()*sk.global_transform
	var timeline:={}
	ap.callback_mode_process=AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL
	for clip in ["Idle_Loop","Walk_Loop","Jog_Fwd_Loop","Sprint_Loop"]:
		ap.stop()
		ap.play(clip,0.)
		var length:=ap.get_animation(clip).length
		var samples:=maxi(2,roundi(length*30.))
		var data:=PackedFloat32Array()
		for j in samples:
			ap.seek(length*float(j)/samples,true)
			for binding in rig:
				var t:Transform3D=root_local*sk.get_bone_global_pose(binding[0])*binding[1]
				data.append_array(matrix(t))
		timeline[clip]={"time":length,"frames":samples,"offset":pack(driver,data.to_byte_array())}
	return {"bones":skin.get_bind_count(),"channels":rig.size(),"parts":shapes,"clips":timeline}

func ground()->void:
	var f:=FileAccess.open(out_dir.path_join("ground.bin"),FileAccess.WRITE)
	var heights:=PackedFloat32Array()
	var trunks:=PackedFloat32Array()
	for p:Vector3 in world.ground_vertices:heights.append(p.y)
	for shape in world.get_node("TreeAndRockColliders").get_children():
		if shape is CollisionShape3D and shape.shape is CylinderShape3D:
			trunks.append_array(PackedFloat32Array([shape.global_position.x,shape.global_position.z,
				shape.shape.radius,shape.global_position.y+shape.shape.height*.5]))
	var data=root.get_node("GameData")
	f.store_32(world.GRID)
	f.store_float(data.WORLD_SIZE/world.GRID)
	f.store_float(world.water_y)
	f.store_32(trunks.size()>>2)
	pack(f,heights.to_byte_array())
	pack(f,trunks.to_byte_array())
	f.close()

func shore_view()->Dictionary:
	var h=game.foot
	root.get_node("GameData").in_tank=false
	h.camera.current=true
	h.first_person=true
	h.activate_at(Vector3(-120,0,-26),deg_to_rad(9.))
	h.cam_pitch=deg_to_rad(-6.)
	h._camera(.25,Vector3(cos(h.cam_yaw),0.,-sin(h.cam_yaw)))
	return {"camera":Array(matrix(h.camera.global_transform)),"fov":h.camera.fov}

func reference()->void:
	# Match the native application run. Readback only happens between timed series.
	if root.size!=Vector2i(1600,900) or not is_equal_approx(root.scaling_3d_scale,1.) or DisplayServer.window_get_vsync_mode()!=DisplayServer.VSYNC_DISABLED:
		fail("Unexpected output, scaling or VSync")
		game.close_game(1)
		return
	game.hud.visible=false
	for shot in ["ridge","shore"]:
		if shot=="shore":shore_view()
		var camera:=root.get_camera_3d()
		var base:=camera.global_basis
		print("VIEW ",shot," ",JSON.stringify({"camera":Array(matrix(camera.global_transform)),"fov":camera.fov},"",true,true))
		for i in 90:await RenderingServer.frame_post_draw
		for sweep in [false,true]:
			var times:PackedFloat64Array=[]
			var previous:=Time.get_ticks_usec()
			for i in 150:
				if sweep:
					var phase:=TAU*(i+1)/150.
					camera.global_basis=Basis(Vector3.UP,.215*sin(phase))*base*Basis(Vector3.RIGHT,-.029*sin(2.*phase))
				await RenderingServer.frame_post_draw
				var now:=Time.get_ticks_usec()
				times.append((now-previous)*.001)
				previous=now
			camera.global_basis=base
			print("SERIES ",shot,"_",("pan" if sweep else "still")," ",JSON.stringify(times))
			if not sweep and not game._save_shot(shot+".png"):return
			for i in 24:await RenderingServer.frame_post_draw
	print("REFERENCE 1600x900 errors=0")
	game.close_game(0)

func build()->void:
	var args:=OS.get_cmdline_user_args()
	for arg in args:
		if arg.begins_with("--out="):out_dir=arg.trim_prefix("--out=")
	var journey=root.get_node("Journey")
	if RenderingServer.get_rendering_device()==null:
		fail("A real rendering device is required to read back MultiMesh instance transforms")
		quit(1)
		return
	if not journey.testing or not journey.folder.is_empty() or not out_dir.is_absolute_path():
		fail("Require an isolated QA session and absolute --out directory")
		quit(1)
		return
	if DirAccess.make_dir_recursive_absolute(out_dir)!=OK:
		quit(1)
		return
	root.get_node("GameData").prefs.values.detail=3
	game=load("res://scenes/main.tscn").instantiate()
	root.add_child(game)
	current_scene=game
	while not game._playing:await process_frame
	for i in 24:await physics_frame
	game.set_physics_process(false)
	world=game.world
	world.apply_atmosphere(10.8,0)
	if args.has("--reference"):
		await reference()
		return
	geometry=FileAccess.open(out_dir.path_join("geometry.bin"),FileAccess.WRITE)
	poses=FileAccess.open(out_dir.path_join("placements.bin"),FileAccess.WRITE)
	driver=FileAccess.open(out_dir.path_join("hunter.bin"),FileAccess.WRITE)
	if not geometry or not poses or not driver:fail("Cannot open scene streams");game.close_game(1);return
	ground()
	surroundings()
	var scout:=vehicle()
	var hero:=hunter()
	var shore:=shore_view()
	var light:Vector3=world.sun_node.global_basis.z
	write_json("scene.json",{"format":1,"models":models,"scout":scout,"hunter":hero,"shore":shore,
		"sun":[light.x,light.y,light.z],"water":world.water_y})
	write_json("materials.json",materials)
	print("RESERVOIR models=",models.size()," materials=",materials.size()," placements=",floori(poses.get_position()/48.)," channels=",hero.channels," errors=",errors)
	geometry.close()
	poses.close()
	driver.close()
	game.close_game(0 if not errors else 1)
