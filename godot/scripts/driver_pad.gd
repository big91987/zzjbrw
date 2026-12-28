extends Node
class_name DriverPad
const PlayerCamera:=preload("res://scripts/player_camera.gd")

## One local player. Keep the analogue channels continuous. Discrete choices
## enter the same viewport as keyboard commands, including on the pause screen.
const ARROWS:={
	JOY_BUTTON_DPAD_UP:KEY_UP,JOY_BUTTON_DPAD_DOWN:KEY_DOWN,
	JOY_BUTTON_DPAD_LEFT:KEY_LEFT,JOY_BUTTON_DPAD_RIGHT:KEY_RIGHT}
const SHORTCUTS:={
	JOY_BUTTON_START:KEY_ESCAPE,JOY_BUTTON_BACK:KEY_N,JOY_BUTTON_RIGHT_STICK:KEY_V,
	JOY_BUTTON_DPAD_UP:KEY_F1,JOY_BUTTON_DPAD_LEFT:KEY_TAB,JOY_BUTTON_DPAD_RIGHT:KEY_L}
const MENU:={
	JOY_BUTTON_A:KEY_ENTER,JOY_BUTTON_B:KEY_ESCAPE,JOY_BUTTON_BACK:KEY_ESCAPE,
	JOY_BUTTON_START:KEY_ESCAPE,JOY_BUTTON_LEFT_SHOULDER:KEY_LEFT,JOY_BUTTON_RIGHT_SHOULDER:KEY_RIGHT}
var game
var using:=false
var device:=-1
var buttons:={}
var raw_left:=Vector2.ZERO
var raw_right:=Vector2.ZERO
var left:=Vector2.ZERO
var right:=Vector2.ZERO
var lt:=.0
var rt:=.0
var menu_arrow:=KEY_NONE
var repeat_in:=.0
var neutral:=true
var in_menu:=false
var sending:=false
var last_gesture:=0

# Decide on press. Adding the aim button to a drag can never pull the
# trigger, nor can closing a menu turn its confirmation into a shot.
enum LeftPress { UP, LOOK, FIRE }
var left_press:=LeftPress.UP
var right_down:=false
var middle_down:=false
var fire_keys:Dictionary[Key,StringName]={}
var return_point:=Vector2.INF
var walking_heading:=INF
# Screen pixels are independent of render resolution. Share one motion
# budget across all the events delivered in the same physics tick.
const MOUSE_GAIN:=.40
var mouse_tick:=-1
var mouse_pixels:=Vector2.ZERO
var pending_pan:=Vector2.ZERO
const CENTER_AFTER:=.197
var view_hold:=-1.
var stick_hold:=.0
var motors:=Vector2.ZERO
var pulse_left:=.0
# One pending press per physical trigger. A press and release between
# physics ticks must still fire once, even at a low render frame rate.
var queued:Dictionary[StringName,float]={}

func _ready()->void:
	game=get_parent()
	process_mode=PROCESS_MODE_ALWAYS
	Input.joy_connection_changed.connect(_connection)
	get_window().window_input.connect(_mark_gesture)

# Godot 4.7.2 dispatches a gesture through both the gesture branch and
# the general path in Input::_parse_input_event_impl. Mark the original
# before the viewport transforms it into two different local events.
# Equally sized steps in the same frame must still travel independently.
func _mark_gesture(event:InputEvent)->void:
	if event is InputEventGesture:
		var id:=event.get_instance_id()
		event.set_meta(&"_repeat_gesture",id==last_gesture)
		last_gesture=id

func _connection(id:int,connected:bool)->void:
	if connected or id!=device:return
	var playing:bool=using and game._playing and not _menu() and not game._closing
	_clear()
	if playing:
		game.pause_menu.open()
		game.pause_menu.info="手柄连接已断开。重新连接或使用键鼠继续。"
		game.pause_menu.screen.queue_redraw()

# A heavy hit outlasts an overlapping gear change or machine-gun pulse.
# Hardware output is confined to the player's current pad, never a test.
func pulse(light:float,heavy:float,seconds:float)->void:
	if not using or not neutral or game._closing or _menu() or seconds<=.0:return
	var power:=Vector2(light,heavy).clampf(.0,1.)*(float(GameData.prefs.values.rumble)*.01)
	if power==Vector2.ZERO or power.length_squared()<motors.length_squared():return
	motors=power
	pulse_left=seconds
	if not Journey.testing and device in Input.get_connected_joypads():
		Input.start_joy_vibration(device,power.x,power.y,seconds)

func stop_pulse()->void:
	if pulse_left<=.0:return
	if not Journey.testing and device in Input.get_connected_joypads():
		Input.stop_joy_vibration(device)
	motors=Vector2.ZERO
	pulse_left=.0

func _exit_tree()->void:
	stop_pulse()

func _clear()->void:
	stop_pulse()
	queued.clear()
	if game.hud.arsenal.visible and game.hud.arsenal.compare:
		game.hud.arsenal._reference(false)
	using=false
	device=-1
	raw_left=Vector2.ZERO
	raw_right=Vector2.ZERO
	left=Vector2.ZERO
	right=Vector2.ZERO
	lt=.0
	rt=.0
	menu_arrow=KEY_NONE
	buttons.clear()
	view_hold=-1.
	stick_hold=.0
	neutral=true

func _menu()->bool:
	return game.hud.modal_open or game.pause_menu.visible

func _stick(value:Vector2,look:bool)->Vector2:
	var radius:float=GameData.prefs.values.deadzone*.01
	var amount:=clampf((value.length()-radius)/(1.-radius),.0,1.)
	if amount==.0:return Vector2.ZERO
	if look:amount*=.277+.723*amount
	return value.normalized()*amount

func held(button:JoyButton)->bool:
	return buttons.has(button)

func _guard()->void:
	var modal:=_menu()
	if modal!=in_menu:
		stop_pulse()
		queued.clear()
		in_menu=modal
		view_hold=-1.
		stick_hold=.0
		buttons.clear()
		menu_arrow=KEY_NONE
		# A trigger held while consulting a chart must not fire on exit.
		neutral=lt<.127 and rt<.127 and left.length()<.14
	if not neutral and lt<.127 and rt<.127 and left.length()<.14:
		neutral=true

func looking_around()->bool:
	return left_press==LeftPress.LOOK and not right_down

# A held W keeps the original direction across successive glances. Letting
# go of movement, aiming, or returning to first person adopts the new view.
func walking_course(yaw:float,moving:bool,first_person:bool)->float:
	if first_person or aim() or fire() or (not moving and not looking_around()):
		walking_heading=INF
	return yaw if is_inf(walking_heading) else walking_heading

func mouse_look()->bool:
	if not Journey.testing and not get_window().has_focus():return false
	if game.pause_menu.visible or (game.hud.modal_open and not game.hud.spyglass.visible):return false
	return GameData.prefs.values.direct_look or looking_around() or right_down or Input.is_key_pressed(KEY_ALT) or (Input.is_key_pressed(KEY_Z) and (GameData.in_tank or game.bike.occupied))

func mouse_delta(pixels:Vector2)->Vector2:
	if not mouse_look() or not pixels.is_finite():return Vector2.ZERO
	var tick:=Engine.get_physics_frames()
	if mouse_tick!=tick:
		mouse_tick=tick
		mouse_pixels=Vector2.ZERO
	var limit:=Vector2(30000.,10800.)/Engine.physics_ticks_per_second
	if not GameData.prefs.values.direct_look:limit=Vector2(INF,14400./Engine.physics_ticks_per_second)
	var end:=(mouse_pixels+pixels).clamp(-limit,limit)
	var change:=end-mouse_pixels
	mouse_pixels=end
	change.y*=float(GameData.prefs.values.vertical)*.01
	return change*MOUSE_GAIN

func _smooth_pan()->bool:
	if not GameData.prefs.values.direct_look or using or aim() or fire() or orbit():return false
	if GameData.in_tank:return game.tank.view==TankController.View.CHASE
	return not game.foot.first_person and not game.world.occupied_lift()

func mouse_pan(pixels:Vector2)->void:
	var motion:=mouse_delta(pixels)
	if motion==Vector2.ZERO:return
	if _smooth_pan():
		pending_pan+=motion
	else:
		var actor=game.tank if GameData.in_tank else game.foot
		actor.handle_mouse_motion(pending_pan+motion)
		pending_pan=Vector2.ZERO

# The viewport owns the pointer only during a deliberate look, or in
# continuous mode. Restore its local position after a temporary grab.
func update_pointer()->void:
	if mouse_look():
		if Input.mouse_mode==Input.MOUSE_MODE_CAPTURED:return
		if not GameData.prefs.values.direct_look:return_point=get_viewport().get_mouse_position()
		Input.mouse_mode=Input.MOUSE_MODE_CAPTURED
	else:
		if Input.mouse_mode!=Input.MOUSE_MODE_VISIBLE:Input.mouse_mode=Input.MOUSE_MODE_VISIBLE
		if return_point.is_finite() and not Journey.testing and get_window().has_focus():
			get_viewport().warp_mouse(return_point)
		return_point=Vector2.INF

func _cancel_triggers()->void:
	pending_pan=Vector2.ZERO
	queued.clear()
	fire_keys.clear()
	left_press=LeftPress.UP
	middle_down=false

func y_for_weapon()->bool:
	# Y is the boarding button whenever the rider is within mounting range.
	return not GameData.in_tank and not game.bike.occupied and game.foot.position.distance_to(game.tank.position)>5.5 and not game.bike.reachable()

func toggle_hand_weapon()->void:
	if GameData.in_tank or not _may_fire():return
	# A click queued during the draw must not fire after holstering.
	_cancel_triggers()
	if rt>.225:neutral=false
	GameData.weapon_drawn=not GameData.weapon_drawn
	GameData.notify_stats()

func reset_pointer()->void:
	if game.tank:game.tank.clear_drive()
	mouse_tick=-1
	_cancel_triggers()
	walking_heading=INF
	right_down=false
	update_pointer()

func _mouse_button(event:InputEventMouseButton)->void:
	var scope:bool=game.hud.spyglass.visible
	if game.pause_menu.visible or (game.hud.modal_open and not scope) or game.foot.boarding.active:return
	if scope and event.button_index!=MOUSE_BUTTON_LEFT:return
	match event.button_index:
		MOUSE_BUTTON_LEFT:
			if not event.pressed:
				left_press=LeftPress.UP
				if not movement():walking_heading=INF
			elif left_press!=LeftPress.UP:return
			elif not scope and GameData.in_tank and not _may_fire():return
			elif not scope and (right_down or GameData.prefs.values.direct_look):
				left_press=LeftPress.FIRE
				press_trigger()
			else:
				left_press=LeftPress.LOOK
				if is_inf(walking_heading):walking_heading=game.foot.cam_yaw
		MOUSE_BUTTON_RIGHT:
			right_down=event.pressed
			if right_down:walking_heading=INF
			elif looking_around():walking_heading=game.foot.cam_yaw
			if not right_down and not GameData.prefs.values.direct_look and left_press==LeftPress.FIRE:
				left_press=LeftPress.UP
		MOUSE_BUTTON_MIDDLE:
			middle_down=event.pressed and GameData.in_tank and _may_fire()
			if middle_down:press_trigger(&"mg")
		_:return
	update_pointer()
	get_viewport().set_input_as_handled()

func _input(event:InputEvent)->void:
	if sending or not game._playing or game._closing:return
	if event is InputEventGesture and event.get_meta(&"_repeat_gesture",false):
		get_viewport().set_input_as_handled()
		return
	if not (event is InputEventJoypadButton or event is InputEventJoypadMotion):
		if using and ((event is InputEventKey and event.pressed) or
				(event is InputEventMouseButton and event.pressed) or
				event is InputEventGesture or
				(event is InputEventMouseMotion and _menu() and event.screen_relative.length_squared()>9.)):
			_clear()
			_refresh_hints()
		# A resting mouse on the desk must never interrupt analogue steering.
		if using and event is InputEventMouseMotion and not _menu():
			get_viewport().set_input_as_handled()
			return
		if event is InputEventMouseButton:_mouse_button(event)
		elif event is InputEventKey and not event.echo:
			if not event.pressed:fire_keys.erase(event.keycode)
			if event.keycode in [KEY_ALT,KEY_Z,KEY_X] and GameData.in_tank and event.pressed:
				_cancel_triggers()
			if event.keycode in [KEY_ALT,KEY_Z]:update_pointer()
		return
	if event.device!=device:
		if event is InputEventJoypadMotion and absf(event.axis_value)<.28:return
		if event is InputEventJoypadButton and not event.pressed:return
		_clear()
		reset_pointer()
		device=event.device
		using=true
		_refresh_hints()
	get_viewport().set_input_as_handled()
	_guard()
	if event is InputEventJoypadMotion:
		match event.axis:
			JOY_AXIS_LEFT_X:raw_left.x=event.axis_value
			JOY_AXIS_LEFT_Y:raw_left.y=event.axis_value
			JOY_AXIS_RIGHT_X:raw_right.x=event.axis_value
			JOY_AXIS_RIGHT_Y:raw_right.y=event.axis_value
			JOY_AXIS_TRIGGER_LEFT:lt=clampf(event.axis_value,.0,1.)
			JOY_AXIS_TRIGGER_RIGHT:
				var pull:=clampf(event.axis_value,.0,1.)
				if pull>.225 and rt<=.225 and neutral:press_trigger()
				rt=pull
		left=_stick(raw_left,false)
		right=_stick(raw_right,true)
		_guard()
		return
	var button:JoyButton=event.button_index
	if not event.pressed:
		if button==JOY_BUTTON_X:
			# Commit a short tap only after the recenter/rear-view gestures
			# are ruled out, even when both edges arrive in one frame.
			if view_hold>=.0 and view_hold<CENTER_AFTER and GameData.in_tank:
				_send.call_deferred(KEY_E)
			view_hold=-1.
		if button==JOY_BUTTON_RIGHT_STICK and stick_hold>.0:
			stick_hold=.0
			if GameData.in_tank:_send.call_deferred(KEY_V)
		buttons.erase(button)
		return
	if held(button):return
	buttons[button]=true
	if button in [JOY_BUTTON_B,JOY_BUTTON_Y]:view_hold=-1.
	if button==JOY_BUTTON_X and not in_menu and (GameData.in_tank or game.bike.occupied):
		if not held(JOY_BUTTON_B) and not game.foot.boarding.active:
			view_hold=.0 if GameData.in_tank else CENTER_AFTER
		return
	if GameData.in_tank and neutral:
		if button==JOY_BUTTON_RIGHT_SHOULDER:press_trigger(&"mg")
		if button==JOY_BUTTON_LEFT_SHOULDER:press_trigger(&"se")
	if button==JOY_BUTTON_RIGHT_STICK and GameData.in_tank and not in_menu:
		stick_hold=.423
		return
	var key:=_choice(button)
	if key!=KEY_NONE:_send.call_deferred(key)

func _refresh_hints()->void:
	game.hud.conversation.refresh_hint()
	for ui in [game.hud.guide,game.hud.field_map,game.hud.arsenal,game.hud.counter,
			game.hud.dispatch,game.hud.instruments,game.hud.survey_table,game.hud.sheet,
			game.hud.paper,game.hud.spyglass,game.hud.studio,game.hud.east,game.pause_menu.screen]:
		if ui.visible:ui.queue_redraw()

func _choice(button:JoyButton)->Key:
	if _menu():
		if game.hud.studio.visible and button==JOY_BUTTON_X:return KEY_R
		if game.hud.spyglass.visible:
			if button==JOY_BUTTON_RIGHT_SHOULDER:return KEY_EQUAL
			if button==JOY_BUTTON_LEFT_SHOULDER:return KEY_MINUS
			if button==JOY_BUTTON_X:return KEY_R
		if game.hud.arsenal.visible:
			if button in [JOY_BUTTON_DPAD_LEFT,JOY_BUTTON_DPAD_RIGHT]:
				game.hud.arsenal.stage.magnify(1.127 if button==JOY_BUTTON_DPAD_RIGHT else 1./1.127)
				return KEY_NONE
			if button==JOY_BUTTON_X:return KEY_R
			if button==JOY_BUTTON_LEFT_SHOULDER:return KEY_PAGEUP
			if button==JOY_BUTTON_RIGHT_SHOULDER:return KEY_PAGEDOWN
		if game.hud.field_map.visible:
			if button==JOY_BUTTON_X:return KEY_BACKSPACE
			if button==JOY_BUTTON_RIGHT_STICK:return KEY_M
		return ARROWS.get(button,MENU.get(button,KEY_NONE))
	if lt>.268 and not game.bike.occupied and button in [JOY_BUTTON_DPAD_UP,JOY_BUTTON_DPAD_DOWN]:
		var actor=game.tank if GameData.in_tank else game.foot
		actor.handle_zoom(-.8 if button==JOY_BUTTON_DPAD_UP else .8)
		return KEY_NONE
	if SHORTCUTS.has(button):return SHORTCUTS[button]
	var tank:=GameData.in_tank
	var riding:bool=game.bike.occupied
	var walking:bool=not tank and not riding
	match button:
		JOY_BUTTON_Y:
			if y_for_weapon():return KEY_Z
			return KEY_F
		JOY_BUTTON_X:
			if walking:return KEY_E
		JOY_BUTTON_A:
			if walking:return KEY_SPACE
		JOY_BUTTON_LEFT_SHOULDER:
			if walking:return KEY_Q
		JOY_BUTTON_RIGHT_SHOULDER:
			if walking:return KEY_R
		JOY_BUTTON_DPAD_DOWN:return KEY_4 if tank else KEY_3
	return KEY_NONE

func _send(code:Key)->void:
	if game._closing or not is_inside_tree():return
	sending=true
	for down in [true,false]:
		var event:=InputEventKey.new()
		event.keycode=code
		event.physical_keycode=code
		event.pressed=down
		get_viewport().push_input(event,true)
	sending=false
	_guard()

func _physics_process(dt:float)->void:
	if game._closing:return
	if not queued.is_empty():
		if not _may_fire():
			queued.clear()
		else:
			for slot in queued.keys():
				queued[slot]-=dt
				if queued[slot]<=.0:queued.erase(slot)
	if not using:return
	_guard()
	if pulse_left>.0:
		pulse_left=maxf(.0,pulse_left-dt)
		if pulse_left==.0:motors=Vector2.ZERO
	if view_hold>=.0:
		if game.foot.boarding.active or not (GameData.in_tank or game.bike.occupied):
			view_hold=-1.
		else:view_hold=minf(CENTER_AFTER,view_hold+dt)
	if stick_hold>.0:
		if not GameData.in_tank or game.foot.boarding.active:
			stick_hold=.0
		else:
			stick_hold=maxf(.0,stick_hold-dt)
			if stick_hold==.0:_send(KEY_H)
	if not in_menu or not neutral:return
	if game.hud.spyglass.visible:return
	var key:=KEY_NONE
	if left.length()>.51:
		if absf(left.x)>absf(left.y):key=KEY_LEFT if left.x<.0 else KEY_RIGHT
		else:key=KEY_UP if left.y<.0 else KEY_DOWN
	if key==KEY_NONE:
		menu_arrow=KEY_NONE
		return
	repeat_in-=dt
	if menu_arrow!=key or repeat_in<=.0:
		repeat_in=.326 if key!=menu_arrow else .137
		menu_arrow=key
		_send(key)

func turn(dt:float)->void:
	var focus=game.tank if GameData.in_tank else game.foot
	if pending_pan!=Vector2.ZERO:
		var rest:=Vector2.ZERO
		if _smooth_pan():
			var gain:float=GameData.prefs.values.tank if GameData.in_tank or game.bike.occupied else GameData.prefs.values.foot
			var scale:=PlayerCamera.TURN_SCALE*gain*.01
			rest=PlayerCamera.pan_remainder(pending_pan*scale,dt)/scale
		focus.handle_mouse_motion(pending_pan-rest)
		pending_pan=rest
	if not using or not neutral:return
	if right:
		var rate:float=GameData.prefs.values.stick*.01
		focus.handle_mouse_motion(right*Vector2(1385.,941.)*rate*dt)
	if game.bike.occupied:
		var zoom:=float(held(JOY_BUTTON_LEFT_SHOULDER))-float(held(JOY_BUTTON_RIGHT_SHOULDER))
		if zoom!=.0:focus.handle_zoom(zoom*dt*5.33)

func movement()->Vector2:
	var keys:=Vector2(float(Input.is_key_pressed(KEY_D))-float(Input.is_key_pressed(KEY_A)),
		float(Input.is_key_pressed(KEY_S))-float(Input.is_key_pressed(KEY_W)))
	return keys if keys or not neutral else left

func sprint()->bool:
	return Input.is_key_pressed(KEY_SHIFT) or held(JOY_BUTTON_LEFT_STICK)

func braking()->bool:
	return Input.is_key_pressed(KEY_SPACE) or held(JOY_BUTTON_A)

func center_view()->bool:
	return Input.is_key_pressed(KEY_C) or view_hold>=CENTER_AFTER

func glance()->bool:
	return Input.is_key_pressed(KEY_X) or (held(JOY_BUTTON_B) and held(JOY_BUTTON_X))

func orbit()->bool:
	return glance() or Input.is_key_pressed(KEY_ALT) or (Input.is_key_pressed(KEY_Z) and (GameData.in_tank or game.bike.occupied)) or held(JOY_BUTTON_B)

func aim()->bool:
	return right_down or (neutral and lt>.268)

func _may_fire()->bool:
	if _menu() or game.foot.boarding.active:return false
	if GameData.in_tank:return not orbit() and not game.tank.orbit
	return not game.bike.occupied and not game.foot.vault.active and not game.foot.ladder.active and game.foot.swim.free_hands() and not game.world.occupied_lift()

func press_trigger(slot:=&"",key:=KEY_NONE)->void:
	if not _may_fire():return
	if slot==&"":slot=&"gun" if GameData.in_tank else &"hand"
	if key!=KEY_NONE:fire_keys[key]=slot
	var drawing:bool=slot==&"hand" and (not GameData.weapon_drawn or game.foot.weapon.drawn<game.foot.weapon.ON_TARGET)
	queued[slot]=.208 if drawing else .112

func fire(slot:=&"")->bool:
	if slot==&"":slot=&"gun" if GameData.in_tank else &"hand"
	if queued.has(slot) or fire_keys.find_key(slot)!=null:return true
	match slot:
		&"mg":return middle_down or held(JOY_BUTTON_RIGHT_SHOULDER)
		&"se":return held(JOY_BUTTON_LEFT_SHOULDER)
	return left_press==LeftPress.FIRE or (neutral and rt>.225)

func draw_requested()->bool:
	# Accelerating on a motorcycle also uses RT. A held throttle must
	# never draw a sidearm as the rider steps down.
	return queued.has(&"hand")

func consume(slot:StringName)->void:
	queued.erase(slot)

