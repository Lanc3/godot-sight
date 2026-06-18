extends Node2D

const MOVE_SPEED := 240.0
const ACCELERATION := 1200.0
const DECELERATION := 1500.0
const AIM_TURN_SPEED := 18.0
const AIM_LINE_LENGTH := 76.0
const FIRE_LINE_LENGTH := 116.0
const FIRE_FLASH_SECONDS := 0.14
const PLAYER_MARGIN := 28.0
const XP_REQUIRED := 3
const XP_PICKUP_RADIUS := 200.0
const ENEMY_HIT_RADIUS := 42.0
const WAVE_SPAWNS := [
	[
		Vector2(276, 96),
		Vector2(344, 144),
		Vector2(412, 96),
	],
	[
		Vector2(276, 236),
		Vector2(344, 276),
		Vector2(412, 236),
		Vector2(480, 276),
	],
]
const UPGRADE_CHOICES_PER_LEVEL := 3
const UPGRADE_CARD_POOL := [
	{"name": "Rapid Barrel", "summary": "+1 weapon damage", "damage_bonus": 1},
	{"name": "Heavy Rounds", "summary": "+1 knockback", "damage_bonus": 0},
	{"name": "Piercing Shot", "summary": "shots pierce one enemy", "damage_bonus": 0},
	{"name": "Split Chamber", "summary": "+1 side shot", "damage_bonus": 0},
	{"name": "Hot Core", "summary": "+1 burn damage", "damage_bonus": 1},
	{"name": "Cold Snap", "summary": "slow enemies", "damage_bonus": 0},
	{"name": "Chain Spark", "summary": "hits arc nearby", "damage_bonus": 0},
	{"name": "Vampire Cell", "summary": "heal on clear", "damage_bonus": 0},
	{"name": "Lucky Magazine", "summary": "bonus critical chance", "damage_bonus": 0},
	{"name": "Magnet Coil", "summary": "larger pickup radius", "damage_bonus": 0},
	{"name": "Scope Lens", "summary": "longer aim line", "damage_bonus": 0},
	{"name": "Echo Trigger", "summary": "repeat every third shot", "damage_bonus": 0},
	{"name": "Charge Capacitor", "summary": "hold for power", "damage_bonus": 1},
	{"name": "Frag Shell", "summary": "small area burst", "damage_bonus": 0},
	{"name": "Phase Round", "summary": "ignore armor", "damage_bonus": 0},
	{"name": "Kinetic Stock", "summary": "move faster after firing", "damage_bonus": 0},
	{"name": "Overclock", "summary": "faster fire feedback", "damage_bonus": 0},
	{"name": "Shield Tap", "summary": "first hit grants shield", "damage_bonus": 0},
	{"name": "Marked Target", "summary": "bonus damage to marked enemies", "damage_bonus": 1},
	{"name": "Final Fuse", "summary": "low-health burst", "damage_bonus": 1},
]

@onready var status_label: Label = $HUD/StatusLabel
@onready var aim_label: Label = $HUD/AimLabel
@onready var fire_label: Label = $HUD/FireLabel
@onready var xp_label: Label = $HUD/XPLabel
@onready var level_label: Label = $HUD/LevelLabel
@onready var weapon_label: Label = $HUD/WeaponLabel
@onready var upgrade_count_label: Label = $HUD/UpgradeCountLabel
@onready var wave_label: Label = $HUD/WaveLabel
@onready var upgrade_deck_label: Label = $HUD/UpgradeDeckLabel
@onready var upgrade_panel: Control = $HUD/UpgradePanel
@onready var upgrade_title: Label = $HUD/UpgradePanel/Title
@onready var upgrade_card_labels: Array[Label] = [
	$HUD/UpgradePanel/Card1,
	$HUD/UpgradePanel/Card2,
	$HUD/UpgradePanel/Card3,
]
@onready var player_marker: Sprite2D = $PlayerMarker
@onready var aim_line: Line2D = $AimLine
@onready var fire_pulse: Line2D = $FirePulse
@onready var aim_reticle: Sprite2D = $AimReticle
@onready var enemies_root: Node2D = $Enemies
@onready var xp_root: Node2D = $XPDrops

var velocity := Vector2.ZERO
var aim_position := Vector2(240, 180)
var shots_fired := 0
var xp_current := 0
var xp_total := 0
var player_level := 1
var current_wave := 1
var weapon_damage := 1
var awaiting_upgrade_choice := false
var upgrade_options: Array[Dictionary] = []
var chosen_upgrades: Array[Dictionary] = []
var has_moved := false
var fire_flash_time := 0.0
var last_move_direction := Vector2.RIGHT
var movement_logged := false
var aim_logged := false
var initial_player_position := Vector2.ZERO
var enemies: Array[Dictionary] = []
var xp_drops: Array[Dictionary] = []


func _ready() -> void:
	initial_player_position = player_marker.position
	aim_position = player_marker.global_position + Vector2.RIGHT * AIM_LINE_LENGTH
	fire_pulse.visible = false
	_update_upgrade_panel_idle()
	_emit_telemetry_event("upgrade_pool_created", {"count": UPGRADE_CARD_POOL.size()})
	_emit_telemetry_metric("upgrade_pool_size", UPGRADE_CARD_POOL.size())
	_emit_telemetry_metric("weapon_damage", weapon_damage)
	_spawn_enemy_wave()
	_emit_telemetry_event("experiment_started", {"scene": "res://main.tscn"})
	_emit_telemetry_state("combat_phase", "ready")
	_emit_telemetry_state("progression_state", "level_1")
	_update_visuals(0.0)
	_update_hud()
	print(
		"TwinStickEvidence: ready player=%s aim=%s"
		% [_format_vector_precise(player_marker.position), _format_vector_precise(aim_position)]
	)


func _input(event: InputEvent) -> void:
	if event is InputEventMouseMotion:
		var motion_event: InputEventMouseMotion = event
		_set_aim_position(motion_event.position)
	elif event is InputEventMouseButton:
		var mouse_event: InputEventMouseButton = event
		_set_aim_position(mouse_event.position)
		if mouse_event.button_index == MOUSE_BUTTON_LEFT and mouse_event.pressed:
			_try_choose_upgrade(mouse_event.position)
		if mouse_event.button_index == MOUSE_BUTTON_RIGHT and mouse_event.pressed:
			_fire()


func _physics_process(delta: float) -> void:
	var mouse_position := get_global_mouse_position()
	if _is_point_in_viewport(mouse_position):
		aim_position = mouse_position

	var input_direction := _read_move_direction()
	var target_velocity := input_direction * MOVE_SPEED
	var acceleration := ACCELERATION if input_direction != Vector2.ZERO else DECELERATION
	velocity = velocity.move_toward(target_velocity, acceleration * delta)

	if velocity.length() > 0.5:
		var before_position := player_marker.position
		player_marker.position += velocity * delta
		_clamp_player_to_viewport()
		if player_marker.position.distance_to(before_position) > 0.1:
			has_moved = true
			var displacement := player_marker.position.distance_to(initial_player_position)
			if not movement_logged and displacement >= 8.0:
				movement_logged = true
				_emit_telemetry_event("mechanic_triggered", {"mechanic": "movement"})
				_emit_telemetry_event(
					"player_position_changed",
					{
						"position": player_marker.position,
						"displacement": displacement,
					}
				)
				_emit_telemetry_event("movement_feedback_shown", {"hud": "Moved: yes"})
				_emit_telemetry_metric("player_speed", velocity.length())
				_emit_telemetry_state("movement_state", "moving")
				print(
					"TwinStickEvidence: moved player=%s displacement=%.1f velocity=%s"
					% [
						_format_vector_precise(player_marker.position),
						displacement,
						_format_vector_precise(velocity),
					]
				)

	if input_direction != Vector2.ZERO:
		last_move_direction = input_direction

	if fire_flash_time > 0.0:
		fire_flash_time = maxf(fire_flash_time - delta, 0.0)

	_update_xp_pickups()
	_update_visuals(delta)
	_update_hud()


func _read_move_direction() -> Vector2:
	var direction := Vector2.ZERO
	if Input.is_physical_key_pressed(KEY_A):
		direction.x -= 1.0
	if Input.is_physical_key_pressed(KEY_D):
		direction.x += 1.0
	if Input.is_physical_key_pressed(KEY_W):
		direction.y -= 1.0
	if Input.is_physical_key_pressed(KEY_S):
		direction.y += 1.0
	return direction.normalized() if direction.length_squared() > 1.0 else direction


func _fire() -> void:
	shots_fired += 1
	fire_flash_time = FIRE_FLASH_SECONDS
	fire_pulse.visible = true
	_emit_telemetry_event("mechanic_triggered", {"mechanic": "fire", "shots": shots_fired})
	_emit_telemetry_event("right_click_fired", {"shots": shots_fired, "aim": aim_position})
	_emit_telemetry_event("feedback_shown", {"feedback": "fire_pulse", "shots": shots_fired})
	_emit_telemetry_event("shot_feedback_visible", {"shots": shots_fired})
	_emit_telemetry_state("combat_phase", "firing_feedback")
	_damage_enemy_at_aim()
	print("TwinStickEvidence: fire shots=%d aim=%s" % [shots_fired, _format_vector_precise(aim_position)])


func _update_visuals(delta: float) -> void:
	var aim_vector := aim_position - player_marker.global_position
	if aim_vector.length_squared() < 4.0:
		aim_vector = last_move_direction

	var aim_direction := aim_vector.normalized()
	var target_angle := aim_direction.angle()
	if delta <= 0.0:
		player_marker.rotation = target_angle
	else:
		player_marker.rotation = lerp_angle(
			player_marker.rotation,
			target_angle,
			minf(AIM_TURN_SPEED * delta, 1.0)
		)

	aim_line.points = PackedVector2Array([
		player_marker.position,
		player_marker.position + aim_direction * AIM_LINE_LENGTH,
	])
	aim_reticle.position = aim_position
	aim_reticle.rotation += 2.5 * delta

	fire_pulse.points = PackedVector2Array([
		player_marker.position,
		player_marker.position + aim_direction * FIRE_LINE_LENGTH,
	])
	fire_pulse.visible = fire_flash_time > 0.0
	fire_pulse.modulate.a = clampf(fire_flash_time / FIRE_FLASH_SECONDS, 0.0, 1.0)


func _update_hud() -> void:
	status_label.text = "Twin-stick ready | Moved: %s | Speed: %d" % [
		"yes" if has_moved else "no",
		roundi(velocity.length()),
	]
	aim_label.text = "Aim: %d,%d" % [roundi(aim_position.x), roundi(aim_position.y)]
	fire_label.text = "Shots: %d" % shots_fired
	xp_label.text = "XP: %d/%d | Total: %d" % [xp_current, XP_REQUIRED, xp_total]
	level_label.text = "Level: %d" % player_level
	weapon_label.text = "Weapon: Blaster | Damage: %d" % weapon_damage
	upgrade_count_label.text = "Upgrades: %d" % chosen_upgrades.size()
	wave_label.text = "Wave: %d | Enemies: %d" % [current_wave, _alive_enemies_in_wave(current_wave)]
	upgrade_deck_label.text = "Upgrade pool: %d" % UPGRADE_CARD_POOL.size()


func _spawn_enemy_wave() -> void:
	var wave_index := clampi(current_wave - 1, 0, WAVE_SPAWNS.size() - 1)
	var spawns: Array = WAVE_SPAWNS[wave_index]
	for index in range(spawns.size()):
		_spawn_enemy(enemies.size() + 1, spawns[index], 1)
	_emit_telemetry_event("enemy_wave_spawned", {"wave": current_wave, "count": spawns.size()})
	_emit_telemetry_event("enemy_wave_started", {"wave": current_wave, "count": spawns.size()})
	_emit_telemetry_metric("current_wave", current_wave)
	_emit_telemetry_state("wave_state", "active")
	_update_hud()


func _spawn_enemy(enemy_index: int, spawn_position: Vector2, max_hp: int) -> void:
	var enemy_node := Node2D.new()
	enemy_node.name = "Enemy%02d" % enemy_index
	enemy_node.position = spawn_position

	var body := Sprite2D.new()
	body.name = "Body"
	body.texture = player_marker.texture
	body.modulate = Color(1.0, 0.22, 0.18, 0.9)
	body.scale = Vector2(0.18, 0.18)
	enemy_node.add_child(body)

	var health_back := Line2D.new()
	health_back.name = "HealthBack"
	health_back.width = 5.0
	health_back.default_color = Color(0.18, 0.05, 0.05, 0.88)
	health_back.points = PackedVector2Array([Vector2(-30, -28), Vector2(30, -28)])
	enemy_node.add_child(health_back)

	var health_bar := Line2D.new()
	health_bar.name = "HealthBar"
	health_bar.width = 5.0
	health_bar.default_color = Color(0.15, 0.9, 0.28, 0.95)
	enemy_node.add_child(health_bar)

	var health_text := Label.new()
	health_text.name = "HealthText"
	health_text.position = Vector2(-46, -58)
	enemy_node.add_child(health_text)

	enemies_root.add_child(enemy_node)
	var enemy := {
		"node": enemy_node,
		"body": body,
		"health_bar": health_bar,
		"health_text": health_text,
		"hp": max_hp,
		"max_hp": max_hp,
		"alive": true,
		"wave": current_wave,
	}
	enemies.append(enemy)
	_update_enemy_visual(enemy)


func _damage_enemy_at_aim() -> void:
	var enemy := _find_enemy_at_aim()
	if enemy.is_empty():
		_emit_telemetry_event("enemy_shot_missed", {"aim": aim_position})
		return

	enemy["hp"] = max(int(enemy["hp"]) - weapon_damage, 0)
	_emit_telemetry_event(
		"enemy_hit",
		{
			"enemy": (enemy["node"] as Node2D).name,
			"hp_after": enemy["hp"],
			"weapon_damage": weapon_damage,
			"aim": aim_position,
		}
	)
	if int(enemy["hp"]) <= 0 and bool(enemy["alive"]):
		enemy["alive"] = false
		_emit_telemetry_event("enemy_defeated", {"enemy": (enemy["node"] as Node2D).name})
		_spawn_xp_drop((enemy["node"] as Node2D).global_position)
	_update_enemy_visual(enemy)
	_check_wave_completed()


func _find_enemy_at_aim() -> Dictionary:
	var best_enemy: Dictionary = {}
	var best_distance := INF
	for enemy in enemies:
		if not bool(enemy.get("alive", false)):
			continue
		var enemy_node: Node2D = enemy["node"]
		var distance := enemy_node.global_position.distance_to(aim_position)
		if distance <= ENEMY_HIT_RADIUS and distance < best_distance:
			best_enemy = enemy
			best_distance = distance
	return best_enemy


func _update_enemy_visual(enemy: Dictionary) -> void:
	var node: Node2D = enemy["node"]
	var body: Sprite2D = enemy["body"]
	var health_bar: Line2D = enemy["health_bar"]
	var health_text: Label = enemy["health_text"]
	var hp := int(enemy["hp"])
	var max_hp := int(enemy["max_hp"])
	var ratio := float(hp) / float(max_hp)
	health_bar.points = PackedVector2Array([Vector2(-30, -28), Vector2(-30 + 60.0 * ratio, -28)])
	if bool(enemy["alive"]):
		body.modulate = Color(1.0, 0.22, 0.18, 0.9)
		health_text.text = "Enemy HP: %d/%d" % [hp, max_hp]
	else:
		body.modulate = Color(0.35, 0.35, 0.35, 0.65)
		health_text.text = "Defeated"
		node.scale = Vector2(0.9, 0.9)


func _spawn_xp_drop(drop_position: Vector2) -> void:
	var drop_node := Node2D.new()
	drop_node.name = "XPDrop%02d" % (xp_drops.size() + 1)
	drop_node.global_position = drop_position

	var sprite := Sprite2D.new()
	sprite.name = "Orb"
	sprite.texture = player_marker.texture
	sprite.modulate = Color(0.35, 1.0, 0.25, 0.9)
	sprite.scale = Vector2(0.09, 0.09)
	drop_node.add_child(sprite)

	var text := Label.new()
	text.name = "XPText"
	text.position = Vector2(-26, -34)
	text.text = "XP +1"
	drop_node.add_child(text)

	xp_root.add_child(drop_node)
	xp_drops.append({"node": drop_node, "sprite": sprite, "text": text, "value": 1, "collected": false})
	_emit_telemetry_event("xp_drop_spawned", {"drop": drop_node.name, "position": drop_position})


func _update_xp_pickups() -> void:
	for drop in xp_drops:
		if bool(drop.get("collected", false)):
			continue
		var drop_node: Node2D = drop["node"]
		if drop_node.global_position.distance_to(player_marker.global_position) <= XP_PICKUP_RADIUS:
			_collect_xp_drop(drop)


func _collect_xp_drop(drop: Dictionary) -> void:
	drop["collected"] = true
	var sprite: Sprite2D = drop["sprite"]
	var text: Label = drop["text"]
	sprite.modulate = Color(0.95, 1.0, 0.25, 0.55)
	text.text = "collected"
	xp_current += int(drop["value"])
	xp_total += int(drop["value"])
	_emit_telemetry_event(
		"xp_picked_up",
		{
			"xp_current": xp_current,
			"xp_total": xp_total,
		}
	)
	_emit_telemetry_metric("xp_total", xp_total)
	if xp_current >= XP_REQUIRED:
		xp_current -= XP_REQUIRED
		player_level += 1
		_emit_telemetry_event("player_leveled_up", {"level": player_level, "xp_total": xp_total})
		_emit_telemetry_metric("player_level", player_level)
		_emit_telemetry_state("progression_state", "level_up")
		_present_upgrade_choices()
	_update_hud()


func _present_upgrade_choices() -> void:
	awaiting_upgrade_choice = true
	upgrade_options = _upgrade_choices_for_level(player_level)
	upgrade_title.text = "Choose 1 of 3 weapon upgrades"
	for index in range(upgrade_card_labels.size()):
		var card := upgrade_options[index]
		upgrade_card_labels[index].text = "%s - %s" % [card["name"], card["summary"]]
	var choice_names: Array[String] = []
	for card in upgrade_options:
		choice_names.append(str(card["name"]))
	_emit_telemetry_event(
		"upgrade_choices_presented",
		{
			"level": player_level,
			"choices": choice_names,
		}
	)
	_emit_telemetry_metric("upgrade_choices_available", upgrade_options.size())
	_emit_telemetry_state("upgrade_state", "choosing")
	_emit_telemetry_event("feedback_shown", {"feedback": "upgrade_cards", "choices": upgrade_options.size()})


func _upgrade_choices_for_level(level: int) -> Array[Dictionary]:
	var start_index := ((level - 2) * UPGRADE_CHOICES_PER_LEVEL) % UPGRADE_CARD_POOL.size()
	var choices: Array[Dictionary] = []
	for offset in range(UPGRADE_CHOICES_PER_LEVEL):
		choices.append(UPGRADE_CARD_POOL[(start_index + offset) % UPGRADE_CARD_POOL.size()])
	return choices


func _try_choose_upgrade(screen_position: Vector2) -> void:
	if not awaiting_upgrade_choice:
		return
	for index in range(UPGRADE_CHOICES_PER_LEVEL):
		var top := 104.0 + index * 54.0
		var bottom := top + 42.0
		if screen_position.x >= 360.0 and screen_position.x <= 760.0 and screen_position.y >= top and screen_position.y <= bottom:
			_apply_upgrade_choice(index)
			return


func _apply_upgrade_choice(index: int) -> void:
	if index < 0 or index >= upgrade_options.size():
		return
	var chosen := upgrade_options[index]
	awaiting_upgrade_choice = false
	chosen_upgrades.append(chosen)
	weapon_damage += int(chosen.get("damage_bonus", 0))
	upgrade_title.text = "Chosen: %s" % chosen["name"]
	_emit_telemetry_event(
		"upgrade_card_chosen",
		{
			"level": player_level,
			"card": chosen["name"],
			"choice_index": index + 1,
		}
	)
	_emit_telemetry_event("weapon_upgraded", {"card": chosen["name"], "weapon_damage": weapon_damage})
	_emit_telemetry_metric("weapon_damage", weapon_damage)
	_emit_telemetry_state("upgrade_state", "chosen")
	current_wave += 1
	_spawn_enemy_wave()
	_update_hud()


func _update_upgrade_panel_idle() -> void:
	upgrade_title.text = "Upgrade choices: pending"
	for index in range(upgrade_card_labels.size()):
		upgrade_card_labels[index].text = "Card %d: pending" % (index + 1)


func _alive_enemies_in_wave(wave: int) -> int:
	var count := 0
	for enemy in enemies:
		if int(enemy.get("wave", 0)) == wave and bool(enemy.get("alive", false)):
			count += 1
	return count


func _check_wave_completed() -> void:
	var has_wave_enemy := false
	for enemy in enemies:
		if int(enemy.get("wave", 0)) == current_wave:
			has_wave_enemy = true
			if bool(enemy.get("alive", false)):
				return
	if not has_wave_enemy:
		return
	_emit_telemetry_event("enemy_wave_completed", {"wave": current_wave})
	_emit_telemetry_state("wave_state", "completed")


func _clamp_player_to_viewport() -> void:
	var viewport_size := get_viewport_rect().size
	if viewport_size.x <= PLAYER_MARGIN * 2.0 or viewport_size.y <= PLAYER_MARGIN * 2.0:
		return
	player_marker.position.x = clampf(player_marker.position.x, PLAYER_MARGIN, viewport_size.x - PLAYER_MARGIN)
	player_marker.position.y = clampf(player_marker.position.y, PLAYER_MARGIN, viewport_size.y - PLAYER_MARGIN)


func _set_aim_position(candidate: Vector2) -> void:
	if _is_point_in_viewport(candidate):
		var previous := aim_position
		aim_position = candidate
		if not aim_logged and aim_position.distance_to(previous) > 1.0:
			aim_logged = true
			_emit_telemetry_event("aim_updated", {"aim": aim_position})


func _is_point_in_viewport(point: Vector2) -> bool:
	var viewport_size := get_viewport_rect().size
	return (
		point.x >= 0.0
		and point.y >= 0.0
		and point.x <= viewport_size.x
		and point.y <= viewport_size.y
	)


func _format_vector_precise(value: Vector2) -> String:
	return "(%.1f,%.1f)" % [value.x, value.y]


func _emit_telemetry_event(name: String, payload: Dictionary = {}) -> void:
	var bridge := get_node_or_null("/root/GodotSightBridge")
	if bridge != null and bridge.has_method("event"):
		bridge.call("event", name, payload)


func _emit_telemetry_metric(name: String, value: Variant, payload: Dictionary = {}) -> void:
	var bridge := get_node_or_null("/root/GodotSightBridge")
	if bridge != null and bridge.has_method("metric"):
		bridge.call("metric", name, value, payload)


func _emit_telemetry_state(name: String, value: Variant, payload: Dictionary = {}) -> void:
	var bridge := get_node_or_null("/root/GodotSightBridge")
	if bridge != null and bridge.has_method("state"):
		bridge.call("state", name, value, payload)
