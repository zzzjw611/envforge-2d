from harness.agent import AgentPolicy, plan, replay_plan
from harness.objectives import ObjectiveEvaluator
from harness.schemas import (
    Action,
    EnvironmentSpec,
    GridWorld,
    ObjectType,
    Objective,
    TileType,
)


def make_world(
    grid: list[list[TileType]],
    objective_kind: str,
    *,
    start: tuple[int, int] = (0, 0),
    objects: dict[ObjectType, tuple[int, int]] | None = None,
) -> GridWorld:
    spec = EnvironmentSpec(
        name="agent-test",
        description="agent planner test world",
        width=len(grid[0]),
        height=len(grid),
        objectives=[Objective(kind=objective_kind)],
    )
    return GridWorld(spec=spec, grid=grid, start=start, objects=objects or {})


def assert_plan_succeeds(world: GridWorld, result) -> None:
    assert result.success is True
    assert result.failure_reason is None
    assert result.plan_length == len(result.actions)

    replay = replay_plan(world, result.actions)
    objective = world.spec.objectives[0]
    assert ObjectiveEvaluator().is_satisfied(
        objective,
        world,
        replay.final_state,
    )
    assert replay.final_state.dead is False


def test_simple_maze_reach_exit():
    world = make_world(
        [[TileType.EMPTY, TileType.EMPTY, TileType.EXIT]],
        "reach_exit",
    )

    result = plan(world)

    assert result.actions == [Action.RIGHT, Action.RIGHT]
    assert_plan_succeeds(world, result)


def test_replay_plan_returns_initial_and_final_trace():
    world = make_world(
        [[TileType.EMPTY, TileType.EMPTY, TileType.EXIT]],
        "reach_exit",
    )
    result = plan(world)

    replay = replay_plan(world, result.actions)

    assert len(replay.trace) == result.plan_length + 1
    assert replay.trace[0].agent_position == (0, 0)
    assert replay.final_state.agent_position == (2, 0)


def test_wall_avoidance():
    world = make_world(
        [
            [TileType.EMPTY, TileType.WALL, TileType.EXIT],
            [TileType.EMPTY, TileType.EMPTY, TileType.EMPTY],
        ],
        "reach_exit",
    )

    result = plan(world)

    assert result.actions == [
        Action.DOWN,
        Action.RIGHT,
        Action.RIGHT,
        Action.UP,
    ]
    assert_plan_succeeds(world, result)


def test_lava_avoidance():
    world = make_world(
        [
            [TileType.EMPTY, TileType.LAVA, TileType.EXIT],
            [TileType.EMPTY, TileType.EMPTY, TileType.EMPTY],
        ],
        "avoid_hazard_and_exit",
    )

    result = plan(world)

    assert Action.RIGHT not in result.actions[:1]
    assert_plan_succeeds(world, result)


def test_collect_key_then_exit():
    world = make_world(
        [[TileType.EMPTY, TileType.EMPTY, TileType.EXIT]],
        "collect_key_then_exit",
        objects={ObjectType.KEY: (1, 0)},
    )

    result = plan(world)

    assert Action.PICKUP in result.actions
    assert_plan_succeeds(world, result)


def test_key_door_objective_collect_key_unlock_door_reach_exit():
    world = make_world(
        [[
            TileType.EMPTY,
            TileType.EMPTY,
            TileType.LOCKED_DOOR,
            TileType.EXIT,
        ]],
        "key_door_exit",
        objects={ObjectType.KEY: (1, 0)},
    )

    result = plan(world)

    assert result.actions == [
        Action.PICKUP,
        Action.RIGHT,
        Action.UNLOCK,
        Action.RIGHT,
        Action.RIGHT,
    ]
    assert_plan_succeeds(world, result)


def test_pickup_can_then_exit():
    world = make_world(
        [[TileType.EMPTY, TileType.EMPTY, TileType.EXIT]],
        "pickup_can_then_exit",
        objects={ObjectType.CAN: (1, 0)},
    )

    result = AgentPolicy().plan(world)

    assert Action.PICKUP in result.actions
    assert_plan_succeeds(world, result)


def test_unsolvable_map_returns_clear_failure_reason():
    world = make_world(
        [[TileType.EMPTY, TileType.WALL, TileType.EXIT]],
        "reach_exit",
    )

    result = plan(world)

    assert result.success is False
    assert result.actions == []
    assert result.plan_length == 0
    assert result.failure_reason == "No valid plan found."


def test_planner_reports_max_expansion_limit():
    world = make_world(
        [[TileType.EMPTY, TileType.EMPTY, TileType.EXIT]],
        "reach_exit",
    )

    result = plan(world, max_expansions=0)

    assert result.success is False
    assert result.actions == []
    assert result.failure_reason == "No plan found before max_expansions=0."


def test_planner_does_not_count_dead_state_as_success():
    world = make_world(
        [[TileType.EMPTY, TileType.LAVA, TileType.EXIT]],
        "avoid_hazard_and_exit",
    )

    result = plan(world)

    assert result.success is False
    assert result.failure_reason == "No valid plan found."
