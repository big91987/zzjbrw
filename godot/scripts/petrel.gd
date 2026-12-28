extends Node3D

## The boat is resting on its keel. Walkable steelwork, the waterline,
## the ladder and both ends of the periscope share the same local frame.
const LADDER:=Vector3(-6.862,0,4.221)
const HEAD:=Vector3(.688,13.742,.04)
const WATCH:=Vector3(.079,.061,.04)
var rail:=Node3D.new()
var prism:Node3D
var sights:Array

func build(world:WorldBuilder)->void:
	name="Petrel"
	var at:Vector2=GameData.POI.petrel.pos
	position=Vector3(at.x,world.water_y+7.*.306,at.y)
	rotation.y=1.348
	for part in ["hull","fins","deck","tower","sail","instruments"]:
		var cabin:=world._place_structure(self,"petrel_"+part,Vector3.ZERO,.0)
		if part=="instruments":
			var fittings:=cabin.get_child(0) as MeshInstance3D
			fittings.visibility_range_end=51.
			fittings.visibility_range_end_margin=7.
	rail.name="PilotLadder"
	add_child(rail)
	rail.position=LADDER
	rail.rotation.y=PI
	preload("res://scripts/ladder.gd").install(world,rail)
	var pivot:=Node3D.new()
	pivot.name="Bearing"
	add_child(pivot)
	pivot.position=HEAD
	prism=world._place_structure(pivot,"petrel_prism",Vector3.ZERO,0.,false)
	var works:Node3D=world.get_node("OldWorld/NorthShore/works")
	sights=[
		["soundings","听潮台",world.soundings.to_global(world.soundings.MAST),5],
		["works","冷却塔",works.to_global(Vector3(-21.,37.,-12.)),2],
		["oldcity","屋顶转轮",world.city.garden.ring.global_position,6]]
	world.interactables.append({"action":"spyglass","pos":to_global(WATCH),"on_foot":true,
		"label":"转动潜望镜","radius":1.743,"optic":prism,"sights":sights})
	world._room_lamps(self,[Vector3(-3.394,2.336,0),Vector3(.212,2.329,0)],Color("#ffd49e"))
	var chart:=world._downlight(self,Vector3(-1.074,2.336,.078),Color("#bdeada"),2.48,Vector3(.811,-.718,.175))
	chart.spot_range=3.842
	var stern:=world._downlight(self,Vector3(-4.823,2.506,.084),Color("#ef813d"),2.017,Vector3(-.813,-1.,.0))
	stern.spot_angle=68.
	var pilot:=world._downlight(self,Vector3(-3.33,2.415,1.931),Color("#efb95a"),1.792,Vector3(-.749,-.468,.49))
	pilot.spot_range=7.2

func hull_gain(at:Vector3,covered:bool)->float:
	var cabin:=to_local(at)-Vector3(-1.,.5,.0)
	var distance:=maxf(absf(cabin.z)-1.68,maxf(absf(cabin.x)-3.74,absf(cabin.y)-1.12))
	return (.581 if covered else .186)*(1.-smoothstep(.0,4.78,distance))

func approach()->PackedVector2Array:
	var ramp:=preload("res://scripts/ladder.gd").approach(rail)
	var route:=PackedVector2Array(WorldBuilder.Cove.BACK_ROAD)
	for i in 37:
		var x:=-111.-4.*i
		route.append(Vector2(x,WorldBuilder.Cove.center(x)))
	route.append_array(PackedVector2Array([Vector2(-264.55,-261.34),ramp,GameData.POI.petrel.pos]))
	return route
