"""Command-line entry point for EnvForge-2D."""

from __future__ import annotations

import argparse
import json
from dataclasses import replace
from pathlib import Path
from typing import Any, Sequence

from harness.generator import world_to_ascii
from harness.parser import parse_command
from harness.replay import save_replay
from harness.schemas import EnvironmentSpec, GridWorld, ValidationResult
from harness.validator import generate_valid_world


def build_parser() -> argparse.ArgumentParser:
    """Create the EnvForge-2D CLI parser."""

    parser = argparse.ArgumentParser(
        prog="envforge-2d",
        description="Generate, validate, and solve 2D grid-world environments.",
    )
    parser.add_argument(
        "command",
        help="Natural language environment request.",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=None,
        help="Deterministic procedural seed override.",
    )
    parser.add_argument(
        "--render",
        action="store_true",
        help="Attempt optional renderer output if a renderer is available.",
    )
    parser.add_argument(
        "--no-render",
        action="store_true",
        help="Disable optional renderer output.",
    )
    parser.add_argument(
        "--max-regens",
        type=int,
        default=20,
        help="Maximum deterministic regeneration attempts.",
    )
    parser.add_argument(
        "--save-replay",
        action="store_true",
        help="Save a replay/action trace JSON artifact.",
    )
    parser.add_argument(
        "--replay-path",
        type=Path,
        default=Path("runs/latest.json"),
        help="Path for --save-replay JSON.",
    )
    parser.add_argument(
        "--print-map",
        action="store_true",
        help="Print the generated ASCII map. Maps are also printed by default.",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Run the full local EnvForge-2D harness pipeline."""

    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        spec = parse_command(args.command)
        if args.seed is not None:
            spec = replace(spec, seed=args.seed)

        world, result = generate_valid_world(
            spec,
            seed=args.seed,
            max_attempts=args.max_regens,
        )

        print(_format_summary(args.command, spec, world, result))

        if world is not None:
            print("\nASCII map:")
            print(world_to_ascii(world))

        if args.save_replay:
            replay_path = _write_replay(args.replay_path, args.command, spec, world, result)
            print(f"\nReplay saved: {replay_path}")

        if args.render and not args.no_render and world is not None:
            _attempt_optional_render(world, spec, result)

        return 0 if result.valid else 1
    except Exception as exc:
        print(f"error: {exc}")
        return 2


def _format_summary(
    command: str,
    spec: EnvironmentSpec,
    world: GridWorld | None,
    result: ValidationResult,
) -> str:
    objective = spec.objectives[0].kind if spec.objectives else "none"
    seed_used = result.seed_used
    if seed_used is None and world is not None:
        seed_used = world.metadata.get("seed")

    lines = [
        "EnvForge-2D run summary",
        f"Original command: {command}",
        f"Parsed task: {spec.constraints.get('task_type', spec.name)}",
        f"Theme: {spec.theme}",
        f"Objective type: {objective}",
        f"Required objects: {', '.join(spec.required_objects) if spec.required_objects else 'none'}",
        f"Seed used: {seed_used}",
        f"Attempts: {result.attempts}",
        f"Validation result: {'valid' if result.valid else 'invalid'}",
        f"Plan length: {result.plan_length}",
    ]

    if result.failure_reason:
        lines.append(f"Failure reason: {result.failure_reason}")

    lines.append("Summary JSON:")
    lines.append(json.dumps(_summary_payload(command, spec, world, result), indent=2))
    return "\n".join(lines)


def _summary_payload(
    command: str,
    spec: EnvironmentSpec,
    world: GridWorld | None,
    result: ValidationResult,
) -> dict[str, Any]:
    return {
        "command": command,
        "theme": spec.theme,
        "task_type": spec.constraints.get("task_type"),
        "objective_type": spec.objectives[0].kind if spec.objectives else None,
        "required_objects": spec.required_objects,
        "seed_used": result.seed_used,
        "attempts": result.attempts,
        "valid": result.valid,
        "success": result.success,
        "plan_length": result.plan_length,
        "failure_reason": result.failure_reason,
        "plan_actions": result.metadata.get("plan_actions", []),
        "world_size": [world.spec.width, world.spec.height] if world is not None else None,
    }


def _write_replay(
    replay_path: Path,
    command: str,
    spec: EnvironmentSpec,
    world: GridWorld | None,
    result: ValidationResult,
) -> Path:
    if world is None:
        raise ValueError("cannot save replay without a generated world")
    return save_replay(
        replay_path,
        command=command,
        spec=spec,
        world=world,
        validation_result=result,
        actions=result.metadata.get("plan_actions", []),
    )


def _attempt_optional_render(
    world: GridWorld,
    spec: EnvironmentSpec,
    result: ValidationResult,
) -> None:
    try:
        from harness.renderer import render_world

        objective = spec.objectives[0].kind if spec.objectives else None
        render_world(
            world,
            actions=result.metadata.get("plan_actions", []),
            objective_text=objective,
            success=result.success,
        )
    except Exception as exc:
        print(f"\nRenderer unavailable: {exc}")


if __name__ == "__main__":
    raise SystemExit(main())
