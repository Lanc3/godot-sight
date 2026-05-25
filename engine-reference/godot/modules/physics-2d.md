# Godot 2D Physics — Quick Reference

Last verified: 2026-05-25 | Engine: Godot 4.6

## What Changed Since ~4.3 (LLM Cutoff)

### 4.4 → 4.6
- **No 2D physics API breaks.** Godot Physics 2D has been stable across 4.4, 4.5, and 4.6.
- The 4.6 Jolt default applies to **3D only** — 2D physics still uses Godot Physics 2D.

### 4.5 Changes
- **Dedicated 2D navigation server** (not physics, but related) — smaller export size for 2D-only games. See [`modules/navigation.md`](navigation.md).

> The 2D physics knowledge in the model's training data is largely valid. This doc captures the gotchas the model still misses, plus the patterns the project depends on.

## Body Type Selection

| Body | Use when | Example |
|------|----------|---------|
| `CharacterBody2D` | User-controlled or AI bodies that need slope/wall detection | Player ship, enemy ship with custom AI movement |
| `RigidBody2D` | Physics-driven objects affected by gravity / forces | Asteroids, debris, floating loot |
| `StaticBody2D` | Immovable world geometry | Station hulls, wormhole gate frames |
| `Area2D` | Detection volumes (no collision response) | Loot pickup radius, sensor zones, trigger volumes |

**Never** use `RigidBody2D` for projectiles — physics integration drift accumulates and they "wobble." Use `Area2D` + manual movement, or `CharacterBody2D` with `move_and_collide`.

## Movement API

### `move_and_collide` vs `move_and_slide`

Per the [official Godot 4.6 docs](https://docs.godotengine.org/en/4.6/tutorials/physics/using_character_body_2d.html):

- **`move_and_collide(motion)`** — moves by `motion` (typically `velocity * delta`); on collision, **stops** and returns a `KinematicCollision2D`. Use for projectiles, ricochets, one-shot moves where you handle the response yourself.
- **`move_and_slide()`** — moves by `velocity` (NOT multiplied by delta — handled internally), and **slides** along contact surfaces. Use for player/AI movement where sliding response is the default behavior you want.

```gdscript
extends CharacterBody2D

@export var speed: float = 300.0

func _physics_process(delta: float) -> void:
    var input_dir: Vector2 = Input.get_vector(&"move_left", &"move_right", &"move_up", &"move_down")
    velocity = input_dir * speed
    move_and_slide()  # No * delta — move_and_slide handles it internally
```

```gdscript
extends Area2D  # Projectile
@export var speed: float = 800.0
@export var direction: Vector2 = Vector2.RIGHT

func _physics_process(delta: float) -> void:
    position += direction * speed * delta  # Simple translation; collision via Area2D signals
```

**Never** set `position` directly on a `CharacterBody2D` per-frame — collision detection breaks. Use the move methods.

### `motion_mode` for `CharacterBody2D`

- `MOTION_MODE_GROUNDED` — platformer / side-scroller; uses `up_direction` for floor/wall detection.
- `MOTION_MODE_FLOATING` — top-down / space game (this project) — no gravity, all collisions treated as walls.

## Collision Layers & Masks

The **#1 cause** of "bullet doesn't hit enemy" bugs:

- **`collision_layer`** = "what I am"
- **`collision_mask`** = "what I detect / collide with"

For an enemy bullet to hit the player:
- Bullet's `collision_layer` includes the "enemy bullets" bit
- Player's `collision_mask` includes the "enemy bullets" bit

Both sides must match. Setting only one is the most common collision bug in the engine.

Layer math:

```gdscript
const LAYER_PLAYER: int = 1 << 0   # bit 0
const LAYER_ENEMY: int = 1 << 1    # bit 1
const LAYER_ENEMY_BULLET: int = 1 << 2  # bit 2

player.collision_layer = LAYER_PLAYER
player.collision_mask = LAYER_ENEMY | LAYER_ENEMY_BULLET
```

## `Area2D` Overlap Signals (Critical Gotchas)

Per [Godot issue #86199](https://github.com/godotengine/godot/issues/86199) and the official docs:

1. **Signals fire on transitions only.** Bodies **already inside** the `Area2D` at spawn time **never trigger** `body_entered`. You must poll `get_overlapping_bodies()` in `_ready` to detect spawn-time overlaps.

2. **`body_entered` can fire 1–2 physics ticks late** when bodies move via `move_and_slide()`. The kinematic body's transform updates immediately but the physics server transform updates on the next integration step. Plan logic accordingly — do not assume immediate detection.

3. **Setting `monitoring` during a physics callback requires `set_deferred`:**
   ```gdscript
   # WRONG — may be ignored or crash mid-physics
   area.monitoring = true

   # RIGHT — deferred to next idle frame
   area.set_deferred(&"monitoring", true)
   await get_tree().physics_frame
   for body in area.get_overlapping_bodies():
       handle_body(body)
   ```

4. **`monitoring` vs `monitorable`:**
   - `monitoring = false` — area stops detecting others (but others still detect this area)
   - `monitorable = false` — area stops being detected by others
   - For full isolation set **both** to `false`.

5. **`process_mode = PROCESS_MODE_DISABLED`** kills monitoring even when `monitoring = true`. Pause-aware Area2Ds need `PROCESS_MODE_INHERIT` or `PROCESS_MODE_ALWAYS`.

## `RigidBody2D` Pause/Freeze

- `freeze = true` halts physics simulation for this body specifically. **Use this, not `process_mode`,** to pause a single body.
- `freeze_mode` controls behavior when frozen: `FREEZE_MODE_STATIC` (acts like a `StaticBody2D`) or `FREEZE_MODE_KINEMATIC` (acts like a `CharacterBody2D`).
- For game-wide pause use `get_tree().paused = true` — individual bodies respect `process_mode` for pause behavior.

## Raycasting (Direct Space Query)

```gdscript
var space_state: PhysicsDirectSpaceState2D = get_world_2d().direct_space_state
var query := PhysicsRayQueryParameters2D.create(from, to)
query.collision_mask = LAYER_ENEMY | LAYER_ENEMY_BULLET
query.exclude = [self]  # don't hit ourselves
var result: Dictionary = space_state.intersect_ray(query)
if result:
    var hit_point: Vector2 = result.position
    var hit_collider: Node2D = result.collider
```

`exclude` accepts Array of `RID` or `Node2D`. Forgetting it causes self-hits on the caller's own collider.

## One-Way Collision

Property lives on the `CollisionShape2D` / `CollisionPolygon2D`, **not** on the body:

- `one_way_collision = true`
- `one_way_collision_margin` controls allowed overlap before re-blocking

Typical usage: jump-through platforms in 2D platformers.

## Common Mistakes

- **Reversing `collision_layer` and `collision_mask`** — the most common 2D physics bug. Layer = identity, mask = filter.
- **Setting `position` per-frame on a `CharacterBody2D`** instead of using `move_and_collide` / `move_and_slide`. Collision breaks silently.
- **Multiplying by `delta` when calling `move_and_slide()`** — it integrates internally. Only `move_and_collide` needs `velocity * delta`.
- **Expecting `body_entered` to fire for bodies present at spawn.** Poll `get_overlapping_bodies()` in `_ready` for that case.
- **Setting `monitoring`/`monitorable` directly inside a physics callback.** Use `set_deferred`.
- **Using `RigidBody2D` for projectiles.** Integration drift causes wobble; use `Area2D` or kinematic movement.
- **Forgetting `exclude` in a raycast from a body** → self-hit.
- **Treating `process_mode = PROCESS_MODE_DISABLED` as a physics pause** for one body — use `freeze` on the `RigidBody2D` instead.

## References

- [Using CharacterBody2D — Godot 4.6](https://docs.godotengine.org/en/4.6/tutorials/physics/using_character_body_2d.html)
- [Using Area2D — Godot 4.6](https://docs.godotengine.org/en/4.6/tutorials/physics/using_area_2d.html)
- [CharacterBody2D class — Godot 4.6](https://docs.godotengine.org/en/4.6/classes/class_characterbody2d.html)
- [Area2D class — Godot 4.6](https://docs.godotengine.org/en/4.6/classes/class_area2d.html)
- Engine behavior note: [godotengine/godot#86199](https://github.com/godotengine/godot/issues/86199)
