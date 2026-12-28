extends RefCounted

## Player preferences are independent of either journey slot.
const DEFAULTS:={"direct_look":1,"view_drive":1,"vertical":40,"detail":2,"tank":100,"foot":100,"aim":100,"invert":0,"follow":1,"motion":100,"foot_fov":59,"drive_fov":57,"volume":100,"rumble":65,"stick":100,"deadzone":16}
const LIMITS:={"direct_look":[0,1,1],"view_drive":[0,1,1],"vertical":[20,120,5],"detail":[0,3,1],"tank":[25,250,5],"foot":[25,250,5],"aim":[25,200,5],
	"invert":[0,1,1],"follow":[0,1,1],"motion":[0,100,10],"foot_fov":[51,75,1],"drive_fov":[49,72,1],"volume":[0,100,5],"rumble":[0,100,5],"stick":[30,215,5],"deadzone":[5,35,1]}
var values:=DEFAULTS.duplicate()

func read(folder:String)->void:
	if folder.is_empty():return
	var config:=ConfigFile.new()
	if config.load(folder+"settings.cfg")!=OK:return
	for key in DEFAULTS:
		var v=config.get_value("controls",key,DEFAULTS[key])
		if v is int:values[key]=clampi(v,LIMITS[key][0],LIMITS[key][1])

func save(folder:String)->bool:
	if folder.is_empty():return false
	var config:=ConfigFile.new()
	for key in DEFAULTS:config.set_value("controls",key,values[key])
	return config.save(folder+"settings.cfg")==OK

func pointer(delta:Vector2,driving:bool,zoom:float)->Vector2:
	var rate:float=values.tank if driving else values.foot
	delta*=rate*.01*lerpf(1.,values.aim*.01,zoom)
	if values.invert:delta.y*=-1.
	return delta

func change(key:String,step:int)->void:
	if key=="reset":
		values=DEFAULTS.duplicate()
		return
	var bounds:Array=LIMITS[key]
	if bounds[1]==1:
		values[key]=1-values[key]
	else:
		values[key]=clampi(values[key]+bounds[2]*step,bounds[0],bounds[1])

func apply_viewport(viewport:Viewport)->void:
	var detail:int=values.detail
	viewport.screen_space_aa=Viewport.SCREEN_SPACE_AA_FXAA if detail>=2 else Viewport.SCREEN_SPACE_AA_DISABLED
	viewport.mesh_lod_threshold=[3.65,2.5,1.75,1.][detail]
	viewport.scaling_3d_scale=[.735,.883,1.,1.][detail]
	viewport.msaa_3d=Viewport.MSAA_2X if detail>=3 else Viewport.MSAA_DISABLED

func apply(world:WorldBuilder)->void:
	var detail:int=values.detail
	for env in [world.env_node.environment,world.mine.inside]:
		env.ssil_enabled=detail>=2
		env.ssr_enabled=detail>=1
		env.ssr_max_steps=[32,48,72,114][detail]
		env.volumetric_fog_enabled=detail>=1
	apply_viewport(world.get_viewport())
	world.eyes.auto_exposure_enabled=detail>=2
	world.water.resolution=[.366,.48,.62,.884][detail]
	for water in world.water.mats:
		water.set_shader_parameter("ray_steps",[0,0,12,21][detail])
	AudioServer.set_bus_volume_db(0,linear_to_db(maxf(.0001,values.volume*.01)))
