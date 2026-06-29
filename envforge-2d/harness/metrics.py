"""Deterministic environment difficulty metrics for EnvForge-2D."""

from __future__ import annotations

from typing import Any

from harness.schemas import Action, EnvironmentSpec, GridWorld, TileType, ValidationResult


def compute_world_metrics(
    world: GridWorld,
    validation_result: ValidationResult,
    spec: EnvironmentSpec | None = None,
) -> dict[str, Any]:
    """Compute transparent task and layout metrics for a generated world."""

    active_spec = spec or world.spec
    width = active_spec.width
    height = active_spec.height
    tile_counts = _count_tiles(world)
    plan_length = validation_result.plan_length
    normalized_plan_length = _safe_ratio(plan_length or 0, max(1, width * height))
    interaction_count = _interaction_count(validation_result)
    hazard_count = tile_counts[TileType.LAVA]
    locked_door_count = tile_counts[TileType.LOCKED_DOOR]
    wall_density = _safe_ratio(tile_counts[TileType.WALL], max(1, width * height))

    difficulty_score = _difficulty_score(
        normalized_plan_length=normalized_plan_length,
        hazard_count=hazard_count,
        locked_door_count=locked_door_count,
        interaction_count=interaction_count,
        wall_density=wall_density,
        area=max(1, width * height),
    )

    return {
        "width": width,
        "height": height,
        "wall_count": tile_counts[TileType.WALL],
        "empty_count": tile_counts[TileType.EMPTY],
        "lava_count": hazard_count,
        "hazard_count": hazard_count,
        "locked_door_count": locked_door_count,
        "open_door_count": tile_counts[TileType.OPEN_DOOR],
        "object_count": len(world.objects),
        "required_object_count": len(active_spec.required_objects),
        "interaction_count": interaction_count,
        "plan_length": plan_length,
        "normalized_plan_length": round(normalized_plan_length, 4),
        "difficulty_score": difficulty_score,
    }


def _count_tiles(world: GridWorld) -> dict[TileType, int]:
    counts = {tile: 0 for tile in TileType}
    for row in world.grid:
        for tile in row:
            counts[_coerce_tile(tile)] += 1
    return counts


def _interaction_count(validation_result: ValidationResult) -> int:
    actions = validation_result.metadata.get("plan_actions", [])
    interaction_values = {Action.PICKUP.value, Action.UNLOCK.value}
    return sum(_action_value(action) in interaction_values for action in actions)


def _difficulty_score(
    *,
    normalized_plan_length: float,
    hazard_count: int,
    locked_door_count: int,
    interaction_count: int,
    wall_density: float,
    area: int,
) -> float:
    hazard_component = min(1.0, hazard_count / max(1.0, area * 0.10))
    door_component = min(1.0, locked_door_count / 2.0)
    interaction_component = min(1.0, interaction_count / 4.0)

    score = (
        0.35 * min(1.0, normalized_plan_length)
        + 0.20 * hazard_component
        + 0.15 * door_component
        + 0.20 * interaction_component
        + 0.10 * min(1.0, wall_density)
    )
    return round(min(1.0, score), 3)


def _safe_ratio(numerator: int, denominator: int) -> float:
    if denominator <= 0:
        return 0.0
    return min(1.0, numerator / denominator)


def _coerce_tile(tile: TileType | str) -> TileType:
    return tile if isinstance(tile, TileType) else TileType(tile)


def _action_value(action: Action | str) -> str:
    return action.value if isinstance(action, Action) else str(action)
