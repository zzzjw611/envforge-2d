"""Deterministic procedural grid-world generation."""

from __future__ import annotations

import random

from harness.schemas import EnvironmentSpec, GridWorld, ObjectType, Position, TileType

ASCII_TILES: dict[TileType, str] = {
    TileType.EMPTY: ".",
    TileType.WALL: "#",
    TileType.LAVA: "~",
    TileType.LOCKED_DOOR: "D",
    TileType.OPEN_DOOR: "d",
    TileType.EXIT: "E",
    TileType.TABLE: "T",
}


class EnvironmentGenerator:
    """Generate concrete grid-world layouts from structured specs."""

    def generate(self, spec: EnvironmentSpec, seed: int | None = None) -> GridWorld:
        """Generate a deterministic grid-world for a structured spec."""

        return generate_world(spec, seed=seed)


def generate_world(spec: EnvironmentSpec, seed: int | None = None) -> GridWorld:
    """Convert an `EnvironmentSpec` into a concrete 2D grid-world."""

    active_seed = seed if seed is not None else (spec.seed if spec.seed is not None else 0)
    rng = random.Random(f"{spec.name}:{spec.theme}:{active_seed}")
    width = max(3, spec.width)
    height = max(3, spec.height)

    grid = _empty_grid(width, height)
    _add_boundary_walls(grid)

    start = (1, rng.randint(1, height - 2))
    exit_pos = (width - 2, rng.randint(1, height - 2))
    path = _carve_path(grid, start, exit_pos)
    protected = set(path)
    protected.update({start, exit_pos})

    objects: dict[ObjectType, Position] = {ObjectType.AGENT: start}
    grid[exit_pos[1]][exit_pos[0]] = TileType.EXIT

    required = set(spec.required_objects)
    objective_kind = spec.objectives[0].kind if spec.objectives else "reach_exit"
    needs_key = "key" in required or objective_kind in {
        "collect_key_then_exit",
        "key_door_exit",
    }
    needs_door = "locked_door" in required or objective_kind == "key_door_exit"
    needs_can = "can" in required or objective_kind == "pickup_can_then_exit"
    needs_table = "table" in required or spec.theme == "warehouse" or needs_can
    needs_lava = (
        "lava" in required
        or "hazard" in required
        or spec.constraints.get("hazard_type") == "lava"
        or objective_kind == "avoid_hazard_and_exit"
    )

    if needs_key:
        key_pos = _choose_path_position(path, 1, max(1, len(path) // 3))
        objects[ObjectType.KEY] = key_pos
        protected.add(key_pos)

    if needs_door:
        door_pos = _choose_path_position(path, max(2, len(path) // 2), len(path) - 2)
        grid[door_pos[1]][door_pos[0]] = TileType.LOCKED_DOOR
        protected.add(door_pos)

    if needs_table:
        table_pos = _find_open_position(grid, rng, protected)
        grid[table_pos[1]][table_pos[0]] = TileType.TABLE
        protected.add(table_pos)

    if needs_can:
        can_pos = _adjacent_open_position(grid, table_pos, protected) if needs_table else None
        if can_pos is None:
            can_pos = _find_open_position(grid, rng, protected)
        objects[ObjectType.CAN] = can_pos
        protected.add(can_pos)

    if needs_lava:
        _add_lava(grid, rng, protected, int(spec.constraints.get("hazard_count", 4)))

    _add_internal_walls(grid, rng, protected, _wall_density(spec))

    return GridWorld(
        spec=spec,
        grid=grid,
        start=start,
        objects=objects,
        metadata={
            "seed": active_seed,
            "generator": "deterministic_procedural_v1",
            "path_length_hint": len(path),
        },
    )


def world_to_ascii(world: GridWorld) -> str:
    """Render a generated world to compact ASCII for tests and debugging."""

    rows: list[str] = []
    object_positions = {position: kind for kind, position in world.objects.items()}
    for y, row in enumerate(world.grid):
        chars: list[str] = []
        for x, tile in enumerate(row):
            position = (x, y)
            if object_positions.get(position) is ObjectType.AGENT:
                chars.append("A")
            elif object_positions.get(position) is ObjectType.KEY:
                chars.append("K")
            elif object_positions.get(position) is ObjectType.CAN:
                chars.append("C")
            else:
                chars.append(ASCII_TILES[tile])
        rows.append("".join(chars))
    return "\n".join(rows)


def _empty_grid(width: int, height: int) -> list[list[TileType]]:
    return [[TileType.EMPTY for _ in range(width)] for _ in range(height)]


def _add_boundary_walls(grid: list[list[TileType]]) -> None:
    width = len(grid[0])
    height = len(grid)
    for x in range(width):
        grid[0][x] = TileType.WALL
        grid[height - 1][x] = TileType.WALL
    for y in range(height):
        grid[y][0] = TileType.WALL
        grid[y][width - 1] = TileType.WALL


def _carve_path(
    grid: list[list[TileType]],
    start: Position,
    exit_pos: Position,
) -> list[Position]:
    path: list[Position] = []
    x, y = start
    end_x, end_y = exit_pos

    step_x = 1 if end_x >= x else -1
    while x != end_x:
        path.append((x, y))
        grid[y][x] = TileType.EMPTY
        x += step_x

    step_y = 1 if end_y >= y else -1
    while y != end_y:
        path.append((x, y))
        grid[y][x] = TileType.EMPTY
        y += step_y

    path.append(exit_pos)
    grid[exit_pos[1]][exit_pos[0]] = TileType.EMPTY
    return path


def _choose_path_position(path: list[Position], start_index: int, end_index: int) -> Position:
    low = max(1, min(start_index, len(path) - 2))
    high = max(low, min(end_index, len(path) - 2))
    return path[(low + high) // 2]


def _find_open_position(
    grid: list[list[TileType]],
    rng: random.Random,
    protected: set[Position],
) -> Position:
    candidates = [
        (x, y)
        for y in range(1, len(grid) - 1)
        for x in range(1, len(grid[y]) - 1)
        if grid[y][x] is TileType.EMPTY and (x, y) not in protected
    ]
    if not candidates:
        raise ValueError("no open position available for required object")
    return rng.choice(candidates)


def _adjacent_open_position(
    grid: list[list[TileType]],
    origin: Position,
    protected: set[Position],
) -> Position | None:
    x, y = origin
    for position in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
        px, py = position
        if (
            0 < py < len(grid) - 1
            and 0 < px < len(grid[py]) - 1
            and grid[py][px] is TileType.EMPTY
            and position not in protected
        ):
            return position
    return None


def _add_lava(
    grid: list[list[TileType]],
    rng: random.Random,
    protected: set[Position],
    count: int,
) -> None:
    for _ in range(max(0, count)):
        try:
            position = _find_open_position(grid, rng, protected)
        except ValueError:
            return
        x, y = position
        grid[y][x] = TileType.LAVA
        protected.add(position)


def _add_internal_walls(
    grid: list[list[TileType]],
    rng: random.Random,
    protected: set[Position],
    density: float,
) -> None:
    candidates = [
        (x, y)
        for y in range(1, len(grid) - 1)
        for x in range(1, len(grid[y]) - 1)
        if grid[y][x] is TileType.EMPTY and (x, y) not in protected
    ]
    rng.shuffle(candidates)
    wall_count = int(len(candidates) * density)
    for x, y in candidates[:wall_count]:
        grid[y][x] = TileType.WALL


def _wall_density(spec: EnvironmentSpec) -> float:
    raw_density = str(spec.constraints.get("wall_density", "")).lower()
    raw_complexity = str(spec.constraints.get("complexity", "")).lower()
    hint = raw_density or raw_complexity

    if hint == "high":
        return 0.18
    if hint == "medium":
        return 0.10
    if hint == "low":
        return 0.04
    if spec.theme in {"maze", "dungeon"}:
        return 0.08
    return 0.02

