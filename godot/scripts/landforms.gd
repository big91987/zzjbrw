extends RefCounted

## Rock scans are in metres. Local +Z is the photographed face. Let the
## crest die into the hill instead of stretching its texture over the back.
const Ridge:=preload("res://scripts/slag_ridge.gd")
const STRAND := "coastal_cliff_01"
const JOINTS := "namaqualand_cliff_02"
const BLOCKS := "namaqualand_cliff_01"
const LEDGE := "rock_face_01"
const SPUR := "rock_face_02"
const GRAVEL := ["namaqualand_boulders_01","namaqualand_rocks_01","namaqualand_stones_01"]

const SITES:=[
	# Undercut outer coast, the two headlands above the steamer and
	# a cove on each side of the wreck. Leave the salvage beach open.
	[STRAND,-257.71,-1.27,111.73,-1.416,1.16],
	[LEDGE,-266.48,-1.8,74.12,-1.876,3.48],
	[SPUR,-267.52,-.73,64.2,-2.16,2.716],
	[BLOCKS,-262.373,-.768,59.922,-2.786,1.813],
	[BLOCKS,-258.9,-1.84,153.12,-2.098,2.224],
	[JOINTS,-262.18,-1.776,173.4,-1.061,1.692],
	[LEDGE,-260.35,-1.414,187.63,-.881,2.762],
	[LEDGE,-271.,-1.59,224.63,-1.64,3.247],
	[SPUR,-275.612,-.736,232.31,-1.83,3.72],
	[JOINTS,-256.4,-2.371,-30.37,-1.196,1.816],
	[LEDGE,-256.994,-3.048,-44.798,-1.93,1.942],
	[SPUR,-253.232,-1.038,-56.28,-1.938,2.725],
	[LEDGE,-254.841,-1.238,-69.53,-1.274,3.72],
	[BLOCKS,-256.163,-2.342,-87.31,-1.79,2.686],
	[JOINTS,-257.634,-1.51,-118.26,-1.05,2.292],
	[LEDGE,-268.64,-1.68,-143.11,-.709,3.472],
	[SPUR,-277.242,-.934,-149.17,-1.38,3.812],
	# The highway cuts across the dip of the rock on the west
	# approach. Keep both gunnery lanes and the side paths clear.
	[JOINTS,14.77,4.07,-21.12,.164,1.682],
	[BLOCKS,34.43,4.56,-23.85,.514,1.678],
	[SPUR,42.81,5.38,-23.64,-.911,2.094],
	[LEDGE,52.93,4.57,-26.81,-.629,2.701],
	[JOINTS,67.51,4.43,-31.85,-.019,1.462],
	[LEDGE,41.83,5.823,13.85,-2.28,1.738],
	[BLOCKS,52.28,5.631,8.15,-2.89,1.41],
	[JOINTS,68.27,4.539,4.484,-2.957,1.826],
	[SPUR,86.35,5.81,6.72,2.321,1.578],
	[BLOCKS,92.636,6.918,9.32,-2.586,1.156],
	[SPUR,102.272,6.983,11.734,2.619,1.952],
	[JOINTS,97.715,6.621,-56.27,-.663,1.49],
	[LEDGE,113.24,5.72,-52.7,.322,2.684],
	[SPUR,124.61,6.62,-52.56,-1.041,1.735],
]

# River-side buttresses are surveyed along the cable (metres), height
# above sea level, and distance across the gorge. Stagger the two walls so
# there is always a 7 m alluvial lane in the centre of the dry riverbed.
const BUTTRESSES:=[
	[BLOCKS,42.43,5.734,-56.14,1.516,1.921],
	[SPUR,66.27,5.976,-51.63,-1.724,2.713],
	[JOINTS,63.194,4.619,-38.48,-1.349,1.356],
	[LEDGE,43.748,5.427,-44.1,1.923,2.861],
	[BLOCKS,37.839,4.852,-33.176,2.009,1.779],
	[SPUR,54.611,3.807,-26.25,-1.342,2.493],
	[LEDGE,55.339,4.39,-21.97,-1.917,1.993],
	[JOINTS,35.612,6.487,-19.18,1.239,1.548],
	[BLOCKS,62.034,4.128,-13.61,-.978,2.21],
	[LEDGE,38.958,8.913,-12.823,1.733,2.673],
	[SPUR,49.04,8.397,1.236,1.311,2.226],
	[LEDGE,68.698,5.651,.637,-1.228,1.627],
	[BLOCKS,70.672,3.799,9.583,-1.316,1.929],
	[LEDGE,51.154,2.63,12.961,1.953,1.634],
	[BLOCKS,45.682,3.817,21.14,1.277,2.466],
	[SPUR,68.398,5.114,23.7,-1.489,2.152],
	[JOINTS,70.828,5.626,35.688,-1.177,1.512],
	[SPUR,46.741,3.051,34.571,2.251,3.253],
	[LEDGE,41.995,4.017,43.165,2.097,2.817],
	[LEDGE,60.933,5.019,51.986,-.993,1.833],
	[BLOCKS,56.418,3.377,57.079,-1.71,1.908],
	[LEDGE,35.683,4.313,56.62,1.359,2.183],
	# Hanging valley and resistant beds above the wash.
	[LEDGE,12.619,8.654,-13.877,-1.254,2.717],
	[SPUR,20.666,14.477,-11.81,-2.169,2.159],
	[SPUR,19.217,9.047,13.348,-.985,2.336],
	[JOINTS,82.762,16.457,21.042,-1.636,1.997],
	[LEDGE,86.691,24.583,31.232,-1.746,3.984],
	[BLOCKS,83.096,16.08,-13.974,-1.925,2.986],
	[JOINTS,83.118,12.177,-32.271,-1.513,2.051],
	[BLOCKS,100.351,22.536,-41.693,-2.755,2.301],
	[SPUR,113.331,36.869,21.591,.737,2.718],
	[BLOCKS,133.711,28.83,-19.921,2.228,2.571],
	# The loading apron runs to station 133. Keep the crest on the
	# downslope face, below the mill floor and outside the cableway.
	[LEDGE,143.625,29.423,9.815,1.259,2.766],
	[BLOCKS,141.682,22.773,-3.457,1.977,2.122],
]

static func _sites()->Array:
	var all:=SITES.duplicate()
	for wall in BUTTRESSES:
		var p:=Ridge.ORIGIN+Vector3(wall[1],.0,wall[3]).rotated(Vector3.UP,Ridge.YAW)
		all.append([wall[0],p.x,wall[2],p.z,wall[4]+Ridge.YAW,wall[5]])
	return all

static func expose(world:WorldBuilder,parent:Node3D) -> void:
	var cliffs:=Node3D.new()
	cliffs.name="Outcrops"
	parent.add_child(cliffs)
	for site in _sites():
		var key:String=site[0]
		var rock:=world._find_model_scene(key).instantiate() as Node3D
		rock.position=Vector3(site[1],site[2],site[3])
		rock.rotation.y=site[4]
		rock.scale=Vector3.ONE*site[5]
		cliffs.add_child(rock)
		var shell:=rock.get_child(0) as MeshInstance3D
		var body:=rock.get_node("bedrock") as StaticBody3D
		var stone:=material(world,key,shell.mesh)
		shell.set_surface_override_material(0,stone)
		if not world._finishes.has(key+"_rim"):
			var lip:=stone.duplicate() as ShaderMaterial
			lip.set_shader_parameter("rim",true)
			lip.set_shader_parameter("talus",world._find_tex("rock_ground_02","albedo"))
			lip.set_shader_parameter("fissure",world._find_tex("cliff_side","normal"))
			world._finishes[key+"_rim"]=lip
		shell.set_surface_override_material(1,world._finishes[key+"_rim"])
		world.water.trace_waterline(shell,body)
		if site[1]> -203.:
			world.Section.draw(world.wall_plan,body,world.height_at(site[1],site[3])+1.077)

static func material(world:WorldBuilder,key:String,mesh:Mesh)->ShaderMaterial:
	if not world._finishes.has(key):
		var stock:=mesh.surface_get_material(0) as StandardMaterial3D
		var stone:=ShaderMaterial.new()
		stone.shader=preload("res://shaders/bedrock.gdshader")
		stone.set_shader_parameter("diffuse",stock.albedo_texture)
		stone.set_shader_parameter("detail",stock.normal_texture)
		stone.set_shader_parameter("arm",stock.roughness_texture)
		stone.set_shader_parameter("sea_level",world.water_y)
		stone.set_shader_parameter("loose",key in GRAVEL)
		world._finishes[key]=stone
	return world._finishes[key]

static func scatter(groups:Array,at:Vector3,normal:Basis,diameter:float) -> void:
	var i:=0 if diameter>.381 else (1 if diameter>.139 else 2)
	var scale:float=diameter/[.49,.212,.098][i]
	groups[i].append(Transform3D(normal.scaled(Vector3.ONE*scale),at-normal.y*diameter*.196))

static func debris(world:WorldBuilder,gravel:Array,brush:Array,thorn:Array)->void:
	var rng:=RandomNumberGenerator.new()
	rng.seed=814629
	# Short, uneven runs along the toe of each formation. Sort stones
	# by travel distance, with the finest material furthest downslope.
	for site in _sites():
		var origin:=Vector2(site[1],site[3])
		var radius:float={STRAND:45.93,JOINTS:10.115,BLOCKS:4.169,LEDGE:2.52,SPUR:1.354}[site[0]]*site[5]
		var direction:=Vector2.DOWN.rotated(-site[4])
		var along:=direction.rotated(-PI*.5)
		var seaside:=origin.x< -205.
		for j in ceili(radius*1.14):
			var p:=origin+along*rng.randf_range(-1.17,1.17)*radius+direction*rng.randf_range(.34,5.56)
			var rd:=world.road_distance(p.x,p.y) if not seaside else 50.
			if rd<2.15 or world.height_at(p.x,p.y)<world.water_y-.26:continue
			for k in rng.randi_range(12,39):
				var d:=pow(rng.randf(),2.16)*4.96
				var q:=p+Vector2.from_angle(rng.randf()*TAU)*d
				if rd-d<3.73 and world.road_distance(q.x,q.y)<3.73:continue
				if not Ridge.outside(q.x,q.y):
					var cut:=Ridge.grid(q.x,q.y)
					if Ridge.platform(cut)<.48 or absf(cut.x-Ridge.river(cut.y))<3.987:continue
				var h:=world.height_at(q.x,q.y)
				if h<world.water_y-.16:continue
				var n:=world.normal_at(q.x,q.y,.174)
				var azimuth:=rng.randf()*TAU
				var size:=rng.randf_range(.077,.839)*(1.-d*.131)
				if n.y<.712:continue
				size*=smoothstep(.68,.891,n.y)
				var at:=Vector3(q.x,h,q.y)
				var pose:=world._align_to_normal(n,azimuth)
				scatter(gravel,at,pose,size)
				if h<world.water_y+.38 or n.y<.758 or k%9!=1:continue
				var scale:=rng.randf_range(.28,.814)
				var stance:=world._align_to_normal(n.lerp(Vector3.UP,.717),azimuth).scaled(Vector3.ONE*scale)
				if k%3==1 and j%3==2:
					brush.append(Transform3D(stance,at-Vector3.UP*.048))
				else:
					thorn.append(Transform3D(stance,at-Vector3.UP*.074))
