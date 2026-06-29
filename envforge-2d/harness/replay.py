"""Replay and action trace export for EnvForge-2D."""

from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path
from typing import Any, Sequence

from harness.engine import GridEngine
from harness.generator import world_to_ascii
from harness.metrics import compute_world_metrics
from harness.schemas import (
    Action,
    EngineState,
    EnvironmentSpec,
    GridWorld,
    ObjectType,
    ReplayTrace,
    TileType,
    ValidationResult,
)


class ReplayWriter:
    """Persist replay traces and action logs to disk."""

    def write_json(self, trace: ReplayTrace, out_dir: Path) -> Path:
        """Write a legacy `ReplayTrace` dataclass as JSON and return the path."""

        out_dir.mkdir(parents=True, exist_ok=True)
        path = out_dir / f"{trace.run_id}.json"
        path.write_text(json.dumps(asdict(trace), indent=2), encoding="utf-8")
        return path


def save_replay(
    path: Path | str,
    command: str,
    spec: EnvironmentSpec,
    world: GridWorld,
    validation_result: ValidationResult,
    actions: Sequence[Action | str],
) -> Path:
    """Save a full replay/action trace JSON artifact."""

    output_path = Path(path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    payload = build_replay_payload(
        command=command,
        spec=spec,
        world=world,
        validation_result=validation_result,
        actions=actions,
    )
    output_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return output_path


def build_replay_payload(
    *,
    command: str,
    spec: EnvironmentSpec,
    world: GridWorld,
    validation_result: ValidationResult,
    actions: Sequence[Action | str],
) -> dict[str, Any]:
    """Build a serializable replay payload without writing it to disk."""

    coerced_actions = [_coerce_action(action) for action in actions]
    trace = _replay_trace(world, coerced_actions)

    final_success = bool(validation_result.success)
    metrics = compute_world_metrics(world, validation_result, spec)

    return {
        "original_command": command,
        "seed_used": validation_result.seed_used,
        "theme": spec.theme,
        "task_type": spec.constraints.get("task_type"),
        "objective_type": spec.objectives[0].kind if spec.objectives else None,
        "required_objects": list(spec.required_objects),
        "ascii_map": world_to_ascii(world),
        "world_size": [world.spec.width, world.spec.height],
        "world": _serialize_world(world),
        "plan_actions": [action.value for action in coerced_actions],
        "trace": trace,
        "success": final_success,
        "final_success": final_success,
        "plan_length": validation_result.plan_length,
        "failure_reason": validation_result.failure_reason,
        "metrics": metrics,
    }


def _replay_trace(world: GridWorld, actions: Sequence[Action]) -> list[dict[str, Any]]:
    engine = GridEngine(world)
    if engine.state is None:
        return []

    trace = [_state_snapshot(engine.state, step_index=0, action=None)]
    for index, action in enumerate(actions, start=1):
        state = engine.step(action)
        trace.append(_state_snapshot(state, step_index=index, action=action))
    return trace


def _state_snapshot(
    state: EngineState,
    *,
    step_index: int,
    action: Action | None,
) -> dict[str, Any]:
    return {
        "step_index": step_index,
        "action": action.value if action is not None else None,
        "step_count": state.step_count,
        "agent_position": list(state.agent_position),
        "inventory": sorted(item.value for item in state.inventory),
        "dead": state.dead,
        "object_positions": _serialize_object_positions(state.object_positions),
        "door_states": _serialize_door_states(state.door_states),
    }


def _serialize_world(world: GridWorld) -> dict[str, Any]:
    return {
        "start": list(world.start),
        "grid": [[_tile_value(tile) for tile in row] for row in world.grid],
        "objects": _serialize_object_positions(world.objects),
        "metadata": dict(world.metadata),
    }


def _serialize_object_positions(
    object_positions: dict[ObjectType | str, tuple[int, int]],
) -> dict[str, list[int]]:
    return {
        _object_key(kind): list(position)
        for kind, position in sorted(
            object_positions.items(),
            key=lambda item: _object_key(item[0]),
        )
    }


def _serialize_door_states(
    door_states: dict[tuple[int, int], TileType],
) -> dict[str, str]:
    return {
        _position_key(position): tile.value
        for position, tile in sorted(door_states.items())
    }


def _coerce_action(action: Action | str) -> Action:
    if isinstance(action, Action):
        return action
    return Action(action)


def _tile_value(tile: TileType | str) -> str:
    return tile.value if isinstance(tile, TileType) else str(tile)


def _object_key(kind: ObjectType | str) -> str:
    return kind.value if isinstance(kind, ObjectType) else str(kind)


def _position_key(position: tuple[int, int]) -> str:
    return f"{position[0]},{position[1]}"
