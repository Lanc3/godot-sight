extends Node2D

var accepted_count := 0


func _process(_delta: float) -> void:
	if Input.is_action_just_pressed("ui_accept"):
		accepted_count += 1
