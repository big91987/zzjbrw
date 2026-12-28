extends Node3D

## One last batch remains in the bin. The counterweight hoists the screened
## iron to the gallery and waits there, including across a save and reload.
const START:=Vector3(-4.918,1.147,-3.698)
const TOP:=4.71
const DONE:=9.708
const AXLE:=Vector3(2.211,3.651,-5.467)
const BRONZE:=Color("#ffc185")
var drum:Node3D
var gear:Node3D
var lever:Node3D
var needle:MeshInstance3D
var bucket:Node3D
var ore:Node3D
var ropes:Array[MeshInstance3D]=[]
var panel:Dictionary
var claim:Dictionary
var elapsed:=-1.
var drive:=AudioStreamPlayer3D.new()
var dust:GPUParticles3D

func build(world:WorldBuilder)->void:
	name="Mill"
	position=Vector3(-7.568,0,-7.149)
	world._place_structure(self,"concentrator",Vector3.ZERO,0.)
	# The barrel rotates inside a fixed guard. Only the shells, not the
	# collision on the stationary outer diameter, turn with the gear train.
	var support:=Basis(Vector3.BACK,.0713)*Basis(Vector3.UP,PI*.5)
	var driven:=world._place_structure(self,"trommel",AXLE,.0)
	driven.basis=support
	drum=driven.get_child(0)
	gear=world._place_structure(self,"mill_pinion",AXLE+support*Vector3(0,-2.763,-3.124),.0,false)
	gear.basis=support
	lever=world._place_structure(self,"dressing_lever",Vector3(1.995,5.587,-2.545),.0,false)
	needle=MeshInstance3D.new()
	var hand:=BoxMesh.new()
	hand.size=Vector3(.013,.119,.012)
	hand.material=world._finishes.stripe
	needle.mesh=hand
	needle.position=Vector3(2.599,5.791,-2.511)
	add_child(needle)
	bucket=world._place_structure(self,"weigh_bucket",START,.0,false)
	ore=world._place_structure(bucket,"red_ore",Vector3.ZERO,.0,false)
	var cable:=CylinderMesh.new()
	cable.top_radius=.018
	cable.bottom_radius=.018
	cable.height=1.
	cable.radial_segments=6
	cable.rings=1
	cable.material=world._finishes.iron
	for side in [-1,1]:
		var rope:=MeshInstance3D.new()
		rope.mesh=cable
		add_child(rope)
		rope.position=START+Vector3.RIGHT*side*.561
		ropes.append(rope)
	drive.position=AXLE+Vector3.LEFT*.717
	drive.unit_size=6.11
	drive.max_distance=57.
	drive.stream=load("res://assets/ambience/trommel.ogg")
	add_child(drive)
	world._room_lamps(self,[Vector3(.154,7.348,-3.512),Vector3(-5.136,6.752,-2.871)],BRONZE)
	world._room_lamps(self,[Vector3(-7.713,3.649,.871),Vector3(.024,3.473,-1.186)],Color("#e7e6cf"))
	panel={"action":"mill","label":"启动选矿滚筒","on_foot":true,"pos":to_global(Vector3(2.201,4.431,-2.138)),"radius":1.94}
	claim={"action":"ore","label":"","on_foot":true,"pos":to_global(Vector3(-4.93,4.431,-2.693)),"radius":1.965}
	world.interactables.append(panel)
	world.interactables.append(claim)
	_rest()

func _position_bucket(y:float)->void:
	bucket.position.y=y
	for rope in ropes:
		rope.scale.y=6.91-y-.614
		rope.position.y=6.91-rope.scale.y*.5

func _rest()->void:
	elapsed=-1.
	lever.rotation.x=-.917
	needle.rotation.z=1.882
	var state=GameData.flags.get("ore")
	_position_bucket(START.y if state==null else TOP)
	ore.visible=state=="bucket"
	panel.label="启动选矿滚筒" if state==null else ""
	claim.label="收下赤铁精矿" if ore.visible else ""
	if dust:dust.emitting=false
	set_process(false)

func start(hud:HudController)->void:
	if GameData.flags.has("ore"):return
	if not GameData.flags.has("reserve"):
		hud.show_toast("控制柜没电。先接通拉多南井救护站的备用电源。")
		return
	GameData.flags.ore="bucket"
	elapsed=.0
	panel.label=""
	drive.play()
	set_process(true)
	hud.show_toast("滚筒开始转动，等左边的料斗升上来。")

func collect(hud:HudController)->void:
	if elapsed>=.0 or not ore.visible:return
	GameData.flags.ore="carried"
	_rest()
	SoundEngine.play_sfx("click",-7.)
	hud.show_banner("赤铁精矿","带到拉多战车零件铺后面的铸造间，能抵一包装甲片。",BRONZE)

func _process(dt:float)->void:
	elapsed+=dt
	if elapsed>=DONE:
		_rest()
		return
	var speed:=smoothstep(.214,2.184,elapsed)*(1.-smoothstep(7.941,DONE,elapsed))
	var turn:=dt*1.774*speed
	drum.rotate_object_local(Vector3.BACK,turn)
	gear.rotate_object_local(Vector3.BACK,-turn*4.)
	lever.rotation.x=-.917+1.43*smoothstep(.0,.319,elapsed)*(1.-smoothstep(8.611,DONE,elapsed))
	needle.rotation.z=1.882-speed*(3.141+.175*sin(elapsed*19.23))
	ore.visible=elapsed>3.3
	dust.emitting=elapsed>1.19 and elapsed<5.83
	_position_bucket(lerpf(START.y,TOP,smoothstep(5.558,DONE-.112,elapsed)))
