extends Control

## The drum on the right resolves ten metres. The mesh needle sweeps above
## this plate, so the print texture changes only as a drum or a lamp moves.
const ARC:=2.414
const LIMIT:=140.
const MID:=Vector2(256.,256.)
const MILK:=Color("#f3e4c7")
const VERMILION:=Color("#ee754b")
const INK:=Color("#151d1c")
var typeface:Font=load("res://assets/fonts/BarlowSemiCondensed-SemiBold.ttf")
var drums:=-1
var gear:=-1
var beam:=false
var stop:=false

func install(parent:Node,face_material:ShaderMaterial)->void:
	var printing:=SubViewport.new()
	printing.name="Speedometer"
	printing.size=Vector2i(512,512)
	printing.gui_disable_input=true
	printing.disable_3d=true
	printing.render_target_update_mode=SubViewport.UPDATE_DISABLED
	parent.add_child(printing)
	size=Vector2(printing.size)
	printing.add_child(self)
	face_material.set_shader_parameter("face",printing.get_texture())

func read(metres:float,transmission:int,headlight:bool,brake:bool)->void:
	var reading:=floori(metres*.1)%1000000
	if drums==reading and gear==transmission and beam==headlight and stop==brake:return
	drums=reading
	gear=transmission
	beam=headlight
	stop=brake
	queue_redraw()
	get_viewport().render_target_update_mode=SubViewport.UPDATE_ONCE

func _ink(center:Vector2,s:String,px:int,tint:Color=MILK)->void:
	var width:=typeface.get_string_size(s,HORIZONTAL_ALIGNMENT_CENTER,-1,px).x
	draw_string(typeface,center+Vector2(-width,typeface.get_ascent(px)-typeface.get_descent(px))*.5,s,HORIZONTAL_ALIGNMENT_LEFT,-1,px,tint)

func _draw()->void:
	draw_rect(Rect2(0,0,512,512),INK)
	draw_circle(MID,241.,Color("#74705d"),false,2.5,true)
	draw_arc(MID,233.,ARC*5./7.-PI*.5,ARC-PI*.5,36,VERMILION,7.,true)
	for step in 29:
		var arm:=Vector2.UP.rotated(lerpf(-ARC,ARC,step/28.))
		var major:=step%4==0
		var tint:=MILK if step<24 else VERMILION
		draw_line(MID+arm*229.,MID+arm*(197. if major else 213.),tint,6. if major else 3.,true)
		if major:_ink(MID+arm*166.,str(step*5),38,tint)
	_ink(Vector2(256,173),"km/h",33)
	draw_rect(Rect2(153,303,206,59),Color("#645d4b"))
	draw_rect(Rect2(156,306,200,53),Color("#080b0a"))
	var digits:="%06d"%maxi(drums,0)
	for i in 6:
		var x:=161.+i*32.
		draw_rect(Rect2(x,309.,30.,47.),MILK if i<4 else VERMILION)
		_ink(Vector2(x+15.,332.),digits[i],38,INK)
	for x in [193.,256.,319.]:
		draw_circle(Vector2(x,422.),26.,Color("#686962"))
		draw_circle(Vector2(x,422.),23.,Color("#0b1111"))
	_ink(Vector2(256,422),"N" if gear==0 else ("R" if gear<0 else str(gear)),36,Color("#85dc9c") if gear==0 else MILK)
	draw_circle(Vector2(193,422),15.,Color("#ff5128") if stop else Color("#65271d"))
	draw_circle(Vector2(319,422),15.,Color("#73ceff") if beam else Color("#22415b"))

