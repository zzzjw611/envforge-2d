from harness.agent import plan
from harness.engine import GridEngine
from harness.generator import EnvironmentGenerator, generate_world, world_to_ascii
from harness.parser import parse_command
from harness.schemas import GridWorld, ObjectType, TileType


def world_signature(world: GridWorld):
    return (
        world_to_ascii(world),
        tuple(sorted((kind.value, position) for kind, position in world.objects.items())),
    )


def find_tiles(world: GridWorld, tile: TileType) -> list[tuple[int, int]]:
    return [
        (x, y)
        for y, row in enumerate(world.grid)
        for x, current_tile in enumerate(row)
        if current_tile is tile
    ]


def assert_within_bounds(world: GridWorld, position: tuple[int, int]) -> None:
    x, y = position
    assert 0 <= x < world.spec.width
    assert 0 <= y < world.spec.height


def test_deterministic_generation_with_same_seed():
    spec = parse_command("make a maze with an exit")

    first = generate_world(spec, seed=11)
    second = generate_world(spec, seed=11)

    assert world_signature(first) == world_signature(second)


def test_different_seeds_produce_different_layouts_or_object_placements():
    spec = parse_command("make a maze with an exit")

    first = generate_world(spec, seed=1)
    second = generate_world(spec, seed=2)

    assert world_signature(first) != world_signature(second)


def test_seed_override_takes_precedence_over_spec_seed():
    spec = parse_command("make a maze with an exit seed 99")

    world = generate_world(spec, seed=12)

    assert world.metadata["seed"] == 12


def test_world_to_ascii_contains_required_symbols():
    spec = parse_command("make a dungeon with key locked door lava and exit")
    world = generate_world(spec, seed=4)
    output = world_to_ascii(world)

    assert "A" in output
    assert "K" in output
    assert "D" in output
    assert "E" in output
    assert "~" in output


def test_maze_world_has_agent_and_exit():
    spec = parse_command("make a maze with a goal")
    world = EnvironmentGenerator().generate(spec, seed=3)

    assert ObjectType.AGENT in world.objects
    assert world.objects[ObjectType.AGENT] == world.start
    assert find_tiles(world, TileType.EXIT)
    assert len(world.grid) == spec.height
    assert all(len(row) == spec.width for row in world.grid)


def test_key_door_world_has_key_locked_door_and_exit():
    spec = parse_command("make a dungeon with key locked door and exit")
    world = generate_world(spec, seed=4)

    assert ObjectType.KEY in world.objects
    assert find_tiles(world, TileType.LOCKED_DOOR)
    assert find_tiles(world, TileType.EXIT)


def test_warehouse_world_has_table_can_and_exit():
    spec = parse_command("create warehouse pickup can from table to exit")
    world = generate_world(spec, seed=5)

    assert ObjectType.CAN in world.objects
    assert find_tiles(world, TileType.TABLE)
    assert find_tiles(world, TileType.EXIT)


def test_lava_hazard_world_has_lava_tiles():
    spec = parse_command("make a cave with lava hazards to avoid")
    world = generate_world(spec, seed=6)

    assert find_tiles(world, TileType.LAVA)


def test_no_overlapping_object_positions():
    spec = parse_command("create warehouse pickup can from table to exit")
    world = generate_world(spec, seed=7)

    positions = list(world.objects.values())

    assert len(positions) == len(set(positions))


def test_all_required_objects_are_within_bounds_and_not_on_walls_or_lava():
    spec = parse_command("make a dungeon with key locked door lava and exit")
    world = generate_world(spec, seed=8)

    for position in world.objects.values():
        x, y = position
        assert_within_bounds(world, position)
        assert world.grid[y][x] not in {TileType.WALL, TileType.LAVA}

    for tile in (TileType.LOCKED_DOOR, TileType.EXIT, TileType.LAVA):
        for position in find_tiles(world, tile):
            assert_within_bounds(world, position)


def test_boundary_walls_exist():
    spec = parse_command("make a maze with an exit")
    world = generate_world(spec, seed=9)

    width = world.spec.width
    height = world.spec.height

    assert all(world.grid[0][x] is TileType.WALL for x in range(width))
    assert all(world.grid[height - 1][x] is TileType.WALL for x in range(width))
    assert all(world.grid[y][0] is TileType.WALL for y in range(height))
    assert all(world.grid[y][width - 1] is TileType.WALL for y in range(height))


def test_generated_world_is_compatible_with_engine_and_planner():
    spec = parse_command("make a dungeon with key locked door lava and exit")
    world = generate_world(spec, seed=10)

    engine = GridEngine(world)
    result = plan(world)

    assert engine.state is not None
    assert engine.state.agent_position == world.start
    assert result.success is True
