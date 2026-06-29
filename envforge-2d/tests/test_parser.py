import os
from pathlib import Path

import pytest

from harness.parser import SpecParser, parse_command


def objective_kind(spec):
    return spec.objectives[0].kind


def test_parse_maze_command():
    spec = parse_command("Generate a maze with a goal")

    assert spec.theme == "maze"
    assert spec.width == 12
    assert spec.height == 8
    assert objective_kind(spec) == "reach_exit"
    assert "walls" in spec.required_objects
    assert "exit" in spec.required_objects
    assert spec.constraints["task_type"] == "maze_navigation"
    assert spec.constraints["wall_density"] == "medium"


def test_parse_dungeon_with_key_locked_door_lava_and_exit():
    spec = parse_command(
        "Build a dungeon with a key, locked door, lava traps, and an exit"
    )

    assert spec.theme == "dungeon"
    assert objective_kind(spec) == "key_door_exit"
    assert "key" in spec.required_objects
    assert "locked_door" in spec.required_objects
    assert "lava" in spec.required_objects
    assert "exit" in spec.required_objects
    assert spec.constraints["hazard_type"] == "lava"
    assert spec.constraints["hazard_count"] == 4


def test_parse_warehouse_pickup_can_command():
    spec = parse_command("Create a warehouse where the agent must pick up can")

    assert spec.theme == "warehouse"
    assert objective_kind(spec) == "pickup_can_then_exit"
    assert "can" in spec.required_objects
    assert "table" in spec.required_objects
    assert spec.constraints["task_type"] == "warehouse_pickup"


def test_parse_warehouse_pickup_hazard_command():
    spec = parse_command(
        "Create a warehouse with lava where the agent must pick up a can "
        "from a table and bring it to the exit."
    )

    assert spec.theme == "warehouse"
    assert objective_kind(spec) == "pickup_can_then_exit"
    assert spec.required_objects == ["start", "exit", "can", "lava", "table"]
    assert spec.constraints["task_type"] == "warehouse_pickup_hazard"
    assert spec.constraints["hazard_type"] == "lava"


def test_parse_cave_lava_avoidance_command():
    spec = parse_command("Make a cave where the agent must avoid lava hazards")

    assert spec.theme == "cave"
    assert objective_kind(spec) == "avoid_hazard_and_exit"
    assert "lava" in spec.required_objects
    assert spec.constraints["hazard_type"] == "lava"
    assert spec.constraints["task_type"] == "hazard_avoidance"


def test_parse_key_without_door_command():
    spec = parse_command("Collect key and reach the goal")

    assert spec.theme == "gridworld"
    assert objective_kind(spec) == "collect_key_then_exit"
    assert "key" in spec.required_objects
    assert "locked_door" not in spec.required_objects


def test_parse_explicit_seed_from_text():
    spec = parse_command("Make a maze with seed 42")

    assert spec.seed == 42


def test_parse_hazard_intensity_and_negative_seed():
    spec = parse_command("Make a dangerous cave with many lava traps and seed -5")

    assert spec.theme == "cave"
    assert objective_kind(spec) == "avoid_hazard_and_exit"
    assert spec.constraints["hazard_count"] == 6
    assert spec.seed == -5


def test_parse_text_seed_argument_overrides_text_seed():
    spec = SpecParser().parse_text("Make a maze with seed 42", seed=7)

    assert spec.seed == 7


def test_empty_command_handling():
    with pytest.raises(ValueError, match="command must not be empty"):
        parse_command("   ")


def test_parser_does_not_require_external_api(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)

    spec = parse_command("simple exit goal")

    assert objective_kind(spec) == "reach_exit"
    assert "OPENAI_API_KEY" not in os.environ


def test_parse_json_example():
    spec = SpecParser().parse_json_file(Path("examples/key_door.json"))

    assert spec.name == "key_door"
    assert "key" in spec.required_objects
    assert [objective.kind for objective in spec.objectives] == [
        "collect_item",
        "unlock",
        "reach_goal",
    ]
