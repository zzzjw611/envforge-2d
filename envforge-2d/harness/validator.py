"""Solvability validation for generated grid-world environments."""

from __future__ import annotations

from harness.agent import ObjectiveInput, PlanResult, plan
from harness.generator import generate_world
from harness.schemas import EnvironmentSpec, GridWorld, ValidationResult


class EnvironmentValidator:
    """Check generated environments for structural validity and solvability."""

    def validate(
        self,
        world: GridWorld,
        objective: ObjectiveInput | None = None,
    ) -> ValidationResult:
        """Validate a world using the BFS planner."""

        return validate_world(world, objective)


def validate_world(
    world: GridWorld,
    objective: ObjectiveInput | None = None,
) -> ValidationResult:
    """Return whether a single world is structurally valid and solvable."""

    issues = _structural_issues(world)
    if issues:
        return _result_from_plan(
            plan_result=None,
            is_valid=False,
            issues=issues,
            seed_used=world.metadata.get("seed"),
            attempts=1,
            failure_reason="World failed structural validation.",
        )

    plan_result = plan(world, objective)
    if plan_result.success:
        return _result_from_plan(
            plan_result=plan_result,
            is_valid=True,
            issues=[],
            seed_used=world.metadata.get("seed"),
            attempts=1,
            failure_reason=None,
        )

    failure_reason = plan_result.failure_reason or "No valid plan found."
    return _result_from_plan(
        plan_result=plan_result,
        is_valid=False,
        issues=[failure_reason],
        seed_used=world.metadata.get("seed"),
        attempts=1,
        failure_reason=failure_reason,
    )


def generate_valid_world(
    spec: EnvironmentSpec,
    seed: int | None = None,
    max_attempts: int = 20,
) -> tuple[GridWorld | None, ValidationResult]:
    """Generate worlds with deterministic seed increments until one is solvable."""

    if max_attempts <= 0:
        return None, _result_from_plan(
            plan_result=None,
            is_valid=False,
            issues=["max_attempts must be positive"],
            seed_used=seed if seed is not None else spec.seed,
            attempts=0,
            failure_reason="max_attempts must be positive",
        )

    base_seed = seed if seed is not None else (spec.seed if spec.seed is not None else 0)
    last_world: GridWorld | None = None
    failure_reasons: list[str] = []

    for attempt in range(1, max_attempts + 1):
        seed_used = base_seed + attempt - 1
        world = generate_world(spec, seed=seed_used)
        last_world = world
        result = validate_world(world)
        result.metadata["attempts"] = attempt
        result.metadata["seed_used"] = seed_used

        if result.is_valid and result.is_solvable:
            return world, result

        failure_reason = result.metadata.get("failure_reason")
        if isinstance(failure_reason, str):
            failure_reasons.append(f"seed {seed_used}: {failure_reason}")

    reason = "No solvable world found after max_attempts."
    if failure_reasons:
        reason = f"{reason} Last failure: {failure_reasons[-1]}"

    return last_world, _result_from_plan(
        plan_result=None,
        is_valid=False,
        issues=[reason],
        seed_used=(base_seed + max_attempts - 1),
        attempts=max_attempts,
        failure_reason=reason,
    )


def _structural_issues(world: GridWorld) -> list[str]:
    issues: list[str] = []
    if world.spec.width <= 0 or world.spec.height <= 0:
        issues.append("world dimensions must be positive")
    if len(world.grid) != world.spec.height:
        issues.append("grid height does not match spec")
    if any(len(row) != world.spec.width for row in world.grid):
        issues.append("grid width does not match spec")

    start_x, start_y = world.start
    if not (0 <= start_x < world.spec.width and 0 <= start_y < world.spec.height):
        issues.append("start position is out of bounds")

    for kind, position in world.objects.items():
        x, y = position
        if not (0 <= x < world.spec.width and 0 <= y < world.spec.height):
            issues.append(f"object {kind} is out of bounds")

    return issues


def _result_from_plan(
    *,
    plan_result: PlanResult | None,
    is_valid: bool,
    issues: list[str],
    seed_used: object,
    attempts: int,
    failure_reason: str | None,
) -> ValidationResult:
    actions = plan_result.actions if plan_result is not None else []
    plan_length = plan_result.plan_length if plan_result is not None else 0

    return ValidationResult(
        is_valid=is_valid,
        is_solvable=is_valid,
        issues=issues,
        metadata={
            "success": is_valid,
            "valid": is_valid,
            "plan_actions": [action.value for action in actions],
            "plan_length": plan_length,
            "failure_reason": failure_reason,
            "attempts": attempts,
            "seed_used": seed_used,
        },
    )

