import pytest

from harness.objectives import (
    AvoidHazardAndExitObjective,
    CollectKeyThenExitObjective,
    KeyDoorExitObjective,
    ObjectiveEvaluator,
    PickupCanThenExitObjective,
    ReachExitObjective,
)
from harness.schemas import (
    EngineState,
    EnvironmentSpec,
    GridWorld,
    ObjectType,
    Objective,
    TileType,
)


def make_world(grid: list[list[TileType]]) -> GridWorld:
    spec = EnvironmentSpec(
        name="objective-test",
        description="objective behavior test world",
        width=len(grid[0]),
        height=len(grid),
    )
    return GridWorld(spec=spec, grid=grid, start=(0, 0))


def test_reach_exit_success():
    world = make_world([[TileType.EMPTY, TileType.EXIT]])
    state = EngineState(agent_position=(1, 0))

    assert ReachExitObjective().is_success(state, world) is True


def test_reach_exit_is_not_success_when_not_on_exit():
    world = make_world([[TileType.EMPTY, TileType.EXIT]])
    state = EngineState(agent_position=(0, 0))

    assert ReachExitObjective().is_success(state, world) is False


def test_collect_key_then_exit_success():
    world = make_world([[TileType.EMPTY, TileType.EXIT]])
    state = EngineState(
        agent_position=(1, 0),
        inventory=frozenset({ObjectType.KEY}),
    )

    assert CollectKeyThenExitObjective().is_success(state, world) is True


def test_collect_key_then_exit_is_not_success_without_key():
    world = make_world([[TileType.EMPTY, TileType.EXIT]])
    state = EngineState(agent_position=(1, 0))

    assert CollectKeyThenExitObjective().is_success(state, world) is False


def test_pickup_can_then_exit_success():
    world = make_world([[TileType.EMPTY, TileType.EXIT]])
    state = EngineState(
        agent_position=(1, 0),
        inventory=frozenset({ObjectType.CAN}),
    )

    assert PickupCanThenExitObjective().is_success(state, world) is True


def test_pickup_can_then_exit_is_not_success_without_can():
    world = make_world([[TileType.EMPTY, TileType.EXIT]])
    state = EngineState(agent_position=(1, 0))

    assert PickupCanThenExitObjective().is_success(state, world) is False


def test_key_door_exit_success():
    world = make_world(
        [[TileType.EMPTY, TileType.OPEN_DOOR, TileType.EXIT]]
    )
    state = EngineState(
        agent_position=(2, 0),
        inventory=frozenset({ObjectType.KEY}),
        door_states={(1, 0): TileType.OPEN_DOOR},
    )

    assert KeyDoorExitObjective().is_success(state, world) is True


def test_key_door_exit_is_not_success_when_door_is_locked():
    world = make_world(
        [[TileType.EMPTY, TileType.LOCKED_DOOR, TileType.EXIT]]
    )
    state = EngineState(
        agent_position=(2, 0),
        inventory=frozenset({ObjectType.KEY}),
        door_states={(1, 0): TileType.LOCKED_DOOR},
    )

    assert KeyDoorExitObjective().is_success(state, world) is False


def test_key_door_exit_requires_key_even_when_door_is_open():
    world = make_world(
        [[TileType.EMPTY, TileType.OPEN_DOOR, TileType.EXIT]]
    )
    state = EngineState(
        agent_position=(2, 0),
        door_states={(1, 0): TileType.OPEN_DOOR},
    )

    assert KeyDoorExitObjective().is_success(state, world) is False


def test_avoid_hazard_and_exit_success():
    world = make_world([[TileType.EMPTY, TileType.LAVA, TileType.EXIT]])
    state = EngineState(agent_position=(2, 0), dead=False)

    assert AvoidHazardAndExitObjective().is_success(state, world) is True


@pytest.mark.parametrize(
    "objective",
    [
        ReachExitObjective(),
        CollectKeyThenExitObjective(),
        PickupCanThenExitObjective(),
        KeyDoorExitObjective(),
        AvoidHazardAndExitObjective(),
    ],
)
def test_objectives_fail_when_agent_is_dead(objective):
    world = make_world([[TileType.EXIT]])
    state = EngineState(
        agent_position=(0, 0),
        inventory=frozenset({ObjectType.KEY, ObjectType.CAN}),
        door_states={(0, 0): TileType.OPEN_DOOR},
        dead=True,
    )

    assert objective.is_success(state, world) is False
    assert objective.is_failure(state, world) is True


def test_objective_descriptions_are_human_readable():
    descriptions = [
        ReachExitObjective().describe(),
        CollectKeyThenExitObjective().describe(),
        PickupCanThenExitObjective().describe(),
        KeyDoorExitObjective().describe(),
        AvoidHazardAndExitObjective().describe(),
    ]

    assert all(description.endswith(".") for description in descriptions)


def test_objective_evaluator_uses_registered_objective_kind():
    world = make_world([[TileType.EXIT]])
    world.spec.objectives.append(Objective(kind="reach_exit"))
    state = EngineState(agent_position=(0, 0))

    assert ObjectiveEvaluator().all_satisfied(world, state) is True


def test_objective_evaluator_unknown_kind_is_not_satisfied():
    world = make_world([[TileType.EXIT]])
    state = EngineState(agent_position=(0, 0))

    assert (
        ObjectiveEvaluator().is_satisfied(
            Objective(kind="not_supported"),
            world,
            state,
        )
        is False
    )
