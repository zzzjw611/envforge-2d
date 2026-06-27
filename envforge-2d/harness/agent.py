"""Rule-based BFS planner for deterministic grid-world tasks."""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass

from harness.engine import GridEngine
from harness.objectives import GridObjective, ObjectiveEvaluator
from harness.schemas import Action, EngineState, GridWorld, ObjectType, Objective

ObjectiveInput = GridObjective | Objective | str
StateSignature = tuple[
    tuple[int, int],
    tuple[str, ...],
    tuple[tuple[tuple[int, int], str], ...],
    tuple[tuple[str, tuple[int, int]], ...],
    bool,
]

SEARCH_ACTIONS: tuple[Action, ...] = (
    Action.PICKUP,
    Action.UNLOCK,
    Action.UP,
    Action.DOWN,
    Action.LEFT,
    Action.RIGHT,
)


@dataclass(frozen=True)
class PlanResult:
    """Result returned by the BFS planner."""

    success: bool
    actions: list[Action]
    plan_length: int
    failure_reason: str | None = None


@dataclass(frozen=True)
class ReplayResult:
    """Execution trace produced by replaying a plan through the engine."""

    final_state: EngineState
    trace: list[EngineState]


class AgentPolicy:
    """Deterministic policy wrapper around the BFS planner."""

    def __init__(self, max_steps: int = 200, max_expansions: int = 10_000):
        self.max_steps = max_steps
        self.max_expansions = max_expansions

    def plan(
        self,
        world: GridWorld,
        objective: ObjectiveInput | None = None,
    ) -> PlanResult:
        """Plan a valid action sequence for the given world and objective."""

        return plan(
            world,
            objective,
            max_steps=self.max_steps,
            max_expansions=self.max_expansions,
        )


def plan(
    world: GridWorld,
    objective: ObjectiveInput | None = None,
    *,
    max_steps: int = 200,
    max_expansions: int = 10_000,
) -> PlanResult:
    """Find a deterministic BFS plan using `GridEngine.step()` transitions."""

    checker = _resolve_objective(world, objective)
    if checker is None:
        return PlanResult(
            success=False,
            actions=[],
            plan_length=0,
            failure_reason="No supported objective was provided.",
        )

    initial_state = GridEngine(world).state
    if initial_state is None:
        return PlanResult(
            success=False,
            actions=[],
            plan_length=0,
            failure_reason="World could not produce an initial engine state.",
        )

    if checker.is_failure(initial_state, world):
        return PlanResult(
            success=False,
            actions=[],
            plan_length=0,
            failure_reason="Initial state already fails the objective.",
        )

    if checker.is_success(initial_state, world):
        return PlanResult(success=True, actions=[], plan_length=0)

    queue: deque[tuple[EngineState, list[Action]]] = deque([(initial_state, [])])
    visited = {_state_signature(initial_state)}
    expansions = 0

    while queue:
        state, actions = queue.popleft()
        expansions += 1

        if expansions > max_expansions:
            return PlanResult(
                success=False,
                actions=[],
                plan_length=0,
                failure_reason=f"No plan found before max_expansions={max_expansions}.",
            )

        if len(actions) >= max_steps:
            continue

        for action in SEARCH_ACTIONS:
            next_state = GridEngine(world, state).step(action)
            signature = _state_signature(next_state)

            if signature in visited:
                continue
            visited.add(signature)

            if next_state.dead or checker.is_failure(next_state, world):
                continue

            next_actions = [*actions, action]
            if checker.is_success(next_state, world):
                return PlanResult(
                    success=True,
                    actions=next_actions,
                    plan_length=len(next_actions),
                )

            queue.append((next_state, next_actions))

    return PlanResult(
        success=False,
        actions=[],
        plan_length=0,
        failure_reason="No valid plan found.",
    )


def replay_plan(world: GridWorld, actions: list[Action]) -> ReplayResult:
    """Replay actions through the engine and return final state plus trace."""

    engine = GridEngine(world)
    if engine.state is None:
        raise ValueError("world could not produce an initial engine state")

    trace = [engine.state]
    for action in actions:
        trace.append(engine.step(action))

    return ReplayResult(final_state=trace[-1], trace=trace)


def _resolve_objective(
    world: GridWorld,
    objective: ObjectiveInput | None,
) -> GridObjective | None:
    if objective is None:
        if not world.spec.objectives:
            return None
        objective = world.spec.objectives[0]

    if isinstance(objective, (Objective, str)):
        return ObjectiveEvaluator().build(objective)

    return objective


def _state_signature(state: EngineState) -> StateSignature:
    inventory = tuple(sorted(item.value for item in state.inventory))
    door_states = tuple(
        sorted(
            (position, tile.value)
            for position, tile in state.door_states.items()
        )
    )
    object_positions = tuple(
        sorted(
            (kind.value if isinstance(kind, ObjectType) else str(kind), position)
            for kind, position in state.object_positions.items()
        )
    )
    return (
        state.agent_position,
        inventory,
        door_states,
        object_positions,
        state.dead,
    )
