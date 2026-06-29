"""Parsing interfaces for natural language and JSON environment specs."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from harness.schemas import EnvironmentSpec, Objective

DEFAULT_SIZE = (10, 10)
THEME_SIZES: dict[str, tuple[int, int]] = {
    "maze": (12, 8),
    "dungeon": (12, 8),
    "cave": (14, 9),
    "warehouse": (12, 10),
}


class SpecParser:
    """Convert user input into structured `EnvironmentSpec` objects."""

    def parse_text(self, command: str, seed: int | None = None) -> EnvironmentSpec:
        """Parse a natural language command into a deterministic local spec."""

        spec = parse_command(command)
        if seed is not None:
            return EnvironmentSpec(
                name=spec.name,
                description=spec.description,
                width=spec.width,
                height=spec.height,
                theme=spec.theme,
                required_objects=spec.required_objects,
                objectives=spec.objectives,
                constraints=spec.constraints,
                seed=seed,
            )
        return spec

    def parse_json_file(self, path: Path) -> EnvironmentSpec:
        """Load an `EnvironmentSpec` from a JSON example file."""

        data = json.loads(path.read_text(encoding="utf-8"))
        return self.parse_mapping(data)

    def parse_mapping(self, data: dict[str, Any]) -> EnvironmentSpec:
        """Convert a mapping into an `EnvironmentSpec`."""

        objectives = [
            Objective(
                kind=item["kind"],
                target=item.get("target"),
                params=item.get("params", {}),
            )
            for item in data.get("objectives", [])
        ]
        return EnvironmentSpec(
            name=data["name"],
            description=data.get("description", ""),
            width=int(data["width"]),
            height=int(data["height"]),
            theme=data.get("theme", "gridworld"),
            required_objects=list(data.get("required_objects", [])),
            objectives=objectives,
            constraints=dict(data.get("constraints", {})),
            seed=data.get("seed"),
        )


def parse_command(command: str) -> EnvironmentSpec:
    """Parse a text command into an `EnvironmentSpec` without external APIs."""

    normalized = _normalize(command)
    if not normalized:
        raise ValueError("command must not be empty")

    theme = _infer_theme(normalized)
    width, height = THEME_SIZES.get(theme, DEFAULT_SIZE)
    objective_kind = _infer_objective_kind(normalized)
    required_objects = _infer_required_objects(normalized, theme, objective_kind)
    constraints = _infer_constraints(normalized, theme)
    seed = _extract_seed(normalized)

    return EnvironmentSpec(
        name=_make_name(theme, objective_kind),
        description=command.strip(),
        width=width,
        height=height,
        theme=theme,
        required_objects=required_objects,
        objectives=[Objective(kind=objective_kind, target="exit")],
        constraints=constraints,
        seed=seed,
    )


def _normalize(command: str) -> str:
    return re.sub(r"\s+", " ", command.strip().lower())


def _infer_theme(command: str) -> str:
    if "warehouse" in command:
        return "warehouse"
    if "dungeon" in command:
        return "dungeon"
    if "cave" in command:
        return "cave"
    if "maze" in command:
        return "maze"
    return "gridworld"


def _infer_objective_kind(command: str) -> str:
    has_key = _contains_any(command, ("key", "collect key"))
    has_door = _contains_any(command, ("locked door", "door", "unlock"))
    has_hazard = _contains_any(command, ("lava", "hazard", "trap", "avoid"))
    has_can_task = (
        "warehouse" in command
        or "can" in command
        or "pickup" in command
        or "pick up" in command
        or "bring" in command
    )

    if has_can_task:
        return "pickup_can_then_exit"
    if has_key and has_door:
        return "key_door_exit"
    if has_key:
        return "collect_key_then_exit"
    if has_hazard:
        return "avoid_hazard_and_exit"
    return "reach_exit"


def _infer_required_objects(
    command: str,
    theme: str,
    objective_kind: str,
) -> list[str]:
    objects: list[str] = ["start", "exit"]

    if theme == "maze" or "maze" in command:
        objects.append("walls")
    if objective_kind in {"collect_key_then_exit", "key_door_exit"}:
        objects.append("key")
    if objective_kind == "key_door_exit":
        objects.append("locked_door")
    if objective_kind == "pickup_can_then_exit":
        objects.append("can")
    if _contains_any(command, ("lava", "hazard", "trap", "avoid")):
        objects.append("lava")
    if "table" in command:
        objects.append("table")
    if theme == "warehouse" and "table" not in objects:
        objects.append("table")

    return _dedupe(objects)


def _infer_constraints(command: str, theme: str) -> dict[str, Any]:
    constraints: dict[str, Any] = {
        "task_type": _infer_task_type(command, theme),
        "must_be_solvable": True,
    }

    if theme == "maze":
        constraints["wall_density"] = "medium"
        constraints["complexity"] = "medium"
    if theme == "dungeon":
        constraints["wall_density"] = "medium"
        constraints["complexity"] = "medium"
    if theme == "warehouse":
        constraints["wall_density"] = "low"
        constraints["complexity"] = "low"
    if theme == "cave":
        constraints["wall_density"] = "low"
        constraints["complexity"] = "medium"

    if _contains_any(command, ("lava", "hazard", "trap", "avoid")):
        constraints["hazard_type"] = "lava"
        constraints["hazard_count"] = _infer_hazard_count(command)

    return constraints


def _infer_task_type(command: str, theme: str) -> str:
    if theme == "maze":
        return "maze_navigation"
    if theme == "warehouse":
        if _contains_any(command, ("lava", "hazard", "trap", "avoid")):
            return "warehouse_pickup_hazard"
        return "warehouse_pickup"
    if theme == "dungeon":
        return "dungeon_key_door"
    if theme == "cave":
        return "hazard_avoidance"
    return "navigation"


def _infer_hazard_count(command: str) -> int:
    if _contains_any(command, ("many", "dense", "dangerous")):
        return 6
    if _contains_any(command, ("few", "some", "small")):
        return 2
    return 4


def _extract_seed(command: str) -> int | None:
    match = re.search(r"(?:with\s+)?seed\s+(-?\d+)", command)
    return int(match.group(1)) if match else None


def _make_name(theme: str, objective_kind: str) -> str:
    return f"{theme}_{objective_kind}"


def _contains_any(command: str, keywords: tuple[str, ...]) -> bool:
    return any(keyword in command for keyword in keywords)


def _dedupe(items: list[str]) -> list[str]:
    seen: set[str] = set()
    result: list[str] = []
    for item in items:
        if item not in seen:
            seen.add(item)
            result.append(item)
    return result
