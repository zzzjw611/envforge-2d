"""Programmatic objective checks for EnvForge-2D rollouts."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from harness.schemas import EngineState, GridWorld, ObjectType, Objective, Position, TileType


class GridObjective(Protocol):
    """Common interface for objective success and failure checks."""

    def is_success(self, state: EngineState, world: GridWorld) -> bool:
        """Return whether the objective has been completed."""

    def is_failure(self, state: EngineState, world: GridWorld) -> bool:
        """Return whether the objective can no longer be completed."""

    def describe(self) -> str:
        """Return a human-readable objective description."""


@dataclass(frozen=True)
class ReachExitObjective:
    """Objective requiring the agent to stand on an exit tile."""

    def is_success(self, state: EngineState, world: GridWorld) -> bool:
        return not state.dead and _agent_is_on_tile(state, world, TileType.EXIT)

    def is_failure(self, state: EngineState, world: GridWorld) -> bool:
        _ = world
        return state.dead

    def describe(self) -> str:
        return "Reach the exit tile."


@dataclass(frozen=True)
class CollectKeyThenExitObjective:
    """Objective requiring key collection before reaching the exit."""

    def is_success(self, state: EngineState, world: GridWorld) -> bool:
        return (
            not state.dead
            and ObjectType.KEY in state.inventory
            and _agent_is_on_tile(state, world, TileType.EXIT)
        )

    def is_failure(self, state: EngineState, world: GridWorld) -> bool:
        _ = world
        return state.dead

    def describe(self) -> str:
        return "Collect the key, then reach the exit."


@dataclass(frozen=True)
class PickupCanThenExitObjective:
    """Objective requiring can pickup before reaching the exit."""

    def is_success(self, state: EngineState, world: GridWorld) -> bool:
        return (
            not state.dead
            and ObjectType.CAN in state.inventory
            and _agent_is_on_tile(state, world, TileType.EXIT)
        )

    def is_failure(self, state: EngineState, world: GridWorld) -> bool:
        _ = world
        return state.dead

    def describe(self) -> str:
        return "Pick up the can, then reach the exit."


@dataclass(frozen=True)
class KeyDoorExitObjective:
    """Objective requiring a key, opened door, and exit arrival."""

    def is_success(self, state: EngineState, world: GridWorld) -> bool:
        return (
            not state.dead
            and ObjectType.KEY in state.inventory
            and _all_known_doors_open(state, world)
            and _agent_is_on_tile(state, world, TileType.EXIT)
        )

    def is_failure(self, state: EngineState, world: GridWorld) -> bool:
        _ = world
        return state.dead

    def describe(self) -> str:
        return "Collect the key, unlock the door, then reach the exit."


@dataclass(frozen=True)
class AvoidHazardAndExitObjective:
    """Objective requiring exit arrival without entering a hazard."""

    def is_success(self, state: EngineState, world: GridWorld) -> bool:
        return not state.dead and _agent_is_on_tile(state, world, TileType.EXIT)

    def is_failure(self, state: EngineState, world: GridWorld) -> bool:
        _ = world
        return state.dead

    def describe(self) -> str:
        return "Avoid hazards and reach the exit."


OBJECTIVE_TYPES: dict[str, type[GridObjective]] = {
    "reach_exit": ReachExitObjective,
    "collect_key_then_exit": CollectKeyThenExitObjective,
    "pickup_can_then_exit": PickupCanThenExitObjective,
    "key_door_exit": KeyDoorExitObjective,
    "avoid_hazard_and_exit": AvoidHazardAndExitObjective,
}


class ObjectiveEvaluator:
    """Evaluate named objective specs against engine state."""

    def build(self, objective: Objective | str) -> GridObjective | None:
        """Create an objective checker from a schema objective or kind string."""

        kind = objective.kind if isinstance(objective, Objective) else objective
        objective_type = OBJECTIVE_TYPES.get(kind)
        return objective_type() if objective_type is not None else None

    def is_satisfied(
        self,
        objective: Objective,
        world: GridWorld,
        state: EngineState,
    ) -> bool:
        """Return whether a named objective is satisfied."""

        checker = self.build(objective)
        return checker.is_success(state, world) if checker is not None else False

    def is_failed(
        self,
        objective: Objective,
        world: GridWorld,
        state: EngineState,
    ) -> bool:
        """Return whether a named objective has failed."""

        checker = self.build(objective)
        return checker.is_failure(state, world) if checker is not None else False

    def all_satisfied(self, world: GridWorld, state: EngineState) -> bool:
        """Return whether all objectives in the world spec are satisfied."""

        return all(
            self.is_satisfied(objective, world, state)
            for objective in world.spec.objectives
        )


def _agent_is_on_tile(
    state: EngineState,
    world: GridWorld,
    expected_tile: TileType,
) -> bool:
    return _tile_at(world, state.agent_position) is expected_tile


def _all_known_doors_open(state: EngineState, world: GridWorld) -> bool:
    door_positions = set(state.door_states)
    door_positions.update(_positions_for_tile(world, TileType.LOCKED_DOOR))
    door_positions.update(_positions_for_tile(world, TileType.OPEN_DOOR))

    if not door_positions:
        return False

    return all(
        state.door_states.get(position, _tile_at(world, position)) is TileType.OPEN_DOOR
        for position in door_positions
    )


def _positions_for_tile(world: GridWorld, expected_tile: TileType) -> list[Position]:
    positions: list[Position] = []
    for y, row in enumerate(world.grid):
        for x, raw_tile in enumerate(row):
            if _coerce_tile(raw_tile) is expected_tile:
                positions.append((x, y))
    return positions


def _tile_at(world: GridWorld, position: Position) -> TileType:
    x, y = position
    if y < 0 or y >= len(world.grid):
        return TileType.WALL
    if x < 0 or x >= len(world.grid[y]):
        return TileType.WALL
    return _coerce_tile(world.grid[y][x])


def _coerce_tile(raw_tile: TileType | str) -> TileType:
    if isinstance(raw_tile, TileType):
        return raw_tile
    aliases = {
        ".": TileType.EMPTY,
        "#": TileType.WALL,
        "~": TileType.LAVA,
        "D": TileType.LOCKED_DOOR,
        "d": TileType.OPEN_DOOR,
        "E": TileType.EXIT,
        "T": TileType.TABLE,
        "S": TileType.EMPTY,
    }
    if raw_tile in aliases:
        return aliases[raw_tile]
    return TileType(raw_tile)

