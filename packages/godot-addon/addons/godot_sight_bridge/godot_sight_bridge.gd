extends Node

const PROTOCOL_VERSION := "1"

@export var bind_host := "127.0.0.1"
@export var port := 8765

var _server := TCPServer.new()
var _peers: Array[StreamPeerTCP] = []
var _poll_timer: Timer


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
	print("GodotSightBridge: listening on %s:%d" % [bind_host, port])


func _process(_delta: float) -> void:
	_poll_connections()


func _exit_tree() -> void:
	if _poll_timer != null and is_instance_valid(_poll_timer):
		_poll_timer.stop()
	if _server.is_listening():
		_server.stop()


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
			_handle_request(peer, request)
			peer.disconnect_from_host()
			_peers.erase(peer)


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
		return
	var request: Dictionary = parsed as Dictionary
	var method: String = String(request.get("method", ""))
	if method == "scene_tree.get":
		_send_response(peer, request.get("id", ""), "success", {"root": _serialize_node(get_tree().current_scene)}, [])
	elif method == "screenshot.capture":
		_send_response(peer, request.get("id", ""), "success", _capture_screenshot(), [])
	elif method == "input.action":
		_send_response(peer, request.get("id", ""), "success", _input_action(request.get("params", {})), [])
	elif method == "input.mouse_click":
		_send_response(peer, request.get("id", ""), "success", _input_mouse_click(request.get("params", {})), [])
	else:
		_send_response(peer, request.get("id", ""), "unsupported", {}, [{"category": "runtime_error", "message": "Unsupported bridge method."}])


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
	var image := get_viewport().get_texture().get_image()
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
	Input.action_press(action)
	Input.action_release(action)
	return {"action": action, "duration_ms": duration_ms, "accepted": true}
