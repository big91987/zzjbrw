@tool
extends EditorScenePostImport

## Bake conservative occluders from the finished opaque faces. This keeps
## apertures, broken floors and sightlines through windows intact. Individual
## legs, trim, wires and any bevel smaller than the edge limit can be skipped.
func _post_import(scene:Node)->Object:
	if get_source_file().get_base_dir()!="res://assets/lado":return scene
	var visual:=scene.get_child(0) as MeshInstance3D
	if not visual:return scene
	var proxy:=scene.get_node_or_null("zz_shadow") as MeshInstance3D
	if proxy:
		# One shared, position-only shadow surface per assembly. Assign the
		# visible material and its cheap caster the same moving pivot.
		var raw:=proxy.mesh.surface_get_arrays(0)
		var vertices:=[]
		vertices.resize(Mesh.ARRAY_MAX)
		vertices[Mesh.ARRAY_VERTEX]=raw[Mesh.ARRAY_VERTEX]
		vertices[Mesh.ARRAY_INDEX]=raw[Mesh.ARRAY_INDEX]
		var depth:=ArrayMesh.new()
		depth.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,vertices)
		visual.set_meta("caster",depth)
		proxy.free()
		if visual.mesh is ArrayMesh:visual.mesh.shadow_mesh=null
	if visual.get_aabb().get_longest_axis_size()<4.:return scene
	var points:=PackedVector3Array()
	var faces:=PackedInt32Array()
	var mesh:=visual.mesh
	for i in mesh.get_surface_count():
		var skin:=mesh.surface_get_material(i)
		if not skin or skin.resource_name in ["glass","glasslit","pane","light","pinna","print","warrant","wrapper","edition","weave","frond","cloth","curtain","canvas"]:continue
		var arrays:=mesh.surface_get_arrays(i)
		var positions:PackedVector3Array=arrays[Mesh.ARRAY_VERTEX]
		var indices:PackedInt32Array=arrays[Mesh.ARRAY_INDEX]
		for j in range(0,indices.size(),3):
			var a:=positions[indices[j]]
			var b:=positions[indices[j+1]]
			var c:=positions[indices[j+2]]
			var area:=(b-a).cross(c-a).length_squared()
			if area<2.25:continue
			# Reject long slivers. The coarse depth buffer can't use them.
			var longest:=maxf(a.distance_squared_to(b),maxf(a.distance_squared_to(c),b.distance_squared_to(c)))
			if area<.116*longest:continue
			var first:=points.size()
			points.append(a)
			points.append(b)
			points.append(c)
			faces.append(first)
			faces.append(first+1)
			faces.append(first+2)
	if faces.size()>=6:
		# Store vertex data only. Loading packed scenes concurrently must
		# never allocate handles in the CPU ray-culling server.
		scene.set_meta("walls",[points,faces])
	return scene
