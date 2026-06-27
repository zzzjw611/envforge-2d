from harness.engine import GridEngine
from harness.schemas import (
    Action,
    EngineState,
    EnvironmentSpec,
    GridWorld,
    ObjectType,
    TileType,
)


def make_world(
    grid: list[list[TileType]],
    start: tuple[int, int] = (0, 0),
    objects: dict[ObjectType, tuple[int, int]] | None = None,
) -> GridWorld:
    spec = EnvironmentSpec(
        name="engine-test",
        description="engine behavior test world",
        width=len(grid[0]),
        height=len(grid),
    )
    return GridWorld(spec=spec, grid=grid, start=start, objects=objects or {})


def test_movement_into_empty_tile():
    world = make_world(
        [
            [TileType.EMPTY, TileType.EMPTY],
        ]
    )
    engine = GridEngine(world)

    state = engine.step(Action.RIGHT)

    assert state.agent_position == (1, 0)
    assert state.object_positions[ObjectType.AGENT] == (1, 0)
    assert state.step_count == 1


def test_wall_collision_blocks_movement():
    world = make_world(
        [
            [TileType.EMPTY, TileType.WALL],
        ]
    )
    engine = GridEngine(world)

    state = engine.step(Action.RIGHT)

    assert state.agent_position == (0, 0)
    assert state.step_count == 1


def test_locked_door_blocks_movement():
    world = make_world(
        [
            [TileType.EMPTY, TileType.LOCKED_DOOR],
        ]
    )
    engine = GridEngine(world)

    state = engine.step(Action.RIGHT)

    assert state.agent_position == (0, 0)
    assert state.door_states[(1, 0)] is TileType.LOCKED_DOOR
    assert state.step_count == 1


def test_unlock_door_with_key():
    world = make_world(
        [
            [TileType.EMPTY, TileType.LOCKED_DOOR],
        ]
    )
    state = EngineState(
        agent_position=(0, 0),
        inventory=frozenset({ObjectType.KEY}),
        door_states={(1, 0): TileType.LOCKED_DOOR},
    )
    engine = GridEngine(world, state)

    unlocked = engine.step(Action.UNLOCK)
    moved = engine.step(Action.RIGHT)

    assert unlocked.door_states[(1, 0)] is TileType.OPEN_DOOR
    assert moved.agent_position == (1, 0)
    assert moved.step_count == 2


def test_unlock_requires_adjacent_door_even_with_key():
    world = make_world(
        [
            [TileType.EMPTY, TileType.EMPTY, TileType.LOCKED_DOOR],
        ]
    )
    state = EngineState(
        agent_position=(0, 0),
        inventory=frozenset({ObjectType.KEY}),
        door_states={(2, 0): TileType.LOCKED_DOOR},
    )
    engine = GridEngine(world, state)

    next_state = engine.step(Action.UNLOCK)

    assert next_state.door_states[(2, 0)] is TileType.LOCKED_DOOR
    assert next_state.step_count == 1


def test_cannot_unlock_door_without_key():
    world = make_world(
        [
            [TileType.EMPTY, TileType.LOCKED_DOOR],
        ]
    )
    engine = GridEngine(world)

    state = engine.step(Action.UNLOCK)

    assert state.door_states[(1, 0)] is TileType.LOCKED_DOOR
    assert state.step_count == 1


def test_stepping_on_lava_causes_dead_state():
    world = make_world(
        [
            [TileType.EMPTY, TileType.LAVA],
        ]
    )
    engine = GridEngine(world)

    state = engine.step(Action.RIGHT)

    assert state.agent_position == (1, 0)
    assert state.dead is True
    assert state.step_count == 1


def test_pickup_key():
    world = make_world(
        [
            [TileType.EMPTY, TileType.EMPTY],
        ],
        objects={ObjectType.KEY: (1, 0)},
    )
    engine = GridEngine(world)

    state = engine.step(Action.PICKUP)

    assert ObjectType.KEY in state.inventory
    assert ObjectType.KEY not in state.object_positions
    assert state.step_count == 1


def test_pickup_key_on_same_tile():
    world = make_world(
        [
            [TileType.EMPTY],
        ],
        objects={ObjectType.KEY: (0, 0)},
    )
    engine = GridEngine(world)

    state = engine.step(Action.PICKUP)

    assert ObjectType.KEY in state.inventory
    assert ObjectType.KEY not in state.object_positions


def test_pickup_can():
    world = make_world(
        [
            [TileType.EMPTY, TileType.EMPTY],
        ],
        objects={ObjectType.CAN: (1, 0)},
    )
    engine = GridEngine(world)

    state = engine.step(Action.PICKUP)

    assert ObjectType.CAN in state.inventory
    assert ObjectType.CAN not in state.object_positions
    assert state.step_count == 1


def test_wait_increments_step_count():
    world = make_world(
        [
            [TileType.EMPTY],
        ]
    )
    engine = GridEngine(world)
    before = engine.state

    state = engine.step(Action.WAIT)

    assert state.agent_position == before.agent_position
    assert state.inventory == before.inventory
    assert state.object_positions == before.object_positions
    assert state.door_states == before.door_states
    assert state.dead == before.dead
    assert state.step_count == before.step_count + 1
