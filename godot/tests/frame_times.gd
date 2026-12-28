extends RefCounted

## Measure intervals between completed render submissions. The tree can keep
## ticking while a covered window draws nothing. These are not GPU timestamps.
var samples:Array[int]=[]
var previous:=0

func start()->void:
	samples.clear()
	previous=0
	RenderingServer.frame_post_draw.connect(_drawn)

func _drawn()->void:
	var now:=Time.get_ticks_usec()
	if previous>0:samples.append(now-previous)
	previous=now

func finish(label:String,viewport:Viewport)->int:
	RenderingServer.frame_post_draw.disconnect(_drawn)
	var n:=samples.size()
	if n==0:return 0
	samples.sort()
	print(label," n=",n," median=",samples[n>>1]*.001," p95=",samples[ceili(n*.95)-1]*.001,
		" pixels=",viewport.get_texture().get_size()," scale=",viewport.scaling_3d_scale,
		" texture_bytes=",RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TEXTURE_MEM_USED))
	return n
