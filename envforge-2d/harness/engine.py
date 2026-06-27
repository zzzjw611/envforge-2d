"""Deterministic 2D grid-world state transition engine."""

from __future__ import annotations

from harness.schemas import (
    Action,
    EngineState,
    GridWorld,
    ObjectType,
    Position,
    TileType,
)


MOVE_DELTAS: dict[Action, Position] = {
    Action.UP: (0, -1),
    Action.DOWN: (0, 1),
    Action.LEFT: (-1, 0),
    Action.RIGHT: (1, 0),
}


class GridEngine:
    """Apply deterministic actions to a grid-world state."""

    def __init__(self, world: GridWorld | None = None, state: EngineState | None = None):
        """Create an engine with optional world and starting state."""

        self.world = world
        self.state = state if state is not None else (
            self.initial_state(world) if world is not None else None
        )

    def initial_state(self, world: GridWorld) -> EngineState:
        """Create an engine state from a generated world."""

        object_positions: dict[ObjectType, Position] = {}
        agent_position = world.start

        for raw_kind, position in world.objects.items():
            kind = self._object_type(raw_kind)
            if kind is ObjectType.AGENT:
                agent_position = position
            elif kind in {ObjectType.KEY, ObjectType.CAN}:
                object_positions[kind] = position

        object_positions[ObjectType.AGENT] = agent_position

        door_states: dict[Position, TileType] = {}
        for y, row in enumerate(world.grid):
            for x, raw_tile in enumerate(row):
                tile = self._tile_type(raw_tile)
                if tile in {TileType.LOCKED_DOOR, TileType.OPEN_DOOR}:
                    door_states[(x, y)] = tile

        return EngineState(
            agent_position=agent_position,
            object_positions=object_positions,
            door_states=door_states,
        )

    def step(self, action: Action) -> EngineState:
        """Apply exactly one action transition and return the new state."""

        if self.world is None or self.state is None:
            raise ValueError("GridEngine requires a world before step() can run")

        if self.state.dead:
            self.state = self._replace(step_count=self.state.step_count + 1)
            return self.state

        if action in MOVE_DELTAS:
            self.state = self._move(action)
        elif action is Action.PICKUP:
            self.state = self._pickup()
        elif action is Action.UNLOCK:
            self.state = self._unlock()
        elif action is Action.WAIT:
            self.state = self._replace(step_count=self.state.step_count + 1)
        else:
            raise ValueError(f"unsupported action: {action}")

        return self.state

    def _move(self, action: Action) -> EngineState:
        dx, dy = MOVE_DELTAS[action]
        x, y = self.state.agent_position
        destination = (x + dx, y + dy)
        tile = self._tile_at(destination)

        if tile in {TileType.WALL, TileType.LOCKED_DOOR}:
            return self._replace(step_count=self.state.step_count + 1)

        return self._replace(
            agent_position=destination,
            dead=tile is TileType.LAVA,
            step_count=self.state.step_count + 1,
        )

    def _pickup(self) -> EngineState:
        inventory = set(self.state.inventory)
        object_positions = dict(self.state.object_positions)

        for kind in (ObjectType.KEY, ObjectType.CAN):
            position = object_positions.get(kind)
            if position is not None and self._is_same_or_adjacent(position):
                inventory.add(kind)
                del object_positions[kind]
                break

        return self._replace(
            inventory=frozenset(inventory),
            object_positions=object_positions,
            step_count=self.state.step_count + 1,
        )

    def _unlock(self) -> EngineState:
        door_states = dict(self.state.door_states)

        if ObjectType.KEY in self.state.inventory:
            for position, tile in sorted(door_states.items()):
                if tile is TileType.LOCKED_DOOR and self._is_adjacent(position):
                    door_states[position] = TileType.OPEN_DOOR
                    break

        return self._replace(
            door_states=door_states,
            step_count=self.state.step_count + 1,
        )

    def _replace(self, **changes: object) -> EngineState:
        values = {
            "agent_position": self.state.agent_position,
            "inventory": self.state.inventory,
            "object_positions": dict(self.state.object_positions),
            "door_states": dict(self.state.door_states),
            "dead": self.state.dead,
            "step_count": self.state.step_count,
        }
        values.update(changes)
        object_positions = dict(values["object_positions"])
        object_positions[ObjectType.AGENT] = values["agent_position"]
        values["object_positions"] = object_positions
        return EngineState(**values)

    def _tile_at(self, position: Position) -> TileType:
        x, y = position
        if self.world is None:
            raise ValueError("world is required for tile lookup")
        if y < 0 or y >= len(self.world.grid):
            return TileType.WALL
        if x < 0 or x >= len(self.world.grid[y]):
            return TileType.WALL
        if position in self.state.door_states:
            return self.state.door_states[position]
        return self._tile_type(self.world.grid[y][x])

    def _is_same_or_adjacent(self, position: Position) -> bool:
        return position == self.state.agent_position or self._is_adjacent(position)

    def _is_adjacent(self, position: Position) -> bool:
        ax, ay = self.state.agent_position
        x, y = position
        return abs(ax - x) + abs(ay - y) == 1

    def _tile_type(self, raw_tile: TileType | str) -> TileType:
        if isinstance(raw_tile, TileType):
            return raw_tile
        aliases = {
            ".": TileType.EMPTY,
            "#": TileType.WALL,
            "~": TileType.LAVA,
            "D": TileType.LOCKED_DOOR,
            "d": TileType.OPEN_DOOR,
            "E": TileType.EXIT,
            "T": TileType.TABLE,
            "S": TileType.EMPTY,
        }
        if raw_tile in aliases:
            return aliases[raw_tile]
        return TileType(raw_tile)

    def _object_type(self, raw_kind: ObjectType | str) -> ObjectType:
        if isinstance(raw_kind, ObjectType):
            return raw_kind
        return ObjectType(raw_kind)
