import json
from pathlib import Path

from harness.schemas import EnvironmentSpec, GridWorld, ObjectType, Objective, TileType
from harness.validator import validate_world


TILE_BY_CHAR = {
    "#": TileType.WALL,
    ".": TileType.EMPTY,
    "A": TileType.EMPTY,
    "E": TileType.EXIT,
}


def test_unsolvable_blocked_exit_example_is_rejected():
    fixture_path = Path("examples/unsolvable_blocked_exit.json")
    payload = json.loads(fixture_path.read_text(encoding="utf-8"))
    world_payload = payload["world"]

    spec = EnvironmentSpec(
        name=payload["name"],
        description=payload["description"],
        width=world_payload["width"],
        height=world_payload["height"],
        theme=world_payload["theme"],
        objectives=[Objective(kind=payload["objective_type"])],
    )
    grid = [
        [TILE_BY_CHAR[char] for char in row]
        for row in world_payload["grid"]
    ]
    start = tuple(world_payload["start"])
    world = GridWorld(
        spec=spec,
        grid=grid,
        start=start,
        objects={ObjectType.AGENT: start},
        metadata=world_payload["metadata"],
    )

    # Reliable environment generation requires rejecting invalid generated scenes.
    result = validate_world(world)

    assert result.valid is False
    assert result.is_solvable is False
    assert result.success is False
    assert result.failure_reason == payload["expected_failure"]
    assert payload["expected_failure"] in result.issues
