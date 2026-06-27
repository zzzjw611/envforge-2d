from harness.schemas import (
    EnvironmentSpec,
    GridWorld,
    ObjectType,
    Objective,
    TileType,
)
from harness.validator import EnvironmentValidator, generate_valid_world, validate_world


def make_world(
    grid: list[list[TileType]],
    objective_kind: str,
    *,
    start: tuple[int, int] = (0, 0),
    objects: dict[ObjectType, tuple[int, int]] | None = None,
    seed: int | None = None,
) -> GridWorld:
    spec = EnvironmentSpec(
        name="validator-test",
        description="validator behavior test world",
        width=len(grid[0]),
        height=len(grid),
        objectives=[Objective(kind=objective_kind)],
    )
    return GridWorld(
        spec=spec,
        grid=grid,
        start=start,
        objects=objects or {ObjectType.AGENT: start},
        metadata={"seed": seed},
    )


def test_valid_simple_reach_exit_world():
    world = make_world([[TileType.EMPTY, TileType.EXIT]], "reach_exit", seed=12)

    result = validate_world(world)

    assert result.is_valid is True
    assert result.is_solvable is True
    assert result.metadata["plan_length"] == 1
    assert result.metadata["seed_used"] == 12


def test_unsolvable_wall_blocked_world():
    world = make_world(
        [[TileType.EMPTY, TileType.WALL, TileType.EXIT]],
        "reach_exit",
    )

    result = EnvironmentValidator().validate(world)

    assert result.is_valid is False
    assert result.is_solvable is False
    assert result.metadata["failure_reason"] == "No valid plan found."


def test_unsolvable_result_exposes_failure_convenience_properties():
    world = make_world(
        [[TileType.EMPTY, TileType.WALL, TileType.EXIT]],
        "reach_exit",
        seed=13,
    )

    result = validate_world(world)

    assert result.valid is False
    assert result.success is False
    assert result.plan_length == 0
    assert result.seed_used == 13
    assert result.attempts == 1
    assert result.failure_reason == "No valid plan found."


def test_structural_invalid_world_reports_shape_issue():
    spec = EnvironmentSpec(
        name="bad-shape",
        description="bad grid shape",
        width=3,
        height=2,
        objectives=[Objective(kind="reach_exit")],
    )
    world = GridWorld(
        spec=spec,
        grid=[[TileType.EMPTY, TileType.EXIT]],
        start=(0, 0),
    )

    result = validate_world(world)

    assert result.valid is False
    assert "grid height does not match spec" in result.issues
    assert result.failure_reason == "World failed structural validation."


def test_unsolvable_locked_door_without_key():
    world = make_world(
        [[TileType.EMPTY, TileType.LOCKED_DOOR, TileType.EXIT]],
        "key_door_exit",
    )

    result = validate_world(world)

    assert result.is_valid is False
    assert "No valid plan found." in result.issues


def test_lava_blocks_all_valid_paths():
    world = make_world(
        [[TileType.EMPTY, TileType.LAVA, TileType.EXIT]],
        "avoid_hazard_and_exit",
    )

    result = validate_world(world)

    assert result.is_valid is False
    assert result.metadata["plan_length"] == 0


def test_valid_key_door_map():
    world = make_world(
        [[
            TileType.EMPTY,
            TileType.EMPTY,
            TileType.LOCKED_DOOR,
            TileType.EXIT,
        ]],
        "key_door_exit",
        objects={
            ObjectType.AGENT: (0, 0),
            ObjectType.KEY: (1, 0),
        },
    )

    result = validate_world(world)

    assert result.is_valid is True
    assert result.metadata["plan_length"] == 5
    assert "pickup" in result.metadata["plan_actions"]
    assert "unlock" in result.metadata["plan_actions"]


def test_valid_warehouse_pickup_map():
    world = make_world(
        [[TileType.EMPTY, TileType.EMPTY, TileType.EXIT]],
        "pickup_can_then_exit",
        objects={
            ObjectType.AGENT: (0, 0),
            ObjectType.CAN: (1, 0),
        },
    )

    result = validate_world(world)

    assert result.is_valid is True
    assert "pickup" in result.metadata["plan_actions"]


def test_generate_valid_world_regenerates_until_solvable(monkeypatch):
    spec = EnvironmentSpec(
        name="regen-test",
        description="regenerate until valid",
        width=3,
        height=1,
        objectives=[Objective(kind="reach_exit")],
    )
    blocked = make_world(
        [[TileType.EMPTY, TileType.WALL, TileType.EXIT]],
        "reach_exit",
        seed=20,
    )
    solvable = make_world(
        [[TileType.EMPTY, TileType.EMPTY, TileType.EXIT]],
        "reach_exit",
        seed=21,
    )
    worlds = [blocked, solvable]

    def fake_generate_world(spec, seed=None):
        world = worlds.pop(0)
        world.metadata["seed"] = seed
        return world

    monkeypatch.setattr("harness.validator.generate_world", fake_generate_world)

    world, result = generate_valid_world(spec, seed=20, max_attempts=3)

    assert world is solvable
    assert result.is_valid is True
    assert result.metadata["attempts"] == 2
    assert result.metadata["seed_used"] == 21


def test_generate_valid_world_returns_failure_after_max_attempts(monkeypatch):
    spec = EnvironmentSpec(
        name="regen-failure-test",
        description="cannot regenerate valid",
        width=3,
        height=1,
        objectives=[Objective(kind="reach_exit")],
    )

    def fake_generate_world(spec, seed=None):
        return make_world(
            [[TileType.EMPTY, TileType.WALL, TileType.EXIT]],
            "reach_exit",
            seed=seed,
        )

    monkeypatch.setattr("harness.validator.generate_world", fake_generate_world)

    world, result = generate_valid_world(spec, seed=30, max_attempts=2)

    assert world is not None
    assert result.is_valid is False
    assert result.metadata["attempts"] == 2
    assert result.metadata["seed_used"] == 31
    assert "No solvable world found" in result.metadata["failure_reason"]


def test_validation_result_includes_plan_length_seed_and_attempt_metadata():
    world = make_world([[TileType.EMPTY, TileType.EXIT]], "reach_exit", seed=99)

    result = validate_world(world)

    assert result.is_valid is True
    assert result.is_solvable is True
    assert result.valid is True
    assert result.success is True
    assert result.metadata["plan_length"] == 1
    assert result.metadata["seed_used"] == 99
    assert result.metadata["attempts"] == 1
    assert result.metadata["plan_actions"] == ["right"]
    assert result.plan_length == 1
    assert result.failure_reason is None
    assert result.seed_used == 99
    assert result.attempts == 1
