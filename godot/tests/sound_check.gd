extends SceneTree

## Exercise the engine's mix with the shipped shutter, no hardware output.
## A dry control before and after the wet pass catches a tail that sticks.
func _initialize()->void:
	check.call_deferred()

func check()->void:
	if AudioServer.get_driver_name()!="Dummy":
		push_error("Use --headless --audio-driver Dummy for sound checks")
		quit(1)
		return
	var sound=root.get_node("SoundEngine")
	var capture:=AudioEffectCapture.new()
	capture.buffer_length=2.
	AudioServer.add_bus_effect(sound._room_bus,capture)
	var player:=AudioStreamPlayer.new()
	player.bus=sound.ROOM
	player.stream=sound._streams.shutter
	root.add_child(player)
	var failures:=0
	var rate:=AudioServer.get_mix_rate()
	var cutoff:=ceili(rate*(player.stream.get_length()+.012))
	for reflective in [false,true,false]:
		AudioServer.set_bus_effect_enabled(sound._room_bus,0,reflective)
		sound.room.room_size=.57
		sound.room.damping=.365
		sound.room.wet=.196 if reflective else .0
		capture.clear_buffer()
		player.play()
		var deadline:=Time.get_ticks_msec()+9500
		while capture.get_frames_available()<rate*.76 and Time.get_ticks_msec()<deadline:
			await create_timer(.03).timeout
		var buffer:=capture.get_buffer(capture.get_frames_available())
		var peak:=.0
		var tail:=.0
		var start:=-1
		for i in buffer.size():
			var v:=absf(buffer[i].x)
			peak=maxf(peak,v)
			if start<0 and v>.005:start=i
			if start!=-1 and i>=start+cutoff:tail=maxf(tail,v)
		if start<0 or peak<.1 or peak>.99 or buffer.size()-start<cutoff+2048:failures+=1
		if (tail<.0002 if reflective else tail>.0001):failures+=1
		print("SHUTTER reflected=",reflective," frames=",buffer.size()," peak=",peak," tail=",tail)
		player.stop()
	AudioServer.remove_bus_effect(sound._room_bus,1)
	player.free()
	print("SOUND failures=",failures)
	quit(1 if failures else 0)

