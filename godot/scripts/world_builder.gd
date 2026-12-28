extends Node3D
class_name WorldBuilder

## World coordinates use metres. Ground cover is sampled on the rendered triangles.
var ground_vertices: PackedVector3Array
var cover_weights: PackedColorArray
const GRID := 256
const Soundings:=preload("res://scripts/soundings.gd")
var soundings:Soundings
const Petrel:=preload("res://scripts/petrel.gd")
var petrel:Petrel
const Sunworks:=preload("res://scripts/sunworks.gd")
var sunworks:Sunworks
const Landforms:=preload("res://scripts/landforms.gd")
const Cove:=preload("res://scripts/basalt_cove.gd")
const Orchard:=preload("res://scripts/orchard.gd")
var orchard:Orchard
const SlagRidge:=preload("res://scripts/slag_ridge.gd")
const Sluice:=preload("res://scripts/sluice.gd")
const INTAKE:=Vector2(-80.,-76.)
const INTAKE_YAW:=-.42
const TANKER:=Vector2(101.37,180.84)
const TRAILER:=Vector2(122.57,174.649)
const SALT_HEIGHT:=4.061
const Airlift:=preload("res://scripts/airlift.gd")
var flight:Airlift
const CRASH:=Vector3(231.071,5.5,66.37)
const FUSELAGE:=-.556

var noise_base := FastNoiseLite.new()
var noise_ridge := FastNoiseLite.new()
var noise_detail := FastNoiseLite.new()
var noise_biome := FastNoiseLite.new()

var water_y: float = 0.8
const WaterSurface := preload("res://scripts/water_surface.gd")
var water: WaterSurface
var env_node: WorldEnvironment
var eyes:=CameraAttributesPractical.new()
var sun_node: DirectionalLight3D
var sky_mat: ShaderMaterial
var distant := ShaderMaterial.new()
var terrain_mat: ShaderMaterial
var meadow_mat:=ShaderMaterial.new()
var grass_trail:=preload("res://scripts/grass_trail.gd").new()
var vegetation:Array[ShaderMaterial]=[]

const Section:=preload("res://scripts/horizontal_slice.gd")
var wall_plan:=Image.create(2048,2048,false,Image.FORMAT_R8)
var rain_cover:=Image.create(2048,2048,false,Image.FORMAT_RH)
var mine_plan:=Image.create(384,384,false,Image.FORMAT_R8)
var interactables: Array = []
const Foundry:=preload("res://scripts/foundry.gd")
var foundry:Foundry
const Clocktower:=preload("res://scripts/clocktower.gd")
var tower:Clocktower
const Watchtower:=preload("res://scripts/watchtower.gd")
var watch:Watchtower
const Concentrator:=preload("res://scripts/concentrator.gd")
var concentrator:Concentrator
const Ropeway:=preload("res://scripts/ropeway.gd")
var ropeway:Ropeway
const WashHouse:=preload("res://scripts/wash_house.gd")
var wash_house:WashHouse
const Garage:=preload("res://scripts/garage.gd")
var garage:Garage
const OldCity:=preload("res://scripts/old_city.gd")
var city:OldCity
const Fort:=preload("res://scripts/fort.gd")
var fort:Fort
const Mine:=preload("res://scripts/mine.gd")
var mine:Mine
const StreetLife:=preload("res://scripts/street_life.gd")
var residents:StreetLife
const NorthShore:=preload("res://scripts/north_shore.gd")
var north:NorthShore
const OVENS:=Vector2(-168.817,46.085)
const OVEN_FACING:=-.032
var bakery:Node3D
const Cinema:=preload("res://scripts/cinema.gd")
var cinema:Cinema
const EastStation:=preload("res://scripts/east_station.gd")
var terminal:EastStation
const BobuWater:=preload("res://scripts/bobu_water.gd")
var springs:BobuWater
var ward_fan:Node3D
var windmill: Node3D
var mill_rolls:Array[Node3D]=[]
var radar: Node3D
var beacon: StandardMaterial3D
var sweep:=0.0
var rotor_speed := 0.0
var rotor_target := 0.0

const AirEffects:=preload("res://scripts/air_effects.gd")
var air:AirEffects
var street_lights:Array[OmniLight3D]=[]
var lit_glass:Array[StandardMaterial3D]=[]
var night:=0.
var last_hour:=0.
var _hdri_day: Texture2D
var _hdri_sunset: Texture2D
var _tex_cache := {}
var _finishes := {}
var _garments:Array[ShaderMaterial]=[]
var _scene_cache := {}

func _init() -> void:
	noise_base.seed = 4219
	noise_base.noise_type = FastNoiseLite.TYPE_SIMPLEX_SMOOTH
	noise_base.fractal_type = FastNoiseLite.FRACTAL_FBM
	noise_base.fractal_octaves = 4
	noise_base.frequency = 0.0042

	noise_ridge.seed = 8821
	noise_ridge.noise_type = FastNoiseLite.TYPE_SIMPLEX_SMOOTH
	noise_ridge.fractal_type = FastNoiseLite.FRACTAL_RIDGED
	noise_ridge.fractal_octaves = 4
	noise_ridge.frequency = 0.0035

	noise_detail.seed = 1337
	noise_detail.noise_type = FastNoiseLite.TYPE_SIMPLEX_SMOOTH
	noise_detail.fractal_type = FastNoiseLite.FRACTAL_FBM
	noise_detail.fractal_octaves = 3
	noise_detail.frequency = 0.022

	noise_biome.seed = 9001
	noise_biome.noise_type = FastNoiseLite.TYPE_SIMPLEX_SMOOTH
	noise_biome.fractal_octaves = 2
	noise_biome.frequency = 0.0052

func _process(dt: float) -> void:
	grass_trail.advance(dt)
	if radar:
		if not GameData.flags.get("boss_cannon",false):
			sweep+=dt
			radar.rotate_y(-.43*dt)
			beacon.emission_energy_multiplier=.69+7.1*pow(.5+.5*sin(sweep*5.84),3.)
		else:
			beacon.emission_energy_multiplier=0.
	if ward_fan:ward_fan.rotate_y(dt*2.614)
	if windmill:
		rotor_speed = move_toward(rotor_speed,rotor_target,dt*.33)
		windmill.rotate_z(-rotor_speed*dt)
	if GameData.time_of_day>=7. and GameData.time_of_day<18.:
		for i in mill_rolls.size():
			mill_rolls[i].rotate_object_local(Vector3.BACK,dt*(-1.42 if i==0 else 1.42))

func build_world(loading) -> void:
	if not await loading.show_progress("铺设山岭与公路",.045):return
	_setup_environment()
	_build_terrain()
	_build_distant_mountains()
	if not await loading.show_progress("汇入湖泊与西海",.283):return
	_build_water()
	if not await loading.show_progress("走进拉多镇",.343):return
	_build_lado_town()
	ropeway=Ropeway.new()
	add_child(ropeway)
	ropeway.build(self)
	concentrator=Concentrator.new()
	ropeway.upper.add_child(concentrator)
	concentrator.build(self)
	_build_bobu()
	if not await loading.show_progress("穿过东线关隘",.496):return
	_build_camp_and_pass()
	_build_relics()
	await loading.collect()
	if not await loading.show_progress("穿过灰港旧街",.816):return
	city=OldCity.new()
	add_child(city)
	city.build(self)
	fort=Fort.new()
	add_child(fort)
	fort.build(self)
	soundings=Soundings.new()
	add_child(soundings)
	soundings.build(self)
	sunworks=Sunworks.new()
	add_child(sunworks)
	sunworks.build(self)
	Cove.build(self)
	petrel=Petrel.new()
	add_child(petrel)
	petrel.build(self)
	water.finish_waterline()
	residents=StreetLife.new()
	add_child(residents)
	residents.setup(self)
	if not await loading.show_progress("吹过北岸松林",.844):return
	_scatter_foliage_and_props()
	air=AirEffects.new()
	add_child(air)
	air.setup(get_node("LadoTown"),get_node("Landmarks/kitchen"),water)
	sunworks.vent=air._plume(sunworks.to_global(Sunworks.VENT),1.396,3.84,1.162,Color("#fff9ed"),.214,false,false)
	concentrator.dust=air._plume(concentrator.to_global(Vector3(-1.524,2.619,-5.171)),1.03,1.892,1.463,Color("#b59168"),.28,false,false)
	foundry.steam=air._plume(foundry.to_global(foundry.PAN+Vector3.UP*.14),1.177,1.894,1.14,Color("#e1d5bc"),.391,false,false)
	_porch(get_node("Landmarks/kitchen").to_global(Vector3(-.878,2.94,3.91)),5.894)
	_porch(get_node("OldWorld/quay").to_global(Vector3(-20.48,6.34,-2.611)),7.618,false)
	apply_atmosphere(GameData.time_of_day, GameData.weather_index)

# =====================================================================
#  高度场与地貌查询
# =====================================================================
func road_distance(x:float,z:float)->float:
	var p:=Vector2(x,z)
	var best:=INF
	for line in GameData.roads:
		for i in range(1,line.size()):
			var nearest:=Geometry2D.get_closest_point_to_segment(p,line[i-1],line[i])
			best=minf(best,p.distance_squared_to(nearest))
	return sqrt(best)

func _road_grid(step:float)->PackedVector2Array:
	# Only the strip within 20 m affects grading, material or vegetation.
	# Rasterize each segment once, preserving the nearest design elevation.
	var samples:=PackedVector2Array()
	samples.resize((GRID+1)*(GRID+1))
	samples.fill(Vector2(24.*24.,0.))
	for line in GameData.ROAD_GRADES:
		for i in range(1,line.size()):
			var start:Vector3=line[i-1]
			var end:Vector3=line[i]
			var a:=Vector2(start.x,start.z)
			var b:=Vector2(end.x,end.z)
			var ab:=b-a
			var lo:=(a.min(b)+Vector2.ONE*(GameData.HALF_WORLD-24.))/step
			var hi:=(a.max(b)+Vector2.ONE*(GameData.HALF_WORLD+24.))/step
			for j in range(maxi(0,floori(lo.y)),mini(GRID,ceili(hi.y))+1):
				for k in range(maxi(0,floori(lo.x)),mini(GRID,ceili(hi.x))+1):
					var idx:=j*(GRID+1)+k
					var p:=Vector2(k,j)*step-Vector2.ONE*GameData.HALF_WORLD
					var t:=clampf((p-a).dot(ab)/ab.length_squared(),0.,1.)
					var d:=p.distance_squared_to(a+t*ab)
					if d<samples[idx].x:
						samples[idx]=Vector2(d,lerpf(start.y,end.y,t))
	for i in samples.size():samples[i].x=sqrt(samples[i].x)
	return samples

static func salt_radius(x:float,z:float)->float:
	return Vector2((x-109.)/48.,(z-181.)/33.).length()

func _desert_height(x:float,z:float,h:float)->float:
	var region:=Vector2((x-118.)/169.,(z-188.)/117.).length()
	if region>=1.35: return h
	var grit:=noise_detail.get_noise_2d(x,z)
	var bend:=noise_base.get_noise_2d(x*1.1,z*1.1)
	var pan:=salt_radius(x,z)+grit*.16
	# A deflated salt pan holds the old highway. Crescent dunes build up to
	# leeward with a shallow windward slope and a shorter, steep slip face.
	var phase:float=(x*.156+z*.127)+sin(z*.067-x*.037)*1.41+2.25*bend+grit*.28
	var ridge:=sin(phase)+.317*sin(phase*2.+.628)+.125*sin(phase*3.+1.72)
	var sand:=5.9+ridge*(2.27+bend)+grit*1.53+1.53*sin(z*.047)*sin(x*.061)
	sand+=smoothstep(207.,281.,z)*(5.47+5.33*sin(x*.078+sin(z*.061)*1.73))
	var floor_y:=4.063+grit*.214+.139*sin(.16*x+z*.087)
	var result:=lerpf(floor_y,sand,smoothstep(.69,1.62,pan))
	# Denuded shelves to the west, an incised wash along the eastern rim.
	var rim:=Vector2((x-114.)/119.,(z-178.)/66.).length()+grit*.123
	var shelf:=smoothstep(.796,1.06,rim)*(1.-smoothstep(1.06,1.428,rim))
	var saddle:=smoothstep(16.,55.,absf(x-141.+(z-126.)*.453))
	var rock:=shelf*saddle*(1.-smoothstep(181.,229.,z))
	result+=rock*(14.51+floorf(grit*6.)*1.8+4.32*bend)
	var channel:=absf(x-184.+.31*(z-194.)+6.57*sin(z*.087)+grit*2.38)
	result=lerpf(result,3.79+grit*.47,(1.-smoothstep(2.78,14.,channel))*smoothstep(108.,187.,z))
	var mask:=smoothstep(79.,126.,z)*(1.-smoothstep(.94,1.35,region))
	return lerpf(h,result,mask)

func coast_distance(x: float,z: float) -> float:
	# A sheltered tidal inlet between two eroded headlands on the western edge.
	return x+262.0+sin(z*0.031+0.7)*10.0+cos(z*0.078)*4.75+noise_detail.get_noise_2d(x,z)*5.4

# The spoil heaps flank a flooded open-pit mine. The service benches on
# the far wall were blasted down in lifts, leaving a ramp along the north lip.
func _quarry_height(x:float,z:float,h:float)->float:
	var p:=Vector2(x,z)-GameData.QUARRY
	var grit:=noise_detail.get_noise_2d(x*1.971,z*1.971)
	var fault:=noise_ridge.get_noise_2d(x*3.74,z*3.74)
	var meander:=2.63*grit+2.8*fault+2.521*sin(z*.113+x*.079)
	var d:=Vector2((p.x+4.51*sin(p.y*.063))*.997,p.y*.613).length()+meander
	var cut:=smoothstep(1.5,28.,p.x)+.55*smoothstep(17.,71.,-p.y)
	var bench:=clampf((d-24.63)/6.71,0.,5.74)
	var lift:=floorf(bench)+smoothstep(.518,.913,fposmod(bench,1.))
	var pit:=maxf(-8.15,(d-24.9)*.368)+lift*3.893*cut
	h=lerpf(pit,h,smoothstep(31.7+cut*8.,43.+cut*15.,d))
	var waste:=Vector2(p.x+5.,p.y+120.).length()+5.36*fault
	h+=(1.-smoothstep(21.,55.,waste))*(18.36+floorf(grit*6.7)*1.475+fault*11.)
	var buttress:=Vector2((x-183.-meander)/16.6,(z+16.+meander)/10.46).length()
	h+=(1.-smoothstep(.17,1.32,buttress))*(5.9+grit*6.+3.47*fault)
	# Rail bed meets the hillside at the two ends of the viaduct.
	var fill:=(1.-smoothstep(3.72,15.,absf(x-226.26)))*smoothstep(105.,137.,absf(z+96.))
	h=lerpf(h,13.314+grit*.338,fill)
	var mesa:=Vector2((x-156.+meander)/17.4,(z+136.+meander)/42.7).length()
	h+=(1.-smoothstep(.47,1.17,mesa))*(11.64+floorf(fault*4.)*2.453+grit*3.671)
	return h

func _station_pad(x:float,z:float)->float:
	var area:=Vector2(x-201.64,z+96.).abs()-Vector2(21.37,22.907)
	return maxf(area.x,area.y)

func _raw_height(x: float, z: float) -> float:
	var h := 5.0
	h += noise_base.get_noise_2d(x, z) * 10.5
	h += noise_detail.get_noise_2d(x, z) * 1.9
	# The pine terrace drops towards the lake and the southern trading route.
	var bluff := Vector2((x+122.0)/61.0,(z-18.0)/42.0).length()
	h += (1.0-smoothstep(0.12,1.0,bluff))*8.0
	var shore := Vector2((x+115.0)/120.0,(z+75.0)/92.0).length()
	h += smoothstep(0.55,1.45,shore)*(1.0-smoothstep(1.45,2.0,shore))*smoothstep(90.0,160.0,-z)*(7.0+noise_detail.get_noise_2d(x,z)*13.0)
	# Broken sandstone shelves overlooking the forest road.
	var shelf := Vector2((x-18.0)/65.0,(z+52.0)/38.0).length()
	h += (1.0-smoothstep(0.6,1.0,shelf))*(13.0+floor(noise_detail.get_noise_2d(x,z)*4.0)*1.75)

	var rx := absf(x - 105.0)
	if rx < 56.0:
		var pass_gap := smoothstep(24.0, 76.0, absf(z - (-25.0)))
		var ridge_w := pow(1.0 - rx / 56.0, 1.5) * pass_gap
		var r_val := maxf(0.0, noise_ridge.get_noise_2d(x * 1.1, z * 1.1))
		h += ridge_w * (20.0 + r_val * 24.0) * (1.-smoothstep(28.,91.,z))

	# Wind-eroded rim to the east of the caravan stop. Keep both road mouths open.
	var rim := Vector2((x-175.0)/79.0,(z-65.0)/66.0).length()
	var lip := smoothstep(0.62,1.0,rim)*(1.0-smoothstep(1.02,1.36,rim))
	h += lip*smoothstep(159.0,205.0,x)*(15.0+floor(noise_detail.get_noise_2d(x,z)*6.0)*1.72)

	if z>79.:
		h=_desert_height(x,z,h)

	var edge := minf(minf(x + GameData.HALF_WORLD, GameData.HALF_WORLD - x), minf(z + GameData.HALF_WORLD, GameData.HALF_WORLD - z))
	if edge < 55.0:
		var ek := smoothstep(55.0, 0.0, edge)
		var r_edge := 0.5 + 0.5 * noise_base.get_noise_2d(x * 0.6, z * 0.6)
		h += pow(ek, 1.8) * (10.0 + r_edge * 12.0)

	return h

func height_at(x: float, z: float) -> float:
	# After tessellation use the exact same diagonal as the collision triangles.
	var cell := (Vector2(x,z)/GameData.WORLD_SIZE+Vector2.ONE*0.5)*GRID
	cell = cell.clamp(Vector2.ZERO,Vector2.ONE*(GRID-0.0001))
	var idx := int(cell.y)*(GRID+1)+int(cell.x)
	var u := cell.x-floorf(cell.x)
	var v := cell.y-floorf(cell.y)
	var mid := idx+1 if u>v else idx+GRID+1
	return ground_vertices[idx].y*(1.0-maxf(u,v))+ground_vertices[mid].y*absf(u-v)+ground_vertices[idx+GRID+2].y*minf(u,v)


func _jetty(x:float,z:float)->Vector2:
	return (Vector2(x,z)-INTAKE).rotated(INTAKE_YAW)

func _terrain_height(x:float,z:float,road:Vector2)->float:
	var h := _raw_height(x, z)
	# Only the four graded town sites have a common level pad. A chart
	# entry on a tower, hillside or open water must not flatten the ground.
	for key in ["lado","camp","pass","bobu"]:
		var poi: Dictionary = GameData.POI[key]
		var p: Vector2 = poi["pos"]
		var r: float = poi["radius"]
		var d := Vector2(x, z).distance_to(p)
		if d < r + 28.0:
			var k := smoothstep(r + 28.0, r * (0.96 if key in ["lado","bobu"] else 0.72), d)
			h = lerpf(h, poi["height"], k)

	if not SlagRidge.outside(x,z):
		h=SlagRidge.shape(x,z,h,noise_base.get_noise_2d(x*1.873,z*1.873),noise_detail.get_noise_2d(x*1.417,z*1.417))
	h = maxf(h,water_y+0.72+noise_detail.get_noise_2d(x,z)*0.32)
	if x>193. and z>16. and z<119.:
		# A dry wash narrows behind the plane. Wind blows across the wash,
		# burying one wing but leaving a lane up to the cargo ramp.
		var d:=Vector2(x-CRASH.x,z-CRASH.z)
		var local:=d.rotated(FUSELAGE)
		var sand:=noise_detail.get_noise_2d(x,z)
		var fan:=Vector2(d.x*.982,d.y*1.195).length()
		var ripple:=sin(.56*d.x+.24*d.y+.95*cos(.37*d.y)+1.46*sand)
		var ridge:=sin(.32*d.y+.086*d.x+1.6*sand)
		var apron:=smoothstep(2.,9.,maxf(absf(local.x)-2.277,absf(local.y+1.34)-14.82))
		var dune:=CRASH.y+apron*(.41+.238*ripple+.791*ridge+.48*sand)
		var rim:=smoothstep(20.,36.,fan+sand*3.57)
		h=lerpf(h,dune,(1.-rim)*smoothstep(193.,212.,x))
	if x < -206:
		var c := coast_distance(x,z)
		var headland := smoothstep(16.0,55.0,absf(z-25.0))*(0.67+noise_detail.get_noise_2d(x,z)*0.42)
		var beach := water_y + c*(0.123+0.055*headland) + headland*smoothstep(3.0,17.0,c)*14.0
		h = lerpf(beach,h,smoothstep(18.0,46.0,c))
		# The strand is the front of the promontory. Raise its spine
		# behind the slab and blend the two gullies back into the valley.
		if z>61. and z<168.:
			var d:=Vector2(x+257.71,z-111.73).rotated(-1.416)
			var edge:=smoothstep(56.,41.,absf(d.x))
			var crest:=smoothstep(1.26,11.43,-d.y)*(1.-smoothstep(13.,26.,-d.y))
			var ridge:=8.94+1.514*noise_detail.get_noise_2d(x,z)+sin(.47*d.x)*.696
			h=lerpf(h,maxf(h,ridge),crest*edge)
	if x>114. and z<70.:
		var k:=smoothstep(114.,147.,x)*(1.-smoothstep(10.,65.,z))
		h=lerpf(h,_quarry_height(x,z,h),k)
		h=lerpf(GameData.POI.terminal.height,h,smoothstep(0.,13.624,_station_pad(x,z)))
		if z< -174.:
			# An excavated terrace in the old grain valley. The north wall
			# cuts into a spoil ridge. A separate rail berm stays to its east.
			var edge:=_fort_pad(x,z)
			var scar:=noise_detail.get_noise_2d(x*1.913,z*1.624)
			var lip:=smoothstep(2.,10.,edge)*(1.-smoothstep(11.,22.,edge))
			h+=lip*smoothstep(223.,281.,-z)*(5.14+floorf(3.*scar))
			h=lerpf(GameData.POI.fort.height,h,smoothstep(-.24,10.863,edge))
	var wc := GameData.WATER_CENTER
	var wr := GameData.WATER_RADIUS
	var lake_r := Vector2((x - wc.x) / (wr.x * 1.35), (z - wc.y) / (wr.y * 1.35)).length()
	lake_r += noise_detail.get_noise_2d(x*1.13,z*1.13)*0.116+sin(x*0.144+z*0.051)*0.028
	if lake_r < 1.25:
		var shore := (lake_r-0.793)*48.0
		var bed := water_y+clampf(shore*0.185,-5.8,3.82)
		h = lerpf(bed, h, smoothstep(2.5,20.0,shore))

	# The boiler yard and the old residential road sit on a cut terrace,
	# with a sloping bank down to the water. Keep the north rim irregular.
	if z< -112.:
		var pad:=_works_pad(x,z)
		h=lerpf(GameData.POI.works.height,h,smoothstep(-.53,19.65,pad))
	if x< -143. and x> -206.:
		h=lerpf(GameData.POI.lado.height,h,smoothstep(0.,10.45,_lane_pad(x,z)))
	if z>126. and x< -88.:
		var perimeter:=_city_pad(x,z)
		var fall:=smoothstep(-.21,20.47,perimeter+noise_detail.get_noise_2d(x,z)*minf(maxf(perimeter,0.)*.711,7.19))
		h=lerpf(GameData.POI.oldcity.height,h,fall)
	# The tram tunnel is enclosed by a separate eroded rock shell. Cut
	# only the bed, keeping the side valleys and the shore below the pier.
	if x < -207. and absf(z-203.31)<14.:
		var trench:=smoothstep(-207.,-212.,x)*smoothstep(13.45,6.52,absf(z-203.31))
		h=lerpf(h,minf(h,GameData.POI.oldcity.height-.144),trench)
	if x>28. and x<91. and z> -50. and z<36.:
		# The cut is flanked by two short shoulders of deposited scree.
		var d:=Vector2(x-61.,z+11.5).rotated(.251)
		var rim:=d.y+sin(d.x*.227)*1.16+noise_detail.get_noise_2d(x,z)*4.16
		var north_bank:=Vector2((d.x-4.32)/24.,(rim+23.71)/16.8).length()
		var south:=Vector2(d.x/29.9,(rim-24.17)/21.68).length()
		var knoll:=1.-smoothstep(.17,1.,minf(north_bank,south))
		h=maxf(h,h+(13.21+2.87*noise_detail.get_noise_2d(x,z)-h)*knoll)
	var shelf_dist := Vector2(x+125,z-22).length()
	h=lerpf(h,11.0,1.0-smoothstep(7.0,18.0,shelf_dist))
	# Cut the road after flattening the settlements. A second flattening pass
	# would bend the gradient right where a convoy enters or leaves the town.
	if road.x<20. and x> -248.:
		var alpha:=1.-smoothstep(5.2,19.8,road.x)
		# Crop the graded shoulder to the edge of each urban street.
		# The west bend goes around the cinema. Its raised embankment
		# tapers down to the service yard before the first row of seats.
		var point2:=Vector2(x,z)
		if point2.distance_squared_to(GameData.POI.bobu.pos)<39.*39.:
			alpha=1.-smoothstep(3.42,6.28,road.x)
		if point2.distance_squared_to(GameData.POI.lado.pos)<59.*59.:
			alpha=lerpf(1.-smoothstep(3.91,7.633,road.x),alpha,smoothstep(43.,58.98,point2.distance_to(GameData.POI.lado.pos)))
			if x< -143.:
				alpha*=smoothstep(.0,6.89,_lane_pad(x,z))
		alpha*=smoothstep(-248.,-234.,x)
		if x< -85. and x> -183. and z< -7.:
			alpha*=smoothstep(-29.,-7.,z)
		var shoulder:=smoothstep(0.,4.4,road.x)
		var camber:float=(.037-.063*shoulder)*smoothstep(.025,1.,absf(road.y-h))
		h=lerpf(h,road.y+camber,alpha)
	if x< -205. and x> -245. and z>80. and z<145.:
		h=Orchard.shape(x,z,h,road.x)
	if z< -113. and z> -146. and x> -127. and x< -72.:
		var p:=Vector2(x,z)-Sluice.CENTER
		var bank:float=(1.-smoothstep(9.213,15.473,absf(p.x)))*smoothstep(5.683,10.611,-p.y)
		h=lerpf(h,water_y+6.633,bank)
		var race:float=(1.-smoothstep(2.135,7.723,absf(p.x)))*(1.-smoothstep(3.1,7.2,absf(p.y)))
		h=lerpf(h,minf(h,water_y-.762),race)
	# The road embankment ends in a cut stair at the intake. The stair's
	# underside, flanges and landing are above the graded sand, even on the
	# uphill side of the service road.
	if x> -61. and x< -25. and z< -43. and z> -74.:
		var p:=_jetty(x,z)
		var strength:=smoothstep(31.,39.,p.x)*(1.-smoothstep(45.,54.,p.x))*(1.-smoothstep(2.61,8.23,absf(p.y)))
		h=lerpf(h,water_y+clampf(.863+(p.x-43.91)*.23,-.269,.97),strength)
	if Vector2(x,z).distance_squared_to(GameData.POI.camp.pos)<1024.:
		var lot:Vector2=(Vector2(x,z)-GameData.POI.camp.pos).rotated(.431)
		var pad:=maxf(absf(lot.x-1.45)-16.,absf(lot.y+11.89)-7.67)
		h=lerpf(h,GameData.POI.camp.height,(1.-smoothstep(-.045,5.3,pad))*smoothstep(3.,5.15,-lot.y))
	if z>187. and z<222. and x< -118. and x> -163.:
		var cavity:=(Vector2(x,z)-GameData.COLLAPSE)/GameData.COLLAPSE_RADII
		var d:=cavity.length()+.064*sin(cavity.angle()*8.)+.125*noise_detail.get_noise_2d(x,z)
		h=lerpf(water_y-3.26,h,smoothstep(.47,.985,d))
	if z>150. and x>72. and x<145.:
		var pan:=Vector2(x,z)
		var scoured:=minf(pan.distance_to(TANKER)-9.446,pan.distance_to(TRAILER)-6.704)
		h=lerpf(SALT_HEIGHT,h,smoothstep(0.,6.214,scoured))
	if x>124. and z>165.:h=Sunworks.grade(x,z,h)
	if x> -114. and x< -25. and z< -211. and z> -248.:h=Cove.roadbed(x,z,h)
	if x< -96. and z< -190.:
		# The western cooling basin is excavated into the gorge slope.
		# Fade the upper bank back in across the last strip of the yard.
		var cut:=Cove.grade(x,z,h,noise_detail.get_noise_2d(x,z))
		h=lerpf(h,cut,smoothstep(-8.2,0.,_works_pad(x,z)))
	return h

# The city was cut into the coastal hills. Behind the last streets the
# terrace falls away in ledges, with a single flooded shell hole on the line.
func _fort_pad(x:float,z:float)->float:
	var d:=(Vector2(x,z)-GameData.POI.fort.pos).abs()-Vector2(34.83,42.41)
	return d.maxf(.0).length()+minf(maxf(d.x,d.y),.0)

func _city_pad(x:float,z:float)->float:
	var lot:=(Vector2(x,z)-GameData.POI.oldcity.pos).abs()-Vector2(39.82,44.32)
	return lot.maxf(0.).length()+minf(maxf(lot.x,lot.y),0.)

func _lane_pad(x:float,z:float)->float:
	var south:=(Vector2(x,z)-Cinema.LOT).rotated(Cinema.FACING).abs()-Vector2(9.49,10.975)
	var ovens:=(Vector2(x,z)-OVENS).rotated(OVEN_FACING).abs()-Vector2(10.69,7.82)
	return minf(maxf(south.x,south.y),maxf(ovens.x,ovens.y))

func _works_pad(x:float,z:float)->float:
	var yard:=(Vector2(x,z)-Vector2(-85.,-179.)).rotated(-.168).abs()-Vector2(47.62,52.65)
	var works:=maxf(maxf(yard.x,yard.y),z+140.5)
	var block:=Vector2(x+23.,z+179.).abs()-Vector2(26.,27.)
	return minf(works,maxf(block.x,block.y))

# Wheels and the shading mesh sample a broad patch. Debris uses the
# contact patch of a single stone to avoid lying across a cliff edge.
func normal_at(x: float, z: float, e:=1.2) -> Vector3:
	var hl := height_at(x - e, z)
	var hr := height_at(x + e, z)
	var hd := height_at(x, z - e)
	var hu := height_at(x, z + e)
	return Vector3(hl - hr, 2.0 * e, hd - hu).normalized()

func splat_at(x:float,z:float,h:float,slope:float,rd:float)->Color:
	var bn := noise_biome.get_noise_2d(x, z)
	var w_dirt := 0.24
	var w_grass := smoothstep(-0.36, 0.14, bn) * smoothstep(22.0, 9.0, h)
	var w_sand := smoothstep(1.22, 0.48, Vector2((x - 110.0) / 125.0, (z - 175.0) / 100.0).length())
	var desert:=smoothstep(75.,136.,z)*(1.-smoothstep(.958,1.36,Vector2((x-118.)/169.,(z-188.)/117.).length()))
	w_sand=maxf(w_sand,desert)
	w_grass*=1.-desert
	w_dirt*=1.-desert*.89
	var w_rock := smoothstep(0.24, 0.48, slope) + smoothstep(20.0, 32.0, h) * 0.85

	var lake_d := Vector2((x - GameData.WATER_CENTER.x) / (GameData.WATER_RADIUS.x * 2.2), (z - GameData.WATER_CENTER.y) / (GameData.WATER_RADIUS.y * 2.2)).length()
	if lake_d < 1.50:
		w_grass = maxf(w_grass, smoothstep(1.50, 0.65, lake_d) * 1.0)
	if h < water_y + 1.0:
		w_sand = maxf(w_sand, 0.85)
		w_grass *= 0.15

	if rd < 6.2:
		var rk := smoothstep(6.2, 2.8, rd)
		w_dirt = maxf(w_dirt, rk * 1.8)
		w_grass *= (1.0 - rk * 0.88)

	if x < -205.0:
		var strand := 1.-smoothstep(1.,31.,coast_distance(x,z))
		var lip:=smoothstep(2.133,7.853,h+bn*2.37)*smoothstep(-204.,-241.,x)
		w_sand = maxf(w_sand,strand)*(1.-.923*lip)
		w_grass = maxf(w_grass*(1.0-strand),lip*smoothstep(-.48,.59,bn)*(1.-smoothstep(.093,.257,slope)))
		w_rock=maxf(w_rock,lip*(.249+.641*smoothstep(.076,.336,slope)))
	if Orchard.contains(x,z):
		w_grass=maxf(w_grass,.634+.24*bn)
		w_rock*=.243
		w_dirt=.273
	var fan:=1.-smoothstep(22.,46.,Vector2(x-CRASH.x,z-CRASH.z).length())
	w_sand=maxf(w_sand,fan)
	w_grass*=1.-fan
	var basin := 1.0-smoothstep(31.0,71.0,Vector2(x,z).distance_to(GameData.POI.bobu.pos))
	w_sand = maxf(w_sand,basin*0.91)
	w_grass *= 1.0-basin
	var roadside:=Vector2(x,z).distance_to(GameData.POI.camp.pos)
	var clearance:=1.-smoothstep(18.,31.,roadside)
	w_dirt=maxf(w_dirt,clearance*.953)
	w_grass*=1.-clearance
	if z< -118.:
		var yard:=1.-smoothstep(.11,18.,_works_pad(x,z))
		w_dirt=maxf(w_dirt,.914*yard)
		w_grass*=1.-yard
	if x>118. and z<5.:
		var spoil:=smoothstep(118.,163.,x)*(1.-smoothstep(-26.,14.,z))
		w_rock=maxf(w_rock,spoil*(.17+.6*smoothstep(.04,.26,slope)+.27*bn))
		w_sand=maxf(w_sand,spoil*(.29-.16*bn))
		w_dirt=maxf(w_dirt,.67*spoil)
		w_grass*=1.-spoil*.918
		if z< -172.:
			var floor_yard:=1.-smoothstep(-1.,6.,_fort_pad(x,z))
			w_grass*=1.-floor_yard
			w_rock*=1.-floor_yard
			w_dirt=maxf(w_dirt,.975*floor_yard)
	if z>135. and x< -99.:
		var pavement:=1.-smoothstep(-.38,9.71,_city_pad(x,z))
		w_dirt=maxf(w_dirt,.973*pavement)
		w_grass*=1.-pavement
	if x< -143. and x> -206.:
		var alley:=1.-smoothstep(-.708,5.47,_lane_pad(x,z))
		w_dirt=maxf(w_dirt,.94*alley)
		w_grass*=1.-alley
	if not SlagRidge.outside(x,z):
		var p:=SlagRidge.grid(x,z)
		var site:=1.-smoothstep(.0,6.825,SlagRidge.platform(p))
		var valley:=SlagRidge.sediment(p)
		var ore:=valley.x
		var d:=absf(valley.y)
		var gravel:=(1.-smoothstep(5.,19.,d))*ore
		w_rock=maxf(w_rock,ore*(.221+smoothstep(.053,.256,slope)*.787+.31*bn))
		w_grass*=1.-maxf(.947*site,ore*(.847-.16*bn))
		w_sand*=1.-maxf(.784*site,.619*ore)
		w_dirt=maxf(w_dirt,maxf(gravel*.735,site*.881))
	var lado_d := Vector2(x, z).distance_to(GameData.POI["lado"]["pos"])
	if lado_d < 42.0:
		var lk := smoothstep(42.0, 26.0, lado_d)
		w_dirt = maxf(w_dirt, lk * 1.65)
		w_grass *= (1.0 - lk * 0.78)

	return Color(clampf(w_dirt, 0.0, 1.0), clampf(w_grass, 0.0, 1.0), clampf(w_sand, 0.0, 1.0), clampf(w_rock, 0.0, 1.0))

# =====================================================================
#  电影级高反差光影：低环境光 + 强暖阳斜影 + 真实体积雾 + SSAO/SSIL
# =====================================================================
func _setup_environment() -> void:
	_hdri_day = _load_tex("res://assets/hdri/kloofendal_38d_partly_cloudy_puresky_2k.hdr")
	_hdri_sunset = _load_tex("res://assets/hdri/belfast_sunset_puresky_2k.hdr")

	sky_mat = ShaderMaterial.new()
	sky_mat.shader = preload("res://shaders/sky.gdshader")
	sky_mat.set_shader_parameter("panorama",_hdri_day)
	sky_mat.set_shader_parameter("sunset",_hdri_sunset)
	var sky := Sky.new()
	sky.sky_material = sky_mat
	sky.radiance_size = Sky.RADIANCE_SIZE_512

	var env := Environment.new()
	env.background_mode = Environment.BG_SKY
	env.sky = sky
	env.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	# 压低环境光，拉出真实深沉的暗部阴影与立体体积感！（之前 0.88 把阴影全洗白了）
	env.ambient_light_sky_contribution = 0.72
	env.ambient_light_energy = 0.69
	env.reflected_light_source = Environment.REFLECTION_SOURCE_SKY

	env.tonemap_mode = Environment.TONE_MAPPER_ACES
	env.tonemap_exposure = 0.94
	env.tonemap_white = 6.5
	# Daylight at ISO 100 stays at unity. Let the eye lift shadowed
	# interiors by up to half a stop, without pumping after a muzzle flash.
	eyes.auto_exposure_scale=.125
	eyes.auto_exposure_max_sensitivity=100.
	eyes.auto_exposure_speed=2.164

	env.ssao_enabled = true
	env.ssao_radius = 1.45
	env.ssao_intensity = 1.65
	env.ssao_power = 1.55
	env.ssao_detail = 0.75

	env.ssr_enabled = true
	env.ssr_max_steps = 72
	env.ssr_depth_tolerance = 0.215
	env.ssil_enabled = true
	env.ssil_radius = 4.2
	env.ssil_intensity = 0.85

	env.glow_enabled = true
	env.glow_intensity = 0.30
	env.glow_strength = 0.62
	env.glow_bloom = 0.07
	env.glow_hdr_threshold = 1.35

	env.fog_enabled = true
	env.fog_mode = Environment.FOG_MODE_EXPONENTIAL
	env.fog_light_color = Color("#b5cae0")
	env.fog_light_energy = 0.766
	env.fog_density = 0.00135
	# The horizon is a bright HDR panorama. Too much sky in the fog
	# whitens nearby silhouettes in front of the manually shaded ridge.
	env.fog_aerial_perspective = 0.273
	env.fog_sky_affect = 0.14

	env.volumetric_fog_enabled = true
	env.volumetric_fog_density = 0.0022
	env.volumetric_fog_albedo = Color("#dce6f0")
	env.volumetric_fog_anisotropy = 0.221
	env.volumetric_fog_length = 180.0
	env.volumetric_fog_sky_affect = 0.06

	env.adjustment_enabled = true
	env.adjustment_contrast = 1.055
	env.adjustment_saturation = 1.04

	env_node = WorldEnvironment.new()
	env_node.name = "WorldEnvironment"
	env_node.environment = env
	add_child(env_node)

	sun_node = DirectionalLight3D.new()
	sun_node.name = "SunLight"
	sun_node.shadow_enabled = true
	sun_node.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_4_SPLITS
	sun_node.directional_shadow_max_distance = 152.0
	sun_node.directional_shadow_split_1 = 0.06
	sun_node.directional_shadow_split_2 = 0.20
	sun_node.directional_shadow_split_3 = 0.50
	sun_node.directional_shadow_blend_splits = true
	sun_node.shadow_bias = 0.025
	sun_node.shadow_normal_bias = 1.25
	sun_node.shadow_blur = 1.2
	add_child(sun_node)

func apply_atmosphere(hour: float, weather_idx: int) -> void:
	if not env_node or not sun_node:
		return
	var env := env_node.environment
	var w_name: String = GameData.WEATHERS[weather_idx % GameData.WEATHERS.size()]
	if tower:tower.set_dials(hour)

	# One light direction drives the sky, water, landscape and shadows.
	var sun_t := clampf((hour - 6.0) / 12.0, 0.02, 0.98)
	var pitch := -lerpf(5.0, 41.0, sin(sun_t * PI))
	var yaw := lerpf(37.0, 258.0, sun_t*sun_t)
	sun_node.rotation_degrees = Vector3(pitch, yaw, 0.0)

	last_hour=hour
	var evening:=absf(hour-12.)
	var amber:=1. if w_name=="金色落霞" else smoothstep(4.1,5.744,evening)
	night=smoothstep(5.91,7.491,evening)
	eyes.auto_exposure_min_sensitivity=lerpf(71.,96.,night)
	match w_name:
		"晴朗":
			sun_node.light_color = Color("#fff1d6").lerp(Color("#ffa658"),amber)
			sun_node.light_energy = lerpf(2.24,2.75,amber)
			sky_mat.set_shader_parameter("brightness",1.05)
			env.ambient_light_energy = 0.69
			env.fog_light_color = Color("#b8cde2").lerp(Color("#da9a70"),amber)
			env.fog_density = 0.0013
			env.volumetric_fog_density = 0.001027
			env.tonemap_exposure = 0.94
			if terrain_mat:
				terrain_mat.set_shader_parameter("wetness", 0.0)
		"金色落霞":
			sun_node.rotation_degrees = Vector3(-5.2, -115.0, 0.0)
			sun_node.light_color = Color("#ff9848")
			sun_node.light_energy = 2.58
			sky_mat.set_shader_parameter("brightness",0.92)
			env.ambient_light_energy = 0.73
			env.fog_light_color = Color("#e09664")
			env.fog_density = 0.0019
			env.volumetric_fog_density = 0.0026
			env.tonemap_exposure = 0.91
			if terrain_mat:
				terrain_mat.set_shader_parameter("wetness", 0.0)
		"薄雾":
			sun_node.light_color = Color("#e4edf6")
			sun_node.light_energy = 2.0
			sky_mat.set_shader_parameter("brightness",0.85)
			env.ambient_light_energy = 0.48
			env.fog_light_color = Color("#c8d6e2")
			env.fog_density = 0.0046
			env.volumetric_fog_density = 0.011
			env.tonemap_exposure = 1.02
			if terrain_mat:
				terrain_mat.set_shader_parameter("wetness", 0.15)
		"沙暴":
			sun_node.light_color = Color("#f2b472")
			sun_node.light_energy = 1.9
			sky_mat.set_shader_parameter("brightness",0.68)
			env.ambient_light_energy = 0.42
			env.fog_light_color = Color("#c28c54")
			env.fog_density = 0.0068
			env.volumetric_fog_density = 0.016
			env.tonemap_exposure = 1.00
			if terrain_mat:
				terrain_mat.set_shader_parameter("wetness", 0.0)
		"阴雨":
			sun_node.light_color = Color("#b4c8dc")
			sun_node.light_energy = 1.35
			sky_mat.set_shader_parameter("brightness",0.58)
			env.ambient_light_energy = 0.40
			env.fog_light_color = Color("#8c9eb0")
			env.fog_density = 0.0040
			env.volumetric_fog_density = 0.0085
			env.tonemap_exposure = 1.04
			if terrain_mat:
				terrain_mat.set_shader_parameter("wetness", 0.82)
	rotor_target = [0.66,0.36,0.13,1.86,1.04][weather_idx%5]
	for material in vegetation:material.set_shader_parameter("wind",rotor_target)
	var clouds: float = {"薄雾":0.74,"阴雨":1.0,"沙暴":0.94}.get(w_name,0.0)
	var solar:=sun_node.global_basis.z
	var moon_direction:=solar
	# Dawn, sunset and moonlight use one shadow caster. No secondary sun
	# remains on the waves, and the two panoramas blend through golden hour.
	if night>0.:
		var hour_from_dusk:=fposmod(hour-18.,24.)
		var moon:=Vector3(-lerpf(6.,34.,sin(hour_from_dusk*PI/12.)),137.+hour_from_dusk*7.7,0.)
		moon_direction=Basis.from_euler(moon*PI/180.).z
		if w_name!="金色落霞":
			var hidden_yaw:=lerpf(249.25,397.1,clampf(hour_from_dusk/12.,.0,1.))
			if hour>=18. or hour<=6.:
				solar=Basis.from_euler(Vector3(pitch,hidden_yaw,0.)*PI/180.).z
		if night>.451:sun_node.rotation_degrees=moon
		sun_node.light_color=sun_node.light_color.lerp(Color("#accfff"),night)
		sun_node.light_energy=sun_node.light_energy*(1.-smoothstep(.0,.449,night))+.278*(1.-clouds*.732)*smoothstep(.452,.97,night)
		env.fog_light_color=env.fog_light_color.lerp(Color("#41536c"),night)
		env.fog_density*=1.+night*.23
		env.ambient_light_energy=lerpf(env.ambient_light_energy,.894,night)
		env.tonemap_exposure=lerpf(env.tonemap_exposure,1.253,night)
	env.ambient_light_color=Color.BLACK.lerp(Color("#586f8e"),night)
	var lamp_power:=smoothstep(4.94,6.21,evening)
	if w_name=="金色落霞":lamp_power=maxf(.771,lamp_power)
	if w_name in ["沙暴","阴雨"]:lamp_power=maxf(.338,lamp_power)
	if city:city.light_rooms(amber,night,clouds)
	if fort:fort.night_lights(lamp_power)
	for lamp in street_lights:
		lamp.visible=lamp_power>.01
		lamp.light_energy=lamp_power*float(lamp.get_meta("power"))
	for lens in lit_glass:lens.emission_energy_multiplier=lamp_power*4.15
	if _finishes.has("glasslit"):_finishes.glasslit.set_shader_parameter("lamp",.034+.861*lamp_power)
	sky_mat.set_shader_parameter("dusk",amber)
	sky_mat.set_shader_parameter("night",night)
	sky_mat.set_shader_parameter("cloud",clouds)
	sky_mat.set_shader_parameter("haze",env.fog_light_color)
	sky_mat.set_shader_parameter("sand",1. if w_name=="沙暴" else 0.)
	sky_mat.set_shader_parameter("to_sun",solar)
	sky_mat.set_shader_parameter("to_moon",moon_direction)
	# Clear peaks rise above the inversion. Only the storm variant uses
	# the same full-depth fog volume as the near cliffs and the vehicles.
	var ridge_shader:=preload("res://shaders/range.gdshader") if clouds>.5 else preload("res://shaders/range_clear.gdshader")
	if distant.shader!=ridge_shader:
		distant.shader=ridge_shader
		distant.set_shader_parameter("granite",_find_tex("aerial_rocks_02","albedo"))
		distant.set_shader_parameter("wall",_find_tex("cliff_side","albedo"))
	distant.set_shader_parameter("mist_color",env.fog_light_color)
	distant.set_shader_parameter("to_sun",sun_node.global_basis.z)
	distant.set_shader_parameter("sun_color",sun_node.light_color)
	distant.set_shader_parameter("night",night)
	distant.set_shader_parameter("clouds",clouds)
	distant.set_shader_parameter("haze",env.fog_density*(1.41+clouds))
	if sunworks:sunworks.light_field(solar,clouds,amber)
	for key in ["glass","glasslit","pane"]:
		if not _finishes.has(key):continue
		var glass:=_finishes[key] as ShaderMaterial
		glass.set_shader_parameter("to_sun",solar)
		glass.set_shader_parameter("night",night)
		glass.set_shader_parameter("dusk",amber)
		glass.set_shader_parameter("cloud",clouds)
	for mat in _finishes.values():
		if mat is ShaderMaterial:
			mat.set_shader_parameter("weather",terrain_mat.get_shader_parameter("wetness"))
	for uniform_mat in _garments:
		uniform_mat.set_shader_parameter("weather",terrain_mat.get_shader_parameter("wetness"))
	north.lantern.scatter.set_shader_parameter("strength",.321+night*1.217+clouds*.469)
	water.set_weather(env,w_name,night)
	air.set_weather(w_name,night)

# =====================================================================
#  2K PBR 地形 + 远景连绵群山
# =====================================================================
# Keep one continuous mesh for the ground, physics and survey table. Only
# the shadow map is split into 80 m squares so each cascade can cull
# distant hills. The depth pass needs positions and normals, no soil maps.
const SHADOW_CELLS:=32

static func _land_quad(faces:PackedInt32Array,corner:int,stride:int)->void:
	faces.append(corner)
	faces.append(corner+1)
	faces.append(corner+stride+1)
	faces.append(corner)
	faces.append(corner+stride+1)
	faces.append(corner+stride)

func _ground_shadows(land:MeshInstance3D,verts:PackedVector3Array,norms:PackedVector3Array,patches:Dictionary)->void:
	for origin:Vector2i in patches:
		var points:=PackedVector3Array()
		var normals:=PackedVector3Array()
		for row in SHADOW_CELLS+1:
			var start:=(origin.y+row)*(GRID+1)+origin.x
			points.append_array(verts.slice(start,start+SHADOW_CELLS+1))
			normals.append_array(norms.slice(start,start+SHADOW_CELLS+1))
		var arrays:=[]
		arrays.resize(Mesh.ARRAY_MAX)
		arrays[Mesh.ARRAY_VERTEX]=points
		arrays[Mesh.ARRAY_NORMAL]=normals
		arrays[Mesh.ARRAY_INDEX]=patches[origin]
		var depth:=ArrayMesh.new()
		depth.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,arrays)
		_add_caster(land,depth)

func _build_terrain() -> void:
	var N := GRID
	assert(N%SHADOW_CELLS==0)
	var size := GameData.WORLD_SIZE
	var step := size / float(N)
	var half := size * 0.5

	var verts:=PackedVector3Array()
	var norms:=PackedVector3Array()
	var tangents:=PackedFloat32Array()
	var indices:=PackedInt32Array()
	var routes:=_road_grid(step)
	var geology:=PackedVector2Array()
	geology.resize(routes.size())
	verts.resize(routes.size())
	norms.resize(routes.size())
	cover_weights.resize(routes.size())
	tangents.resize(routes.size()*4)
	var patches:Dictionary[Vector2i,PackedInt32Array]={}
	for j in range(N+1):
		var z:float=-half+j*step
		for i in range(N+1):
			var x:float=-half+i*step
			var idx:=j*(N+1)+i
			verts[idx]=Vector3(x,_terrain_height(x,z,routes[idx]),z)
			if j==N or i==N:continue
			# Four open terrain cells at the mine collar. The deck, gates
			# and cage provide the actual floor and its collision here.
			if x>=-152.5 and x< -147.5 and z>=110. and z<115.:continue
			_land_quad(indices,idx,N+1)
			var cell:=Vector2i(i,j)
			var patch:=cell-(cell%SHADOW_CELLS)
			var local:=cell-patch
			if not patches.has(patch):patches[patch]=PackedInt32Array()
			_land_quad(patches[patch],local.y*(SHADOW_CELLS+1)+local.x,SHADOW_CELLS+1)
	ground_vertices=verts
	for idx in verts.size():
		var p:=verts[idx]
		var n:=normal_at(p.x,p.z)
		if Orchard.contains(p.x,p.z):n=Vector3.UP
		norms[idx]=n
		cover_weights[idx]=splat_at(p.x,p.z,p.y,1.-clampf(n.y,0.,1.),routes[idx].x)
		if not SlagRidge.outside(p.x,p.z):geology[idx]=SlagRidge.sediment(SlagRidge.grid(p.x,p.z))
		elif p.x< -96. and p.z< -190.:geology[idx]=Cove.section(p.x,p.z)
		var paving:=Vector2(p.x,p.z).distance_to(GameData.POI.lado.pos)
		if p.x< -143. and p.x> -206.:paving=minf(paving,22.+3.22*_lane_pad(p.x,p.z))
		if p.z< -108.:
			paving=12.+1.84*_works_pad(p.x,p.z)
			# The burn ended where the slab broke away into the old creek.
			if geology[idx].x<0.:paving=maxf(paving,-geology[idx].x*78.)
		if p.x>128. and p.z< -37.:
			paving=17.+3.03*_station_pad(p.x,p.z)
			if p.z< -171.:paving=13.+4.867*_fort_pad(p.x,p.z)
		if p.x>118. and p.z>12.:paving=Vector2(p.x,p.z).distance_to(GameData.POI.bobu.pos)
		if p.x< -91. and p.z>136.:paving=minf(paving,26.+3.21*_city_pad(p.x,p.z))
		routes[idx].y=paving
		# UVs use world XZ. The increasing X tangent has zero Z component.
		var tangent:=Vector3(n.y,-n.x,0.).normalized()
		tangents[idx*4]=tangent.x
		tangents[idx*4+1]=tangent.y
		tangents[idx*4+3]=-1.
	var arrays:=[]
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX]=verts
	arrays[Mesh.ARRAY_NORMAL]=norms
	arrays[Mesh.ARRAY_TANGENT]=tangents
	arrays[Mesh.ARRAY_COLOR]=cover_weights
	arrays[Mesh.ARRAY_TEX_UV]=geology
	arrays[Mesh.ARRAY_TEX_UV2]=routes
	arrays[Mesh.ARRAY_INDEX]=indices
	var mesh:=ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,arrays)

	terrain_mat = ShaderMaterial.new()
	terrain_mat.shader = load("res://shaders/terrain.gdshader")
	_bind_pbr_layer(terrain_mat, "grass", "sparse_grass")
	_bind_pbr_layer(terrain_mat, "dirt", "red_laterite_soil_stones")
	_bind_pbr_layer(terrain_mat, "rock", "aerial_rocks_02")
	_bind_pbr_layer(terrain_mat, "sand", "aerial_sand")
	_bind_pbr_layer(terrain_mat,"asphalt","road_damaged")
	_bind_pbr_layer(terrain_mat,"slab","concrete_floor_damaged_01")
	_bind_pbr_layer(terrain_mat,"brick","brick_pavement_03")
	terrain_mat.set_shader_parameter("crash",Vector2(CRASH.x,CRASH.z))
	terrain_mat.set_shader_parameter("hull_yaw",FUSELAGE)
	_bind_pbr_layer(terrain_mat,"beach","coast_sand_rocks_02")
	_bind_pbr_layer(terrain_mat,"scree","rock_ground_02")
	_bind_pbr_layer(terrain_mat,"clay","mud_cracked_dry_riverbed_002")
	_bind_pbr_layer(terrain_mat,"red","red_sand")
	terrain_mat.set_shader_parameter("broken_stones",_find_tex("concrete_debris","albedo"))
	# Resolve dashed lines and wheel wear from the source polylines in the
	# fragment shader only near roads. No copied map data or floating decals.
	var segments:=PackedVector4Array()
	for line in GameData.roads+[GameData.salt_track]:
		if line==GameData.salt_track:terrain_mat.set_shader_parameter("paved_segments",segments.size())
		for i in line.size()-1:
			var a:Vector2=line[i]
			var b:Vector2=line[i+1]
			segments.append(Vector4(a.x,a.y,b.x,b.y))
	terrain_mat.set_shader_parameter("fort",GameData.POI.fort.pos)
	assert(segments.size()<=80)
	terrain_mat.set_shader_parameter("total_segments",segments.size())
	segments.resize(80)
	terrain_mat.set_shader_parameter("roads",segments)
	terrain_mat.set_shader_parameter("water_level", water_y)
	terrain_mat.set_shader_parameter("tanker",TANKER)
	terrain_mat.set_shader_parameter("trailer",TRAILER)
	terrain_mat.set_shader_parameter("packed_soil",_find_tex("brown_mud_dry","albedo"))

	var mi := MeshInstance3D.new()
	mi.name = "TerrainMesh"
	mi.layers = 1 << 16 # Only terrain receives tread impressions.
	mi.mesh = mesh
	mi.material_override = terrain_mat
	add_child(mi)
	mi.create_trimesh_collision()
	_ground_shadows(mi,verts,norms,patches)
	# Reuse the exact triangles, including the open shaft. A small recess
	# keeps patches of grass and the waterline above the occluder.
	var ridge:=OccluderInstance3D.new()
	var bed:=ArrayOccluder3D.new()
	bed.set_arrays(verts,indices)
	ridge.occluder=bed
	ridge.position.y=-.226
	mi.add_child(ridge)

func _build_distant_mountains() -> void:
	var mi := MeshInstance3D.new()
	mi.name = "DistantMountains"
	mi.mesh = preload("res://scripts/far_range.gd").build(self)
	mi.material_override = distant
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(mi)

func _build_water() -> void:
	water = WaterSurface.new()
	water.name = "Water"
	add_child(water)
	water.setup(water_y,env_node.environment,ground_vertices,GRID+1,terrain_mat)

# =====================================================================
#  拉多镇（真实废土工业细节升级 + 30fps UAL 骨骼动画 NPC！）
# =====================================================================
func _build_lado_town() -> void:
	var town := Node3D.new()
	town.name = "LadoTown"
	add_child(town)

	# Entrances face the square. The local +Z axis points from the counter to the street.
	var center: Vector2 = GameData.POI.lado.pos
	var buildings := [
		["inn", "拉多旅馆", -23, -13, 1.08,4.5],
		["shop_item", "荒野道具店", -8, -21, 0.05,4.0],
		["shop_wpn", "武器枪械店", 9, -21, -0.14,4.0],
		["shop_tank", "战车装备店", 24, -9, -1.21,4.5],
		["bounty", "赏金猎人公会", -22, 13, 2.13,5.0],
		["garage", "红狼维修车库", 22, 15, -2.17,6.0],
	]
	var square := Vector3(center.x,GameData.POI.lado.height,center.y)
	_place_structure(town,"utilities",square,0)
	_place_structure(town,"streets",square,0)
	_place_structure(town,"ore_yard",square,0,false)
	_place_structure(town,"ore_wagons",square,0.)
	var monument:=_place_structure(town,"lamp_bearer",Vector3(-176.52,square.y,90.73),2.331)
	_porch(monument.to_global(Vector3(.397,2.195,.606)),2.82)
	street_lights.back().light_color=Color("#ffac56")
	street_lights.back().omni_range=5.1
	street_lights.back().shadow_enabled=false
	_porch(monument.to_global(Vector3(.56,.69,.926)),.33)
	street_lights.back().omni_range=1.64
	street_lights.back().shadow_enabled=false
	mine=Mine.new()
	town.add_child(mine)
	mine.build(self)
	_build_shops(town,GameData.POI.lado,buildings)

	cinema=Cinema.new()
	town.add_child(cinema)
	cinema.build(self)
	_build_bakery(town)

	var prop_layout := [
		["street_lamp_01",center+Vector2(-4.294,-11.902),-.399,1.27],
		["street_lamp_01",center+Vector2(13.45,6.048),-2.6,1.43],
		["street_lamp_01",center+Vector2(6.264,18.953),2.376,1.33],
		["old_military_compressor",center+Vector2(-4.337,22.63),1.793,1.1],
		["portable_welding_cart",center+Vector2(-5.486,17.207),.836,1.14],
		["metal_tool_chest",center+Vector2(3.785,20.911),-2.774,1.0],
		["old_military_crate", center + Vector2(15.5, -14.5), 0.3, 1.1],
		["old_military_crate", center + Vector2(-12.4, 15.4), -0.5, 1.1],
		["old_military_crate", center + Vector2(4.852, -13.946), -.173, 1.08],
		["ammo_box", center + Vector2(14.5, -13.5), 0.7, 1.25],
		["ammo_box", center + Vector2(-11.9, 17.0), 0.2, 1.25],
		["metal_jerrycan", center + Vector2(25.1, 6.82), 1.2, 1.2],
		["covered_car", center + Vector2(-31.388, 6.176), 1.398, 1.0],
		["concrete_road_barrier", center + Vector2(-9.5, 29.0), 0.15, 1.15],
		["concrete_road_barrier", center + Vector2(9.5, 29.0), -0.12, 1.15],
	]
	for p in prop_layout:
		var pos2: Vector2 = p[1]
		_spawn_model_grounded(p[0], pos2.x, pos2.y, p[2], p[3], town, -0.04, true)

func _build_bakery(town:Node3D)->void:
	bakery=_place_structure(town,"bakehouse",Vector3(OVENS.x,GameData.POI.lado.height,OVENS.y),OVEN_FACING)
	_furniture(bakery,[
		["wicker_basket_02",1.388,1.198,-.174,.526,.979],
		["brass_pan_01",-3.619,1.297,-.628,.572,.054],
		["wooden_ladder_02",-6.517,-2.408,-.12,2.733],
		["painted_wooden_chair_01",-.338,2.575,-.131,1.,4.133],
		["painted_wooden_chair_01",1.112,.265,PI-.074,1.058,4.133],
		["painted_wooden_chair_01",1.954,1.558,1.517,1.021,4.133],
		["painted_wooden_chair_01",-4.149,1.831,PI+.044,1.023,4.133],
		["vintage_electric_kettle",-1.932,-2.387,-.211,.346,5.138],
		["brass_pan_01",-1.007,-2.591,.353,.594,5.138],
		["wooden_bowl_02",.068,1.748,.721,.326,4.955],
		["food_lime_01",.071,1.764,-.661,.081,4.999],
		["food_apple_01",.153,1.721,-.568,.097,5.073],
		["food_pears_asian_01",-.02,1.721,.071,.106,5.073],
		["food_pomegranate_01",.056,1.797,.411,.097,5.131],
		["wooden_crate_01",-6.579,-1.527,.014,1.056,.054],
		["wicker_basket_02",3.752,-2.971,-.584,.669,.054]])
	var breakfast:=Node3D.new()
	breakfast.name="Bread"
	bakery.add_child(breakfast)
	_furniture(breakfast,[
		["croissant",.316,1.318,-.324,.227,.985],
		["croissant",.653,1.194,.726,.238,.985],
		["croissant",.593,1.552,-.163,.196,.985],
		["croissant",.968,1.421,-.297,.246,.985]])
	breakfast.visible=not GameData.flags.get("bread",false)
	interactables.append({"pos":bakery.to_global(Vector3(.619,.0,1.909)),"radius":1.728,
		"on_foot":true,"action":"bakery","label":"尝尝刚出炉的面包","bread":breakfast,
		"entrance":bakery.to_global(Vector3(-1.741,0,6.941))})
	_room_lamps(bakery,[Vector3(-3.675,2.679,1.246),Vector3(2.459,2.697,1.238),
		Vector3(-5.162,6.174,0),Vector3(.694,6.174,1.265),Vector3(6.167,6.727,-1.719)],Color("#ffdfa7"))
	_porch(bakery.to_global(Vector3(-1.673,2.661,6.179)),5.274)
	_porch(bakery.to_global(Vector3(5.826,2.761,5.681)),3.513)

func _build_bobu() -> void:
	var town := Node3D.new()
	town.name = "Bobu"
	add_child(town)
	var pump := _place_structure(town,"pump",Vector3(GameData.POI.bobu.pos.x-15.71,GameData.POI.bobu.height,GameData.POI.bobu.pos.y-.337),.613)
	springs=BobuWater.new()
	town.add_child(springs)
	springs.build(self,pump)
	windmill = _place_structure(pump,"rotor",Vector3(0,11.272,1.519),0,false)
	_place_structure(town,"courtyard",Vector3(GameData.POI.bobu.pos.x,GameData.POI.bobu.height,GameData.POI.bobu.pos.y),0)
	_build_shops(town,GameData.POI.bobu,[
		["exchange","波布商会",4.363,-19.34,-0.19,5.0],
		["clinic","流沙诊所",0,19,2.91,4.0],
		["depot","东线补给站",19.579,1.172,-PI*.5,6.0],
		["souk","香料行",-23.92,-15.63,.691,2.209],
	])
	wash_house=WashHouse.new()
	town.get_node("depot").add_child(wash_house)
	wash_house.build(self)
	var exchange:=town.get_node("exchange") as Node3D
	_place_structure(exchange,"counting_room",Vector3.ZERO,.0)
	_room_lamps(exchange,[Vector3(-5.866,6.738,.078),Vector3(-1.231,6.761,2.961),
			Vector3(2.102,7.082,.521)],Color("#ffddae"))
	var clinic:=town.get_node("clinic") as Node3D
	_place_structure(clinic,"recovery_room",Vector3.ZERO,.0)
	ward_fan=_place_structure(clinic,"ward_fan",Vector3(1.624,6.514,1.174),.0,false)
	var wagon:=_place_structure(clinic,"ambulance",Vector3(8.143,0,6.081),.436)
	var tin:=_place_structure(wagon,"pharmacy_tin",Vector3(.0,1.851,.207),-.153,false)
	tin.visible=not GameData.flags.has("pharmacy")
	interactables.append({"action":"pharmacy","label":"取走急救药箱","pos":wagon.to_global(Vector3(.0,.837,.347)),
		"on_foot":true,"radius":1.619,"tin":tin})
	_room_lamps(wagon,[Vector3(.0,2.637,1.266)],Color("#fff5da"))
	var center: Vector2 = GameData.POI.bobu.pos
	for prop in [["covered_car",-26.76,-1.042,-0.83,1.0],["Barrel_01",-17.28,4.27,0.12,1.12],
			["old_military_crate",-19.73,5.065,-0.27,1.18],["propane_tank",10,12,0.23,1.11],
			["portable_generator",9,13,-1.03,1.3],["metal_jerrycan",10,13,0.73,0.63],
			["street_lamp_01",-4.636,6.821,-.884,1.34],["concrete_road_barrier",-18,-6,0.49,1.0],["old_military_crate",-21.526,14.684,1.28,1.3]]:
		_spawn_model_grounded(prop[0],center.x+prop[1],center.y+prop[2],prop[3],prop[4],town,-0.025,true)

func _build_shops(town: Node3D, origin: Dictionary, buildings: Array) -> void:
	for b in buildings:
		var pos := Vector3(origin.pos.x+b[2],origin.height,origin.pos.y+b[3])
		var shop := _place_structure(town,b[0],pos,b[4])
		if shop.name=="inn":
			_place_structure(shop,"portage",Vector3.ZERO,0.)
			var garden:=_place_structure(shop,"allotment",Vector3.ZERO,0.)
			var vines:=garden.get_child(0) as MeshInstance3D
			vines.visibility_range_end=84.
			vines.lod_bias=2.9
			for x in [-2.615,2.615]:
				_porch(shop.to_global(Vector3(x,2.541,6.99)),2.46)
				street_lights.back().omni_range=5.91
		if shop.name=="shop_tank":
			_place_structure(shop,"pouring_hall",Vector3.ZERO,.0)
			foundry=Foundry.new()
			shop.add_child(foundry)
			foundry.build(self)
		if shop.name=="bounty":
			tower=Clocktower.new()
			shop.add_child(tower)
			tower.build(self)
		if shop.name=="garage":
			garage=Garage.new()
			shop.add_child(garage)
			garage.build(self)
			var apron := StaticBody3D.new()
			shop.add_child(apron)
			var ramp := _add_box(apron,Vector3(6.65,0.12,2.36),Vector3(0,-0.043,7.18),_finishes["slab"])
			ramp.rotation.x = 0.031
			ramp.create_trimesh_collision()
		_furnish(shop)
		var lamp_height:=3.18 if b[0] in ["garage","depot","bounty"] else 2.342
		var warm:bool=b[0] not in ["clinic","garage","shop_tank"]
		_porch(shop.to_global(Vector3(0,lamp_height,b[5]+1.08)),4.275 if warm else 5.31,warm)
		var service := Vector3(0,0,0.72)
		interactables.append({"pos":shop.to_global(service),"action":b[0],"label":b[1],
			"on_foot":b[0] not in ["garage","depot"],"radius":4.8 if b[0] in ["garage","depot"] else 3.15,"building":shop,"door":b[5]})

# Keep one broadphase body per building. Each imported shape keeps its
# surface even if a moving deck takes ownership of it after construction.
func _structure_body(structure:Node3D,solid:bool)->StaticBody3D:
	var body:StaticBody3D=null
	for group in structure.get_children():
		if not group is StaticBody3D:continue
		if not solid:
			group.free()
			continue
		for shape in group.get_children():
			if group.name!="zz_solid":shape.set_meta("surface",StringName(group.name.trim_prefix("zz_")))
			if body:
				shape.owner=null
				shape.reparent(body,false)
		if body:group.free()
		else:
			body=group
			body.name="zz_solid"
	return body

func contact_material(hit:Dictionary)->StringName:
	if hit.is_empty():return &"earth"
	var body:=hit.get("collider") as CollisionObject3D
	if not body:return &"steel"
	if body.collision_layer&(2|Courier.LAYER):return &"steel"
	var owner_id:=body.shape_find_owner(hit.shape)
	var shape:=body.shape_owner_get_owner(owner_id) as CollisionShape3D
	if shape and shape.has_meta("surface"):return shape.get_meta("surface")
	var ground:=body.get_parent() as MeshInstance3D
	if not ground or not ground.layers&(1<<16):return &"stone"
	var p:Vector3=hit.position
	var at:=Vector2(p.x,p.z)
	if p.y<water_y+.051:return &"water"
	if at.distance_to(GameData.POI.lado.pos)<16. or at.distance_to(GameData.POI.bobu.pos)<22. or _city_pad(p.x,p.z)<0. or _fort_pad(p.x,p.z)<-3.:return &"stone"
	var rd:=road_distance(p.x,p.z)
	var blend:=splat_at(p.x,p.z,p.y,1.-hit.normal.y,rd)
	if blend.a>.614 or rd<3.14 and blend.b<.61:return &"stone"
	return &"sand" if blend.b>.533 else &"earth"

# Run once after the room contents, moving decks and sightlines have been set
# up. Each depth mesh follows the final pivot, layer and range of its owner.
func finish_shadows(clothing:Array[ShaderMaterial])->void:
	var workers:=[]
	for person in get_tree().get_nodes_in_group("Residents"):
		if not is_ancestor_of(person):continue
		for part:MeshInstance3D in person.find_children("*","MeshInstance3D",true,false):
			if part.get_blend_shape_count()>0:workers.append(part)
	_garments=CharAnimator.dress(workers)
	_garments.append_array(clothing)
	var cover:=ImageTexture.create_from_image(rain_cover)
	var projection:=Vector3(AirEffects.WIND.x,AirEffects.WIND.y,GameData.WORLD_SIZE)
	rain_cover=null
	var surfaces:=_finishes.values()
	surfaces.append(terrain_mat)
	surfaces.append(air.rain.draw_pass_1.material)
	surfaces.append(air.dust.draw_pass_1.material)
	surfaces.append_array(_garments)
	for garment in _garments:
		garment.set_shader_parameter("weather",terrain_mat.get_shader_parameter("wetness"))
	for mat in surfaces:
		if mat is ShaderMaterial and mat.shader in [preload("res://shaders/airborne.gdshader"),
				preload("res://shaders/cutbank.gdshader"),preload("res://shaders/pressure_hull.gdshader"),
				preload("res://shaders/aged_surface.gdshader"),
				preload("res://shaders/terrain.gdshader"),preload("res://shaders/window.gdshader"),
				preload("res://shaders/wall_paint.gdshader"),preload("res://shaders/wet_cloth.gdshader"),
				preload("res://shaders/hunter.gdshader")]:
			mat.set_shader_parameter("roof_depth",cover)
			mat.set_shader_parameter("rain_path",projection)
	for shell:MeshInstance3D in find_children("*","MeshInstance3D",true,false):
		if shell.has_meta("caster"):_add_caster(shell,shell.get_meta("caster"))

func _add_caster(shell:MeshInstance3D,depth:Mesh)->void:
	var shadow:=MeshInstance3D.new()
	shadow.name="Caster"
	shadow.mesh=depth
	shadow.layers=shell.layers
	shadow.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
	shadow.visibility_range_end=shell.visibility_range_end
	shadow.visibility_range_end_margin=shell.visibility_range_end_margin
	shell.add_child(shadow)
	shell.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF

func _place_structure(parent: Node3D, kind: String, pos: Vector3, yaw: float, solid := true) -> Node3D:
	var scene: PackedScene = load("res://assets/lado/%s.glb"%kind)
	var structure := scene.instantiate() as Node3D
	structure.name = kind
	structure.position = pos
	structure.rotation.y = yaw
	var body:=_structure_body(structure,solid)
	parent.add_child(structure)
	var shell := structure.get_child(0) as MeshInstance3D
	var span:=shell.get_aabb().get_longest_axis_size()
	if span<5.:
		shell.visibility_range_end=59.+span*44.
		shell.visibility_range_end_margin=8.
	# Never rebuild the world's occlusion hierarchy for a moving lift,
	# moored boat or model on the cinema set.
	var fixed:=not parent is AnimatableBody3D and kind not in ["cage","cage_gate"]
	if solid and fixed and structure.has_meta("walls"):
		var blocker:=OccluderInstance3D.new()
		var geometry:Array=structure.get_meta("walls")
		var walls:=ArrayOccluder3D.new()
		walls.set_arrays(geometry[0],geometry[1])
		blocker.occluder=walls
		shell.add_child(blocker)
	if solid:shell.layers|=1<<12 # Surface available for impact marks.
	for i in shell.mesh.get_surface_count():
		shell.set_surface_override_material(i,_finish(shell.mesh.surface_get_material(i)))
	# Eroded rocks keep their surface mesh. Buildings ship with bevel-free
	# collision, so neither the player nor the camera catches on trim.
	if solid and not body:
		shell.create_trimesh_collision()
	elif solid and body:
		water.trace_waterline(shell,body)
		var cut:=structure.global_position.y+1.077
		if wall_plan and (shell.global_transform*shell.get_aabb()).end.y>=cut:
			if Mine.on_level(structure.global_position):
				Section.draw(mine_plan,body,cut,Mine.PLAN_CENTER,Mine.PLAN_SIZE)
			else:
				# Moving vehicles and lift cages must not leave a dry patch on
				# the ground after moving away from the boarding point.
				Section.draw(wall_plan,body,cut,Vector2.ZERO,GameData.WORLD_SIZE,
					rain_cover if fixed else null,AirEffects.WIND)
	return structure

# The mesh and all imported collision groups share the same local origin.
# Keep their physics transform in sync for cabins, gates and passengers.
func moving_structure(parent:Node3D,kind:String,at:Vector3,yaw:=.0)->AnimatableBody3D:
	var car:=AnimatableBody3D.new()
	car.sync_to_physics=false
	parent.add_child(car)
	car.position=at
	car.rotation.y=yaw
	var shell:=_place_structure(car,kind,Vector3.ZERO,.0)
	var body:=shell.get_node("zz_solid") as StaticBody3D
	for shape in body.get_children():shape.reparent(car,false)
	body.free()
	return car

func recovery_bay()->Vector3:
	# The ore wagons occupy the old tow yard. Leave a full walking lane
	# by each track. A bike or a passer-by can occupy the usual bay.
	var square:Vector2=GameData.POI.lado.pos
	var query:=PhysicsShapeQueryParameters3D.new()
	query.shape=BoxShape3D.new()
	query.shape.size=Vector3(6.88,4.12,6.45)
	query.collision_mask=1|8|16|Courier.LAYER|StreetLife.NEIGHBOURS
	var space:=get_world_3d().direct_space_state
	for offset in [12.,4.,-4.,-12.]:
		var at:=Vector3(square.x,GameData.POI.lado.height,square.y+offset)
		query.transform=Transform3D(Basis.IDENTITY,at+Vector3.UP*2.146)
		if space.intersect_shape(query,1).is_empty():return at
	return Vector3(GameData.START.x,height_at(GameData.START.x,GameData.START.y),GameData.START.y)

func occupied_lift():
	if mine.riding:return mine
	if ropeway.riding:return ropeway
	if city.garden.riding:return city.garden
	return null

func assign_finish(part:Node3D,key:String,mat:Material)->void:
	var mesh:=part.get_child(0) as MeshInstance3D
	for i in mesh.mesh.get_surface_count():
		if mesh.mesh.surface_get_material(i).resource_name==key:
			mesh.set_surface_override_material(i,mat)
			return
	push_error("Missing "+key+" on "+part.name)

func _finish(original:StandardMaterial3D)->Material:
	var key:=original.resource_name
	if not _finishes.has(key):
		_finishes[key]=_aged_surface(key,original.albedo_color)
	return _finishes[key]

func _aged_surface(key: String,tint: Color) -> Material:
	if key=="seedbed":return terrain_mat
	if key=="pressure":
		var shell:=ShaderMaterial.new()
		shell.shader=preload("res://shaders/pressure_hull.gdshader")
		_bind_pbr_layer(shell,"paint","rusty_metal_sheet")
		shell.set_shader_parameter("oxide",_find_tex("rust_coarse_01","albedo"))
		shell.set_shader_parameter("pit",_find_tex("rust_coarse_01","roughness"))
		shell.set_shader_parameter("datum",water_y)
		return shell
	if key=="basalt":
		var stone:=ShaderMaterial.new()
		stone.shader=preload("res://shaders/basalt.gdshader")
		_bind_pbr_layer(stone,"stone","dark_rock")
		_bind_pbr_layer(stone,"lichen","lichen_rock")
		stone.set_shader_parameter("datum",water_y)
		return stone
	if key=="cats_eye":
		var lens:=ShaderMaterial.new()
		lens.shader=preload("res://shaders/cats_eye.gdshader")
		return lens
	if key=="mural":
		var paste:=ShaderMaterial.new()
		paste.shader=preload("res://shaders/wall_paint.gdshader")
		paste.set_shader_parameter("print_atlas",_load_tex("res://assets/print/print.png"))
		paste.set_shader_parameter("brick",_find_tex("red_brick_plaster_patch_02","albedo"))
		paste.set_shader_parameter("relief",_find_tex("red_brick_plaster_patch_02","normal"))
		paste.set_shader_parameter("worn",_find_tex("rust_coarse_01","roughness"))
		return paste
	# Material, metres per repeat, exposed metal, weathering.
	var stock := {
		"chipped":["chipped_concrete",3.6,0.0,0.14],
		"cement":["concrete_panels",5.3,0.0,0.115],
		"spall":["concrete_debris",3.0,0.0,0.089],
		"asphalt":["road_damaged",5.2,0.0,0.024],
		"frame":["rusty_metal_sheet",2.6,0.52,0.128],
		"rust":["rusty_metal_sheet",2.1,0.44,0.147],
		"marine":["rusty_painted_metal",3.99,0.41,0.183],
		"coping":["green_metal_rust",2.271,.467,.094],
		"salvage":["rusty_metal_sheet",2.741,.447,.227],
		"milk":["peeling_painted_wall",3.4,0.16,0.096],
		"bone":["rusty_painted_metal",3.417,.331,.082],
		"oxide":["rusty_painted_metal",2.8,0.38,0.099],
		"oxidized":["rusty_painted_metal",4.8,.35,.21],
		"hazard":["rusty_painted_metal",2.46,0.26,0.079],
		"teal":["green_metal_rust",2.5,0.53,0.108],
		"rebar":["rust_coarse_01",2.4,0.52,0.093],
		"slab":["concrete_floor_damaged_01",3.4,0.,0.047],
		"plaster":["peeling_painted_wall",3.2,0.,0.034],
		"brick":["red_brick_plaster_patch_02",3.7,0.,0.05],
		"timber":["weathered_planks",2.15,0.,0.053],
		"plank":["wood_plank_wall",2.33,0.,.05],
		"brass":["rust_coarse_01",.94,.652,.083],
		"wine":["leather_red_02",.89,.0,.021],
		"ink":["rust_coarse_01",.946,.36,.052],
		"zinc":["brushed_concrete",.93,.61,.029],
		"blue":["blue_plaster_weathered",2.1,0.22,0.089],
		"jade":["green_metal_rust",2.44,0.28,0.11],
		"sand":["beige_wall_001",2.08,0.0,0.062],
		"potting":["leaf_scattered_gravel",1.269,0.0,0.047],
		"clay":["painted_plaster_wall",2.89,0.0,0.114],
		"palm":["palm_tree_bark",1.263,0.,.045],
		"chalk":["whitewashed_brick",2.584,.0,.057],
		"mosaic":["old_mosaic_floor",1.785,.0,.086],
		"paving":["brick_pavement_03",2.767,.0,.097],
		"hearth":["worn_brick_floor",1.573,.0,.094],
	}
	if key=="bronze":
		var casting:=ShaderMaterial.new()
		casting.shader=preload("res://shaders/bronze.gdshader")
		casting.set_shader_parameter("casting",_find_tex("rust_coarse_01","roughness"))
		casting.set_shader_parameter("surface",_find_tex("rust_coarse_01","normal"))
		return casting
	if key in ["berry","citron","stalk"]:
		var fruit:=StandardMaterial3D.new()
		fruit.vertex_color_use_as_albedo=true
		fruit.albedo_color=tint
		fruit.backlight_enabled=true
		fruit.backlight=tint*.549
		fruit.roughness=.463 if key!="stalk" else .757
		return fruit
	if key in ["chard","savoy","vine"]:
		var crops:=ShaderMaterial.new()
		crops.shader=preload("res://shaders/garden.gdshader")
		crops.set_shader_parameter("tint",tint)
		crops.set_shader_parameter("edible",key!="vine")
		vegetation.append(crops)
		return crops
	if key in ["pinna","frond","husk"]:
		var leaves:=ShaderMaterial.new()
		leaves.shader=preload("res://shaders/pinna.gdshader")
		leaves.set_shader_parameter("tint",tint)
		vegetation.append(leaves)
		return leaves
	if key in ["print","wrapper","weave","edition","warrant"]:
		var ink:=StandardMaterial3D.new()
		if key=="warrant":
			ink.albedo_texture=_load_tex("res://assets/guide/mane.jpg")
		elif key!="edition":
			ink.albedo_texture=_load_tex("res://assets/print/%s.png"%key)
		ink.albedo_color=tint
		ink.vertex_color_use_as_albedo=true
		ink.texture_filter=BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
		ink.roughness=.892 if key!="wrapper" else .579
		if key=="weave":
			ink.rim_enabled=true
			ink.rim=.219
			ink.rim_tint=.826
		ink.cull_mode=BaseMaterial3D.CULL_DISABLED
		return ink
	if key in ["sandstone","shale","marl"]:
		var natural:=ShaderMaterial.new()
		natural.shader=preload("res://shaders/sandstone.gdshader")
		natural.set_shader_parameter("slate",key=="shale")
		natural.set_shader_parameter("folds",key=="marl")
		var rock:="aerial_rocks_02" if key=="shale" else "cliff_side"
		natural.set_shader_parameter("wall",_find_tex(rock,"albedo"))
		natural.set_shader_parameter("fissures",_find_tex(rock,"normal"))
		natural.set_shader_parameter("roughness_map",_find_tex(rock,"roughness"))
		natural.set_shader_parameter("sand",_find_tex("aerial_rocks_02" if key=="shale" else "red_sand","albedo"))
		return natural
	if key in ["glass","glasslit","pane"]:
		var glass:=ShaderMaterial.new()
		glass.shader=preload("res://shaders/window.gdshader")
		glass.set_shader_parameter("open_view",key=="pane")
		glass.set_shader_parameter("lamp",.034 if key=="glasslit" else 0.)
		glass.set_shader_parameter("panorama",_hdri_day)
		glass.set_shader_parameter("sunset",_hdri_sunset)
		glass.set_shader_parameter("grime",_find_tex("rust_coarse_01","roughness"))
		return glass
	if key=="redlight":
		var light := StandardMaterial3D.new()
		light.emission_enabled = true
		light.emission = Color("#ff2107")
		light.emission_energy_multiplier = 3.4
		return light
	if key in ["fieldstone","pale_stone","dark_stone"]:
		stock[key]=["rock_ground_02",1.873,0.,.067]
	if not stock.has(key):
		return _building_material(key,tint)
	var spec: Array = stock[key]
	var mat := ShaderMaterial.new()
	mat.shader = preload("res://shaders/aged_surface.gdshader")
	mat.set_shader_parameter("finish",_find_tex(spec[0],"albedo"))
	mat.set_shader_parameter("bumps",_find_tex(spec[0],"normal"))
	mat.set_shader_parameter("gloss",_find_tex(spec[0],"roughness"))
	mat.set_shader_parameter("grain",_find_tex("rust_coarse_01","roughness"))
	mat.set_shader_parameter("worn",_find_tex("rust_coarse_01" if spec[2]>0 else "chipped_concrete","albedo"))
	mat.set_shader_parameter("scale",1.0/spec[1])
	mat.set_shader_parameter("metal",spec[2])
	mat.set_shader_parameter("age",spec[3])
	mat.set_shader_parameter("tint",tint.lightened(0.41 if key=="timber" else (0.18 if spec[2]>0 else 0.32)))
	return mat

func _build_relics() -> void:
	var relics := Node3D.new()
	relics.name = "OldWorld"
	add_child(relics)
	_harbour(relics)
	_place_structure(relics,"coaster",Vector3(-291.4,water_y,-13.0),1.235)
	_place_structure(relics,"causeway",Vector3(-152,water_y,-86),0.252)
	north=NorthShore.new()
	north.name="NorthShore"
	relics.add_child(north)
	north.build(self)
	terminal=EastStation.new()
	terminal.name="Station"
	relics.add_child(terminal)
	terminal.build(self)
	_place_structure(relics,"dragline",Vector3(263.47,1.34,-38.782),1.816)
	_place_structure(relics,"ironstone",Vector3(188.76,6.741,-12.16),2.88)
	_place_structure(relics,"blasting_scar",Vector3(155.824,11.338,-88.91),1.798)
	_place_structure(relics,"deep_wall",Vector3(293.1,2.1,-93.9),-1.498)
	_place_structure(relics,"wind_gate",Vector3(130.48,6.29,143.),-.5693)
	_place_structure(relics,"salt_table",Vector3(184.62,4.994,170.1),.45)
	_place_structure(relics,"split_reef",Vector3(95.4,5.263,238.),-.67)
	_place_structure(relics,"watchers",Vector3(43.79,5.81,148.478),-1.16)
	flight=Airlift.new()
	relics.add_child(flight)
	flight.build(self)
	_place_structure(relics,"thrust",CRASH,.0)
	_place_structure(relics,"folds",CRASH,.0)
	Landforms.expose(self,relics)
	_place_structure(relics,"dry_tanker",Vector3(TANKER.x,SALT_HEIGHT,TANKER.y),2.973)
	_place_structure(relics,"gun_trailer",Vector3(TRAILER.x,SALT_HEIGHT,TRAILER.y),-.817)

func _harbour(parent: Node3D) -> void:
	var pier := _place_structure(parent,"quay",Vector3(-256.2,water_y,34.2),0.0)
	var part := _place_structure(pier,"impeller",Vector3(-23.899,2.303,-1.498),0.0,false)
	if GameData.flags.has("pump"):
		part.hide()
	interactables.append({"action":"impeller","label":"拾取铜叶轮","pos":part.global_position,
		"radius":2.92,"part":part,"on_foot":true})
	for debris in [["dead_tree_trunk",-263.06,20.716,-.24,1.478,-.047],
			["dead_tree_trunk_02",-265.14,48.088,.74,1.143,-.011],
			["dead_tree_trunk",-270.12,5.12,1.163,1.06,-.067],
			["Barrel_01",-259.38,30.56,.23,1.056,-.164],
			["old_military_crate",-259.21,37.912,.196,1.016,-.041],
			["covered_car",-245.217,27.342,-1.59,1.076,-.044],
			["metal_jerrycan",-251.653,30.674,.461,1.01,-.021],
			["concrete_road_barrier",-251.796,38.494,-.308,1.218,-.031]]:
		_spawn_model_grounded(debris[0],debris[1],debris[2],debris[3],debris[4],parent,debris[5],debris[0] in ["covered_car","concrete_road_barrier"])

# Follow the load-bearing surface on docks, culverts and raised garage
# floors. The terrain underneath may be many metres below the suspension.
func support_height(point:Vector3)->float:
	var ray:=PhysicsRayQueryParameters3D.create(point+Vector3.UP*.737,point-Vector3.UP*1.03,1)
	var hit:=get_world_3d().direct_space_state.intersect_ray(ray)
	if hit and hit.normal.y>.59:return hit.position.y
	return height_at(point.x,point.z)

# Preserve tangential control along a cliff or the westward current.
# Correct only a component leading out of bounds. An actor pushed beyond
# the perimeter by a moving body must always be able to return.
static func shore_motion(at:Vector3,motion:Vector3)->Vector3:
	for axis in [0,2]:
		if motion[axis]*at[axis]>.0:
			var room:=maxf(.0,GameData.TRAVEL_LIMIT-absf(at[axis]))
			motion[axis]=signf(motion[axis])*minf(absf(motion[axis]),room*2.18)
	return motion

# Project a stopping distance along the actual velocity. Refine only the
# first wet interval. The pier and bridge tests below still take precedence
# over the underwater terrain. No physics sweep is needed on a dry road.
func safe_speed(at:Vector3,direction:Vector3,requested:float,brake:float,dt:float)->float:
	if requested<=.0:return .0
	var ahead:=requested*dt
	var room:=ahead+requested*requested/(2.*brake)+.464
	var distance:=.0
	var start_height:=height_at(at.x,at.z)
	var retreat:=start_height<water_y-.1 and not dry_footing(at)
	while distance<room:
		var far_end:=minf(room,distance+1.438)
		var sample:=at+direction*far_end
		var edge:=maxf(absf(sample.x),absf(sample.z))>GameData.TRAVEL_LIMIT
		if edge and maxf(absf(sample.x),absf(sample.z))<maxf(absf(at.x),absf(at.z)):edge=false
		if edge or not dry_footing(sample):
			if retreat and not edge and height_at(sample.x,sample.z)>start_height:
				return minf(requested,2.4)
			for j in 6:
				var middle:=(distance+far_end)*.5
				var spot:=at+direction*middle
				if maxf(absf(spot.x),absf(spot.z))>GameData.TRAVEL_LIMIT or not dry_footing(spot):
					far_end=middle
				else:distance=middle
			return minf(requested,stopping_speed(distance-.357,brake,dt))
		distance=far_end
	return requested

# Include the current semi-implicit movement in the stopping distance.
static func stopping_speed(span:float,brake:float,dt:float)->float:
	var increment:=brake*dt
	return sqrt(increment*increment+2.*brake*maxf(.0,span))-increment

func dry_footing(pos: Vector3) -> bool:
	# Check real supporting geometry over water. A pier may be well above the
	# terrain under it. Ignore overhangs, vertical pilings and the player capsule.
	if height_at(pos.x,pos.z) >= water_y-.1:
		return true
	if _above_deck(pos):return true
	# An expansion joint can be narrower than a sole. Only bridge the gap if
	# there is usable decking on BOTH sides, never at the end of the pier.
	for across in [Vector3.RIGHT*.112,Vector3.BACK*.112]:
		if _above_deck(pos+across) and _above_deck(pos-across):return true
	return false

func _above_deck(pos:Vector3)->bool:
	var query:=PhysicsRayQueryParameters3D.create(pos+Vector3.UP*.291,pos-Vector3.UP*.529,1)
	var hit:=get_world_3d().direct_space_state.intersect_ray(query)
	return not hit.is_empty() and hit.position.y>=water_y and hit.normal.y>.68

func _building_material(key: String, tint: Color) -> StandardMaterial3D:
	var finishes := {"brick":"worn_brick_wall","slate":"stone_brick_wall_001",
		"plaster":"painted_plaster_wall","tile":"worn_tile_floor","boards":"wood_floor_worn",
		"roof":"rusty_corrugated_iron","iron":"rust_coarse_01","plank":"wood_plank_wall",
		"timber":"wood_plank_wall","slab":"brushed_concrete"}
	var metal := key in ["zinc","iron","roof","ink","brass"]
	var sc := 0.29 if key in ["brick","slate","plank","tile","boards"] else 0.49
	var mat := _make_pbr_mat(finishes.get(key,"brushed_concrete"),tint,0.85,0.46 if metal else 0.0,Vector3.ONE*sc)
	mat.vertex_color_use_as_albedo = true
	mat.normal_scale = 0.37 if key in ["plank","timber","boards"] else 0.77
	if key in ["cloth","quilt","canvas","curtain","hessian","drab","burlap"]:
		mat.albedo_texture=load("res://assets/people/residents/atlas/linen.jpg")
		mat.albedo_color=tint.lightened(.119)
		mat.uv1_scale=Vector3.ONE*2.23
		mat.normal_scale=.184
		mat.roughness=1.
		mat.roughness_texture=null
		mat.rim_enabled=true
		mat.rim=.219
		mat.rim_tint=.74
	mat.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
	if key == "light":
		mat.emission_enabled = true
		mat.emission = Color("#ffda96")
		mat.emission_energy_multiplier = 4
	return mat

func _furnish(shop: Node3D) -> void:
	var fixtures := []
	var bulbs := []
	match String(shop.name):
		"souk":
			fixtures=[["old_military_crate",-3.847,1.487,.17,1.345,.101],
				["painted_wooden_chair_01",1.91,-1.142,-.151,.969,.103],
				["wooden_bowl_02",.653,-.517,.26,.206,4.939],
				["wicker_basket_02",.813,-2.826,.782,.693,4.44],
				["wooden_crate_01",-5.286,-2.854,.101,.692,7.583]]
			bulbs=[Vector3(-3.961,2.814,-.216),Vector3(.351,2.677,-.137),Vector3(4.16,2.82,1.19),
				Vector3(-2.03,6.178,-1.877),Vector3(1.105,6.296,-.317)]
		"kitchen":
			fixtures=[["metal_tool_chest",14.247,4.692,.154,1.392],["portable_welding_cart",12.193,4.928,.67,1.641],
					["old_military_crate",7.417,.56,.37,1.316],["metal_jerrycan",7.164,1.667,.814,.631],
					["vintage_radio_transceiver",-2.771,-.677,.077,.854,1.269],["propane_tank",9.631,5.62,-.271,1.48],
					["painted_wooden_bench",-3.467,4.736,PI,2.253]]
			bulbs=[Vector3(1.716,2.679,-.526),Vector3(-5.147,2.763,.165),Vector3(5.716,2.557,1.814)]
		"exchange":
			fixtures = [["vintage_radio_transceiver",-2.21,-1.24,0.21,0.736,1.115],
				["ammo_box",2.22,-1.25,-0.13,0.92,1.115],["old_military_crate",-4.92,1.3,0.2,1.61],
				["metal_tool_chest",5.92,0.41,-1.57,1.42],["metal_stool_02",-2,0.17,0,0.76],
				["painted_wooden_bench",4.14,3.59,0.,2.17],["wicker_basket_02",-4.941,7.753,.21,.725]]
			bulbs = [Vector3(0,2.67,-2.1),Vector3(0,2.67,2.38)]
		"clinic":
			fixtures = [["metal_stool_02",-2.62,-1.06,0,0.66],
				["painted_wooden_chair_01",3.93,1.06,-1.3,1.0],
				["metal_toolbox",-1.19,-1.44,0.09,0.493,1.115]]
			bulbs = [Vector3(0,2.47,0.059),Vector3(-3.12,2.29,-1.93),Vector3(-6.27,2.715,1.718),Vector3(-7.962,5.881,1.081),Vector3(2.692,6.674,-1.531),Vector3(-.281,6.338,-1.23)]
		"depot":
			bulbs = [Vector3(-2.817,4.57,-2.34),Vector3(2.817,4.57,2.34)]
		"inn":
			fixtures = [["vintage_day_bed",4.381,-2.732,0.0,2.38,3.94],
				["painted_wooden_table",4.59,2.41,1.57,1.42,3.94],
				["painted_wooden_chair_01",3.62,2.39,1.72,1.04,3.94],
				["wooden_bookshelf_worn",-5.13,1.02,PI/2,2.21,3.94],
				["old_military_crate",-3.66,-3.54,.106,1.633,3.94],
				["vintage_day_bed",-4.12,-2.12,0,2.23],["vintage_day_bed",4.06,-2.65,0,2.23],
				["painted_wooden_bench",-3.71,5.41,0.,1.41],["painted_wooden_bench",3.62,5.34,0.,1.48],
				["painted_wooden_table",3.52,1.76,0,1.32],
				["painted_wooden_chair_01",4.57,1.55,-1.7,1.0],["painted_wooden_chair_01",2.61,2.17,1.74,1.0],
				["vintage_radio_transceiver",-1.28,-1.59,0,0.61,1.115]]
			bulbs = [Vector3(0,2.5,0.36),Vector3(-4.005,2.263,1.884),Vector3(-3.9,2.45,-2),Vector3(3.9,2.45,-2),Vector3(-3.47,5.94,0.12),Vector3(3.47,5.94,0.12)]
		"shop_item":
			_shelf(shop,"dry_goods",4.43,.72,-PI*.5,2.23)
			_produce(shop)
			for sign_x in [-1.,1.]:
				var roll:=_place_structure(shop,"apple_roll",Vector3(-2.731-.174*sign_x,5.098,2.743),PI,false)
				if sign_x>0.:roll.rotate_object_local(Vector3.BACK,PI/24.)
				mill_rolls.append(roll)
			fixtures = [["old_military_crate",-3.76,1.33,0.28,1.14],["bar_chair_round_01",2.54,-0.41,0.03,0.78],
				["wooden_crate_01",-4.092,2.58,.12,.877],
				["wicker_basket_02",-2.321,5.173,.06,.582],["metal_toolbox",2.5,-1.43,0.16,0.52,1.115],
				["painted_wooden_chair_01",3.279,.622,-1.78,1.024,3.878],
				["wooden_crate_01",-3.943,2.941,.112,.91,3.876],
				["wicker_basket_02",-1.694,2.511,-.743,.62,3.876]]
			for i in 7:
				fixtures.append(["food_apple_01",-2.927+.17*(i%3),2.516+.177*floori(i/3.),.517*i,.152,5.297])
			bulbs = [Vector3(-3.16,2.42,0.965),Vector3(2.5,2.42,-2.45),
				Vector3(-2.457,6.228,.928),Vector3(2.212,6.134,.349)]
		"shop_wpn":
			preload("res://scripts/weapon_rig.gd").stock_rack(shop)
			fixtures = [["ammo_box",-2.74,-0.8,0.13,0.62,1.115],["bench_vice_01",2.49,-0.83,0.1,0.54,1.115],
				["old_military_crate",-4.18,1.55,0.17,1.56],["ammo_box",-4.21,0.17,0,0.85],
				["metal_tool_chest",4.31,-1.854,-1.56,1.21],["metal_stool_02",2.4,0.32,0,0.8]]
			bulbs = [Vector3(-2.3,2.57,-1.62),Vector3(2.3,2.57,-1.62),Vector3(0,2.67,-1.52)]
		"shop_tank":
			fixtures = [["old_military_compressor",4.614,1.26,-1.52,1.96],
				["portable_generator",3.826,-0.62,0.1,1.34],["metal_toolbox",-3.61,-0.61,0,0.65,1.115],
				["metal_tool_chest",-4.62,-3.42,0,1.45],["old_tyre",2.35,-3.72,0,0.92,0.369],
				["old_tyre",4.0,-3.72,0,0.92,0.369],["ammo_box",3.28,-3.71,0,0.94,1.48],
				["power_box_01",-5.544,5.265,0,.624,1.164],["Barrel_01",-4.88,5.64,0.27,1.03],["metal_jerrycan",-3.93,5.46,-0.1,0.62]]
			bulbs = [Vector3(-3.42,2.59,-1),Vector3(3.42,2.59,-1),Vector3(1.52,2.692,.42)]
		"bounty":
			fixtures = [["painted_wooden_table",0,-1.94,0,2.15],["painted_wooden_chair_01",0,-3.09,0.23,1.07],
				["painted_wooden_chair_01",-1.59,-1.85,1.32,1.07],["painted_wooden_chair_01",1.58,-1.94,-1.38,1.07],
				["painted_wooden_bench",-5.15,0.82,-PI/2,1.59]]
			bulbs = [Vector3(-2,2.84,-1.817),Vector3(2,2.84,-1.817)]
			for side in [-1.,1.]:
				# Both goosenecks above the notices in build_lado.py.
				var task:=_downlight(shop,Vector3(side*3.416,3.359,-3.802),Color("#ffe1b6"),
					1.642,Vector3(-.505*side,-1.183,-.716))
				task.spot_angle=68.
				task.spot_range=3.98
				task.light_specular=.423
		"garage":
			_shelf(shop,"spare_parts",-5.987,-1.879,PI*.5,2.648)
			fixtures = [["portable_welding_cart",-5.36,1.84,0.26,1.56],["old_military_compressor",5.64,-0.82,0.7,1.89],
				["metal_tool_chest",5.63,2.87,-1.61,1.55],["bench_vice_01",5.61,-4.43,0,0.65,1.115],
				["metal_toolbox",-5.42,-4.36,0,0.76,1.115],
				["power_box_01",-3.996,6.855,0,.584,1.09],["propane_tank",-5.79,3.34,0,0.87],
				["old_tyre",5.73,5.11,-1,1.05],["Barrel_01",-5.79,6.98,0.27,1.12]]
			for side in [-1.,1.]:
				for z in [-3.,1.5]:bulbs.append(Vector3(side*3.,4.271,z))
			# The fluorescent strip is angled back towards the hanging tools.
			var bench:=_downlight(shop,Vector3(.155,3.341,-4.975),Color("#def4ff"),3.713,Vector3(0.,-1.227,-.573))
			bench.spot_angle=69.
			bench.spot_range=3.646
	var staff:={
		"souk":["broker",Vector3(-.517,.114,-1.329)],
		"kitchen":["cook",Vector3(.152,.147,-1.613)],
		"clinic":["doctor",Vector3(.49,.05,-2.285)],
		"exchange":["profiteer",Vector3(-.783,.05,-2.22)],
		"inn":["innkeeper",Vector3(.61,.05,-2.44)],
		"shop_item":["grocer",Vector3(.87,.05,-2.4)],
		"shop_wpn":["smith",Vector3(-1.02,.05,-1.86)],
		"shop_tank":["fitter",Vector3(-1.43,.05,-1.61)]}
	if staff.has(String(shop.name)):
		var job:Array=staff[String(shop.name)]
		var person:Node3D=load("res://assets/people/residents/%s.gltf"%job[0]).instantiate()
		person.name=job[0]
		person.position=job[1]
		shop.add_child(person)
		CharAnimator.resident(person,job[0] in ["innkeeper","doctor","broker"])
	_furniture(shop,fixtures)
	_room_lamps(shop,bulbs,Color("#ffd99a") if shop.name in ["inn","bounty","shop_item","kitchen"] else Color("#ffefda"))

func _shelf(shop:Node3D,goods:String,x:float,z:float,yaw:float,h:float)->void:
	_furniture(shop,[["steel_frame_shelves_01",x,z,yaw,h]])
	var stock:=_place_structure(shop,goods,Vector3(x,.05,z),yaw,false)
	stock.scale=Vector3.ONE*(h/2.23)
	stock.get_child(0).visibility_range_end=44.

func _produce(shop:Node3D,bins:=[["food_lime_01",-4.048,5.132,7],["food_apple_01",-3.2,5.132,6],
			["food_pomegranate_01",2.751,5.371,5],["food_pears_asian_01",3.615,5.371,6]],floor_y:=.887)->void:
	# One draw batch per fruit. The crate tilts towards the customer and
	# the second layer sits between fruit in the first.
	var rng:=RandomNumberGenerator.new()
	rng.seed=21478
	for bin in bins:
		var scan:=_find_model_scene(bin[0]).instantiate()
		var mesh:Mesh=scan.find_children("*","MeshInstance3D",true,false)[0].mesh
		var bounds:=mesh.get_aabb()
		var poses:Array[Transform3D]=[]
		var cols:int=bin[3]
		var pitch:=.729/cols
		var rows:=roundi(.787/pitch)
		for layer in 2:
			for j in rows-layer:
				for i in cols-layer:
					if layer and rng.randf()<.268:continue
					var dx:=pitch*(i-.5*(cols-1-layer))+rng.randf_range(-.005,.005)
					var dz:=pitch*(j-.5*(rows-1-layer))+rng.randf_range(-.005,.005)
					var radius:=pitch*rng.randf_range(.453,.518)
					var scale_factor:=radius*2./maxf(bounds.size.x,bounds.size.z)
					var tilt:=rng.randf_range(-.262,.322)
					var orientation:=Basis(Vector3.UP,rng.randf()*TAU)*Basis(Vector3.RIGHT,tilt)
					orientation=orientation.scaled(Vector3.ONE*scale_factor)
					var pos:=Vector3(bin[1]+dx,floor_y-.17*dz+layer*pitch*.691,bin[2]+dz)
					var root:=Vector3(bounds.get_center().x,bounds.position.y,bounds.get_center().z)
					poses.append(shop.global_transform*Transform3D(orientation,pos-orientation*root))
		_spawn_mm(bin[0],mesh,poses,true,33.)
		scan.free()

func _furniture(shop:Node3D,fixtures:Array)->void:
	for item in fixtures:
		var prop := _find_model_scene(item[0]).instantiate() as Node3D
		shop.add_child(prop)
		if item[0]=="painted_wooden_chair_01":
			for part:MeshInstance3D in prop.find_children("*","MeshInstance3D",true,false):
				for i in part.mesh.get_surface_count():
					var paint:=part.mesh.surface_get_material(i).duplicate() as StandardMaterial3D
					paint.albedo_color=Color("#547974" if item[1]>0 else "#90604a")
					part.set_surface_override_material(i,paint)
		var parts := []
		_collect_meshes(prop,Transform3D.IDENTITY,parts)
		var bounds := AABB()
		for part in parts:
			var box: AABB = part.xf * part.mesh.get_aabb()
			bounds = box if bounds.size == Vector3.ZERO else bounds.merge(box)
		for part:MeshInstance3D in prop.find_children("*","MeshInstance3D",true,false):
			part.visibility_range_end=38.+item[4]*36.
			part.visibility_range_end_margin=6.
			part.layers=water.WATER_LAYER
		var factor: float = item[4] / bounds.size[bounds.get_longest_axis_index()]
		var anchor := Vector3(bounds.get_center().x,bounds.position.y,bounds.get_center().z)
		var target := Vector3(item[1],item[5] if item.size()>5 else 0.05,item[2])
		var xf := Basis(Vector3.UP,item[3]).scaled(Vector3.ONE*factor)
		prop.transform = Transform3D(xf,target-xf*anchor) * prop.transform
		# Use actual size, independent of the room’s floor height. The
		# raised ground floors have furniture too. Leave small props clear.
		if item[4]>.55 and bounds.size.y*factor>.28:
			var body := StaticBody3D.new()
			body.name=item[0]+"Collision"
			body.rotation.y = item[3]
			body.position = target + Vector3.UP*bounds.size.y*factor*0.5
			var col := CollisionShape3D.new()
			var shape := BoxShape3D.new()
			shape.size = bounds.size*factor
			col.shape = shape
			body.add_child(col)
			shop.add_child(body,true)


# The shade directs light onto a work surface. Only this cone needs a
# depth map. A short diffuse component returns light to adjacent walls.
func _downlight(room:Node3D,pos:Vector3,tint:Color,watts:float,direction:=Vector3.DOWN)->SpotLight3D:
	var lamp:=SpotLight3D.new()
	lamp.position=pos
	if direction==Vector3.DOWN:lamp.rotation.x=-PI*.5
	else:lamp.basis=Basis.looking_at(direction,Vector3.UP)
	lamp.spot_range=6.41
	lamp.spot_angle=77.
	lamp.spot_angle_attenuation=2.28
	lamp.light_energy=watts
	lamp.light_color=tint
	lamp.distance_fade_enabled=true
	lamp.shadow_enabled=true
	lamp.shadow_caster_mask&=~(1<<16)
	lamp.shadow_bias=.046
	lamp.shadow_normal_bias=.844
	lamp.distance_fade_shadow=10.
	lamp.distance_fade_begin=21.
	lamp.distance_fade_length=5.
	room.add_child(lamp)
	return lamp

func _room_lamps(shop:Node3D,bulbs:Array,tint:Color)->void:
	for pos:Vector3 in bulbs:
		_downlight(shop,pos,tint,4.819)
		var bounce:=OmniLight3D.new()
		bounce.position=pos-Vector3.UP*.321
		bounce.light_color=tint
		bounce.light_energy=1.117
		bounce.light_specular=.0
		bounce.omni_range=4.726
		bounce.omni_attenuation=.749
		bounce.distance_fade_enabled=true
		bounce.distance_fade_begin=17.5
		bounce.distance_fade_length=7.
		shop.add_child(bounce)

func _build_camp_and_pass() -> void:
	var landmarks := Node3D.new()
	landmarks.name = "Landmarks"
	add_child(landmarks)

	var camp:Vector2=GameData.POI.camp.pos
	var site:=Vector3(camp.x,GameData.POI.camp.height,camp.y)
	var heading_west:=.431
	var stop:=_place_structure(landmarks,"kitchen",site-Vector3.BACK.rotated(Vector3.UP,heading_west)*14.11,heading_west)
	_furnish(stop)
	interactables.append({"pos":stop.to_global(Vector3(.324,.149,.632)),"on_foot":true,
		"radius":2.38,"action":"meal","label":"坐下来吃碗炖菜"})
	for prop in [["covered_car",-4,9.56,.636,1.03],["old_military_crate",4.22,5.833,.4,1.1],
			["Barrel_01",-19.46,-1.132,0.,1.04],["old_tyre",-4.486,6.47,.5,1.15]]:
		_spawn_model_grounded(prop[0],camp.x+prop[1],camp.y+prop[2],prop[3],prop[4],landmarks,-.04,true)

	# The batteries face the actual western road, with clearance for the turn to Bobu.
	var fork:Vector2=GameData.POI["pass"].pos
	var heading:Vector2=GameData.roads[0][-2]-fork
	var station:=_place_structure(landmarks,"battery",Vector3(fork.x,8.04,fork.y),atan2(heading.x,heading.y))
	radar=_place_structure(station,"antenna",Vector3(-17.51,12.626,1.33),0,false)
	var shell:=station.get_child(0) as MeshInstance3D
	beacon=_finishes["redlight"].duplicate()
	beacon.albedo_color=Color("#a82919")
	for i in shell.mesh.get_surface_count():
		if shell.get_surface_override_material(i)==_finishes["redlight"]:
			shell.set_surface_override_material(i,beacon)
	_room_lamps(station,[Vector3(-13.21,3.786,-1.53),Vector3(-19.83,3.784,5.823),
		Vector3(17.43,4.487,11.976)],Color("#ffcf91"))
	_place_structure(station,"relay",Vector3(8.11,0,25.462),-.28)
	interactables.append({"pos":station.to_global(Vector3(-13.223,.124,-2.75)),
		"action":"radio","label":"收听值班记录","on_foot":true,"radius":2.36})
	for v in [Vector3(13.22,0,16.75),Vector3(-20.975,0,14.485),Vector3(6.447,0,20.234)]:
		var c:=station.to_global(v)
		_spawn_model_grounded("concrete_road_barrier",c.x,c.z,station.rotation.y-.24,1.25,landmarks,-.027,true)

# =====================================================================
#  草甸、蕨类、松林与岩石
# =====================================================================
func _scatter_foliage_and_props() -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = 4691

	var water_grass:=RandomNumberGenerator.new()
	water_grass.seed=20261223
	var grass_mesh:=_meadow(water_grass)
	var tree_xforms: Array[Transform3D] = []
	var pebbles: Array[Transform3D] = []
	var rock_xforms: Array[Transform3D] = []
	var fern_xforms: Array[Transform3D] = []

	var colliders := StaticBody3D.new()
	colliders.name = "TreeAndRockColliders"
	add_child(colliders)

	# 蕨类沿潮湿的缓坡生长。
	for _i in range(470):
		var x := rng.randf_range(-170.0, 120.0)
		var z := rng.randf_range(-130.0, 95.0)
		var h := height_at(x, z)
		if h < water_y + 0.7 or h > 20.0 or road_distance(x, z) < 6.8 or _near_town_plaza(x, z, 38.0):
			continue
		var n := normal_at(x, z)
		if 1.0 - n.y > 0.34:
			continue
		var sc := rng.randf_range(0.9, 1.7)
		var b := _align_to_normal(n, rng.randf() * TAU).scaled(Vector3.ONE * sc)
		fern_xforms.append(Transform3D(b, Vector3(x, h - 0.06, z)))

	# 湖岸林线
	var hero_trees := [
		[Vector2(-148,12),1.05], [Vector2(-106,10),1.16],
		[Vector2(-153,5),0.91], [Vector2(-112,2),0.68],
		
		[Vector2(-93.0, -7.0), 1.32],
		[Vector2(-101.0, -16.0), 1.18],
		[Vector2(-67.0, -13.0), 1.38],
		[Vector2(-75.0, -24.0), 1.08],
		[Vector2(-115.0, 22.0), 1.25],
		[Vector2(-56.0, 2.0), 1.20],
	]
	for ht in hero_trees:
		var hp: Vector2 = ht[0]
		var hsc: float = ht[1]
		var hh := height_at(hp.x, hp.y)
		var b := Basis(Vector3.UP, rng.randf() * TAU).scaled(Vector3.ONE * hsc)
		tree_xforms.append(Transform3D(b, Vector3(hp.x, hh - 0.35, hp.y)))
		_add_cylinder_collider(colliders, Vector3(hp.x, hh + 3.0, hp.y), 0.45 * hsc, 6.0)

	for _i in range(1550):
		var x := rng.randf_range(-285.0, 265.0)
		var z := rng.randf_range(-265.0, 235.0)
		if Vector2(x,z).distance_to(Vector2(-125,17))<23: continue
		if Vector2((x+130)/50,(z+4)/32).length()<1.: continue
		if Vector2((x+84)/69,(z+182)/81).length()<1.: continue
		if x < -177 and z < -38 and z > -87: continue
		if x < -211 or x>53 or z>108: continue
		if rng.randf()>0.61: continue
		var h := height_at(x, z)
		if h < water_y + 1.0 or h > 28.0 or road_distance(x, z) < 10.5 or _near_town_plaza(x, z, 46.0):
			continue
		if Vector2(x, z).distance_to(GameData.POI["pass"]["pos"]) < 38.0:
			continue
		if Vector2(x, z).distance_to(GameData.POI["desert"]["pos"]) < 105.0:
			continue
		var n := normal_at(x, z)
		if 1.0 - n.y > 0.30:
			continue
		var sp := splat_at(x,z,h,1.0-n.y,road_distance(x,z))
		if sp.g < 0.14 and rng.randf() > 0.22:
			continue
		var sc := rng.randf_range(0.75, 1.55)
		var b := Basis(Vector3.UP, rng.randf() * TAU).scaled(Vector3(sc, sc * rng.randf_range(0.88, 1.22), sc))
		if north.under_wires(Vector2(x,z)) or SlagRidge.clear_run(x,z,1.45) or Orchard.contains(x,z) or Cove.clear(x,z):continue
		tree_xforms.append(Transform3D(b, Vector3(x, h - 0.35, z)))
		_add_cylinder_collider(colliders, Vector3(x, h + 2.5, z), 0.4 * sc, 5.0)

	# 4) 2K PBR 风蚀巨石
	for _i in range(260):
		var x := rng.randf_range(-275.0, 275.0)
		var z := rng.randf_range(-255.0, 255.0)
		var h := height_at(x, z)
		if h < water_y + 0.3 or road_distance(x, z) < 8.5 or _near_town_plaza(x, z, 42.0):
			continue
		if Vector2(x,z).distance_to(GameData.START)<8: continue
		var n := normal_at(x, z)
		var sc := rng.randf_range(0.7, 2.4)
		var b := _align_to_normal(n.lerp(Vector3.UP, 0.5).normalized(), rng.randf() * TAU).scaled(Vector3(sc * rng.randf_range(0.8, 1.3), sc * rng.randf_range(0.55, 0.95), sc * rng.randf_range(0.8, 1.3)))
		if Vector2(x-CRASH.x,z-CRASH.z).length()<24. or SlagRidge.clear_run(x,z,2.06) or Orchard.contains(x,z):continue
		if Cove.clear(x,z):continue
		# Keep the floor and inner dune faces open. Only the two grounded
		# wrecks should interrupt a charge across the pan. Do the rejection
		# after sampling scale and orientation to preserve distant placements.
		if salt_radius(x,z)<1.17:continue
		if x>103. and z>164.:
			var site:=Vector2(x,z)
			if Sunworks.trail(site).x<2.63+sc*1.21 or site.distance_to(GameData.POI.solar.pos)<17.62:continue
		rock_xforms.append(Transform3D(b, Vector3(x, h - 0.28 * sc, z)))
		if sc > 1.3:
			_add_cylinder_collider(colliders, Vector3(x, h + sc * 0.4, z), 0.72 * sc, sc * 1.2)

	# Talus clusters on the lower slopes and at the edge of the graded road.
	for cluster in 560:
		var c := Vector2(rng.randf_range(-235,210),rng.randf_range(-145,178))
		if _near_town_plaza(c.x,c.y,34):
			continue
		for j in 14:
			var point := c+Vector2.from_angle(rng.randf()*TAU)*rng.randf_range(0.12,4.1)
			var h := height_at(point.x,point.y)
			if h<water_y or road_distance(point.x,point.y)<2.3:
				continue
			var size := rng.randf_range(0.058,0.23)
			var rot := Basis(Vector3.UP,rng.randf()*TAU).scaled(Vector3(size,size*0.53,size*1.41))
			if Orchard.contains(point.x,point.y) or SlagRidge.clear_run(point.x,point.y,.312) or normal_at(point.x,point.y,.155).y<.733:continue
			pebbles.append(Transform3D(rot,Vector3(point.x,h-0.03,point.y)))
	_woodland(tree_xforms,fern_xforms,colliders)
	var stone := _build_pbr_boulder_mesh()
	preload("res://scripts/marsh.gd").new().plant(self,stone)
	_spawn_chunks("MM_PBRBoulders",stone,rock_xforms,true,320.0)
	_spawn_chunks("Talus",stone,pebbles,false,90.)
	_spawn_model_mm("fern_02", fern_xforms, false, 95.0)
	_scrub(grass_mesh)

func _scrub(grass_mesh:Mesh) -> void:
	var rng:=RandomNumberGenerator.new()
	rng.seed=91763
	var scrub:Array[Transform3D]=[]
	var verge:Array[Transform3D]=[]
	var petals:Array[Transform3D]=[]
	var aloes:Array[Transform3D]=[]
	var shale:=[[],[],[]]
	var gravel:=[[],[],[]]
	for i in 486:
		var p:=Vector2(rng.randf_range(14,239),rng.randf_range(79,253))
		var rd:=road_distance(p.x,p.y)
		var pan:=Vector2((p.x-109)/39.,(p.y-181)/29.).length()
		if pan<1.02 or rd<3.54 or p.distance_to(GameData.POI.bobu.pos)<33.: continue
		if p.distance_squared_to(GameData.POI.solar.pos)<17.3*17.3:continue
		if p.x>134. and p.y>173. and Sunworks.trail(p).x<3.3:continue
		var h:=height_at(p.x,p.y)
		var up:=normal_at(p.x,p.y)
		if up.y<.752: continue
		var moisture:=noise_detail.get_noise_2d(p.x,p.y)
		if moisture<-.142 or rd<8.:
			var stance:=_align_to_normal(up.lerp(Vector3.UP,.662),rng.randf()*TAU)
			var sc:=rng.randf_range(.51,1.938)
			scrub.append(Transform3D(stance.scaled(Vector3.ONE*sc),Vector3(p.x,h-.064,p.y)))
			if i%4==3 and rd>9. and moisture<-.26:
				aloes.append(Transform3D(stance.scaled(Vector3.ONE*sc*1.18),Vector3(p.x,h-.181,p.y)))
		# Low fissured talus fans below sandstone shelves and gravel shoulders.
		if moisture<.09 and rd>9.1 and up.y>.984: continue
		for k in rng.randi_range(9,26):
			var q:=p+Vector2.from_angle(rng.randf()*TAU)*rng.randf_range(.29,4.762)
			var r:=road_distance(q.x,q.y)
			if r<3.472: continue
			if q.x>134. and q.y>173. and Sunworks.trail(q).x<3.:continue
			var y:=height_at(q.x,q.y)
			var sz:=rng.randf_range(.059,.645)*smoothstep(1.,8.,r)
			var pose:=_align_to_normal(normal_at(q.x,q.y),rng.randf()*TAU)
			pose=pose.rotated(pose.z,rng.randf_range(-.259,.259))
			if up.y<.91 and sz>.382:
				shale[k%3].append(Transform3D(pose.scaled(Vector3.ONE*sz),Vector3(q.x,y-.1*sz,q.y)))
			else:
				Landforms.scatter(gravel,Vector3(q.x,y,q.y),pose,sz)
	for side in [-1.,1.]:
		for j in 43:
			var p:=Vector2(130.48,143.)+Vector2(side*rng.randf_range(5.34,8.924),rng.randf_range(-18.,14.3)).rotated(.5693)
			var size:=rng.randf_range(.127,1.56)
			var b:=_align_to_normal(normal_at(p.x,p.y),rng.randf()*TAU).scaled(Vector3.ONE*size)
			shale[j%3].append(Transform3D(b,Vector3(p.x,height_at(p.x,p.y)-.217*size,p.y)))
	Landforms.debris(self,gravel,scrub,verge)
	flight.wash(self,scrub,verge,aloes,gravel)
	var pit:=_pit_spoil(scrub,verge)
	city.roadside(self,scrub,verge,petals,pit)
	preload("res://scripts/cutbank.gd").expose(self,gravel)
	fort.roadside(self,scrub,verge,gravel)
	SlagRidge.outwash(self,gravel,pit,scrub,verge,petals)
	Cove.scree(self,gravel,scrub,verge,grass_mesh)
	orchard.fringe(self,gravel,scrub,verge,petals)
	preload("res://scripts/highway.gd").build(self,grass_mesh,gravel,scrub,verge,petals)
	for i in 3:
		var scene:PackedScene=load("res://assets/lado/shale_%d.glb"%i)
		var shell:=scene.instantiate()
		var mesh:Mesh=shell.get_child(0).mesh.duplicate()
		mesh.surface_set_material(0,_finishes["sandstone"])
		_spawn_chunks("Shale",mesh,shale[i],true,117.)
		var broken:=mesh.duplicate() as Mesh
		broken.surface_set_material(0,_finishes.shale)
		_spawn_chunks("Shale",broken,pit[i],true,107.)
		_spawn_model_mm(Landforms.GRAVEL[i],gravel[i],i<2,[73.,54.,44.][i])
		shell.free()
	for i in 430:
		var p:=Vector2(rng.randf_range(-208,18),rng.randf_range(-148,105))
		if _near_town_plaza(p.x,p.y,39.) or road_distance(p.x,p.y)<4.42: continue
		var h:=height_at(p.x,p.y)
		if h<water_y+.33 or h>17. or normal_at(p.x,p.y).y<.81: continue
		var b:=_align_to_normal(normal_at(p.x,p.y),rng.randf()*TAU)
		var sc:=rng.randf_range(.94,2.29)
		if i%4==1:
			petals.append(Transform3D(b.scaled(Vector3.ONE*sc),Vector3(p.x,h-.013,p.y)))
		else:
			verge.append(Transform3D(b.scaled(Vector3.ONE*sc),Vector3(p.x,h-.047,p.y)))
	# Plants follow the foundations, drains and broken pavements. Keep the
	# working aprons and wheel paths completely unobstructed.
	for item in interactables:
		if not item.has("building"): continue
		var shop:Node3D=item.building
		var eastern:=shop.get_parent().name=="Bobu"
		var w:float={"bounty":6.1,"shop_wpn":5.48,"garage":7.19,"exchange":8.079,"shop_item":5.25,"clinic":4.93}.get(item.action,6.04)
		for side in [-1.,1.]:
			for i in 8:
				var loc:=Vector3((w+rng.randf_range(-.52,.883))*float(side),0.,item.door+rng.randf_range(.903,2.314))
				var p:=shop.to_global(loc)
				if road_distance(p.x,p.z)<3.378: continue
				p.y-=.031
				var b:=Basis(Vector3.UP,rng.randf()*TAU)
				if i==0 and eastern:
					aloes.append(Transform3D(b.scaled(Vector3.ONE*rng.randf_range(.61,1.33)),p))
				elif i<3 and not eastern:
					petals.append(Transform3D(b.scaled(Vector3.ONE*rng.randf_range(.86,1.53)),p))
				elif i<5:
					scrub.append(Transform3D(b.scaled(Vector3.ONE*rng.randf_range(.57,1.443)),p))
				else:
					verge.append(Transform3D(b.scaled(Vector3.ONE*rng.randf_range(.816,1.676)),p))
	for xz in [Vector2(-116,19),Vector2(-132,14),Vector2(-118,25),Vector2(-137,25),Vector2(-126,11),Vector2(-112,27)]:
		for j in 4:
			var p:Vector2=xz+Vector2.from_angle(rng.randf()*TAU)*rng.randf_range(.08,1.311)
			var b:=Basis(Vector3.UP,rng.randf()*TAU)
			var sprig:=Transform3D(b.scaled(Vector3.ONE*rng.randf_range(1.264,2.161)),Vector3(p.x,height_at(p.x,p.y)-.027,p.y))
			if j<2: petals.append(sprig)
			else: scrub.append(sprig)
	_spawn_model_mm("wild_rooibos_bush",scrub,true,64.)
	_spawn_model_mm("quiver_tree_02",aloes,true,83.)
	_spawn_model_mm("shrub_04",verge,false,58.)
	var inn:Node3D=get_node("LadoTown/inn")
	for i in 14:
		var pos:=Vector3(-2.615 if i<7 else 2.615,.251,6.676)
		pos.x+=float(i%7-3)*.205
		pos.z+=.068*sin(i*3.418)
		var bouquet:=Basis(Vector3.UP,i*2.831).scaled(Vector3.ONE*(1.717+.441*sin(i*4.541)))
		petals.append(Transform3D(bouquet,inn.to_global(pos)))
	for i in 6:
		var pos:=Vector3(5.228,.535,6.589) if i<4 else Vector3(4.723,.341,6.589)
		pos+=.091*Vector3(cos(i*1.47),0.,sin(i*1.47))
		petals.append(Transform3D(Basis(Vector3.UP,i*2.208).scaled(Vector3.ONE*2.182),inn.to_global(pos)))
	_spawn_model_mm("flower_gazania",petals,false,45.)

# Fragments collect at the foot of stepped cuts and on the outside of
# road bends. Low broom survives in the damp hollows on the western rim.
func _pit_spoil(shrubs:Array,verge:Array)->Array:
	var rng:=RandomNumberGenerator.new()
	rng.seed=71265
	var stone:=[[],[],[]]
	for i in 741:
		var at:=Vector2(rng.randf_range(124.,298.),rng.randf_range(-177.,9.))
		if _station_pad(at.x,at.y)<-1.568 or at.distance_to(GameData.POI["pass"].pos)<32.:continue
		var height:=height_at(at.x,at.y)
		if height<water_y-.616:continue
		var moisture:=noise_detail.get_noise_2d(at.x,at.y)
		var distance_to_route:=road_distance(at.x,at.y)
		if distance_to_route<4.78: continue
		var steep:=normal_at(at.x,at.y)
		if steep.y>.811 and height>water_y+.163 and (moisture<-.136 or height<3.36 or distance_to_route<10.):
			var pose:=_align_to_normal(steep.lerp(Vector3.UP,.54),rng.randf_range(-PI,PI))
			var growth:=Transform3D(pose.scaled(Vector3.ONE*rng.randf_range(.41,1.856)),Vector3(at.x,height-.14,at.y))
			if i%3: shrubs.append(growth)
			else: verge.append(growth)
		if steep.y>.946 and distance_to_route>10. and moisture>.047 and height>3.95:continue
		for j in rng.randi_range(5,16):
			var p:=at+Vector2.from_angle(rng.randf()*TAU)*rng.randf_range(.3,6.84)
			var road:=road_distance(p.x,p.y)
			if road<3.761 or _station_pad(p.x,p.y)<-1.132:continue
			var y:=height_at(p.x,p.y)
			var sc:float=(.065+pow(rng.randf(),2.44)*.841)*smoothstep(2.57,9.213,road)
			if j==2 and steep.y<.926:sc*=2.08
			var pose:=_align_to_normal(normal_at(p.x,p.y),rng.randf()*TAU)
			pose=pose.rotated(pose.z,rng.randf_range(-.634,.673))
			pose=pose.scaled(Vector3(1.,rng.randf_range(.621,1.261),rng.randf_range(.593,1.361))*sc)
			stone[j%3].append(Transform3D(pose,Vector3(p.x,y-.312*sc,p.y)))
	return stone

func _spawn_chunks(id:String, mesh:Mesh, poses:Array, shadows:bool, distance_limit:float) -> void:
	var tiles:={}
	for t:Transform3D in poses:
		var key:=Vector2i(floori(t.origin.x/33.),floori(t.origin.z/33.))
		if not tiles.has(key):
			var bins:Array[Transform3D]=[]
			tiles[key]=bins
		tiles[key].append(t)
	for group in tiles.values():
		_spawn_mm(id,mesh,group,shadows,distance_limit)

func _spawn_mm(node_name: String, mesh: Mesh, xforms: Array[Transform3D], cast_shadow: bool, max_dist: float) -> void:
	if xforms.is_empty() or mesh == null:
		return
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.mesh = mesh
	mm.instance_count = xforms.size()
	for i in range(xforms.size()):
		mm.set_instance_transform(i, xforms[i])
	var mmi := MultiMeshInstance3D.new()
	mmi.name = node_name
	if node_name in Landforms.GRAVEL or node_name in ["AspenLeaves","nettle_plant","grass_bermuda_01","weed_plant_02","tree_stump_01","dry_branches_medium_01","rock_moss_set_01","Grass","Talus","Shale","fern_02","shrub_04","wild_rooibos_bush","flower_gazania","quiver_tree_02"]:
		mmi.layers = water.WATER_LAYER
	mmi.multimesh = mm
	mmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if cast_shadow else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mmi.visibility_range_end = max_dist
	mmi.visibility_range_end_margin = 22.0
	mmi.visibility_range_fade_mode = GeometryInstance3D.VISIBILITY_RANGE_FADE_SELF
	add_child(mmi)

func _spawn_model_mm(model_id: String, xforms: Array, cast_shadow: bool, max_dist: float) -> void:
	var ps := _find_model_scene(model_id)
	if not ps or xforms.is_empty():
		return
	var inst := ps.instantiate()
	var entries := []
	_collect_meshes(inst, Transform3D.IDENTITY, entries)
	inst.queue_free()
	# The scans contain several separate specimens, already oriented upright.
	# Remove the nursery spacing and assign one specimen per location.
	if model_id=="grass_bermuda_01":entries=[entries[0],entries[5],entries[11],entries[18]]
	var specimens:=model_id in Landforms.GRAVEL or model_id in ["weed_plant_02","nettle_plant","grass_bermuda_01","wild_rooibos_bush","flower_gazania","fern_02","rock_moss_set_01","dry_branches_medium_01"]
	var leafy:=model_id in ["weed_plant_02","nettle_plant","grass_bermuda_01","wild_rooibos_bush","fern_02","shrub_04"]
	var scan:=ShaderMaterial.new()
	if leafy:
		var prefix:="res://assets/models/%s/textures/%s_"%[model_id,model_id]
		scan.shader=preload("res://shaders/understory.gdshader")
		scan.set_shader_parameter("albedo_tex",_load_tex(prefix+"diff_1k.jpg"))
		scan.set_shader_parameter("coverage",_load_tex(prefix+"alpha_2k.png"))
		scan.set_shader_parameter("relief",_load_tex(prefix+"nor_gl_1k.jpg"))
		scan.set_shader_parameter("woody",model_id=="wild_rooibos_bush")
		grass_trail.bind(scan)
		vegetation.append(scan)
	for k in entries.size():
		var e:Dictionary=entries[k]
		var lxf:Transform3D=e.xf
		if specimens:
			lxf.origin=Vector3.ZERO
		var poses:Array[Transform3D]=[]
		for i in range(k if specimens else 0,xforms.size(),entries.size() if specimens else 1):
			poses.append(xforms[i]*lxf)
		if model_id in Landforms.GRAVEL:
			var surface:=Landforms.material(self,model_id,e.mesh)
			e.mesh=e.mesh.duplicate()
			e.mesh.surface_set_material(0,surface)
		if leafy:
			e.mesh=e.mesh.duplicate()
			for surface in e.mesh.get_surface_count():e.mesh.surface_set_material(surface,scan)
		_spawn_chunks(model_id,e.mesh,poses,cast_shadow,max_dist)

func _collect_meshes(node: Node, pxf: Transform3D, out: Array) -> void:
	var xf := pxf * (node as Node3D).transform if node is Node3D else pxf
	if node is MeshInstance3D and (node as MeshInstance3D).mesh:
		out.append({ "mesh": (node as MeshInstance3D).mesh, "xf": xf })
	for c in node.get_children():
		_collect_meshes(c, xf, out)

func _meadow(rng: RandomNumberGenerator) -> Mesh:
	var mill:Transform3D=get_node("LadoTown/shop_tank/pouring_hall").global_transform.affine_inverse()
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for j in 28:
		var a := rng.randf()*TAU
		var radial := Vector3(cos(a),0,sin(a))
		var origin := radial*sqrt(rng.randf())*0.31
		var h := rng.randf_range(.125,.412) if j>4 else rng.randf_range(.354,.576)
		var side := radial.cross(Vector3.UP)*rng.randf_range(0.007,.0183)
		var mid := origin+Vector3.UP*h*.669+radial*h*.104
		var tip := origin+Vector3.UP*h+radial*h*rng.randf_range(.184,.834)
		var shade := rng.randf()
		var blade := [origin-side,origin+side,mid+side*0.69,mid-side*0.69,tip]
		for i in [0,1,2,0,2,3,3,2,4]:
			st.set_normal(radial)
			st.set_uv(Vector2(shade,[0,0,0.58,0.58,1.0][i]))
			st.set_uv2(Vector2(origin.x,origin.z))
			st.add_vertex(blade[i])
	st.index()
	var arrays:=st.commit_to_arrays()
	# From a distance, preserve every blade and each seed head. The
	# curved midrib becomes subpixel before the tip disappears.
	var indices:PackedInt32Array=arrays[Mesh.ARRAY_INDEX]
	var silhouettes:=PackedInt32Array()
	for j in range(0,indices.size(),9):
		silhouettes.append(indices[j])
		silhouettes.append(indices[j+1])
		silhouettes.append(indices[j+8])
	var mesh:=ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,arrays,[],{.055:silhouettes})
	meadow_mat.shader=preload("res://shaders/meadow.gdshader")
	grass_trail.bind(meadow_mat)
	vegetation.append(meadow_mat)
	mesh.surface_set_material(0,meadow_mat)
	north.overgrowth(self,mesh)
	orchard=Orchard.new()
	add_child(orchard)
	orchard.plant(self,mesh)
	for tz in range(0,GRID,10):
		for tx in range(0,GRID,10):
			var patches: Array[Transform3D] = []
			for z in range(tz,mini(tz+10,GRID)):
				for x in range(tx,mini(tx+10,GRID)):
					var idx := z*(GRID+1)+x
					var w := cover_weights[idx]
					if w.g<0.13 or w.b>0.72 or w.r>0.91:
						continue
					var base := ground_vertices[idx]
					var centre:=Vector2(base.x,base.z)+Vector2.ONE*GameData.WORLD_SIZE/(GRID*2)
					if centre.x> -58. and centre.x< -28. and centre.y> -69. and centre.y< -46. and absf(_jetty(centre.x,centre.y).y)<2.547:continue
					if centre.x< -204. and absf(centre.y-203.31)<5.75:continue
					if centre.x< -142. and _lane_pad(centre.x,centre.y)<.69:continue
					if centre.distance_to(GameData.POI["pass"].pos)<30. or centre.distance_to(GameData.POI.camp.pos)<26.:
						continue
					var lush := 1.0-smoothstep(38.0,140.0,Vector2(base.x+127,base.z+40).length())
					var count := int((5+lush*17)*w.g*rng.randf_range(.376,1.59))
					var roadside:=count>0 and road_distance(base.x,base.z)<6.25
					for j in count:
						var u := rng.randf()
						var v := rng.randf()
						var a := ground_vertices[idx+1 if u>v else idx+GRID+1]
						var b := ground_vertices[idx+GRID+2]
						var pos := base+(a-base)*absf(u-v)+(b-base)*minf(u,v)
						if pos.y<water_y+0.28 or (roadside and road_distance(pos.x,pos.z)<2.65):
							continue
						var scale_factor := rng.randf_range(0.44,1.23)
						var xf := Basis(Vector3.UP,rng.randf()*TAU).scaled(Vector3(scale_factor,scale_factor*rng.randf_range(0.52,1.1),scale_factor))
						var yard:=mill*pos
						if absf(yard.x)<6.419 and absf(yard.z+9.61)<5.34:continue
						if SlagRidge.clear_run(pos.x,pos.z,.357) or Orchard.contains(pos.x,pos.z):continue
						patches.append(Transform3D(xf,pos))
			_spawn_mm("Grass",mesh,patches,false,75.0)
	return mesh

func _woodland(trees:Array[Transform3D],ferns:Array[Transform3D],colliders:StaticBody3D)->void:
	var rng:=RandomNumberGenerator.new()
	rng.seed=61942
	var bark:=_make_pbr_mat("pine_bark",Color("#c4b5a2"),.921,.0,Vector3.ONE*.654)
	var burned:=_make_pbr_mat("pine_bark",Color("#625047"),.964,.0,Vector3.ONE*.728)
	var needles:=ShaderMaterial.new()
	needles.shader=preload("res://shaders/foliage.gdshader")
	needles.set_shader_parameter("branches",load("res://assets/textures/foliage/fir_needle.jpg"))
	needles.set_shader_parameter("opacity",load("res://assets/textures/foliage/fir_alpha.png"))
	vegetation.append(needles)
	var groups:=[[],[],[],[],[],[],[],[],[]]
	var fallen:Array[Transform3D]=[]
	var stumps:Array[Transform3D]=[]
	var moss:Array[Transform3D]=[]
	var cover:=Image.create(512,512,false,Image.FORMAT_RG8)
	var points:PackedVector2Array=[]
	for i in trees.size():
		var t:=trees[i]
		var p:=Vector2(t.origin.x,t.origin.z)
		points.append(p)
		var type:=i%3
		if p.y< -104. and p.x> -121. and p.x<18. and rng.randf()<.54:type=3
		groups[type].append(t)
	# The old fire follows the hills at the back of the works, then thins
	# towards the western beach. Young growth follows shaded gullies.
	for stand in [[-182,-119,22],[-171,-172,21],[-118,-139,11],[-64,-121,16],
			[-27,-139,29],[-34,-182,19],[-168,-25,13],[-86,-26,11],
			[-74,4,14],[-42,-57,22],[-206,20,17],[-198,83,13],[-171,30,12],
			[-119,64,9],[3,-108,25],[39,-187,27],[-208,-213,27],[-111,-237,25]]:
		var center:=Vector2(stand[0],stand[1])
		for k in stand[2]:
			var p:=center+Vector2.from_angle(rng.randf()*TAU)*rng.randf_range(1.3,24.)
			var h:=height_at(p.x,p.y)
			if h<water_y+.616 or _near_town_plaza(p.x,p.y,45.) or road_distance(p.x,p.y)<6.65:continue
			if normal_at(p.x,p.y).y<.743:continue
			if Vector2((p.x+86.)/52.,(p.y+179.)/37.).length()<1.:continue
			if p.distance_squared_to(Vector2(-125,18))<485.:continue
			var nearest:=INF
			for q in points:nearest=minf(nearest,p.distance_squared_to(q))
			if nearest<7.541:continue
			var burnt:=p.y< -114. and p.x> -124. and p.x<5.
			var type:=rng.randi_range(0,2)
			if nearest<18. or rng.randf()<.46:type=4
			if burnt and rng.randf()<.65:type=3
			var scale_factor:=rng.randf_range(.527,1.211)
			if type==3:scale_factor*=rng.randf_range(.49,1.02)
			var b:=Basis(Vector3.UP,rng.randf()*TAU).scaled(Vector3.ONE*scale_factor)
			if north.under_wires(p) or Cove.clear(p.x,p.y):continue
			points.append(p)
			groups[type].append(Transform3D(b,Vector3(p.x,h-.097,p.y)))
			var r:float=[.382,.322,.358,.324,.17][type]*scale_factor
			_add_cylinder_collider(colliders,Vector3(p.x,h+2.,p.y),r,4.43)
	# Self-seeded conifers in the unpaved islands and beside the service fence.
	for entry in [[-33.89,-159.146,4,.934],[-29.836,-160.176,3,.49],[-20.307,-158.87,1,.767],
		[-10.131,-163.08,4,.714],[-4.841,-169.624,0,.889],[-2.573,-182.086,3,.784],
		[-46.079,-165.881,4,1.063],[-33.641,-195.316,1,.691],[-53.249,-158.149,3,.632],
		[-48.934,-191.262,3,.691],[-34.746,-181.942,4,.562],[-40.561,-196.638,1,.526]]:
		var type:int=entry[2]
		var sc:float=entry[3]
		var base:=Vector3(entry[0],height_at(entry[0],entry[1]),entry[1])
		groups[type].append(Transform3D(Basis(Vector3.UP,base.x).scaled(Vector3.ONE*sc),base-Vector3.UP*.073))
		_add_cylinder_collider(colliders,base+Vector3.UP*1.884,(.174 if type==4 else .362)*sc,4.124)
	var pale:=ShaderMaterial.new()
	pale.shader=preload("res://shaders/aspen.gdshader")
	_bind_pbr_layer(pale,"bark","pine_bark")
	_finishes["aspen"]=pale
	var canopy:=ShaderMaterial.new()
	canopy.shader=needles.shader
	canopy.set_shader_parameter("branches",load("res://assets/textures/foliage/apple.jpg"))
	canopy.set_shader_parameter("opacity",load("res://assets/textures/foliage/apple_alpha.png"))
	canopy.set_shader_parameter("autumn",1.)
	vegetation.append(canopy)
	Cove.groves(self,groups,points,colliders)
	for i in groups.size():
		var species:=preload("res://scripts/trees.gd").new()
		var mesh:=species.fir(i,burned if i==3 else bark,needles) if i<5 else species.aspen(i-5,pale,canopy)
		var batches:={}
		for tree:Transform3D in groups[i]:
			var origin:=tree.origin
			var c:=Vector2(origin.x,origin.z)
			var tile:=Vector2i(floori(c.x/82.),floori(c.y/82.))
			if not batches.has(tile):
				var chunk:Array[Transform3D]=[]
				batches[tile]=chunk
			batches[tile].append(tree)
			var factor:=tree.basis.get_scale().y
			var pixel:=Vector2i((c+Vector2.ONE*GameData.HALF_WORLD)*512./GameData.WORLD_SIZE)
			var radius:=clampf((3.77 if i>=4 else 5.97)*factor,2.27,8.92)
			var reach:=ceili(radius)
			for x in range(-reach,reach+1):
				for y in range(-reach,reach+1):
					var a:=pixel+Vector2i(x,y)
					var f:=1.-smoothstep(.353,radius,Vector2(x,y).length())
					var old:=cover.get_pixelv(a)
					cover.set_pixelv(a,Color(maxf(f,old.r),maxf(f if i==3 else 0.,old.g),0.))
			for j in rng.randi_range(3,8):
				var q:=c+Vector2.from_angle(rng.randf()*TAU)*rng.randf_range(.519,4.792)
				if road_distance(q.x,q.y)<3.451 or _near_town_plaza(q.x,q.y,44.) or Cove.clear(q.x,q.y):continue
				var h:=height_at(q.x,q.y)
				var up:=normal_at(q.x,q.y)
				if up.y<.724 or h<water_y+.142:continue
				var posture:=_align_to_normal(up,rng.randf()*TAU)
				var t:=Transform3D(posture,Vector3(q.x,h-.022,q.y))
				var kind:=rng.randf()
				if kind<.348:
					t.basis=t.basis.scaled(Vector3.ONE*rng.randf_range(.57,1.639))
					t.origin.y+=.055
					fallen.append(t)
				elif kind<.427 and c.distance_squared_to(q)>3.1:
					t.basis=t.basis.scaled(Vector3.ONE*rng.randf_range(.682,1.065))
					stumps.append(t)
				elif kind<.641:
					t.basis=t.basis.scaled(Vector3.ONE*rng.randf_range(.197,.581))
					moss.append(t)
				elif i!=3:
					t.basis=t.basis.scaled(Vector3.ONE*rng.randf_range(.71,1.91))
					ferns.append(t)
		for chunk in batches.values():_spawn_mm("Fir" if i<5 else "Aspen",mesh,chunk,true,477. if i<5 else 342.)
	cover.generate_mipmaps()
	var floor_mask:=ImageTexture.create_from_image(cover)
	terrain_mat.set_shader_parameter("forest",floor_mask)
	meadow_mat.set_shader_parameter("forest",floor_mask)
	_bind_pbr_layer(terrain_mat,"needles","leaf_scattered_gravel")
	_spawn_model_mm("tree_stump_01",stumps,true,74.)
	_spawn_model_mm("dry_branches_medium_01",fallen,false,43.)
	_spawn_model_mm("rock_moss_set_01",moss,true,82.)

func _build_pbr_boulder_mesh() -> ArrayMesh:
	var sph := SphereMesh.new()
	sph.radius = 1.0
	sph.height = 1.65
	sph.radial_segments = 14
	sph.rings = 8
	var am := ArrayMesh.new()
	am.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, sph.get_mesh_arrays())
	var mdt := MeshDataTool.new()
	mdt.create_from_surface(am, 0)
	var fn := FastNoiseLite.new()
	fn.seed = 551
	fn.frequency = 0.85
	for i in range(mdt.get_vertex_count()):
		var v := mdt.get_vertex(i)
		var disp := 1.0 + fn.get_noise_3dv(v) * 0.34
		v *= disp
		if v.y < -0.35:
			v.y = lerpf(v.y, -0.35, 0.55)
		mdt.set_vertex(i, v)
	var out := ArrayMesh.new()
	mdt.commit_to_surface(out)
	var st := SurfaceTool.new()
	st.create_from(out, 0)
	st.generate_normals()
	st.generate_tangents()
	var final_m := st.commit()
	final_m.surface_set_material(0, _make_pbr_mat("aerial_rocks_02", Color("#9a9288"), 0.90, 0.0, Vector3(0.65, 0.65, 0.65)))
	return final_m

# =====================================================================
#  工具函数
# =====================================================================
func _near_town_plaza(x: float, z: float, r: float) -> bool:
	if absf(x-Sluice.CENTER.x)<19. and absf(z-Sluice.CENTER.y)<12.77:return true
	if x> -57. and x< -28. and z> -72. and z< -46. and absf(_jetty(x,z).y)<4.822:return true
	if x< -203. and absf(z-203.31)<9.03:return true
	if x< -90. and z>131. and _city_pad(x,z)<2.45:return true
	if x< -140. and _lane_pad(x,z)<2.43:return true
	if z< -118. and _works_pad(x,z)<4.216:return true
	if z< -172. and _fort_pad(x,z)<3.852:return true
	if x>154. and z<12. and (_station_pad(x,z)<3.69 or absf(x-226.26)<4.47):return true
	for k in ["lado", "camp", "bobu", "pass"]:
		if Vector2(x, z).distance_to(GameData.POI[k]["pos"]) < r:
			return true
	return false

func _align_to_normal(n: Vector3, yaw: float) -> Basis:
	var up := n.normalized()
	var fwd := Vector3(sin(yaw), 0.0, cos(yaw))
	var right := up.cross(fwd).normalized()
	if right.length_squared() < 0.001:
		right = Vector3.RIGHT
	fwd = right.cross(up).normalized()
	return Basis(right, up, fwd)

func _add_box(parent: Node3D, sz: Vector3, pos: Vector3, mat: Material) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	var bm := BoxMesh.new()
	bm.size = sz
	mi.mesh = bm
	mi.material_override = mat
	mi.position = pos
	parent.add_child(mi)
	return mi

func _add_cylinder_collider(body: StaticBody3D, pos: Vector3, r: float, h: float) -> void:
	var cs := CollisionShape3D.new()
	var cyl := CylinderShape3D.new()
	cyl.radius = r
	cyl.height = h
	cs.shape = cyl
	cs.position = pos
	body.add_child(cs)
	if rain_cover and is_ancestor_of(body):
		Section.trunk(rain_cover,cs.global_position,r,h,AirEffects.WIND)

func _load_tex(path: String) -> Texture2D:
	if _tex_cache.has(path):
		return _tex_cache[path]
	if ResourceLoader.exists(path):
		var t: Texture2D = load(path)
		_tex_cache[path] = t
		return t
	return null

func _find_tex(folder: String, stem: String) -> Texture2D:
	for ext in ["jpg", "png"]:
		var p := "res://assets/textures/%s/%s.%s" % [folder, stem, ext]
		if ResourceLoader.exists(p):
			return _load_tex(p)
	return null

func _bind_pbr_layer(mat: ShaderMaterial, layer: String, folder: String) -> void:
	var alb := _find_tex(folder, "albedo")
	var nor := _find_tex(folder, "normal")
	var rgh := _find_tex(folder, "roughness")
	if alb:
		mat.set_shader_parameter("tex_%s_alb" % layer, alb)
	if nor:
		mat.set_shader_parameter("tex_%s_nor" % layer, nor)
	if rgh:
		mat.set_shader_parameter("tex_%s_rgh" % layer, rgh)

func _make_pbr_mat(folder: String, tint: Color, rgh_mul: float, metallic: float, uv_sc: Vector3) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = tint
	m.albedo_texture = _find_tex(folder, "albedo")
	var nor := _find_tex(folder, "normal")
	if nor:
		m.normal_enabled = true
		m.normal_texture = nor
		m.normal_scale = 1.15
	var rgh := _find_tex(folder, "roughness")
	if rgh:
		m.roughness_texture = rgh
	m.roughness = rgh_mul
	m.metallic = metallic
	m.uv1_triplanar = true
	m.uv1_world_triplanar = false
	m.uv1_scale = uv_sc
	return m

func _find_model_scene(model_id: String) -> PackedScene:
	if _scene_cache.has(model_id):
		return _scene_cache[model_id]
	var path:="res://assets/models/%s/%s_1k.gltf"%[model_id,model_id]
	if model_id.begins_with("namaqualand_") or model_id.begins_with("rock_face_") or model_id==Landforms.STRAND:
		path="res://assets/landforms/%s/%s.gltf"%[model_id,model_id]
	if not ResourceLoader.exists(path):
		push_error("Missing world asset "+path)
		return null
	var ps:=load(path) as PackedScene
	_scene_cache[model_id]=ps
	return ps

func _porch(at:Vector3,power:float,warm:=true)->void:
	var lamp:=OmniLight3D.new()
	add_child(lamp)
	lamp.global_position=at
	lamp.light_color=Color("#ffbf77") if warm else Color("#c3e1ff")
	lamp.omni_range=12.88 if power>6. else 8.54
	lamp.omni_attenuation=1.075
	lamp.distance_fade_enabled=true
	lamp.distance_fade_begin=73.
	lamp.distance_fade_length=21.
	lamp.distance_fade_shadow=16.
	lamp.shadow_enabled=power<6.
	lamp.omni_shadow_mode=OmniLight3D.SHADOW_DUAL_PARABOLOID
	lamp.shadow_bias=.06
	lamp.light_volumetric_fog_energy=1.13
	lamp.set_meta("power",power)
	street_lights.append(lamp)

# Seat the scanned trunks on two points instead of balancing a four-metre
# log on the normal at its middle. The forked scan rests on a root and a
# broken tip. Its crown, unlike the root, fits under a half-metre step.
func _lay_trunk(trunk:Node3D,forked:bool,x:float,z:float,yaw:float,sc:float,parent:Node3D,sink:float,solid:bool)->void:
	var reach:=(1.66 if forked else 1.17)*sc
	var along:=Vector3(cos(yaw),0.,-sin(yaw))
	var side:=Vector3(sin(yaw),0.,cos(yaw))
	var low:=height_at(x-along.x*reach,z-along.z*reach)
	var high:=height_at(x+along.x*reach,z+along.z*reach)
	along.y=(high-low)/(reach*2.)
	side.y=height_at(x+side.x*.5,z+side.z*.5)-height_at(x-side.x*.5,z-side.z*.5)
	var slope:=Basis(along,side.cross(along),side).orthonormalized()
	var site:=Transform3D(slope,Vector3(x,(low+high)*.5,z))
	# Fit the collision to the two diameters. These boxes are measured in
	# the resting frame, with the bark at ground level and +X at the tip.
	var hulls:Array[AABB]=[AABB(Vector3(-1.507,0.,-.139),Vector3(3.014,.271,.278))]
	if forked:
		hulls=[AABB(Vector3(-1.834,0.,-.364),Vector3(1.153,.883,.816)),
			AABB(Vector3(-.681,0.,-.302),Vector3(2.598,.545,.473))]
	var rise:=-INF
	for hull in hulls:
		for i in 9:
			for across:float in [.0,.5,1.]:
				var at:=site*((hull.position+hull.size*Vector3(i*.125,0.,across))*sc)
				rise=maxf(rise,height_at(at.x,at.z)-at.y)
	site.origin.y+=rise+sink
	var rest:=Basis(Vector3.BACK,-.169) if forked else Basis.IDENTITY
	var foot:=Vector3(.161,-.076,0.) if forked else Vector3(-.014,-.028,-.032)
	trunk.transform=site*Transform3D(rest.scaled(Vector3.ONE*sc),-foot*sc)
	parent.add_child(trunk)
	if solid:
		var body:=StaticBody3D.new()
		body.name="TrunkCollision"
		body.transform=site
		for hull in hulls:
			var col:=CollisionShape3D.new()
			var shape:=BoxShape3D.new()
			shape.size=hull.size*sc
			col.shape=shape
			col.position=hull.get_center()*sc
			body.add_child(col)
		parent.add_child(body,true)

func _spawn_model_grounded(model_id: String, x: float, z: float, yaw: float, sc: float, parent: Node3D, sink: float = -0.04, add_col: bool = false) -> Node3D:
	var ps := _find_model_scene(model_id)
	if not ps:
		return null
	var inst := ps.instantiate() as Node3D
	if model_id.begins_with("dead_tree_trunk"):
		_lay_trunk(inst,model_id.ends_with("_02"),x,z,yaw,sc,parent,sink,add_col)
		return inst
	var y := height_at(x, z) + sink
	var n := normal_at(x, z).lerp(Vector3.UP, .45 if model_id=="street_lamp_01" else .039).normalized()
	inst.transform = Transform3D(_align_to_normal(n, yaw).scaled(Vector3.ONE * sc), Vector3(x, y, z))
	parent.add_child(inst)
	if model_id=="street_lamp_01":
		_porch(inst.to_global(Vector3(0,3.187,0)),9.654)
		for light_mesh in inst.find_children("*","MeshInstance3D"):
			for i in light_mesh.mesh.get_surface_count():
				var old:=light_mesh.mesh.surface_get_material(i) as StandardMaterial3D
				if old.resource_name.ends_with("_glass") or old.resource_name.ends_with("_bulb"):
					var glow:=old.duplicate() as StandardMaterial3D
					glow.emission_enabled=true
					glow.emission=Color("#ffce8f")
					light_mesh.set_surface_override_material(i,glow)
					lit_glass.append(glow)
	if add_col:
		var meshes:=inst.find_children("*","MeshInstance3D")
		if meshes.is_empty():
			return inst
		var bounds := AABB()
		for child in meshes:
			var box: AABB = inst.global_transform.affine_inverse()*child.global_transform*child.get_aabb()
			bounds = box if bounds.size==Vector3.ZERO else bounds.merge(box)
		# Some scans were exported well away from the file origin.
		# Anchor the object and its collider to the same footprint. The
		# lamp keeps the mast foot at its survey mark, not the shade.
		var base:=bounds.get_center()
		base.y=bounds.position.y
		if model_id=="street_lamp_01":
			base=Vector3(0.,base.y,0.)
		inst.position-=inst.basis*base
		var sb := StaticBody3D.new()
		sb.name = model_id+"Collision"
		sb.transform = Transform3D(inst.basis.orthonormalized(),inst.transform*bounds.get_center())
		var cs := CollisionShape3D.new()
		var box_shape := BoxShape3D.new()
		box_shape.size = bounds.size*sc
		cs.shape = box_shape
		sb.add_child(cs)
		parent.add_child(sb,true)
	return inst
