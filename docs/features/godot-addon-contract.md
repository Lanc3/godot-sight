# Godot Addon Contract

The addon gives the supervisor structured access to a running Godot game.

## Location

```text
packages/godot-addon/addons/godot_sight_bridge/
```

## Responsibilities

The addon must provide:

- runtime health ping
- scene tree serialization
- visible UI/control serialization
- screenshot capture
- input action simulation
- log forwarding where possible
- playtest assertion support where possible

## Local Transport

Default transport target:

```text
WebSocket on 127.0.0.1
```

Slice 06 provides the initial localhost TCP handshake on `127.0.0.1` with the same handshake payload. The transport remains project-local and the port is configurable; later runtime inspection slices build on this protocol surface.

## Security

- Bind to localhost by default.
- Do not execute arbitrary code from socket messages.
- Only expose whitelisted methods.
- Include protocol version in handshake.

## Handshake

```json
{
  "type": "hello",
  "protocol_version": "1",
  "project_name": "string",
  "godot_version": "string",
  "current_scene": "string"
}
```

## Request Envelope

```json
{
  "id": "uuid",
  "method": "scene_tree.get",
  "params": {}
}
```

## Response Envelope

```json
{
  "id": "uuid",
  "status": "success",
  "data": {},
  "errors": []
}
```
