"""Optional rendering helpers for EnvForge-2D worlds."""

from __future__ import annotations

from collections.abc import Sequence

from harness.engine import GridEngine
from harness.generator import world_to_ascii
from harness.schemas import Action, EngineState, GridWorld, ObjectType, TileType

TILE_COLORS = {
    TileType.EMPTY: (238, 238, 232),
    TileType.WALL: (50, 54, 62),
    TileType.LAVA: (214, 71, 45),
    TileType.LOCKED_DOOR: (126, 77, 35),
    TileType.OPEN_DOOR: (184, 139, 87),
    TileType.EXIT: (75, 151, 108),
    TileType.TABLE: (142, 104, 77),
}

OBJECT_COLORS = {
    ObjectType.AGENT: (53, 112, 210),
    ObjectType.KEY: (230, 188, 63),
    ObjectType.CAN: (118, 168, 187),
}


class AsciiRenderer:
    """Render grid-world layouts as plain text."""

    def render_world(self, world: GridWorld) -> str:
        """Render the current static world grid as ASCII text."""

        return world_to_ascii(world)


def render_world(
    world: GridWorld,
    actions: Sequence[Action | str] | None = None,
    objective_text: str | None = None,
    delay_ms: int = 200,
    success: bool | None = None,
) -> bool:
    """Render a pygame animation of a world and optional action plan.

    Pygame is imported lazily so the rest of the project works without it.
    Returns `True` if a pygame render loop was started, otherwise `False`.
    """

    try:
        import pygame
    except ImportError:
        print("Pygame is not installed; skipping visual render. Use --no-render for terminal-only runs.")
        return False

    frames = _replay_frames(world, actions or [])
    cell_size = _cell_size(world)
    panel_height = 96
    width = world.spec.width * cell_size
    height = world.spec.height * cell_size + panel_height

    pygame.init()
    screen = pygame.display.set_mode((width, height))
    pygame.display.set_caption("EnvForge-2D")
    font = pygame.font.SysFont("Arial", 18)
    clock = pygame.time.Clock()

    try:
        for frame_index, state in enumerate(frames):
            if _handle_quit_events(pygame):
                return False
            _draw_frame(
                pygame=pygame,
                screen=screen,
                font=font,
                world=world,
                state=state,
                cell_size=cell_size,
                panel_height=panel_height,
                objective_text=objective_text,
                frame_index=frame_index,
                total_frames=len(frames),
                success=None if frame_index < len(frames) - 1 else success,
            )
            pygame.display.flip()
            pygame.time.delay(max(0, delay_ms))
            clock.tick(60)

        _hold_final_frame(pygame, delay_ms=max(700, delay_ms * 3))
        return True
    finally:
        pygame.quit()


def _replay_frames(
    world: GridWorld,
    actions: Sequence[Action | str],
) -> list[EngineState]:
    engine = GridEngine(world)
    if engine.state is None:
        return []

    frames = [engine.state]
    for action in actions:
        frames.append(engine.step(_coerce_action(action)))
    return frames


def _coerce_action(action: Action | str) -> Action:
    if isinstance(action, Action):
        return action
    return Action(action)


def _cell_size(world: GridWorld) -> int:
    longest_side = max(world.spec.width, world.spec.height)
    if longest_side <= 10:
        return 48
    if longest_side <= 16:
        return 40
    return 32


def _handle_quit_events(pygame) -> bool:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            return True
    return False


def _draw_frame(
    *,
    pygame,
    screen,
    font,
    world: GridWorld,
    state: EngineState,
    cell_size: int,
    panel_height: int,
    objective_text: str | None,
    frame_index: int,
    total_frames: int,
    success: bool | None,
) -> None:
    screen.fill((24, 27, 31))
    _draw_grid(pygame, screen, world, state, cell_size)
    _draw_status_panel(
        screen=screen,
        font=font,
        world=world,
        state=state,
        cell_size=cell_size,
        panel_height=panel_height,
        objective_text=objective_text,
        frame_index=frame_index,
        total_frames=total_frames,
        success=success,
    )


def _draw_grid(pygame, screen, world: GridWorld, state: EngineState, cell_size: int) -> None:
    for y, row in enumerate(world.grid):
        for x, tile in enumerate(row):
            draw_tile = state.door_states.get((x, y), tile)
            rect = pygame.Rect(x * cell_size, y * cell_size, cell_size, cell_size)
            pygame.draw.rect(screen, TILE_COLORS[draw_tile], rect)
            pygame.draw.rect(screen, (28, 31, 36), rect, 1)

    for kind in (ObjectType.KEY, ObjectType.CAN):
        position = state.object_positions.get(kind)
        if position is not None:
            _draw_object(pygame, screen, kind, position, cell_size)

    _draw_object(pygame, screen, ObjectType.AGENT, state.agent_position, cell_size)


def _draw_object(
    pygame,
    screen,
    kind: ObjectType,
    position: tuple[int, int],
    cell_size: int,
) -> None:
    x, y = position
    center = (x * cell_size + cell_size // 2, y * cell_size + cell_size // 2)
    radius = max(7, cell_size // 4)
    pygame.draw.circle(screen, OBJECT_COLORS[kind], center, radius)
    pygame.draw.circle(screen, (24, 27, 31), center, radius, 2)


def _draw_status_panel(
    *,
    screen,
    font,
    world: GridWorld,
    state: EngineState,
    cell_size: int,
    panel_height: int,
    objective_text: str | None,
    frame_index: int,
    total_frames: int,
    success: bool | None,
) -> None:
    top = world.spec.height * cell_size
    panel = screen.get_rect().copy()
    panel.top = top
    panel.height = panel_height
    screen.fill((245, 245, 240), panel)

    objective = objective_text or (
        world.spec.objectives[0].kind if world.spec.objectives else "objective: none"
    )
    inventory = ", ".join(sorted(item.value for item in state.inventory)) or "empty"
    status = "RUNNING"
    if success is not None:
        status = "SUCCESS" if success and not state.dead else "FAILURE"
    if state.dead:
        status = "FAILURE"

    lines = [
        f"Objective: {objective}",
        f"Step: {state.step_count} ({frame_index + 1}/{total_frames})",
        f"Inventory: {inventory}",
        f"Status: {status}",
    ]
    for index, line in enumerate(lines):
        text = font.render(line, True, (30, 34, 39))
        screen.blit(text, (12, top + 10 + index * 21))


def _hold_final_frame(pygame, delay_ms: int) -> None:
    deadline = pygame.time.get_ticks() + delay_ms
    while pygame.time.get_ticks() < deadline:
        if _handle_quit_events(pygame):
            return
        pygame.time.delay(50)

