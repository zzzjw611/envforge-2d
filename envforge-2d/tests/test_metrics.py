from harness.metrics import compute_world_metrics
from harness.schemas import (
    EnvironmentSpec,
    GridWorld,
    ObjectType,
    Objective,
    TileType,
    ValidationResult,
)
from harness.validator import validate_world


def make_world(
    grid: list[list[TileType]],
    objective_kind: str = "reach_exit",
    *,
    required_objects: list[str] | None = None,
    objects: dict[ObjectType, tuple[int, int]] | None = None,
) -> GridWorld:
    spec = EnvironmentSpec(
        name="metrics-test",
        description="metrics test world",
        width=len(grid[0]),
        height=len(grid),
        required_objects=required_objects or [],
        objectives=[Objective(kind=objective_kind)],
    )
    return GridWorld(
        spec=spec,
        grid=grid,
        start=(0, 0),
        objects=objects or {ObjectType.AGENT: (0, 0)},
    )


def test_metrics_can_be_computed_for_valid_world():
    world = make_world(
        [[TileType.EMPTY, TileType.EXIT]],
        required_objects=["start", "exit"],
    )
    result = validate_world(world)

    metrics = compute_world_metrics(world, result)

    assert result.valid is True
    assert metrics["width"] == 2
    assert metrics["height"] == 1
    assert metrics["wall_count"] == 0
    assert metrics["lava_count"] == 0
    assert metrics["hazard_count"] == 0
    assert metrics["locked_door_count"] == 0
    assert metrics["object_count"] == 1
    assert metrics["required_object_count"] == 2
    assert metrics["interaction_count"] == 0
    assert metrics["plan_length"] == 1
    assert 0 <= metrics["difficulty_score"] <= 1


def test_hazard_and_interaction_world_has_higher_difficulty_than_simple_world():
    simple_world = make_world([[TileType.EMPTY, TileType.EXIT]])
    simple_result = ValidationResult(
        is_valid=True,
        is_solvable=True,
        metadata={"plan_actions": ["right"], "plan_length": 1},
    )
    complex_world = make_world(
        [[
            TileType.EMPTY,
            TileType.LAVA,
            TileType.EMPTY,
            TileType.LOCKED_DOOR,
            TileType.EXIT,
        ]],
        objective_kind="key_door_exit",
        required_objects=["start", "exit", "key", "locked_door", "lava"],
        objects={
            ObjectType.AGENT: (0, 0),
            ObjectType.KEY: (2, 0),
        },
    )
    complex_result = ValidationResult(
        is_valid=True,
        is_solvable=True,
        metadata={
            "plan_actions": ["right", "pickup", "right", "unlock", "right"],
            "plan_length": 5,
        },
    )

    simple_metrics = compute_world_metrics(simple_world, simple_result)
    complex_metrics = compute_world_metrics(complex_world, complex_result)

    assert complex_metrics["hazard_count"] == 1
    assert complex_metrics["interaction_count"] == 2
    assert complex_metrics["difficulty_score"] > simple_metrics["difficulty_score"]
