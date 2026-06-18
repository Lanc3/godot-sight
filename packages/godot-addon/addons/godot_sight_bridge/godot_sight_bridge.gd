extends Node

const PROTOCOL_VERSION := "1"

@export var bind_host := "127.0.0.1"
@export var port := 8765

var _server := TCPServer.new()
var _peers: Array[StreamPeerTCP] = []
var _poll_timer: Timer

var _capture_active := false
var _capture_name := ""
var _capture_scene := ""
var _capture_events: Array = []
var _capture_warnings: Array = []
var _capture_focus_gaps: Array = []
var _capture_last_event_ms := 0
var _capture_started_ms := 0
var _capture_focused := true
var _capture_focus_gap_start_ms := -1
var _capture_last_motion: Dictionary = {}
const _CAPTURE_MOTION_MIN_DELTA := 4.0
var _replay_active := false
var _replay_contamination_count := 0
var _replay_expected_inputs: Array = []

var _telemetry_run_id := ""
var _telemetry_started_ms := 0
var _telemetry_events: Array = []
var _telemetry_metrics: Array = []
var _telemetry_states: Array = []
const _TELEMETRY_MAX_ITEMS := 5000

var _overlay_layer: CanvasLayer
var _overlay_root: PanelContainer
var _overlay_status: Label
var _overlay_counter: Label
var _overlay_feed: Label
var _overlay_recent: Array = []
const _OVERLAY_MAX_LINES := 12
var _capture_input_total := 0
var _capture_shutdown_saved := false


func _ready() -> void:
	if Engine.is_editor_hint():
		return
	var err: Error = _server.listen(port, bind_host)
	if err != OK:
		push_error(
			"GodotSightBridge: failed to bind %s:%d (%s)"
			% [bind_host, port, error_string(err)]
		)
		return
	_poll_timer = Timer.new()
	_poll_timer.name = "SightPollTimer"
	_poll_timer.wait_time = 0.05
	_poll_timer.timeout.connect(_poll_connections)
	add_child(_poll_timer)
	_poll_timer.start()
	set_process(true)
	set_process_input(true)
	_telemetry_reset()
	print("GodotSightBridge: listening on %s:%d" % [bind_host, port])
	_build_overlay()


func _process(_delta: float) -> void:
	_poll_connections()


func _exit_tree() -> void:
	if _capture_active:
		_save_capture_shutdown_draft()
	if _poll_timer != null and is_instance_valid(_poll_timer):
		_poll_timer.stop()
	if _server.is_listening():
		_server.stop()


func _build_overlay() -> void:
	_overlay_layer = CanvasLayer.new()
	_overlay_layer.name = "SightCaptureOverlay"
	_overlay_layer.layer = 128

	_overlay_root = PanelContainer.new()
	_overlay_root.name = "SightOverlayPanel"
	_overlay_root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_overlay_root.set_anchors_preset(Control.PRESET_TOP_LEFT)
	_overlay_root.position = Vector2(16, 16)
	_overlay_root.modulate = Color(1, 1, 1, 0.92)

	var margin := MarginContainer.new()
	margin.mouse_filter = Control.MOUSE_FILTER_IGNORE
	margin.add_theme_constant_override("margin_left", 12)
	margin.add_theme_constant_override("margin_right", 12)
	margin.add_theme_constant_override("margin_top", 8)
	margin.add_theme_constant_override("margin_bottom", 8)

	var box := VBoxContainer.new()
	box.mouse_filter = Control.MOUSE_FILTER_IGNORE

	_overlay_status = Label.new()
	_overlay_status.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_overlay_counter = Label.new()
	_overlay_counter.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_overlay_feed = Label.new()
	_overlay_feed.mouse_filter = Control.MOUSE_FILTER_IGNORE

	box.add_child(_overlay_status)
	box.add_child(_overlay_counter)
	box.add_child(_overlay_feed)
	margin.add_child(box)
	_overlay_root.add_child(margin)
	_overlay_layer.add_child(_overlay_root)
	add_child(_overlay_layer)

	_overlay_show_bridge_online()


func _overlay_show_bridge_online() -> void:
	_overlay_recent = []
	if _overlay_status != null:
		_overlay_status.text = "Godot Sight: bridge online - waiting for capture"
		_overlay_status.modulate = Color(0.65, 0.85, 1.0)
	if _overlay_counter != null:
		_overlay_counter.visible = false
	if _overlay_feed != null:
		_overlay_feed.visible = false
		_overlay_feed.text = ""


func _overlay_show_capture_ready() -> void:
	_capture_input_total = 0
	_overlay_recent = []
	if _overlay_status != null:
		_overlay_status.text = "Godot Sight: capture ready - capturing input"
		_overlay_status.modulate = Color(0.55, 1.0, 0.6)
	if _overlay_counter != null:
		_overlay_counter.visible = true
		_overlay_counter.text = "Inputs captured: 0"
	if _overlay_feed != null:
		_overlay_feed.visible = true
		_overlay_feed.text = ""


func _overlay_append_input(line: String) -> void:
	_overlay_recent.append(line)
	while _overlay_recent.size() > _OVERLAY_MAX_LINES:
		_overlay_recent.pop_front()
	if _overlay_feed != null:
		_overlay_feed.text = "\n".join(_overlay_recent)
	if _overlay_counter != null:
		_overlay_counter.text = "Inputs captured: %d" % _capture_input_total


func _describe_capture_event(event: InputEvent) -> String:
	if event is InputEventKey:
		var key_event: InputEventKey = event as InputEventKey
		var label := OS.get_keycode_string(key_event.physical_keycode)
		if label == "":
			label = "key %d" % int(key_event.physical_keycode)
		return "%s key %s" % ["DOWN" if key_event.pressed else "UP", label]
	if event is InputEventMouseButton:
		var mouse_event: InputEventMouseButton = event as InputEventMouseButton
		match mouse_event.button_index:
			MOUSE_BUTTON_WHEEL_UP:
				return "wheel up"
			MOUSE_BUTTON_WHEEL_DOWN:
				return "wheel down"
			MOUSE_BUTTON_WHEEL_LEFT:
				return "wheel left"
			MOUSE_BUTTON_WHEEL_RIGHT:
				return "wheel right"
		var button_name := "left"
		if mouse_event.button_index == MOUSE_BUTTON_RIGHT:
			button_name = "right"
		elif mouse_event.button_index == MOUSE_BUTTON_MIDDLE:
			button_name = "middle"
		return "%s %s click" % ["DOWN" if mouse_event.pressed else "UP", button_name]
	return ""


func _poll_connections() -> void:
	if not _server.is_listening():
		return

	while _server.is_connection_available():
		var peer: StreamPeerTCP = _server.take_connection()
		peer.set_no_delay(true)
		_send_handshake(peer)
		_peers.append(peer)

	for peer in _peers.duplicate():
		if peer.get_status() != StreamPeerTCP.STATUS_CONNECTED:
			_peers.erase(peer)
			continue
		if peer.get_available_bytes() > 0:
			var request: String = peer.get_utf8_string(peer.get_available_bytes()).strip_edges()
			# Remove the peer before handling so an awaited request (screenshot)
			# is never re-processed while it is suspended. The handler owns the
			# disconnect once its response has been sent.
			_peers.erase(peer)
			_handle_request(peer, request)


func _send_handshake(peer: StreamPeerTCP) -> void:
	var payload: String = JSON.stringify(_handshake()) + "\n"
	peer.put_data(payload.to_utf8_buffer())


func _handshake() -> Dictionary:
	var scene := get_tree().current_scene
	return {
		"type": "hello",
		"protocol_version": PROTOCOL_VERSION,
		"project_name": ProjectSettings.get_setting("application/config/name", ""),
		"godot_version": Engine.get_version_info().get("string", ""),
		"current_scene": scene.scene_file_path if scene != null else ""
	}


func _handle_request(peer: StreamPeerTCP, request_text: String) -> void:
	var parsed: Variant = JSON.parse_string(request_text)
	if typeof(parsed) != TYPE_DICTIONARY:
		_send_response(peer, "", "failed", {}, [{"category": "parse_error", "message": "Invalid JSON request."}])
		peer.disconnect_from_host()
		return
	var request: Dictionary = parsed as Dictionary
	var method: String = String(request.get("method", ""))
	if method == "scene_tree.get":
		_send_response(peer, request.get("id", ""), "success", {"root": _serialize_node(get_tree().current_scene)}, [])
	elif method == "screenshot.capture":
		_send_response(peer, request.get("id", ""), "success", await _capture_screenshot(), [])
	elif method == "input.action":
		_send_response(peer, request.get("id", ""), "success", _input_action(request.get("params", {})), [])
	elif method == "input.mouse_click":
		_send_response(peer, request.get("id", ""), "success", _input_mouse_click(request.get("params", {})), [])
	elif method == "telemetry.get":
		_send_response(peer, request.get("id", ""), "success", _telemetry_trace(request.get("params", {})), [])
	elif method == "telemetry.clear":
		_send_response(peer, request.get("id", ""), "success", _telemetry_clear(), [])
	elif method == "telemetry.export":
		_send_response(peer, request.get("id", ""), "success", _telemetry_trace(request.get("params", {})), [])
	elif method == "playwrite.runtime.get":
		_send_response(peer, request.get("id", ""), "success", _playwrite_runtime_get(), [])
	elif method == "playwrite.replay":
		_send_response(peer, request.get("id", ""), "success", await _playwrite_replay(request.get("params", {})), [])
	elif method == "playwrite.capture.start":
		_send_response(peer, request.get("id", ""), "success", _playwrite_capture_start(request.get("params", {})), [])
	elif method == "playwrite.capture.stop":
		_send_response(peer, request.get("id", ""), "success", _playwrite_capture_stop(), [])
	else:
		_send_response(peer, request.get("id", ""), "unsupported", {}, [{"category": "runtime_error", "message": "Unsupported bridge method."}])
	peer.disconnect_from_host()


func _send_response(peer: StreamPeerTCP, id: String, status: String, data: Dictionary, errors: Array) -> void:
	var payload := JSON.stringify({"id": id, "status": status, "data": data, "errors": errors}) + "\n"
	peer.put_data(payload.to_utf8_buffer())


func _serialize_node(node: Node) -> Dictionary:
	if node == null:
		return {"name": "", "type": "", "path": "", "children": []}
	var children := []
	for child in node.get_children():
		children.append(_serialize_node(child))
	var result: Dictionary = {
		"name": node.name,
		"type": node.get_class(),
		"path": str(node.get_path()),
		"children": children
	}
	# Visibility (CanvasItem subclasses — Node2D, Control, all visible nodes).
	if node is CanvasItem:
		var ci: CanvasItem = node
		result["visible"] = ci.visible
		result["visible_in_tree"] = ci.is_visible_in_tree()
	# Spatial position (Node2D / Control). Always emit as plain floats so the
	# supervisor side doesn't need to know about Vector2.
	if node is Node2D:
		var n2d: Node2D = node
		result["position"] = {"x": n2d.position.x, "y": n2d.position.y}
		result["global_position"] = {"x": n2d.global_position.x, "y": n2d.global_position.y}
	elif node is Control:
		var ctrl: Control = node
		result["position"] = {"x": ctrl.position.x, "y": ctrl.position.y}
		result["global_position"] = {"x": ctrl.global_position.x, "y": ctrl.global_position.y}
	# Text content for any node that exposes a `text` property (Label, Button,
	# LineEdit, TextEdit, RichTextLabel, and subclasses).
	if "text" in node:
		var text_value: Variant = node.get("text")
		if typeof(text_value) == TYPE_STRING:
			result["text"] = text_value
	return result


func event(name: String, payload: Dictionary = {}) -> void:
	_telemetry_record_event(name, payload)


func metric(name: String, value: Variant, payload: Dictionary = {}) -> void:
	_telemetry_record_metric(name, value, payload)


func state(name: String, value: Variant, payload: Dictionary = {}) -> void:
	_telemetry_record_state(name, value, payload)


func telemetry_event(name: String, payload: Dictionary = {}) -> void:
	_telemetry_record_event(name, payload)


func telemetry_metric(name: String, value: Variant, payload: Dictionary = {}) -> void:
	_telemetry_record_metric(name, value, payload)


func telemetry_state(name: String, value: Variant, payload: Dictionary = {}) -> void:
	_telemetry_record_state(name, value, payload)


func _telemetry_reset() -> void:
	_telemetry_started_ms = Time.get_ticks_msec()
	_telemetry_run_id = "%d-%d" % [int(Time.get_unix_time_from_system()), _telemetry_started_ms]
	_telemetry_events = []
	_telemetry_metrics = []
	_telemetry_states = []


func _telemetry_now_ms() -> int:
	return max(Time.get_ticks_msec() - _telemetry_started_ms, 0)


func _telemetry_record_event(name: String, payload: Dictionary = {}) -> void:
	var event_name := name.strip_edges()
	if event_name == "":
		return
	_telemetry_events.append({
		"t_ms": _telemetry_now_ms(),
		"name": event_name,
		"payload": _telemetry_sanitize(payload),
	})
	_telemetry_trim()


func _telemetry_record_metric(name: String, value: Variant, payload: Dictionary = {}) -> void:
	var metric_name := name.strip_edges()
	if metric_name == "":
		return
	_telemetry_metrics.append({
		"t_ms": _telemetry_now_ms(),
		"name": metric_name,
		"value": _telemetry_sanitize(value),
		"payload": _telemetry_sanitize(payload),
	})
	_telemetry_trim()


func _telemetry_record_state(name: String, value: Variant, payload: Dictionary = {}) -> void:
	var state_name := name.strip_edges()
	if state_name == "":
		return
	_telemetry_states.append({
		"t_ms": _telemetry_now_ms(),
		"name": state_name,
		"value": _telemetry_sanitize(value),
		"payload": _telemetry_sanitize(payload),
	})
	_telemetry_trim()


func _telemetry_trace(params: Dictionary = {}) -> Dictionary:
	var session_id := String(params.get("session_id", ""))
	var experiment_id := String(params.get("experiment_id", ""))
	var trace := {
		"schema_version": "sight.telemetry_trace.v1",
		"run_id": _telemetry_run_id,
		"events": _telemetry_events.duplicate(true),
		"metrics": _telemetry_metrics.duplicate(true),
		"states": _telemetry_states.duplicate(true),
	}
	if session_id != "":
		trace["session_id"] = session_id
	if experiment_id != "":
		trace["experiment_id"] = experiment_id
	return trace


func _telemetry_clear() -> Dictionary:
	var cleared := {
		"events": _telemetry_events.size(),
		"metrics": _telemetry_metrics.size(),
		"states": _telemetry_states.size(),
	}
	_telemetry_reset()
	cleared["run_id"] = _telemetry_run_id
	return {"cleared": cleared}


func _telemetry_trim() -> void:
	while _telemetry_events.size() > _TELEMETRY_MAX_ITEMS:
		_telemetry_events.pop_front()
	while _telemetry_metrics.size() > _TELEMETRY_MAX_ITEMS:
		_telemetry_metrics.pop_front()
	while _telemetry_states.size() > _TELEMETRY_MAX_ITEMS:
		_telemetry_states.pop_front()


func _telemetry_sanitize(value: Variant) -> Variant:
	match typeof(value):
		TYPE_NIL, TYPE_BOOL, TYPE_INT, TYPE_FLOAT, TYPE_STRING:
			return value
		TYPE_VECTOR2:
			return {"x": value.x, "y": value.y}
		TYPE_VECTOR2I:
			return {"x": value.x, "y": value.y}
		TYPE_VECTOR3:
			return {"x": value.x, "y": value.y, "z": value.z}
		TYPE_VECTOR3I:
			return {"x": value.x, "y": value.y, "z": value.z}
		TYPE_COLOR:
			return {"r": value.r, "g": value.g, "b": value.b, "a": value.a}
		TYPE_DICTIONARY:
			var dict_output := {}
			for key in value.keys():
				dict_output[String(key)] = _telemetry_sanitize(value[key])
			return dict_output
		TYPE_ARRAY:
			var array_output := []
			for item in value:
				array_output.append(_telemetry_sanitize(item))
			return array_output
		_:
			return str(value)


func _input_mouse_click(params: Dictionary) -> Dictionary:
	var x_pos: float = float(params.get("x", 0))
	var y_pos: float = float(params.get("y", 0))
	var button_str: String = String(params.get("button", "left")).to_lower()
	var button_index: int = MOUSE_BUTTON_LEFT
	if button_str == "right":
		button_index = MOUSE_BUTTON_RIGHT
	elif button_str == "middle":
		button_index = MOUSE_BUTTON_MIDDLE

	var press_event: InputEventMouseButton = InputEventMouseButton.new()
	press_event.position = Vector2(x_pos, y_pos)
	press_event.global_position = Vector2(x_pos, y_pos)
	press_event.button_index = button_index
	press_event.pressed = true
	Input.parse_input_event(press_event)

	var release_event: InputEventMouseButton = InputEventMouseButton.new()
	release_event.position = Vector2(x_pos, y_pos)
	release_event.global_position = Vector2(x_pos, y_pos)
	release_event.button_index = button_index
	release_event.pressed = false
	Input.parse_input_event(release_event)

	return {
		"x": x_pos,
		"y": y_pos,
		"button": button_str,
		"accepted": true,
	}


func _capture_screenshot() -> Dictionary:
	# Hide the capture overlay so it never contaminates screenshot evidence.
	# We wait for a real engine-driven frame (frame_post_draw) instead of
	# forcing a synchronous redraw from inside the game loop, which is
	# documented to cause unexpected behavior and froze the overlay after the
	# screenshot. Awaiting the next post-draw keeps rendering healthy and
	# guarantees the captured frame no longer contains the overlay.
	var was_visible: bool = _overlay_layer != null and _overlay_layer.visible
	if was_visible:
		_overlay_layer.visible = false
		await RenderingServer.frame_post_draw
	var image := get_viewport().get_texture().get_image()
	if was_visible:
		_overlay_layer.visible = true
	var size := image.get_size()
	return {
		"image_base64": Marshalls.raw_to_base64(image.save_png_to_buffer()),
		"mime_type": "image/png",
		"width": size.x,
		"height": size.y
	}


func _input_action(params: Dictionary) -> Dictionary:
	var action := String(params.get("action", ""))
	var duration_ms := int(params.get("duration_ms", 0))
	if not InputMap.has_action(action):
		return {"action": action, "duration_ms": duration_ms, "accepted": false}
	var press_event: InputEventAction = InputEventAction.new()
	press_event.action = action
	press_event.pressed = true
	press_event.strength = 1.0
	Input.parse_input_event(press_event)

	var release_event: InputEventAction = InputEventAction.new()
	release_event.action = action
	release_event.pressed = false
	release_event.strength = 0.0
	Input.parse_input_event(release_event)
	return {"action": action, "duration_ms": duration_ms, "accepted": true}


func _playwrite_runtime_get() -> Dictionary:
	var viewport := get_viewport()
	var size := viewport.get_visible_rect().size if viewport != null else Vector2.ZERO
	var scene := get_tree().current_scene
	var current_scene := scene.scene_file_path if scene != null else ""
	return {
		"scene": current_scene,
		"replay_environment": {"viewport": {"width": size.x, "height": size.y}},
	}


func _playwrite_replay(params: Dictionary) -> Dictionary:
	var events: Array = params.get("events", [])
	var speed_multiplier: float = max(float(params.get("speed_multiplier", 1.0)), 0.01)
	_replay_active = true
	_replay_contamination_count = 0
	_replay_expected_inputs = []
	var replayed := 0
	for raw_event in events:
		if typeof(raw_event) != TYPE_DICTIONARY:
			continue
		var event: Dictionary = raw_event as Dictionary
		if "wait_ms" in event:
			var wait_ms := int(event["wait_ms"])
			if wait_ms > 0:
				var scaled_ms := int(float(wait_ms) / speed_multiplier)
				await get_tree().create_timer(float(scaled_ms) / 1000.0).timeout
			replayed += 1
		elif "mouse_click" in event:
			var click_params: Dictionary = event["mouse_click"] if event["mouse_click"] is Dictionary else {}
			_replay_mouse_click(click_params)
			replayed += 1
		elif "key" in event:
			var key_params: Dictionary = event["key"] if event["key"] is Dictionary else {}
			_replay_key(key_params)
			replayed += 1
		elif "mouse_wheel" in event:
			var wheel_params: Dictionary = event["mouse_wheel"] if event["mouse_wheel"] is Dictionary else {}
			_replay_mouse_wheel(wheel_params)
			replayed += 1
		elif "pointer_path" in event:
			var path_params: Dictionary = event["pointer_path"] if event["pointer_path"] is Dictionary else {}
			_replay_pointer_path(path_params)
			replayed += 1
	_replay_active = false
	_replay_expected_inputs = []
	return {
		"events_replayed": replayed,
		"accepted": true,
		"contamination": {
			"detected": _replay_contamination_count > 0,
			"event_count": _replay_contamination_count,
		},
	}


func _replay_mouse_click(params: Dictionary) -> void:
	var x_pos: float = float(params.get("x", 0))
	var y_pos: float = float(params.get("y", 0))
	var button_str: String = String(params.get("button", "left")).to_lower()
	var pressed: bool = bool(params.get("pressed", true))
	var button_index: int = MOUSE_BUTTON_LEFT
	if button_str == "right":
		button_index = MOUSE_BUTTON_RIGHT
	elif button_str == "middle":
		button_index = MOUSE_BUTTON_MIDDLE
	var click_event: InputEventMouseButton = InputEventMouseButton.new()
	click_event.position = Vector2(x_pos, y_pos)
	click_event.global_position = Vector2(x_pos, y_pos)
	click_event.button_index = button_index
	click_event.pressed = pressed
	_sync_replay_mouse_position(Vector2(x_pos, y_pos))
	_inject_replay_input_event(click_event)


func _replay_key(params: Dictionary) -> void:
	var key_event: InputEventKey = InputEventKey.new()
	key_event.physical_keycode = int(params.get("physical_keycode", 0))
	key_event.keycode = int(params.get("keycode", 0))
	key_event.pressed = bool(params.get("pressed", true))
	_inject_replay_input_event(key_event)


func _replay_mouse_wheel(params: Dictionary) -> void:
	var delta_x := float(params.get("delta_x", 0))
	var delta_y := float(params.get("delta_y", 0))
	var wheel_event: InputEventMouseButton = InputEventMouseButton.new()
	wheel_event.position = Vector2(float(params.get("x", 0)), float(params.get("y", 0)))
	wheel_event.global_position = wheel_event.position
	wheel_event.pressed = true
	if abs(delta_x) > abs(delta_y):
		wheel_event.button_index = MOUSE_BUTTON_WHEEL_RIGHT if delta_x >= 0 else MOUSE_BUTTON_WHEEL_LEFT
		wheel_event.factor = max(abs(delta_x), 1.0)
	else:
		wheel_event.button_index = MOUSE_BUTTON_WHEEL_DOWN if delta_y >= 0 else MOUSE_BUTTON_WHEEL_UP
		wheel_event.factor = max(abs(delta_y), 1.0)
	_sync_replay_mouse_position(wheel_event.position)
	_inject_replay_input_event(wheel_event)


func _replay_pointer_path(params: Dictionary) -> void:
	var motion_event: InputEventMouseMotion = InputEventMouseMotion.new()
	motion_event.position = Vector2(float(params.get("x", 0)), float(params.get("y", 0)))
	motion_event.global_position = motion_event.position
	if bool(params.get("drag", false)):
		motion_event.button_mask = MOUSE_BUTTON_MASK_LEFT
	_inject_replay_input_event(motion_event)


func _sync_replay_mouse_position(position: Vector2) -> void:
	# Some games respond to mouse actions by querying the viewport's current
	# mouse position instead of using event.position. Warp the viewport cursor
	# first so both input styles resolve to the recorded Playwrite coordinate.
	if get_viewport() != null:
		_expect_replay_mouse_motion(position)
		get_viewport().warp_mouse(position)
	var motion_event: InputEventMouseMotion = InputEventMouseMotion.new()
	motion_event.position = position
	motion_event.global_position = position
	_inject_replay_input_event(motion_event)


func _expect_replay_mouse_motion(position: Vector2) -> void:
	_replay_expected_inputs.append(
		{
			"type": "mouse_motion",
			"button_mask": 0,
			"x": round(position.x),
			"y": round(position.y),
		}
	)


func _inject_replay_input_event(event: InputEvent) -> void:
	_replay_expected_inputs.append(_input_event_signature(event))
	Input.parse_input_event(event)


func _input_event_signature(event: InputEvent) -> Dictionary:
	if event is InputEventMouseButton:
		var mouse_button: InputEventMouseButton = event as InputEventMouseButton
		return {
			"type": "mouse_button",
			"button_index": mouse_button.button_index,
			"pressed": mouse_button.pressed,
			"x": round(mouse_button.position.x),
			"y": round(mouse_button.position.y),
		}
	if event is InputEventMouseMotion:
		var motion: InputEventMouseMotion = event as InputEventMouseMotion
		return {
			"type": "mouse_motion",
			"button_mask": motion.button_mask,
			"x": round(motion.position.x),
			"y": round(motion.position.y),
		}
	if event is InputEventKey:
		var key_event: InputEventKey = event as InputEventKey
		return {
			"type": "key",
			"keycode": key_event.keycode,
			"physical_keycode": key_event.physical_keycode,
			"pressed": key_event.pressed,
		}
	return {"type": event.get_class()}


func _consume_expected_replay_input(event: InputEvent) -> bool:
	var signature := _input_event_signature(event)
	for index in range(_replay_expected_inputs.size()):
		if _replay_expected_inputs[index] == signature:
			_replay_expected_inputs.remove_at(index)
			return true
	return false


func _input(event: InputEvent) -> void:
	if _replay_active:
		if _consume_expected_replay_input(event):
			return
		_replay_contamination_count += 1
	if not _capture_active or not _capture_focused:
		return
	_record_capture_event(event)


func _notification(what: int) -> void:
	if what == NOTIFICATION_APPLICATION_FOCUS_OUT:
		_on_capture_focus_lost()
	elif what == NOTIFICATION_APPLICATION_FOCUS_IN:
		_on_capture_focus_regained()


func _on_capture_focus_lost() -> void:
	if not _capture_active:
		return
	_capture_focused = false
	_capture_focus_gap_start_ms = Time.get_ticks_msec()


func _on_capture_focus_regained() -> void:
	if not _capture_active or _capture_focused:
		return
	if _capture_focus_gap_start_ms >= 0:
		var duration_ms := Time.get_ticks_msec() - _capture_focus_gap_start_ms
		_capture_focus_gaps.append(
			{"start_ms": _capture_focus_gap_start_ms - _capture_started_ms, "duration_ms": duration_ms}
		)
		_capture_warnings.append("Focus gap: game window was unfocused during capture.")
		_capture_focus_gap_start_ms = -1
	_capture_focused = true


func _playwrite_capture_start(params: Dictionary) -> Dictionary:
	_capture_active = true
	_capture_name = String(params.get("name", ""))
	var scene := get_tree().current_scene
	var current_scene := scene.scene_file_path if scene != null else ""
	_capture_scene = String(params.get("scene", current_scene))
	_capture_events = []
	_capture_warnings = []
	_capture_focus_gaps = []
	_capture_started_ms = Time.get_ticks_msec()
	_capture_last_event_ms = _capture_started_ms
	_capture_focused = true
	_capture_focus_gap_start_ms = -1
	_capture_last_motion = {}
	_capture_shutdown_saved = false
	_overlay_show_capture_ready()
	return {"capturing": true, "scene": _capture_scene, "name": _capture_name}


func _playwrite_capture_stop() -> Dictionary:
	var payload := _capture_payload()
	_capture_active = false
	_capture_name = ""
	_capture_scene = ""
	_capture_events = []
	_capture_warnings = []
	_capture_focus_gaps = []
	_capture_shutdown_saved = false
	_overlay_show_bridge_online()
	return payload


func _capture_payload() -> Dictionary:
	var viewport := get_viewport()
	var size := viewport.get_visible_rect().size if viewport != null else Vector2.ZERO
	return {
		"scene": _capture_scene,
		"replay_environment": {"viewport": {"width": size.x, "height": size.y}},
		"events": _capture_events.duplicate(true),
		"warnings": _capture_warnings.duplicate(),
		"focus_gaps": _capture_focus_gaps.duplicate(true),
	}


func _capture_playwrite_document() -> Dictionary:
	var payload := _capture_payload()
	var document := {
		"schema_version": "1",
		"name": _capture_name,
		"scene": payload.get("scene", ""),
		"events": payload.get("events", []),
	}
	if payload.has("replay_environment"):
		document["replay_environment"] = payload["replay_environment"]
	var warnings: Array = payload.get("warnings", []).duplicate()
	warnings.append("Capture ended because the game exited.")
	if not warnings.is_empty():
		document["warnings"] = warnings
	var focus_gaps: Array = payload.get("focus_gaps", [])
	if not focus_gaps.is_empty():
		document["focus_gaps"] = focus_gaps
	return document


func _safe_playwrite_name(name: String) -> String:
	var allowed := "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_"
	var safe := ""
	for index in range(name.length()):
		var character := name.substr(index, 1)
		if allowed.contains(character):
			safe += character
	if safe == "":
		return "capture"
	return safe


func _save_capture_shutdown_draft() -> void:
	if _capture_shutdown_saved or _capture_name == "":
		return
	var draft_dir := ProjectSettings.globalize_path("res://.godot_sight/playwrites")
	var mkdir_error := DirAccess.make_dir_recursive_absolute(draft_dir)
	if mkdir_error != OK:
		push_error("GodotSightBridge: failed to create shutdown draft directory: %s" % error_string(mkdir_error))
		return
	var draft_path := draft_dir.path_join("%s.playwrite.yml" % _safe_playwrite_name(_capture_name))
	var draft := FileAccess.open(draft_path, FileAccess.WRITE)
	if draft == null:
		push_error("GodotSightBridge: failed to write shutdown draft: %s" % error_string(FileAccess.get_open_error()))
		return
	draft.store_string(JSON.stringify(_capture_playwrite_document()))
	draft.close()
	_capture_shutdown_saved = true


func _append_capture_wait(delta_ms: int) -> void:
	if delta_ms <= 0:
		return
	_capture_events.append({"wait_ms": delta_ms})
	_capture_last_event_ms = Time.get_ticks_msec()


func _record_capture_event(event: InputEvent) -> void:
	var now_ms := Time.get_ticks_msec()
	var delta_ms := max(now_ms - _capture_last_event_ms, 0)
	if delta_ms > 0:
		_append_capture_wait(delta_ms)

	var overlay_line := _describe_capture_event(event)
	if overlay_line != "":
		_capture_input_total += 1
		_overlay_append_input(overlay_line)

	if event is InputEventKey:
		var key_event: InputEventKey = event as InputEventKey
		_capture_events.append(
			{
				"key": {
					"physical_keycode": int(key_event.physical_keycode),
					"keycode": int(key_event.keycode),
					"key_label": OS.get_keycode_string(key_event.physical_keycode),
					"pressed": key_event.pressed,
				}
			}
		)
	elif event is InputEventMouseButton:
		var mouse_event: InputEventMouseButton = event as InputEventMouseButton
		if mouse_event.button_index in [
			MOUSE_BUTTON_WHEEL_UP,
			MOUSE_BUTTON_WHEEL_DOWN,
			MOUSE_BUTTON_WHEEL_LEFT,
			MOUSE_BUTTON_WHEEL_RIGHT,
		]:
			var delta_x := 0.0
			var delta_y := 0.0
			if mouse_event.button_index == MOUSE_BUTTON_WHEEL_UP:
				delta_y = -mouse_event.factor
			elif mouse_event.button_index == MOUSE_BUTTON_WHEEL_DOWN:
				delta_y = mouse_event.factor
			elif mouse_event.button_index == MOUSE_BUTTON_WHEEL_LEFT:
				delta_x = -mouse_event.factor
			elif mouse_event.button_index == MOUSE_BUTTON_WHEEL_RIGHT:
				delta_x = mouse_event.factor
			_capture_events.append(
				{
					"mouse_wheel": {
						"x": mouse_event.position.x,
						"y": mouse_event.position.y,
						"delta_x": delta_x,
						"delta_y": delta_y,
					}
				}
			)
		else:
			var button_name := "left"
			if mouse_event.button_index == MOUSE_BUTTON_RIGHT:
				button_name = "right"
			elif mouse_event.button_index == MOUSE_BUTTON_MIDDLE:
				button_name = "middle"
			_capture_events.append(
				{
					"mouse_click": {
						"x": mouse_event.position.x,
						"y": mouse_event.position.y,
						"button": button_name,
						"pressed": mouse_event.pressed,
					}
				}
			)
		_capture_last_motion = {}
	elif event is InputEventMouseMotion:
		var motion: InputEventMouseMotion = event as InputEventMouseMotion
		var pos := {"x": motion.position.x, "y": motion.position.y}
		if motion.button_mask != 0:
			var last_pos: Dictionary = _capture_last_motion.get("drag", pos)
			var dx: float = pos["x"] - float(last_pos.get("x", pos["x"]))
			var dy: float = pos["y"] - float(last_pos.get("y", pos["y"]))
			if sqrt(dx * dx + dy * dy) >= _CAPTURE_MOTION_MIN_DELTA:
				_capture_events.append({"pointer_path": {"x": pos["x"], "y": pos["y"], "drag": true}})
				_capture_last_motion["drag"] = pos
		else:
			var last_idle: Dictionary = _capture_last_motion.get("idle", pos)
			var idx: float = pos["x"] - float(last_idle.get("x", pos["x"]))
			var idy: float = pos["y"] - float(last_idle.get("y", pos["y"]))
			if sqrt(idx * idx + idy * idy) >= _CAPTURE_MOTION_MIN_DELTA:
				_capture_last_motion["idle"] = pos
