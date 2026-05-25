extends Node2D

var accepted := false


func _process(_delta: float) -> void:
	if Input.is_action_just_pressed("ui_accept"):
		accepted = true
