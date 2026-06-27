"""Shared data schemas for EnvForge-2D.

These dataclasses describe the contracts between parser, generator, validator,
agent, engine, objectives, renderer, and replay modules.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any

Position = tuple[int, int]
Grid = list[list["TileType"]]


class TileType(str, Enum):
    """Static tile types used by the deterministic grid-world engine."""

    EMPTY = "empty"
    WALL = "wall"
    LAVA = "lava"
    LOCKED_DOOR = "locked_door"
    OPEN_DOOR = "open_door"
    EXIT = "exit"
    TABLE = "table"


class ObjectType(str, Enum):
    """Movable or collectible object types in the grid-world."""

    AGENT = "agent"
    KEY = "key"
    CAN = "can"


class Action(str, Enum):
    """Discrete actions available to a grid-world agent."""

    UP = "up"
    DOWN = "down"
    LEFT = "left"
    RIGHT = "right"
    WAIT = "wait"
    PICKUP = "pickup"
    UNLOCK = "unlock"


@dataclass(frozen=True)
class EngineState:
    """Complete deterministic state for a 2D grid-world rollout.

    `object_positions` includes the agent, key, and can when present. The
    dedicated `agent_position` field is kept for fast and obvious movement
    logic.
    """

    agent_position: Position
    inventory: frozenset[ObjectType] = field(default_factory=frozenset)
    object_positions: dict[ObjectType, Position] = field(default_factory=dict)
    door_states: dict[Position, TileType] = field(default_factory=dict)
    dead: bool = False
    step_count: int = 0

    @property
    def steps(self) -> int:
        """Backward-compatible alias for earlier placeholder tests."""

        return self.step_count


@dataclass(frozen=True)
class Objective:
    """Programmatic success condition for a generated environment."""

    kind: str
    target: str | None = None
    params: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class EnvironmentSpec:
    """Structured environment request produced by parsing text or JSON."""

    name: str
    description: str
    width: int
    height: int
    theme: str = "gridworld"
    required_objects: list[str] = field(default_factory=list)
    objectives: list[Objective] = field(default_factory=list)
    constraints: dict[str, Any] = field(default_factory=dict)
    seed: int | None = None


@dataclass(frozen=True)
class GridWorld:
    """Concrete generated 2D grid-world layout and entity metadata."""

    spec: EnvironmentSpec
    grid: Grid
    start: Position
    objects: dict[str | ObjectType, Position] = field(default_factory=dict)
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class ValidationResult:
    """Result of checking generated environment sanity and solvability."""

    is_valid: bool
    is_solvable: bool
    issues: list[str] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)

    @property
    def valid(self) -> bool:
        """Convenience alias for `is_valid`."""

        return self.is_valid

    @property
    def success(self) -> bool:
        """Return validator success from metadata, falling back to `is_valid`."""

        return bool(self.metadata.get("success", self.is_valid))

    @property
    def plan_length(self) -> int | None:
        """Return the solved plan length when available."""

        return self.metadata.get("plan_length")

    @property
    def failure_reason(self) -> str | None:
        """Return the validation failure reason when available."""

        return self.metadata.get("failure_reason")

    @property
    def seed_used(self) -> int | None:
        """Return the generation seed used for validation when available."""

        return self.metadata.get("seed_used")

    @property
    def attempts(self) -> int | None:
        """Return the number of validation/generation attempts when available."""

        return self.metadata.get("attempts")


@dataclass(frozen=True)
class ReplayTrace:
    """Serializable record of an agent rollout through an environment."""

    run_id: str
    spec: EnvironmentSpec
    seed: int
    actions: list[Action] = field(default_factory=list)
    states: list[dict[str, Any]] = field(default_factory=list)
    success: bool = False
    metadata: dict[str, Any] = field(default_factory=dict)
